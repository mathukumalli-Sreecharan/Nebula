from datetime import datetime, timedelta, timezone
from collections.abc import Mapping
from typing import Any
from uuid import UUID

import pytest

from backend.app.services.context.engine import ContextEngine
from backend.app.services.context.event_validator import EventValidationError
from backend.app.services.context.models import ContextSnapshot, EventEnvelope
from backend.app.services.intelligence_layer import IntelligenceLayer, IntelligenceLayerResult
from backend.app.services.policy.engine import PolicyEngine
from backend.app.services.policy.models import (
    ContextCondition,
    PolicyDecision,
    PolicyEvaluationResult,
    PolicyRule,
)
from backend.app.services.resource.manager import ResourceManager
from backend.app.services.resource.models import (
    BatteryReadings,
    MemoryUsage,
    MetricState,
    MetricValue,
    ResourceMetrics,
    ResourceSnapshot,
    ResourceStatus,
    ResourceThresholds,
)
from backend.app.services.resource.monitor import ResourceMonitor


NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


def make_context_snapshot() -> ContextSnapshot:
    event = EventEnvelope(
        event_id=UUID("bafbf4bc-2f37-4990-b817-46390ec74d25"),
        event_type="test.fixture",
        occurred_at=NOW,
        source="test-fixture",
        schema_version="1.0.0",
        payload={"note": "Coordinator fixture only."},
    )
    return ContextSnapshot(current_by_type={event.event_type: event}, generated_at=NOW)


def make_resource_snapshot() -> ResourceSnapshot:
    return ResourceSnapshot(
        metrics=ResourceMetrics(
            collected_at=NOW,
            cpu_utilization=MetricValue[float](state=MetricState.MEASURED, value=21.0),
            memory=MetricValue(state=MetricState.UNAVAILABLE, detail="test fixture"),
            gpu_utilization=MetricValue(state=MetricState.UNAVAILABLE, detail="test fixture"),
            gpu_memory=MetricValue(state=MetricState.UNAVAILABLE, detail="test fixture"),
            battery=MetricValue(
                state=MetricState.MEASURED,
                value=BatteryReadings(
                    level_percent=70,
                    charging=MetricValue[bool](state=MetricState.MEASURED, value=False),
                ),
            ),
        ),
        status=ResourceStatus.PARTIAL,
        recommendations=("Fixture recommendation.",),
    )


class FakeContextEngine:
    def __init__(self, snapshot: ContextSnapshot, calls: list[str] | None = None) -> None:
        self.snapshot = snapshot
        self.calls = calls if calls is not None else []
        self.received_event: Mapping[str, Any] | None = None

    def ingest(self, event: Mapping[str, Any]) -> ContextSnapshot:
        self.calls.append("context")
        self.received_event = event
        return self.snapshot


class FakePolicyEngine:
    def __init__(self, result: PolicyEvaluationResult, calls: list[str] | None = None) -> None:
        self.result = result
        self.calls = calls if calls is not None else []
        self.received_snapshot: ContextSnapshot | None = None

    def evaluate(self, snapshot: ContextSnapshot) -> PolicyEvaluationResult:
        self.calls.append("policy")
        self.received_snapshot = snapshot
        return self.result


class FakeResourceManager:
    def __init__(self, result: ResourceSnapshot, calls: list[str] | None = None) -> None:
        self.result = result
        self.calls = calls if calls is not None else []

    def collect(self) -> ResourceSnapshot:
        self.calls.append("resource")
        return self.result


class FailingResourceManager:
    def collect(self) -> ResourceSnapshot:
        raise RuntimeError("resource provider failed")


def test_successful_processing_preserves_all_three_module_outputs() -> None:
    context = make_context_snapshot()
    policy = PolicyEvaluationResult(
        decision=PolicyDecision.WARN,
        matched_rule_ids=("test-rule",),
        reasons=("Test policy result.",),
    )
    resources = make_resource_snapshot()
    calls: list[str] = []
    context_engine = FakeContextEngine(context, calls)
    policy_engine = FakePolicyEngine(policy, calls)
    resource_manager = FakeResourceManager(resources, calls)
    event = {"event_type": "fixture"}
    layer = IntelligenceLayer(context_engine, policy_engine, resource_manager)  # type: ignore[arg-type]

    result = layer.process_event(event)

    assert isinstance(result, IntelligenceLayerResult)
    assert result.context == context
    assert result.policy == policy
    assert result.resources == resources
    assert calls == ["context", "policy", "resource"]
    assert context_engine.received_event is event


