"""End-to-end acceptance test for the synthetic reference pipeline.

The detector is an intentionally simple per-sensor IQR baseline calibrated on
the first 100 received observations. This test checks wiring and data lineage,
not model quality or a competition score.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.detection.advanced_detectors import iqr_detector
from iot_sensor_integrity.evaluation import event_metrics, point_metrics
from iot_sensor_integrity.ingestion import validate_measurements
from iot_sensor_integrity.simulation import build_synthetic_dataset


def test_generate_detect_evaluate_and_persist_pipeline(tmp_path: Path) -> None:
    data, metadata = build_synthetic_dataset(
        samples_per_sensor=1_000,
        seed=20261220,
        level=1,
    )
    validation = validate_measurements(data)
    assert validation.is_valid
    assert len(data) == 5_000
    assert data["sensor_id"].nunique() == 5

    # Calibration uses only the first 100 receive-ordered points per sensor.
    # The generator reserves the first 120+ samples as attack-free prefix.
    predictions = np.zeros(len(data), dtype=int)
    anomaly_scores = np.zeros(len(data), dtype=float)
    for _, sensor_frame in data.groupby("sensor_id", sort=False):
        ordered = sensor_frame.sort_values("received_at", kind="stable")
        values = ordered["value"].to_numpy(dtype=float)
        detection = iqr_detector(values, reference_values=values[:100])
        lower = float(detection["lower_bound"])
        upper = float(detection["upper_bound"])
        outside_distance = np.maximum(
            np.maximum(lower - values, values - upper),
            0.0,
        )
        positions = ordered.index.to_numpy(dtype=int)
        predictions[positions] = detection["alarm"].astype(int)
        anomaly_scores[positions] = outside_distance / max(upper - lower, 1e-9)

    point_report = point_metrics(data["label"].to_numpy(), predictions)
    event_report = event_metrics(
        data,
        predictions,
        tolerance_seconds=60.0,
        merge_gap_seconds=120.0,
    )
    assert (
        point_report["tp"] + point_report["tn"]
        + point_report["fp"] + point_report["fn"]
    ) == len(data)
    assert event_report["event_count"] == 6
    assert 0.0 <= float(event_report["event_recall"]) <= 1.0

    store = SQLiteStore(tmp_path / "pipeline.sqlite3")
    store.initialize()
    assert store.store_dataframe(
        data,
        generator_version=str(metadata["generator_version"]),
        random_seed=int(metadata["seed"]),
    ) == len(data)
    assert store.store_predictions(
        data,
        predictions,
        anomaly_scores=anomaly_scores,
    ) == len(data)
    assert store.measurement_count() == len(data)
    assert store.detection_count() == len(data)

    with store.connect() as connection:
        measurement_rows = connection.execute(
            "SELECT COUNT(*) FROM sensor_measurements"
        ).fetchone()[0]
        detection_rows = connection.execute(
            "SELECT COUNT(*) FROM detection_results"
        ).fetchone()[0]
        persisted_alarms = connection.execute(
            "SELECT COUNT(*) FROM detection_results WHERE predicted_label = 1"
        ).fetchone()[0]
        known_events = connection.execute(
            "SELECT COUNT(*) FROM attack_events"
        ).fetchone()[0]
    assert measurement_rows == len(data)
    assert detection_rows == len(data)
    assert persisted_alarms == int(predictions.sum())
    assert known_events == 6

    summary = {
        "dataset_id": metadata["dataset_id"],
        "seed": metadata["seed"],
        "level": metadata["level"],
        "rows": len(data),
        "sensors": int(data["sensor_id"].nunique()),
        "attack_events": int(event_report["event_count"]),
        "detected_events": int(event_report["detected_events"]),
        "point_f1": float(point_report["f1"]),
        "event_f1": float(event_report["event_f1"]),
        "persisted_measurements": store.measurement_count(),
        "persisted_predictions": store.detection_count(),
        "result_scope": "synthetic software acceptance test; not a benchmark",
    }
    report_path = tmp_path / "pipeline_acceptance.json"
    report_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    assert json.loads(report_path.read_text(encoding="utf-8"))["rows"] == len(data)
