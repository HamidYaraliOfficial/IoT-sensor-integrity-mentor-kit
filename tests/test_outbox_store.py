"""Transactional outbox behavior for SQLite persistence."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import uuid

import pandas as pd
import pytest

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.security.audit import SecurityAuditEvent


def _measurement_frame() -> pd.DataFrame:
    now = datetime.now(timezone.utc)
    suffix = uuid.uuid4().hex
    return pd.DataFrame([
        {
            "timestamp": now,
            "received_at": now,
            "event_time": now,
            "sensor_id": f"outbox-sensor-{suffix}",
            "device_id": f"outbox-device-{suffix}",
            "sensor_type": "temperature",
            "value": 21.5,
            "unit": "degC",
            "sequence_number": 1,
            "source_record_id": f"outbox-source-{suffix}",
            "scenario_id": f"outbox-scenario-{suffix}",
        }
    ])


def _outbox_event(frame: pd.DataFrame, outbox_id: str) -> dict:
    row = frame.iloc[0]
    return {
        "outbox_id": outbox_id,
        "event": {
            "device_id": row["device_id"],
            "sensor_id": row["sensor_id"],
            "sequence_number": int(row["sequence_number"]),
            "source_record_id": row["source_record_id"],
            "value": float(row["value"]),
        },
    }


def _audit() -> SecurityAuditEvent:
    return SecurityAuditEvent(
        request_id=uuid.uuid4().hex,
        occurred_at=datetime.now(timezone.utc),
        outcome="allowed",
        reason="measurement_batch_accepted",
        action="ingest",
        resource="measurements",
        actor_device_id="outbox-test-device",
        http_status=201,
        records_received=1,
        records_accepted=1,
    )


def test_measurement_audit_and_outbox_are_committed_in_one_sqlite_transaction(tmp_path):
    store = SQLiteStore(tmp_path / "outbox-atomic.sqlite3")
    store.initialize()
    frame = _measurement_frame()
    outbox_id = str(uuid.uuid4())

    assert store.store_dataframe(
        frame,
        security_event=_audit(),
        outbox_events=[_outbox_event(frame, outbox_id)],
    ) == 1
    assert store.outbox_count() == 1
    assert store.outbox_count("pending") == 1

    with store.connect() as connection:
        assert connection.execute(
            "SELECT COUNT(*) FROM sensor_measurements WHERE source_record_id = ?",
            (frame.iloc[0]["source_record_id"],),
        ).fetchone()[0] == 1
        assert connection.execute(
            "SELECT COUNT(*) FROM system_logs WHERE event_type = 'security.ingestion'"
        ).fetchone()[0] == 1
        outbox = connection.execute(
            "SELECT status, event_json FROM online_event_outbox WHERE outbox_id = ?",
            (outbox_id,),
        ).fetchone()
    assert outbox["status"] == "pending"
    assert frame.iloc[0]["source_record_id"] in outbox["event_json"]


def test_sqlite_outbox_lease_is_exclusive_and_expiry_reclaimable(tmp_path):
    store = SQLiteStore(tmp_path / "outbox-lease.sqlite3")
    store.initialize()
    frame = _measurement_frame()
    outbox_id = str(uuid.uuid4())
    store.store_dataframe(frame, outbox_events=[_outbox_event(frame, outbox_id)])

    first = store.claim_online_event_outbox("worker-a", limit=10, lease_seconds=60)
    assert len(first) == 1
    assert first[0]["outbox_id"] == outbox_id
    assert first[0]["event"]["device_id"] == frame.iloc[0]["device_id"]
    assert first[0]["attempt_count"] == 1
    assert store.claim_online_event_outbox("worker-b") == []

    with store.connect() as connection:
        connection.execute(
            "UPDATE online_event_outbox SET lease_expires_at = ? WHERE outbox_id = ?",
            ((datetime.now(timezone.utc) - timedelta(seconds=5)).isoformat(), outbox_id),
        )

    reclaimed = store.claim_online_event_outbox("worker-b", lease_seconds=60)
    assert len(reclaimed) == 1
    assert reclaimed[0]["attempt_count"] == 2
    assert store.mark_online_event_outbox_published(outbox_id, "worker-a") is False
    assert store.mark_online_event_outbox_published(outbox_id, "worker-b") is True
    assert store.outbox_count("published") == 1
    assert store.prune_published_outbox(datetime.now(timezone.utc) + timedelta(seconds=1)) == 1
    assert store.outbox_count() == 0


def test_sqlite_outbox_retry_requires_the_current_lease_owner(tmp_path):
    store = SQLiteStore(tmp_path / "outbox-retry.sqlite3")
    store.initialize()
    frame = _measurement_frame()
    outbox_id = str(uuid.uuid4())
    store.store_dataframe(frame, outbox_events=[_outbox_event(frame, outbox_id)])

    claimed = store.claim_online_event_outbox("worker-a")
    assert len(claimed) == 1
    assert store.release_online_event_outbox(outbox_id, "worker-b", "wrong owner") is False
    assert store.release_online_event_outbox(outbox_id, "worker-a", "redis unavailable") is True
    assert store.outbox_count("pending") == 1
    retried = store.claim_online_event_outbox("worker-b")
    assert len(retried) == 1
    assert retried[0]["attempt_count"] == 2


def test_invalid_outbox_envelope_rolls_back_measurement_and_audit(tmp_path):
    store = SQLiteStore(tmp_path / "outbox-invalid.sqlite3")
    store.initialize()
    frame = _measurement_frame()
    invalid_event = _outbox_event(frame, str(uuid.uuid4()))
    invalid_event["event"]["sequence_number"] = 0

    with pytest.raises(ValueError, match="sequence_number"):
        store.store_dataframe(
            frame,
            security_event=_audit(),
            outbox_events=[invalid_event],
        )
    assert store.outbox_count() == 0
    with store.connect() as connection:
        assert connection.execute("SELECT COUNT(*) FROM sensor_measurements").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM system_logs").fetchone()[0] == 0


def test_sqlite_outbox_insert_rolls_back_with_audit_failure(tmp_path):
    store = SQLiteStore(tmp_path / "outbox-audit-rollback.sqlite3")
    store.initialize()
    frame = _measurement_frame()
    outbox_id = str(uuid.uuid4())
    with store.connect() as connection:
        connection.executescript(
            """
            CREATE TRIGGER reject_outbox_audit
            BEFORE INSERT ON system_logs
            BEGIN
                SELECT RAISE(ABORT, 'audit intentionally rejected');
            END;
            """
        )
    with pytest.raises(Exception, match="audit intentionally rejected"):
        store.store_dataframe(
            frame,
            security_event=_audit(),
            outbox_events=[_outbox_event(frame, outbox_id)],
        )
    assert store.outbox_count() == 0
    with store.connect() as connection:
        assert connection.execute("SELECT COUNT(*) FROM sensor_measurements").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM online_event_outbox").fetchone()[0] == 0


def test_sqlite_outbox_age_and_expired_lease_metrics(tmp_path):
    store = SQLiteStore(tmp_path / "outbox-monitoring.sqlite3")
    store.initialize()
    assert store.outbox_oldest_age_seconds("pending") is None
    assert store.outbox_oldest_age_seconds("leased") is None
    assert store.outbox_expired_lease_count() == 0

    frame = _measurement_frame()
    outbox_id = str(uuid.uuid4())
    store.store_dataframe(frame, outbox_events=[_outbox_event(frame, outbox_id)])
    age = store.outbox_oldest_age_seconds("pending")
    assert age is not None
    assert 0.0 <= age < 5.0

    claimed = store.claim_online_event_outbox("monitor-worker", lease_seconds=60)
    assert len(claimed) == 1
    assert store.outbox_oldest_age_seconds("pending") is None
    leased_age = store.outbox_oldest_age_seconds("leased")
    assert leased_age is not None and leased_age >= 0.0

    with store.connect() as connection:
        connection.execute(
            "UPDATE online_event_outbox SET lease_expires_at = ? WHERE outbox_id = ?",
            ((datetime.now(timezone.utc) - timedelta(seconds=5)).isoformat(), outbox_id),
        )
    assert store.outbox_expired_lease_count() == 1

    reclaimed = store.claim_online_event_outbox("monitor-worker-2", lease_seconds=60)
    assert len(reclaimed) == 1
    assert store.outbox_expired_lease_count() == 0

    assert store.mark_online_event_outbox_published(outbox_id, "monitor-worker-2")
    assert store.outbox_oldest_age_seconds("leased") is None
    with pytest.raises(ValueError, match="status must be pending or leased"):
        store.outbox_oldest_age_seconds("published")
