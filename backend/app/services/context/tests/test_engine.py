from datetime import datetime, timedelta, timezone

import pytest

from backend.app.services.context.engine import ContextEngine
from backend.app.services.context.event_validator import EventValidationError


BASE_TIME = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


def make_event(
    event_id: str,
    *,
    event_type: str,
    occurred_at: datetime,
    source: str,
) -> dict[str, object]:
    return {
        "event_id": event_id,
        "event_type": event_type,
        "occurred_at": occurred_at.isoformat(),
        "source": source,
        "schema_version": "1.0.0",
        "payload": {"fixture_note": "Coordinator test fixture; not an agreed module payload."},
    }


def test_valid_ingestion_returns_updated_context() -> None:
    engine = ContextEngine(
        stale_after=timedelta(minutes=5),
        clock=lambda: BASE_TIME,
    )
    event = make_event(
        "00000000-0000-0000-0000-000000000001",
        event_type="test.status",
        occurred_at=BASE_TIME,
        source="fixture:coordinator",
    )

    snapshot = engine.ingest(event)

    assert snapshot.current_by_type["test.status"].source == "fixture:coordinator"
    assert snapshot.current_by_type["test.status"].occurred_at == BASE_TIME
    assert snapshot.generated_at == BASE_TIME


def test_invalid_ingestion_propagates_validation_error_without_storing_event() -> None:
    engine = ContextEngine(
        stale_after=timedelta(minutes=5),
        clock=lambda: BASE_TIME,
    )
    before = engine.snapshot

    with pytest.raises(EventValidationError, match="Invalid event envelope"):
        engine.ingest({"event_type": "missing-required-fields"})

    assert engine.snapshot == before


def test_multiple_events_update_context_across_event_types() -> None:
    times = iter([BASE_TIME, BASE_TIME, BASE_TIME + timedelta(seconds=1)])
    engine = ContextEngine(
        stale_after=timedelta(minutes=5),
        clock=lambda: next(times),
    )
    first = make_event(
        "00000000-0000-0000-0000-000000000002",
        event_type="test.first",
        occurred_at=BASE_TIME,
        source="fixture:first",
    )
    second = make_event(
        "00000000-0000-0000-0000-000000000003",
        event_type="test.second",
        occurred_at=BASE_TIME + timedelta(seconds=1),
        source="fixture:second",
    )

    engine.ingest(first)
    snapshot = engine.ingest(second)

    assert set(snapshot.current_by_type) == {"test.first", "test.second"}
    assert snapshot.current_by_type["test.first"].source == "fixture:first"
    assert snapshot.current_by_type["test.second"].source == "fixture:second"


def test_new_event_preserves_existing_context_and_prior_snapshot() -> None:
    times = iter([BASE_TIME, BASE_TIME, BASE_TIME + timedelta(seconds=1)])
    engine = ContextEngine(
        stale_after=timedelta(minutes=5),
        clock=lambda: next(times),
    )
    existing = make_event(
        "00000000-0000-0000-0000-000000000004",
        event_type="test.existing",
        occurred_at=BASE_TIME,
        source="fixture:existing",
    )
    addition = make_event(
        "00000000-0000-0000-0000-000000000005",
        event_type="test.new",
        occurred_at=BASE_TIME + timedelta(seconds=1),
        source="fixture:new",
    )

    prior_snapshot = engine.ingest(existing)
    updated_snapshot = engine.ingest(addition)

    assert set(prior_snapshot.current_by_type) == {"test.existing"}
    assert set(updated_snapshot.current_by_type) == {"test.existing", "test.new"}
    assert updated_snapshot.current_by_type["test.existing"].event_id == prior_snapshot.current_by_type[
        "test.existing"
    ].event_id
