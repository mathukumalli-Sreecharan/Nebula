"""Dependency-injected coordinator for the Member 4 Intelligence Layer."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel, ConfigDict

from backend.app.services.context.engine import ContextEngine
from backend.app.services.context.models import ContextSnapshot
from backend.app.services.policy.engine import PolicyEngine
from backend.app.services.policy.models import PolicyEvaluationResult
from backend.app.services.resource.manager import ResourceManager
from backend.app.services.resource.models import ResourceSnapshot


class IntelligenceLayerResult(BaseModel):
    """Unmodified outputs from context, policy, and resource components."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    context: ContextSnapshot
    policy: PolicyEvaluationResult
    resources: ResourceSnapshot


class IntelligenceLayer:
    """Coordinate context ingestion, policy evaluation, and resource collection."""

    def __init__(
        self,
        context_engine: ContextEngine,
        policy_engine: PolicyEngine,
        resource_manager: ResourceManager,
    ) -> None:
        self._context_engine = context_engine
        self._policy_engine = policy_engine
        self._resource_manager = resource_manager

    def process_event(self, event: Mapping[str, Any]) -> IntelligenceLayerResult:
        """Process one event and return each module's result without reinterpretation."""

        context = self._context_engine.ingest(event)
        policy = self._policy_engine.evaluate(context)
        resources = self._resource_manager.collect()
        return IntelligenceLayerResult(
            context=context,
            policy=policy,
            resources=resources,
        )
