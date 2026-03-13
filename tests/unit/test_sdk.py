"""Unit tests for the Python SDK client."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import uuid
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.asyncio
async def test_agent_run_tracks_sequence():
    from src.sdk.client import AgentRun, AgentWatchClient

    mock_client = MagicMock()
    mock_client._post_event = AsyncMock()

    run = AgentRun(mock_client, uuid.uuid4(), "test-agent")
    assert run._sequence == 0

    await run.record_message("Hello")
    assert run._sequence == 1

    await run.record_message("World")
    assert run._sequence == 2

    assert mock_client._post_event.call_count == 2


@pytest.mark.asyncio
async def test_agent_run_accumulates_tokens():
    from src.sdk.client import AgentRun

    mock_client = MagicMock()
    mock_client._post_event = AsyncMock()

    run = AgentRun(mock_client, uuid.uuid4(), "test-agent")
    await run.record_llm_call("gpt-4o", tokens=100, cost_usd=0.002)
    await run.record_llm_call("gpt-4o", tokens=200, cost_usd=0.004)

    assert run._total_tokens == 300
    assert abs(run._total_cost - 0.006) < 1e-9
