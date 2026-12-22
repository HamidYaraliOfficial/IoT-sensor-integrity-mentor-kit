"""Read-only dashboard model-monitoring history helpers."""
from __future__ import annotations

import pytest

from dashboard.monitoring import load_monitoring_history, monitoring_history_frame
from iot_sensor_integrity.database import SQLiteStore


def _report(
    *,
    model_name: str = "sensor-detector",
    model_version: str = "1.0.0",
    observed_at: str = "2026-12-22T10:00:00+00:00",
    anomaly_rate: float = 0.1,
    alerts: list[str] | None = None,
    model_artifact_sha256: str | None = None,
) -> dict:
    return {
        "model_name": model_name,
        "model_version": model_version,
        "model_artifact_sha256": model_artifact_sha256,
        "observed_at": observed_at,
        "sample_count": 40,
        "anomaly_rate": anomaly_rate,
        "latency_p50_ms": 8.0,
        "latency_p95_ms": 14.0,
        "missing_rates": {"temperature_z": 0.1, "pressure_delta": 0.2},
        "psi_by_feature": {"temperature_z": 0.3, "pressure_delta": 0.05},
        "alerts": alerts or [],
        "labelled_metrics": None,
    }


def test_dashboard_loads_read_only_sqlite_monitoring_history(tmp_path) -> None:
    db_path = tmp_path / "monitoring.sqlite3"
    store = SQLiteStore(db_path)
    store.initialize()
    store.store_monitoring_report(
        _report(
            observed_at="2026-12-22T11:00:00+00:00",
            anomaly_rate=0.25,
            alerts=["feature_drift:temperature_z"],
            model_artifact_sha256="b" * 64,
        )
    )
    store.store_monitoring_report(
        _report(observed_at="2026-12-22T10:00:00+00:00")
    )
    store.store_monitoring_report(
        _report(
            model_name="pressure-detector",
            model_version="2.0.0",
            observed_at="2026-12-22T10:30:00+00:00",
        )
    )
    store.close()

    reports = load_monitoring_history(sqlite_path=db_path, limit=10)
    assert len(reports) == 3
    assert reports[0]["model_name"] == "sensor-detector"
    assert reports[0]["observed_at"] == "2026-12-22T11:00:00+00:00"

    frame = monitoring_history_frame(reports)
    assert len(frame) == 3
    assert frame.iloc[0]["anomaly_rate"] == pytest.approx(0.25)
    assert frame.iloc[0]["mean_missing_rate"] == pytest.approx(0.15)
    assert frame.iloc[0]["max_feature_psi"] == pytest.approx(0.3)
    assert frame.iloc[0]["model_artifact_sha256"] == "b" * 64
    assert frame.iloc[1]["model_artifact_sha256"] is None
    assert frame.iloc[0]["alert_count"] == 1
    assert frame.iloc[0]["alerts"] == "feature_drift:temperature_z"


def test_dashboard_history_filter_returns_only_requested_model_version(tmp_path) -> None:
    db_path = tmp_path / "monitoring-filter.sqlite3"
    store = SQLiteStore(db_path)
    store.initialize()
    store.store_monitoring_report(_report())
    store.store_monitoring_report(
        _report(
            model_name="other-model",
            model_version="2.0.0",
            observed_at="2026-12-22T11:00:00+00:00",
        )
    )
    store.close()

    reports = load_monitoring_history(
        sqlite_path=db_path,
        model_name="sensor-detector",
        model_version="1.0.0",
    )
    assert len(reports) == 1
    assert reports[0]["model_name"] == "sensor-detector"


def test_dashboard_history_frame_handles_empty_metrics_and_empty_history() -> None:
    report = _report()
    report["missing_rates"] = {}
    report["psi_by_feature"] = {}
    frame = monitoring_history_frame([report])
    assert len(frame) == 1
    assert frame.iloc[0]["mean_missing_rate"] != frame.iloc[0]["mean_missing_rate"]
    assert frame.iloc[0]["max_feature_psi"] != frame.iloc[0]["max_feature_psi"]

    empty = monitoring_history_frame([])
    assert empty.empty
    assert "model_name" in empty.columns
    assert "observed_at" in empty.columns


def test_dashboard_history_rejects_missing_database_and_invalid_backend_selection(
    tmp_path,
) -> None:
    with pytest.raises(FileNotFoundError):
        load_monitoring_history(sqlite_path=tmp_path / "missing.sqlite3")
    with pytest.raises(ValueError, match="exactly one"):
        load_monitoring_history()
    with pytest.raises(ValueError, match="exactly one"):
        load_monitoring_history(
            sqlite_path=tmp_path / "anything.sqlite3",
            postgres_url="postgresql://not-used/db",
        )
    with pytest.raises(ValueError, match="supplied together"):
        load_monitoring_history(
            sqlite_path=tmp_path / "anything.sqlite3",
            model_name="sensor-detector",
        )


def test_dashboard_history_validates_postgres_url_before_connection(monkeypatch) -> None:
    from dashboard import monitoring

    monkeypatch.setattr(
        monitoring,
        "PostgresStore",
        lambda _url: (_ for _ in ()).throw(AssertionError("store must not be constructed")),
    )
    with pytest.raises(ValueError, match="postgres_url must be a non-empty"):
        load_monitoring_history(postgres_url=" ")
