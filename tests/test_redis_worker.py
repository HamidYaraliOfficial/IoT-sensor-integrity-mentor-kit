"""Validation tests for the Redis worker calibration contract."""
from __future__ import annotations

import json

import numpy as np
import pytest

from iot_sensor_integrity.ingestion.redis_worker import (
    detector_config_from_environment,
    load_calibration_reference,
)


def test_detector_config_uses_default_when_environment_is_empty(monkeypatch):
    monkeypatch.delenv("IOT_ONLINE_DETECTOR_CONFIG_JSON", raising=False)
    assert detector_config_from_environment().min_reference_samples == 30


def test_detector_config_rejects_unknown_fields(monkeypatch):
    monkeypatch.setenv("IOT_ONLINE_DETECTOR_CONFIG_JSON", '{"unknown": 1}')
    with pytest.raises(ValueError, match="unknown detector config fields"):
        detector_config_from_environment()


def test_calibration_reference_is_validated_and_hashed(tmp_path):
    path = tmp_path / "calibration.json"
    path.write_text(
        json.dumps({"temperature-01": [20.0, 20.1, 20.2, 20.3, 20.4]}),
        encoding="utf-8",
    )
    reference, digest = load_calibration_reference(path, min_samples=5)
    assert reference["temperature-01"].dtype == np.float64
    assert reference["temperature-01"].tolist() == [20.0, 20.1, 20.2, 20.3, 20.4]
    assert len(digest) == 64


@pytest.mark.parametrize(
    "payload",
    [
        [],
        {"": [1, 2, 3, 4, 5]},
        {"temperature": [1, 2, 3, 4]},
        {"temperature": [1, 2, 3, 4, float("nan")]},
        {"temperature": [1, 2, 3, 4, True]},
    ],
)
def test_calibration_reference_rejects_invalid_payloads(tmp_path, payload):
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError):
        load_calibration_reference(path, min_samples=5)



def test_outbox_dispatch_marks_published_only_after_redis_accepts():
    from iot_sensor_integrity.ingestion.redis_worker import dispatch_outbox_once

    event = {
        "device_id": "device-a",
        "sensor_id": "temperature-01",
        "sequence_number": 9,
        "source_record_id": "device-a:9",
        "value": 23.5,
    }

    class Store:
        def __init__(self):
            self.marked = []
            self.released = []

        def claim_online_event_outbox(self, worker_id, *, limit, lease_seconds):
            return [{"outbox_id": "outbox-9", "event": event, "attempt_count": 1}]

        def mark_online_event_outbox_published(self, outbox_id, worker_id):
            self.marked.append((outbox_id, worker_id))
            return True

        def release_online_event_outbox(self, outbox_id, worker_id, error):
            self.released.append((outbox_id, worker_id, error))
            return True

    class Queue:
        def __init__(self):
            self.events = []

        def enqueue(self, item):
            self.events.append(item)
            return "1700000000000-1"

    store = Store()
    queue = Queue()
    report = dispatch_outbox_once(store, queue, worker_id="worker-a")
    assert report == {"claimed": 1, "published": 1, "retryable": 0, "lease_lost": 0}
    assert len(queue.events) == 1
    assert store.marked == [("outbox-9", "worker-a")]
    assert store.released == []


def test_outbox_dispatch_releases_lease_when_redis_is_unavailable():
    from iot_sensor_integrity.ingestion.redis_worker import dispatch_outbox_once

    event = {
        "device_id": "device-a",
        "sensor_id": "temperature-01",
        "sequence_number": 9,
        "source_record_id": "device-a:9",
        "value": 23.5,
    }

    class Store:
        def __init__(self):
            self.marked = []
            self.released = []

        def claim_online_event_outbox(self, worker_id, *, limit, lease_seconds):
            return [{"outbox_id": "outbox-9", "event": event, "attempt_count": 1}]

        def mark_online_event_outbox_published(self, outbox_id, worker_id):
            self.marked.append((outbox_id, worker_id))
            return True

        def release_online_event_outbox(self, outbox_id, worker_id, error):
            self.released.append((outbox_id, worker_id, error))
            return True

    class Queue:
        def enqueue(self, _event):
            raise ConnectionError("redis unavailable")

    store = Store()
    report = dispatch_outbox_once(store, Queue(), worker_id="worker-a")
    assert report == {"claimed": 1, "published": 0, "retryable": 1, "lease_lost": 0}
    assert store.marked == []
    assert store.released[0][:2] == ("outbox-9", "worker-a")
    assert "redis unavailable" in store.released[0][2]



