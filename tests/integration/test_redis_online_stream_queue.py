"""Redis Streams integration tests using a real Redis service."""
from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

redis = pytest.importorskip("redis")

from iot_sensor_integrity.database import SQLiteStore  # noqa: E402
from iot_sensor_integrity.detection.online import OnlineDetectorConfig  # noqa: E402
from iot_sensor_integrity.ingestion.redis_worker import dispatch_outbox_once  # noqa: E402
from iot_sensor_integrity.ingestion.online_stream import (  # noqa: E402
    OnlineStreamEvent,
    OnlineStreamProcessor,
)
from iot_sensor_integrity.ingestion.redis_stream import (  # noqa: E402
    RedisOnlineEventQueue,
    RedisOnlineQueueFullError,
    RedisOnlineStreamWorker,
)


def _redis_url() -> str:
    value = os.environ.get("IOT_REDIS_URL")
    if not value:
        pytest.skip("IOT_REDIS_URL is not configured")
    return value


def _event(sequence: int) -> OnlineStreamEvent:
    return OnlineStreamEvent(
        device_id="redis-stream-device",
        sensor_id="temperature-01",
        sequence_number=sequence,
        source_record_id=f"redis-stream-device:{sequence}",
        value=25.0,
    )


def _queue(client, suffix: str, *, max_length: int = 100) -> RedisOnlineEventQueue:
    prefix = f"iot:online-queue-test:{uuid.uuid4().hex}:{suffix}"
    queue = RedisOnlineEventQueue(
        client,
        stream_name=f"{prefix}:events",
        group_name="test-workers",
        dead_letter_stream=f"{prefix}:dead",
        max_stream_length=max_length,
    )
    queue.ensure_group()
    return queue


def _processor(path):
    store = SQLiteStore(path)
    store.initialize()
    processor = OnlineStreamProcessor(
        store,
        config=OnlineDetectorConfig(min_reference_samples=10, min_votes=1),
    )
    processor.register_device(
        "redis-stream-device",
        {"temperature-01": np.linspace(20.0, 21.0, 30)},
        initial_sequence=10,
    )
    return store, processor


def test_shared_stream_delivery_and_capacity_are_safe() -> None:
    url = _redis_url()
    client_a = redis.Redis.from_url(url, decode_responses=True)
    client_b = redis.Redis.from_url(url, decode_responses=True)
    queue_a = _queue(client_a, "shared", max_length=2)
    queue_b = RedisOnlineEventQueue(
        client_b,
        stream_name=queue_a.stream_name,
        group_name=queue_a.group_name,
        dead_letter_stream=queue_a.dead_letter_stream,
        max_stream_length=2,
    )
    try:
        assert queue_a.health_check()
        message_id = queue_a.enqueue(_event(11))
        queued = queue_b.read_new("worker-a", count=1)
        assert len(queued) == 1
        assert queued[0].message_id == message_id
        assert queued[0].event == _event(11)
        queue_a.enqueue(_event(12))
        with pytest.raises(RedisOnlineQueueFullError):
            queue_a.enqueue(_event(13))
        assert queue_b.acknowledge(message_id)
        assert queue_a.stream_length() == 1
        assert queue_a.enqueue(_event(13))
        assert queue_a.pending_count() == 0
    finally:
        client_a.delete(queue_a.stream_name, queue_a.dead_letter_stream)
        client_a.close()
        client_b.close()


def test_worker_reclaims_commit_before_ack_as_an_idempotent_duplicate(tmp_path) -> None:
    url = _redis_url()
    client_a = redis.Redis.from_url(url, decode_responses=True)
    client_b = redis.Redis.from_url(url, decode_responses=True)
    queue_a = _queue(client_a, "crash-recovery")
    queue_b = RedisOnlineEventQueue(
        client_b,
        stream_name=queue_a.stream_name,
        group_name=queue_a.group_name,
        dead_letter_stream=queue_a.dead_letter_stream,
    )
    store, processor = _processor(tmp_path / "redis-recovery.sqlite3")
    try:
        queue_a.enqueue(_event(11))
        delivery = queue_a.read_new("crashed-worker", count=1)
        assert len(delivery) == 1
        first = processor.process(delivery[0].event)
        assert first["status"] == "processed"
        # Simulate a crash after DB commit but before XACK.
        worker = RedisOnlineStreamWorker(
            queue_b,
            processor,
            consumer_name="recovery-worker",
            min_idle_ms=0,
        )
        report = worker.run_once()
        assert report["acknowledged"] == 1
        assert report["received"] == 1
        assert queue_b.pending_count() == 0
        assert queue_b.stream_length() == 0
        assert store.load_online_stream_state(first["stream_id"])["last_sequence"] == 11
    finally:
        client_a.delete(queue_a.stream_name, queue_a.dead_letter_stream)
        client_a.close()
        client_b.close()


