"""CLI tests for immutable Trust Calibration archive export and restore."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

import pytest

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.database.trust_archive_cli import main


def _report(index: int) -> dict:
    return {
        "model_name": "sensor-trust",
        "model_version": "1.0.0",
        "policy_sha256": hashlib.sha256(f"policy-{index}".encode()).hexdigest(),
        "dataset_fingerprint": hashlib.sha256(f"dataset-{index}".encode()).hexdigest(),
        "label_policy_fingerprint": hashlib.sha256(b"label-policy").hexdigest(),
        "window_id": f"site-a-{index}",
        "observed_at": f"2026-12-2{index + 1}T12:00:00+00:00",
        "sample_count": 40,
        "trusted_label_count": 20,
        "untrusted_label_count": 20,
        "status": "ok",
        "baseline_metrics": {
            "brier_score": 0.08,
            "log_loss": 0.25,
            "expected_calibration_error": 0.04,
            "false_accept_rate": 0.02,
            "trusted_recall": 0.90,
        },
        "window_metrics": {
            "accuracy": 0.90,
            "precision": 0.92,
            "trusted_recall": 0.88,
            "false_accept_rate": 0.04,
            "specificity": 0.96,
            "balanced_accuracy": 0.92,
            "f1": 0.90,
            "brier_score": 0.10,
            "log_loss": 0.30,
            "expected_calibration_error": 0.06,
            "maximum_calibration_error": 0.12,
            "mean_predicted_trust_probability": 0.61,
            "observed_trusted_rate": 0.60,
        },
        "metric_deltas": {
            "brier_score": 0.02,
            "log_loss": 0.05,
            "expected_calibration_error": 0.02,
            "false_accept_rate": 0.02,
            "trusted_recall": -0.02,
        },
        "alerts": [],
    }


def _source_database(path, count: int = 3) -> None:
    store = SQLiteStore(path)
    store.initialize()
    try:
        for index in range(count):
            store.store_trust_calibration_report(
                _report(index),
                created_at=datetime(
                    2026, 12, 1 + index, 10, 0, tzinfo=timezone.utc
                ),
            )
    finally:
        store.close()


def test_archive_cli_exports_verifies_and_restores_idempotently(tmp_path, capsys) -> None:
    source = tmp_path / "source.sqlite3"
    restored = tmp_path / "restored.sqlite3"
    archive = tmp_path / "archive-bundle"
    _source_database(source, count=3)

    assert main([
        "export",
        "--sqlite-path", str(source),
        "--archive-dir", str(archive),
        "--page-size", "2",
    ]) == 0
    export_result = json.loads(capsys.readouterr().out)
    assert export_result["record_count"] == 3
    assert export_result["verification"] == "ok"

    assert main(["verify", "--archive-dir", str(archive)]) == 0
    verify_result = json.loads(capsys.readouterr().out)
    assert verify_result["verification"] == "ok"
    assert verify_result["sha256"] == export_result["sha256"]

    assert main([
        "restore",
        "--sqlite-path", str(restored),
        "--archive-dir", str(archive),
    ]) == 0
    first_restore = json.loads(capsys.readouterr().out)
    assert first_restore["records_added"] == 3
    assert first_restore["records_already_present"] == 0

    assert main([
        "restore",
        "--sqlite-path", str(restored),
        "--archive-dir", str(archive),
    ]) == 0
    second_restore = json.loads(capsys.readouterr().out)
    assert second_restore["records_added"] == 0
    assert second_restore["records_already_present"] == 3

    store = SQLiteStore(restored)
    try:
        assert store.trust_calibration_count() == 3
        assert {
            item["created_at"] for item in store.trust_calibration_history(limit=10)
        } == {
            datetime(2026, 12, 1 + index, 10, 0, tzinfo=timezone.utc).isoformat()
            for index in range(3)
        }
    finally:
        store.close()


def test_archive_cli_refuses_corrupt_archive_and_does_not_mutate_target(
    tmp_path, capsys
) -> None:
    source = tmp_path / "source.sqlite3"
    target = tmp_path / "target.sqlite3"
    archive = tmp_path / "archive-bundle"
    _source_database(source, count=2)

    assert main([
        "export",
        "--sqlite-path", str(source),
        "--archive-dir", str(archive),
    ]) == 0
    capsys.readouterr()

    data = archive / "trust_calibration_history.jsonl"
    data.write_bytes(data.read_bytes() + b'{"bad":true}\n')
    assert main(["verify", "--archive-dir", str(archive)]) == 1
    assert json.loads(capsys.readouterr().err)["error_type"] == "ValueError"

    assert main([
        "restore",
        "--sqlite-path", str(target),
        "--archive-dir", str(archive),
    ]) == 1
    assert json.loads(capsys.readouterr().err)["error_type"] == "ValueError"
    store = SQLiteStore(target)
    try:
        assert store.trust_calibration_count() == 0
    finally:
        store.close()


def test_archive_cli_export_never_overwrites_an_existing_bundle(tmp_path, capsys) -> None:
    source = tmp_path / "source.sqlite3"
    archive = tmp_path / "archive-bundle"
    _source_database(source, count=1)
    args = [
        "export",
        "--sqlite-path", str(source),
        "--archive-dir", str(archive),
    ]
    assert main(args) == 0
    capsys.readouterr()
    assert main(args) == 1
    assert json.loads(capsys.readouterr().err)["error_type"] == "FileExistsError"



def test_archive_cli_signs_and_authenticates_restore_before_writes(tmp_path, capsys) -> None:
    pytest.importorskip("cryptography")
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    source = tmp_path / "signed-source.sqlite3"
    restored = tmp_path / "signed-restored.sqlite3"
    archive = tmp_path / "signed-archive"
    private_path = tmp_path / "signing-key.pem"
    public_path = tmp_path / "verification-key.pem"
    _source_database(source, count=2)

    private_key = Ed25519PrivateKey.generate()
    private_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    if private_path.stat().st_mode & 0o777 != 0o600 and __import__("os").name != "nt":
        private_path.chmod(0o600)
    public_path.write_bytes(
        private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )

    assert main([
        "export",
        "--sqlite-path", str(source),
        "--archive-dir", str(archive),
        "--signing-private-key", str(private_path),
        "--signing-key-id", "trust-backup-2026",
    ]) == 0
    export_result = json.loads(capsys.readouterr().out)
    assert export_result["signature_verification"]["status"] == "verified"

    assert main(["verify", "--archive-dir", str(archive)]) == 0
    untrusted = json.loads(capsys.readouterr().out)
    assert untrusted["signature_verification"]["status"] == "present_not_verified"

    assert main([
        "restore",
        "--archive-dir", str(archive),
        "--sqlite-path", str(restored),
    ]) == 1
    assert json.loads(capsys.readouterr().err)["error_type"] == "ValueError"

    verify_args = [
        "verify",
        "--archive-dir", str(archive),
        "--verification-public-key", str(public_path),
        "--trusted-key-id", "trust-backup-2026",
        "--require-signature",
    ]
    assert main(verify_args) == 0
    verified = json.loads(capsys.readouterr().out)
    assert verified["signature_verification"]["status"] == "verified"

    restore_args = [
        "restore",
        "--archive-dir", str(archive),
        "--sqlite-path", str(restored),
        "--verification-public-key", str(public_path),
        "--trusted-key-id", "trust-backup-2026",
        "--require-signature",
    ]
    assert main(restore_args) == 0
    restored_result = json.loads(capsys.readouterr().out)
    assert restored_result["records_added"] == 2
    assert restored_result["signature_verification"]["status"] == "verified"
