"""Immutable, checksum-verified file registry for model artifact metadata.

The registry stores and verifies files; it never deserializes or executes them.
It is intentionally a small local metadata registry, not a deployment platform.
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
_SHA256_PATTERN = re.compile(r"^[a-f0-9]{64}$")
_INDEX_SCHEMA_VERSION = 1


def _validate_component(value: str, field: str) -> str:
    if (
        not isinstance(value, str)
        or not _NAME_PATTERN.fullmatch(value)
        or value.startswith(".")
        or ".." in value
    ):
        raise ValueError(f"{field} must be a safe identifier")
    return value


def _json_safe_mapping(value: Mapping[str, Any] | None, field: str) -> dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise TypeError(f"{field} must be a mapping")
    try:
        normalized = json.loads(json.dumps(dict(value), allow_nan=False))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must contain finite JSON-compatible values") from exc
    return normalized


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class ModelArtifactRegistry:
    """Register immutable model files with metadata and SHA-256 verification.

    Use a trusted, access-controlled directory. Registry updates are atomic for
    one writer at a time across processes using a portable lock file.
    Model files are never unpickled, imported, or executed by this class.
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
        self.artifacts_dir = self.root / "artifacts"
        self.index_path = self.root / "registry.json"
        self.lock_path = self.root / ".registry.lock"
        self.lock_timeout_seconds = float(lock_timeout_seconds)
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        try:
            # Initialization and all writers share the same inter-process lock,
            # preventing a late empty-index write from clobbering a new record.
            with FileLock(str(self.lock_path), timeout=self.lock_timeout_seconds):
                if not self.index_path.exists():
                    self._write_index(
                        {"schema_version": _INDEX_SCHEMA_VERSION, "models": {}}
                    )
                self._read_index()
        except Timeout as exc:
            raise TimeoutError("timed out while opening the model registry") from exc

    def _read_index(self) -> dict[str, Any]:
        try:
            index = json.loads(self.index_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError("model registry index is unreadable") from exc
        if (
            not isinstance(index, dict)
            or index.get("schema_version") != _INDEX_SCHEMA_VERSION
            or not isinstance(index.get("models"), dict)
        ):
            raise ValueError("model registry index has an unsupported schema")
        return index

    def _write_index(self, index: dict[str, Any]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        fd, temporary_name = tempfile.mkstemp(
            prefix=".registry-", suffix=".tmp", dir=self.root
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
        model_name: str,
        version: str,
        algorithm: str,
        framework: str,
        metrics: Mapping[str, Any] | None = None,
        parameters: Mapping[str, Any] | None = None,
        dataset_fingerprint: str | None = None,
        tags: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Serialize concurrent writers and atomically register one model version."""
        try:
            with FileLock(str(self.lock_path), timeout=self.lock_timeout_seconds):
                return self._register_unlocked(
                    source_path,
                    model_name=model_name,
                    version=version,
                    algorithm=algorithm,
                    framework=framework,
                    metrics=metrics,
                    parameters=parameters,
                    dataset_fingerprint=dataset_fingerprint,
                    tags=tags,
                )
        except Timeout as exc:
            raise TimeoutError(
                "timed out waiting for the model registry writer lock"
            ) from exc

    def _register_unlocked(
        self,
        source_path: str | Path,
        *,
        model_name: str,
        version: str,
        algorithm: str,
        framework: str,
        metrics: Mapping[str, Any] | None = None,
        parameters: Mapping[str, Any] | None = None,
        dataset_fingerprint: str | None = None,
        tags: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Copy an artifact into immutable storage and register its metadata."""
        model_name = _validate_component(model_name, "model_name")
        version = _validate_component(version, "version")
        algorithm = _validate_component(algorithm, "algorithm")
        framework = _validate_component(framework, "framework")

        source = Path(source_path).expanduser().resolve()
        if not source.is_file():
            raise FileNotFoundError(f"model artifact does not exist: {source}")
        if dataset_fingerprint is not None and not _SHA256_PATTERN.fullmatch(dataset_fingerprint):
            raise ValueError("dataset_fingerprint must be a lowercase SHA-256 hex digest")

        normalized_metrics = _json_safe_mapping(metrics, "metrics")
        for key, value in normalized_metrics.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"metric {key!r} must be numeric")
            if not math.isfinite(float(value)):
                raise ValueError(f"metric {key!r} must be finite")

        normalized_parameters = _json_safe_mapping(parameters, "parameters")
        normalized_tags = _json_safe_mapping(tags, "tags")
        checksum = _sha256_file(source)
        suffix = source.suffix.lower()
        if suffix and not re.fullmatch(r"\.[a-z0-9]{1,10}", suffix):
            raise ValueError("model artifact file extension is not supported")

        relative_path = Path("artifacts") / model_name / version / f"{checksum}{suffix}"
        destination = (self.root / relative_path).resolve()
        if self.root not in destination.parents:
            raise ValueError("model artifact path escapes registry root")
        key = f"{model_name}@{version}"
        index = self._read_index()
        immutable_metadata = {
            "algorithm": algorithm,
            "framework": framework,
            "dataset_fingerprint": dataset_fingerprint,
            "metrics": normalized_metrics,
            "parameters": normalized_parameters,
            "tags": normalized_tags,
        }
        existing = index["models"].get(key)
        if existing is not None:
            if existing.get("sha256") != checksum:
                raise FileExistsError(
                    f"model version {key} is immutable and already has another checksum"
                )
            if any(existing.get(field) != value for field, value in immutable_metadata.items()):
                raise FileExistsError(
                    f"model version {key} has immutable metadata and cannot be changed"
                )
            if not self.verify(model_name, version):
                raise ValueError(f"registered model artifact {key} failed checksum verification")
            return dict(existing)

        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            # A prior interrupted registration may have left an orphan at the
            # content-addressed path. Never trust it merely because the name
            # contains the expected digest.
            if (
                destination.stat().st_size != source.stat().st_size
                or _sha256_file(destination) != checksum
            ):
                raise ValueError(
                    "an unregistered artifact already occupies the expected checksum path"
                )
        else:
            temporary = destination.with_name(destination.name + ".tmp")
            try:
                shutil.copyfile(source, temporary)
                if _sha256_file(temporary) != checksum:
                    raise OSError("model artifact checksum changed during copy")
                os.replace(temporary, destination)
            finally:
                temporary.unlink(missing_ok=True)

        record = {
            "model_name": model_name,
            "version": version,
            "algorithm": algorithm,
            "framework": framework,
            "artifact_path": relative_path.as_posix(),
            "sha256": checksum,
            "size_bytes": destination.stat().st_size,
            "dataset_fingerprint": dataset_fingerprint,
            "metrics": normalized_metrics,
            "parameters": normalized_parameters,
            "tags": normalized_tags,
            "registered_at": datetime.now(timezone.utc).isoformat(),
        }
        index["models"][key] = record
        self._write_index(index)
        return dict(record)

    def get(self, model_name: str, version: str) -> dict[str, Any]:
        """Return metadata for one registered model version."""
        model_name = _validate_component(model_name, "model_name")
        version = _validate_component(version, "version")
        record = self._read_index()["models"].get(f"{model_name}@{version}")
        if record is None:
            raise KeyError(f"model version {model_name}@{version} is not registered")
        return dict(record)

    def list_models(self) -> list[dict[str, Any]]:
        """Return model metadata sorted by name and version."""
        records = list(self._read_index()["models"].values())
        return sorted(records, key=lambda item: (item["model_name"], item["version"]))

    def verify(self, model_name: str, version: str) -> bool:
        """Verify the registered artifact's path containment and SHA-256 digest."""
        record = self.get(model_name, version)
        relative = Path(record["artifact_path"])
        if relative.is_absolute() or ".." in relative.parts:
            return False
        artifact = (self.root / relative).resolve()
        if self.root not in artifact.parents or not artifact.is_file():
            return False
        if artifact.stat().st_size != record["size_bytes"]:
            return False
        return _sha256_file(artifact) == record["sha256"]
