"""Pure, deterministic updates to the Context Engine's current snapshot."""

from __future__ import annotations

from datetime import datetime, timedelta

from .models import ContextSnapshot, EventEnvelope


class ContextBuilder:
    """Build a new snapshot from one event without mutating the prior snapshot.

    ``stale_after`` is required because valid freshness windows depend on event
    contracts that have not been agreed. Callers must choose a window explicitly.
    Older arrivals for the same event type are also marked outdated.
    """

    def __init__(self, *, stale_after: timedelta) -> None:
        if stale_after < timedelta(0):
            raise ValueError("stale_after must be zero or greater")
        self._stale_after = stale_after

    def update(
        self,
        snapshot: ContextSnapshot,
        event: EventEnvelope,
        *,
        now: datetime,
    ) -> ContextSnapshot:
        """Return context after applying ``event`` at the timezone-aware time ``now``."""

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("now must be timezone-aware")

        current = {
            event_type: stored_event.model_copy(deep=True)
            for event_type, stored_event in snapshot.current_by_type.items()
        }
        outdated = [stored_event.model_copy(deep=True) for stored_event in snapshot.outdated_events]

        expired_types = [
            event_type
            for event_type, stored_event in current.items()
            if now - stored_event.occurred_at > self._stale_after
        ]
        for event_type in expired_types:
            outdated.append(current.pop(event_type))

        incoming = event.model_copy(deep=True)
        if self._is_outdated(incoming, now):
            outdated.append(incoming)
        else:
            previous = current.get(incoming.event_type)
            if previous is None:
                current[incoming.event_type] = incoming
            elif incoming.event_id == previous.event_id:
                # Duplicate delivery is idempotent.
                pass
            elif self._comes_after(incoming, previous):
                outdated.append(previous)
                current[incoming.event_type] = incoming
            else:
                outdated.append(incoming)

        return ContextSnapshot(
            current_by_type=current,
            outdated_events=outdated,
            generated_at=now,
        )

    def _is_outdated(self, event: EventEnvelope, now: datetime) -> bool:
        return now - event.occurred_at > self._stale_after

    @staticmethod
    def _comes_after(candidate: EventEnvelope, previous: EventEnvelope) -> bool:
        if candidate.occurred_at != previous.occurred_at:
            return candidate.occurred_at > previous.occurred_at
        # A stable tie-break keeps equal-time events deterministic regardless of arrival order.
        return str(candidate.event_id) > str(previous.event_id)
