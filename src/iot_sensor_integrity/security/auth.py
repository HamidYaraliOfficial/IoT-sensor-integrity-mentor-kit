"""HMAC-based device request authentication.

This module authenticates a device request and protects its body against
in-transit modification. It does not prove that a sensor measurement is
physically correct, and it does not issue user access tokens.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path
from dataclasses import dataclass
from typing import Callable, Mapping, Protocol


class AuthenticationError(ValueError):
    """Raised when a device request fails authentication or replay checks."""


@dataclass(frozen=True)
class AuthSettings:
    """Time and nonce policy for an authenticated request."""

    max_clock_skew_seconds: int = 300
    nonce_ttl_seconds: int = 600

    def __post_init__(self) -> None:
        """Reject replay windows that outlive the nonce cache."""
        if self.max_clock_skew_seconds < 0:
            raise ValueError("max_clock_skew_seconds cannot be negative")
        if self.nonce_ttl_seconds <= 0:
            raise ValueError("nonce_ttl_seconds must be positive")
        # A timestamp may be accepted across a 2*skew-wide interval.
        if self.nonce_ttl_seconds < 2 * self.max_clock_skew_seconds:
            raise ValueError(
                "nonce_ttl_seconds must be at least twice max_clock_skew_seconds"
            )


class DeviceKeyStore:
    """Minimal key provider for local training and single-process examples.

    Production deployments should replace environment-backed storage with a
    KMS, HSM, or a dedicated secret manager. Secret values must never be logged.
    """

    def __init__(self, keys: Mapping[str, Mapping[str, str]]) -> None:
        self._lock = threading.RLock()
        self._keys = {
            str(device_id): {str(key_id): str(secret) for key_id, secret in entries.items()}
            for device_id, entries in keys.items()
        }

    @classmethod
    def from_environment(
        cls, variable: str = "IOT_DEVICE_KEYS_JSON"
    ) -> "DeviceKeyStore":
        file_variable = f"{variable}_FILE"
        raw = os.getenv(variable)
        secret_file = os.getenv(file_variable)
        if raw and secret_file:
            raise AuthenticationError(
                f"Configure either {variable} or {file_variable}, not both"
            )
        if secret_file:
            try:
                raw = Path(secret_file).read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                raise AuthenticationError(
                    f"Unable to read device key configuration from {file_variable}"
                ) from exc
        if not raw:
            raise AuthenticationError(
                f"Required environment variable {variable} or {file_variable} is not set"
            )
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise AuthenticationError(f"{variable} must contain valid JSON") from exc
        if not isinstance(payload, dict):
            raise AuthenticationError("Device key configuration must be a JSON object")
        for device_id, versions in payload.items():
            if not isinstance(versions, dict):
                raise AuthenticationError(f"Key versions for device {device_id!r} must be an object")
            for key_id, secret in versions.items():
                if not isinstance(secret, str) or len(secret.encode("utf-8")) < 32:
                    raise AuthenticationError(
                        f"Secret for {device_id!r}/{key_id!r} must contain at least 32 bytes"
                    )
        return cls(payload)

    def reload_from_environment(
        self, variable: str = "IOT_DEVICE_KEYS_JSON"
    ) -> None:
        """Atomically replace all device keys from the configured secret source.

        The candidate configuration is fully read and validated before the
        active mapping is swapped. If loading fails, the current keys remain
        untouched. Call this explicitly after an atomic secret-file update;
        every API worker must be refreshed independently. No admin HTTP route
        or background file watcher is created by this method.
        """
        replacement = type(self).from_environment(variable)
        with self._lock:
            self._keys = replacement._keys

    def get(self, device_id: str, key_id: str) -> bytes:
        """Return the matching secret or fail closed."""
        with self._lock:
            try:
                secret = self._keys[device_id][key_id]
            except KeyError as exc:
                raise AuthenticationError("Unknown device or key identifier") from exc
        encoded = secret.encode("utf-8")
        if len(encoded) < 32:
            raise AuthenticationError("Configured device secret is shorter than 32 bytes")
        return encoded


class ReplayGuard(Protocol):
    """Common contract for single-process and distributed nonce stores."""

    ttl_seconds: int

    def health_check(self) -> bool:
        """Return whether the replay store is ready to accept nonce claims."""

    def claim(
        self,
        device_id: str,
        nonce: str,
        now: float | None = None,
        *,
        ttl_seconds: int | None = None,
    ) -> bool:
        """Atomically claim a nonce and reject duplicates."""

    def release(self, device_id: str, nonce: str) -> bool:
        """Release a verified nonce for a retryable failure before data persistence."""


class MemoryReplayGuard:
    """Bounded, single-process nonce cache for demos and tests.

    This is not a distributed replay defense. Multi-worker deployments must
    use RedisReplayGuard or another shared atomic store.
    """

    def __init__(self, ttl_seconds: int = 600, max_entries: int = 100_000) -> None:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        if max_entries <= 0:
            raise ValueError("max_entries must be positive")
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self._seen: dict[tuple[str, str], float] = {}
        self._lock = threading.Lock()

    def health_check(self) -> bool:
        """The in-memory replay cache is available while this object is alive."""
        return True

    def claim(
        self,
        device_id: str,
        nonce: str,
        now: float | None = None,
        *,
        ttl_seconds: int | None = None,
    ) -> bool:
        """Atomically claim a nonce; return False when it was already used."""
        current = time.time() if now is None else float(now)
        ttl = self.ttl_seconds if ttl_seconds is None else int(ttl_seconds)
        if ttl <= 0:
            raise ValueError("ttl_seconds must be positive")
        key = (device_id, nonce)
        with self._lock:
            expiry = self._seen.get(key)
            if expiry is not None and expiry > current:
                return False
            if expiry is not None:
                del self._seen[key]
            # Prune only at capacity instead of scanning the cache per request.
            if len(self._seen) >= self.max_entries:
                expired = [
                    item for item, item_expiry in self._seen.items()
                    if item_expiry <= current
                ]
                for item in expired:
                    del self._seen[item]
                if len(self._seen) >= self.max_entries:
                    raise AuthenticationError(
                        "Replay cache capacity exceeded; request rejected"
                    )
            self._seen[key] = current + ttl
            return True

    def release(self, device_id: str, nonce: str) -> bool:
        """Release a nonce after an online event was rejected before measurement storage."""
        key = (device_id, nonce)
        with self._lock:
            return self._seen.pop(key, None) is not None


class RedisStringSetClient(Protocol):
    """Minimal synchronous Redis interface used by the replay adapter."""

    def set(
        self,
        name: str,
        value: str,
        *,
        nx: bool = False,
        ex: int | None = None,
    ) -> object | None:
        """Set a key when absent and apply its expiry."""

    def ping(self) -> object:
        """Check that the Redis connection is responsive."""

    def delete(self, name: str) -> int:
        """Delete a previously claimed nonce key."""


class RedisReplayGuard:
    """Distributed nonce guard using an atomic Redis SET NX EX operation.

    Pass an initialized redis.Redis client. The optional redis package is not
    imported by this module. The Redis key contains a digest, not a raw nonce.
    """

    def __init__(
        self,
        client: RedisStringSetClient,
        ttl_seconds: int = 600,
        key_prefix: str = "iot:device-auth:nonce:",
    ) -> None:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        if not key_prefix:
            raise ValueError("key_prefix cannot be empty")
        self._client = client
        self.ttl_seconds = ttl_seconds
        self.key_prefix = key_prefix

    def health_check(self) -> bool:
        """Verify connectivity to the shared replay store without mutating state."""
        ping = getattr(self._client, "ping", None)
        if not callable(ping):
            raise AuthenticationError("Replay store health check is unavailable")
        try:
            if not ping():
                raise AuthenticationError("Replay store health check failed")
        except AuthenticationError:
            raise
        except Exception as exc:  # noqa: BLE001 - readiness must fail closed
            raise AuthenticationError("Replay store is unavailable") from exc
        return True

    def claim(
        self,
        device_id: str,
        nonce: str,
        now: float | None = None,
        *,
        ttl_seconds: int | None = None,
    ) -> bool:
        """Atomically claim a nonce across workers; fail closed on store errors."""
        del now  # Redis TTL is authoritative.
        ttl = self.ttl_seconds if ttl_seconds is None else int(ttl_seconds)
        if ttl <= 0:
            raise ValueError("ttl_seconds must be positive")
        if not device_id or not nonce:
            raise ValueError("device_id and nonce are required")
        digest = hashlib.sha256(
            (device_id + chr(0) + nonce).encode("utf-8")
        ).hexdigest()
        key = f"{self.key_prefix}{digest}"
        try:
            created = self._client.set(key, "1", nx=True, ex=ttl)
        except Exception as exc:  # noqa: BLE001 - security boundary fails closed
            raise AuthenticationError(
                "Replay store is unavailable; request rejected"
            ) from exc
        return bool(created)

    def release(self, device_id: str, nonce: str) -> bool:
        """Release a nonce for a verified online-stream request that needs retry."""
        if not device_id or not nonce:
            raise ValueError("device_id and nonce are required")
        digest = hashlib.sha256(
            (device_id + chr(0) + nonce).encode("utf-8")
        ).hexdigest()
        key = f"{self.key_prefix}{digest}"
        delete = getattr(self._client, "delete", None)
        if not callable(delete):
            raise AuthenticationError("Replay store does not support safe retry release")
        try:
            return bool(delete(key))
        except Exception as exc:  # noqa: BLE001 - security boundary fails closed
            raise AuthenticationError("Replay store is unavailable during retry release") from exc


def _body_digest(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def canonical_request(
    method: str,
    path: str,
    device_id: str,
    key_id: str,
    timestamp: int,
    nonce: str,
    body: bytes,
) -> bytes:
    """Build the exact byte sequence both signer and verifier must use."""
    fields = [
        method.upper().strip(),
        path,
        device_id,
        key_id,
        str(int(timestamp)),
        nonce,
        _body_digest(body),
    ]
    if any("\n" in field or "\r" in field for field in fields):
        raise ValueError("Canonical request fields cannot contain line breaks")
    return "\n".join(fields).encode("utf-8")


def sign_request(
    secret: bytes,
    method: str,
    path: str,
    device_id: str,
    key_id: str,
    body: bytes,
    *,
    timestamp: int | None = None,
    nonce: str | None = None,
) -> dict[str, str]:
    """Create authentication headers for one request."""
    if len(secret) < 32:
        raise ValueError("HMAC secret must contain at least 32 bytes")
    sent_at = int(time.time()) if timestamp is None else int(timestamp)
    request_nonce = secrets.token_urlsafe(24) if nonce is None else nonce
    if not request_nonce or len(request_nonce) > 256:
        raise ValueError("nonce must contain between 1 and 256 characters")
    message = canonical_request(
        method, path, device_id, key_id, sent_at, request_nonce, body
    )
    signature = hmac.new(secret, message, hashlib.sha256).hexdigest()
    return {
        "X-Device-ID": device_id,
        "X-Key-ID": key_id,
        "X-Timestamp": str(sent_at),
        "X-Nonce": request_nonce,
        "X-Signature": signature,
    }


def verify_request(
    headers: Mapping[str, str],
    method: str,
    path: str,
    body: bytes,
    key_lookup: Callable[[str, str], bytes],
    replay_guard: ReplayGuard,
    *,
    settings: AuthSettings | None = None,
    now: float | None = None,
) -> str:
    """Verify signature, clock window, and nonce; return authenticated device ID.

    Header names are case-insensitive. A nonce is claimed only after a valid
    signature and timestamp have been established. The policy's nonce TTL is
    passed to the replay guard for this request.
    """
    try:
        policy = settings or AuthSettings(
            nonce_ttl_seconds=replay_guard.ttl_seconds
        )
    except (TypeError, ValueError) as exc:
        raise AuthenticationError("Invalid authentication timing policy") from exc
    if (
        policy.max_clock_skew_seconds < 0
        or policy.nonce_ttl_seconds <= 0
        or policy.nonce_ttl_seconds < 2 * policy.max_clock_skew_seconds
    ):
        raise AuthenticationError(
            "Nonce TTL must cover the complete timestamp acceptance window"
        )
    values = {str(key).lower(): str(value).strip() for key, value in headers.items()}
    required = (
        "x-device-id",
        "x-key-id",
        "x-timestamp",
        "x-nonce",
        "x-signature",
    )
    if any(name not in values or not values[name] for name in required):
        raise AuthenticationError("Missing one or more required authentication headers")

    device_id = values["x-device-id"]
    key_id = values["x-key-id"]
    nonce = values["x-nonce"]
    if len(nonce) > 256 or "\n" in nonce or "\r" in nonce:
        raise AuthenticationError("X-Nonce has an invalid format")
    try:
        sent_at = int(values["x-timestamp"])
    except ValueError as exc:
        raise AuthenticationError("X-Timestamp must be a Unix timestamp") from exc

    current = time.time() if now is None else float(now)
    if abs(current - sent_at) > policy.max_clock_skew_seconds:
        raise AuthenticationError("Request timestamp is outside the allowed clock-skew window")

    try:
        secret = key_lookup(device_id, key_id)
    except AuthenticationError:
        raise
    except Exception as exc:  # noqa: BLE001 - hide key-provider internals
        raise AuthenticationError("Unable to resolve device key") from exc

    try:
        message = canonical_request(
            method, path, device_id, key_id, sent_at, nonce, body
        )
    except (TypeError, ValueError) as exc:
        raise AuthenticationError("Invalid canonical request fields") from exc
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise AuthenticationError("Configured device secret is invalid")
    expected = hmac.new(secret, message, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, values["x-signature"].lower()):
        raise AuthenticationError("Invalid request signature")

    if not replay_guard.claim(
        device_id, nonce, now=current, ttl_seconds=policy.nonce_ttl_seconds
    ):
        raise AuthenticationError("Replay detected: nonce was already used")
    return device_id
