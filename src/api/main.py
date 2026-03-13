"""
AgentWatch API — main FastAPI application entry point.
Combines the Ingest API and Dashboard API into a single service for simplicity.
In production, split into two services behind a load balancer.
"""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routers import alerts, dashboard, ingest, projects
from src.api.services.cache import close_redis
from src.api.services.db import init_db

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    logger.info("AgentWatch API starting up...")
    # Auto-create tables in dev; use Alembic migrations in production
    if os.getenv("AUTO_MIGRATE", "true").lower() == "true":
        await init_db()
        logger.info("Database tables ensured")
    yield
    logger.info("AgentWatch API shutting down...")
    await close_redis()


app = FastAPI(
    title="AgentWatch API",
    description=(
        "AI Agent Observability Platform — ingest events from your agents "
        "and visualize performance, costs, and traces in real-time."
    ),
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — restrict in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(ingest.router)
app.include_router(dashboard.router)
app.include_router(projects.router)
app.include_router(alerts.router)


@app.get("/health", tags=["health"])
async def health_check():
    """Liveness probe."""
    return {"status": "ok", "service": "agentwatch-api"}
