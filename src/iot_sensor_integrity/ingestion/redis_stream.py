"""Shared Redis Streams transport for durable online sensor events.

The queue is intentionally separate from the in-process HTTP consumer. A worker
reads at-least-once deliveries, runs OnlineStreamProcessor, and ACKs only after
the database state and replay ledger have committed. The database ledger makes
a crash between commit and ACK safe to replay.
"""
from __future__ import annotations

import json
import logging
import math
import threading
from dataclasses import dataclass
from typing import Any

from iot_sensor_integrity.database.online_stream_records import (
    OnlineStreamSequenceConflictError,
    OnlineStreamStateConflictError,
)
from iot_sensor_integrity.ingestion.online_stream import (
    OnlineStreamBackpressureError,
    OnlineStreamConcurrencyError,
    OnlineStreamEvent,
    OnlineStreamProcessor,
    OnlineStreamReplayError,
    OnlineStreamSequenceGapError,
)

_ENQUEUE_SCRIPT = """
local current = redis.call('XLEN', KEYS[1])
if current >= tonumber(ARGV[1]) then
    return false
end
return redis.call('XADD', KEYS[1], '*', 'payload', ARGV[2])
"""

_ACK_SCRIPT = """
local acknowledged = redis.call('XACK', KEYS[1], ARGV[1], ARGV[2])
if acknowledged == 1 then
    redis.call('XDEL', KEYS[1], ARGV[2])
end
return acknowledged
"""

LOGGER = logging.getLogger(__name__)

_DEAD_LETTER_SCRIPT = """
-- Publish to the dead-letter stream before ACKing the source. Redis Lua
-- scripts do not roll back earlier writes after a later runtime error, so
-- ACK-first could lose a pending message if the DLQ write failed.
local dead_letter_id = redis.call(
    'XADD', KEYS[2], '*',
    'original_message_id', ARGV[2],
    'payload', ARGV[3],
    'reason', ARGV[4]
)
local acknowledged = redis.call('XACK', KEYS[1], ARGV[1], ARGV[2])
if acknowledged == 1 then
    redis.call('XDEL', KEYS[1], ARGV[2])
    return 1
end
redis.call('XDEL', KEYS[2], dead_letter_id)
return 0
"""


class RedisOnlineQueueError(RuntimeError):
    """Base error for the Redis Streams online-event transport."""


class RedisOnlineQueueFullError(OnlineStreamBackpressureError):
    """Raised when the shared stream has reached its configured capacity."""


class RedisOnlineQueueMessageError(RuntimeError):
    """Raised when a Redis stream entry cannot be represented as a message."""


@dataclass(frozen=True)
class RedisOnlineQueueMessage:
    """One pending delivery read from the shared Redis stream."""

    message_id: str
    event: OnlineStreamEvent | None
    payload: str


