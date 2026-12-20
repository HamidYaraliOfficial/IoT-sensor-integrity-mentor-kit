from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.monitoring import ModelMonitor


def make_report():
    rng = np.random.default_rng(42)
    reference = pd.DataFrame(
        {
            "temperature_z": rng.normal(0.0, 1.0, 100),
            "pressure_delta": rng.normal(0.0, 0.8, 100),
        }
    )
    monitor = ModelMonitor("sensor-detector", "1.2.0").fit_reference(reference)
    current = reference.copy(deep=True)
    current["temperature_z"] += 4.0
    return monitor.evaluate(
        current,
        predictions=np.ones(len(current), dtype=int),
        inference_latency_ms=np.full(len(current), 12.0),
    )


def test_sqlite_persists_monitoring_report_and_json_fields(tmp_path) -> None:
    store = SQLiteStore(tmp_path / "monitoring.sqlite3")
    store.initialize()
    report = make_report()

    monitoring_id = store.store_monitoring_report(report)

    assert monitoring_id > 0
    assert store.monitoring_count() == 1
    assert store.monitoring_count("sensor-detector", "1.2.0") == 1
    with store.connect() as connection:
        row = connection.execute(
            "SELECT * FROM model_monitoring_snapshots WHERE monitoring_id = ?",
            (monitoring_id,),
        ).fetchone()
    assert row["model_name"] == "sensor-detector"
    assert row["model_version"] == "1.2.0"
    assert row["sample_count"] == 100
    assert json.loads(row["missing_rates_json"])["temperature_z"] == pytest.approx(0.0)
    assert json.loads(row["psi_by_feature_json"])["temperature_z"] > 0
    assert "feature_drift:temperature_z" in json.loads(row["alerts_json"])
    assert row["labelled_metrics_json"] is None


def test_sqlite_rejects_invalid_monitoring_report_without_writing(tmp_path) -> None:
    store = SQLiteStore(tmp_path / "monitoring.sqlite3")
    store.initialize()
    invalid = make_report().to_dict()
    invalid["anomaly_rate"] = 1.5

    with pytest.raises(ValueError, match="anomaly_rate"):
        store.store_monitoring_report(invalid)

    assert store.monitoring_count() == 0


def test_sqlite_monitoring_count_requires_model_name_and_version_pair(tmp_path) -> None:
    store = SQLiteStore(tmp_path / "monitoring.sqlite3")
    store.initialize()
    with pytest.raises(ValueError, match="supplied together"):
        store.monitoring_count(model_name="sensor-detector")
