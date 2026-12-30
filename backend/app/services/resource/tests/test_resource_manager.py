from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from backend.app.services.resource.manager import ResourceManager
from backend.app.services.resource.models import (
    BatteryReadings,
    GpuMemoryUsage,
    MemoryUsage,
    MetricValue,
    MetricState,
    ResourceStatus,
    ResourceThresholds,
)
from backend.app.services.resource.monitor import ResourceMonitor


NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


class FakeSystemProvider:
    def __init__(
        self,
        *,
        cpu: float = 25.0,
        memory_percent: float = 40.0,
        battery: BatteryReadings | None = BatteryReadings(
            level_percent=72.0,
            charging=MetricValue[bool](state=MetricState.MEASURED, value=True),
        ),
        cpu_error: Exception | None = None,
        memory_error: Exception | None = None,
        battery_error: Exception | None = None,
    ) -> None:
        self.cpu = cpu
        self.memory_percent = memory_percent
        self.battery = battery
        self.cpu_error = cpu_error
        self.memory_error = memory_error
        self.battery_error = battery_error

    def cpu_utilization_percent(self) -> float:
        if self.cpu_error:
            raise self.cpu_error
        return self.cpu

    def memory_usage(self) -> MemoryUsage:
        if self.memory_error:
            raise self.memory_error
        total = 16 * 1024**3
        used = int(total * self.memory_percent / 100)
        return MemoryUsage(
            total_bytes=total,
            used_bytes=used,
            available_bytes=total - used,
            utilization_percent=self.memory_percent,
        )

    def battery_readings(self) -> BatteryReadings | None:
        if self.battery_error:
            raise self.battery_error
        return self.battery


class FakeGpuProvider:
    def utilization_percent(self) -> float:
        return 10.0

    def memory_usage(self) -> GpuMemoryUsage:
        return GpuMemoryUsage(total_bytes=8_000, used_bytes=2_000, available_bytes=6_000)


def make_manager(
    provider: FakeSystemProvider,
    *,
    gpu_provider: FakeGpuProvider | None = None,
) -> ResourceManager:
    monitor = ResourceMonitor(
        system_provider=provider,
        gpu_provider=gpu_provider,
        clock=lambda: NOW,
    )
    return ResourceManager(
        thresholds=ResourceThresholds(cpu_high_percent=80, memory_high_percent=80),
        monitor=monitor,
    )


def test_normal_usage_returns_actual_structured_metrics() -> None:
    snapshot = make_manager(FakeSystemProvider(), gpu_provider=FakeGpuProvider()).collect()

    assert snapshot.status is ResourceStatus.NORMAL
    assert snapshot.metrics.cpu_utilization.state is MetricState.MEASURED
    assert snapshot.metrics.cpu_utilization.value == 25.0
    assert snapshot.metrics.memory.value is not None
    assert snapshot.metrics.memory.value.total_bytes == 16 * 1024**3
    assert snapshot.metrics.memory.value.used_bytes > 0
    assert snapshot.metrics.memory.value.available_bytes > 0
    assert snapshot.metrics.gpu_utilization.value == 10.0
    assert snapshot.metrics.battery.value is not None
    assert snapshot.metrics.battery.value.level_percent == 72
    assert snapshot.metrics.battery.value.charging.value is True
    assert snapshot.recommendations == ()


def test_high_cpu_generates_advisory_recommendation() -> None:
    snapshot = make_manager(FakeSystemProvider(cpu=92.5)).collect()

    assert snapshot.status is ResourceStatus.HIGH_USAGE
    assert any("CPU utilization is high" in item for item in snapshot.recommendations)


def test_high_ram_generates_advisory_recommendation() -> None:
    snapshot = make_manager(FakeSystemProvider(memory_percent=91.0)).collect()

    assert snapshot.status is ResourceStatus.HIGH_USAGE
    assert any("RAM utilization is high" in item for item in snapshot.recommendations)


def test_gpu_is_explicitly_unavailable_without_supported_provider() -> None:
    snapshot = make_manager(FakeSystemProvider()).collect()

    assert snapshot.metrics.gpu_utilization.state is MetricState.UNAVAILABLE
    assert snapshot.metrics.gpu_utilization.value is None
    assert snapshot.metrics.gpu_utilization.detail is not None
    assert "No supported GPU monitoring provider" in snapshot.metrics.gpu_utilization.detail
    assert snapshot.metrics.gpu_memory.state is MetricState.UNAVAILABLE
    assert snapshot.status is ResourceStatus.PARTIAL


def test_battery_is_explicitly_unavailable_when_system_has_no_battery() -> None:
    snapshot = make_manager(FakeSystemProvider(battery=None), gpu_provider=FakeGpuProvider()).collect()

    assert snapshot.metrics.battery.state is MetricState.UNAVAILABLE
    assert snapshot.metrics.battery.value is None
    assert snapshot.metrics.battery.detail is not None
    assert "not supported or available" in snapshot.metrics.battery.detail
    assert snapshot.status is ResourceStatus.PARTIAL


def test_monitoring_errors_are_reported_without_fabricating_values() -> None:
    snapshot = make_manager(
        FakeSystemProvider(cpu_error=OSError("CPU read failed")),
        gpu_provider=FakeGpuProvider(),
    ).collect()

    assert snapshot.metrics.cpu_utilization.state is MetricState.ERROR
    assert snapshot.metrics.cpu_utilization.value is None
    assert snapshot.metrics.cpu_utilization.detail is not None
    assert "CPU read failed" in snapshot.metrics.cpu_utilization.detail
    assert snapshot.metrics.memory.state is MetricState.MEASURED
    assert snapshot.status is ResourceStatus.PARTIAL


def test_explicit_thresholds_are_required_and_validated() -> None:
    with pytest.raises(ValidationError):
        ResourceThresholds.model_validate({"cpu_high_percent": 80})
    with pytest.raises(ValidationError):
        ResourceThresholds(cpu_high_percent=101, memory_high_percent=80)


