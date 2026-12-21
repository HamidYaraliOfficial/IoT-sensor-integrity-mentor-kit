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
    with pytest.raises(ValueError, match="inconsistent"):
        SecurityAuditEvent(
            request_id="request-0123456789",
            occurred_at=datetime.now(timezone.utc),
            outcome="allowed",
            reason="scope_denied",
        )



def make_ingestion_event(
    *,
    outcome: str = "allowed",
    reason: str = "measurement_batch_accepted",
    actor_device_id: str | None = "device-01",
    http_status: int = 201,
    records_received: int | None = 2,
    records_accepted: int | None = 2,
) -> SecurityAuditEvent:
    return SecurityAuditEvent(
        request_id="ingest-0123456789",
        occurred_at=datetime(2026, 12, 20, tzinfo=timezone.utc),
        outcome=outcome,
        reason=reason,
        action="ingest",
        resource="measurements",
        actor_device_id=actor_device_id,
        http_status=http_status,
        records_received=records_received,
        records_accepted=records_accepted,
    )


def test_sqlite_persists_device_ingestion_audit_with_authenticated_identity(tmp_path) -> None:
    store = SQLiteStore(tmp_path / "ingestion-audit.sqlite3")
    store.initialize()
    event = make_ingestion_event()

    row_id = store.record_security_event(event)

    with store.connect() as connection:
        row = connection.execute(
            "SELECT event_type, device_id, request_id, level, message "
            "FROM system_logs WHERE log_id = ?",
            (row_id,),
        ).fetchone()

    payload = json.loads(row["message"])
    assert row["event_type"] == "security.ingestion"
    assert row["device_id"] == "device-01"
    assert row["request_id"] == event.request_id
    assert row["level"] == "INFO"
    assert payload["action"] == "ingest"
    assert payload["records_received"] == 2
    assert payload["records_accepted"] == 2
    assert "secret" not in row["message"].lower()
    assert "nonce" not in row["message"].lower()


def test_audit_event_rejects_ingestion_identity_without_authenticated_success() -> None:
    with pytest.raises(ValueError, match="accepted ingestion audit"):
        make_ingestion_event(actor_device_id=None)
    with pytest.raises(ValueError, match="4xx status"):
        make_ingestion_event(
            outcome="denied",
            reason="measurement_request_rejected",
            http_status=201,
            records_accepted=None,
        )


def test_sqlite_persists_device_key_reload_audit_without_credentials(tmp_path) -> None:
    store = SQLiteStore(tmp_path / "device-key-audit.sqlite3")
    store.initialize()
    event = SecurityAuditEvent(
        request_id="rotate-0123456789",
        occurred_at=datetime(2026, 12, 20, tzinfo=timezone.utc),
        outcome="allowed",
        reason="device_key_reload_succeeded",
        actor_sub="administrator-01",
        actor_issuer="https://identity.example.test/",
        roles=("administrator",),
        scopes=("device-keys:rotate",),
        action="rotate",
        resource="device_keys",
    )

    row_id = store.record_security_event(event)

    with store.connect() as connection:
        row = connection.execute(
            "SELECT event_type, device_id, request_id, level, message "
            "FROM system_logs WHERE log_id = ?",
            (row_id,),
        ).fetchone()

    payload = json.loads(row["message"])
    assert row["event_type"] == "security.credential_management"
    assert row["device_id"] is None
    assert row["request_id"] == event.request_id
    assert row["level"] == "INFO"
    assert payload["action"] == "rotate"
    assert payload["resource"] == "device_keys"
    assert payload["actor_sub"] == "administrator-01"
    assert payload["scopes"] == ["device-keys:rotate"]
    assert "secret-value" not in row["message"]
    assert "access-token" not in row["message"]


def test_device_key_reload_audit_requires_verified_identity_for_operations() -> None:
    with pytest.raises(ValueError, match="verified user identity"):
        SecurityAuditEvent(
            request_id="rotate-0123456789",
            occurred_at=datetime.now(timezone.utc),
            outcome="allowed",
            reason="device_key_reload_requested",
            action="rotate",
            resource="device_keys",
        )

    with pytest.raises(ValueError, match="reload reason"):
        SecurityAuditEvent(
            request_id="rotate-0123456789",
            occurred_at=datetime.now(timezone.utc),
            outcome="denied",
            reason="scope_denied",
            action="rotate",
            resource="device_keys",
        )
