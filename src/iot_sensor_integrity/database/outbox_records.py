"""Validation and serialization helpers for the transactional online-event outbox."""
from __future__ import annotations

import json
import math
from datetime import datetime
from typing import Any, Mapping, Sequence

_REQUIRED_EVENT_FIELDS = {
    "device_id", "sensor_id", "sequence_number", "source_record_id", "value"
}


def prepare_outbox_records(
    events: Sequence[Mapping[str, Any]] | None,
    *,
    created_at: datetime | str,
) -> list[dict[str, Any]]:
    """Validate outbox envelopes and return storage-ready rows."""
    if events is None:
        return []
    if isinstance(events, (str, bytes)) or not isinstance(events, Sequence):
        raise ValueError("outbox_events must be a sequence of event envelopes")
    prepared: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, envelope in enumerate(events):
        if not isinstance(envelope, Mapping):
            raise ValueError(f"outbox event {index} must be an object")
        outbox_id = envelope.get("outbox_id")
        event = envelope.get("event")
        if not isinstance(outbox_id, str) or not outbox_id.strip() or len(outbox_id) > 128:
            raise ValueError(f"outbox event {index} requires a 1-128 character outbox_id")
        outbox_id = outbox_id.strip()
        if outbox_id in seen_ids:
            raise ValueError(f"duplicate outbox_id: {outbox_id}")
        seen_ids.add(outbox_id)
        if not isinstance(event, Mapping):
            raise ValueError(f"outbox event {index} requires an event object")
        missing = _REQUIRED_EVENT_FIELDS - set(event)
        extra = set(event) - _REQUIRED_EVENT_FIELDS
        if missing or extra:
            raise ValueError(f"outbox event {index} fields mismatch; missing={sorted(missing)}, unsupported={sorted(extra)}")
        normalized: dict[str, Any] = {}
        for field in ("device_id", "sensor_id", "source_record_id"):
            value = event[field]
            if not isinstance(value, str) or not value.strip() or len(value) > 512:
                raise ValueError(f"outbox event {index} field {field} must be non-empty")
            normalized[field] = value.strip()
        sequence = event["sequence_number"]
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
            raise ValueError(f"outbox event {index} sequence_number must be positive")
        normalized["sequence_number"] = sequence
        value = event["value"]
        if value is not None:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"outbox event {index} value must be numeric or null")
            value = float(value)
            if not math.isfinite(value):
                raise ValueError(f"outbox event {index} value must be finite or null")
        normalized["value"] = value
        event_json = json.dumps(normalized, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))
        prepared.append({"outbox_id": outbox_id, "event_json": event_json, "created_at": created_at})
    return prepared


def decode_outbox_event(event_json: str) -> dict[str, Any]:
    """Decode a persisted event payload and reject non-object data."""
    try:
        payload = json.loads(event_json)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("persisted outbox event is invalid JSON") from exc
    if not isinstance(payload, dict):
        raise ValueError("persisted outbox event must be a JSON object")
    return payload
