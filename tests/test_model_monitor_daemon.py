"""Inbox processing, retry and single-host locking tests for model monitoring."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from filelock import FileLock

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.monitoring import daemon
from iot_sensor_integrity.registry import ModelArtifactRegistry


def _write_inputs(root: Path) -> tuple[Path, Path]:
    root.mkdir(parents=True, exist_ok=True)
    reference = pd.DataFrame(
        {"temperature_z": np.linspace(-1.0, 1.0, 40)}
    )
    reference_path = root / "reference.csv"
    reference.to_csv(reference_path, index=False)
    return reference_path, root


def _write_window(inbox: Path, name: str = "window.csv") -> Path:
    window = pd.DataFrame(
        {
            "temperature_z": np.linspace(-1.0, 1.0, 40),
            "prediction": np.zeros(40, dtype=int),
            "inference_latency_ms": np.full(40, 4.0),
        }
    )
    path = inbox / name
    window.to_csv(path, index=False)
    return path


def _run_once_args(
    reference: Path,
    inbox: Path,
    archive: Path,
    database: Path,
    *extra: str,
) -> list[str]:
    return [
        "--model-name", "sensor-detector",
        "--model-version", "1.2.0",
        "--reference-csv", str(reference),
        "--inbox-dir", str(inbox),
        "--archive-dir", str(archive),
        "--sqlite-path", str(database),
        "--once",
        *extra,
    ]


def test_daemon_processes_and_archives_a_valid_window(tmp_path: Path) -> None:
    reference, _ = _write_inputs(tmp_path)
    inbox = tmp_path / "inbox"
    archive = tmp_path / "processed"
    database = tmp_path / "monitoring.sqlite3"
    inbox.mkdir()
    source = _write_window(inbox)

    report = daemon.process_inbox_once(
        inbox_dir=inbox,
        archive_dir=archive,
        model_name="sensor-detector",
        model_version="1.2.0",
        reference_csv=reference,
        sqlite_path=database,
    )

    assert report["scanned"] == 1
    assert report["processed"] == 1
    assert report["duplicates"] == 0
    assert report["failed"] == 0
    assert not source.exists()
    archived = list(archive.glob("*.csv"))
    assert len(archived) == 1
    assert archived[0].name.startswith(daemon._sha256_file(archived[0])[:16])

    manifest = json.loads((archive / daemon._MANIFEST_NAME).read_text(encoding="utf-8"))
    digest = daemon._sha256_file(archived[0])
    assert digest in manifest["processed"]
    assert manifest["processed"][digest]["monitoring_id"] == 1

    store = SQLiteStore(database)
    try:
        assert store.monitoring_count("sensor-detector", "1.2.0") == 1
        latest = store.latest_monitoring_reports()
        assert len(latest) == 1
        assert latest[0]["sample_count"] == 40
    finally:
        store.close()


def test_daemon_verifies_and_records_registered_model_digest(tmp_path: Path) -> None:
    reference, _ = _write_inputs(tmp_path)
    inbox = tmp_path / "inbox"
    archive = tmp_path / "processed"
    database = tmp_path / "monitoring.sqlite3"
    inbox.mkdir()
    _write_window(inbox)

    artifact = tmp_path / "weights.bin"
    artifact.write_bytes(b"daemon-registered-model")
    registry_path = tmp_path / "model-registry"
    registry = ModelArtifactRegistry(registry_path)
    registered = registry.register(
        artifact,
        model_name="sensor-detector",
        version="1.2.0",
        algorithm="isolation-forest",
        framework="scikit-learn",
    )

    result = daemon.process_inbox_once(
        inbox_dir=inbox,
        archive_dir=archive,
        model_name="sensor-detector",
        model_version="1.2.0",
        reference_csv=reference,
        model_registry_dir=registry_path,
        sqlite_path=database,
    )

    assert result["processed"] == 1
    assert result["failed"] == 0
    manifest = json.loads((archive / daemon._MANIFEST_NAME).read_text(encoding="utf-8"))
    processed = next(iter(manifest["processed"].values()))
    assert processed["model_artifact_sha256"] == registered["sha256"]

    store = SQLiteStore(database)
    try:
        latest = store.latest_monitoring_reports()
        assert latest[0]["model_artifact_sha256"] == registered["sha256"]
    finally:
        store.close()


def test_daemon_keeps_window_unprocessed_when_registered_model_is_missing(
    tmp_path: Path,
) -> None:
    reference, _ = _write_inputs(tmp_path)
    inbox = tmp_path / "inbox"
    archive = tmp_path / "processed"
    database = tmp_path / "monitoring.sqlite3"
    inbox.mkdir()
    source = _write_window(inbox)
    registry_path = tmp_path / "empty-model-registry"
    ModelArtifactRegistry(registry_path)

    result = daemon.process_inbox_once(
        inbox_dir=inbox,
        archive_dir=archive,
        model_name="sensor-detector",
        model_version="1.2.0",
        reference_csv=reference,
        model_registry_dir=registry_path,
        sqlite_path=database,
    )
    assert result["failed"] == 1
    assert result["processed"] == 0
    assert source.is_file()
    store = SQLiteStore(database)
    try:
        assert store.monitoring_count() == 0
    finally:
        store.close()


def test_daemon_deduplicates_identical_window_content(tmp_path: Path) -> None:
    reference, _ = _write_inputs(tmp_path)
    inbox = tmp_path / "inbox"
    archive = tmp_path / "processed"
    database = tmp_path / "monitoring.sqlite3"
    inbox.mkdir()
    first = _write_window(inbox, "a-window.csv")
    second = inbox / "b-window.csv"
    shutil.copyfile(first, second)

    report = daemon.process_inbox_once(
        inbox_dir=inbox,
        archive_dir=archive,
        model_name="sensor-detector",
        model_version="1.2.0",
        reference_csv=reference,
        sqlite_path=database,
    )

    assert report["scanned"] == 2
    assert report["processed"] == 1
    assert report["duplicates"] == 1
    assert report["failed"] == 0
    assert len(list(archive.glob("*.csv"))) == 2
    store = SQLiteStore(database)
    try:
        assert store.monitoring_count("sensor-detector", "1.2.0") == 1
    finally:
        store.close()


def test_daemon_keeps_invalid_windows_in_inbox_for_retry(tmp_path: Path) -> None:
    reference, _ = _write_inputs(tmp_path)
    inbox = tmp_path / "inbox"
    archive = tmp_path / "processed"
    database = tmp_path / "monitoring.sqlite3"
    inbox.mkdir()
    invalid = inbox / "bad-window.csv"
    invalid.write_text("wrong_column\n1\n", encoding="utf-8")

    report = daemon.process_inbox_once(
        inbox_dir=inbox,
        archive_dir=archive,
        model_name="sensor-detector",
        model_version="1.2.0",
        reference_csv=reference,
        sqlite_path=database,
    )

    assert report["failed"] == 1
    assert report["processed"] == 0
    assert invalid.exists()
    assert list(archive.glob("*.csv")) == []
    store = SQLiteStore(database)
    store.initialize()
    try:
        assert store.monitoring_count() == 0
    finally:
        store.close()


def test_daemon_rejects_reference_file_inside_inbox(tmp_path: Path) -> None:
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    reference = inbox / "reference.csv"
    reference.write_text("temperature_z\n1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="reference CSV must be outside"):
        daemon.process_inbox_once(
            inbox_dir=inbox,
            archive_dir=tmp_path / "processed",
            model_name="sensor-detector",
            model_version="1.2.0",
            reference_csv=reference,
            sqlite_path=tmp_path / "monitoring.sqlite3",
        )


def test_daemon_enforces_window_file_size_limit(tmp_path: Path) -> None:
    reference, _ = _write_inputs(tmp_path)
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    source = _write_window(inbox)
    with pytest.raises(ValueError, match="max_window_bytes must be a positive integer"):
        daemon.process_inbox_once(
            inbox_dir=inbox,
            archive_dir=tmp_path / "processed",
            model_name="sensor-detector",
            model_version="1.2.0",
            reference_csv=reference,
            max_window_bytes=0,
            sqlite_path=tmp_path / "monitoring.sqlite3",
        )
    report = daemon.process_inbox_once(
        inbox_dir=inbox,
        archive_dir=tmp_path / "processed",
        model_name="sensor-detector",
        model_version="1.2.0",
        reference_csv=reference,
        max_window_bytes=10,
        sqlite_path=tmp_path / "monitoring.sqlite3",
    )
    assert report["failed"] == 1
    assert source.exists()


def test_daemon_once_command_reports_summary_and_lock_contention(
    tmp_path: Path, capsys
) -> None:
    reference, _ = _write_inputs(tmp_path)
    inbox = tmp_path / "inbox"
    archive = tmp_path / "processed"
    database = tmp_path / "monitoring.sqlite3"
    inbox.mkdir()
    _write_window(inbox)
    args = _run_once_args(reference, inbox, archive, database)
    assert daemon.main(args) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["processed"] == 1

    lock_path = tmp_path / ".daemon.lock"
    with FileLock(str(lock_path)):
        locked_args = [*args, "--lock-path", str(lock_path)]
        assert daemon.main(locked_args) == 1
    assert "Another model monitoring daemon holds the lock" in capsys.readouterr().err


def test_archive_rejects_bytes_changed_after_monitoring_and_returns_input_to_inbox(
    tmp_path: Path,
) -> None:
    inbox = tmp_path / "inbox"
    archive = tmp_path / "processed"
    inbox.mkdir()
    source = inbox / "window.csv"
    source.write_text("value\\n1\\n", encoding="utf-8")
    archive.mkdir()
    incorrect_digest = "0" * 64

    with pytest.raises(RuntimeError, match="changed while being archived"):
        daemon._move_and_verify(source, archive, incorrect_digest)

    assert source.is_file()
    assert source.read_text(encoding="utf-8") == "value\\n1\\n"
    assert list(archive.glob("*.csv")) == []


def test_once_command_returns_json_error_for_corrupt_manifest(tmp_path: Path, capsys) -> None:
    reference, _ = _write_inputs(tmp_path)
    inbox = tmp_path / "inbox"
    archive = tmp_path / "processed"
    database = tmp_path / "monitoring.sqlite3"
    inbox.mkdir()
    archive.mkdir()
    (archive / daemon._MANIFEST_NAME).write_text("{invalid", encoding="utf-8")

    result = daemon.main(_run_once_args(reference, inbox, archive, database))
    error = json.loads(capsys.readouterr().err)
    assert result == 1
    assert error == {"status": "error", "error_type": "RuntimeError"}
