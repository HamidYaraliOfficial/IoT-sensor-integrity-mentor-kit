"""Environment-driven runtime for Redis-backed online stream processing."""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import signal
import threading
from dataclasses import fields
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np

from iot_sensor_integrity.database import PostgresStore
from iot_sensor_integrity.detection.online import OnlineDetectorConfig
from iot_sensor_integrity.ingestion.online_stream import OnlineStreamEvent, OnlineStreamProcessor
from iot_sensor_integrity.ingestion.redis_stream import (
    RedisOnlineEventQueue,
    RedisOnlineStreamWorker,
)

LOGGER = logging.getLogger(__name__)


def detector_config_from_environment() -> OnlineDetectorConfig:
    """Load one validated detector configuration shared by registration and workers."""
    raw = os.getenv("IOT_ONLINE_DETECTOR_CONFIG_JSON", "").strip()
    if not raw:
        return OnlineDetectorConfig()
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("IOT_ONLINE_DETECTOR_CONFIG_JSON must contain valid JSON") from exc
    if not isinstance(payload, dict):
        raise ValueError("IOT_ONLINE_DETECTOR_CONFIG_JSON must be a JSON object")
    allowed = {field.name for field in fields(OnlineDetectorConfig)}
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError(f"unknown detector config fields: {sorted(unknown)}")
    return OnlineDetectorConfig(**payload)


def load_calibration_reference(path: str | Path, *, min_samples: int) -> tuple[dict[str, np.ndarray], str]:
    """Read a sensor-to-clean-values JSON file and return data plus its SHA-256."""
    source = Path(path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    raw = source.read_bytes()
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("calibration file must be UTF-8 JSON") from exc
    if not isinstance(payload, dict) or not payload:
        raise ValueError("calibration JSON must map sensor IDs to numeric arrays")
    reference: dict[str, np.ndarray] = {}
    for sensor_id, values in payload.items():
        if not isinstance(sensor_id, str) or not sensor_id.strip():
            raise ValueError("calibration sensor IDs must be non-empty strings")
        if not isinstance(values, list) or len(values) < min_samples:
            raise ValueError(
                f"sensor {sensor_id!r} requires at least {min_samples} reference values"
            )
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in values):
            raise ValueError(f"sensor {sensor_id!r} calibration values must be numeric")
        array = np.asarray(values, dtype=np.float64)
        if not np.isfinite(array).all():
            raise ValueError(f"sensor {sensor_id!r} calibration values must be finite")
        reference[sensor_id.strip()] = array
    return reference, hashlib.sha256(raw).hexdigest()


def _required_environment(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} must be configured")
    return value


def _positive_env(name: str, default: int, *, allow_zero: bool = False) -> int:
    raw = os.getenv(name, str(default))
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer") from exc
    if value < (0 if allow_zero else 1):
        qualifier = "non-negative" if allow_zero else "positive"
        raise RuntimeError(f"{name} must be {qualifier}")
    return value


def _create_queue(client: Any) -> RedisOnlineEventQueue:
    return RedisOnlineEventQueue(
        client,
        stream_name=os.getenv("IOT_ONLINE_STREAM_NAME", "iot:online:events"),
        group_name=os.getenv("IOT_ONLINE_CONSUMER_GROUP", "iot-online-processors"),
        dead_letter_stream=os.getenv("IOT_ONLINE_DEAD_LETTER_STREAM") or None,
        max_stream_length=_positive_env("IOT_ONLINE_QUEUE_MAX_LENGTH", 100_000),
    )


