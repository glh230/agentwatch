"""
Database models for AgentWatch using SQLAlchemy 2.0 with async support.
"""
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.ext.asyncio import AsyncAttrs, AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(AsyncAttrs, DeclarativeBase):
    pass


class Project(Base):
    """A project groups agent runs under one API key."""
    __tablename__ = "projects"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    api_key = Column(String(64), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_active = Column(Boolean, default=True)

    runs = relationship("Run", back_populates="project", lazy="selectin")
    alerts = relationship("Alert", back_populates="project", lazy="selectin")


class Run(Base):
    """A single agent execution run."""
    __tablename__ = "runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)
    external_id = Column(String(255), nullable=True, index=True)  # caller-supplied ID
    agent_name = Column(String(255), nullable=True)
    status = Column(
        Enum("running", "success", "failed", "cancelled", name="run_status"),
        default="running",
        index=True,
    )
    input_payload = Column(JSONB, nullable=True)
    output_payload = Column(JSONB, nullable=True)
    error = Column(Text, nullable=True)
    total_tokens = Column(Integer, default=0)
    total_cost_usd = Column(Float, default=0.0)
    latency_ms = Column(BigInteger, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=False)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    metadata_ = Column("metadata", JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    project = relationship("Project", back_populates="runs")
    events = relationship("Event", back_populates="run", lazy="selectin", order_by="Event.sequence")

    __table_args__ = (
        Index("ix_runs_project_started", "project_id", "started_at"),
    )


class Event(Base):
    """A single event/step within an agent run (tool call, LLM call, message, etc.)."""
    __tablename__ = "events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id"), nullable=False, index=True)
    sequence = Column(Integer, nullable=False)
    event_type = Column(
        Enum(
            "llm_call", "tool_call", "tool_result", "message",
            "error", "custom", name="event_type"
        ),
        nullable=False,
        index=True,
    )
    name = Column(String(255), nullable=True)  # e.g. tool name, model name
    input_payload = Column(JSONB, nullable=True)
    output_payload = Column(JSONB, nullable=True)
    tokens_used = Column(Integer, default=0)
    cost_usd = Column(Float, default=0.0)
    latency_ms = Column(BigInteger, nullable=True)
    error = Column(Text, nullable=True)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    metadata_ = Column("metadata", JSONB, nullable=True)

    run = relationship("Run", back_populates="events")

    __table_args__ = (
        Index("ix_events_run_sequence", "run_id", "sequence"),
    )


class Metric(Base):
    """Pre-aggregated metrics (hourly buckets) for fast dashboard queries."""
    __tablename__ = "metrics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)
    bucket = Column(DateTime(timezone=True), nullable=False)  # truncated to hour
    total_runs = Column(Integer, default=0)
    successful_runs = Column(Integer, default=0)
    failed_runs = Column(Integer, default=0)
    total_events = Column(Integer, default=0)
    total_tokens = Column(BigInteger, default=0)
    total_cost_usd = Column(Float, default=0.0)
    avg_latency_ms = Column(Float, nullable=True)
    p95_latency_ms = Column(Float, nullable=True)

    __table_args__ = (
        Index("ix_metrics_project_bucket", "project_id", "bucket", unique=True),
    )


class Alert(Base):
    """Alert rules and triggered alert instances."""
    __tablename__ = "alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    condition = Column(String(50), nullable=False)  # e.g. "error_rate > 0.1"
    threshold = Column(Float, nullable=False)
    window_minutes = Column(Integer, default=5)
    is_active = Column(Boolean, default=True)
    last_triggered_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    project = relationship("Project", back_populates="alerts")
