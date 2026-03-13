"""
Dashboard API router — aggregated metrics and trace retrieval.
GET  /dashboard/summary       — 24h overview for a project
GET  /dashboard/runs          — paginated run list
GET  /dashboard/runs/{run_id} — full run with events
GET  /dashboard/metrics       — hourly metric buckets
GET  /dashboard/stream        — SSE live event stream
"""
import asyncio
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import AsyncGenerator, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.middleware.auth import require_api_key
from src.api.models.database import Event, Metric, Project, Run
from src.api.models.schemas import (
    DashboardSummary,
    MetricsResponse,
    RunResponse,
    RunSummary,
)
from src.api.services.cache import cache_get, cache_set, get_redis
from src.api.services.db import get_db

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
async def get_summary(
    project: Project = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
):
    """Return 24-hour summary statistics for the project dashboard."""
    cache_key = f"summary:{project.id}"
    cached = await cache_get(cache_key)
    if cached:
        return DashboardSummary(**cached)

    since = datetime.now(timezone.utc) - timedelta(hours=24)

    # Aggregate runs
    result = await db.execute(
        select(
            func.count(Run.id).label("total"),
            func.sum((Run.status == "success").cast(int)).label("success"),
            func.sum((Run.status == "failed").cast(int)).label("failed"),
            func.avg(Run.latency_ms).label("avg_latency"),
            func.sum(Run.total_tokens).label("tokens"),
            func.sum(Run.total_cost_usd).label("cost"),
        ).where(Run.project_id == project.id, Run.started_at >= since)
    )
    row = result.one()
    total = row.total or 0
    success = row.success or 0
    failed = row.failed or 0

    # Fetch hourly metrics
    metrics_result = await db.execute(
        select(Metric)
        .where(Metric.project_id == project.id, Metric.bucket >= since)
        .order_by(Metric.bucket)
    )
    metrics = metrics_result.scalars().all()

    summary = DashboardSummary(
        total_runs_24h=total,
        success_rate_24h=round(success / total, 4) if total > 0 else 0.0,
        error_rate_24h=round(failed / total, 4) if total > 0 else 0.0,
        total_tokens_24h=row.tokens or 0,
        total_cost_24h=round(row.cost or 0.0, 6),
        avg_latency_ms_24h=row.avg_latency,
        hourly_metrics=[
            MetricsResponse(
                bucket=m.bucket,
                total_runs=m.total_runs,
                successful_runs=m.successful_runs,
                failed_runs=m.failed_runs,
                total_events=m.total_events,
                total_tokens=m.total_tokens,
                total_cost_usd=m.total_cost_usd,
                avg_latency_ms=m.avg_latency_ms,
                p95_latency_ms=m.p95_latency_ms,
            )
            for m in metrics
        ],
    )
    await cache_set(cache_key, summary.dict(), ttl=60)
    return summary


@router.get("/runs", response_model=List[RunSummary])
async def list_runs(
    project: Project = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    agent_name: Optional[str] = Query(default=None),
):
    """List recent runs for a project, with optional filters."""
    query = (
        select(Run)
        .where(Run.project_id == project.id)
        .order_by(Run.started_at.desc())
        .offset(offset)
        .limit(limit)
    )
    if status_filter:
        query = query.where(Run.status == status_filter)
    if agent_name:
        query = query.where(Run.agent_name == agent_name)

    result = await db.execute(query)
    runs = result.scalars().all()

    # Build summaries with event count
    summaries = []
    for run in runs:
        count_result = await db.execute(
            select(func.count(Event.id)).where(Event.run_id == run.id)
        )
        event_count = count_result.scalar() or 0
        summaries.append(
            RunSummary(
                id=run.id,
                external_id=run.external_id,
                agent_name=run.agent_name,
                status=run.status,
                total_tokens=run.total_tokens,
                total_cost_usd=run.total_cost_usd,
                latency_ms=run.latency_ms,
                started_at=run.started_at,
                ended_at=run.ended_at,
                event_count=event_count,
            )
        )
    return summaries


@router.get("/runs/{run_id}", response_model=RunResponse)
async def get_run(
    run_id: uuid.UUID,
    project: Project = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
):
    """Get a full run trace including all events."""
    result = await db.execute(
        select(Run).where(Run.id == run_id, Run.project_id == project.id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    return run


@router.get("/metrics", response_model=List[MetricsResponse])
async def get_metrics(
    project: Project = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
    hours: int = Query(default=24, ge=1, le=168),
):
    """Return hourly metric buckets for charting (up to 7 days)."""
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    result = await db.execute(
        select(Metric)
        .where(Metric.project_id == project.id, Metric.bucket >= since)
        .order_by(Metric.bucket)
    )
    metrics = result.scalars().all()
    return [
        MetricsResponse(
            bucket=m.bucket,
            total_runs=m.total_runs,
            successful_runs=m.successful_runs,
            failed_runs=m.failed_runs,
            total_events=m.total_events,
            total_tokens=m.total_tokens,
            total_cost_usd=m.total_cost_usd,
            avg_latency_ms=m.avg_latency_ms,
            p95_latency_ms=m.p95_latency_ms,
        )
        for m in metrics
    ]


@router.get("/stream")
async def event_stream(
    project: Project = Depends(require_api_key),
    request: Request = None,
):
    """
    Server-Sent Events stream for real-time dashboard updates.
    Subscribes to Redis pub/sub for the project's channels.
    """
    async def generate() -> AsyncGenerator[str, None]:
        r = await get_redis()
        pubsub = r.pubsub()
        channels = [
            f"project:{project.id}:runs",
            f"project:{project.id}:events",
        ]
        await pubsub.subscribe(*channels)
        try:
            while True:
                if request and await request.is_disconnected():
                    break
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if message:
                    yield f"data: {message['data']}\n\n"
                else:
                    # Heartbeat to keep connection alive
                    yield ": heartbeat\n\n"
                    await asyncio.sleep(15)
        finally:
            await pubsub.unsubscribe(*channels)
            await pubsub.aclose()

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