def register_main(argv: list[str] | None = None) -> int:
    """Register a device's approved healthy calibration in PostgreSQL."""
    parser = argparse.ArgumentParser(
        prog="iot-integrity-online-register",
        description="Register a device and its approved healthy sensor calibration",
    )
    parser.add_argument("--device-id", required=True)
    parser.add_argument("--calibration-json", type=Path, required=True)
    parser.add_argument("--initial-sequence", type=int, default=0)
    args = parser.parse_args(argv)
    if args.initial_sequence < 0:
        parser.error("--initial-sequence must be non-negative")

    config = detector_config_from_environment()
    reference, digest = load_calibration_reference(
        args.calibration_json,
        min_samples=config.min_reference_samples,
    )
    store = PostgresStore(_required_environment("IOT_POSTGRES_URL"))
    try:
        health = store.health_check()
        processor = OnlineStreamProcessor(store, config=config)
        registered = processor.register_device(
            args.device_id,
            reference,
            initial_sequence=args.initial_sequence,
        )
        print(
            json.dumps(
                {
                    "status": "registered",
                    **registered,
                    "calibration_file_sha256": digest,
                    "postgres_version": health.get("postgres_version"),
                },
                ensure_ascii=False,
                indent=2,
                allow_nan=False,
            )
        )
    finally:
        store.close()
    return 0




def dispatch_outbox_once(
    store: Any,
    queue: RedisOnlineEventQueue,
    *,
    worker_id: str,
    limit: int = 32,
    lease_seconds: int = 60,
) -> dict[str, int]:
    """Publish a leased batch of database outbox rows into Redis Streams.

    If XADD succeeds but marking the row as published fails, a later lease may
    publish a duplicate. The online stream replay ledger deduplicates detector
    state transitions, so delivery remains explicitly at-least-once.
    """
    required = (
        "claim_online_event_outbox",
        "mark_online_event_outbox_published",
        "release_online_event_outbox",
    )
    if any(not callable(getattr(store, name, None)) for name in required):
        raise TypeError("store does not implement the transactional outbox API")
    rows = store.claim_online_event_outbox(
        worker_id, limit=limit, lease_seconds=lease_seconds
    )
    report = {"claimed": len(rows), "published": 0, "retryable": 0, "lease_lost": 0}
    for row in rows:
        outbox_id = str(row["outbox_id"])
        try:
            event = OnlineStreamEvent(**row["event"])
            queue.enqueue(event)
        except Exception as exc:  # noqa: BLE001 - preserve the outbox row for retry
            released = store.release_online_event_outbox(
                outbox_id, worker_id, f"{type(exc).__name__}: {exc}"
            )
            report["retryable"] += 1
            if not released:
                report["lease_lost"] += 1
            LOGGER.warning(
                "Outbox publish failed outbox_id=%s error_type=%s",
                outbox_id,
                type(exc).__name__,
            )
            continue
        if store.mark_online_event_outbox_published(outbox_id, worker_id):
            report["published"] += 1
        else:
            report["lease_lost"] += 1
    return report



def outbox_prune_main(argv: list[str] | None = None) -> int:
    """Prune only published outbox rows using the separate migration-owner role."""
    parser = argparse.ArgumentParser(
        prog="iot-integrity-online-outbox-prune",
        description=(
            "Delete published transactional-outbox rows older than a required retention "
            "period. Pending and leased rows are never pruned."
        ),
    )
    parser.add_argument(
        "--retention-days",
        type=int,
        required=True,
        help="minimum age in days for a published row to be eligible for deletion",
    )
    args = parser.parse_args(argv)
    if args.retention_days < 1:
        parser.error("--retention-days must be a positive integer")

    # The Runtime role is intentionally denied DELETE. This one-shot maintenance
    # command must use the dedicated schema-owner credential, never the API DSN.
    store = PostgresStore(_required_environment("IOT_POSTGRES_MIGRATION_URL"))
    try:
        health = store.health_check()
        cutoff = datetime.now(timezone.utc) - timedelta(days=args.retention_days)
        deleted = store.prune_published_outbox(cutoff)
        print(
            json.dumps(
                {
                    "status": "pruned",
                    "deleted_published_rows": deleted,
                    "retention_days": args.retention_days,
                    "cutoff_utc": cutoff.isoformat(),
                    "postgres_version": health.get("postgres_version"),
                },
                ensure_ascii=False,
                indent=2,
                allow_nan=False,
            )
        )
    finally:
        store.close()
    return 0


