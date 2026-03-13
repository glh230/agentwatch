"""
AgentWatch Python SDK Client.

Usage:
    from src.sdk import AgentWatchClient

    aw = AgentWatchClient(api_key="aw_...", base_url="http://localhost:8000")

    async with aw.run(agent_name="my-agent", input={"query": "hello"}) as run:
        result = await my_agent.execute(query)
        await run.record_llm_call(
            model="gpt-4o",
            tokens=250,
            cost_usd=0.005,
            latency_ms=820,
        )
        run.set_output({"answer": result})
"""
import asyncio
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import httpx


class AgentRun:
    """Context object representing an in-flight agent run."""

    def __init__(
        self,
        client: "AgentWatchClient",
        run_id: uuid.UUID,
        agent_name: Optional[str] = None,
    ):
        self._client = client
        self.run_id = run_id
        self.agent_name = agent_name
        self._sequence = 0
        self._output: Optional[Dict[str, Any]] = None
        self._error: Optional[str] = None
        self._total_tokens = 0
        self._total_cost = 0.0

    def set_output(self, output: Dict[str, Any]) -> None:
        self._output = output

    def set_error(self, error: str) -> None:
        self._error = error

    async def record_llm_call(
        self,
        model: str,
        tokens: int = 0,
        cost_usd: float = 0.0,
        latency_ms: Optional[int] = None,
        input_data: Optional[Dict] = None,
        output_data: Optional[Dict] = None,
    ) -> None:
        """Record an LLM API call within the run."""
        self._total_tokens += tokens
        self._total_cost += cost_usd
        await self._client._post_event(
            run_id=self.run_id,
            sequence=self._next_seq(),
            event_type="llm_call",
            name=model,
            tokens_used=tokens,
            cost_usd=cost_usd,
            latency_ms=latency_ms,
            input_payload=input_data,
            output_payload=output_data,
        )

    async def record_tool_call(
        self,
        tool_name: str,
        input_data: Optional[Dict] = None,
        output_data: Optional[Dict] = None,
        latency_ms: Optional[int] = None,
        error: Optional[str] = None,
    ) -> None:
        """Record a tool/function call."""
        await self._client._post_event(
            run_id=self.run_id,
            sequence=self._next_seq(),
            event_type="tool_call",
            name=tool_name,
            input_payload=input_data,
            output_payload=output_data,
            latency_ms=latency_ms,
            error=error,
        )

    async def record_message(self, content: str, role: str = "assistant") -> None:
        """Record an agent message."""
        await self._client._post_event(
            run_id=self.run_id,
            sequence=self._next_seq(),
            event_type="message",
            input_payload={"role": role, "content": content},
        )

    def _next_seq(self) -> int:
        seq = self._sequence
        self._sequence += 1
        return seq


class AgentWatchClient:
    """HTTP client for the AgentWatch ingest API."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "http://localhost:8000",
        timeout: float = 10.0,
    ):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self._http = httpx.AsyncClient(
            base_url=self.base_url,
            headers={"X-API-Key": api_key},
            timeout=timeout,
        )

    @asynccontextmanager
    async def run(
        self,
        agent_name: Optional[str] = None,
        external_id: Optional[str] = None,
        input_data: Optional[Dict[str, Any]] = None,
    ):
        """
        Async context manager that creates a run on entry and finalizes it on exit.

        Usage:
            async with client.run(agent_name="my-bot") as run:
                await run.record_llm_call(...)
        """
        started_at = datetime.now(timezone.utc)
        resp = await self._http.post(
            "/ingest/run",
            json={
                "agent_name": agent_name,
                "external_id": external_id,
                "input_payload": input_data,
                "started_at": started_at.isoformat(),
            },
        )
        resp.raise_for_status()
        data = resp.json()
        run_id = uuid.UUID(data["id"])
        agent_run = AgentRun(self, run_id, agent_name)

        start_wall = time.perf_counter()
        try:
            yield agent_run
            status = "success"
        except Exception as exc:
            agent_run.set_error(str(exc))
            status = "failed"
            raise
        finally:
            latency_ms = int((time.perf_counter() - start_wall) * 1000)
            await self._http.put(
                f"/ingest/run/{run_id}",
                json={
                    "status": status,
                    "output_payload": agent_run._output,
                    "error": agent_run._error,
                    "total_tokens": agent_run._total_tokens,
                    "total_cost_usd": agent_run._total_cost,
                    "ended_at": datetime.now(timezone.utc).isoformat(),
                },
            )

    async def _post_event(self, run_id: uuid.UUID, sequence: int, event_type: str, **kwargs) -> None:
        """Internal: post a single event to the ingest API."""
        payload = {
            "run_id": str(run_id),
            "sequence": sequence,
            "event_type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **{k: v for k, v in kwargs.items() if v is not None},
        }
        resp = await self._http.post("/ingest/event", json=payload)
        resp.raise_for_status()

    async def aclose(self) -> None:
        await self._http.aclose()
