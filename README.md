# AgentWatch 🔭

**AI Agent Observability Platform** — instrument your AI agents in minutes and get real-time visibility into performance, costs, and traces.

[![CI](https://github.com/YOUR_ORG/agentwatch/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_ORG/agentwatch/actions)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Next.js](https://img.shields.io/badge/next.js-14-black)
![License](https://img.shields.io/badge/license-MIT-green)

---

## What is AgentWatch?

As AI agents proliferate in production systems, teams face a blind spot: **what is my agent actually doing?** AgentWatch gives you:

- 📊 **Real-time dashboard** — runs, success rates, token usage, cost, latency at a glance
- 🔍 **Trace replay** — step through every tool call, LLM invocation, and message in a run
- 💰 **Cost analytics** — track spend per agent, per model, per project
- 🚨 **Alerts** — get notified when error rate, latency, or cost exceeds thresholds
- 🔌 **Python SDK** — 5 lines to instrument any agent

---

## Quick Start

### 1. Start the stack

```bash
git clone https://github.com/YOUR_ORG/agentwatch
cd agentwatch
docker-compose up -d
```

Services:
- API: http://localhost:8000 (Swagger: http://localhost:8000/docs)
- Dashboard: http://localhost:3000
- PostgreSQL: localhost:5432
- Redis: localhost:6379

### 2. Create a project

```bash
curl -X POST http://localhost:8000/projects \
  -H "Content-Type: application/json" \
  -d '{"name": "My AI Project"}'
# → {"id": "...", "api_key": "aw_xxx", ...}
```

**Save the `api_key`** — it won't be shown again.

### 3. Instrument your agent

```python
from src.sdk import AgentWatchClient

aw = AgentWatchClient(api_key="aw_xxx", base_url="http://localhost:8000")

async def my_agent_task(query: str):
    async with aw.run(agent_name="research-agent", input_data={"query": query}) as run:
        # Track an LLM call
        response = await call_gpt4(query)
        await run.record_llm_call(
            model="gpt-4o",
            tokens=response.usage.total_tokens,
            cost_usd=response.usage.total_tokens * 0.00001,
            latency_ms=820,
        )
        # Track a tool call
        results = await search_web(query)
        await run.record_tool_call(
            tool_name="web_search",
            input_data={"query": query},
            output_data={"results": len(results)},
        )
        run.set_output({"answer": results[0]})
```

### 4. Open the dashboard

Navigate to http://localhost:3000, enter your API key, and watch your agent runs appear in real time.

---

## Features

| Feature              | Details                                              |
|----------------------|------------------------------------------------------|
| Multi-project        | Separate API keys per project/team                  |
| Event types          | LLM calls, tool calls, tool results, messages, errors |
| Cost tracking        | Per-event and per-run USD cost accumulation          |
| Hourly metrics       | Pre-aggregated buckets for fast chart queries        |
| SSE live stream      | Real-time dashboard updates via Server-Sent Events   |
| Alert rules          | Threshold-based alerts on error_rate, latency, cost  |
| Python SDK           | Context-manager API for easy instrumentation         |
| OpenAPI docs         | Auto-generated at `/docs`                            |
| Docker               | One-command start with docker-compose                |

---

## API Reference

Interactive docs available at **http://localhost:8000/docs** (Swagger UI).

### Core endpoints

```
POST   /projects              Create project, get API key
GET    /projects              List projects

POST   /ingest/run            Start agent run
PUT    /ingest/run/{id}       Finalize run (status, output, cost)
POST   /ingest/event          Record a single event/step

GET    /dashboard/summary     24h overview stats
GET    /dashboard/runs        List runs (paginated, filterable)
GET    /dashboard/runs/{id}   Full run trace with events
GET    /dashboard/metrics     Hourly metric buckets
GET    /dashboard/stream      SSE live event stream

POST   /alerts                Create alert rule
GET    /alerts                List alert rules
DELETE /alerts/{id}           Delete alert rule
```

---

## Development

### Python backend

```bash
pip install -r requirements-dev.txt
uvicorn src.api.main:app --reload
python -m src.workers.aggregator
```

### Frontend

```bash
cd src/frontend
npm install
npm run dev
```

### Tests

```bash
# Python tests
pytest tests/ -v

# Frontend tests
cd src/frontend && npm test
```

### Lint

```bash
ruff check src/ tests/
black src/ tests/
```

---

## Project Structure

```
agentwatch/
├── src/
│   ├── api/                    # FastAPI backend
│   │   ├── main.py             # App entry point
│   │   ├── routers/            # Route handlers
│   │   ├── models/             # DB models + Pydantic schemas
│   │   ├── services/           # DB session, Redis cache, ingest logic
│   │   └── middleware/         # Auth
│   ├── frontend/               # Next.js 14 dashboard
│   │   └── src/
│   │       ├── components/     # StatCard, RunsTable, MetricsChart, TraceViewer
│   │       ├── pages/          # Dashboard page
│   │       ├── utils/          # API client
│   │       └── types/          # TypeScript types
│   ├── workers/                # Async aggregation worker
│   │   └── aggregator.py
│   └── sdk/                    # Python SDK
│       └── client.py
├── tests/
│   ├── unit/                   # Schema, SDK, project tests
│   └── integration/            # API health + auth tests
├── docs/                       # Architecture documentation
├── Dockerfile                  # API image
├── Dockerfile.frontend         # Frontend image
├── docker-compose.yml          # Full stack
├── .github/workflows/ci.yml    # GitHub Actions CI
├── requirements.txt
├── pyproject.toml              # Ruff, Black, pytest config
└── .env.example
```

---

## Configuration

Copy `.env.example` to `.env`:

```
DATABASE_URL=postgresql+asyncpg://agentwatch:agentwatch@localhost:5432/agentwatch
REDIS_URL=redis://localhost:6379/0
LOG_LEVEL=INFO
AUTO_MIGRATE=true
ALLOWED_ORIGINS=http://localhost:3000
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## Known Limitations

- **Authentication**: Currently API-key only per project. OAuth/SSO not yet implemented.
- **Multi-tenancy**: No user/org model yet — projects are globally accessible with the key.
- **Alembic migrations**: `AUTO_MIGRATE=true` uses `create_all` for dev. For production, generate Alembic migration scripts.
- **Frontend SSE auth**: EventSource doesn't support custom headers; in production, pass the API key as a query parameter with server-side validation.
- **Percentile queries**: `percentile_cont` requires PostgreSQL. SQLite is not supported.

---

## Contributing

1. Fork and clone the repo
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Write tests for new functionality
4. Run `pytest` and `ruff check` before pushing
5. Open a PR with a clear description

---

## License

MIT License — see [LICENSE](LICENSE)

---

## Roadmap

- [ ] Slack/PagerDuty alert notifications
- [ ] LangChain callback handler integration
- [ ] User accounts + org-level access control
- [ ] Cost budget alerts with automatic run throttling
- [ ] Prompt template versioning and A/B comparison
- [ ] Export traces to OpenTelemetry format