def status_main(argv: list[str] | None = None) -> int:
    """Report PostgreSQL Outbox and Redis Streams backlog for monitoring jobs."""
    parser = argparse.ArgumentParser(
        prog="iot-integrity-online-status",
        description=(
            "Read-only operational snapshot of the PostgreSQL Outbox, Redis pending "
            "entries, stream capacity, and dead-letter backlog."
        ),
    )
    parser.add_argument("--max-outbox-pending", type=int)
    parser.add_argument("--max-outbox-leased", type=int)
    parser.add_argument("--max-outbox-oldest-age-seconds", type=float)
    parser.add_argument("--max-outbox-expired-leases", type=int)
    parser.add_argument("--max-redis-pending", type=int)
    parser.add_argument("--max-dead-letter", type=int)
    args = parser.parse_args(argv)

    thresholds = {
        "outbox_pending": args.max_outbox_pending,
        "outbox_leased": args.max_outbox_leased,
        "outbox_oldest_pending_age_seconds": args.max_outbox_oldest_age_seconds,
        "outbox_expired_leases": args.max_outbox_expired_leases,
        "redis_pending": args.max_redis_pending,
        "dead_letter_entries": args.max_dead_letter,
    }
    for name, value in thresholds.items():
        if value is not None and (not np.isfinite(value) or value < 0):
            parser.error(f"--max-{name.replace('_', '-')} must be finite and non-negative")

    postgres_url = _required_environment("IOT_POSTGRES_URL")
    redis_url = _required_environment("IOT_REDIS_URL")
    try:
        import redis
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise RuntimeError(
            "Online status requires the 'auth-distributed' extra"
        ) from exc

    store: PostgresStore | None = None
    client: Any | None = None
    try:
        store = PostgresStore(postgres_url)
        postgres_health = store.health_check()
        client = redis.Redis.from_url(redis_url, decode_responses=True)
        if not client.ping():
            raise RuntimeError("Redis health check failed")
        queue = _create_queue(client)

        outbox = {
            "pending": store.outbox_count("pending"),
            "leased": store.outbox_count("leased"),
            "published": store.outbox_count("published"),
            "oldest_pending_age_seconds": store.outbox_oldest_age_seconds("pending"),
            "oldest_leased_age_seconds": store.outbox_oldest_age_seconds("leased"),
            "expired_leases": store.outbox_expired_lease_count(),
        }
        queue_status = queue.status_snapshot()
        metrics = {
            "outbox_pending": outbox["pending"],
            "outbox_leased": outbox["leased"],
            "outbox_expired_leases": outbox["expired_leases"],
            "outbox_oldest_pending_age_seconds": outbox["oldest_pending_age_seconds"],
            "redis_pending": queue_status["pending_entries"],
            "dead_letter_entries": queue_status["dead_letter_entries"],
        }
        violations = [
            {
                "metric": name,
                "actual": actual,
                "maximum": thresholds[name],
            }
            for name, actual in metrics.items()
            if (
                thresholds[name] is not None
                and actual is not None
                and actual > thresholds[name]
            )
        ]
        group_exists = queue_status.get("consumer_group_exists")
        if group_exists is False:
            violations.append(
                {
                    "metric": "consumer_group_exists",
                    "actual": False,
                    "expected": True,
                }
            )
        has_thresholds = any(value is not None for value in thresholds.values())
        status = (
            "degraded"
            if violations
            else ("healthy" if has_thresholds else "connected")
        )

        print(
            json.dumps(
                {
                    "status": status,
                    "generated_at_utc": datetime.now(timezone.utc).isoformat(),
                    "postgres": {
                        "status": postgres_health.get("status", "ok"),
                        "version": postgres_health.get("postgres_version"),
                    },
                    "outbox": {
                        **outbox,
                        "total": outbox["pending"] + outbox["leased"] + outbox["published"],
                    },
                    "redis_streams": queue_status,
                    "thresholds": {
                        name: value for name, value in thresholds.items() if value is not None
                    },
                    "violations": violations,
                    "thresholds_applied": has_thresholds,
                },
                ensure_ascii=False,
                indent=2,
                allow_nan=False,
            )
        )
        return 2 if violations else 0
    finally:
        if client is not None:
            client.close()
        if store is not None:
            store.close()



