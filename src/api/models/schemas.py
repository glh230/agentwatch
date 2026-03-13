"""
Pydantic schemas for request/response validation.
"""
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, validator


# ─── Enums ───────────────────────────────────────────────────────────────────

class RunStatus(str, Enum):
    running = "running"
    success = "success"
    failed = "failed"
    cancelled = "cancelled"


class EventType(str, Enum):
    llm_call = "llm_call"
    tool_call = "tool_call"
    tool_result = "tool_result"
    message = "message"
    error = "error"
    custom = "custom"


# ─── Ingest Schemas ───────────────────────────────────────────────────────────

class IngestRunCreate(BaseModel):
    external_id: Optional[str] = None
    agent_name: Optional[str] = None
    input_payload: Optional[Dict[str, Any]] = None
    started_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = None


class IngestRunUpdate(BaseModel):
    status: RunStatus
    output_payload: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    total_tokens: Optional[int] = None
    total_cost_usd: Optional[float] = None
    ended_at: Optional[datetime] = None


class IngestEventCreate(BaseModel):
    run_id: uuid.UUID
    sequence: int = Field(ge=0)
    event_type: EventType
    name: Optional[str] = None
    input_payload: Optional[Dict[str, Any]] = None
    output_payload: Optional[Dict[str, Any]] = None
    tokens_used: int = Field(default=0, ge=0)
    cost_usd: float = Field(default=0.0, ge=0.0)
    latency_ms: Optional[int] = None
    error: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = None


# ─── Response Schemas ─────────────────────────────────────────────────────────

class ProjectResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str]
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True


class EventResponse(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID
    sequence: int
    event_type: EventType
    name: Optional[str]
    input_payload: Optional[Dict[str, Any]]
    output_payload: Optional[Dict[str, Any]]
    tokens_used: int
    cost_usd: float
    latency_ms: Optional[int]
    error: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True


class RunResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    external_id: Optional[str]
    agent_name: Optional[str]
    status: RunStatus
    total_tokens: int
    total_cost_usd: float
    latency_ms: Optional[int]
    started_at: datetime
    ended_at: Optional[datetime]
    error: Optional[str]
    events: List[EventResponse] = []

    class Config:
        from_attributes = True


class RunSummary(BaseModel):
    id: uuid.UUID
    external_id: Optional[str]
    agent_name: Optional[str]
    status: RunStatus
    total_tokens: int
    total_cost_usd: float
    latency_ms: Optional[int]
    started_at: datetime
    ended_at: Optional[datetime]
    event_count: int = 0

    class Config:
        from_attributes = True


class MetricsResponse(BaseModel):
    bucket: datetime
    total_runs: int
    successful_runs: int
    failed_runs: int
    total_events: int
    total_tokens: int
    total_cost_usd: float
    avg_latency_ms: Optional[float]
    p95_latency_ms: Optional[float]


class DashboardSummary(BaseModel):
    total_runs_24h: int
    success_rate_24h: float
    total_tokens_24h: int
    total_cost_24h: float
    avg_latency_ms_24h: Optional[float]
    error_rate_24h: float
    hourly_metrics: List[MetricsResponse]


class AlertCreate(BaseModel):
    name: str
    condition: str  # e.g. "error_rate", "latency_p95", "cost_per_hour"
    threshold: float
    window_minutes: int = Field(default=5, ge=1, le=1440)


class AlertResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    condition: str
    threshold: float
    window_minutes: int
    is_active: bool
    last_triggered_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None


class ProjectWithKey(ProjectResponse):
    api_key: str