def test_worker_defers_sequence_gap_then_processes_in_order(tmp_path) -> None:
    url = _redis_url()
    client = redis.Redis.from_url(url, decode_responses=True)
    queue = _queue(client, "sequence-gap")
    store, processor = _processor(tmp_path / "redis-gap.sqlite3")
    try:
        queue.enqueue(_event(12))
        queue.enqueue(_event(11))
        worker = RedisOnlineStreamWorker(
            queue,
            processor,
            consumer_name="ordered-worker",
            min_idle_ms=0,
            batch_size=10,
        )
        report = worker.run_once()
        stream_id = queue.enqueue(_event(13))
        assert report["acknowledged"] == 2
        assert report["deferred"] == 1
        assert queue.pending_count() == 0
        assert queue.stream_length() == 1
        next_report = worker.run_once()
        assert next_report["acknowledged"] == 1
        assert queue.stream_length() == 0
        assert stream_id
        state = store.load_online_stream_state(
            __import__("iot_sensor_integrity.ingestion.online_stream", fromlist=["online_stream_id_for_device"])
            .online_stream_id_for_device("redis-stream-device")
        )
        assert state["last_sequence"] == 13
    finally:
        client.delete(queue.stream_name, queue.dead_letter_stream)
        client.close()


def test_permanent_invalid_message_is_moved_to_dead_letter_stream() -> None:
    url = _redis_url()
    client = redis.Redis.from_url(url, decode_responses=True)
    queue = _queue(client, "dead-letter")
    try:
        queue.enqueue(
            OnlineStreamEvent(
                device_id="unknown-device",
                sensor_id="temperature-01",
                sequence_number=1,
                source_record_id="unknown-device:1",
                value=25.0,
            )
        )
        # A permanent processing failure must be moved out of the pending list.
        class RejectingProcessor:
            def process(self, event):
                raise KeyError("device stream is not registered")

        worker = RedisOnlineStreamWorker(
            queue, RejectingProcessor(), consumer_name="dead-worker", min_idle_ms=0
        )
        report = worker.run_once()
        assert report["dead_lettered"] == 1
        assert queue.stream_length() == 0
        dead = client.xrange(queue.dead_letter_stream, count=1)
        assert len(dead) == 1
        assert "not registered" in dead[0][1]["reason"]
    finally:
        client.delete(queue.stream_name, queue.dead_letter_stream)
        client.close()


def test_worker_retries_a_pending_sequence_gap_on_the_next_poll(tmp_path) -> None:
    url = _redis_url()
    client = redis.Redis.from_url(url, decode_responses=True)
    queue = _queue(client, "deferred-next-poll")
    store, processor = _processor(tmp_path / "redis-deferred.sqlite3")
    try:
        queue.enqueue(_event(12))
        worker = RedisOnlineStreamWorker(
            queue,
            processor,
            consumer_name="deferred-worker",
            min_idle_ms=60_000,
        )
        first = worker.run_once()
        assert first["deferred"] == 1
        assert queue.pending_count() == 1

        queue.enqueue(_event(11))
        second = worker.run_once()
        assert second["acknowledged"] == 2
        assert queue.pending_count() == 0
        assert queue.stream_length() == 0
        from iot_sensor_integrity.ingestion.online_stream import online_stream_id_for_device
        state = store.load_online_stream_state(
            online_stream_id_for_device("redis-stream-device")
        )
        assert state["last_sequence"] == 12
    finally:
        client.delete(queue.stream_name, queue.dead_letter_stream)
        client.close()


def test_dead_letter_publish_failure_keeps_source_delivery_pending() -> None:
    url = _redis_url()
    client = redis.Redis.from_url(url, decode_responses=True)
    queue = _queue(client, "dead-letter-failure")
    try:
        queue.enqueue(_event(11))
        delivery = queue.read_new("failure-worker", count=1)
        assert len(delivery) == 1
        client.set(queue.dead_letter_stream, "wrong-key-type")
        with pytest.raises(redis.ResponseError):
            queue.dead_letter(delivery[0], "test dead-letter write failure")
        assert queue.pending_count() == 1
        assert queue.stream_length() == 1
    finally:
        client.delete(queue.stream_name, queue.dead_letter_stream)
        client.close()



