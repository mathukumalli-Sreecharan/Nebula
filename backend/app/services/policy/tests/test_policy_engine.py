from datetime import datetime, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from backend.app.services.context.models import ContextSnapshot, EventEnvelope
from backend.app.services.policy.engine import PolicyEngine
from backend.app.services.policy.models import ContextCondition, PolicyDecision, PolicyRule


NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


def make_event(event_type: str, event_id: str) -> EventEnvelope:
    return EventEnvelope(
        event_id=UUID(event_id),
        event_type=event_type,
        occurred_at=NOW,
        source="policy-test-fixture",
        schema_version="1.0.0",
        payload={"fixture_note": "Test-only; not an agreed module payload."},
    )


def make_snapshot(
    *,
    current: tuple[EventEnvelope, ...] = (),
    outdated: tuple[EventEnvelope, ...] = (),
) -> ContextSnapshot:
    return ContextSnapshot(
        current_by_type={event.event_type: event for event in current},
        outdated_events=list(outdated),
        generated_at=NOW,
    )


def rule(
    rule_id: str,
    condition: ContextCondition,
    decision: PolicyDecision,
    *,
    event_type: str | None = None,
    reason: str | None = None,
) -> PolicyRule:
    fields: dict[str, object] = {
        "rule_id": rule_id,
        "condition": condition,
        "decision": decision,
        "reason": reason or f"Rule {rule_id} matched.",
    }
    if event_type is not None:
        fields["event_type"] = event_type
    return PolicyRule.model_validate(fields)


def test_current_context_can_match_explicit_allow_rule() -> None:
    event = make_event("test.ready", "00000000-0000-0000-0000-000000000001")
    engine = PolicyEngine(
        [rule("ready-present", ContextCondition.CURRENT, PolicyDecision.ALLOW, event_type="test.ready")]
    )

    result = engine.evaluate(make_snapshot(current=(event,)))

    assert result.decision is PolicyDecision.ALLOW
    assert result.matched_rule_ids == ("ready-present",)
    assert result.reasons == ("Rule ready-present matched.",)


def test_missing_expected_context_matches_restrict_rule() -> None:
    engine = PolicyEngine(
        [rule("required-context-missing", ContextCondition.MISSING, PolicyDecision.RESTRICT, event_type="test.required")]
    )

    result = engine.evaluate(make_snapshot())

    assert result.decision is PolicyDecision.RESTRICT
    assert result.matched_rule_ids == ("required-context-missing",)


def test_outdated_expected_context_matches_warn_rule() -> None:
    old_event = make_event("test.required", "00000000-0000-0000-0000-000000000002")
    engine = PolicyEngine(
        [rule("required-context-outdated", ContextCondition.OUTDATED, PolicyDecision.WARN, event_type="test.required")]
    )

    result = engine.evaluate(make_snapshot(outdated=(old_event,)))

    assert result.decision is PolicyDecision.WARN
    assert result.matched_rule_ids == ("required-context-outdated",)
    assert "required-context-outdated" in result.reasons[0]


def test_empty_context_without_matching_rule_warns_as_insufficient() -> None:
    result = PolicyEngine().evaluate(make_snapshot())

    assert result.decision is PolicyDecision.WARN
    assert result.matched_rule_ids == ()
    assert "insufficient" in result.reasons[0]


def test_multiple_matching_rules_are_reported_and_restrict_wins() -> None:
    event = make_event("test.signal", "00000000-0000-0000-0000-000000000003")
    engine = PolicyEngine(
        [
            rule("signal-observed", ContextCondition.CURRENT, PolicyDecision.WARN, event_type="test.signal"),
            rule("signal-requires-review", ContextCondition.CURRENT, PolicyDecision.RESTRICT, event_type="test.signal"),
        ]
    )

    result = engine.evaluate(make_snapshot(current=(event,)))

    assert result.decision is PolicyDecision.RESTRICT
    assert result.matched_rule_ids == ("signal-observed", "signal-requires-review")
    assert len(result.reasons) == 2


def test_invalid_rule_and_snapshot_inputs_are_rejected() -> None:
    with pytest.raises(ValidationError):
        PolicyRule.model_validate(
            {
                "rule_id": "missing-type",
                "condition": ContextCondition.CURRENT,
                "decision": PolicyDecision.ALLOW,
                "reason": "Event type must be explicit.",
            }
        )

    with pytest.raises(TypeError, match="ContextSnapshot"):
        PolicyEngine().evaluate({})  # type: ignore[arg-type]
