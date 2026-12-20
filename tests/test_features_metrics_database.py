from __future__ import annotations

from pathlib import Path

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.evaluation import point_metrics
from iot_sensor_integrity.features import extract_temporal_features
from iot_sensor_integrity.simulation import generate_sensor_data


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


def test_sqlite_initialization_and_backup(tmp_path: Path) -> None:
    database = SQLiteStore(tmp_path / "main.sqlite3")
    database.initialize()
    assert database.health_check()["status"] == "ok"

    backup_path = database.backup(tmp_path / "backup" / "copy.sqlite3")
    assert backup_path.exists()
    backup = SQLiteStore(backup_path)
    assert backup.health_check()["status"] == "ok"
