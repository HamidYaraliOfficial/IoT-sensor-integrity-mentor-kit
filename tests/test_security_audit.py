"""Tests for structured, secret-safe authorization audit records."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.security.audit import SecurityAuditEvent


def make_event() -> SecurityAuditEvent:
    return SecurityAuditEvent(
        request_id="request-0123456789",
        occurred_at=datetime(2026, 12, 20, tzinfo=timezone.utc),
        outcome="denied",
        reason="scope_denied",
        actor_sub="mentor-01",
        actor_issuer="https://identity.example.test/",
        roles=("mentor",),
        scopes=("monitoring:read",),
    )


def test_sqlite_persists_structured_authorization_event_without_credentials(
    tmp_path,
) -> None:
    store = SQLiteStore(tmp_path / "audit.sqlite3")
    store.initialize()

    event = make_event()
    row_id = store.record_security_event(event)

    with store.connect() as connection:
        row = connection.execute(
            "SELECT occurred_at, level, event_type, device_id, request_id, message "
            "FROM system_logs WHERE log_id = ?",
            (row_id,),
        ).fetchone()

    assert row is not None
    assert row["level"] == "WARNING"
    assert row["event_type"] == "security.authorization"
    assert row["device_id"] is None
    assert row["request_id"] == event.request_id
    payload = json.loads(row["message"])
    assert payload["outcome"] == "denied"
    assert payload["reason"] == "scope_denied"
    assert payload["actor_sub"] == "mentor-01"
    assert payload["scopes"] == ["monitoring:read"]
    assert "access_token" not in row["message"].lower()
    assert "refresh_token" not in row["message"].lower()


def test_audit_event_rejects_naive_timestamps_and_invalid_identifiers() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        SecurityAuditEvent(
            request_id="request-0123456789",
            occurred_at=datetime(2026, 12, 20),
            outcome="denied",
            reason="missing_bearer",
        )
    with pytest.raises(ValueError, match="request_id"):
        SecurityAuditEvent(
            request_id="bad",
            occurred_at=datetime.now(timezone.utc),
            outcome="denied",
            reason="missing_bearer",
        )


def test_audit_event_rejects_inconsistent_outcome_reason() -> None:
    with pytest.raises(ValueError, match="access_granted"):
        SecurityAuditEvent(
            request_id="request-0123456789",
            occurred_at=datetime.now(timezone.utc),
            outcome="allowed",
            reason="scope_denied",
        )
