from datetime import datetime, timezone
from uuid import uuid4

import pytest

from backend.app.services.context.event_validator import EventValidationError, validate_event
from backend.app.services.context.models import EventEnvelope


VALID_EVENT = {
    "event_id": "4c15fef8-0749-44f0-9be7-fcd8f53a9247",
    "event_type": "test.status",
    "occurred_at": "2026-12-30T10:00:00+00:00",
    "source": "test-fixture:vision-like",
    "schema_version": "1.0.0",
    "payload": {"fixture_note": "Test-only payload; not an agreed vision contract."},
}


def test_accepts_valid_shared_event_envelope() -> None:
    event = validate_event(VALID_EVENT)

    assert isinstance(event, EventEnvelope)
    assert str(event.event_id) == VALID_EVENT["event_id"]
    assert event.occurred_at.tzinfo is not None
    assert event.source == "test-fixture:vision-like"


def test_rejects_invalid_event_with_clear_field_location() -> None:
    invalid = {**VALID_EVENT, "schema_version": "version-one"}

    with pytest.raises(EventValidationError, match="schema_version"):
        validate_event(invalid)


def test_rejects_missing_required_fields() -> None:
    incomplete = {"event_id": str(uuid4()), "event_type": "test.status"}

    with pytest.raises(EventValidationError) as error:
        validate_event(incomplete)

    message = str(error.value)
    assert "occurred_at" in message
    assert "source" in message
    assert "schema_version" in message
    assert "payload" in message


def test_rejects_naive_timestamps() -> None:
    event = {**VALID_EVENT, "occurred_at": datetime(2026, 12, 30, 10, 0).isoformat()}

    with pytest.raises(EventValidationError, match="timezone offset"):
        validate_event(event)