class RedisOnlineEventQueue:
    """Redis Streams queue with bounded capacity and explicit ACK semantics.

    Use one consumer group per stream. Successful ACK and deletion are atomic.
    Unacknowledged entries remain pending and can be reclaimed after a worker
    crash. The database replay ledger, not Redis, is the source of idempotency.
    """

    def __init__(
        self,
        client: Any,
        *,
        stream_name: str = "iot:online:events",
        group_name: str = "iot-online-processors",
        dead_letter_stream: str | None = None,
        max_stream_length: int = 100_000,
    ) -> None:
        if client is None or not callable(getattr(client, "eval", None)):
            raise TypeError("client must be a Redis client supporting eval")
        if not isinstance(stream_name, str) or not stream_name.strip():
            raise ValueError("stream_name must be non-empty")
        if not isinstance(group_name, str) or not group_name.strip():
            raise ValueError("group_name must be non-empty")
        if isinstance(max_stream_length, bool) or not isinstance(max_stream_length, int):
            raise ValueError("max_stream_length must be an integer")
        if max_stream_length < 1:
            raise ValueError("max_stream_length must be positive")
        self.client = client
        self.stream_name = stream_name.strip()
        self.group_name = group_name.strip()
        self.dead_letter_stream = (
            dead_letter_stream.strip()
            if isinstance(dead_letter_stream, str) and dead_letter_stream.strip()
            else f"{self.stream_name}:dead-letter"
        )
        if self.dead_letter_stream == self.stream_name:
            raise ValueError("dead-letter stream must differ from the event stream")
        self.max_stream_length = max_stream_length

    @staticmethod
    def _text(value: Any) -> str:
        if isinstance(value, bytes):
            return value.decode("utf-8")
        return str(value)

    @staticmethod
    def _validate_consumer(consumer_name: str) -> str:
        if (
            not isinstance(consumer_name, str)
            or not consumer_name.strip()
            or len(consumer_name) > 128
        ):
            raise ValueError("consumer_name must contain 1-128 non-whitespace characters")
        return consumer_name.strip()

    @staticmethod
    def _encode_event(event: OnlineStreamEvent) -> str:
        OnlineStreamProcessor._validate_event(event)
        value = event.value
        if value is not None:
            numeric = float(value)
            # The online detector treats non-finite readings as unscored/missing.
            value = numeric if math.isfinite(numeric) else None
        payload = {
            "device_id": event.device_id.strip(),
            "sensor_id": event.sensor_id.strip(),
            "sequence_number": event.sequence_number,
            "source_record_id": event.source_record_id.strip(),
            "value": value,
        }
        return json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))

    @staticmethod
    def _decode_message(message_id: Any, fields: Any) -> RedisOnlineQueueMessage:
        normalized = {
            RedisOnlineEventQueue._text(key): RedisOnlineEventQueue._text(value)
            for key, value in dict(fields).items()
        }
        payload = normalized.get("payload", "")
        event: OnlineStreamEvent | None = None
        try:
            decoded = json.loads(payload)
            if not isinstance(decoded, dict):
                raise ValueError("event payload must be a JSON object")
            event = OnlineStreamEvent(**decoded)
        except (TypeError, ValueError, json.JSONDecodeError):
            # Keep malformed entries visible to the worker so they are moved to
            # the dead-letter stream rather than crashing the polling loop.
            event = None
        return RedisOnlineQueueMessage(
            message_id=RedisOnlineEventQueue._text(message_id),
            event=event,
            payload=payload,
        )

    def ensure_group(self) -> None:
        """Create the consumer group once; tolerate an already-created group."""
        try:
            self.client.xgroup_create(
                name=self.stream_name,
                groupname=self.group_name,
                id="0-0",
                mkstream=True,
            )
        except Exception as exc:  # Redis ResponseError is optional at import time.
            if "BUSYGROUP" not in str(exc).upper():
                raise

    def health_check(self) -> bool:
        """Check Redis connectivity and ensure the consumer group exists."""
        if not self.client.ping():
            return False
        self.ensure_group()
        return True

    def enqueue(self, event: OnlineStreamEvent) -> str:
        """Append one event or raise when the bounded shared stream is full."""
        payload = self._encode_event(event)
        self.ensure_group()
        result = self.client.eval(
            _ENQUEUE_SCRIPT,
            1,
            self.stream_name,
            self.max_stream_length,
            payload,
        )
        if result in (None, False, 0, b""):
            raise RedisOnlineQueueFullError(
                f"Redis online stream is full ({self.max_stream_length} pending entries)"
            )
        return self._text(result)

    def _decode_records(self, response: Any) -> list[RedisOnlineQueueMessage]:
        messages: list[RedisOnlineQueueMessage] = []
        for _stream, entries in response or []:
            for message_id, fields in entries:
                messages.append(self._decode_message(message_id, fields))
        return messages

    def read_new(
        self,
        consumer_name: str,
        *,
        count: int = 32,
        block_ms: int = 0,
    ) -> list[RedisOnlineQueueMessage]:
        """Read new messages into this consumer's pending-entry list."""
        consumer = self._validate_consumer(consumer_name)
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise ValueError("count must be a positive integer")
        if isinstance(block_ms, bool) or not isinstance(block_ms, int) or block_ms < 0:
            raise ValueError("block_ms must be a non-negative integer")
        self.ensure_group()
        options = {"count": count}
        # Redis BLOCK 0 means wait forever; omit BLOCK for a non-blocking poll.
        if block_ms > 0:
            options["block"] = block_ms
        response = self.client.xreadgroup(
            self.group_name,
            consumer,
            {self.stream_name: ">"},
            **options,
        )
        return self._decode_records(response)

    def claim_pending(
        self,
        consumer_name: str,
        *,
        min_idle_ms: int = 30_000,
        count: int = 32,
        start_id: str = "0-0",
    ) -> tuple[str, list[RedisOnlineQueueMessage]]:
        """Reclaim abandoned deliveries after the configured worker-idle time."""
        consumer = self._validate_consumer(consumer_name)
        if isinstance(min_idle_ms, bool) or not isinstance(min_idle_ms, int) or min_idle_ms < 0:
            raise ValueError("min_idle_ms must be a non-negative integer")
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise ValueError("count must be a positive integer")
        response = self.client.xautoclaim(
            self.stream_name,
            self.group_name,
            consumer,
            int(min_idle_ms),
            start_id=start_id,
            count=int(count),
        )
        if not isinstance(response, (tuple, list)) or len(response) < 2:
            raise RedisOnlineQueueMessageError("Redis XAUTOCLAIM returned an unexpected response")
        return self._text(response[0]), [
            self._decode_message(message_id, fields) for message_id, fields in response[1]
        ]

    def acknowledge(self, message_id: str) -> bool:
        """Atomically ACK and delete one successfully processed queue entry."""
        if not isinstance(message_id, str) or not message_id.strip():
            raise ValueError("message_id must be non-empty")
        result = self.client.eval(
            _ACK_SCRIPT,
            1,
            self.stream_name,
            self.group_name,
            message_id.strip(),
        )
        return int(result or 0) == 1

    def dead_letter(self, message: RedisOnlineQueueMessage, reason: str) -> bool:
        """Atomically publish a permanent failure to the DLQ and ACK its source."""
        if not isinstance(message, RedisOnlineQueueMessage):
            raise TypeError("message must be a RedisOnlineQueueMessage")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason must be non-empty")
        result = self.client.eval(
            _DEAD_LETTER_SCRIPT,
            2,
            self.stream_name,
            self.dead_letter_stream,
            self.group_name,
            message.message_id,
            message.payload,
            reason.strip()[:1_000],
        )
        return int(result or 0) == 1

    def stream_length(self) -> int:
        """Return the number of queued or pending event entries."""
        return int(self.client.xlen(self.stream_name))

    def pending_count(self) -> int:
        """Return the number of entries awaiting ACK in this consumer group."""
        summary = self.client.xpending(self.stream_name, self.group_name)
        if isinstance(summary, dict):
            return int(summary.get("pending", summary.get(b"pending", 0)) or 0)
        return int(getattr(summary, "pending", 0) or 0)

    def status_snapshot(self) -> dict[str, Any]:
        """Return queue and consumer-group counters without creating groups or reading messages."""
        def field(mapping: Any, name: str, default: Any = None) -> Any:
            if isinstance(mapping, dict):
                return mapping.get(name, mapping.get(name.encode("utf-8"), default))
            return getattr(mapping, name, default)

        xinfo_groups = getattr(self.client, "xinfo_groups", None)
        group_info = None
        exists = getattr(self.client, "exists", None)
        stream_exists = bool(exists(self.stream_name)) if callable(exists) else None
        if callable(xinfo_groups) and stream_exists is not False:
            for group in xinfo_groups(self.stream_name) or []:
                group_name = field(group, "name")
                if group_name is not None and self._text(group_name) == self.group_name:
                    group_info = group
                    break

        # If XINFO GROUPS is available and the group is absent, do not call
        # XPENDING (which would raise NOGROUP) and do not create the group.
        if callable(xinfo_groups) and group_info is None:
            pending_summary: Any = {"pending": 0, "min": None, "max": None, "consumers": []}
            group_exists: bool | None = False
        else:
            pending_summary = self.client.xpending(self.stream_name, self.group_name)
            group_exists = True if callable(xinfo_groups) else None

        pending_consumers = field(pending_summary, "consumers", []) or []
        consumers = []
        for item in pending_consumers:
            name = field(item, "name")
            consumers.append(
                {
                    "name": self._text(name) if name is not None else None,
                    "pending": int(field(item, "pending", 0) or 0),
                }
            )

        raw_lag = field(group_info, "lag") if group_info is not None else None
        raw_consumers = field(group_info, "consumers") if group_info is not None else None
        raw_min = field(pending_summary, "min")
        raw_max = field(pending_summary, "max")
        return {
            "stream_name": self.stream_name,
            "consumer_group": self.group_name,
            "consumer_group_exists": group_exists,
            "dead_letter_stream": self.dead_letter_stream,
            "stream_entries": int(self.client.xlen(self.stream_name)),
            "pending_entries": int(field(pending_summary, "pending", 0) or 0),
            "pending_min_id": self._text(raw_min) if raw_min is not None else None,
            "pending_max_id": self._text(raw_max) if raw_max is not None else None,
            "pending_consumers": consumers,
            "consumer_lag": int(raw_lag) if raw_lag is not None else None,
            "consumer_count": int(raw_consumers) if raw_consumers is not None else None,
            "dead_letter_entries": int(self.client.xlen(self.dead_letter_stream)),
            "max_stream_length": self.max_stream_length,
        }


