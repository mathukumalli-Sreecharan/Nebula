"""Public coordinator for deterministic policy evaluation."""

from __future__ import annotations

from collections.abc import Iterable

from backend.app.services.context.models import ContextSnapshot

from .evaluator import PolicyEvaluator
from .models import PolicyEvaluationResult, PolicyRule


class PolicyEngine:
    """Evaluate a supplied snapshot against the caller's explicit policy rules."""

    def __init__(self, rules: Iterable[PolicyRule] = ()) -> None:
        self._evaluator = PolicyEvaluator(rules)

    def evaluate(self, snapshot: ContextSnapshot) -> PolicyEvaluationResult:
        """Return structured decision data for ``snapshot``."""

        return self._evaluator.evaluate(snapshot)
