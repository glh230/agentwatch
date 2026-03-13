"""
Alerts router — manage alert rules per project.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.middleware.auth import require_api_key
from src.api.models.database import Alert, Project
from src.api.models.schemas import AlertCreate, AlertResponse
from src.api.services.db import get_db

router = APIRouter(prefix="/alerts", tags=["alerts"])

VALID_CONDITIONS = {"error_rate", "latency_p95", "cost_per_hour", "total_runs"}


@router.post("", response_model=AlertResponse, status_code=status.HTTP_201_CREATED)
async def create_alert(
    payload: AlertCreate,
    project: Project = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
):
    if payload.condition not in VALID_CONDITIONS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"condition must be one of: {', '.join(VALID_CONDITIONS)}",
        )
    alert = Alert(
        project_id=project.id,
        name=payload.name,
        condition=payload.condition,
        threshold=payload.threshold,
        window_minutes=payload.window_minutes,
    )
    db.add(alert)
    await db.flush()
    return alert


@router.get("", response_model=list[AlertResponse])
async def list_alerts(
    project: Project = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Alert).where(Alert.project_id == project.id)
    )
    return result.scalars().all()


@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alert(
    alert_id: uuid.UUID,
    project: Project = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Alert).where(Alert.id == alert_id, Alert.project_id == project.id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    await db.delete(alert)
