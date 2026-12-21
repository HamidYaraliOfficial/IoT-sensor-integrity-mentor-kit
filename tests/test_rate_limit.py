"""Unit tests for local sliding-window device rate limiting."""
from __future__ import annotations

import time

import pytest

from iot_sensor_integrity.security.rate_limit import (
    MemorySlidingWindowRateLimiter,
    RateLimitUnavailable,
)


def test_memory_limiter_allows_up_to_limit_and_returns_retry_after() -> None:
    limiter = MemorySlidingWindowRateLimiter(limit=2, window_seconds=60)

    first = limiter.check("device-a")
    second = limiter.check("device-a")
    third = limiter.check("device-a")

    assert first.allowed is True
    assert first.remaining == 1
    assert second.allowed is True
    assert second.remaining == 0
    assert third.allowed is False
    assert third.remaining == 0
    assert 1 <= third.retry_after_seconds <= 60


def test_memory_limiter_uses_independent_buckets_per_device() -> None:
    limiter = MemorySlidingWindowRateLimiter(limit=1, window_seconds=60)

    assert limiter.check("device-a").allowed
    assert limiter.check("device-b").allowed
    assert limiter.check("device-a").allowed is False


def test_memory_limiter_releases_capacity_after_window_expires() -> None:
    limiter = MemorySlidingWindowRateLimiter(limit=1, window_seconds=1)

    assert limiter.check("device-a").allowed
    time.sleep(1.05)
    decision = limiter.check("device-a")

    assert decision.allowed
    assert decision.remaining == 0


def test_memory_limiter_rejects_empty_identity() -> None:
    limiter = MemorySlidingWindowRateLimiter()

    with pytest.raises(ValueError, match="identity"):
        limiter.check(" ")


def test_memory_limiter_fails_closed_when_identity_capacity_is_exhausted() -> None:
    limiter = MemorySlidingWindowRateLimiter(
        limit=1,
        window_seconds=60,
        max_identities=1,
    )
    limiter.check("device-a")

    with pytest.raises(RateLimitUnavailable, match="capacity exceeded"):
        limiter.check("device-b")
