"""End-to-end test: signed device HTTP request -> Redis replay guard -> PostgreSQL."""

from __future__ import annotations

import json
import os
import time
import uuid
from datetime import datetime, timezone

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
pytest.importorskip("sqlalchemy")
pytest.importorskip("psycopg")
pytest.importorskip("redis")

import redis  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from iot_sensor_integrity.api import create_app  # noqa: E402
from iot_sensor_integrity.database import PostgresStore  # noqa: E402
from iot_sensor_integrity.security.auth import (  # noqa: E402
    AuthSettings,
    DeviceKeyStore,
    RedisReplayGuard,
    sign_request,
)
from iot_sensor_integrity.security.rate_limit import RedisSlidingWindowRateLimiter


def test_authenticated_http_ingestion_uses_real_redis_and_postgres() -> None:
    postgres_url = os.environ.get("IOT_POSTGRES_URL")
    redis_url = os.environ.get("IOT_REDIS_URL")
    if not postgres_url or not redis_url:
        pytest.skip("PostgreSQL and Redis service URLs are required")

    suffix = uuid.uuid4().hex
    device_id = f"e2e-device-{suffix}"
    sensor_id = f"e2e-sensor-{suffix}"
    key_id = "key-v1"
    secret = ("e2e-secret-" + uuid.uuid4().hex + uuid.uuid4().hex).encode("utf-8")
    store = PostgresStore(postgres_url)
    redis_client = redis.Redis.from_url(redis_url, decode_responses=True)
    store.initialize()
    redis_client.ping()

    guard = RedisReplayGuard(
        redis_client,
        ttl_seconds=600,
        key_prefix=f"iot:test:api-e2e:{suffix}:",
    )
    app = create_app(
        key_store=DeviceKeyStore({device_id: {key_id: secret.decode("utf-8")}}),
        replay_guard=guard,
        rate_limiter=RedisSlidingWindowRateLimiter(
            redis_client,
            limit=10,
            window_seconds=60,
            key_prefix=f"iot:test:api-e2e-rate:{suffix}:",
        ),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
    )
    now = datetime.now(timezone.utc).isoformat()
    payload = [
        {
            "timestamp": now,
            "event_time": now,
            "sensor_id": sensor_id,
            "sensor_type": "temperature",
            "value": 27.1,
            "unit": "degC",
            "sequence_number": 1,
            "source_record_id": f"{sensor_id}:1",
        }
    ]
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    nonce = f"one-time-{suffix}"
    headers = {
        "Content-Type": "application/json",
        **sign_request(
            secret,
            "POST",
            "/api/v1/measurements",
            device_id,
            key_id,
            body,
            timestamp=int(time.time()),
            nonce=nonce,
        ),
    }

    try:
        with TestClient(app) as client:
            accepted = client.post(
                "/api/v1/measurements",
                content=body,
                headers=headers,
            )
            replayed = client.post(
                "/api/v1/measurements",
                content=body,
                headers=headers,
            )

        assert accepted.status_code == 201, accepted.text
        assert accepted.json()["accepted_records"] == 1
        assert replayed.status_code == 401, replayed.text
        assert store.measurement_count(sensor_id) == 1
    finally:
        redis_client.close()
        store.close()
