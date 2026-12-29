"""Validated event and context state models for the Context Engine foundation."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EventEnvelope(BaseModel):
    """The shared event envelope, represented without module-specific assumptions."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    event_id: UUID
    event_type: str = Field(min_length=1)
    occurred_at: datetime
    source: str = Field(min_length=1)
    schema_version: str = Field(pattern=r"^[0-9]+\.[0-9]+\.[0-9]+$")
    correlation_id: str | None = None
    payload: dict[str, Any]

    @field_validator("event_type", "source")
    @classmethod
    def values_must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("must not be blank")
        return cleaned

    @field_validator("occurred_at")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("must include a timezone offset")
        return value


class ContextSnapshot(BaseModel):
    """Current event context plus events that should no longer be treated as current."""

    model_config = ConfigDict(frozen=True)

    current_by_type: dict[str, EventEnvelope] = Field(default_factory=dict)
    outdated_events: list[EventEnvelope] = Field(default_factory=list)
    generated_at: datetime

    @field_validator("generated_at")
    @classmethod
    def generated_at_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("must include a timezone offset")
        return value
