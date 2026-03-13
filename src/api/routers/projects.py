"""
Projects management router.
POST /projects         — create project + get API key
GET  /projects         — list projects (admin only in prod)
DELETE /projects/{id}  — deactivate project
"""
import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.models.database import Project
from src.api.models.schemas import ProjectCreate, ProjectResponse, ProjectWithKey
from src.api.services.db import get_db

router = APIRouter(prefix="/projects", tags=["projects"])


def _generate_api_key() -> str:
    """Generate a secure, URL-safe 32-byte API key with a recognizable prefix."""
    return "aw_" + secrets.token_urlsafe(32)


@router.post("", response_model=ProjectWithKey, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new project. Returns the API key — store it securely, it won't be shown again."""
    api_key = _generate_api_key()
    project = Project(
        name=payload.name,
        description=payload.description,
        api_key=api_key,
    )
    db.add(project)
    await db.flush()
    return ProjectWithKey(
        id=project.id,
        name=project.name,
        description=project.description,
        created_at=project.created_at,
        is_active=project.is_active,
        api_key=api_key,
    )


@router.get("", response_model=list[ProjectResponse])
async def list_projects(db: AsyncSession = Depends(get_db)):
    """List all active projects."""
    result = await db.execute(select(Project).where(Project.is_active == True))
    return result.scalars().all()


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_project(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Deactivate a project (soft delete)."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    project.is_active = False
    await db.flush()