class RedisOnlineStreamWorker:
    """Serial worker for a shared Redis queue and durable stream processor.

    Multiple workers may run concurrently. Device sequence gaps remain pending;
    a worker retries deferred entries after processing the rest of its batch.
    Abandoned messages are reclaimed with XAUTOCLAIM. Set min_idle_ms above the
    normal maximum processing time to avoid stealing active work.
    """

    def __init__(
        self,
        queue: RedisOnlineEventQueue,
        processor: OnlineStreamProcessor,
        *,
        consumer_name: str,
        batch_size: int = 32,
        min_idle_ms: int = 30_000,
    ) -> None:
        if not isinstance(queue, RedisOnlineEventQueue):
            raise TypeError("queue must be a RedisOnlineEventQueue")
        if not callable(getattr(processor, "process", None)):
            raise TypeError("processor must provide process(event)")
        if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
            raise ValueError("batch_size must be a positive integer")
        if isinstance(min_idle_ms, bool) or not isinstance(min_idle_ms, int) or min_idle_ms < 0:
            raise ValueError("min_idle_ms must be a non-negative integer")
        self.queue = queue
        self.processor = processor
        self.consumer_name = queue._validate_consumer(consumer_name)
        self.batch_size = int(batch_size)
        self.min_idle_ms = int(min_idle_ms)
        self._deferred_messages: list[RedisOnlineQueueMessage] = []

    @staticmethod
    def _message_order(message: RedisOnlineQueueMessage) -> tuple[int, int]:
        try:
            left, right = message.message_id.split("-", 1)
            return int(left), int(right)
        except (ValueError, AttributeError):
            return 0, 0

    def _handle(self, message: RedisOnlineQueueMessage) -> str:
        if message.event is None:
            self.queue.dead_letter(message, "Malformed online event payload")
            return "dead_lettered"
        try:
            self.processor.process(message.event)
        except OnlineStreamSequenceGapError:
            return "deferred"
        except (
            OnlineStreamConcurrencyError,
            OnlineStreamStateConflictError,
            OnlineStreamSequenceConflictError,
        ):
            return "retryable"
        except (OnlineStreamReplayError, KeyError, TypeError, ValueError) as exc:
            self.queue.dead_letter(message, f"{type(exc).__name__}: {exc}")
            return "dead_lettered"
        except Exception:
            # Keep unexpected infrastructure failures pending for XAUTOCLAIM.
            return "retryable"
        self.queue.acknowledge(message.message_id)
        return "acknowledged"

    def run_once(self, *, block_ms: int = 0) -> dict[str, int]:
        """Process one batch, reclaim abandoned work, and retry same-batch gaps."""
        if isinstance(block_ms, bool) or not isinstance(block_ms, int) or block_ms < 0:
            raise ValueError("block_ms must be a non-negative integer")
        self.queue.ensure_group()
        _cursor, abandoned = self.queue.claim_pending(
            self.consumer_name,
            min_idle_ms=self.min_idle_ms,
            count=self.batch_size,
        )
        new_messages = self.queue.read_new(
            self.consumer_name,
            count=self.batch_size,
            block_ms=block_ms,
        )
        by_id = {
            message.message_id: message
            for message in self._deferred_messages + abandoned + new_messages
        }
        self._deferred_messages = []
        messages = sorted(by_id.values(), key=self._message_order)
        report = {
            "received": len(messages),
            "acknowledged": 0,
            "dead_lettered": 0,
            "deferred": 0,
            "retryable": 0,
        }
        deferred: list[RedisOnlineQueueMessage] = []
        made_progress = False
        for message in messages:
            outcome = self._handle(message)
            if outcome == "deferred":
                deferred.append(message)
                report["deferred"] += 1
            elif outcome == "retryable":
                report["retryable"] += 1
            elif outcome == "dead_lettered":
                report["dead_lettered"] += 1
                made_progress = True
            else:
                report["acknowledged"] += 1
                made_progress = True
        remaining_deferred: list[RedisOnlineQueueMessage] = []
        if made_progress and deferred:
            for message in deferred:
                outcome = self._handle(message)
                if outcome == "deferred":
                    remaining_deferred.append(message)
                elif outcome == "retryable":
                    report["retryable"] += 1
                elif outcome == "dead_lettered":
                    report["dead_lettered"] += 1
                else:
                    report["acknowledged"] += 1
        else:
            remaining_deferred.extend(deferred)
        # Retry gaps immediately on later polls after the missing sequence arrives.
        # Redis Pending Entries List + XAUTOCLAIM remains the restart recovery path.
        self._deferred_messages = remaining_deferred
        return report

    def run_forever(
        self,
        stop_event: threading.Event,
        *,
        poll_block_ms: int = 1_000,
    ) -> None:
        """Poll until stop_event is set; pending entries survive worker shutdown."""
        if not callable(getattr(stop_event, "is_set", None)):
            raise TypeError("stop_event must provide is_set()")
        if isinstance(poll_block_ms, bool) or poll_block_ms < 0:
            raise ValueError("poll_block_ms must be non-negative")
        while not stop_event.is_set():
            try:
                self.run_once(block_ms=poll_block_ms)
            except Exception:  # noqa: BLE001 - leave unacked messages pending on failures
                LOGGER.exception("Redis online stream worker iteration failed")
                stop_event.wait(1.0)
