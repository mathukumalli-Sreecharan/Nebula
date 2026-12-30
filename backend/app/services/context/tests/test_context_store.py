from datetime import datetime, timedelta, timezone

import pytest

from backend.app.services.context.context_store import ContextStore
from backend.app.services.context.event_validator import EventValidationError


BASE_EVENT = {
    "event_id": "4c15fef8-0749-44f0-9be7-fcd8f53a9247",
    "event_type": "test.status",
    "occurred_at": "2026-12-30T12:00:00+00:00",
    "source": "test-fixture:store",
    "schema_version": "1.0.0",
    "payload": {"fixture_note": "Test-only; not an agreed module payload."},
}


def test_store_validates_and_updates_context_for_multiple_events() -> None:
    times = iter(
        [
            datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
            datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
            datetime(2026, 12, 30, 12, 0, 1, tzinfo=timezone.utc),
        ]
    )
    store = ContextStore(stale_after=timedelta(minutes=5), clock=lambda: next(times))
    next_event = {
        **BASE_EVENT,
        "event_id": "0c3a56b0-c664-45e6-9425-99cf80eae9c9",
        "occurred_at": "2026-12-30T12:00:01+00:00",
        "source": "test-fixture:later",
    }

    first_snapshot = store.ingest(BASE_EVENT)
    second_snapshot = store.ingest(next_event)

    assert first_snapshot.current_by_type["test.status"].source == "test-fixture:store"
    latest = second_snapshot.current_by_type["test.status"]
    assert latest.source == "test-fixture:later"
    assert latest.occurred_at == datetime(2026, 12, 30, 12, 0, 1, tzinfo=timezone.utc)
    assert str(second_snapshot.outdated_events[0].event_id) == BASE_EVENT["event_id"]


def test_store_rejects_invalid_event_before_changing_state() -> None:
    store = ContextStore(stale_after=timedelta(minutes=5), clock=lambda: datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc))
    before = store.snapshot

    with pytest.raises(EventValidationError, match="Invalid event envelope"):
        store.ingest({"event_type": "missing.required.fields"})

    assert store.snapshot == before


def test_store_uses_explicit_freshness_window_and_clock() -> None:
    now = datetime(2026, 12, 30, 12, 10, tzinfo=timezone.utc)
    stale_event = {
        **BASE_EVENT,
        "occurred_at": (now - timedelta(minutes=6)).isoformat(),
    }
    store = ContextStore(
        stale_after=timedelta(minutes=5),
        clock=lambda: now,
    )

    snapshot = store.ingest(stale_event)

    assert snapshot.current_by_type == {}
    assert len(snapshot.outdated_events) == 1
    assert snapshot.outdated_events[0].source == "test-fixture:store"


def test_store_snapshot_is_detached_from_internal_state() -> None:
    store = ContextStore(stale_after=timedelta(minutes=5), clock=lambda: datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc))
    store.ingest(BASE_EVENT)
    returned = store.snapshot
    returned.current_by_type.clear()

    assert "test.status" in store.snapshot.current_by_type


