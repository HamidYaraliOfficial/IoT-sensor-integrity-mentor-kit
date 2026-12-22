"""Canonical integrity records for durable online stream checkpoints and events."""
from __future__ import annotations

import hashlib
import hmac
import json
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from .online_state_records import normalize_monitor_id, prepare_online_monitor_state


class OnlineStreamStateConflictError(RuntimeError):
    """Raised when a stream cursor or revision changed during a compare-and-swap."""


class OnlineStreamSequenceConflictError(RuntimeError):
    """Raised when a sequence cannot be committed at the current stream position."""


class OnlineStreamStateCorruptError(ValueError):
    """Raised when a stored stream state or event fails integrity validation."""


def _canonical_json(value: Any, *, name: str) -> tuple[str, str]:
    try:
        payload = json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must contain finite JSON-compatible values") from exc
    return payload, hashlib.sha256(payload.encode("utf-8")).hexdigest()


def prepare_online_stream_state(
    stream_id: str,
    device_id: str,
    snapshot: Mapping[str, Any],
    *,
    last_sequence: int = 0,
    last_event_id: str = "",
) -> dict[str, Any]:
    """Validate and hash one device stream's monitor state and sequence cursor."""
    normalized_stream = normalize_monitor_id(stream_id)
    if not isinstance(device_id, str) or not device_id.strip() or len(device_id) > 256:
        raise ValueError("device_id must be a non-empty string of at most 256 characters")
    if (
        isinstance(last_sequence, bool)
        or not isinstance(last_sequence, int)
        or last_sequence < 0
    ):
        raise ValueError("last_sequence must be a non-negative integer")
    if not isinstance(last_event_id, str) or len(last_event_id) > 512:
        raise ValueError("last_event_id must be a string of at most 512 characters")
    if last_sequence == 0 and last_event_id:
        raise ValueError("last_event_id must be empty when last_sequence is zero")
    if last_sequence > 0 and not last_event_id:
        raise ValueError("last_event_id is required when last_sequence is positive")
    if not isinstance(snapshot, Mapping):
        raise TypeError("snapshot must be a mapping")
    validated_snapshot = prepare_online_monitor_state(normalized_stream, snapshot)
    envelope = {
        "schema_version": 1,
        "device_id": device_id.strip(),
        "last_sequence": last_sequence,
        "last_event_id": last_event_id,
        "monitor_state": snapshot,
    }
    state_json, digest = _canonical_json(envelope, name="online stream state")
    return {
        "stream_id": normalized_stream,
        "device_id": device_id.strip(),
        "schema_version": 1,
        "last_sequence": last_sequence,
        "last_event_id": last_event_id,
        "state_json": state_json,
        "state_sha256": digest,
        "updated_at": datetime.now(timezone.utc),
        "monitor_state_sha256": validated_snapshot["state_sha256"],
    }


