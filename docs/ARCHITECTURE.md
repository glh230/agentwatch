# AgentWatch — Architecture

## Overview

AgentWatch is a full-stack AI Agent Observability Platform. It provides developers and
teams running autonomous AI agents (LangChain, LlamaIndex, CrewAI, custom pipelines)
with real-time dashboards, trace replay, cost analytics, and alerting.

The system is split into:
- **Ingest API** (FastAPI) — receives events from agent SDKs/webhooks
- **Dashboard API** (FastAPI) — serves aggregated metrics to the frontend
- **Frontend** (Next.js 14 + Tailwind + Recharts) — real-time UI
- **Database** (PostgreSQL) — persistent event/trace storage
- **Cache** (Redis) — live metrics and pub/sub for real-time updates
- **Background Worker** (Python async) — aggregation, alerting, cleanup

## Component Breakdown

| Layer         | Technology                      | Responsibility                                 |
|---------------|---------------------------------|------------------------------------------------|
| Frontend      | Next.js 14, Tailwind, Recharts  | Dashboard UI, real-time charts, trace viewer   |
| Ingest API    | FastAPI (Python 3.12)           | Receive agent events via REST/webhook          |
| Dashboard API | FastAPI (Python 3.12)           | Aggregated metrics, traces, alerts API         |
| Database      | PostgreSQL 16                   | Persistent traces, runs, metrics, alerts       |
| Cache         | Redis 7                         | Live metrics, SSE pub/sub, rate limiting       |
| Worker        | Python asyncio                  | Metric aggregation, anomaly detection          |
| Auth          | API key (per project)           | Per-project API keys for SDK auth              |
| Container     | Docker + docker-compose         | Local + cloud deployment                       |
| CI/CD         | GitHub Actions                  | Lint, test, build, Docker push                 |

## High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────┐
│                     Client Browser                       │
│              Next.js Dashboard (Port 3000)               │
└────────────────────────┬────────────────────────────────┘
                         │ REST + SSE
┌────────────────────────▼────────────────────────────────┐
│              Dashboard API (FastAPI :8001)               │
│        /metrics  /traces  /runs  /alerts  /projects      │
└────────────────────────┬────────────────────────────────┘
                         │
        ┌────────────────▼──────────────────┐
        │       Redis (cache + pub/sub)      │
        └────────────────┬──────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│               Ingest API (FastAPI :8000)                 │
│         POST /ingest/event   POST /ingest/run            │
└────────────────────────┬────────────────────────────────┘
                         │ async writes
┌────────────────────────▼────────────────────────────────┐
│              PostgreSQL 16 (Port 5432)                   │
│   Tables: projects, runs, events, metrics, alerts        │
└──────────────────────────────────────────────────────────┘

SDK (Python/JS) ──► POST events ──► Ingest API ──► DB + Redis
Worker ──► reads DB ──► aggregates ──► writes metrics ──► Redis
Dashboard API ──► reads DB + Redis ──► serves frontend
```

## Key Design Decisions

- **FastAPI over Django/Flask**: Async support is essential for high-throughput event
  ingestion. FastAPI's automatic OpenAPI docs are a bonus.
- **PostgreSQL over MongoDB**: Event/trace data is relational (runs have events, projects
  have runs). JSONB columns handle flexible event payloads.
- **Redis for real-time**: SSE streams for live dashboards require pub/sub. Redis keeps
  the architecture simple without Kafka at this scale.
- **Next.js 14 App Router**: Server components for initial data, client components for
  live charts. Built-in API routes simplify deployment.
- **API Key auth**: Simpler than OAuth for SDK use cases; projects get per-key scoping.
