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
from dataclasses import dataclass
from typing import Callable, Mapping


class AuthenticationError(ValueError):
    """Raised when a device request fails authentication or replay checks."""


@dataclass(frozen=True)
class AuthSettings:
    """Time and nonce policy for an authenticated request."""

    max_clock_skew_seconds: int = 300
    nonce_ttl_seconds: int = 600


class DeviceKeyStore:
    """Minimal key provider for local training and single-process examples.

    Production deployments should replace environment-backed storage with a
    KMS, HSM, or a dedicated secret manager. Secret values must never be logged.
    """

    def __init__(self, keys: Mapping[str, Mapping[str, str]]) -> None:
        self._keys = {
            str(device_id): {str(key_id): str(secret) for key_id, secret in entries.items()}
            for device_id, entries in keys.items()
        }

    @classmethod
    def from_environment(
        cls, variable: str = "IOT_DEVICE_KEYS_JSON"
    ) -> "DeviceKeyStore":
        raw = os.getenv(variable)
        if not raw:
            raise AuthenticationError(f"Required environment variable {variable} is not set")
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

    def get(self, device_id: str, key_id: str) -> bytes:
        """Return the matching secret or fail closed."""
        try:
            secret = self._keys[device_id][key_id]
        except KeyError as exc:
            raise AuthenticationError("Unknown device or key identifier") from exc
        encoded = secret.encode("utf-8")
        if len(encoded) < 32:
            raise AuthenticationError("Configured device secret is shorter than 32 bytes")
        return encoded


class MemoryReplayGuard:
    """Single-process nonce cache for demos and tests.

    This is not a distributed replay defense. Multi-worker deployments need
    an atomic shared store (for example Redis SET NX with an expiry).
    """

    def __init__(self, ttl_seconds: int = 600) -> None:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        self.ttl_seconds = ttl_seconds
        self._seen: dict[tuple[str, str], float] = {}
        self._lock = threading.Lock()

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
            expired = [item for item, expiry in self._seen.items() if expiry <= current]
            for item in expired:
                del self._seen[item]
            if key in self._seen:
                return False
            self._seen[key] = current + ttl
            return True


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
    replay_guard: MemoryReplayGuard,
    *,
    settings: AuthSettings | None = None,
    now: float | None = None,
) -> str:
    """Verify signature, clock window, and nonce; return authenticated device ID.

    Header names are case-insensitive. A nonce is claimed only after a valid
    signature and timestamp have been established. The policy's nonce TTL is
    passed to the replay guard for this request.
    """
    policy = settings or AuthSettings(nonce_ttl_seconds=replay_guard.ttl_seconds)
    if policy.max_clock_skew_seconds < 0 or policy.nonce_ttl_seconds <= 0:
        raise AuthenticationError("Clock-skew and nonce TTL settings must be positive")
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

    secret = key_lookup(device_id, key_id)
    message = canonical_request(
        method, path, device_id, key_id, sent_at, nonce, body
    )
    expected = hmac.new(secret, message, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, values["x-signature"].lower()):
        raise AuthenticationError("Invalid request signature")

    if not replay_guard.claim(
        device_id, nonce, now=current, ttl_seconds=policy.nonce_ttl_seconds
    ):
        raise AuthenticationError("Replay detected: nonce was already used")
    return device_id
