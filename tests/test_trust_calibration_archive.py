"""Integrity, idempotency and provenance tests for Trust Calibration archives."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

import pytest

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.database.trust_calibration_archive import (
    export_trust_calibration_archive,
    restore_trust_calibration_archive,
    verify_trust_calibration_archive,
)


def _report(index: int) -> dict:
    return {
        "model_name": "sensor-trust",
        "model_version": "1.0.0",
        "policy_sha256": hashlib.sha256(f"policy-{index}".encode()).hexdigest(),
        "dataset_fingerprint": hashlib.sha256(f"dataset-{index}".encode()).hexdigest(),
        "label_policy_fingerprint": hashlib.sha256(b"approved-label-protocol").hexdigest(),
        "window_id": f"plant-a-window-{index:04d}",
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


def _store(path):
    store = SQLiteStore(path)
    store.initialize()
    return store


def _insert_history(store, count: int = 3) -> list[datetime]:
    created = []
    for index in range(count):
        created_at = datetime(2026, 12, 1 + index, 10, 30, tzinfo=timezone.utc)
        store.store_trust_calibration_report(_report(index), created_at=created_at)
        created.append(created_at)
    return created


def test_trust_archive_export_uses_keyset_pages_and_preserves_history(tmp_path) -> None:
    source = _store(tmp_path / "source.sqlite3")
    created_at = _insert_history(source, 7)
    archive_dir = tmp_path / "archives" / "trust-history-001"

    try:
        manifest = export_trust_calibration_archive(
            source,
            archive_dir,
            page_size=2,
        )
        verified = verify_trust_calibration_archive(archive_dir)
        assert manifest["record_count"] == 7
        assert manifest["size_bytes"] == (archive_dir / manifest["data_file"]).stat().st_size
        assert verified["verification"] == "ok"
        assert verified["sha256"] == manifest["sha256"]
        assert verified["first_source_monitoring_id"] == 1
        assert verified["last_source_monitoring_id"] == 7

        rows = [
            json.loads(line)
            for line in (archive_dir / manifest["data_file"]).read_text(
                encoding="utf-8"
            ).splitlines()
        ]
        assert [row["source_monitoring_id"] for row in rows] == list(range(1, 8))
        assert [row["created_at"] for row in rows] == [
            item.isoformat() for item in created_at
        ]
        assert rows[0]["report"]["policy_sha256"] == hashlib.sha256(
            b"policy-0"
        ).hexdigest()
        assert rows[0]["report"]["observed_at"] == "2026-12-21T12:00:00+00:00"
    finally:
        source.close()


def test_trust_archive_restore_is_idempotent_and_preserves_identity_and_created_at(
    tmp_path,
) -> None:
    source = _store(tmp_path / "source.sqlite3")
    destination = _store(tmp_path / "restored.sqlite3")
    created_at = _insert_history(source, 5)
    archive_dir = tmp_path / "restore-bundle"
    try:
        manifest = export_trust_calibration_archive(source, archive_dir, page_size=2)
        first = restore_trust_calibration_archive(destination, archive_dir)
        second = restore_trust_calibration_archive(destination, archive_dir)

        assert first["archive_sha256"] == manifest["sha256"]
        assert first["archive_record_count"] == 5
        assert first["records_added"] == 5
        assert first["records_already_present"] == 0
        assert second["records_added"] == 0
        assert second["records_already_present"] == 5
        assert destination.trust_calibration_count() == 5

        restored = destination.trust_calibration_history(limit=20)
        by_window = {item["window_id"]: item for item in restored}
        for index, timestamp in enumerate(created_at):
            row = by_window[f"plant-a-window-{index:04d}"]
            assert row["created_at"] == timestamp.isoformat()
            assert row["policy_sha256"] == _report(index)["policy_sha256"]
            assert row["dataset_fingerprint"] == _report(index)["dataset_fingerprint"]
            assert row["label_policy_fingerprint"] == _report(index)[
                "label_policy_fingerprint"
            ]
            assert row["window_metrics"]["brier_score"] == pytest.approx(0.10)
    finally:
        source.close()
        destination.close()


def test_trust_archive_tampering_is_rejected_before_restore_changes_database(tmp_path) -> None:
    source = _store(tmp_path / "source.sqlite3")
    destination = _store(tmp_path / "restored.sqlite3")
    _insert_history(source, 3)
    archive_dir = tmp_path / "tamper-bundle"
    try:
        manifest = export_trust_calibration_archive(source, archive_dir)
        data_file = archive_dir / manifest["data_file"]
        with data_file.open("ab") as stream:
            stream.write(b'{"tampered":true}\n')
        with pytest.raises(ValueError, match="byte size|SHA-256|record count|archive record must contain"):
            verify_trust_calibration_archive(archive_dir)
        with pytest.raises(ValueError, match="byte size|SHA-256|record count|archive record must contain"):
            restore_trust_calibration_archive(destination, archive_dir)
        assert destination.trust_calibration_count() == 0
    finally:
        source.close()
        destination.close()


def test_trust_archive_refuses_overwrite_and_invalid_page_size(tmp_path) -> None:
    store = _store(tmp_path / "source.sqlite3")
    destination = tmp_path / "immutable-archive"
    try:
        export_trust_calibration_archive(store, destination)
        with pytest.raises(FileExistsError, match="never overwrites"):
            export_trust_calibration_archive(store, destination)
        with pytest.raises(ValueError, match="page_size"):
            export_trust_calibration_archive(
                store,
                tmp_path / "invalid-page-size",
                page_size=0,
            )
    finally:
        store.close()


def test_trust_archive_rejects_duplicate_or_non_monotonic_source_ids(tmp_path) -> None:
    store = _store(tmp_path / "source.sqlite3")
    _insert_history(store, 2)
    archive_dir = tmp_path / "valid-archive"
    try:
        manifest = export_trust_calibration_archive(store, archive_dir, page_size=1)
        data_path = archive_dir / manifest["data_file"]
        records = [
            json.loads(line)
            for line in data_path.read_text(encoding="utf-8").splitlines()
        ]
        records[1]["source_monitoring_id"] = records[0]["source_monitoring_id"]
        content = b"".join(
            json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
            + b"\n"
            for item in records
        )
        data_path.write_bytes(content)
        # Recomputed size/hash alone cannot make an invalid record ordering acceptable.
        manifest["size_bytes"] = len(content)
        manifest["sha256"] = hashlib.sha256(content).hexdigest()
        # The export helper returns an extra verification field for operators;
        # the persisted manifest schema intentionally contains only its fixed fields.
        manifest.pop("verification", None)
        manifest.pop("signature_verification", None)
        (archive_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, sort_keys=True),
            encoding="utf-8",
        )
        with pytest.raises(ValueError, match="strictly increasing"):
            verify_trust_calibration_archive(archive_dir)
    finally:
        store.close()



def test_signed_trust_archive_requires_trusted_key_before_restore(tmp_path) -> None:
    pytest.importorskip("cryptography")
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    source = _store(tmp_path / "signed-source.sqlite3")
    destination = _store(tmp_path / "signed-restored.sqlite3")
    created_at = _insert_history(source, 3)
    archive_dir = tmp_path / "signed-archive"
    signing_key = Ed25519PrivateKey.generate()
    verification_key = signing_key.public_key()
    try:
        manifest = export_trust_calibration_archive(
            source,
            archive_dir,
            page_size=2,
            signing_private_key=signing_key,
            signing_key_id="trust-backup-2026",
        )
        assert (archive_dir / "manifest.signature.json").is_file()
        assert manifest["signature_verification"]["status"] == "verified"

        structural = verify_trust_calibration_archive(archive_dir)
        assert structural["signature_verification"]["status"] == "present_not_verified"
        with pytest.raises(ValueError, match="public key"):
            restore_trust_calibration_archive(destination, archive_dir)

        verified = verify_trust_calibration_archive(
            archive_dir,
            verification_public_key=verification_key,
            trusted_key_id="trust-backup-2026",
            require_signature=True,
        )
        assert verified["signature_verification"]["status"] == "verified"
        with pytest.raises(ValueError, match="trusted key ID"):
            verify_trust_calibration_archive(
                archive_dir,
                verification_public_key=verification_key,
                trusted_key_id="unexpected-key",
            )

        first = restore_trust_calibration_archive(
            destination,
            archive_dir,
            verification_public_key=verification_key,
            trusted_key_id="trust-backup-2026",
            require_signature=True,
        )
        second = restore_trust_calibration_archive(
            destination,
            archive_dir,
            verification_public_key=verification_key,
            trusted_key_id="trust-backup-2026",
            require_signature=True,
        )
        assert first["records_added"] == 3
        assert first["signature_verification"]["status"] == "verified"
        assert second["records_added"] == 0
        assert second["records_already_present"] == 3
        restored = destination.trust_calibration_history(limit=10)
        by_window = {item["window_id"]: item for item in restored}
        for index, timestamp in enumerate(created_at):
            assert by_window[f"plant-a-window-{index:04d}"]["created_at"] == timestamp.isoformat()
    finally:
        source.close()
        destination.close()


def test_signed_trust_archive_rejects_modified_manifest_and_wrong_public_key(tmp_path) -> None:
    pytest.importorskip("cryptography")
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    source = _store(tmp_path / "tamper-source.sqlite3")
    archive_dir = tmp_path / "tamper-signed-archive"
    signing_key = Ed25519PrivateKey.generate()
    try:
        export_trust_calibration_archive(
            source,
            archive_dir,
            signing_private_key=signing_key,
            signing_key_id="trust-backup-2026",
        )
        with pytest.raises(ValueError, match="fingerprint"):
            verify_trust_calibration_archive(
                archive_dir,
                verification_public_key=Ed25519PrivateKey.generate().public_key(),
            )

        manifest_path = archive_dir / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["created_at"] = "2026-12-22T00:00:00+00:00"
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
            encoding="utf-8",
        )
        with pytest.raises(ValueError, match="signature verification failed"):
            verify_trust_calibration_archive(
                archive_dir,
                verification_public_key=signing_key.public_key(),
                trusted_key_id="trust-backup-2026",
                require_signature=True,
            )
    finally:
        source.close()


def test_unsigned_trust_archive_can_be_verified_but_strict_mode_rejects_it(tmp_path) -> None:
    store = _store(tmp_path / "unsigned-source.sqlite3")
    archive_dir = tmp_path / "unsigned-archive"
    try:
        export_trust_calibration_archive(store, archive_dir)
        result = verify_trust_calibration_archive(archive_dir)
        assert result["signature_verification"]["status"] == "unsigned"
        with pytest.raises(ValueError, match="required"):
            verify_trust_calibration_archive(archive_dir, require_signature=True)
    finally:
        store.close()
