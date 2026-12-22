"""One-shot CLI for leakage-aware model monitoring windows."""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from dataclasses import fields
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from iot_sensor_integrity.database import PostgresStore, SQLiteStore
from iot_sensor_integrity.monitoring.model_monitor import ModelMonitor, ModelMonitoringPolicy
from iot_sensor_integrity.registry import ModelArtifactRegistry

_RESERVED_REFERENCE_COLUMNS = {"prediction", "inference_latency_ms", "true_label"}


def _read_csv(path: Path, *, max_rows: int, role: str) -> pd.DataFrame:
    """Read a CSV after rejecting duplicate headers and row counts above a bound."""
    source = path.expanduser()
    if not source.is_file():
        raise FileNotFoundError(f"{role} CSV does not exist")
    with source.open("r", encoding="utf-8-sig", newline="") as stream:
        try:
            header = next(csv.reader(stream))
        except StopIteration as exc:
            raise ValueError(f"{role} CSV is empty") from exc
    if not header or any(not item.strip() for item in header):
        raise ValueError(f"{role} CSV must have non-empty column names")
    if len(set(header)) != len(header):
        raise ValueError(f"{role} CSV contains duplicate column names")
    frame = pd.read_csv(source, encoding="utf-8-sig", nrows=max_rows + 1)
    if frame.empty:
        raise ValueError(f"{role} CSV must contain at least one row")
    if len(frame) > max_rows:
        raise ValueError(f"{role} CSV exceeds the configured maximum of {max_rows} rows")
    return frame


def _load_policy(path: Path | None) -> ModelMonitoringPolicy:
    """Load a strict JSON policy; unknown fields fail closed."""
    if path is None:
        return ModelMonitoringPolicy()
    try:
        payload = json.loads(path.expanduser().read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("policy JSON could not be read as valid UTF-8 JSON") from exc
    if not isinstance(payload, dict):
        raise ValueError("policy JSON must contain an object")
    allowed = {field.name for field in fields(ModelMonitoringPolicy)}
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError(f"unknown monitoring policy fields: {sorted(unknown)}")
    return ModelMonitoringPolicy(**payload)


def _parse_observed_at(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("--observed-at must be a valid ISO-8601 timestamp") from exc
    if timestamp.tzinfo is None:
        raise ValueError("--observed-at must include a timezone")
    return timestamp


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iot-integrity-model-monitor",
        description=(
            "Evaluate one monitoring window from CSV files and persist its report. "
            "Prediction and ground-truth columns are kept separate."
        ),
    )
    parser.add_argument("--model-name", required=True)
    parser.add_argument("--model-version", required=True)
    parser.add_argument(
        "--model-registry-dir",
        type=Path,
        help="optional immutable model registry; when set, the model version must verify before monitoring",
    )
    parser.add_argument("--reference-csv", type=Path, required=True)
    parser.add_argument("--window-csv", type=Path, required=True)
    parser.add_argument("--policy-json", type=Path)
    parser.add_argument("--observed-at", help="optional timezone-aware ISO-8601 timestamp")
    parser.add_argument("--max-rows", type=int, default=100_000)
    storage = parser.add_mutually_exclusive_group(required=True)
    storage.add_argument("--sqlite-path", type=Path)
    storage.add_argument(
        "--postgres",
        action="store_true",
        help="use IOT_POSTGRES_URL and the already-migrated monitoring snapshot table",
    )
    parser.add_argument(
        "--fail-on-alert",
        action="store_true",
        help="return exit code 2 after persisting the report if any alert is present",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Evaluate one CSV window and persist its validated ModelMonitoringReport."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    if not args.model_name.strip() or not args.model_version.strip():
        parser.error("--model-name and --model-version must be non-empty")
    if not 1 <= args.max_rows <= 1_000_000:
        parser.error("--max-rows must be between 1 and 1000000")

    store: Any | None = None
    try:
        reference = _read_csv(args.reference_csv, max_rows=args.max_rows, role="reference")
        window = _read_csv(args.window_csv, max_rows=args.max_rows, role="window")
        reserved = _RESERVED_REFERENCE_COLUMNS.intersection(reference.columns)
        if reserved:
            raise ValueError(
                "reference CSV must contain features only; reserved columns found: "
                + ", ".join(sorted(reserved))
            )
        required_window_columns = set(reference.columns) | {
            "prediction",
            "inference_latency_ms",
        }
        optional_window_columns = {"true_label"}
        actual_window_columns = set(window.columns)
        missing = required_window_columns - actual_window_columns
        unexpected = actual_window_columns - required_window_columns - optional_window_columns
        if missing:
            raise ValueError(f"window CSV is missing columns: {', '.join(sorted(missing))}")
        if unexpected:
            raise ValueError(f"window CSV has unexpected columns: {', '.join(sorted(unexpected))}")
        if len(window.columns) != len(actual_window_columns):
            raise ValueError("window CSV must have unique columns")

        feature_names = list(reference.columns)
        current_features = window.loc[:, feature_names].copy(deep=True)
        predictions = window["prediction"].to_numpy(copy=True)
        latency = window["inference_latency_ms"].to_numpy(copy=True)
        labels = window["true_label"].to_numpy(copy=True) if "true_label" in window else None

        policy = _load_policy(args.policy_json)
        registry = (
            ModelArtifactRegistry(args.model_registry_dir)
            if args.model_registry_dir is not None
            else None
        )
        monitor = ModelMonitor(
            args.model_name.strip(),
            args.model_version.strip(),
            policy=policy,
            registry=registry,
        )
        monitor.fit_reference(reference)
        report = monitor.evaluate(
            current_features,
            predictions,
            latency,
            y_true=labels,
            observed_at=_parse_observed_at(args.observed_at),
        )

        if args.postgres:
            postgres_url = os.getenv("IOT_POSTGRES_URL", "").strip()
            if not postgres_url:
                raise RuntimeError("IOT_POSTGRES_URL must be configured for --postgres")
            store = PostgresStore(postgres_url)
            store.health_check()
        else:
            store = SQLiteStore(args.sqlite_path)
            store.initialize()

        monitoring_id = store.store_monitoring_report(report)
        result = {
            "status": "stored",
            "monitoring_id": monitoring_id,
            "model_name": report.model_name,
            "model_version": report.model_version,
            "model_artifact_sha256": report.model_artifact_sha256,
            "observed_at": report.observed_at,
            "sample_count": report.sample_count,
            "anomaly_rate": report.anomaly_rate,
            "latency_p50_ms": report.latency_p50_ms,
            "latency_p95_ms": report.latency_p95_ms,
            "alerts": list(report.alerts),
            "labelled_metrics": (
                dict(report.labelled_metrics) if report.labelled_metrics is not None else None
            ),
        }
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 2 if args.fail_on_alert and report.alerts else 0
    except Exception as exc:  # noqa: BLE001 - avoid printing DSNs or connection details
        print(
            json.dumps(
                {"status": "error", "error_type": type(exc).__name__},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 1
    finally:
        if store is not None:
            store.close()


if __name__ == "__main__":  # pragma: no cover - installed script entry point
    raise SystemExit(main())
