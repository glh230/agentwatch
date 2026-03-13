"""
API Key authentication middleware and dependency.
"""
import logging
from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.models.database import Project
from src.api.services.db import get_db
from src.api.services.ingest import validate_api_key

logger = logging.getLogger(__name__)


async def require_api_key(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> Project:
    """
    Validate the API key from either the X-API-Key header or Bearer token.
    Returns the authenticated Project or raises 401.
    """
    key: Optional[str] = None

    if x_api_key:
        key = x_api_key
    elif authorization and authorization.startswith("Bearer "):
        key = authorization.split(" ", 1)[1]

    if not key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key. Provide X-API-Key header or Bearer token.",
        )

    project = await validate_api_key(key, db)
    if not project:
        logger.warning("Invalid or inactive API key attempt")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or inactive API key.",
        )

    return project
