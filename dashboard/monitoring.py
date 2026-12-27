"""Read-only helpers for presenting persisted model monitoring history."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Iterable, Mapping

import pandas as pd

from iot_sensor_integrity.database import PostgresStore, SQLiteStore

TRUST_CALIBRATION_HISTORY_COLUMNS = [
    "observed_at",
    "model_name",
    "model_version",
    "policy_sha256",
    "dataset_fingerprint",
    "label_policy_fingerprint",
    "window_id",
    "sample_count",
    "trusted_label_count",
    "untrusted_label_count",
    "status",
    "brier_score",
    "log_loss",
    "expected_calibration_error",
    "false_accept_rate",
    "trusted_recall",
    "alert_count",
    "alerts",
]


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
    if rows:
        # Preserve SQL NULL semantics under pandas 3 string inference.
        frame["model_artifact_sha256"] = pd.Series(
            [row.get("model_artifact_sha256") for row in rows], dtype=object
        )
    if not frame.empty:
        frame = frame.sort_values(
            ["observed_at", "model_name", "model_version"],
            ascending=[False, True, True],
        ).reset_index(drop=True)
    return frame


def _finite_metric_value(metrics: Mapping[str, Any], name: str) -> float:
    value = metrics.get(name)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return float("nan")
    numeric = float(value)
    return numeric if math.isfinite(numeric) else float("nan")


def trust_calibration_history_frame(
    reports: Iterable[Mapping[str, Any]],
) -> pd.DataFrame:
    """Convert persisted labelled calibration windows to an audit table."""
    rows: list[dict[str, Any]] = []
    required = {
        "observed_at",
        "model_name",
        "model_version",
        "policy_sha256",
        "dataset_fingerprint",
        "label_policy_fingerprint",
        "window_id",
        "sample_count",
        "trusted_label_count",
        "untrusted_label_count",
        "status",
        "baseline_metrics",
        "window_metrics",
        "alerts",
    }
    for report in reports:
        missing = required - set(report)
        if missing:
            raise ValueError(
                f"trust calibration snapshot is missing fields: {sorted(missing)}"
            )
        alerts = report["alerts"]
        if not isinstance(alerts, (list, tuple)) or any(
            not isinstance(item, str) or not item.strip() for item in alerts
        ):
            raise ValueError("trust calibration snapshot alerts must be a list of strings")
        metrics = report["window_metrics"]
        if not isinstance(report["baseline_metrics"], Mapping):
            raise ValueError("trust calibration snapshot baseline_metrics must be a mapping")
        if not isinstance(metrics, Mapping):
            raise ValueError("trust calibration snapshot window_metrics must be a mapping")

        rows.append(
            {
                "observed_at": pd.to_datetime(
                    report["observed_at"], utc=True, errors="raise"
                ),
                "model_name": str(report["model_name"]),
                "model_version": str(report["model_version"]),
                "policy_sha256": str(report["policy_sha256"]),
                "dataset_fingerprint": str(report["dataset_fingerprint"]),
                "label_policy_fingerprint": str(report["label_policy_fingerprint"]),
                "window_id": str(report["window_id"]),
                "sample_count": int(report["sample_count"]),
                "trusted_label_count": int(report["trusted_label_count"]),
                "untrusted_label_count": int(report["untrusted_label_count"]),
                "status": str(report["status"]),
                "brier_score": _finite_metric_value(metrics, "brier_score"),
                "log_loss": _finite_metric_value(metrics, "log_loss"),
                "expected_calibration_error": _finite_metric_value(metrics, "expected_calibration_error"),
                "false_accept_rate": _finite_metric_value(metrics, "false_accept_rate"),
                "trusted_recall": _finite_metric_value(metrics, "trusted_recall"),
                "alert_count": len(alerts),
                "alerts": ", ".join(alerts),
            }
        )
    frame = pd.DataFrame(rows, columns=TRUST_CALIBRATION_HISTORY_COLUMNS)
    if not frame.empty:
        frame = frame.sort_values(
            ["observed_at", "model_name", "model_version", "window_id"],
            ascending=[False, True, True, True],
        ).reset_index(drop=True)
    return frame


def load_trust_calibration_history(
    *,
    sqlite_path: str | Path | None = None,
    postgres_url: str | None = None,
    limit: int = 100,
    model_name: str | None = None,
    model_version: str | None = None,
) -> list[dict[str, Any]]:
    """Read persisted trust-calibration windows without creating or changing data."""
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
            raise FileNotFoundError("trust calibration SQLite database file does not exist")
        store = SQLiteStore(source)

    try:
        return store.trust_calibration_history(
            limit=limit,
            model_name=model_name,
            model_version=model_version,
        )
    finally:
        store.close()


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