def test_outbox_prune_requires_explicit_retention_and_owner_url(monkeypatch, capsys):
    from iot_sensor_integrity.ingestion import redis_worker

    class FakeStore:
        def __init__(self, url):
            self.url = url
            self.closed = False
            self.cutoff = None

        def health_check(self):
            return {"status": "ok", "postgres_version": "PostgreSQL test"}

        def prune_published_outbox(self, cutoff):
            self.cutoff = cutoff
            return 7

        def close(self):
            self.closed = True

    created = {}

    def factory(url):
        created["store"] = FakeStore(url)
        return created["store"]

    monkeypatch.setattr(redis_worker, "PostgresStore", factory)
    monkeypatch.setenv("IOT_POSTGRES_MIGRATION_URL", "postgresql+psycopg://owner/db")
    result = redis_worker.outbox_prune_main(["--retention-days", "30"])
    payload = json.loads(capsys.readouterr().out)
    assert result == 0
    assert payload["deleted_published_rows"] == 7
    assert payload["retention_days"] == 30
    assert created["store"].url == "postgresql+psycopg://owner/db"
    assert created["store"].closed is True
    assert created["store"].cutoff.tzinfo is not None


def test_outbox_prune_rejects_runtime_database_url(monkeypatch):
    from iot_sensor_integrity.ingestion import redis_worker

    monkeypatch.delenv("IOT_POSTGRES_MIGRATION_URL", raising=False)
    monkeypatch.setenv("IOT_POSTGRES_URL", "postgresql+psycopg://runtime/db")
    with pytest.raises(RuntimeError, match="IOT_POSTGRES_MIGRATION_URL"):
        redis_worker.outbox_prune_main(["--retention-days", "30"])


def test_online_status_reports_backlog_and_closes_connections(monkeypatch, capsys):
    import sys
    from types import SimpleNamespace

    from iot_sensor_integrity.ingestion import redis_worker

    class FakeStore:
        def __init__(self, url):
            self.url = url
            self.closed = False

        def health_check(self):
            return {"status": "ok", "postgres_version": "PostgreSQL test"}

        def outbox_count(self, status):
            return {"pending": 3, "leased": 2, "published": 7}[status]

        def outbox_oldest_age_seconds(self, status):
            return {"pending": 12.5, "leased": 8.0}[status]

        def outbox_expired_lease_count(self):
            return 0

        def close(self):
            self.closed = True

    class FakeClient:
        def __init__(self):
            self.closed = False

        def ping(self):
            return True

        def close(self):
            self.closed = True

    class FakeQueue:
        def __init__(self, _client):
            pass

        def health_check(self):
            return True

        def status_snapshot(self):
            return {
                "stream_name": "iot:test:events",
                "consumer_group": "iot-test",
                "consumer_group_exists": True,
                "dead_letter_stream": "iot:test:dead",
                "stream_entries": 5,
                "pending_entries": 4,
                "pending_min_id": "1-0",
                "pending_max_id": "4-0",
                "pending_consumers": [{"name": "worker-1", "pending": 4}],
                "consumer_lag": 1,
                "consumer_count": 1,
                "dead_letter_entries": 1,
                "max_stream_length": 100,
            }

    created = {}
    fake_store = FakeStore("postgresql://runtime/db")
    fake_client = FakeClient()

    def store_factory(url):
        created["store_url"] = url
        return fake_store

    fake_redis = SimpleNamespace(
        Redis=SimpleNamespace(from_url=lambda url, decode_responses: fake_client)
    )
    monkeypatch.setattr(redis_worker, "PostgresStore", store_factory)
    monkeypatch.setattr(redis_worker, "_create_queue", lambda client: FakeQueue(client))
    monkeypatch.setitem(sys.modules, "redis", fake_redis)
    monkeypatch.setenv("IOT_POSTGRES_URL", "postgresql://runtime/db")
    monkeypatch.setenv("IOT_REDIS_URL", "redis://redis/db")

    result = redis_worker.status_main(
        [
            "--max-outbox-pending", "3",
            "--max-outbox-leased", "2",
            "--max-outbox-oldest-age-seconds", "12.5",
            "--max-outbox-expired-leases", "0",
            "--max-redis-pending", "4",
            "--max-dead-letter", "1",
        ]
    )
    report = json.loads(capsys.readouterr().out)
    assert result == 0
    assert report["status"] == "healthy"
    assert report["outbox"] == {
        "pending": 3,
        "leased": 2,
        "published": 7,
        "oldest_pending_age_seconds": 12.5,
        "oldest_leased_age_seconds": 8.0,
        "expired_leases": 0,
        "total": 12,
    }
    assert report["redis_streams"]["pending_entries"] == 4
    assert report["thresholds_applied"] is True
    assert report["violations"] == []
    assert created["store_url"] == "postgresql://runtime/db"
    assert fake_store.closed is True
    assert fake_client.closed is True


