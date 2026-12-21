"""Fail-closed per-device sliding-window rate limiting.

The Redis implementation uses one Lua script so pruning, counting, admission,
and expiry are atomic across independent API workers. Device identifiers are
hashed before becoming Redis key material.
"""
from __future__ import annotations

import hashlib
import math
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass
from typing import Any, Protocol


class RateLimitUnavailable(RuntimeError):
    """Raised when a rate-limit decision cannot be made safely."""


@dataclass(frozen=True)
class RateLimitDecision:
    """Admission decision and retry information for one authenticated identity."""

    allowed: bool
    limit: int
    remaining: int
    retry_after_seconds: int = 0


class RateLimiter(Protocol):
    """Common contract for process-local and distributed rate limiters."""

    def check(self, identity: str) -> RateLimitDecision:
        """Consume one request from an identity's sliding-window budget."""

    def health_check(self) -> bool:
        """Return whether the rate-limit backend is ready."""


class MemorySlidingWindowRateLimiter:
    """Bounded, single-process sliding-window limiter for development and tests."""

    def __init__(
        self,
        limit: int = 120,
        window_seconds: int = 60,
        *,
        max_identities: int = 100_000,
    ) -> None:
        if limit <= 0 or window_seconds <= 0 or max_identities <= 0:
            raise ValueError("limit, window_seconds and max_identities must be positive")
        self.limit = int(limit)
        self.window_seconds = int(window_seconds)
        self.max_identities = int(max_identities)
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _identity_key(identity: str) -> str:
        if not isinstance(identity, str) or not identity.strip():
            raise ValueError("identity must be a non-empty string")
        return hashlib.sha256(identity.encode("utf-8")).hexdigest()

    def health_check(self) -> bool:
        return True

    def check(self, identity: str) -> RateLimitDecision:
        key = self._identity_key(identity)
        now = time.time()
        cutoff = now - self.window_seconds
        with self._lock:
            events = self._events.get(key)
            if events is None:
                if len(self._events) >= self.max_identities:
                    expired_keys = [
                        item
                        for item, timestamps in self._events.items()
                        if not timestamps or timestamps[-1] <= cutoff
                    ]
                    for item in expired_keys:
                        self._events.pop(item, None)
                    if len(self._events) >= self.max_identities:
                        raise RateLimitUnavailable(
                            "In-memory rate-limit identity capacity exceeded"
                        )
                events = deque()
                self._events[key] = events

            while events and events[0] <= cutoff:
                events.popleft()

            if len(events) >= self.limit:
                retry_after = max(
                    1,
                    math.ceil(events[0] + self.window_seconds - now),
                )
                return RateLimitDecision(
                    allowed=False,
                    limit=self.limit,
                    remaining=0,
                    retry_after_seconds=retry_after,
                )

            events.append(now)
            return RateLimitDecision(
                allowed=True,
                limit=self.limit,
                remaining=max(0, self.limit - len(events)),
            )


class RedisEvalClient(Protocol):
    """Minimal Redis interface needed for an atomic Lua-backed window."""

    def eval(self, script: str, numkeys: int, *keys_and_args: Any) -> Any:
        """Execute a Redis Lua script atomically."""

    def ping(self) -> object:
        """Check Redis connectivity."""


class RedisSlidingWindowRateLimiter:
    """Distributed sliding-window limiter backed by an atomic Redis Lua script.

    Redis server time is authoritative, preventing different API worker clocks
    from creating inconsistent windows. Each accepted request receives a
    unique sorted-set member so concurrent requests cannot overwrite one another.
    """

    _SCRIPT = """
local key = KEYS[1]
local window_ms = tonumber(ARGV[1])
local limit = tonumber(ARGV[2])
local member = ARGV[3]
local redis_time = redis.call('TIME')
local now_ms = (tonumber(redis_time[1]) * 1000)
    + math.floor(tonumber(redis_time[2]) / 1000)
local cutoff = now_ms - window_ms

redis.call('ZREMRANGEBYSCORE', key, '-inf', cutoff)
local count = redis.call('ZCARD', key)

if count >= limit then
    local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
    local retry_ms = window_ms
    if oldest[2] then
        retry_ms = math.max(1, tonumber(oldest[2]) + window_ms - now_ms)
    end
    redis.call('PEXPIRE', key, window_ms)
    return {0, count, retry_ms}
end

redis.call('ZADD', key, now_ms, member)
redis.call('PEXPIRE', key, window_ms)
return {1, count + 1, 0}
"""

    def __init__(
        self,
        client: RedisEvalClient,
        limit: int = 120,
        window_seconds: int = 60,
        *,
        key_prefix: str = "iot:device-rate-limit:",
    ) -> None:
        if limit <= 0 or window_seconds <= 0:
            raise ValueError("limit and window_seconds must be positive")
        if not key_prefix:
            raise ValueError("key_prefix cannot be empty")
        self._client = client
        self.limit = int(limit)
        self.window_seconds = int(window_seconds)
        self.key_prefix = key_prefix

    @staticmethod
    def _identity_key(identity: str) -> str:
        if not isinstance(identity, str) or not identity.strip():
            raise ValueError("identity must be a non-empty string")
        return hashlib.sha256(identity.encode("utf-8")).hexdigest()

    def health_check(self) -> bool:
        try:
            return bool(self._client.ping())
        except Exception as exc:  # noqa: BLE001 - production admission must fail closed
            raise RateLimitUnavailable("Rate-limit Redis is unavailable") from exc

    def check(self, identity: str) -> RateLimitDecision:
        digest = self._identity_key(identity)
        redis_key = f"{self.key_prefix}{digest}"
        try:
            result = self._client.eval(
                self._SCRIPT,
                1,
                redis_key,
                self.window_seconds * 1000,
                self.limit,
                uuid.uuid4().hex,
            )
            if not isinstance(result, (list, tuple)) or len(result) != 3:
                raise ValueError("Unexpected Redis rate-limit response")
            allowed, count, retry_ms = (int(value) for value in result)
        except Exception as exc:  # noqa: BLE001 - never silently disable rate limiting
            raise RateLimitUnavailable("Rate-limit Redis decision failed") from exc

        if allowed not in {0, 1} or count < 0 or retry_ms < 0:
            raise RateLimitUnavailable("Redis returned an invalid rate-limit decision")
        return RateLimitDecision(
            allowed=bool(allowed),
            limit=self.limit,
            remaining=max(0, self.limit - count),
            retry_after_seconds=(
                max(1, math.ceil(retry_ms / 1000)) if not allowed else 0
            ),
        )
