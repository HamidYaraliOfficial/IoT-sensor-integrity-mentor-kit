"""Immutable, checksum-verified registry for dataset files and provenance metadata.

The registry stores and verifies bytes plus caller-supplied metadata. It does not
infer a license, validate citations, inspect labels, or grant permission to use data.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from filelock import FileLock, Timeout

_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_INDEX_SCHEMA_VERSION = 1
_DATA_ORIGINS = {"synthetic", "external", "field", "user_provided"}


def _validate_component(value: str, field: str) -> str:
    if (
        not isinstance(value, str)
        or not _NAME_PATTERN.fullmatch(value)
        or value.startswith(".")
        or ".." in value
    ):
        raise ValueError(f"{field} must be a safe identifier")
    return value


def _json_safe_mapping(value: Mapping[str, Any], field: str) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{field} must be a mapping")
    try:
        normalized = json.loads(
            json.dumps(dict(value), ensure_ascii=False, allow_nan=False)
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must contain finite JSON-compatible values") from exc
    if not isinstance(normalized, dict) or any(
        not isinstance(key, str) or not key.strip() for key in normalized
    ):
        raise ValueError(f"{field} keys must be non-empty strings")
    return normalized


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _normalize_metadata(metadata: Mapping[str, Any]) -> dict[str, Any]:
    normalized = _json_safe_mapping(metadata, "metadata")
    data_origin = normalized.get("data_origin")
    if not isinstance(data_origin, str) or data_origin not in _DATA_ORIGINS:
        raise ValueError(
            "metadata.data_origin must be one of synthetic, external, field, or user_provided"
        )

    license_name = normalized.get("license", "unknown")
    if not isinstance(license_name, str) or not license_name.strip():
        raise ValueError("metadata.license must be a non-empty string when supplied")
    normalized["license"] = license_name.strip()

    rights_verified = normalized.get("usage_rights_verified", False)
    if not isinstance(rights_verified, bool):
        raise ValueError("metadata.usage_rights_verified must be boolean")
    normalized["usage_rights_verified"] = rights_verified

    if "row_count" in normalized:
        row_count = normalized["row_count"]
        if isinstance(row_count, bool) or not isinstance(row_count, int) or row_count < 0:
            raise ValueError("metadata.row_count must be a non-negative integer")

    if "columns" in normalized:
        columns = normalized["columns"]
        if (
            not isinstance(columns, list)
            or any(not isinstance(item, str) or not item.strip() for item in columns)
            or len(columns) != len(set(columns))
        ):
            raise ValueError("metadata.columns must be a list of unique non-empty strings")

    for field in ("source_url", "doi", "citation", "description", "label_policy"):
        value = normalized.get(field)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise ValueError(f"metadata.{field} must be a non-empty string when supplied")

    return normalized


class DatasetArtifactRegistry:
    """Register immutable dataset files with provenance metadata and SHA-256.

    The registry copies source bytes to content-addressed paths and serializes
    writers across processes with a portable lock file. It never parses or
    executes datasets. Use a trusted, access-controlled registry directory.
    usage_rights_verified is caller-supplied evidence metadata, not an
    independent legal review or permission grant.
    """

    def __init__(
        self,
        root: str | Path,
        *,
        lock_timeout_seconds: float = 30.0,
    ) -> None:
        if (
            isinstance(lock_timeout_seconds, bool)
            or not isinstance(lock_timeout_seconds, (int, float))
            or not math.isfinite(float(lock_timeout_seconds))
            or lock_timeout_seconds <= 0
        ):
            raise ValueError("lock_timeout_seconds must be finite and positive")
        self.root = Path(root).expanduser().resolve()
        self.artifacts_dir = self.root / "artifacts" / "datasets"
        self.index_path = self.root / "dataset-registry.json"
        self.lock_path = self.root / ".dataset-registry.lock"
        self.lock_timeout_seconds = float(lock_timeout_seconds)
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        try:
            with FileLock(str(self.lock_path), timeout=self.lock_timeout_seconds):
                if not self.index_path.exists():
                    self._write_index(
                        {"schema_version": _INDEX_SCHEMA_VERSION, "datasets": {}}
                    )
                self._read_index()
        except Timeout as exc:
            raise TimeoutError("timed out while opening the dataset registry") from exc

    def _read_index(self) -> dict[str, Any]:
        try:
            index = json.loads(self.index_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError("dataset registry index is unreadable") from exc
        if (
            not isinstance(index, dict)
            or index.get("schema_version") != _INDEX_SCHEMA_VERSION
            or not isinstance(index.get("datasets"), dict)
        ):
            raise ValueError("dataset registry index has an unsupported schema")
        return index

    def _write_index(self, index: dict[str, Any]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        fd, temporary_name = tempfile.mkstemp(
            prefix=".dataset-registry-", suffix=".tmp", dir=self.root
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(index, stream, ensure_ascii=False, indent=2, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary_name, self.index_path)
        except Exception:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
            raise

    def register(
        self,
        source_path: str | Path,
        *,
        dataset_id: str,
        version: str,
        metadata: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Register one immutable dataset version; identical re-registration is idempotent."""
        try:
            with FileLock(str(self.lock_path), timeout=self.lock_timeout_seconds):
                return self._register_unlocked(
                    source_path,
                    dataset_id=dataset_id,
                    version=version,
                    metadata=metadata,
                )
        except Timeout as exc:
            raise TimeoutError(
                "timed out waiting for the dataset registry writer lock"
            ) from exc

    def _register_unlocked(
        self,
        source_path: str | Path,
        *,
        dataset_id: str,
        version: str,
        metadata: Mapping[str, Any],
    ) -> dict[str, Any]:
        dataset_id = _validate_component(dataset_id, "dataset_id")
        version = _validate_component(version, "version")
        normalized_metadata = _normalize_metadata(metadata)

        source = Path(source_path).expanduser().resolve()
        if not source.is_file():
            raise FileNotFoundError(f"dataset file does not exist: {source}")
        checksum = _sha256_file(source)
        suffix = source.suffix.lower()
        if suffix and not re.fullmatch(r"\.[a-z0-9]{1,10}", suffix):
            raise ValueError("dataset file extension is not supported")

        relative_path = Path("artifacts") / "datasets" / dataset_id / version / f"{checksum}{suffix}"
        destination = (self.root / relative_path).resolve()
        if self.root not in destination.parents:
            raise ValueError("dataset artifact path escapes registry root")
        key = f"{dataset_id}@{version}"
        index = self._read_index()
        existing = index["datasets"].get(key)
        if existing is not None:
            if existing.get("sha256") != checksum:
                raise FileExistsError(
                    f"dataset version {key} is immutable and already has another checksum"
                )
            if existing.get("metadata") != normalized_metadata:
                raise FileExistsError(
                    f"dataset version {key} has immutable metadata and cannot be changed"
                )
            if not self.verify(dataset_id, version):
                raise ValueError(f"registered dataset {key} failed checksum verification")
            return dict(existing)

        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            if (
                destination.stat().st_size != source.stat().st_size
                or _sha256_file(destination) != checksum
            ):
                raise ValueError(
                    "an unregistered dataset already occupies the expected checksum path"
                )
        else:
            temporary = destination.with_name(destination.name + ".tmp")
            try:
                shutil.copyfile(source, temporary)
                if _sha256_file(temporary) != checksum:
                    raise OSError("dataset checksum changed during copy")
                os.replace(temporary, destination)
            finally:
                temporary.unlink(missing_ok=True)

        record = {
            "dataset_id": dataset_id,
            "version": version,
            "artifact_path": relative_path.as_posix(),
            "sha256": checksum,
            "size_bytes": destination.stat().st_size,
            "metadata": normalized_metadata,
            "registered_at": datetime.now(timezone.utc).isoformat(),
        }
        index["datasets"][key] = record
        self._write_index(index)
        return dict(record)

    def get(self, dataset_id: str, version: str) -> dict[str, Any]:
        """Return metadata for one registered dataset version."""
        dataset_id = _validate_component(dataset_id, "dataset_id")
        version = _validate_component(version, "version")
        record = self._read_index()["datasets"].get(f"{dataset_id}@{version}")
        if record is None:
            raise KeyError(f"dataset version {dataset_id}@{version} is not registered")
        return dict(record)

    def list_datasets(self) -> list[dict[str, Any]]:
        """Return dataset records sorted by dataset ID and version."""
        records = list(self._read_index()["datasets"].values())
        return sorted(records, key=lambda item: (item["dataset_id"], item["version"]))

    def verify(self, dataset_id: str, version: str) -> bool:
        """Verify the registered file's path containment, byte count and SHA-256."""
        record = self.get(dataset_id, version)
        relative = Path(record["artifact_path"])
        if relative.is_absolute() or ".." in relative.parts:
            return False
        artifact = (self.root / relative).resolve()
        if self.root not in artifact.parents or not artifact.is_file():
            return False
        if artifact.stat().st_size != record["size_bytes"]:
            return False
        return _sha256_file(artifact) == record["sha256"]