def decode_online_stream_state(
    *,
    stream_id: str,
    device_id: str,
    schema_version: int,
    revision: int,
    last_sequence: int,
    last_event_id: str,
    state_json: str,
    state_sha256: str,
    updated_at: Any,
) -> dict[str, Any]:
    """Verify the checkpoint envelope, embedded monitor schema and DB columns."""
    normalized_stream = normalize_monitor_id(stream_id)
    if schema_version != 1 or revision < 1 or last_sequence < 0:
        raise OnlineStreamStateCorruptError("stored online stream metadata is invalid")
    if not isinstance(state_json, str) or not isinstance(state_sha256, str):
        raise OnlineStreamStateCorruptError("stored online stream payload or digest is invalid")
    actual = hashlib.sha256(state_json.encode("utf-8")).hexdigest()
    if not hmac.compare_digest(actual, state_sha256.strip()):
        raise OnlineStreamStateCorruptError("online stream state SHA-256 mismatch")
    try:
        envelope = json.loads(state_json)
        if set(envelope) != {
            "schema_version", "device_id", "last_sequence", "last_event_id", "monitor_state"
        }:
            raise ValueError("unsupported envelope")
        normalized = prepare_online_stream_state(
            normalized_stream,
            envelope["device_id"],
            envelope["monitor_state"],
            last_sequence=envelope["last_sequence"],
            last_event_id=envelope["last_event_id"],
        )
    except (TypeError, ValueError, KeyError, json.JSONDecodeError) as exc:
        raise OnlineStreamStateCorruptError("stored online stream state is invalid") from exc
    if (
        normalized["device_id"] != device_id
        or normalized["schema_version"] != schema_version
        or normalized["last_sequence"] != last_sequence
        or normalized["last_event_id"] != last_event_id
        or not hmac.compare_digest(normalized["state_sha256"], state_sha256.strip())
    ):
        raise OnlineStreamStateCorruptError("stored online stream columns do not match payload")
    return {
        "stream_id": normalized_stream,
        "device_id": device_id,
        "schema_version": schema_version,
        "revision": revision,
        "last_sequence": last_sequence,
        "last_event_id": last_event_id,
        "state": envelope["monitor_state"],
        "state_sha256": state_sha256.strip(),
        "updated_at": updated_at.isoformat() if hasattr(updated_at, "isoformat") else str(updated_at),
    }


def prepare_online_stream_event(
    stream_id: str,
    sequence_number: int,
    source_record_id: str,
    result: Mapping[str, Any],
) -> dict[str, Any]:
    """Canonicalize one already-processed event for the append-only replay ledger."""
    normalized_stream = normalize_monitor_id(stream_id)
    if (
        isinstance(sequence_number, bool)
        or not isinstance(sequence_number, int)
        or sequence_number < 1
    ):
        raise ValueError("sequence_number must be a positive integer")
    if not isinstance(source_record_id, str) or not source_record_id.strip():
        raise ValueError("source_record_id must be a non-empty string")
    if len(source_record_id) > 512:
        raise ValueError("source_record_id must be at most 512 characters")
    if not isinstance(result, Mapping):
        raise TypeError("result must be a mapping")
    result_json, result_sha256 = _canonical_json(dict(result), name="online stream result")
    return {
        "stream_id": normalized_stream,
        "sequence_number": sequence_number,
        "source_record_id": source_record_id.strip(),
        "result_json": result_json,
        "result_sha256": result_sha256,
        "processed_at": datetime.now(timezone.utc),
    }


def decode_online_stream_event(
    *,
    stream_id: str,
    sequence_number: int,
    source_record_id: str,
    result_json: str,
    result_sha256: str,
    processed_at: Any,
) -> dict[str, Any]:
    """Verify and decode a replay-ledger entry."""
    normalized_stream = normalize_monitor_id(stream_id)
    if not isinstance(result_json, str) or not isinstance(result_sha256, str):
        raise OnlineStreamStateCorruptError("stored online stream event is invalid")
    actual = hashlib.sha256(result_json.encode("utf-8")).hexdigest()
    if not hmac.compare_digest(actual, result_sha256.strip()):
        raise OnlineStreamStateCorruptError("online stream event SHA-256 mismatch")
    try:
        result = json.loads(result_json)
        normalized = prepare_online_stream_event(
            normalized_stream, sequence_number, source_record_id, result
        )
    except (TypeError, ValueError, KeyError, json.JSONDecodeError) as exc:
        raise OnlineStreamStateCorruptError("stored online stream event is invalid") from exc
    if not hmac.compare_digest(normalized["result_sha256"], result_sha256.strip()):
        raise OnlineStreamStateCorruptError("stored online stream event is not canonical")
    return {
        "stream_id": normalized_stream,
        "sequence_number": sequence_number,
        "source_record_id": source_record_id,
        "result": result,
        "result_sha256": result_sha256.strip(),
        "processed_at": (
            processed_at.isoformat() if hasattr(processed_at, "isoformat") else str(processed_at)
        ),
    }
