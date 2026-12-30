"""Structured laptop resource measurements and manager results."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, model_validator

T = TypeVar("T")


class MetricState(str, Enum):
    MEASURED = "measured"
    UNAVAILABLE = "unavailable"
    ERROR = "error"


class ResourceStatus(str, Enum):
    NORMAL = "normal"
    HIGH_USAGE = "high_usage"
    PARTIAL = "partial"


class MetricValue(BaseModel, Generic[T]):
    """A measured value or an explicit unavailable/error state."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    state: MetricState
    value: T | None = None
    detail: str | None = None

    @model_validator(mode="after")
    def validate_state_and_value(self) -> MetricValue[T]:
        if self.state is MetricState.MEASURED and self.value is None:
            raise ValueError("measured metrics require a value")
        if self.state is not MetricState.MEASURED and self.value is not None:
            raise ValueError("unavailable or error metrics must not contain a value")
        if self.state is not MetricState.MEASURED and not self.detail:
            raise ValueError("unavailable or error metrics require a detail message")
        return self


class MemoryUsage(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    total_bytes: int = Field(ge=0)
    used_bytes: int = Field(ge=0)
    available_bytes: int = Field(ge=0)
    utilization_percent: float = Field(ge=0, le=100)


class GpuMemoryUsage(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    total_bytes: int = Field(ge=0)
    used_bytes: int = Field(ge=0)
    available_bytes: int = Field(ge=0)


class BatteryReadings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    level_percent: float = Field(ge=0, le=100)
    charging: MetricValue[bool]


class ResourceMetrics(BaseModel):
    """Raw metric states collected at one timezone-aware instant."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    collected_at: datetime
    cpu_utilization: MetricValue[float]
    memory: MetricValue[MemoryUsage]
    gpu_utilization: MetricValue[float]
    gpu_memory: MetricValue[GpuMemoryUsage]
    battery: MetricValue[BatteryReadings]


class ResourceSnapshot(BaseModel):
    """Resource measurements with derived status and advisory text."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    metrics: ResourceMetrics
    status: ResourceStatus
    recommendations: tuple[str, ...] = ()


class ResourceThresholds(BaseModel):
    """Caller-configured thresholds; no policy defaults are assumed."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    cpu_high_percent: float = Field(ge=0, le=100)
    memory_high_percent: float = Field(ge=0, le=100)
