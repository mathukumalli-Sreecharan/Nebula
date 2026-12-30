"""Resource Manager coordinator and advisory status generation."""

from __future__ import annotations

from .models import MetricState, ResourceSnapshot, ResourceStatus, ResourceThresholds
from .monitor import ResourceMonitor


class ResourceManager:
    """Collect laptop metrics and derive status without changing system behavior."""

    def __init__(
        self,
        *,
        thresholds: ResourceThresholds,
        monitor: ResourceMonitor | None = None,
    ) -> None:
        self._thresholds = thresholds
        self._monitor = monitor or ResourceMonitor()

    def collect(self) -> ResourceSnapshot:
        """Collect current metrics and return status with non-controlling advice."""

        metrics = self._monitor.collect()
        recommendations: list[str] = []
        high_usage = False

        cpu = metrics.cpu_utilization
        if cpu.state is MetricState.MEASURED and cpu.value is not None:
            if cpu.value >= self._thresholds.cpu_high_percent:
                high_usage = True
                recommendations.append(
                    f"CPU utilization is high at {cpu.value:.1f}%; consider closing unnecessary applications."
                )

        memory = metrics.memory
        if memory.state is MetricState.MEASURED and memory.value is not None:
            if memory.value.utilization_percent >= self._thresholds.memory_high_percent:
                high_usage = True
                recommendations.append(
                    "RAM utilization is high at "
                    f"{memory.value.utilization_percent:.1f}%; consider closing unused applications."
                )

        metric_states = (
            metrics.cpu_utilization.state,
            metrics.memory.state,
            metrics.gpu_utilization.state,
            metrics.gpu_memory.state,
            metrics.battery.state,
        )
        battery_charge_state = (
            metrics.battery.value.charging.state
            if metrics.battery.value is not None
            else MetricState.UNAVAILABLE
        )
        has_partial_data = any(state is not MetricState.MEASURED for state in metric_states) or (
            battery_charge_state is not MetricState.MEASURED
        )

        if has_partial_data:
            recommendations.append(
                "Some resource metrics are unavailable or errored; review each metric state before relying on this snapshot."
            )

        if high_usage:
            status = ResourceStatus.HIGH_USAGE
        elif has_partial_data:
            status = ResourceStatus.PARTIAL
        else:
            status = ResourceStatus.NORMAL

        return ResourceSnapshot(
            metrics=metrics,
            status=status,
            recommendations=tuple(recommendations),
        )
