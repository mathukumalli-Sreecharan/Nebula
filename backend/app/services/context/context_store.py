"""Explicitly owned in-memory context state for one Context Engine instance."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from .context_builder import ContextBuilder
from .event_validator import validate_event
from .models import ContextSnapshot, EventEnvelope


class ContextStore:
    """Validate and apply events to an instance-local context snapshot.

    No module-global state is used. The optional clock makes the store
    deterministic in tests and allows callers to supply a controlled clock.
    """

    def __init__(
        self,
        *,
        stale_after: timedelta,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._builder = ContextBuilder(stale_after=stale_after)
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        initial_time = self._clock()
        if initial_time.tzinfo is None or initial_time.utcoffset() is None:
            raise ValueError("clock must return a timezone-aware datetime")
        self._snapshot = ContextSnapshot(generated_at=initial_time)

    @property
    def snapshot(self) -> ContextSnapshot:
        """Return a deep copy so callers cannot mutate the store's state."""

        return self._snapshot.model_copy(deep=True)

    def ingest(self, event: Mapping[str, Any] | EventEnvelope) -> ContextSnapshot:
        """Validate one structured event, update context, and return a snapshot."""

        validated_event = validate_event(event)
        now = self._clock()
        self._snapshot = self._builder.update(self._snapshot, validated_event, now=now)
        return self.snapshot

