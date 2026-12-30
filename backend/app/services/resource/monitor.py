"""Laptop resource metric collection with optional GPU provider support."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Callable, Protocol

import psutil

from .models import (
    BatteryReadings,
    GpuMemoryUsage,
    MemoryUsage,
    MetricState,
    MetricValue,
    ResourceMetrics,
)


class SystemMetricProvider(Protocol):
    """Provider interface for host CPU, memory, and battery measurements."""

    def cpu_utilization_percent(self) -> float: ...

    def memory_usage(self) -> MemoryUsage: ...

    def battery_readings(self) -> BatteryReadings | None: ...


class GpuMetricProvider(Protocol):
    """Optional integration point for a supported GPU monitoring interface."""

    def utilization_percent(self) -> float: ...

    def memory_usage(self) -> GpuMemoryUsage: ...


class PsutilMetricProvider:
    """Actual laptop CPU, RAM, and battery readings exposed by psutil."""

    def cpu_utilization_percent(self) -> float:
        # A short sampling interval avoids psutil's undefined first-call value.
        return psutil.cpu_percent(interval=0.1)

    def memory_usage(self) -> MemoryUsage:
        memory = psutil.virtual_memory()
        return MemoryUsage(
            total_bytes=memory.total,
            used_bytes=memory.used,
            available_bytes=memory.available,
            utilization_percent=memory.percent,
        )

    def battery_readings(self) -> BatteryReadings | None:
        battery = psutil.sensors_battery()
        if battery is None:
            return None
        charging = battery.power_plugged
        charging_metric = (
            MetricValue[bool](state=MetricState.MEASURED, value=charging)
            if charging is not None
            else MetricValue[bool](
                state=MetricState.UNAVAILABLE,
                detail="Battery charging status is not supported or available.",
            )
        )
        return BatteryReadings(level_percent=battery.percent, charging=charging_metric)


class ResourceMonitor:
    """Collect metrics independently so one unsupported source does not hide others."""

    def __init__(
        self,
        *,
        system_provider: SystemMetricProvider | None = None,
        gpu_provider: GpuMetricProvider | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._system_provider = system_provider or PsutilMetricProvider()
        self._gpu_provider = gpu_provider
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def collect(self) -> ResourceMetrics:
        """Collect a typed snapshot of available laptop metrics."""

        collected_at = self._clock()
        if collected_at.tzinfo is None or collected_at.utcoffset() is None:
            raise ValueError("clock must return a timezone-aware datetime")

        cpu = self._collect_cpu()
        memory = self._collect_memory()
        gpu_utilization, gpu_memory = self._collect_gpu()
        battery = self._collect_battery()
        return ResourceMetrics(
            collected_at=collected_at,
            cpu_utilization=cpu,
            memory=memory,
            gpu_utilization=gpu_utilization,
            gpu_memory=gpu_memory,
            battery=battery,
        )

    def _collect_cpu(self) -> MetricValue[float]:
        try:
            value = self._system_provider.cpu_utilization_percent()
            self._validate_percent(value, "CPU utilization")
            return MetricValue[float](state=MetricState.MEASURED, value=float(value))
        except Exception as exc:
            return self._error(exc)

    def _collect_memory(self) -> MetricValue[MemoryUsage]:
        try:
            value = self._system_provider.memory_usage()
            if not isinstance(value, MemoryUsage):
                value = MemoryUsage.model_validate(value)
            return MetricValue[MemoryUsage](state=MetricState.MEASURED, value=value)
        except Exception as exc:
            return self._error(exc)

    def _collect_gpu(
        self,
    ) -> tuple[MetricValue[float], MetricValue[GpuMemoryUsage]]:
        if self._gpu_provider is None:
            detail = "No supported GPU monitoring provider is configured."
            return self._unavailable(detail), self._unavailable(detail)

        try:
            utilization = self._gpu_provider.utilization_percent()
            self._validate_percent(utilization, "GPU utilization")
            gpu_utilization = MetricValue[float](
                state=MetricState.MEASURED,
                value=float(utilization),
            )
        except Exception as exc:
            gpu_utilization = self._error(exc)

        try:
            memory = self._gpu_provider.memory_usage()
            if not isinstance(memory, GpuMemoryUsage):
                memory = GpuMemoryUsage.model_validate(memory)
            gpu_memory = MetricValue[GpuMemoryUsage](state=MetricState.MEASURED, value=memory)
        except Exception as exc:
            gpu_memory = self._error(exc)
        return gpu_utilization, gpu_memory

    def _collect_battery(self) -> MetricValue[BatteryReadings]:
        try:
            value = self._system_provider.battery_readings()
            if value is None:
                return self._unavailable("Battery information is not supported or available.")
            if not isinstance(value, BatteryReadings):
                value = BatteryReadings.model_validate(value)
            return MetricValue[BatteryReadings](state=MetricState.MEASURED, value=value)
        except Exception as exc:
            return self._error(exc)

    @staticmethod
    def _validate_percent(value: float, name: str) -> None:
        if not math.isfinite(value) or not 0 <= value <= 100:
            raise ValueError(f"{name} must be a finite percentage from 0 to 100")

    @staticmethod
    def _unavailable(detail: str) -> MetricValue:
        return MetricValue(state=MetricState.UNAVAILABLE, detail=detail)

    @staticmethod
    def _error(exc: Exception) -> MetricValue:
        return MetricValue(state=MetricState.ERROR, detail=f"Monitoring failed: {exc}")
