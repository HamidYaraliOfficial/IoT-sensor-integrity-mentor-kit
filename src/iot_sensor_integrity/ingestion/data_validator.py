"""Non-destructive validation of time-stamped sensor measurements."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from iot_sensor_integrity.simulation.sensor_simulator import SENSOR_SPECS


REQUIRED_COLUMNS = {
    "timestamp", "received_at", "event_time", "sensor_id", "device_id",
    "sensor_type", "value", "unit", "sequence_number",
}
TIME_COLUMNS = ("timestamp", "received_at", "event_time")


@dataclass
class ValidationReport:
    """Machine-readable validation results; warnings do not mutate source data."""

    row_count: int
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    duplicate_identity_count: int = 0
    non_monotonic_time_count: int = 0
    out_of_range_count: int = 0

    @property
    def is_valid(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, object]:
        return {
            "row_count": self.row_count,
            "is_valid": self.is_valid,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
            "duplicate_identity_count": self.duplicate_identity_count,
            "non_monotonic_time_count": self.non_monotonic_time_count,
            "out_of_range_count": self.out_of_range_count,
        }


def validate_measurements(data: pd.DataFrame) -> ValidationReport:
    """Validate schema, timestamps, numeric values and plausible ranges.

    The function reports rather than silently dropping questionable rows.
    Dataset-level labels and ground-truth columns are not required.
    """
    report = ValidationReport(row_count=len(data))
    missing = REQUIRED_COLUMNS - set(data.columns)
    if missing:
        report.errors.append(f"Missing required columns: {', '.join(sorted(missing))}")
        return report
    if data.empty:
        report.errors.append("Dataset is empty")
        return report

    null_counts = data[list(REQUIRED_COLUMNS)].isna().sum()
    for column, count in null_counts.items():
        if int(count):
            report.errors.append(f"Column {column!r} contains {int(count)} null values")

    numeric = pd.to_numeric(data["value"], errors="coerce")
    invalid_numeric = numeric.isna() | ~np.isfinite(numeric.to_numpy(dtype=float))
    if invalid_numeric.any():
        report.errors.append(f"Value contains {int(invalid_numeric.sum())} invalid numeric values")

    for column in TIME_COLUMNS:
        parsed = pd.to_datetime(data[column], utc=True, errors="coerce")
        invalid_time = parsed.isna()
        if invalid_time.any():
            report.errors.append(f"Column {column!r} contains {int(invalid_time.sum())} invalid timestamps")

    if {"sensor_id", "source_record_id"}.issubset(data.columns):
        duplicated = data.duplicated(["sensor_id", "source_record_id"], keep=False)
        report.duplicate_identity_count = int(duplicated.sum())
        if report.duplicate_identity_count:
            report.warnings.append(
                "Repeated sensor/source_record_id pairs exist; inspect for replay or duplicated ingestion."
            )

    if {"sensor_id", "sequence_number"}.issubset(data.columns):
        sequence_duplicates = data.duplicated(["sensor_id", "sequence_number"], keep=False)
        if sequence_duplicates.any():
            report.warnings.append(
                "Repeated sequence numbers exist; they can be replay evidence and must not be deleted blindly."
            )

    try:
        event_times = pd.to_datetime(data["event_time"], utc=True, errors="raise")
        ordered = pd.DataFrame({"sensor_id": data["sensor_id"], "event_time": event_times})
        ordered = ordered.sort_index()
        ordered["previous"] = ordered.groupby("sensor_id")["event_time"].shift()
        report.non_monotonic_time_count = int(
            (ordered["event_time"] < ordered["previous"]).fillna(False).sum()
        )
        if report.non_monotonic_time_count:
            report.warnings.append("Event time is not monotonic within one or more sensor streams.")
    except (ValueError, TypeError):
        pass

    if "sensor_type" in data.columns and "value" in data.columns:
        ranges = data["sensor_type"].map(SENSOR_SPECS)
        known = ranges.notna()
        low = pd.Series(
            [SENSOR_SPECS[t]["minimum"] if t in SENSOR_SPECS else np.nan for t in data["sensor_type"]],
            index=data.index,
        )
        high = pd.Series(
            [SENSOR_SPECS[t]["maximum"] if t in SENSOR_SPECS else np.nan for t in data["sensor_type"]],
            index=data.index,
        )
        outside = known & ((numeric < low) | (numeric > high))
        report.out_of_range_count = int(outside.sum())
        if report.out_of_range_count:
            report.warnings.append(
                "Some values exceed approximate teaching ranges; verify sensor model and operating context before treating them as attacks."
            )
        if (~known).any():
            report.warnings.append("Unknown sensor types were found; no global physical range was assumed.")

    return report
