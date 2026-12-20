from __future__ import annotations

import pytest

from iot_sensor_integrity.security.auth import (
    AuthenticationError,
    MemoryReplayGuard,
    sign_request,
    verify_request,
)


SECRET = b"0123456789abcdef0123456789abcdef"


def test_valid_request_is_accepted_once() -> None:
    body = b'{"sensor_id":"sensor-01","value":21.5}'
    headers = sign_request(
        SECRET, "post", "/api/v1/measurements",
        "sensor-01", "key-v1", body,
        timestamp=1_700_000_000, nonce="nonce-unique-001",
    )
    guard = MemoryReplayGuard(ttl_seconds=600)
    key_lookup = lambda device_id, key_id: SECRET

    device_id = verify_request(
        headers, "POST", "/api/v1/measurements", body,
        key_lookup, guard, now=1_700_000_000,
    )
    assert device_id == "sensor-01"


def test_replayed_nonce_is_rejected() -> None:
    body = b'{"value":12.3}'
    headers = sign_request(
        SECRET, "POST", "/measurements", "device-01", "key-1",
        body, timestamp=1_700_000_000, nonce="repeat-me",
    )
    guard = MemoryReplayGuard()
    lookup = lambda device_id, key_id: SECRET

    verify_request(
        headers, "POST", "/measurements", body, lookup, guard,
        now=1_700_000_000,
    )
    with pytest.raises(AuthenticationError, match="Replay"):
        verify_request(
            headers, "POST", "/measurements", body, lookup, guard,
            now=1_700_000_001,
        )


def test_tampered_body_is_rejected() -> None:
    signed_body = b'{"value":12.3}'
    headers = sign_request(
        SECRET, "POST", "/measurements", "device-01", "key-1",
        signed_body, timestamp=1_700_000_000, nonce="nonce-2",
    )
    with pytest.raises(AuthenticationError, match="signature"):
        verify_request(
            headers, "POST", "/measurements", b'{"value":999}',
            lambda _device, _key: SECRET, MemoryReplayGuard(),
            now=1_700_000_000,
        )


def test_timestamp_outside_window_is_rejected() -> None:
    body = b"{}"
    headers = sign_request(
        SECRET, "POST", "/", "device-01", "key-1",
        body, timestamp=1_700_000_000, nonce="nonce-3",
    )
    with pytest.raises(AuthenticationError, match="timestamp"):
        verify_request(
            headers, "POST", "/", body,
            lambda _device, _key: SECRET, MemoryReplayGuard(),
            now=1_700_001_000,
        )
