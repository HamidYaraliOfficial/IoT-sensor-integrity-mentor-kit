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
    assert row["model_artifact_sha256"] is None


def test_sqlite_initialize_adds_digest_column_to_legacy_monitoring_table(
    tmp_path,
) -> None:
    database_path = tmp_path / "legacy-monitoring.sqlite3"
    store = SQLiteStore(database_path)
    with store.connect() as connection:
        connection.execute(
            """
            CREATE TABLE model_monitoring_snapshots (
                monitoring_id INTEGER PRIMARY KEY AUTOINCREMENT,
                model_name TEXT NOT NULL,
                model_version TEXT NOT NULL,
                observed_at TEXT NOT NULL,
                sample_count INTEGER NOT NULL,
                anomaly_rate REAL NOT NULL,
                latency_p50_ms REAL NOT NULL,
                latency_p95_ms REAL NOT NULL,
                missing_rates_json TEXT NOT NULL,
                psi_by_feature_json TEXT NOT NULL,
                alerts_json TEXT NOT NULL,
                labelled_metrics_json TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            INSERT INTO model_monitoring_snapshots
            (model_name, model_version, observed_at, sample_count, anomaly_rate,
             latency_p50_ms, latency_p95_ms, missing_rates_json, psi_by_feature_json,
             alerts_json, labelled_metrics_json, created_at)
            VALUES ('legacy-model', 'v1', '2026-12-22T10:00:00+00:00', 10, 0.1,
                    2.0, 3.0, '{}', '{}', '[]', NULL, '2026-12-22T10:01:00+00:00')
            """
        )

    store.initialize()
    with store.connect() as connection:
        row = connection.execute(
            "SELECT model_artifact_sha256 FROM model_monitoring_snapshots "
            "WHERE model_name = 'legacy-model' AND model_version = 'v1'"
        ).fetchone()
    assert row["model_artifact_sha256"] is None
    store.close()


def test_sqlite_persists_verified_model_artifact_digest(tmp_path) -> None:
    store = SQLiteStore(tmp_path / "model-lineage.sqlite3")
    store.initialize()
    report = make_report().to_dict()
    expected_digest = "a" * 64
    report["model_artifact_sha256"] = expected_digest

    monitoring_id = store.store_monitoring_report(report)
    latest = store.latest_monitoring_reports()
    history = store.monitoring_history()

    assert latest[0]["monitoring_id"] == monitoring_id
    assert latest[0]["model_artifact_sha256"] == expected_digest
    assert history[0]["model_artifact_sha256"] == expected_digest
    store.close()


@pytest.mark.parametrize("digest", ["bad", "A" * 64, "z" * 64, 123])
def test_sqlite_rejects_invalid_model_artifact_digest(tmp_path, digest) -> None:
    store = SQLiteStore(tmp_path / "invalid-model-lineage.sqlite3")
    store.initialize()
    report = make_report().to_dict()
    report["model_artifact_sha256"] = digest
    with pytest.raises(ValueError, match="model_artifact_sha256"):
        store.store_monitoring_report(report)
    assert store.monitoring_count() == 0
    store.close()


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


def test_sqlite_latest_monitoring_reports_returns_newest_per_model_version(tmp_path) -> None:
    store = SQLiteStore(tmp_path / "monitoring-history.sqlite3")
    store.initialize()
    base = make_report().to_dict()

    first = dict(base, observed_at="2026-12-22T10:00:00+00:00")
    second = dict(base, observed_at="2026-12-22T11:00:00+00:00")
    another = dict(
        base,
        model_name="pressure-detector",
        model_version="2.0.0",
        observed_at="2026-12-22T10:30:00+00:00",
    )
    store.store_monitoring_report(first)
    store.store_monitoring_report(another)
    latest_id = store.store_monitoring_report(second)

    rows = store.latest_monitoring_reports()
    assert len(rows) == 2
    selected = {
        (row["model_name"], row["model_version"]): row
        for row in rows
    }
    newest = selected[("sensor-detector", "1.2.0")]
    assert newest["monitoring_id"] == latest_id
    assert newest["observed_at"] == "2026-12-22T11:00:00+00:00"
    assert newest["sample_count"] == 100
    assert newest["missing_rates"]["temperature_z"] == pytest.approx(0.0)
    assert newest["psi_by_feature"]["temperature_z"] > 0
    assert "feature_drift:temperature_z" in newest["alerts"]
    assert newest["labelled_metrics"] is None
    assert rows[0]["model_name"] == "sensor-detector"

    assert len(store.latest_monitoring_reports(limit=1)) == 1
    for invalid_limit in (0, 1001, True):
        with pytest.raises(ValueError, match="between 1 and 1000"):
            store.latest_monitoring_reports(limit=invalid_limit)


def test_sqlite_monitoring_history_returns_recent_rows_with_optional_model_filter(
    tmp_path,
) -> None:
    store = SQLiteStore(tmp_path / "monitoring-history.sqlite3")
    store.initialize()
    base = make_report().to_dict()
    first = dict(base, observed_at="2026-12-22T10:00:00+00:00")
    second = dict(base, observed_at="2026-12-22T11:00:00+00:00")
    other_model = dict(
        base,
        model_name="pressure-detector",
        model_version="2.0.0",
        observed_at="2026-12-22T10:30:00+00:00",
    )
    first_id = store.store_monitoring_report(first)
    other_id = store.store_monitoring_report(other_model)
    second_id = store.store_monitoring_report(second)

    history = store.monitoring_history(limit=10)
    assert [row["monitoring_id"] for row in history] == [
        second_id,
        other_id,
        first_id,
    ]
    assert history[0]["observed_at"] == "2026-12-22T11:00:00+00:00"
    assert history[0]["alerts"]
    filtered = store.monitoring_history(
        limit=10,
        model_name="sensor-detector",
        model_version="1.2.0",
    )
    assert [row["monitoring_id"] for row in filtered] == [second_id, first_id]
    assert len(store.monitoring_history(limit=1)) == 1

    with pytest.raises(ValueError, match="supplied together"):
        store.monitoring_history(model_name="sensor-detector")
    for invalid_limit in (0, 1001, True):
        with pytest.raises(ValueError, match="between 1 and 1000"):
            store.monitoring_history(limit=invalid_limit)
