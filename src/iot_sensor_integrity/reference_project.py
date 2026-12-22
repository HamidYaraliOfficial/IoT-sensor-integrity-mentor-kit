"""End-to-end, reproducible reference project for IoT sensor integrity."""

from __future__ import annotations

import hashlib
import json
import platform
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.detection import detect_reference_zscore
from iot_sensor_integrity.evaluation import event_metrics, point_metrics
from iot_sensor_integrity.simulation import build_synthetic_dataset


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )


def _sha256_file(path: Path) -> str:
    """Hash a file in bounded memory for the reproducibility manifest."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _format_metric(value: Any) -> str:
    """Render a finite metric safely for a human-readable report."""
    if value is None:
        return "N/A"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        return f"{float(value):.4f}" if np.isfinite(value) else "N/A"
    return str(value)


def _render_markdown_report(report: dict[str, Any]) -> str:
    """Render the machine-readable experiment report as a portable Markdown file."""
    point = report["point_level"]
    event = report["event_level"]
    detector = report["detector"]
    database = report["database"]
    lines = [
        "# IoT Sensor Integrity — Reference Experiment",
        "",
        "> Synthetic educational experiment. These results are not measurements from a",
        "> physical plant and must not be presented as field or industrial performance.",
        "",
        "## Run configuration",
        "",
        f"- Status: {_format_metric(report['status'])}",
        f"- Seed: {_format_metric(report['seed'])}",
        f"- Dataset SHA-256: \`{report['dataset_sha256']}\`",
        f"- Sensors: {_format_metric(report['sensor_count'])}",
        f"- Dataset rows: {_format_metric(report['dataset_rows'])}",
        f"- Evaluation rows: {_format_metric(report['evaluation_rows'])}",
        f"- Calibration samples per sensor: {_format_metric(report['calibration_samples_per_sensor'])}",
        f"- Evaluation samples per sensor: {_format_metric(report['evaluation_samples_per_sensor'])}",
        f"- Detector: {_format_metric(detector['name'])}",
        f"- Threshold: {_format_metric(detector['threshold'])}",
        "",
        "## Point-level results",
        "",
        "| Metric | Value |",
        "|---|---:|",
    ]
    for key in ("tp", "tn", "fp", "fn", "accuracy", "precision", "recall", "f1", "false_positive_rate"):
        lines.append(f"| {key} | {_format_metric(point.get(key))} |")

    lines.extend([
        "",
        "## Event-level results",
        "",
        "| Metric | Value |",
        "|---|---:|",
    ])
    for key in (
        "event_count",
        "predicted_event_count",
        "detected_events",
        "missed_events",
        "false_alarm_events",
        "event_precision",
        "event_recall",
        "event_f1",
        "mean_detection_delay_seconds",
        "median_detection_delay_seconds",
        "false_alarms_per_sensor_hour",
    ):
        lines.append(f"| {key} | {_format_metric(event.get(key))} |")

    lines.extend([
        "",
        f"- Event clock: \`{event.get('event_clock', 'unknown')}\`",
        f"- False-alarm exposure unit: \`{event.get('exposure_unit', 'not reported')}\`",
        "",
        "## Database verification",
        "",
        f"- Health status: {_format_metric(database.get('health', {}).get('status'))}",
        f"- Rows returned by insert: {_format_metric(database.get('stored_rows_returned'))}",
        f"- Total measurements after run: {_format_metric(database.get('stored_measurements'))}",
        "",
        "## Detector limitations",
        "",
    ])
    for limitation in detector.get("limitations", []):
        lines.append(f"- {limitation}")

    lines.extend([
        "",
        "## Reproducibility and artifacts",
        "",
        "The adjacent run_manifest.json records the execution configuration and",
        "SHA-256 hashes for the generated dataset, metadata, predictions, JSON report,",
        "this Markdown report, and SQLite database. The manifest intentionally does",
        "not hash itself.",
        "",
    ])
    for key, value in report.get("artifacts", {}).items():
        lines.append(f"- {key}: {value}")
    lines.append("")
    return "\n".join(lines)


def run_reference_project(
    output_dir: str | Path = "artifacts/reference_project",
    *,
    samples_per_sensor: int = 1_000,
    calibration_samples: int = 150,
    seed: int = 42,
    level: int = 1,
    threshold: float = 3.5,
) -> dict[str, Any]:
    """Run a complete offline baseline from generation through SQLite storage.

    The first calibration_samples of each sensor form a trusted normal
    reference window. The synthetic dataset builder places attack windows
    later in each stream; the function verifies this boundary before scoring.
    Labels are used only for evaluation and persistence, never as detector
    inputs or to select predictions.
    """
    if isinstance(samples_per_sensor, bool) or samples_per_sensor < 1_000:
        raise ValueError("samples_per_sensor must be at least 1000")
    if isinstance(calibration_samples, bool) or not 1 <= calibration_samples < max(
        120, samples_per_sensor // 5
    ):
        raise ValueError(
            "calibration_samples must end before the earliest generated attack window"
        )
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if level not in (1, 2, 3):
        raise ValueError("level must be 1, 2, or 3")
    if not np.isfinite(threshold) or threshold <= 0:
        raise ValueError("threshold must be finite and positive")

    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    data, metadata = build_synthetic_dataset(
        samples_per_sensor=samples_per_sensor,
        seed=seed,
        level=level,
    )

    # Confirm the reference period is clean using generated event intervals,
    # not by filtering individual records based on their ground-truth labels.
    earliest_attack = min(int(event["start_index"]) for event in metadata["attacks"])
    if calibration_samples >= earliest_attack:
        raise ValueError("calibration window overlaps an attack interval")

    predictions = pd.Series(0, index=data.index, dtype="int8")
    scores = pd.Series(np.nan, index=data.index, dtype="float64")
    sensor_ids = sorted(data["sensor_id"].astype(str).unique())
    for sensor_id in sensor_ids:
        stream = data.loc[data["sensor_id"].astype(str).eq(sensor_id)]
        calibration = stream.loc[stream["sample_index"] < calibration_samples]
        evaluation = stream.loc[stream["sample_index"] >= calibration_samples]
        if calibration.empty or evaluation.empty:
            raise ValueError(f"sensor {sensor_id!r} has an empty calibration/evaluation split")
        # Ground-truth labels are deliberately not passed to the detector.
        if calibration["label"].astype(int).any():
            raise ValueError("calibration period unexpectedly contains attack labels")
        result = detect_reference_zscore(
            evaluation["value"],
            calibration["value"],
            threshold=threshold,
        )
        predictions.loc[evaluation.index] = result["is_anomaly"].astype("int8")
        scores.loc[evaluation.index] = result["anomaly_score"].astype("float64")

    evaluation_mask = data["sample_index"].ge(calibration_samples)
    evaluation_data = data.loc[evaluation_mask].copy()
    evaluation_predictions = predictions.loc[evaluation_mask].to_numpy(dtype="int8")
    evaluation_scores = scores.loc[evaluation_mask].to_numpy(dtype="float64")

    point_report = point_metrics(
        evaluation_data["label"].astype(int).to_numpy(),
        evaluation_predictions,
    )
    event_report = event_metrics(
        evaluation_data,
        evaluation_predictions,
        tolerance_seconds=0.0,
        merge_gap_seconds=60.0,
        timeline_column="received_at",
    )

    dataset_path = root / "synthetic_sensor_dataset.csv"
    metadata_path = root / "dataset_metadata.json"
    predictions_path = root / "detector_predictions.csv"
    report_path = root / "evaluation_report.json"
    markdown_report_path = root / "evaluation_report.md"
    manifest_path = root / "run_manifest.json"
    database_path = root / "reference_project.sqlite3"

    data.to_csv(dataset_path, index=False)
    dataset_sha256 = hashlib.sha256(dataset_path.read_bytes()).hexdigest()
    metadata_payload = {
        **metadata,
        "dataset_sha256": dataset_sha256,
        "calibration_samples_per_sensor": calibration_samples,
        "evaluation_samples_per_sensor": samples_per_sensor - calibration_samples,
        "label_usage": "ground truth used only for evaluation and persistence",
        "prediction_method": "reference-window robust Z-score",
        "prediction_threshold": threshold,
    }
    _write_json(metadata_path, metadata_payload)

    prediction_frame = evaluation_data[
        [
            "timestamp",
            "received_at",
            "event_time",
            "sensor_id",
            "sample_index",
            "label",
            "attack_type",
            "attack_event_id",
        ]
    ].copy()
    prediction_frame["anomaly_score"] = evaluation_scores
    prediction_frame["is_anomaly"] = evaluation_predictions
    prediction_frame.to_csv(predictions_path, index=False)

    store = SQLiteStore(database_path)
    store.initialize()
    stored_rows = store.store_dataframe(
        data,
        generator_version=str(metadata["generator_version"]),
        random_seed=seed,
    )
    database_health = store.health_check()
    stored_measurements = store.measurement_count()

    report: dict[str, Any] = {
        "project_title": "Industrial tank sensor integrity reference experiment",
        "status": "completed",
        "data_origin": "synthetic educational data; not a physical plant measurement",
        "seed": seed,
        "dataset_sha256": dataset_sha256,
        "sensor_count": int(data["sensor_id"].nunique()),
        "dataset_rows": int(len(data)),
        "evaluation_rows": int(len(evaluation_data)),
        "calibration_samples_per_sensor": calibration_samples,
        "evaluation_samples_per_sensor": samples_per_sensor - calibration_samples,
        "detector": {
            "name": "reference-window robust Z-score",
            "threshold": threshold,
            "calibration_policy": "first clean samples per sensor; no labels passed to detector",
            "limitations": [
                "Univariate baseline; does not model cross-sensor physical constraints.",
                "One global reference window may be sensitive to operating-regime changes.",
                "Replay of numerically plausible historical values may not exceed the threshold.",
                "This experiment is synthetic and is not evidence of field performance.",
            ],
        },
        "point_level": point_report,
        "event_level": event_report,
        "reproducibility": {
            "command": "iot-integrity reference-project",
            "parameters": {
                "samples_per_sensor": samples_per_sensor,
                "calibration_samples": calibration_samples,
                "seed": seed,
                "level": level,
                "threshold": threshold,
            },
            "runtime": {
                "python": sys.version.split()[0],
                "platform": platform.platform(),
                "numpy": np.__version__,
                "pandas": pd.__version__,
            },
            "ground_truth_used_for_fit_or_prediction": False,
        },
        "database": {
            "path": str(database_path),
            "stored_rows_returned": stored_rows,
            "stored_measurements": stored_measurements,
            "health": database_health,
        },
        "artifacts": {
            "dataset_csv": str(dataset_path),
            "metadata_json": str(metadata_path),
            "predictions_csv": str(predictions_path),
            "report_json": str(report_path),
            "report_markdown": str(markdown_report_path),
            "run_manifest": str(manifest_path),
            "database": str(database_path),
        },
    }
    _write_json(report_path, report)
    markdown_report_path.write_text(
        _render_markdown_report(report),
        encoding="utf-8",
    )

    manifest_artifacts = {
        "dataset_csv": dataset_path,
        "metadata_json": metadata_path,
        "predictions_csv": predictions_path,
        "report_json": report_path,
        "report_markdown": markdown_report_path,
        "sqlite_database": database_path,
    }
    manifest = {
        "schema_version": 1,
        "manifest_type": "iot-sensor-integrity-reference-project",
        "data_origin": report["data_origin"],
        "dataset_sha256": dataset_sha256,
        "run_configuration": report["reproducibility"],
        "artifacts": {
            name: {
                "path": str(artifact_path),
                "sha256": _sha256_file(artifact_path),
                "size_bytes": artifact_path.stat().st_size,
            }
            for name, artifact_path in manifest_artifacts.items()
        },
        "manifest_self_hash": None,
        "manifest_note": "The manifest intentionally excludes its own hash.",
    }
    _write_json(manifest_path, manifest)
    return report
