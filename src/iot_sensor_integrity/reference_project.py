"""End-to-end, reproducible reference project for IoT sensor integrity."""

from __future__ import annotations

import hashlib
import json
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
            "database": str(database_path),
        },
    }
    _write_json(report_path, report)
    return report
