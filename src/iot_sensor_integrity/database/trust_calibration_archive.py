"""Integrity-checked export, verification and additive restore for Trust Calibration history.

This module never deletes source records. Archives contain canonical JSONL
reports, original creation timestamps and source row identifiers plus a
SHA-256 manifest. Restore is additive/idempotent; conflicting existing
window identities are refused rather than overwritten.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, BinaryIO, Mapping

from .trust_monitoring_records import normalize_trust_calibration_report

_ARCHIVE_SCHEMA_VERSION = 1
_ARCHIVE_TYPE = "iot-sensor-integrity-trust-calibration-history"
_DATA_FILENAME = "trust_calibration_history.jsonl"
_MANIFEST_FILENAME = "manifest.json"
_SOURCE_TABLE = "trust_calibration_monitoring_snapshots"
_MAX_MANIFEST_BYTES = 1024 * 1024
_MAX_ARCHIVE_BYTES = 2 * 1024 * 1024 * 1024
_MAX_RECORD_BYTES = 2 * 1024 * 1024
_MAX_RECORDS = 10_000_000
_REPORT_FIELDS = (
    "model_name",
    "model_version",
    "policy_sha256",
    "dataset_fingerprint",
    "label_policy_fingerprint",
    "window_id",
    "observed_at",
    "sample_count",
    "trusted_label_count",
    "untrusted_label_count",
    "status",
    "baseline_metrics",
    "window_metrics",
    "metric_deltas",
    "alerts",
)
_MANIFEST_FIELDS = {
    "archive_type",
    "schema_version",
    "created_at",
    "source_table",
    "data_file",
    "record_count",
    "first_source_monitoring_id",
    "last_source_monitoring_id",
    "size_bytes",
    "sha256",
}


def _canonical_json_bytes(value: Any) -> bytes:
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("archive content must be finite JSON-compatible data") from exc


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"archive JSON contains duplicate key {key!r}")
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise ValueError(f"archive JSON contains unsupported numeric constant {value}")


def _parse_aware_timestamp(value: Any, field: str) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"{field} must be a valid ISO-8601 timestamp") from exc
    else:
        raise ValueError(f"{field} must be a timezone-aware ISO-8601 timestamp")
    if parsed.tzinfo is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def _validate_archive_envelope(
    value: Any,
    *,
    previous_monitoring_id: int,
    seen_windows: set[tuple[str, str, str]],
) -> tuple[dict[str, Any], int]:
    if not isinstance(value, Mapping) or set(value) != {
        "source_monitoring_id",
        "created_at",
        "report",
    }:
        raise ValueError("archive record must contain exactly source_monitoring_id, created_at and report")
    source_id = value["source_monitoring_id"]
    if (
        isinstance(source_id, bool)
        or not isinstance(source_id, int)
        or source_id <= previous_monitoring_id
    ):
        raise ValueError("archive source_monitoring_id values must be positive and strictly increasing")

    created_at = _parse_aware_timestamp(value["created_at"], "created_at")
    report = value["report"]
    if not isinstance(report, Mapping) or set(report) != set(_REPORT_FIELDS):
        raise ValueError("archive report has missing or unsupported fields")
    normalized = normalize_trust_calibration_report(
        report,
        created_at=created_at,
    )
    logical_key = (
        normalized["model_name"],
        normalized["model_version"],
        normalized["window_id"],
    )
    if logical_key in seen_windows:
        raise ValueError("archive contains a duplicate model/version/window identity")
    seen_windows.add(logical_key)
    report_payload = {field: normalized[field] for field in _REPORT_FIELDS}
    # The normalizer returns observed_at as a timezone-aware datetime for the
    # database layer. The portable archive format stores all timestamps as ISO-8601.
    report_payload["observed_at"] = normalized["observed_at"].isoformat()
    return {
        "source_monitoring_id": source_id,
        "created_at": normalized["created_at"].isoformat(),
        "report": report_payload,
    }, source_id


def _read_manifest(archive_dir: str | Path) -> tuple[Path, dict[str, Any]]:
    supplied_root = Path(archive_dir).expanduser()
    if supplied_root.is_symlink():
        raise ValueError("trust calibration archive directory must not be a symbolic link")
    root = supplied_root.resolve()
    if not root.is_dir():
        raise FileNotFoundError("trust calibration archive directory does not exist")
    entries = {item.name for item in root.iterdir()}
    if entries != {_MANIFEST_FILENAME, _DATA_FILENAME}:
        raise ValueError("archive directory must contain exactly manifest.json and trust_calibration_history.jsonl")
    manifest_path = root / _MANIFEST_FILENAME
    data_path = root / _DATA_FILENAME
    if manifest_path.is_symlink() or data_path.is_symlink():
        raise ValueError("archive files must not be symbolic links")
    if manifest_path.stat().st_size > _MAX_MANIFEST_BYTES:
        raise ValueError("archive manifest exceeds the supported size")
    try:
        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("archive manifest is invalid JSON") from exc
    if not isinstance(manifest, dict) or set(manifest) != _MANIFEST_FIELDS:
        raise ValueError("archive manifest has missing or unsupported fields")
    if manifest["archive_type"] != _ARCHIVE_TYPE:
        raise ValueError("archive type is unsupported")
    if (
        isinstance(manifest["schema_version"], bool)
        or manifest["schema_version"] != _ARCHIVE_SCHEMA_VERSION
    ):
        raise ValueError("archive schema_version is unsupported")
    if manifest["source_table"] != _SOURCE_TABLE or manifest["data_file"] != _DATA_FILENAME:
        raise ValueError("archive source table or data file is unsupported")
    _parse_aware_timestamp(manifest["created_at"], "manifest.created_at")
    for field in ("record_count", "size_bytes"):
        value = manifest[field]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"manifest {field} must be a non-negative integer")
    if manifest["record_count"] > _MAX_RECORDS:
        raise ValueError("archive record_count exceeds the supported limit")
    if manifest["size_bytes"] > _MAX_ARCHIVE_BYTES:
        raise ValueError("archive size exceeds the supported limit")
    digest = manifest["sha256"]
    if (
        not isinstance(digest, str)
        or len(digest) != 64
        or any(character not in "0123456789abcdef" for character in digest)
    ):
        raise ValueError("manifest sha256 must be a lowercase SHA-256 digest")
    first_id = manifest["first_source_monitoring_id"]
    last_id = manifest["last_source_monitoring_id"]
    if manifest["record_count"] == 0:
        if first_id is not None or last_id is not None:
            raise ValueError("empty archive must not declare first/last source IDs")
    elif (
        isinstance(first_id, bool)
        or not isinstance(first_id, int)
        or first_id <= 0
        or isinstance(last_id, bool)
        or not isinstance(last_id, int)
        or last_id < first_id
    ):
        raise ValueError("manifest first/last source monitoring IDs are invalid")
    return data_path, manifest


def _validate_archive_data(
    data_path: Path,
    manifest: Mapping[str, Any],
    *,
    snapshot_path: Path | None = None,
) -> dict[str, Any]:
    digest = hashlib.sha256()
    size_bytes = 0
    record_count = 0
    previous_id = 0
    first_id: int | None = None
    last_id: int | None = None
    seen_windows: set[tuple[str, str, str]] = set()
    output: BinaryIO | None = snapshot_path.open("xb") if snapshot_path else None
    try:
        with data_path.open("rb") as stream:
            while True:
                line = stream.readline(_MAX_RECORD_BYTES + 1)
                if not line:
                    break
                if len(line) > _MAX_RECORD_BYTES:
                    raise ValueError("archive record exceeds the supported line size")
                if not line.endswith(b"\n"):
                    raise ValueError("archive JSONL must end every record with a newline")
                size_bytes += len(line)
                if size_bytes > _MAX_ARCHIVE_BYTES:
                    raise ValueError("archive data exceeds the supported size")
                digest.update(line)
                if output is not None:
                    output.write(line)
                try:
                    value = json.loads(
                        line.decode("utf-8"),
                        object_pairs_hook=_reject_duplicate_keys,
                        parse_constant=_reject_constant,
                    )
                except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                    raise ValueError(f"archive JSONL record {record_count + 1} is invalid") from exc
                normalized, previous_id = _validate_archive_envelope(
                    value,
                    previous_monitoring_id=previous_id,
                    seen_windows=seen_windows,
                )
                if first_id is None:
                    first_id = previous_id
                last_id = previous_id
                record_count += 1
                if record_count > _MAX_RECORDS:
                    raise ValueError("archive record count exceeds the supported limit")
        if output is not None:
            output.flush()
            os.fsync(output.fileno())
    finally:
        if output is not None:
            output.close()

    if size_bytes != manifest["size_bytes"]:
        raise ValueError("archive byte size does not match manifest")
    if digest.hexdigest() != manifest["sha256"]:
        raise ValueError("archive SHA-256 does not match manifest")
    if record_count != manifest["record_count"]:
        raise ValueError("archive record count does not match manifest")
    if first_id != manifest["first_source_monitoring_id"]:
        raise ValueError("archive first source ID does not match manifest")
    if last_id != manifest["last_source_monitoring_id"]:
        raise ValueError("archive last source ID does not match manifest")
    return {
        "record_count": record_count,
        "size_bytes": size_bytes,
        "sha256": digest.hexdigest(),
        "first_source_monitoring_id": first_id,
        "last_source_monitoring_id": last_id,
    }


def verify_trust_calibration_archive(archive_dir: str | Path) -> dict[str, Any]:
    """Verify archive layout, SHA-256, JSONL records, timestamps and row identities."""
    data_path, manifest = _read_manifest(archive_dir)
    verification = _validate_archive_data(data_path, manifest)
    return {**manifest, "verification": "ok", "verified": verification}


def export_trust_calibration_archive(
    store: Any,
    destination: str | Path,
    *,
    page_size: int = 500,
) -> dict[str, Any]:
    """Create an atomic, immutable JSONL archive of all rows up to a fixed ID watermark."""
    if not callable(getattr(store, "trust_calibration_archive_bounds", None)) or not callable(
        getattr(store, "trust_calibration_archive_page", None)
    ):
        raise TypeError("store must expose trust-calibration archive bounds and page methods")
    if isinstance(page_size, bool) or not isinstance(page_size, int) or not 1 <= page_size <= 1000:
        raise ValueError("page_size must be an integer between 1 and 1000")

    target = Path(destination).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    target = target.parent.resolve() / target.name
    if not target.name or target.name in {".", ".."}:
        raise ValueError("archive destination must name a new directory")
    if target.exists() or target.is_symlink():
        raise FileExistsError("archive destination already exists; export never overwrites an archive")

    upper_bound_id, expected_count = store.trust_calibration_archive_bounds()
    if (
        isinstance(upper_bound_id, bool)
        or not isinstance(upper_bound_id, int)
        or upper_bound_id < 0
        or isinstance(expected_count, bool)
        or not isinstance(expected_count, int)
        or expected_count < 0
    ):
        raise ValueError("store returned invalid archive bounds")

    temporary_dir = Path(tempfile.mkdtemp(prefix=f".{target.name}.", dir=target.parent))
    data_path = temporary_dir / _DATA_FILENAME
    digest = hashlib.sha256()
    size_bytes = 0
    exported = 0
    first_id: int | None = None
    last_id: int | None = None
    after_id = 0
    seen_windows: set[tuple[str, str, str]] = set()
    try:
        with data_path.open("xb") as stream:
            while True:
                page = store.trust_calibration_archive_page(
                    after_monitoring_id=after_id,
                    upper_bound_id=upper_bound_id,
                    limit=page_size,
                )
                if not page:
                    break
                for row in page:
                    source_id = row.get("monitoring_id")
                    if (
                        isinstance(source_id, bool)
                        or not isinstance(source_id, int)
                        or source_id <= after_id
                        or source_id > upper_bound_id
                    ):
                        raise ValueError("store archive page returned a non-monotonic source ID")
                    report = {field: row[field] for field in _REPORT_FIELDS}
                    created_at = _parse_aware_timestamp(row.get("created_at"), "created_at")
                    envelope, normalized_id = _validate_archive_envelope(
                        {
                            "source_monitoring_id": source_id,
                            "created_at": created_at.isoformat(),
                            "report": report,
                        },
                        previous_monitoring_id=after_id,
                        seen_windows=seen_windows,
                    )
                    line = _canonical_json_bytes(envelope) + b"\n"
                    if len(line) > _MAX_RECORD_BYTES:
                        raise ValueError("archive record exceeds the supported line size")
                    stream.write(line)
                    digest.update(line)
                    size_bytes += len(line)
                    exported += 1
                    if first_id is None:
                        first_id = normalized_id
                    last_id = normalized_id
                    after_id = normalized_id
                    if exported > _MAX_RECORDS or size_bytes > _MAX_ARCHIVE_BYTES:
                        raise ValueError("archive exceeds the supported record or size limit")
            stream.flush()
            os.fsync(stream.fileno())

        if exported != expected_count:
            raise RuntimeError(
                "archive row count changed or a row disappeared during export; retry from a consistent database state"
            )
        created_at = datetime.now(timezone.utc).isoformat()
        manifest = {
            "archive_type": _ARCHIVE_TYPE,
            "schema_version": _ARCHIVE_SCHEMA_VERSION,
            "created_at": created_at,
            "source_table": _SOURCE_TABLE,
            "data_file": _DATA_FILENAME,
            "record_count": exported,
            "first_source_monitoring_id": first_id,
            "last_source_monitoring_id": last_id,
            "size_bytes": size_bytes,
            "sha256": digest.hexdigest(),
        }
        manifest_path = temporary_dir / _MANIFEST_FILENAME
        with manifest_path.open("xb") as stream:
            stream.write(_canonical_json_bytes(manifest) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        # Verify the exact on-disk bundle before making it visible at destination.
        _validate_archive_data(data_path, manifest)
        if target.exists() or target.is_symlink():
            raise FileExistsError("archive destination appeared during export")
        os.replace(temporary_dir, target)
        return {**manifest, "verification": "ok"}
    except Exception:
        shutil.rmtree(temporary_dir, ignore_errors=True)
        raise


def restore_trust_calibration_archive(
    store: Any,
    archive_dir: str | Path,
) -> dict[str, Any]:
    """Verify first, then add all archive rows without overwriting existing windows.

    Original created_at timestamps are preserved. Re-running the same restore is
    idempotent. If a database error occurs part-way through, completed rows stay
    committed and a retry is safe; conflicting Policy/Window content is refused.
    """
    if not callable(getattr(store, "store_trust_calibration_report", None)) or not callable(
        getattr(store, "trust_calibration_count", None)
    ):
        raise TypeError("store must expose trust calibration store/count methods")

    with tempfile.TemporaryDirectory(prefix="iot-trust-restore-") as directory:
        snapshot_path = Path(directory) / _DATA_FILENAME
        data_path, manifest = _read_manifest(archive_dir)
        _validate_archive_data(data_path, manifest, snapshot_path=snapshot_path)

        before_count = store.trust_calibration_count()
        restored = 0
        with snapshot_path.open("rb") as stream:
            while True:
                line = stream.readline(_MAX_RECORD_BYTES + 1)
                if not line:
                    break
                value = json.loads(
                    line.decode("utf-8"),
                    object_pairs_hook=_reject_duplicate_keys,
                    parse_constant=_reject_constant,
                )
                created_at = _parse_aware_timestamp(value["created_at"], "created_at")
                store.store_trust_calibration_report(
                    value["report"],
                    created_at=created_at,
                )
                restored += 1
        after_count = store.trust_calibration_count()
        added = after_count - before_count
        if added < 0 or added > restored:
            raise RuntimeError("store row count changed unexpectedly during archive restore")
        return {
            "archive_sha256": manifest["sha256"],
            "archive_record_count": manifest["record_count"],
            "restore_attempted": restored,
            "records_added": added,
            "records_already_present": restored - added,
            "database_count_before": before_count,
            "database_count_after": after_count,
            "status": "restored",
        }
