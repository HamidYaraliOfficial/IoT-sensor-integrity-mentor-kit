"""Validation and serialization for persisted trust-calibration monitoring windows."""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from typing import Any, Mapping

_SHA256_FIELDS = (
    "policy_sha256",
    "dataset_fingerprint",
    "label_policy_fingerprint",
)
_BASELINE_METRICS = frozenset({
    "brier_score",
    "log_loss",
    "expected_calibration_error",
    "false_accept_rate",
    "trusted_recall",
})


def normalize_trust_calibration_report(
    report: Any,
    *,
    created_at: datetime | str | None = None,
) -> dict[str, Any]:
    """Validate a TrustCalibrationDriftReport-like mapping for durable storage."""
    if callable(getattr(report, "to_dict", None)):
        report = report.to_dict()
    if not isinstance(report, Mapping):
        raise TypeError("trust calibration report must be a mapping or expose to_dict()")

    required = {
        "model_name",
        "model_version",
        *_SHA256_FIELDS,
        "window_id",
        "observed_at",
        "sample_count",
        "trusted_label_count",
        "untrusted_label_count",
        "status",
        "baseline_metrics",
        "window_metrics",
        "metric_deltas",
        "alerts",
    }
    if set(report) != required:
        missing = sorted(required - set(report))
        extra = sorted(set(report) - required)
        raise ValueError(
            f"trust calibration report fields are invalid; missing={missing}, extra={extra}"
        )

    for field in ("model_name", "model_version"):
        value = report[field]
        if not isinstance(value, str) or not value.strip() or len(value) > 128:
            raise ValueError(f"{field} must contain 1-128 non-whitespace characters")
    for field in _SHA256_FIELDS:
        value = report[field]
        if (
            not isinstance(value, str)
            or len(value) != 64
            or any(character not in "0123456789abcdef" for character in value)
        ):
            raise ValueError(f"{field} must be a lowercase SHA-256 digest")

    window_id = report["window_id"]
    if not isinstance(window_id, str) or not window_id.strip() or len(window_id) > 256:
        raise ValueError("window_id must contain 1-256 non-whitespace characters")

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

    def positive_int(field: str, *, minimum: int) -> int:
        value = report[field]
        if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
            raise ValueError(f"{field} must be an integer >= {minimum}")
        return value

    sample_count = positive_int("sample_count", minimum=1)
    trusted_count = positive_int("trusted_label_count", minimum=0)
    untrusted_count = positive_int("untrusted_label_count", minimum=0)
    if trusted_count + untrusted_count != sample_count:
        raise ValueError("label counts must sum to sample_count")

    status = report["status"]
    if not isinstance(status, str) or status not in {"ok", "alert", "insufficient_samples"}:
        raise ValueError("status is unsupported")
    alerts = report["alerts"]
    if not isinstance(alerts, (list, tuple)) or any(
        not isinstance(item, str) or not item.strip() for item in alerts
    ):
        raise ValueError("alerts must be a list of non-empty strings")
    if status == "ok" and alerts:
        raise ValueError("ok status cannot contain alerts")
    if status != "ok" and not alerts:
        raise ValueError("non-ok status must contain at least one alert")

    def normalize_metrics(
        value: Any,
        field: str,
        *,
        allow_empty: bool,
        enforce_metric_ranges: bool = True,
    ) -> dict[str, float]:
        if not isinstance(value, Mapping) or (not value and not allow_empty):
            raise ValueError(f"{field} must be a non-empty metric mapping")
        normalized: dict[str, float] = {}
        for name, raw in value.items():
            if not isinstance(name, str) or not name.strip():
                raise ValueError(f"{field} metric names must be non-empty strings")
            if isinstance(raw, bool) or not isinstance(raw, (int, float)):
                raise ValueError(f"{field}.{name} must be numeric")
            number = float(raw)
            if not math.isfinite(number):
                raise ValueError(f"{field}.{name} must be finite")
            if enforce_metric_ranges and name in {
                "brier_score", "expected_calibration_error", "false_accept_rate",
                "trusted_recall", "accuracy", "precision", "specificity",
                "balanced_accuracy", "f1", "mean_predicted_trust_probability",
                "observed_trusted_rate", "maximum_calibration_error",
            } and not 0.0 <= number <= 1.0:
                raise ValueError(f"{field}.{name} must lie in [0, 1]")
            if enforce_metric_ranges and name == "log_loss" and number < 0.0:
                raise ValueError(f"{field}.{name} must be non-negative")
            normalized[name] = number
        return normalized

    baseline = normalize_metrics(report["baseline_metrics"], "baseline_metrics", allow_empty=False)
    if set(baseline) != _BASELINE_METRICS:
        raise ValueError("baseline_metrics must contain the five required Holdout metrics")
    window = normalize_metrics(
        report["window_metrics"],
        "window_metrics",
        allow_empty=status == "insufficient_samples",
    )
    deltas = normalize_metrics(
        report["metric_deltas"],
        "metric_deltas",
        allow_empty=status == "insufficient_samples",
        enforce_metric_ranges=False,
    )
    if status != "insufficient_samples":
        if not _BASELINE_METRICS.issubset(window) or set(deltas) != _BASELINE_METRICS:
            raise ValueError("evaluated windows must contain required metrics and deltas")
    else:
        if window or deltas:
            raise ValueError("insufficient-sample reports cannot contain evaluated metrics")

    record = {
        "model_name": report["model_name"].strip(),
        "model_version": report["model_version"].strip(),
        **{field: report[field] for field in _SHA256_FIELDS},
        "window_id": window_id.strip(),
        "observed_at": timestamp,
        "sample_count": sample_count,
        "trusted_label_count": trusted_count,
        "untrusted_label_count": untrusted_count,
        "status": status,
        "baseline_metrics": baseline,
        "window_metrics": window,
        "metric_deltas": deltas,
        "alerts": list(alerts),
    }
    report_json = json.dumps(
        {
            **record,
            "observed_at": timestamp.isoformat(),
        },
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    if created_at is None:
        normalized_created_at = datetime.now(timezone.utc)
    elif isinstance(created_at, datetime):
        if created_at.tzinfo is None:
            raise ValueError("created_at must include a timezone")
        normalized_created_at = created_at.astimezone(timezone.utc)
    elif isinstance(created_at, str):
        try:
            parsed_created_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("created_at must be a valid ISO-8601 timestamp") from exc
        if parsed_created_at.tzinfo is None:
            raise ValueError("created_at must include a timezone")
        normalized_created_at = parsed_created_at.astimezone(timezone.utc)
    else:
        raise ValueError("created_at must be a timezone-aware datetime or ISO-8601 string")
    return {
        **record,
        "report_json": report_json,
        "created_at": normalized_created_at,
    }


def decode_trust_calibration_snapshot(row: Any) -> dict[str, Any]:
    """Decode one persisted calibration window into a JSON-safe mapping."""
    try:
        record = dict(row)
    except (TypeError, ValueError) as exc:
        raise TypeError("trust calibration snapshot row must be mapping-like") from exc
    try:
        payload = json.loads(record.pop("report_json"))
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("persisted trust calibration snapshot has invalid report_json") from exc

    for field in (
        "model_name",
        "model_version",
        *_SHA256_FIELDS,
        "window_id",
        "sample_count",
        "trusted_label_count",
        "untrusted_label_count",
        "status",
        "baseline_metrics",
        "window_metrics",
        "metric_deltas",
        "alerts",
    ):
        if field not in payload or record.get(field) != payload[field]:
            # JSON object fields are the canonical record; only compare scalar
            # identity/count/status fields that are duplicated for DB indexing.
            if field in {
                "model_name", "model_version", *_SHA256_FIELDS, "window_id",
                "sample_count", "trusted_label_count", "untrusted_label_count", "status",
            }:
                raise ValueError(f"persisted trust calibration snapshot has mismatched {field}")

    record.update(payload)
    for field in ("observed_at", "created_at"):
        value = record.get(field)
        if isinstance(value, datetime):
            if value.tzinfo is None:
                raise ValueError(f"persisted trust calibration {field} is timezone-naive")
            record[field] = value.astimezone(timezone.utc).isoformat()
        elif value is not None:
            timestamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if timestamp.tzinfo is None:
                raise ValueError(f"persisted trust calibration {field} is timezone-naive")
            record[field] = timestamp.astimezone(timezone.utc).isoformat()
    record["monitoring_id"] = int(record["monitoring_id"])
    return record
