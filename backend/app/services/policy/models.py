"""Typed models used by the independent Policy Engine."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PolicyDecision(str, Enum):
    """Proposed outcomes for policy evaluation; they do not control hardware."""

    ALLOW = "ALLOW"
    WARN = "WARN"
    RESTRICT = "RESTRICT"


class ContextCondition(str, Enum):
    """Context envelope conditions supported by the initial generic rule set."""

    CURRENT = "CURRENT"
    MISSING = "MISSING"
    OUTDATED = "OUTDATED"
    EMPTY = "EMPTY"


class PolicyRule(BaseModel):
    """An explicit rule over event-type presence, with a declared outcome/reason."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    rule_id: str = Field(min_length=1)
    condition: ContextCondition
    decision: PolicyDecision
    reason: str = Field(min_length=1)
    event_type: str | None = None

    @model_validator(mode="after")
    def validate_condition_arguments(self) -> PolicyRule:
        if self.rule_id != self.rule_id.strip():
            raise ValueError("rule_id must not have leading or trailing whitespace")
        if not self.reason.strip():
            raise ValueError("reason must not be blank")
        if self.condition is ContextCondition.EMPTY:
            if self.event_type is not None:
                raise ValueError("event_type must be omitted for the EMPTY condition")
        elif self.event_type is None or not self.event_type.strip():
            raise ValueError("event_type is required for this condition")
        elif self.event_type != self.event_type.strip():
            raise ValueError("event_type must not have leading or trailing whitespace")
        return self


class PolicyEvaluationResult(BaseModel):
    """Decision plus the explicit rules and explanations that produced it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    decision: PolicyDecision
    matched_rule_ids: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()