def test_transactional_outbox_dispatches_through_redis_into_detection_worker(tmp_path) -> None:
    url = _redis_url()
    client = redis.Redis.from_url(url, decode_responses=True)
    queue = _queue(client, "outbox-detection-e2e")
    store, processor = _processor(tmp_path / "outbox-detection-e2e.sqlite3")
    now = datetime.now(timezone.utc)
    source_record_id = "redis-stream-device:11"
    frame = pd.DataFrame(
        [{
            "timestamp": now,
            "received_at": now,
            "event_time": now,
            "sensor_id": "temperature-01",
            "device_id": "redis-stream-device",
            "sensor_type": "temperature",
            "value": 25.0,
            "unit": "degC",
            "sequence_number": 11,
            "source_record_id": source_record_id,
            "scenario_id": "redis-outbox-e2e",
        }]
    )
    outbox_id = f"redis-e2e-{uuid.uuid4().hex}"
    event = {
        "outbox_id": outbox_id,
        "event": {
            "device_id": "redis-stream-device",
            "sensor_id": "temperature-01",
            "sequence_number": 11,
            "source_record_id": source_record_id,
            "value": 25.0,
        },
    }
    try:
        # Measurement and outbox are committed before Redis is contacted.
        assert store.store_dataframe(frame, outbox_events=[event]) == 1
        assert store.outbox_count("pending") == 1

        dispatched = dispatch_outbox_once(
            store,
            queue,
            worker_id="outbox-dispatcher",
            limit=10,
            lease_seconds=30,
        )
        assert dispatched == {
            "claimed": 1,
            "published": 1,
            "retryable": 0,
            "lease_lost": 0,
        }
        assert store.outbox_count("published") == 1
        assert queue.stream_length() == 1

        # A second dispatcher poll must not republish a published outbox row.
        assert dispatch_outbox_once(
            store, queue, worker_id="outbox-dispatcher", limit=10
        )["claimed"] == 0
        assert queue.stream_length() == 1

        detector_worker = RedisOnlineStreamWorker(
            queue,
            processor,
            consumer_name="outbox-detection-worker",
            min_idle_ms=0,
        )
        processed = detector_worker.run_once()
        assert processed["received"] == 1
        assert processed["acknowledged"] == 1
        assert processed["dead_lettered"] == 0
        assert queue.pending_count() == 0
        assert queue.stream_length() == 0

        from iot_sensor_integrity.ingestion.online_stream import (
            online_stream_id_for_device,
        )

        state = store.load_online_stream_state(
            online_stream_id_for_device("redis-stream-device")
        )
        ledger = store.find_online_stream_events(
            online_stream_id_for_device("redis-stream-device"),
            11,
            source_record_id,
        )
        assert state["last_sequence"] == 11
        assert ledger["by_sequence"]["source_record_id"] == source_record_id
        assert store.outbox_count("published") == 1
    finally:
        client.delete(queue.stream_name, queue.dead_letter_stream)
        client.close()


def test_queue_status_snapshot_tracks_pending_and_dead_letter_entries() -> None:
    url = _redis_url()
    client = redis.Redis.from_url(url, decode_responses=True)
    queue = _queue(client, "status-snapshot")
    try:
        queue.enqueue(_event(11))
        queued = queue.status_snapshot()
        assert queued["stream_entries"] == 1
        assert queued["pending_entries"] == 0
        assert queued["dead_letter_entries"] == 0
        assert queued["consumer_group"] == queue.group_name
        assert queued["max_stream_length"] == 100

        delivery = queue.read_new("status-worker", count=1)
        assert len(delivery) == 1
        pending = queue.status_snapshot()
        assert pending["stream_entries"] == 1
        assert pending["pending_entries"] == 1
        assert pending["pending_min_id"] == delivery[0].message_id
        assert pending["pending_max_id"] == delivery[0].message_id
        assert pending["pending_consumers"] == [{"name": "status-worker", "pending": 1}]

        assert queue.dead_letter(delivery[0], "status snapshot integration test")
        dead_lettered = queue.status_snapshot()
        assert dead_lettered["stream_entries"] == 0
        assert dead_lettered["pending_entries"] == 0
        assert dead_lettered["dead_letter_entries"] == 1
    finally:
        client.delete(queue.stream_name, queue.dead_letter_stream)
        client.close()


def test_queue_status_is_safe_before_stream_or_consumer_group_initialization() -> None:
    url = _redis_url()
    client = redis.Redis.from_url(url, decode_responses=True)
    prefix = f"iot:online-queue-test:{uuid.uuid4().hex}:uninitialized"
    queue = RedisOnlineEventQueue(
        client,
        stream_name=f"{prefix}:events",
        group_name="not-created",
        dead_letter_stream=f"{prefix}:dead",
    )
    try:
        assert client.exists(queue.stream_name) == 0
        report = queue.status_snapshot()
        assert report["consumer_group_exists"] is False
        assert report["stream_entries"] == 0
        assert report["pending_entries"] == 0
        assert report["dead_letter_entries"] == 0
        # Status collection must not create a stream or a consumer group.
        assert client.exists(queue.stream_name) == 0
    finally:
        client.delete(queue.stream_name, queue.dead_letter_stream)
        client.close()
