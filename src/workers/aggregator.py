"""
Background worker: aggregates run data into hourly metric buckets and checks alert rules.
Run with: python -m src.workers.aggregator
"""
import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from src.api.models.database import Alert, Metric, Project, Run
from src.api.services.cache import cache_delete, get_redis
from src.api.services.db import AsyncSessionLocal, init_db

logger = logging.getLogger(__name__)
AGGREGATION_INTERVAL = int(os.getenv("AGGREGATION_INTERVAL_SECONDS", "60"))


async def aggregate_metrics() -> None:
    """
    For each project, compute hourly metric buckets for the last 2 hours
    and upsert into the metrics table.
    """
    async with AsyncSessionLocal() as db:
        projects_result = await db.execute(select(Project).where(Project.is_active == True))
        projects = projects_result.scalars().all()

        now = datetime.now(timezone.utc)
        # Process last 2 hours to catch any late-arriving events
        for hour_offset in range(2):
            bucket_start = (now - timedelta(hours=hour_offset)).replace(
                minute=0, second=0, microsecond=0
            )
            bucket_end = bucket_start + timedelta(hours=1)

            for project in projects:
                await _aggregate_project_bucket(db, project.id, bucket_start, bucket_end)

        await db.commit()
        logger.info("Aggregation complete for %d projects", len(projects))


async def _aggregate_project_bucket(db, project_id, bucket_start, bucket_end):
    """Compute metrics for one project/bucket and upsert."""
    result = await db.execute(
        select(
            func.count(Run.id).label("total_runs"),
            func.sum((Run.status == "success").cast(int)).label("successful_runs"),
            func.sum((Run.status == "failed").cast(int)).label("failed_runs"),
            func.sum(Run.total_tokens).label("total_tokens"),
            func.sum(Run.total_cost_usd).label("total_cost_usd"),
            func.avg(Run.latency_ms).label("avg_latency_ms"),
            func.percentile_cont(0.95)
            .within_group(Run.latency_ms)
            .label("p95_latency_ms"),
        ).where(
            Run.project_id == project_id,
            Run.started_at >= bucket_start,
            Run.started_at < bucket_end,
        )
    )
    row = result.one()

    # Count events in the bucket
    from src.api.models.database import Event
    ev_result = await db.execute(
        select(func.count(Event.id)).join(Run).where(
            Run.project_id == project_id,
            Run.started_at >= bucket_start,
            Run.started_at < bucket_end,
        )
    )
    total_events = ev_result.scalar() or 0

    stmt = pg_insert(Metric).values(
        project_id=project_id,
        bucket=bucket_start,
        total_runs=row.total_runs or 0,
        successful_runs=row.successful_runs or 0,
        failed_runs=row.failed_runs or 0,
        total_events=total_events,
        total_tokens=row.total_tokens or 0,
        total_cost_usd=row.total_cost_usd or 0.0,
        avg_latency_ms=row.avg_latency_ms,
        p95_latency_ms=row.p95_latency_ms,
    ).on_conflict_do_update(
        index_elements=["project_id", "bucket"],
        set_=dict(
            total_runs=row.total_runs or 0,
            successful_runs=row.successful_runs or 0,
            failed_runs=row.failed_runs or 0,
            total_events=total_events,
            total_tokens=row.total_tokens or 0,
            total_cost_usd=row.total_cost_usd or 0.0,
            avg_latency_ms=row.avg_latency_ms,
            p95_latency_ms=row.p95_latency_ms,
        ),
    )
    await db.execute(stmt)

    # Bust the dashboard summary cache
    await cache_delete(f"summary:{project_id}")


async def check_alerts() -> None:
    """
    Evaluate alert rules. For each active alert, compute the metric
    over its window and publish to Redis if the threshold is breached.
    """
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Alert).where(Alert.is_active == True))
        alerts = result.scalars().all()

        now = datetime.now(timezone.utc)
        r = await get_redis()

        for alert in alerts:
            window_start = now - timedelta(minutes=alert.window_minutes)
            value = await _compute_alert_metric(db, alert, window_start, now)
            if value is not None and value > alert.threshold:
                logger.warning(
                    "Alert '%s' triggered: %s=%.4f > %.4f",
                    alert.name, alert.condition, value, alert.threshold
                )
                await r.publish(
                    f"project:{alert.project_id}:alerts",
                    f'{{"type":"alert","name":"{alert.name}","value":{value},"threshold":{alert.threshold}}}',
                )
                alert.last_triggered_at = now

        await db.commit()


async def _compute_alert_metric(db, alert, window_start, window_end) -> float | None:
    """Compute a single metric value for an alert rule."""
    pid = alert.project_id

    if alert.condition == "error_rate":
        res = await db.execute(
            select(
                func.count(Run.id).label("total"),
                func.sum((Run.status == "failed").cast(int)).label("failed"),
            ).where(Run.project_id == pid, Run.started_at >= window_start, Run.started_at < window_end)
        )
        row = res.one()
        if row.total:
            return (row.failed or 0) / row.total
    elif alert.condition == "latency_p95":
        res = await db.execute(
            select(
                func.percentile_cont(0.95).within_group(Run.latency_ms)
            ).where(Run.project_id == pid, Run.started_at >= window_start, Run.started_at < window_end)
        )
        return res.scalar()
    elif alert.condition == "cost_per_hour":
        res = await db.execute(
            select(func.sum(Run.total_cost_usd)).where(
                Run.project_id == pid,
                Run.started_at >= window_start,
                Run.started_at < window_end,
            )
        )
        return res.scalar()
    elif alert.condition == "total_runs":
        res = await db.execute(
            select(func.count(Run.id)).where(
                Run.project_id == pid,
                Run.started_at >= window_start,
                Run.started_at < window_end,
            )
        )
        return float(res.scalar() or 0)
    return None


async def run_loop() -> None:
    """Main worker loop."""
    logger.info("AgentWatch aggregator worker starting (interval=%ds)", AGGREGATION_INTERVAL)
    await init_db()
    while True:
        try:
            await aggregate_metrics()
            await check_alerts()
        except Exception as exc:
            logger.error("Aggregator error: %s", exc, exc_info=True)
        await asyncio.sleep(AGGREGATION_INTERVAL)


if __name__ == "__main__":
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    asyncio.run(run_loop())
