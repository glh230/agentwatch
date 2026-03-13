"""
Integration test: verify the FastAPI app starts and health endpoint responds.
Requires no external DB — uses a mock/in-memory setup.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient, ASGITransport


@pytest.mark.asyncio
async def test_health_endpoint():
    """The /health endpoint should return 200 without DB connection."""
    with patch("src.api.services.db.init_db", new=AsyncMock()):
        from src.api.main import app
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/health")
            assert resp.status_code == 200
            assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_ingest_without_auth():
    """Ingest endpoints should return 401 without an API key."""
    with patch("src.api.services.db.init_db", new=AsyncMock()):
        from src.api.main import app
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post("/ingest/run", json={})
            assert resp.status_code == 401
