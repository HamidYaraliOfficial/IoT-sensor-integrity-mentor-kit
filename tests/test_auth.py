from __future__ import annotations

import pytest

from iot_sensor_integrity.security.auth import (
    AuthenticationError,
    AuthSettings,
    MemoryReplayGuard,
    sign_request,
    verify_request,
)


SECRET = b"0123456789abcdef0123456789abcdef"


def _key_lookup(device_id: str, key_id: str) -> bytes:
    assert device_id in {"sensor-01", "device-01"}
    assert key_id in {"key-v1", "key-1"}
    return SECRET


def test_valid_request_is_accepted_once() -> None:
    body = b'{"sensor_id":"sensor-01","value":21.5}'
    headers = sign_request(
        SECRET, "post", "/api/v1/measurements",
        "sensor-01", "key-v1", body,
        timestamp=1_700_000_000, nonce="nonce-unique-001",
    )
    guard = MemoryReplayGuard(ttl_seconds=600)
    device_id = verify_request(
        headers, "POST", "/api/v1/measurements", body,
        _key_lookup, guard, now=1_700_000_000,
    )
    assert device_id == "sensor-01"


def test_replayed_nonce_is_rejected() -> None:
    body = b'{"value":12.3}'
    headers = sign_request(
        SECRET, "POST", "/measurements", "device-01", "key-1",
        body, timestamp=1_700_000_000, nonce="repeat-me",
    )
    guard = MemoryReplayGuard()
    verify_request(
        headers, "POST", "/measurements", body, _key_lookup, guard,
        now=1_700_000_000,
    )
    with pytest.raises(AuthenticationError, match="Replay"):
        verify_request(
            headers, "POST", "/measurements", body, _key_lookup, guard,
            now=1_700_000_001,
        )


def test_auth_settings_control_nonce_ttl() -> None:
    body = b"{}"
    now = 1_700_000_000
    nonce = "policy-ttl-nonce"
    headers = sign_request(
        SECRET, "POST", "/measurements", "device-01", "key-1",
        body, timestamp=now, nonce=nonce,
    )
    guard = MemoryReplayGuard(ttl_seconds=10)
    policy = AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=900)
    verify_request(
        headers, "POST", "/measurements", body, _key_lookup, guard,
        settings=policy, now=now,
    )
    assert guard._seen[("device-01", nonce)] == now + 900


def test_tampered_body_is_rejected() -> None:
    signed_body = b'{"value":12.3}'
    headers = sign_request(
        SECRET, "POST", "/measurements", "device-01", "key-1",
        signed_body, timestamp=1_700_000_000, nonce="nonce-2",
    )
    with pytest.raises(AuthenticationError, match="signature"):
        verify_request(
            headers, "POST", "/measurements", b'{"value":999}',
            _key_lookup, MemoryReplayGuard(), now=1_700_000_000,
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
            _key_lookup, MemoryReplayGuard(), now=1_700_001_000,
        )