def test_context_snapshot_is_passed_directly_to_policy() -> None:
    context = make_context_snapshot()
    calls: list[str] = []
    policy_engine = FakePolicyEngine(
        PolicyEvaluationResult(decision=PolicyDecision.ALLOW),
        calls,
    )
    layer = IntelligenceLayer(
        FakeContextEngine(context, calls),  # type: ignore[arg-type]
        policy_engine,  # type: ignore[arg-type]
        FakeResourceManager(make_resource_snapshot(), calls),  # type: ignore[arg-type]
    )

    layer.process_event({"event_type": "fixture"})

    assert policy_engine.received_snapshot is context


def test_resource_manager_is_called_independently_after_policy() -> None:
    calls: list[str] = []
    layer = IntelligenceLayer(
        FakeContextEngine(make_context_snapshot(), calls),  # type: ignore[arg-type]
        FakePolicyEngine(PolicyEvaluationResult(decision=PolicyDecision.ALLOW), calls),  # type: ignore[arg-type]
        FakeResourceManager(make_resource_snapshot(), calls),  # type: ignore[arg-type]
    )

    layer.process_event({"event_type": "fixture"})

    assert calls.count("resource") == 1
    assert calls == ["context", "policy", "resource"]


def test_invalid_event_error_propagates_before_other_components_run() -> None:
    context_engine = ContextEngine(stale_after=timedelta(minutes=1), clock=lambda: NOW)
    calls: list[str] = []
    layer = IntelligenceLayer(
        context_engine,
        FakePolicyEngine(PolicyEvaluationResult(decision=PolicyDecision.ALLOW), calls),  # type: ignore[arg-type]
        FakeResourceManager(make_resource_snapshot(), calls),  # type: ignore[arg-type]
    )

    with pytest.raises(EventValidationError):
        layer.process_event({"event_type": "missing-required-envelope-fields"})

    assert calls == []


def test_resource_monitoring_failure_propagates() -> None:
    calls: list[str] = []
    layer = IntelligenceLayer(
        FakeContextEngine(make_context_snapshot(), calls),  # type: ignore[arg-type]
        FakePolicyEngine(PolicyEvaluationResult(decision=PolicyDecision.ALLOW), calls),  # type: ignore[arg-type]
        FailingResourceManager(),  # type: ignore[arg-type]
    )

    with pytest.raises(RuntimeError, match="resource provider failed"):
        layer.process_event({"event_type": "fixture"})

    assert calls == ["context", "policy"]


def test_constructor_keeps_injected_dependencies() -> None:
    context_engine = FakeContextEngine(make_context_snapshot())
    policy_engine = FakePolicyEngine(PolicyEvaluationResult(decision=PolicyDecision.ALLOW))
    resource_manager = FakeResourceManager(make_resource_snapshot())
    layer = IntelligenceLayer(
        context_engine,  # type: ignore[arg-type]
        policy_engine,  # type: ignore[arg-type]
        resource_manager,  # type: ignore[arg-type]
    )

    result = layer.process_event({"event_type": "fixture"})

    assert result.context == context_engine.snapshot
    assert policy_engine.received_snapshot is context_engine.snapshot
    assert result.resources == resource_manager.result



class FixedSystemProvider:
    def cpu_utilization_percent(self) -> float:
        return 20.0

    def memory_usage(self) -> MemoryUsage:
        return MemoryUsage(
            total_bytes=1000,
            used_bytes=300,
            available_bytes=700,
            utilization_percent=30.0,
        )

    def battery_readings(self) -> BatteryReadings | None:
        return None


def test_actual_modules_compose_end_to_end_with_injected_resource_provider() -> None:
    context_engine = ContextEngine(stale_after=timedelta(minutes=5), clock=lambda: NOW)
    policy_engine = PolicyEngine(
        [
            PolicyRule(
                rule_id="fixture-current",
                condition=ContextCondition.CURRENT,
                decision=PolicyDecision.ALLOW,
                reason="The test fixture event is current.",
                event_type="test.status",
            )
        ]
    )
    resource_manager = ResourceManager(
        thresholds=ResourceThresholds(cpu_high_percent=80, memory_high_percent=80),
        monitor=ResourceMonitor(system_provider=FixedSystemProvider(), clock=lambda: NOW),
    )
    layer = IntelligenceLayer(context_engine, policy_engine, resource_manager)
    event = {
        "event_id": "94422479-6377-4a58-9fef-ce168b380d20",
        "event_type": "test.status",
        "occurred_at": NOW.isoformat(),
        "source": "test-fixture",
        "schema_version": "1.0.0",
        "payload": {"fixture_note": "Test-only payload."},
    }

    result = layer.process_event(event)

    assert result.context.current_by_type["test.status"].source == "test-fixture"
    assert result.policy.decision is PolicyDecision.ALLOW
    assert result.policy.matched_rule_ids == ("fixture-current",)
    assert result.resources.metrics.cpu_utilization.value == 20.0
    assert result.resources.status is ResourceStatus.PARTIAL
