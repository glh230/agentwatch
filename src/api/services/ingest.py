"""
Ingest service: handles creation of runs and events, publishes to Redis.
"""
import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.models.database import Event, Project, Run
from src.api.models.schemas import IngestEventCreate, IngestRunCreate, IngestRunUpdate
from src.api.services.cache import publish_event

logger = logging.getLogger(__name__)


async def validate_api_key(api_key: str, db: AsyncSession) -> Optional[Project]:
    """Look up a project by API key. Returns None if not found or inactive."""
    from typing import Optional
    result = await db.execute(
        select(Project).where(Project.api_key == api_key, Project.is_active == True)
    )
    return result.scalar_one_or_none()


async def create_run(
    project: Project,
    payload: IngestRunCreate,
    db: AsyncSession,
) -> Run:
    """Create a new agent run record."""
    run = Run(
        project_id=project.id,
        external_id=payload.external_id,
        agent_name=payload.agent_name,
        input_payload=payload.input_payload,
        started_at=payload.started_at,
        metadata_=payload.metadata,
        status="running",
    )
    db.add(run)
    await db.flush()

    # Publish to Redis for real-time watchers
    await publish_event(
        f"project:{project.id}:runs",
        {"type": "run_created", "run_id": str(run.id), "agent_name": run.agent_name},
    )
    logger.info("Created run %s for project %s", run.id, project.id)
    return run


async def update_run(
    run_id: uuid.UUID,
    project: Project,
    payload: IngestRunUpdate,
    db: AsyncSession,
) -> Run:
    """Update a run's final status, output, and metrics."""
    result = await db.execute(
        select(Run).where(Run.id == run_id, Run.project_id == project.id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise ValueError(f"Run {run_id} not found")

    run.status = payload.status
    run.output_payload = payload.output_payload
    run.error = payload.error
    if payload.total_tokens is not None:
        run.total_tokens = payload.total_tokens
    if payload.total_cost_usd is not None:
        run.total_cost_usd = payload.total_cost_usd
    run.ended_at = payload.ended_at or datetime.now(timezone.utc)

    if run.started_at and run.ended_at:
        run.latency_ms = int(
            (run.ended_at - run.started_at).total_seconds() * 1000
        )

    await db.flush()
    await publish_event(
        f"project:{project.id}:runs",
        {"type": "run_updated", "run_id": str(run.id), "status": run.status},
    )
    return run


async def create_event(
    project: Project,
    payload: IngestEventCreate,
    db: AsyncSession,
) -> Event:
    """Record a single event/step within a run."""
    # Verify the run belongs to this project
    result = await db.execute(
        select(Run).where(Run.id == payload.run_id, Run.project_id == project.id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise ValueError(f"Run {payload.run_id} not found in project {project.id}")

    event = Event(
        run_id=payload.run_id,
        sequence=payload.sequence,
        event_type=payload.event_type,
        name=payload.name,
        input_payload=payload.input_payload,
        output_payload=payload.output_payload,
        tokens_used=payload.tokens_used,
        cost_usd=payload.cost_usd,
        latency_ms=payload.latency_ms,
        error=payload.error,
        timestamp=payload.timestamp,
        metadata_=payload.metadata,
    )
    db.add(event)

    # Accumulate tokens/cost on the run record
    run.total_tokens = (run.total_tokens or 0) + payload.tokens_used
    run.total_cost_usd = (run.total_cost_usd or 0.0) + payload.cost_usd

    await db.flush()
    await publish_event(
        f"project:{project.id}:events",
        {
            "type": "event_created",
            "run_id": str(payload.run_id),
            "event_type": payload.event_type,
            "name": payload.name,
        },
    )
    return event
