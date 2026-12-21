"""Validation and canonical serialization for persisted online detector state."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

_MONITOR_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_MAX_STATE_BYTES = 16 * 1024 * 1024


class OnlineMonitorStateConflictError(RuntimeError):
    """Raised when a compare-and-swap revision is stale or already exists."""


class OnlineMonitorStateCorruptError(ValueError):
    """Raised when stored online-monitor state fails integrity validation."""


def normalize_monitor_id(monitor_id: str) -> str:
    """Validate a stable, bounded identifier for one logical online monitor."""
    if not isinstance(monitor_id, str) or not _MONITOR_ID.fullmatch(monitor_id):
        raise ValueError(
            "monitor_id must start with an alphanumeric character and contain "
            "at most 128 letters, digits, dots, underscores, colons, or hyphens"
        )
    return monitor_id


def normalize_expected_revision(expected_revision: int) -> int:
    """Validate the caller's optimistic-lock version (zero means create-only)."""
    if (
        isinstance(expected_revision, bool)
        or not isinstance(expected_revision, int)
        or expected_revision < 0
    ):
        raise ValueError("expected_revision must be a non-negative integer")
    return expected_revision


def prepare_online_monitor_state(
    monitor_id: str,
    snapshot: Mapping[str, Any],
) -> dict[str, Any]:
    """Build a bounded canonical JSON record and its SHA-256 integrity digest."""
    normalized_id = normalize_monitor_id(monitor_id)
    if not isinstance(snapshot, Mapping):
        raise TypeError("snapshot must be a mapping")
    if set(snapshot) != {"schema_version", "config", "sensors"}:
        raise ValueError("snapshot must contain schema_version, config, and sensors")

    schema_version = snapshot.get("schema_version")
    if (
        isinstance(schema_version, bool)
        or not isinstance(schema_version, int)
        or schema_version < 1
    ):
        raise ValueError("snapshot schema_version must be a positive integer")

    config = snapshot.get("config")
    sensors = snapshot.get("sensors")
    if not isinstance(config, Mapping) or not isinstance(sensors, Mapping):
        raise ValueError("snapshot config and sensors must be mappings")
    if any(not isinstance(key, str) for key in config):
        raise ValueError("snapshot config keys must be strings")
    if any(not isinstance(key, str) or not key.strip() for key in sensors):
        raise ValueError("snapshot sensor identifiers must be non-empty strings")
    if any(not isinstance(value, Mapping) for value in sensors.values()):
        raise ValueError("each snapshot sensor state must be a mapping")

    try:
        state_json = json.dumps(
            dict(snapshot),
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("snapshot must contain only finite JSON-compatible values") from exc

    encoded = state_json.encode("utf-8")
    if len(encoded) > _MAX_STATE_BYTES:
        raise ValueError(f"snapshot exceeds the {_MAX_STATE_BYTES}-byte storage limit")
    digest = hashlib.sha256(encoded).hexdigest()
    return {
        "monitor_id": normalized_id,
        "schema_version": schema_version,
        "state_json": state_json,
        "state_sha256": digest,
        "updated_at": datetime.now(timezone.utc),
    }


def decode_online_monitor_state(
    *,
    monitor_id: str,
    schema_version: int,
    revision: int,
    state_json: str,
    state_sha256: str,
    updated_at: Any,
) -> dict[str, Any]:
    """Verify a stored payload and return its decoded state record."""
    normalized_id = normalize_monitor_id(monitor_id)
    if isinstance(schema_version, bool) or not isinstance(schema_version, int) or schema_version < 1:
        raise OnlineMonitorStateCorruptError("stored schema_version is invalid")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise OnlineMonitorStateCorruptError("stored revision is invalid")
    if not isinstance(state_json, str) or not isinstance(state_sha256, str):
        raise OnlineMonitorStateCorruptError("stored state payload or digest is invalid")

    encoded = state_json.encode("utf-8")
    if len(encoded) > _MAX_STATE_BYTES:
        raise OnlineMonitorStateCorruptError("stored state exceeds the size limit")
    actual_digest = hashlib.sha256(encoded).hexdigest()
    if not hmac.compare_digest(actual_digest, state_sha256.strip()):
        raise OnlineMonitorStateCorruptError("stored online-monitor state SHA-256 mismatch")

    try:
        state = json.loads(state_json)
        normalized = prepare_online_monitor_state(normalized_id, state)
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        raise OnlineMonitorStateCorruptError("stored online-monitor state is invalid") from exc
    if normalized["schema_version"] != schema_version:
        raise OnlineMonitorStateCorruptError("stored schema_version does not match the payload")
    if not hmac.compare_digest(normalized["state_sha256"], state_sha256.strip()):
        raise OnlineMonitorStateCorruptError("stored online-monitor state is not canonical")

    return {
        "monitor_id": normalized_id,
        "schema_version": schema_version,
        "revision": revision,
        "state": state,
        "state_sha256": state_sha256.strip(),
        "updated_at": updated_at.isoformat() if hasattr(updated_at, "isoformat") else str(updated_at),
    }
