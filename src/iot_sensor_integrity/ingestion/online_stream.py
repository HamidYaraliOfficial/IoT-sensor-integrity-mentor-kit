"""Durable, idempotent per-device online stream processing.

The processor advances a frozen per-sensor detector state only when a device
sequence is exactly next. State advancement and replay-ledger insertion are
committed atomically by the persistence adapter.
"""
from __future__ import annotations

import hashlib
import queue
import threading
from concurrent.futures import Future
from dataclasses import asdict, dataclass
from typing import Any, Mapping


from iot_sensor_integrity.database.online_stream_records import (
    OnlineStreamSequenceConflictError,
    OnlineStreamStateConflictError,
)
from iot_sensor_integrity.detection.online import (
    OnlineDetectorConfig,
    OnlineSensorIntegrityMonitor,
)


class OnlineStreamBackpressureError(RuntimeError):
    """Raised when the bounded consumer queue has no free capacity."""


class OnlineStreamReplayError(RuntimeError):
    """Raised when a sequence or source identity conflicts with the replay ledger."""


class OnlineStreamSequenceGapError(RuntimeError):
    """Raised when an event arrives ahead of the next contiguous device sequence."""

    def __init__(self, expected_sequence: int, received_sequence: int) -> None:
        self.expected_sequence = expected_sequence
        self.received_sequence = received_sequence
        super().__init__(
            f"device stream expects sequence {expected_sequence}, received {received_sequence}"
        )


class OnlineStreamConcurrencyError(RuntimeError):
    """Raised when repeated optimistic retries cannot advance the stream."""


@dataclass(frozen=True)
class OnlineStreamEvent:
    """One authenticated device measurement to be scored in its device sequence."""

    device_id: str
    sensor_id: str
    sequence_number: int
    source_record_id: str
    value: float | int | None


def online_stream_id_for_device(device_id: str) -> str:
    """Return a stable opaque DB-safe stream key without exposing the device ID."""
    if not isinstance(device_id, str) or not device_id.strip() or len(device_id) > 256:
        raise ValueError("device_id must be a non-empty string of at most 256 characters")
    digest = hashlib.sha256(device_id.strip().encode("utf-8")).hexdigest()
    return f"device-{digest[:48]}"


