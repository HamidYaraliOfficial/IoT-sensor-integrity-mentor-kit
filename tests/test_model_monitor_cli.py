"""CSV contract, persistence and exit-code tests for the model-monitor CLI."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.monitoring import cli
from iot_sensor_integrity.registry import ModelArtifactRegistry


def _write_inputs(tmp_path, *, include_labels: bool = True):
    rng = np.random.default_rng(42)
    reference = pd.DataFrame(
        {
            "temperature_z": rng.normal(0.0, 1.0, 80),
            "pressure_delta": rng.normal(0.0, 0.8, 80),
        }
    )
    window = reference.copy(deep=True)
    window["temperature_z"] += 4.0
    window["prediction"] = np.asarray([0, 1] * 40, dtype=int)
    window["inference_latency_ms"] = np.linspace(5.0, 25.0, len(window))
    if include_labels:
        window["true_label"] = np.asarray([0, 1] * 40, dtype=int)
    reference_path = tmp_path / "reference.csv"
    window_path = tmp_path / "window.csv"
    reference.to_csv(reference_path, index=False)
    window.to_csv(window_path, index=False)
    return reference_path, window_path


def _args(reference_path, window_path, db_path, *extra):
    return [
        "--model-name", "sensor-detector",
        "--model-version", "1.2.0",
        "--reference-csv", str(reference_path),
        "--window-csv", str(window_path),
        "--sqlite-path", str(db_path),
        "--observed-at", "2026-12-22T12:00:00+00:00",
        *extra,
    ]


def test_model_monitor_cli_persists_window_and_keeps_ground_truth_separate(
    tmp_path, capsys
) -> None:
    reference_path, window_path = _write_inputs(tmp_path, include_labels=True)
    db_path = tmp_path / "monitor.sqlite3"

    result = cli.main(_args(reference_path, window_path, db_path))
    output = json.loads(capsys.readouterr().out)

    assert result == 0
    assert output["status"] == "stored"
    assert output["model_name"] == "sensor-detector"
    assert output["model_version"] == "1.2.0"
    assert output["sample_count"] == 80
    assert output["labelled_metrics"] is not None
    assert output["alerts"]
    assert output["monitoring_id"] > 0

    store = SQLiteStore(db_path)
    latest = store.latest_monitoring_reports()
    assert len(latest) == 1
    assert latest[0]["monitoring_id"] == output["monitoring_id"]
    assert latest[0]["model_name"] == "sensor-detector"
    assert latest[0]["observed_at"] == "2026-12-22T12:00:00+00:00"
    assert latest[0]["sample_count"] == 80
    assert latest[0]["labelled_metrics"] is not None
    store.close()


def test_model_monitor_cli_verifies_model_registry_and_persists_digest(
    tmp_path, capsys
) -> None:
    reference_path, window_path = _write_inputs(tmp_path, include_labels=False)
    artifact = tmp_path / "weights.bin"
    artifact.write_bytes(b"registered-monitoring-model")
    registry_path = tmp_path / "model-registry"
    registry = ModelArtifactRegistry(registry_path)
    registered = registry.register(
        artifact,
        model_name="sensor-detector",
        version="1.2.0",
        algorithm="isolation-forest",
        framework="scikit-learn",
    )
    db_path = tmp_path / "monitor-registered.sqlite3"

    result = cli.main(
        _args(
            reference_path,
            window_path,
            db_path,
            "--model-registry-dir",
            str(registry_path),
        )
    )
    output = json.loads(capsys.readouterr().out)
    assert result == 0
    assert output["model_artifact_sha256"] == registered["sha256"]

    store = SQLiteStore(db_path)
    try:
        latest = store.latest_monitoring_reports()
        assert len(latest) == 1
        assert latest[0]["model_artifact_sha256"] == registered["sha256"]
        assert store.monitoring_history()[0]["model_artifact_sha256"] == registered["sha256"]
    finally:
        store.close()


@pytest.mark.parametrize("tamper", [False, True])
def test_model_monitor_cli_fails_closed_for_unregistered_or_tampered_model(
    tmp_path, capsys, tamper
) -> None:
    reference_path, window_path = _write_inputs(tmp_path, include_labels=False)
    registry_path = tmp_path / "model-registry"
    registry = ModelArtifactRegistry(registry_path)
    if tamper:
        artifact = tmp_path / "weights.bin"
        artifact.write_bytes(b"registered-monitoring-model")
        record = registry.register(
            artifact,
            model_name="sensor-detector",
            version="1.2.0",
            algorithm="isolation-forest",
            framework="scikit-learn",
        )
        (registry_path / record["artifact_path"]).write_bytes(b"tampered-model")

    db_path = tmp_path / "monitor-rejected.sqlite3"
    result = cli.main(
        _args(
            reference_path,
            window_path,
            db_path,
            "--model-registry-dir",
            str(registry_path),
        )
    )
    error = json.loads(capsys.readouterr().err)
    assert result == 1
    assert error["status"] == "error"
    assert error["error_type"] in {"KeyError", "RuntimeError"}

    store = SQLiteStore(db_path)
    try:
        assert store.monitoring_count() == 0
    finally:
        store.close()


def test_model_monitor_cli_supports_unlabelled_windows(tmp_path, capsys) -> None:
    reference_path, window_path = _write_inputs(tmp_path, include_labels=False)
    result = cli.main(_args(reference_path, window_path, tmp_path / "monitor.sqlite3"))
    output = json.loads(capsys.readouterr().out)
    assert result == 0
    assert output["status"] == "stored"
    assert output["labelled_metrics"] is None


def test_model_monitor_cli_fail_on_alert_returns_two_after_persisting(
    tmp_path, capsys
) -> None:
    reference_path, window_path = _write_inputs(tmp_path)
    db_path = tmp_path / "monitor.sqlite3"
    result = cli.main(
        _args(reference_path, window_path, db_path, "--fail-on-alert")
    )
    output = json.loads(capsys.readouterr().out)
    store = SQLiteStore(db_path)
    assert result == 2
    assert output["alerts"]
    assert store.monitoring_count("sensor-detector", "1.2.0") == 1
    store.close()


@pytest.mark.parametrize(
    ("reference_columns", "window_extra"),
    [
        (["temperature_z", "true_label"], []),
        (["temperature_z"], ["unknown_column"]),
    ],
)
def test_model_monitor_cli_rejects_leaky_or_unexpected_columns(
    tmp_path, capsys, reference_columns, window_extra
) -> None:
    reference_path, window_path = _write_inputs(tmp_path, include_labels=False)
    reference = pd.read_csv(reference_path)
    window = pd.read_csv(window_path)
    reference["true_label"] = 0
    if "temperature_z" in reference_columns and "true_label" not in reference_columns:
        reference = reference[reference_columns]
    if "unknown_column" in window_extra:
        window["unknown_column"] = "unused"
    reference.to_csv(reference_path, index=False)
    window.to_csv(window_path, index=False)

    result = cli.main(_args(reference_path, window_path, tmp_path / "monitor.sqlite3"))
    error = json.loads(capsys.readouterr().err)
    assert result == 1
    assert error["status"] == "error"
    assert error["error_type"] == "ValueError"


def test_model_monitor_cli_rejects_unknown_policy_fields(tmp_path, capsys) -> None:
    reference_path, window_path = _write_inputs(tmp_path)
    policy_path = tmp_path / "policy.json"
    policy_path.write_text('{"unknown_threshold": 1}', encoding="utf-8")
    result = cli.main(
        _args(
            reference_path,
            window_path,
            tmp_path / "monitor.sqlite3",
            "--policy-json",
            str(policy_path),
        )
    )
    error = json.loads(capsys.readouterr().err)
    assert result == 1
    assert error["error_type"] == "ValueError"


def test_model_monitor_cli_rejects_excessive_or_invalid_row_limits(tmp_path, capsys) -> None:
    reference_path, window_path = _write_inputs(tmp_path)
    with pytest.raises(SystemExit) as error:
        cli.main(_args(reference_path, window_path, tmp_path / "monitor.sqlite3", "--max-rows", "0"))
    assert error.value.code == 2


def test_model_monitor_cli_postgres_mode_uses_runtime_url_and_closes_store(
    tmp_path, monkeypatch, capsys
) -> None:
    reference_path, window_path = _write_inputs(tmp_path)

    class FakeStore:
        def __init__(self, url):
            self.url = url
            self.closed = False
            self.report = None

        def health_check(self):
            return {"status": "ok"}

        def store_monitoring_report(self, report):
            self.report = report
            return 77

        def close(self):
            self.closed = True

    fake_store = FakeStore("postgresql://runtime/db")
    monkeypatch.setattr(cli, "PostgresStore", lambda url: fake_store)
    monkeypatch.setenv("IOT_POSTGRES_URL", "postgresql://runtime/db")
    args = [
        "--model-name", "sensor-detector",
        "--model-version", "1.2.0",
        "--reference-csv", str(reference_path),
        "--window-csv", str(window_path),
        "--postgres",
    ]
    result = cli.main(args)
    output = json.loads(capsys.readouterr().out)
    assert result == 0
    assert output["monitoring_id"] == 77
    assert fake_store.report is not None
    assert fake_store.closed is True


def test_model_monitor_cli_does_not_expose_database_connection_errors(
    tmp_path, monkeypatch, capsys
) -> None:
    reference_path, window_path = _write_inputs(tmp_path)

    def fail_store(_url):
        raise RuntimeError("postgresql://user:very-secret-password@db.example/iot")

    monkeypatch.setattr(cli, "PostgresStore", fail_store)
    monkeypatch.setenv("IOT_POSTGRES_URL", "postgresql://runtime/db")
    args = [
        "--model-name", "sensor-detector",
        "--model-version", "1.2.0",
        "--reference-csv", str(reference_path),
        "--window-csv", str(window_path),
        "--postgres",
    ]
    result = cli.main(args)
    captured = capsys.readouterr()
    error = json.loads(captured.err)
    assert result == 1
    assert error == {"status": "error", "error_type": "RuntimeError"}
    assert "secret-password" not in captured.err


def test_model_monitor_cli_rejects_duplicate_csv_headers(tmp_path, capsys) -> None:
    _, window_path = _write_inputs(tmp_path)
    reference_path = tmp_path / "duplicate-reference.csv"
    reference_path.write_text(
        "temperature_z,temperature_z\\n1.0,2.0\\n",
        encoding="utf-8",
    )
    result = cli.main(_args(reference_path, window_path, tmp_path / "monitor.sqlite3"))
    error = json.loads(capsys.readouterr().err)
    assert result == 1
    assert error["error_type"] == "ValueError"


def test_model_monitor_cli_enforces_row_limit_for_both_csv_files(tmp_path, capsys) -> None:
    reference_path, window_path = _write_inputs(tmp_path, include_labels=False)
    result = cli.main(
        _args(reference_path, window_path, tmp_path / "monitor.sqlite3", "--max-rows", "79")
    )
    error = json.loads(capsys.readouterr().err)
    assert result == 1
    assert error == {"status": "error", "error_type": "ValueError"}


def test_model_monitor_cli_requires_timezone_for_observed_at(tmp_path, capsys) -> None:
    reference_path, window_path = _write_inputs(tmp_path, include_labels=False)
    result = cli.main(
        _args(
            reference_path,
            window_path,
            tmp_path / "monitor.sqlite3",
            "--observed-at",
            "2026-12-22T12:00:00",
        )
    )
    error = json.loads(capsys.readouterr().err)
    assert result == 1
    assert error == {"status": "error", "error_type": "ValueError"}
