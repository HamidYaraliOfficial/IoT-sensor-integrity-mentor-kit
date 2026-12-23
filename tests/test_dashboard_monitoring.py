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

def _trust_report(*, window_id: str = "window-001", status: str = "alert") -> dict:
    return {
        "model_name": "sensor-trust",
        "model_version": "1.0.0",
        "policy_sha256": "a" * 64,
        "dataset_fingerprint": "b" * 64,
        "label_policy_fingerprint": "c" * 64,
        "window_id": window_id,
        "observed_at": "2026-12-22T12:00:00+00:00",
        "sample_count": 40,
        "trusted_label_count": 20,
        "untrusted_label_count": 20,
        "status": status,
        "baseline_metrics": {
            "brier_score": 0.08,
            "log_loss": 0.25,
            "expected_calibration_error": 0.04,
            "false_accept_rate": 0.02,
            "trusted_recall": 0.90,
        },
        "window_metrics": (
            {
                "brier_score": 0.20,
                "log_loss": 0.55,
                "expected_calibration_error": 0.25,
                "false_accept_rate": 0.10,
                "trusted_recall": 0.80,
            }
            if status != "insufficient_samples"
            else {}
        ),
        "metric_deltas": (
            {
                "brier_score": 0.12,
                "log_loss": 0.30,
                "expected_calibration_error": 0.21,
                "false_accept_rate": 0.08,
                "trusted_recall": -0.10,
            }
            if status != "insufficient_samples"
            else {}
        ),
        "alerts": (
            ["calibration:brier_degradation", "decision:false_accept_rate"]
            if status == "alert"
            else ["insufficient_samples_or_class_support"]
            if status == "insufficient_samples"
            else []
        ),
    }


def test_dashboard_loads_read_only_trust_calibration_history(tmp_path) -> None:
    from dashboard.monitoring import (
        load_trust_calibration_history,
        trust_calibration_history_frame,
    )

    db_path = tmp_path / "trust-calibration.sqlite3"
    store = SQLiteStore(db_path)
    store.initialize()
    store.store_trust_calibration_report(_trust_report())
    store.store_trust_calibration_report(
        _trust_report(window_id="window-small", status="insufficient_samples")
    )
    store.close()

    reports = load_trust_calibration_history(
        sqlite_path=db_path,
        model_name="sensor-trust",
        model_version="1.0.0",
    )
    assert len(reports) == 2
    frame = trust_calibration_history_frame(reports)
    assert len(frame) == 2
    by_window = frame.set_index("window_id")
    assert by_window.loc["window-small", "policy_sha256"] == "a" * 64
    assert by_window.loc["window-small", "status"] == "insufficient_samples"
    assert by_window.loc["window-001", "status"] == "alert"
    assert by_window.loc["window-001", "brier_score"] == pytest.approx(0.20)
    assert by_window.loc["window-001", "false_accept_rate"] == pytest.approx(0.10)
    assert by_window.loc["window-001", "alert_count"] == 2


def test_dashboard_trust_calibration_history_handles_insufficient_metrics_and_empty() -> None:
    from dashboard.monitoring import trust_calibration_history_frame

    empty = trust_calibration_history_frame([])
    assert empty.empty
    assert "policy_sha256" in empty.columns
    report = _trust_report(status="insufficient_samples")
    frame = trust_calibration_history_frame([report])
    assert len(frame) == 1
    assert frame.iloc[0]["brier_score"] != frame.iloc[0]["brier_score"]
    assert frame.iloc[0]["status"] == "insufficient_samples"


def test_dashboard_trust_calibration_history_validates_selection_and_database(tmp_path) -> None:
    from dashboard.monitoring import load_trust_calibration_history

    with pytest.raises(FileNotFoundError):
        load_trust_calibration_history(sqlite_path=tmp_path / "missing.sqlite3")
    with pytest.raises(ValueError, match="exactly one"):
        load_trust_calibration_history()
    with pytest.raises(ValueError, match="exactly one"):
        load_trust_calibration_history(
            sqlite_path=tmp_path / "any.sqlite3",
            postgres_url="postgresql://not-used/db",
        )
    with pytest.raises(ValueError, match="supplied together"):
        load_trust_calibration_history(
            sqlite_path=tmp_path / "any.sqlite3",
            model_version="1.0.0",
        )

