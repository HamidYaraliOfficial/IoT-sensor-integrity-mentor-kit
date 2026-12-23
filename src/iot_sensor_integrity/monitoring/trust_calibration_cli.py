"""One-shot CLI for label-aware trust-calibration drift evaluation.

The input CSV is a post-inference evaluation export. Every row must identify
the exact registered policy that produced its probability. Labels are consumed
only by the drift evaluator after inference and never enter online prediction.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from iot_sensor_integrity.database import PostgresStore, SQLiteStore
from iot_sensor_integrity.monitoring.trust_calibration import (
    TrustCalibrationDriftConfig,
    TrustCalibrationDriftMonitor,
)
from iot_sensor_integrity.registry import ModelArtifactRegistry

_REQUIRED_COLUMNS = {
    "model_name",
    "model_version",
    "policy_sha256",
    "dataset_fingerprint",
    "label_policy_fingerprint",
    "calibrated_trust_probability",
    "label",
    "message_authentic",
}
_MAX_CSV_BYTES = 64 * 1024 * 1024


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


def _parse_boolean(value: str, *, row_number: int) -> bool:
    normalized = value.strip().lower()
    if normalized in {"true", "1"}:
        return True
    if normalized in {"false", "0"}:
        return False
    raise ValueError(
        f"message_authentic at CSV row {row_number} must be true/false or 1/0"
    )


def _read_evaluation_csv(
    path: Path,
    *,
    max_rows: int,
    expected_identity: dict[str, str],
) -> tuple[list[float], list[int], list[bool]]:
    """Read bounded evaluation rows and bind each probability to one policy."""
    source = path.expanduser()
    if not source.is_file():
        raise FileNotFoundError("evaluation CSV does not exist")
    if source.stat().st_size > _MAX_CSV_BYTES:
        raise ValueError("evaluation CSV exceeds the 64 MiB size limit")

    with source.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        header = reader.fieldnames
        if not header:
            raise ValueError("evaluation CSV is empty or has no header")
        if any(not isinstance(item, str) or not item.strip() for item in header):
            raise ValueError("evaluation CSV must have non-empty column names")
        if len(set(header)) != len(header):
            raise ValueError("evaluation CSV contains duplicate column names")
        if set(header) != _REQUIRED_COLUMNS:
            missing = sorted(_REQUIRED_COLUMNS - set(header))
            extra = sorted(set(header) - _REQUIRED_COLUMNS)
            raise ValueError(
                f"evaluation CSV columns are invalid; missing={missing}, extra={extra}"
            )

        probabilities: list[float] = []
        labels: list[int] = []
        authenticity: list[bool] = []
        for row_number, row in enumerate(reader, start=2):
            if row_number - 1 > max_rows:
                raise ValueError(
                    f"evaluation CSV exceeds the configured maximum of {max_rows} rows"
                )
            if None in row:
                raise ValueError(f"evaluation CSV row {row_number} has extra values")
            for field, expected in expected_identity.items():
                if row.get(field) != expected:
                    raise ValueError(
                        f"evaluation CSV row {row_number} {field} does not match the registered policy"
                    )
            raw_probability = (row.get("calibrated_trust_probability") or "").strip()
            try:
                probability = float(raw_probability)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(
                    f"calibrated_trust_probability at CSV row {row_number} must be numeric"
                ) from exc
            if not 0.0 <= probability <= 1.0 or not math.isfinite(probability):
                raise ValueError(
                    f"calibrated_trust_probability at CSV row {row_number} must be finite and in [0, 1]"
                )

            raw_label = (row.get("label") or "").strip()
            if raw_label not in {"0", "1"}:
                raise ValueError(f"label at CSV row {row_number} must be 0 or 1")
            label = int(raw_label)
            authenticated = _parse_boolean(
                row.get("message_authentic") or "",
                row_number=row_number,
            )
            if not authenticated and (label != 0 or probability != 0.0):
                raise ValueError(
                    f"authentication-failed row {row_number} must have label 0 and probability 0"
                )
            probabilities.append(probability)
            labels.append(label)
            authenticity.append(authenticated)

    if not probabilities:
        raise ValueError("evaluation CSV must contain at least one data row")
    return probabilities, labels, authenticity


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iot-integrity-trust-monitor",
        description=(
            "Evaluate one post-inference trust-calibration window against the "
            "registered Holdout baseline and persist its report."
        ),
    )
    parser.add_argument("--model-name", required=True)
    parser.add_argument("--model-version", required=True)
    parser.add_argument("--model-registry-dir", type=Path, required=True)
    parser.add_argument("--window-id", required=True)
    parser.add_argument("--evaluation-csv", type=Path, required=True)
    parser.add_argument("--observed-at", help="optional timezone-aware ISO-8601 timestamp")
    parser.add_argument("--max-rows", type=int, default=100_000)
    parser.add_argument("--min-window-samples", type=int, default=30)
    parser.add_argument("--min-samples-per-class", type=int, default=2)
    parser.add_argument("--n-reliability-bins", type=int, default=10)
    parser.add_argument("--max-brier-degradation", type=float, default=0.05)
    parser.add_argument("--max-log-loss-degradation", type=float, default=0.10)
    parser.add_argument("--max-expected-calibration-error", type=float, default=0.10)
    parser.add_argument("--max-false-accept-increase", type=float, default=0.02)
    parser.add_argument("--max-trusted-recall-drop", type=float, default=0.10)
    storage = parser.add_mutually_exclusive_group(required=True)
    storage.add_argument("--sqlite-path", type=Path)
    storage.add_argument(
        "--postgres",
        action="store_true",
        help="use IOT_POSTGRES_URL and the already-migrated trust-calibration table",
    )
    parser.add_argument(
        "--fail-on-non-ok",
        action="store_true",
        help="return exit code 2 after storing an alert or insufficient-sample window",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Evaluate one labelled post-inference CSV window and persist its report."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    if not isinstance(args.model_name, str) or not args.model_name.strip():
        parser.error("--model-name must be non-empty")
    if not isinstance(args.model_version, str) or not args.model_version.strip():
        parser.error("--model-version must be non-empty")
    if not isinstance(args.window_id, str) or not args.window_id.strip():
        parser.error("--window-id must be non-empty")
    if isinstance(args.max_rows, bool) or not 1 <= args.max_rows <= 1_000_000:
        parser.error("--max-rows must be between 1 and 1000000")

    store: Any | None = None
    try:
        registry = ModelArtifactRegistry(args.model_registry_dir)
        monitor = TrustCalibrationDriftMonitor.from_registry(
            registry,
            model_name=args.model_name.strip(),
            version=args.model_version.strip(),
            config=TrustCalibrationDriftConfig(
                min_window_samples=args.min_window_samples,
                min_samples_per_class=args.min_samples_per_class,
                n_reliability_bins=args.n_reliability_bins,
                max_brier_degradation=args.max_brier_degradation,
                max_log_loss_degradation=args.max_log_loss_degradation,
                max_expected_calibration_error=args.max_expected_calibration_error,
                max_false_accept_increase=args.max_false_accept_increase,
                max_trusted_recall_drop=args.max_trusted_recall_drop,
            ),
        )
        identity = monitor.registered_policy
        probabilities, labels, authenticity = _read_evaluation_csv(
            args.evaluation_csv,
            max_rows=args.max_rows,
            expected_identity={
                "model_name": identity.model_name,
                "model_version": identity.version,
                "policy_sha256": identity.sha256,
                "dataset_fingerprint": identity.dataset_fingerprint,
                "label_policy_fingerprint": identity.label_policy_fingerprint,
            },
        )
        report = monitor.evaluate_window(
            window_id=args.window_id,
            probabilities=probabilities,
            labels=labels,
            message_authentic=authenticity,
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

        monitoring_id = store.store_trust_calibration_report(report)
        result = {
            "storage_status": "stored",
            "monitoring_id": monitoring_id,
            "report": report.to_dict(),
        }
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 2 if args.fail_on_non_ok and report.status != "ok" else 0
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