class OnlineStreamProcessor:
    """Persistently process per-device sequence streams over SQLite or PostgreSQL.

    Sequence numbers are device-scoped and must increase contiguously. This is
    deliberately strict: a gap returns a retryable condition; a stale sequence
    without a retained exact ledger match is rejected as a replay.
    """

    def __init__(
        self,
        store: Any,
        *,
        config: OnlineDetectorConfig | None = None,
        max_conflict_retries: int = 8,
    ) -> None:
        if max_conflict_retries < 1:
            raise ValueError("max_conflict_retries must be positive")
        required = (
            "create_online_stream_state",
            "load_online_stream_state",
            "find_online_stream_events",
            "commit_online_stream_event",
        )
        if any(not callable(getattr(store, name, None)) for name in required):
            raise TypeError("store does not implement the durable online stream API")
        self.store = store
        self.config = config or OnlineDetectorConfig()
        self.max_conflict_retries = max_conflict_retries

    def register_device(
        self,
        device_id: str,
        reference_by_sensor: Mapping[str, Any],
        *,
        initial_sequence: int = 0,
    ) -> dict[str, Any]:
        """Register an explicitly calibrated device stream before accepting events."""
        stream_id = online_stream_id_for_device(device_id)
        if not isinstance(reference_by_sensor, Mapping) or not reference_by_sensor:
            raise ValueError("reference_by_sensor must be a non-empty sensor-to-values mapping")
        monitor = OnlineSensorIntegrityMonitor(self.config).fit(reference_by_sensor)
        revision = self.store.create_online_stream_state(
            stream_id,
            device_id.strip(),
            monitor.state_dict(),
            initial_sequence=initial_sequence,
        )
        return {
            "device_id": device_id.strip(),
            "stream_id": stream_id,
            "revision": revision,
            "initial_sequence": initial_sequence,
            "sensors": list(monitor.sensors),
        }

    @staticmethod
    def _validate_event(event: OnlineStreamEvent) -> None:
        if not isinstance(event, OnlineStreamEvent):
            raise TypeError("event must be an OnlineStreamEvent")
        if (
            not isinstance(event.device_id, str)
            or not isinstance(event.sensor_id, str)
            or not event.device_id.strip()
            or not event.sensor_id.strip()
        ):
            raise ValueError("device_id and sensor_id must be non-empty")
        if (
            isinstance(event.sequence_number, bool)
            or not isinstance(event.sequence_number, int)
            or event.sequence_number < 1
        ):
            raise ValueError("sequence_number must be a positive integer")
        if (
            not isinstance(event.source_record_id, str)
            or not event.source_record_id.strip()
            or len(event.source_record_id) > 512
        ):
            raise ValueError("source_record_id must contain 1-512 non-whitespace characters")
        if event.value is not None and isinstance(event.value, bool):
            raise ValueError("value must be numeric, None or a non-finite missing marker")

    @staticmethod
    def _outcome(
        *,
        status: str,
        event: OnlineStreamEvent,
        stream_id: str,
        revision: int,
        detection: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        return {
            "status": status,
            "device_id": event.device_id,
            "sensor_id": event.sensor_id,
            "sequence_number": event.sequence_number,
            "source_record_id": event.source_record_id,
            "stream_id": stream_id,
            "revision": revision,
            "detection": dict(detection) if detection is not None else None,
        }

    def process(self, event: OnlineStreamEvent) -> dict[str, Any]:
        """Score and persist one event; exact redeliveries return the ledger result."""
        self._validate_event(event)
        device_id = event.device_id.strip()
        sensor_id = event.sensor_id.strip()
        stream_id = online_stream_id_for_device(device_id)

        for _attempt in range(self.max_conflict_retries):
            current = self.store.load_online_stream_state(stream_id)
            if current is None:
                raise KeyError(
                    f"device stream {device_id!r} is not registered with a healthy reference"
                )
            if current["device_id"] != device_id:
                raise OnlineStreamReplayError("device stream identity does not match the event")

            ledger = self.store.find_online_stream_events(
                stream_id, event.sequence_number, event.source_record_id.strip()
            )
            by_sequence = ledger["by_sequence"]
            by_source = ledger["by_source_record_id"]
            if by_sequence is not None:
                if by_sequence["source_record_id"] == event.source_record_id.strip():
                    return self._outcome(
                        status="duplicate",
                        event=event,
                        stream_id=stream_id,
                        revision=current["revision"],
                        detection=by_sequence["result"].get("detection"),
                    )
                raise OnlineStreamReplayError(
                    "sequence_number is already associated with a different source_record_id"
                )
            if by_source is not None:
                raise OnlineStreamReplayError(
                    "source_record_id was already processed with a different sequence_number"
                )

            expected_sequence = int(current["last_sequence"]) + 1
            if event.sequence_number < expected_sequence:
                raise OnlineStreamReplayError(
                    f"sequence {event.sequence_number} is stale; last committed sequence is "
                    f"{current['last_sequence']}"
                )
            if event.sequence_number > expected_sequence:
                raise OnlineStreamSequenceGapError(
                    expected_sequence, event.sequence_number
                )

            monitor = OnlineSensorIntegrityMonitor(self.config)
            monitor.load_state_dict(current["state"])
            if sensor_id not in monitor.sensors:
                raise KeyError(
                    f"sensor {sensor_id!r} has no approved healthy calibration for this device"
                )
            detection = monitor.update(sensor_id, event.value)
            detection_payload = asdict(detection)
            detection_payload["votes"] = list(detection.votes)
            event_result = {
                "device_id": device_id,
                "sensor_id": sensor_id,
                "sequence_number": event.sequence_number,
                "source_record_id": event.source_record_id.strip(),
                "detection": detection_payload,
            }
            try:
                revision = self.store.commit_online_stream_event(
                    stream_id,
                    device_id,
                    event.sequence_number,
                    event.source_record_id.strip(),
                    monitor.state_dict(),
                    event_result,
                    expected_revision=int(current["revision"]),
                )
            except OnlineStreamStateConflictError:
                # A peer committed first. Reload before deciding whether this is
                # an exact duplicate, a gap or a genuinely stale/replayed event.
                continue
            except OnlineStreamSequenceConflictError:
                continue
            return self._outcome(
                status="processed",
                event=event,
                stream_id=stream_id,
                revision=revision,
                detection=detection_payload,
            )

        raise OnlineStreamConcurrencyError(
            f"stream {stream_id!r} did not stabilize after "
            f"{self.max_conflict_retries} compare-and-swap retries"
        )


_STOP = object()


class BoundedOnlineStreamConsumer:
    """Single-process bounded worker; DB CAS still coordinates multiple instances."""

    def __init__(
        self,
        processor: OnlineStreamProcessor,
        *,
        max_queue_size: int = 256,
        thread_name: str = "iot-online-stream-consumer",
    ) -> None:
        if max_queue_size < 1:
            raise ValueError("max_queue_size must be positive")
        self.processor = processor
        self._queue: queue.Queue[Any] = queue.Queue(maxsize=max_queue_size)
        self._closed = False
        self._lock = threading.Lock()
        self._thread = threading.Thread(
            target=self._run, name=thread_name, daemon=True
        )
        self._thread.start()

    @property
    def queue_depth(self) -> int:
        return self._queue.qsize()

    @property
    def capacity(self) -> int:
        return self._queue.maxsize

    def submit(self, event: OnlineStreamEvent) -> Future[dict[str, Any]]:
        """Enqueue without blocking; queue saturation raises a retryable error."""
        future: Future[dict[str, Any]] = Future()
        with self._lock:
            if self._closed:
                raise RuntimeError("online stream consumer is closed")
            try:
                self._queue.put_nowait((event, future))
            except queue.Full as exc:
                raise OnlineStreamBackpressureError(
                    f"online stream queue is full ({self.capacity} pending events)"
                ) from exc
        return future

    def _run(self) -> None:
        while True:
            item = self._queue.get()
            try:
                if item is _STOP:
                    return
                event, future = item
                try:
                    future.set_result(self.processor.process(event))
                except BaseException as exc:  # propagate to the waiting HTTP/MQTT caller
                    future.set_exception(exc)
            finally:
                self._queue.task_done()

    def close(self, *, timeout: float = 10.0) -> None:
        """Stop after draining queued work; fail explicitly if the worker is stuck."""
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        with self._lock:
            if self._closed:
                return
            self._closed = True
            try:
                self._queue.put(_STOP, timeout=timeout)
            except queue.Full as exc:
                self._closed = False
                raise TimeoutError("timed out while closing the online stream queue") from exc
        self._thread.join(timeout=timeout)
        if self._thread.is_alive():
            raise TimeoutError("online stream consumer did not stop before the timeout")

    def __enter__(self) -> "BoundedOnlineStreamConsumer":
        return self

    def __exit__(self, _exc_type, _exc, _traceback) -> None:
        self.close()
