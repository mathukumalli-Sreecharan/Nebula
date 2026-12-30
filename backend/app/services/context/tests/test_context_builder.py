from datetime import datetime, timedelta, timezone
from uuid import UUID

from backend.app.services.context.context_builder import ContextBuilder
from backend.app.services.context.models import ContextSnapshot, EventEnvelope


NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


def make_event(
    event_id: str,
    *,
    event_type: str = "test.status",
    occurred_at: datetime = NOW,
    source: str = "test-fixture:context",
    payload: dict[str, object] | None = None,
) -> EventEnvelope:
    return EventEnvelope(
        event_id=UUID(event_id),
        event_type=event_type,
        occurred_at=occurred_at,
        source=source,
        schema_version="1.0.0",
        payload=payload or {"fixture_note": "Test-only; not an agreed module payload."},
    )


def test_multiple_events_update_context_and_preserve_sources_and_timestamps() -> None:
    builder = ContextBuilder(stale_after=timedelta(minutes=5))
    initial = ContextSnapshot(generated_at=NOW)
    first = make_event("00000000-0000-0000-0000-000000000001", source="fixture:one")
    second_time = NOW + timedelta(seconds=10)
    second = make_event(
        "00000000-0000-0000-0000-000000000002",
        occurred_at=second_time,
        source="fixture:two",
        payload={"fixture_note": "second test event"},
    )

    after_first = builder.update(initial, first, now=NOW)
    after_second = builder.update(after_first, second, now=second_time)

    assert after_second.current_by_type["test.status"].event_id == second.event_id
    assert after_second.current_by_type["test.status"].source == "fixture:two"
    assert after_second.current_by_type["test.status"].occurred_at == second_time
    assert [event.event_id for event in after_second.outdated_events] == [first.event_id]


def test_older_arrival_is_outdated_and_does_not_replace_current() -> None:
    builder = ContextBuilder(stale_after=timedelta(minutes=5))
    newer = make_event("00000000-0000-0000-0000-000000000003")
    older_time = NOW - timedelta(seconds=30)
    older = make_event(
        "00000000-0000-0000-0000-000000000004",
        occurred_at=older_time,
        source="fixture:late-arrival",
    )

    snapshot = builder.update(ContextSnapshot(generated_at=NOW), newer, now=NOW)
    snapshot = builder.update(snapshot, older, now=NOW)

    assert snapshot.current_by_type["test.status"].event_id == newer.event_id
    assert snapshot.outdated_events[-1].source == "fixture:late-arrival"
    assert snapshot.outdated_events[-1].occurred_at == older_time


def test_age_expiration_moves_event_out_of_current_context() -> None:
    builder = ContextBuilder(stale_after=timedelta(minutes=5))
    event_time = NOW - timedelta(minutes=5, seconds=1)
    event = make_event("00000000-0000-0000-0000-000000000005", occurred_at=event_time)

    snapshot = builder.update(ContextSnapshot(generated_at=NOW), event, now=NOW)

    assert "test.status" not in snapshot.current_by_type
    assert snapshot.outdated_events[0].event_id == event.event_id


def test_unknown_event_type_is_kept_without_type_specific_assumptions() -> None:
    builder = ContextBuilder(stale_after=timedelta(minutes=5))
    unknown = make_event(
        "00000000-0000-0000-0000-000000000006",
        event_type="unregistered.future.event",
    )

    snapshot = builder.update(ContextSnapshot(generated_at=NOW), unknown, now=NOW)

    assert snapshot.current_by_type["unregistered.future.event"].event_id == unknown.event_id

