"""Integration tests requiring a real Redis service."""

from __future__ import annotations

import os
import secrets
import uuid

import pytest

redis = pytest.importorskip("redis")

from iot_sensor_integrity.security.auth import RedisReplayGuard  # noqa: E402


def test_nonce_claim_is_shared_across_independent_redis_clients() -> None:
    """Two application workers must not both accept the same signed nonce."""
    redis_url = os.environ.get("IOT_REDIS_URL")
    if not redis_url:
        pytest.skip("IOT_REDIS_URL is not configured")

    client_a = redis.Redis.from_url(redis_url, decode_responses=True)
    client_b = redis.Redis.from_url(redis_url, decode_responses=True)
    prefix = f"iot:integration-test:{uuid.uuid4().hex}:"
    guard_a = RedisReplayGuard(client_a, ttl_seconds=30, key_prefix=prefix)
    guard_b = RedisReplayGuard(client_b, ttl_seconds=30, key_prefix=prefix)
    device_id = "integration-sensor"
    nonce = secrets.token_urlsafe(24)

    try:
        assert client_a.ping()
        assert client_b.ping()
        assert guard_a.claim(device_id, nonce)
        assert not guard_b.claim(device_id, nonce)

        # Race many requests through two independent worker clients. Redis
        # SET NX must allow exactly one winner for a shared nonce.
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        workers = 16
        barrier = Barrier(workers)
        concurrent_nonce = secrets.token_urlsafe(24)

        def claim_from_worker(index: int) -> bool:
            barrier.wait(timeout=5)
            guard = guard_a if index % 2 == 0 else guard_b
            return guard.claim(device_id, concurrent_nonce)

        with ThreadPoolExecutor(max_workers=workers) as pool:
            outcomes = list(pool.map(claim_from_worker, range(workers)))

        assert sum(outcomes) == 1
    finally:
        # The key expires automatically; closing both connections models
        # independent worker clients without deleting shared Redis state.
        client_a.close()
        client_b.close()



def test_retry_release_removes_only_the_claimed_nonce_from_shared_redis() -> None:
    redis_url = os.environ.get("IOT_REDIS_URL")
    if not redis_url:
        pytest.skip("IOT_REDIS_URL is not configured")

    client = redis.Redis.from_url(redis_url, decode_responses=True)
    prefix = f"iot:retry-release-test:{uuid.uuid4().hex}:"
    guard = RedisReplayGuard(client, ttl_seconds=30, key_prefix=prefix)
    try:
        assert client.ping()
        assert guard.claim("device-a", "retry-nonce")
        assert guard.claim("device-b", "retry-nonce")
        assert guard.release("device-a", "retry-nonce")
        assert guard.claim("device-a", "retry-nonce")
        assert not guard.claim("device-b", "retry-nonce")
    finally:
        client.close()
