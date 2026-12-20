"""Configurable environmental and sensor-fault profiles for synthetic data."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Literal

SensorFaultMode = Literal["dropout", "stuck", "bias", "drift"]


@dataclass(frozen=True)
class EnvironmentalProfile:
    """Environmental shifts and one controlled sensor fault for scenario studies.

    Environmental changes and simulated faults are operational conditions,
    not attack labels. They remain label=0 unless an attack is separately
    applied by the attack generator.
    """

    ambient_temperature_offset_c: float = 0.0
    ambient_humidity_offset_pct: float = 0.0
    process_load_scale: float = 1.0
    noise_scale: float = 1.0
    regime_change_index: int | None = None
    regime_load_delta: float = 0.0
    fault_sensor_type: str | None = None
    fault_mode: SensorFaultMode | None = None
    fault_start_index: int = 0
    fault_duration: int | None = None
    fault_intensity: float = 0.0

    def __post_init__(self) -> None:
        numeric_fields = (
            self.ambient_temperature_offset_c,
            self.ambient_humidity_offset_pct,
            self.process_load_scale,
            self.noise_scale,
            self.regime_load_delta,
            self.fault_intensity,
        )
        if not all(isfinite(float(value)) for value in numeric_fields):
            raise ValueError("environment profile numeric values must be finite")
        if self.process_load_scale <= 0:
            raise ValueError("process_load_scale must be positive")
        if self.noise_scale < 0:
            raise ValueError("noise_scale must be non-negative")
        if self.regime_change_index is not None and self.regime_change_index < 1:
            raise ValueError("regime_change_index must be positive")
        if self.fault_start_index < 0:
            raise ValueError("fault_start_index must be non-negative")
        if self.fault_duration is not None and self.fault_duration < 1:
            raise ValueError("fault_duration must be positive")
        if (self.fault_sensor_type is None) != (self.fault_mode is None):
            raise ValueError("fault_sensor_type and fault_mode must be set together")
        if self.fault_mode not in (None, "dropout", "stuck", "bias", "drift"):
            raise ValueError("fault_mode must be dropout, stuck, bias, or drift")

    def to_dict(self) -> dict[str, object]:
        """Return JSON-compatible profile metadata."""
        return asdict(self)
