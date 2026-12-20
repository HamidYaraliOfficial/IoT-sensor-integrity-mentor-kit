from __future__ import annotations

from pathlib import Path

import pandas as pd

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.evaluation import event_metrics, point_metrics
from iot_sensor_integrity.features import extract_temporal_features
from iot_sensor_integrity.ingestion import validate_measurements
from iot_sensor_integrity.simulation import build_synthetic_dataset, generate_sensor_data


def test_features_exclude_ground_truth() -> None:
    data = generate_sensor_data(samples=50, seed=11)
    features = extract_temporal_features(data, window=8)
    assert "rolling_mean" in features.columns
    assert "label" not in features.columns
    assert "attack_type" not in features.columns
    assert "original_value" not in features.columns


def test_binary_metrics() -> None:
    result = point_metrics([0, 0, 1, 1], [0, 1, 1, 1])
    assert result["tp"] == 2
    assert result["tn"] == 1
    assert result["fp"] == 1
    assert result["fn"] == 0
    assert result["f1"] == 0.8


def test_dataset_builder_is_fully_reproducible() -> None:
    first, first_metadata = build_synthetic_dataset(samples_per_sensor=1_000, seed=123, level=1)
    second, second_metadata = build_synthetic_dataset(samples_per_sensor=1_000, seed=123, level=1)
    pd.testing.assert_frame_equal(first, second)
    assert first_metadata == second_metadata
    assert set(first.loc[first["label"] == 1, "attack_type"]) == {
        "false_data_injection",
        "replay",
        "sensor_freezing",
        "gradual_drift",
        "spike_injection",
        "cross_sensor_inconsistency",
    }


def test_validation_keeps_suspicious_rows_and_reports_them() -> None:
    data, _ = build_synthetic_dataset(samples_per_sensor=1_000, seed=123, level=1)
    report = validate_measurements(data)
    assert report.is_valid
    assert report.row_count == len(data)
    assert report.duplicate_identity_count > 0
    assert any("sequence" in warning.lower() for warning in report.warnings)


def test_event_level_metrics_count_attack_events() -> None:
    data, _ = build_synthetic_dataset(samples_per_sensor=1_000, seed=124, level=1)
    report = event_metrics(data, data["label"].astype(bool))
    assert report["event_count"] == 6
    assert report["detected_events"] == 6
    assert report["event_recall"] == 1.0
    assert report["mean_detection_delay_seconds"] == 0.0


def test_sqlite_initialization_store_and_backup(tmp_path: Path) -> None:
    data, metadata = build_synthetic_dataset(samples_per_sensor=1_000, seed=125, level=1)
    database = SQLiteStore(tmp_path / "main.sqlite3")
    database.initialize()
    assert database.health_check()["status"] == "ok"

    inserted = database.store_dataframe(data, random_seed=int(metadata["seed"]))
    assert inserted == len(data)
    assert database.measurement_count() == len(data)

    with database.connect() as connection:
        event_count = connection.execute("SELECT COUNT(*) FROM attack_events").fetchone()[0]
        replay_rows = connection.execute(
            "SELECT COUNT(*) FROM sensor_measurements WHERE attack_type = 'replay'"
        ).fetchone()[0]
    assert event_count == 6
    assert replay_rows > 0

    backup_path = database.backup(tmp_path / "backup" / "copy.sqlite3")
    assert backup_path.exists()
    backup = SQLiteStore(backup_path)
    assert backup.health_check()["status"] == "ok"
    assert backup.measurement_count() == len(data)



def test_sqlite_store_binds_sensor_id_to_device_and_metadata(tmp_path: Path) -> None:
    data = generate_sensor_data(samples=30, sensors=["temperature"], seed=99).iloc[[0]].copy()
    database = SQLiteStore(tmp_path / "sensor-owner.sqlite3")
    database.initialize()
    database.store_dataframe(data)

    forged_owner = data.copy(deep=True)
    forged_owner["device_id"] = "different-device"
    forged_owner["sequence_number"] = 31
    forged_owner["source_record_id"] = "forged-owner-record"
    try:
        database.store_dataframe(forged_owner)
    except ValueError as exc:
        assert "another device" in str(exc)
    else:
        raise AssertionError("SQLite accepted a sensor ID claimed by another device")

    changed_metadata = data.copy(deep=True)
    changed_metadata["sensor_type"] = "pressure"
    changed_metadata["unit"] = "kPa"
    changed_metadata["sequence_number"] = 32
    changed_metadata["source_record_id"] = "changed-metadata-record"
    try:
        database.store_dataframe(changed_metadata)
    except ValueError as exc:
        assert "metadata cannot be changed" in str(exc)
    else:
        raise AssertionError("SQLite accepted a mutation to registered sensor metadata")