def test_online_status_exits_nonzero_when_configured_threshold_is_exceeded(
    monkeypatch, capsys
):
    import sys
    from types import SimpleNamespace

    from iot_sensor_integrity.ingestion import redis_worker

    class FakeStore:
        def __init__(self, _url):
            pass

        def health_check(self):
            return {"status": "ok", "postgres_version": "PostgreSQL test"}

        def outbox_count(self, status):
            return {"pending": 5, "leased": 0, "published": 0}[status]

        def outbox_oldest_age_seconds(self, status):
            return {"pending": 0.0, "leased": None}[status]

        def outbox_expired_lease_count(self):
            return 0

        def close(self):
            pass

    class FakeClient:
        def ping(self):
            return True

        def close(self):
            pass

    class FakeQueue:
        def __init__(self, _client):
            pass

        def health_check(self):
            return True

        def status_snapshot(self):
            return {
                "consumer_group_exists": True,
                "pending_entries": 0,
                "dead_letter_entries": 0,
            }

    monkeypatch.setattr(redis_worker, "PostgresStore", FakeStore)
    monkeypatch.setattr(redis_worker, "_create_queue", lambda client: FakeQueue(client))
    monkeypatch.setitem(
        sys.modules,
        "redis",
        SimpleNamespace(Redis=SimpleNamespace(from_url=lambda *args, **kwargs: FakeClient())),
    )
    monkeypatch.setenv("IOT_POSTGRES_URL", "postgresql://runtime/db")
    monkeypatch.setenv("IOT_REDIS_URL", "redis://redis/db")

    result = redis_worker.status_main(["--max-outbox-pending", "4"])
    report = json.loads(capsys.readouterr().out)
    assert result == 2
    assert report["status"] == "degraded"
    assert report["violations"] == [
        {"metric": "outbox_pending", "actual": 5, "maximum": 4}
    ]


def test_online_status_rejects_negative_threshold(monkeypatch):
    from iot_sensor_integrity.ingestion import redis_worker

    monkeypatch.setenv("IOT_POSTGRES_URL", "postgresql://runtime/db")
    monkeypatch.setenv("IOT_REDIS_URL", "redis://redis/db")
    with pytest.raises(SystemExit) as error:
        redis_worker.status_main(["--max-dead-letter", "-1"])
    assert error.value.code == 2


def test_online_status_degrades_when_consumer_group_is_missing(monkeypatch, capsys):
    import sys
    from types import SimpleNamespace

    from iot_sensor_integrity.ingestion import redis_worker

    class FakeStore:
        def __init__(self, _url):
            pass

        def health_check(self):
            return {"status": "ok", "postgres_version": "PostgreSQL test"}

        def outbox_count(self, _status):
            return 0

        def outbox_oldest_age_seconds(self, _status):
            return None

        def outbox_expired_lease_count(self):
            return 0

        def close(self):
            pass

    class FakeClient:
        def ping(self):
            return True

        def close(self):
            pass

    class FakeQueue:
        def __init__(self, _client):
            pass

        def status_snapshot(self):
            return {
                "consumer_group_exists": False,
                "pending_entries": 0,
                "dead_letter_entries": 0,
            }

    monkeypatch.setattr(redis_worker, "PostgresStore", FakeStore)
    monkeypatch.setattr(redis_worker, "_create_queue", lambda client: FakeQueue(client))
    monkeypatch.setitem(
        sys.modules,
        "redis",
        SimpleNamespace(Redis=SimpleNamespace(from_url=lambda *args, **kwargs: FakeClient())),
    )
    monkeypatch.setenv("IOT_POSTGRES_URL", "postgresql://runtime/db")
    monkeypatch.setenv("IOT_REDIS_URL", "redis://redis/db")

    result = redis_worker.status_main([])
    report = json.loads(capsys.readouterr().out)
    assert result == 2
    assert report["status"] == "degraded"
    assert report["violations"] == [
        {"metric": "consumer_group_exists", "actual": False, "expected": True}
    ]


def test_online_status_rejects_nonfinite_age_threshold(monkeypatch):
    from iot_sensor_integrity.ingestion import redis_worker

    monkeypatch.setenv("IOT_POSTGRES_URL", "postgresql://runtime/db")
    monkeypatch.setenv("IOT_REDIS_URL", "redis://redis/db")
    with pytest.raises(SystemExit) as error:
        redis_worker.status_main(["--max-outbox-oldest-age-seconds", "nan"])
    assert error.value.code == 2
