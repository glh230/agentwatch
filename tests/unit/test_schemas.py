"""Unit tests for Pydantic schemas."""
import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.api.models.schemas import (
    IngestEventCreate,
    IngestRunCreate,
    IngestRunUpdate,
    RunStatus,
    EventType,
)


class TestIngestRunCreate:
    def test_defaults(self):
        payload = IngestRunCreate()
        assert payload.external_id is None
        assert payload.agent_name is None
        assert isinstance(payload.started_at, datetime)

    def test_with_data(self):
        payload = IngestRunCreate(
            external_id="run-001",
            agent_name="my-agent",
            input_payload={"query": "hello"},
        )
        assert payload.external_id == "run-001"
        assert payload.input_payload == {"query": "hello"}


class TestIngestEventCreate:
    def test_valid_event(self):
        run_id = uuid.uuid4()
        event = IngestEventCreate(
            run_id=run_id,
            sequence=0,
            event_type=EventType.llm_call,
            name="gpt-4o",
            tokens_used=100,
            cost_usd=0.002,
        )
        assert event.run_id == run_id
        assert event.event_type == EventType.llm_call
        assert event.tokens_used == 100

    def test_negative_tokens_rejected(self):
        with pytest.raises(ValidationError):
            IngestEventCreate(
                run_id=uuid.uuid4(),
                sequence=0,
                event_type=EventType.tool_call,
                tokens_used=-1,
            )

    def test_negative_sequence_rejected(self):
        with pytest.raises(ValidationError):
            IngestEventCreate(
                run_id=uuid.uuid4(),
                sequence=-1,
                event_type=EventType.message,
            )


class TestIngestRunUpdate:
    def test_valid_update(self):
        update = IngestRunUpdate(status=RunStatus.success, total_tokens=500, total_cost_usd=0.01)
        assert update.status == RunStatus.success
        assert update.total_tokens == 500

    def test_failed_status(self):
        update = IngestRunUpdate(status=RunStatus.failed, error="Timeout")
        assert update.status == RunStatus.failed
        assert update.error == "Timeout"