def worker_main(argv: list[str] | None = None) -> int:
    """Run one Redis Streams worker until SIGINT or SIGTERM."""
    parser = argparse.ArgumentParser(
        prog="iot-integrity-online-worker",
        description="Consume authenticated online sensor events from Redis Streams",
    )
    parser.add_argument("--consumer-name", default=os.getenv("IOT_ONLINE_WORKER_NAME"))
    parser.add_argument("--batch-size", type=int, default=_positive_env("IOT_ONLINE_WORKER_BATCH_SIZE", 32))
    parser.add_argument("--min-idle-ms", type=int, default=_positive_env("IOT_ONLINE_WORKER_MIN_IDLE_MS", 30_000, allow_zero=True))
    parser.add_argument("--poll-block-ms", type=int, default=_positive_env("IOT_ONLINE_POLL_BLOCK_MS", 1_000, allow_zero=True))
    args = parser.parse_args(argv)
    if args.batch_size < 1 or args.min_idle_ms < 0 or args.poll_block_ms < 0:
        parser.error("batch-size must be positive; min-idle-ms and poll-block-ms non-negative")
    consumer_name = (args.consumer_name or "").strip()
    if not consumer_name:
        import socket
        consumer_name = f"{socket.gethostname()}-{os.getpid()}"

    redis_url = _required_environment("IOT_REDIS_URL")
    postgres_url = _required_environment("IOT_POSTGRES_URL")
    try:
        import redis
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise RuntimeError("Redis Streams worker requires the 'auth-distributed' extra") from exc

    store: PostgresStore | None = None
    client: Any | None = None
    try:
        store = PostgresStore(postgres_url)
        store_health = store.health_check()
        client = redis.Redis.from_url(redis_url, decode_responses=True)
        queue = _create_queue(client)
        if not queue.health_check():
            raise RuntimeError("Redis health check failed")
        processor = OnlineStreamProcessor(store, config=detector_config_from_environment())
        worker = RedisOnlineStreamWorker(
            queue,
            processor,
            consumer_name=consumer_name,
            batch_size=args.batch_size,
            min_idle_ms=args.min_idle_ms,
        )
        stop_event = threading.Event()

        def stop(_signum: int, _frame: Any) -> None:
            stop_event.set()

        signal.signal(signal.SIGINT, stop)
        signal.signal(signal.SIGTERM, stop)
        LOGGER.info(
            "Online stream worker started consumer=%s stream=%s group=%s postgres=%s",
            consumer_name,
            queue.stream_name,
            queue.group_name,
            store_health.get("postgres_version", "connected"),
        )
        outbox_batch_size = _positive_env("IOT_ONLINE_OUTBOX_BATCH_SIZE", args.batch_size)
        outbox_lease_seconds = _positive_env("IOT_ONLINE_OUTBOX_LEASE_SECONDS", 60)
        while not stop_event.is_set():
            try:
                outbox_report = dispatch_outbox_once(
                    store,
                    queue,
                    worker_id=consumer_name,
                    limit=outbox_batch_size,
                    lease_seconds=outbox_lease_seconds,
                )
                if outbox_report["retryable"]:
                    stop_event.wait(0.5)
                    continue
                worker.run_once(block_ms=args.poll_block_ms)
            except Exception:  # noqa: BLE001 - retain DB outbox/Redis pending rows
                LOGGER.exception("Online worker iteration failed consumer=%s", consumer_name)
                stop_event.wait(1.0)
        LOGGER.info("Online stream worker stopped consumer=%s", consumer_name)
        return 0
    finally:
        if client is not None:
            client.close()
        if store is not None:
            store.close()
