"""Explicitly declared, generic rules for ContextSnapshot evaluation."""

from __future__ import annotations

from .models import ContextCondition, PolicyDecision, PolicyRule


# This module intentionally defines no domain event names or payload thresholds.
# Owners supply event types only after their event-specific contracts are agreed.
__all__ = ["ContextCondition", "PolicyDecision", "PolicyRule"]
