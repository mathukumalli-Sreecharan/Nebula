"""Deterministic evaluation of explicit rules against a ContextSnapshot."""

from __future__ import annotations

from collections.abc import Iterable

from backend.app.services.context.models import ContextSnapshot

from .models import ContextCondition, PolicyDecision, PolicyEvaluationResult, PolicyRule


_DECISION_PRIORITY = {
    PolicyDecision.ALLOW: 0,
    PolicyDecision.WARN: 1,
    PolicyDecision.RESTRICT: 2,
}


class PolicyEvaluator:
    """Evaluate all supplied rules and combine matching outcomes predictably."""

    def __init__(self, rules: Iterable[PolicyRule]) -> None:
        self._rules = tuple(rules)
        if not all(isinstance(rule, PolicyRule) for rule in self._rules):
            raise TypeError("rules must contain only PolicyRule instances")

    def evaluate(self, snapshot: ContextSnapshot) -> PolicyEvaluationResult:
        """Return the highest-priority matching decision, or WARN if none match."""

        if not isinstance(snapshot, ContextSnapshot):
            raise TypeError("snapshot must be a ContextSnapshot")

        matched = tuple(rule for rule in self._rules if self._matches(rule, snapshot))
        if not matched:
            return PolicyEvaluationResult(
                decision=PolicyDecision.WARN,
                reasons=(
                    "No policy rule matched; available context is insufficient to establish ALLOW.",
                ),
            )

        decision = max((rule.decision for rule in matched), key=_DECISION_PRIORITY.__getitem__)
        return PolicyEvaluationResult(
            decision=decision,
            matched_rule_ids=tuple(rule.rule_id for rule in matched),
            reasons=tuple(rule.reason for rule in matched),
        )

    @staticmethod
    def _matches(rule: PolicyRule, snapshot: ContextSnapshot) -> bool:
        if rule.condition is ContextCondition.EMPTY:
            return not snapshot.current_by_type

        assert rule.event_type is not None  # Enforced by PolicyRule validation.
        is_current = rule.event_type in snapshot.current_by_type
        has_outdated = any(event.event_type == rule.event_type for event in snapshot.outdated_events)

        if rule.condition is ContextCondition.CURRENT:
            return is_current
        if rule.condition is ContextCondition.MISSING:
            return not is_current and not has_outdated
        if rule.condition is ContextCondition.OUTDATED:
            return not is_current and has_outdated
        return False
