"""Validation and serialization for persisted model monitoring windows."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from typing import Any, Mapping


def normalize_monitoring_report(report: Any) -> dict[str, Any]:
    """Validate a ModelMonitoringReport-like object and encode nested JSON fields."""
    if callable(getattr(report, "to_dict", None)):
        report = report.to_dict()
    if not isinstance(report, Mapping):
        raise TypeError("monitoring report must be a mapping or expose to_dict()")

    required = {
        "model_name",
        "model_version",
        "observed_at",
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
        raise ValueError(f"monitoring report is missing fields: {', '.join(sorted(missing))}")

    model_name = report["model_name"]
    model_version = report["model_version"]
    if not isinstance(model_name, str) or not model_name.strip():
        raise ValueError("model_name must be a non-empty string")
    if not isinstance(model_version, str) or not model_version.strip():
        raise ValueError("model_version must be a non-empty string")

    observed_at = report["observed_at"]
    if not isinstance(observed_at, str):
        raise ValueError("observed_at must be an ISO-8601 string")
    try:
        timestamp = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("observed_at must be a valid ISO-8601 timestamp") from exc
    if timestamp.tzinfo is None:
        raise ValueError("observed_at must include a timezone")
    timestamp = timestamp.astimezone(timezone.utc)

    sample_count = report["sample_count"]
    if isinstance(sample_count, bool) or not isinstance(sample_count, int) or sample_count < 1:
        raise ValueError("sample_count must be a positive integer")

    def finite_number(field: str, *, lower: float | None = None, upper: float | None = None) -> float:
        value = report[field]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field} must be numeric")
        numeric = float(value)
        if not math.isfinite(numeric):
            raise ValueError(f"{field} must be finite")
        if lower is not None and numeric < lower:
            raise ValueError(f"{field} must be at least {lower}")
        if upper is not None and numeric > upper:
            raise ValueError(f"{field} must be at most {upper}")
        return numeric

    anomaly_rate = finite_number("anomaly_rate", lower=0.0, upper=1.0)
    latency_p50_ms = finite_number("latency_p50_ms", lower=0.0)
    latency_p95_ms = finite_number("latency_p95_ms", lower=0.0)
    if latency_p95_ms < latency_p50_ms:
        raise ValueError("latency_p95_ms cannot be lower than latency_p50_ms")

    missing_rates = report["missing_rates"]
    psi_by_feature = report["psi_by_feature"]
    if not isinstance(missing_rates, Mapping) or not isinstance(psi_by_feature, Mapping):
        raise ValueError("missing_rates and psi_by_feature must be mappings")
    if set(missing_rates) != set(psi_by_feature):
        raise ValueError("missing_rates and psi_by_feature must contain the same feature names")

    normalized_missing: dict[str, float] = {}
    normalized_psi: dict[str, float | None] = {}
    for feature, value in missing_rates.items():
        if not isinstance(feature, str) or not feature.strip():
            raise ValueError("feature names must be non-empty strings")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"missing rate for {feature!r} must be numeric")
        numeric = float(value)
        if not math.isfinite(numeric) or not 0.0 <= numeric <= 1.0:
            raise ValueError(f"missing rate for {feature!r} must lie in [0, 1]")
        normalized_missing[feature] = numeric
        psi = psi_by_feature[feature]
        if psi is None:
            normalized_psi[feature] = None
        else:
            if isinstance(psi, bool) or not isinstance(psi, (int, float)):
                raise ValueError(f"PSI for {feature!r} must be numeric or None")
            psi_value = float(psi)
            if not math.isfinite(psi_value) or psi_value < 0:
                raise ValueError(f"PSI for {feature!r} must be finite and non-negative")
            normalized_psi[feature] = psi_value

    alerts = report["alerts"]
    if not isinstance(alerts, (list, tuple)) or any(
        not isinstance(alert, str) or not alert.strip() for alert in alerts
    ):
        raise ValueError("alerts must be a list of non-empty strings")

    model_artifact_sha256 = report.get("model_artifact_sha256")
    if model_artifact_sha256 is not None and (
        not isinstance(model_artifact_sha256, str)
        or len(model_artifact_sha256) != 64
        or any(character not in "0123456789abcdef" for character in model_artifact_sha256)
    ):
        raise ValueError("model_artifact_sha256 must be a lowercase SHA-256 digest or None")

    labelled_metrics = report.get("labelled_metrics")
    if labelled_metrics is not None:
        if not isinstance(labelled_metrics, Mapping):
            raise ValueError("labelled_metrics must be a mapping or None")
        for key, value in labelled_metrics.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"labelled metric {key!r} must be numeric")
            if not math.isfinite(float(value)):
                raise ValueError(f"labelled metric {key!r} must be finite")

    def encode(value: Any) -> str:
        try:
            return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True)
        except (TypeError, ValueError) as exc:
            raise ValueError("monitoring report contains non-JSON-safe values") from exc

    created_at = datetime.now(timezone.utc)
    return {
        "model_name": model_name,
        "model_version": model_version,
        "observed_at": timestamp,
        "sample_count": sample_count,
        "anomaly_rate": anomaly_rate,
        "latency_p50_ms": latency_p50_ms,
        "latency_p95_ms": latency_p95_ms,
        "missing_rates_json": encode(normalized_missing),
        "psi_by_feature_json": encode(normalized_psi),
        "alerts_json": encode(list(alerts)),
        "labelled_metrics_json": (
            encode(dict(labelled_metrics)) if labelled_metrics is not None else None
        ),
        "model_artifact_sha256": model_artifact_sha256,
        "created_at": created_at,
    }


def decode_monitoring_snapshot(row: Any) -> dict[str, Any]:
    """Decode one persisted monitoring snapshot into JSON-compatible fields."""
    try:
        record = dict(row)
    except (TypeError, ValueError) as exc:
        raise TypeError("monitoring snapshot row must be mapping-like") from exc

    for field in ("missing_rates_json", "psi_by_feature_json", "alerts_json"):
        try:
            record[field.removesuffix("_json")] = json.loads(record.pop(field))
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise ValueError(f"persisted monitoring snapshot has invalid {field}") from exc

    raw_labelled = record.pop("labelled_metrics_json", None)
    if raw_labelled is None:
        record["labelled_metrics"] = None
    else:
        try:
            record["labelled_metrics"] = json.loads(raw_labelled)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("persisted monitoring snapshot has invalid labelled_metrics_json") from exc

    for field in ("observed_at", "created_at"):
        value = record.get(field)
        if isinstance(value, datetime):
            record[field] = value.astimezone(timezone.utc).isoformat()
        elif value is not None:
            timestamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if timestamp.tzinfo is None:
                raise ValueError(f"persisted monitoring snapshot {field} is timezone-naive")
            record[field] = timestamp.astimezone(timezone.utc).isoformat()

    for field in ("anomaly_rate", "latency_p50_ms", "latency_p95_ms"):
        record[field] = float(record[field])
    record["sample_count"] = int(record["sample_count"])
    record["monitoring_id"] = int(record["monitoring_id"])
    return record
