"""Read-only helpers for presenting persisted model monitoring history."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Iterable, Mapping

import pandas as pd

from iot_sensor_integrity.database import PostgresStore, SQLiteStore

MONITORING_HISTORY_COLUMNS = [
    "observed_at",
    "model_name",
    "model_version",
    "model_artifact_sha256",
    "sample_count",
    "anomaly_rate",
    "latency_p50_ms",
    "latency_p95_ms",
    "mean_missing_rate",
    "max_feature_psi",
    "alert_count",
    "alerts",
]


def _finite_values(values: Any) -> list[float]:
    if not isinstance(values, Mapping):
        return []
    result: list[float] = []
    for value in values.values():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        numeric = float(value)
        if math.isfinite(numeric):
            result.append(numeric)
    return result


def monitoring_history_frame(
    reports: Iterable[Mapping[str, Any]],
) -> pd.DataFrame:
    """Convert decoded monitoring snapshots to a compact dashboard table."""
    rows: list[dict[str, Any]] = []
    for report in reports:
        required = {
            "observed_at",
            "model_name",
            "model_version",
            "sample_count",
            "anomaly_rate",
            "latency_p50_ms",
            "latency_p95_ms",
            "missing_rates",
            "psi_by_feature",
            "alerts",
        }
        missing = required - set(report)
        if missing:
            raise ValueError(f"monitoring snapshot is missing fields: {sorted(missing)}")
        missing_rates = _finite_values(report["missing_rates"])
        psi_values = [
            value for value in _finite_values(report["psi_by_feature"]) if value >= 0
        ]
        alerts = report["alerts"]
        if not isinstance(alerts, (list, tuple)) or any(not isinstance(item, str) for item in alerts):
            raise ValueError("monitoring snapshot alerts must be a list of strings")
        rows.append(
            {
                "observed_at": pd.to_datetime(report["observed_at"], utc=True, errors="raise"),
                "model_name": str(report["model_name"]),
                "model_version": str(report["model_version"]),
                "model_artifact_sha256": report.get("model_artifact_sha256"),
                "sample_count": int(report["sample_count"]),
                "anomaly_rate": float(report["anomaly_rate"]),
                "latency_p50_ms": float(report["latency_p50_ms"]),
                "latency_p95_ms": float(report["latency_p95_ms"]),
                "mean_missing_rate": (
                    sum(missing_rates) / len(missing_rates) if missing_rates else float("nan")
                ),
                "max_feature_psi": max(psi_values) if psi_values else float("nan"),
                "alert_count": len(alerts),
                "alerts": ", ".join(alerts),
            }
        )
    frame = pd.DataFrame(rows, columns=MONITORING_HISTORY_COLUMNS)
    if not frame.empty:
        frame = frame.sort_values(
            ["observed_at", "model_name", "model_version"],
            ascending=[False, True, True],
        ).reset_index(drop=True)
    return frame


def load_monitoring_history(
    *,
    sqlite_path: str | Path | None = None,
    postgres_url: str | None = None,
    limit: int = 100,
    model_name: str | None = None,
    model_version: str | None = None,
) -> list[dict[str, Any]]:
    """Read persisted snapshots without creating schemas or modifying records."""
    if (sqlite_path is None) == (postgres_url is None):
        raise ValueError("provide exactly one of sqlite_path or postgres_url")
    if (model_name is None) != (model_version is None):
        raise ValueError("model_name and model_version must be supplied together")

    store: SQLiteStore | PostgresStore
    if postgres_url is not None:
        if not isinstance(postgres_url, str) or not postgres_url.strip():
            raise ValueError("postgres_url must be a non-empty string")
        store = PostgresStore(postgres_url.strip())
    else:
        source = Path(sqlite_path).expanduser()  # type: ignore[arg-type]
        if not source.is_file():
            raise FileNotFoundError("monitoring SQLite database file does not exist")
        store = SQLiteStore(source)

    try:
        return store.monitoring_history(
            limit=limit,
            model_name=model_name,
            model_version=model_version,
        )
    finally:
        store.close()
