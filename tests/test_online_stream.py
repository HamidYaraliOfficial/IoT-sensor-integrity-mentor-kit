"""Durable online stream sequencing, replay protection and bounded queue tests."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Event

import numpy as np
import pytest

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.detection.online import OnlineDetectorConfig
from iot_sensor_integrity.ingestion.online_stream import (
    BoundedOnlineStreamConsumer,
    OnlineStreamBackpressureError,
    OnlineStreamEvent,
    OnlineStreamProcessor,
    OnlineStreamReplayError,
    OnlineStreamSequenceGapError,
)


def _setup(path):
    store = SQLiteStore(path)
    store.initialize()
    config = OnlineDetectorConfig(min_reference_samples=10, min_votes=1)
    processor = OnlineStreamProcessor(store, config=config)
    processor.register_device(
        "device-stream-01",
        {"temperature-01": np.linspace(20.0, 21.0, 30),
         "pressure-01": np.linspace(100.0, 102.0, 30)},
        initial_sequence=10,
    )
    return store, processor


def _event(sequence, *, source_id=None, sensor="temperature-01", value=25.0):
    return OnlineStreamEvent(
        device_id="device-stream-01",
        sensor_id=sensor,
        sequence_number=sequence,
        source_record_id=source_id or f"device-stream-01:{sequence}",
        value=value,
    )


def test_durable_stream_processes_in_order_and_exact_replay_is_idempotent(tmp_path):
    store, processor = _setup(tmp_path / "stream.sqlite3")
    first = processor.process(_event(11))
    duplicate = processor.process(_event(11))

    assert first["status"] == "processed"
    assert duplicate["status"] == "duplicate"
    assert first["detection"] == duplicate["detection"]
    assert duplicate["revision"] == first["revision"]
    checkpoint = store.load_online_stream_state(first["stream_id"])
    assert checkpoint["last_sequence"] == 11
    assert checkpoint["last_event_id"] == "device-stream-01:11"
    assert checkpoint["revision"] == 2


def test_stream_rejects_gaps_and_stale_or_conflicting_replays(tmp_path):
    store, processor = _setup(tmp_path / "stream-order.sqlite3")
    stream_id = processor.process(_event(11))["stream_id"]

    with pytest.raises(OnlineStreamSequenceGapError) as gap:
        processor.process(_event(13))
    assert gap.value.expected_sequence == 12
    assert store.load_online_stream_state(stream_id)["last_sequence"] == 11

    processor.process(_event(12))
    with pytest.raises(OnlineStreamReplayError, match="different source_record_id"):
        processor.process(_event(12, source_id="forged-sequence-12"))
    with pytest.raises(OnlineStreamReplayError, match="different sequence_number"):
        processor.process(_event(13, source_id="device-stream-01:12"))
    with pytest.raises(OnlineStreamReplayError, match="stale"):
        processor.process(_event(11, source_id="old-unrecorded-id"))
    assert store.load_online_stream_state(stream_id)["last_sequence"] == 12


def test_stream_restores_monitor_state_after_a_new_processor_instance(tmp_path):
    path = tmp_path / "stream-restart.sqlite3"
    store, processor = _setup(path)
    first = processor.process(_event(11))
    second_store = SQLiteStore(path)
    restored = OnlineStreamProcessor(
        second_store,
        config=OnlineDetectorConfig(min_reference_samples=10, min_votes=1),
    )
    second = restored.process(_event(12))

    assert first["status"] == "processed"
    assert second["status"] == "processed"
    assert second["revision"] == 3
    assert second_store.load_online_stream_state(first["stream_id"])["last_sequence"] == 12


def test_concurrent_exact_delivery_commits_once_and_returns_duplicate(tmp_path):
    path = tmp_path / "stream-concurrent.sqlite3"
    store, processor = _setup(path)
    second_processor = OnlineStreamProcessor(
        SQLiteStore(path),
        config=OnlineDetectorConfig(min_reference_samples=10, min_votes=1),
    )
    event = _event(11)
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda worker: worker.process(event), (processor, second_processor)))

    assert sorted(result["status"] for result in results) == ["duplicate", "processed"]
    stream_id = results[0]["stream_id"]
    assert store.load_online_stream_state(stream_id)["last_sequence"] == 11


def test_unknown_sensor_and_unregistered_device_fail_closed(tmp_path):
    store, processor = _setup(tmp_path / "stream-validation.sqlite3")
    with pytest.raises(KeyError, match="not registered"):
        processor.process(OnlineStreamEvent("unknown-device", "temperature", 1, "id-1", 1.0))
    with pytest.raises(KeyError, match="no approved healthy calibration"):
        processor.process(_event(11, sensor="unknown-sensor"))


def test_bounded_consumer_applies_backpressure_when_full():
    started = Event()
    release = Event()

    class BlockingProcessor:
        def process(self, event):
            started.set()
            assert release.wait(5)
            return {"status": "processed", "sequence_number": event.sequence_number}

    event = _event(11)
    consumer = BoundedOnlineStreamConsumer(BlockingProcessor(), max_queue_size=1)
    try:
        first = consumer.submit(event)
        assert started.wait(2)
        second = consumer.submit(_event(12))
        with pytest.raises(OnlineStreamBackpressureError):
            consumer.submit(_event(13))
        assert consumer.queue_depth == 1
        release.set()
        assert first.result(timeout=3)["sequence_number"] == 11
        assert second.result(timeout=3)["sequence_number"] == 12
    finally:
        release.set()
        consumer.close(timeout=5)



def test_stream_can_resume_from_operator_supplied_nonzero_sequence(tmp_path):
    store = SQLiteStore(tmp_path / "stream-offset.sqlite3")
    store.initialize()
    config = OnlineDetectorConfig(min_reference_samples=10, min_votes=1)
    processor = OnlineStreamProcessor(store, config=config)
    registered = processor.register_device(
        "device-stream-offset",
        {"temperature-01": np.linspace(20.0, 21.0, 30)},
        initial_sequence=500,
    )

    checkpoint = store.load_online_stream_state(registered["stream_id"])
    assert checkpoint["last_sequence"] == 500
    assert checkpoint["last_event_id"] == ""

    event = OnlineStreamEvent(
        device_id="device-stream-offset",
        sensor_id="temperature-01",
        sequence_number=501,
        source_record_id="device-stream-offset:501",
        value=25.0,
    )
    result = processor.process(event)
    assert result["status"] == "processed"
    assert store.load_online_stream_state(registered["stream_id"])["last_sequence"] == 501
