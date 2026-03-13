"""
Ingest API router — receives events from agent SDKs.
POST /ingest/run          — start a new run
PUT  /ingest/run/{run_id} — update run status/output
POST /ingest/event        — record a single event
"""
import uuid
from typing import Dict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.middleware.auth import require_api_key
from src.api.models.database import Project
from src.api.models.schemas import (
    IngestEventCreate,
    IngestRunCreate,
    IngestRunUpdate,
    RunResponse,
    EventResponse,
)
from src.api.services.db import get_db
from src.api.services.ingest import create_event, create_run, update_run

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post("/run", response_model=RunResponse, status_code=status.HTTP_201_CREATED)
async def start_run(
    payload: IngestRunCreate,
    project: Project = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
):
    """Start tracking a new agent run."""
    run = await create_run(project, payload, db)
    return run


@router.put("/run/{run_id}", response_model=RunResponse)
async def finish_run(
    run_id: uuid.UUID,
    payload: IngestRunUpdate,
    project: Project = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
):
    """Update a run with final status, output, and cost metrics."""
    try:
        run = await update_run(run_id, project, payload, db)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return run


@router.post("/event", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def record_event(
    payload: IngestEventCreate,
    project: Project = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
):
    """Record a single event (tool call, LLM call, etc.) within a run."""
    try:
        event = await create_event(project, payload, db)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return event
