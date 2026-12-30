"""Coordinator for validation and instance-local Context Engine updates."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any, Callable

from .context_store import ContextStore
from .event_validator import validate_event
from .models import ContextSnapshot


class ContextEngine:
    """Coordinate event validation and context storage.

    A freshness window is required and passed to the existing ContextStore,
    which owns the ContextBuilder and applies updates with its configured clock.
    Supplying a clock keeps ingestion deterministic in tests.
    """

    def __init__(
        self,
        *,
        stale_after: timedelta,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._store = ContextStore(stale_after=stale_after, clock=clock)

    @property
    def snapshot(self) -> ContextSnapshot:
        """Return the current detached context snapshot."""

        return self._store.snapshot

    def ingest(self, event: Mapping[str, Any]) -> ContextSnapshot:
        """Validate and ingest one event mapping, returning the updated context."""

        validated_event = validate_event(event)
        # ContextStore's existing interface invokes its ContextBuilder and keeps
        # its own validation boundary; pass the validated model through unchanged.
        return self._store.ingest(validated_event)
