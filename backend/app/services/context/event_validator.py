"""Validation boundary for the shared NEBULA OS event envelope.

The shared envelope and event documentation do not yet define an event-specific
location for ``real``, ``simulated``, or ``fallback`` classification. This
validator therefore neither infers a mode from ``source`` nor invents a field.
Member 1 and the event-producing module owners need to agree on that mechanism.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from pydantic import ValidationError

from .models import EventEnvelope


class EventValidationError(ValueError):
    """Raised when input does not satisfy the shared event envelope."""


def validate_event(event: Mapping[str, Any] | EventEnvelope) -> EventEnvelope:
    """Validate an event and return a detached envelope model.

    Pydantic's detailed field locations are included in the error message so
    callers can identify missing or malformed envelope fields.
    """

    if isinstance(event, EventEnvelope):
        return event.model_copy(deep=True)
    if not isinstance(event, Mapping):
        raise EventValidationError("Event must be a mapping matching the shared event envelope.")

    try:
        return EventEnvelope.model_validate(event)
    except ValidationError as exc:
        details = "; ".join(
            f"{'.'.join(str(part) for part in issue['loc']) or '<event>'}: {issue['msg']}"
            for issue in exc.errors()
        )
        raise EventValidationError(f"Invalid event envelope: {details}") from exc
