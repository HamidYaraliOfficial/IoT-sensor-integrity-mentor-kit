"""Real Redis 7 tests for distributed sliding-window rate limiting."""
from __future__ import annotations

import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

redis = pytest.importorskip("redis")

from iot_sensor_integrity.security.rate_limit import (  # noqa: E402
    RedisSlidingWindowRateLimiter,
)


def test_atomic_rate_limit_is_shared_across_independent_workers() -> None:
    redis_url = os.environ.get("IOT_REDIS_URL")
    if not redis_url:
        pytest.skip("IOT_REDIS_URL is not configured")

    client_a = redis.Redis.from_url(redis_url, decode_responses=True)
    client_b = redis.Redis.from_url(redis_url, decode_responses=True)
    prefix = f"iot:integration-test:rate-limit:{uuid.uuid4().hex}:"
    limiter_a = RedisSlidingWindowRateLimiter(
        client_a, limit=5, window_seconds=30, key_prefix=prefix
    )
    limiter_b = RedisSlidingWindowRateLimiter(
        client_b, limit=5, window_seconds=30, key_prefix=prefix
    )
    identity = f"rate-limit-device-{uuid.uuid4().hex}"

    try:
        assert limiter_a.health_check()
        assert limiter_b.health_check()

        workers = 16
        barrier = Barrier(workers)

        def consume(index: int) -> bool:
            barrier.wait(timeout=5)
            limiter = limiter_a if index % 2 == 0 else limiter_b
            return limiter.check(identity).allowed

        with ThreadPoolExecutor(max_workers=workers) as pool:
            outcomes = list(pool.map(consume, range(workers)))

        assert sum(outcomes) == 5
        blocked = limiter_b.check(identity)
        assert blocked.allowed is False
        assert blocked.remaining == 0
        assert 1 <= blocked.retry_after_seconds <= 30

        # A distinct device must not consume this device's budget.
        independent = limiter_a.check(f"{identity}-other")
        assert independent.allowed is True
    finally:
        client_a.close()
        client_b.close()
