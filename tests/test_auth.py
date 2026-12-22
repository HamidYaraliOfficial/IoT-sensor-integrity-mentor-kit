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



class _FakeRedis:
    """Small deterministic Redis SET NX EX test double."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.expiries: dict[str, int] = {}

    def set(self, name: str, value: str, *, nx: bool = False, ex: int | None = None):
        if nx and name in self.values:
            return None
        self.values[name] = value
        self.expiries[name] = int(ex or 0)
        return True

    def ping(self):
        return True

    def delete(self, name: str) -> int:
        existed = name in self.values
        self.values.pop(name, None)
        self.expiries.pop(name, None)
        return int(existed)


def test_auth_settings_require_nonce_ttl_to_cover_timestamp_window() -> None:
    with pytest.raises(ValueError, match="twice"):
        AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=599)


def test_memory_replay_guard_is_bounded_and_fails_closed_at_capacity() -> None:
    guard = MemoryReplayGuard(ttl_seconds=10, max_entries=1)
    assert guard.claim("device-01", "first", now=100)
    with pytest.raises(AuthenticationError, match="capacity"):
        guard.claim("device-01", "second", now=100)
    assert guard.claim("device-01", "second", now=111)


def test_redis_replay_guard_claim_is_atomic_and_does_not_expose_raw_nonce() -> None:
    from iot_sensor_integrity.security.auth import RedisReplayGuard

    client = _FakeRedis()
    guard = RedisReplayGuard(client, ttl_seconds=600)
    assert guard.claim("sensor-01", "sensitive-nonce")
    assert not guard.claim("sensor-01", "sensitive-nonce")
    redis_key = next(iter(client.values))
    assert "sensor-01" not in redis_key
    assert "sensitive-nonce" not in redis_key
    assert client.expiries[redis_key] == 600


def test_redis_replay_guard_fails_closed_when_store_is_unavailable() -> None:
    from iot_sensor_integrity.security.auth import RedisReplayGuard

    class BrokenRedis:
        def set(self, name: str, value: str, *, nx: bool = False, ex: int | None = None):
            raise ConnectionError("internal connection details")

    guard = RedisReplayGuard(BrokenRedis(), ttl_seconds=600)
    with pytest.raises(AuthenticationError, match="unavailable"):
        guard.claim("sensor-01", "nonce")



def test_verify_request_accepts_redis_replay_guard_and_rejects_reuse() -> None:
    from iot_sensor_integrity.security.auth import RedisReplayGuard

    now = 1_700_000_000
    body = b'{"sensor_id":"sensor-01","value":22.4}'
    headers = sign_request(
        SECRET,
        "POST",
        "/api/v1/measurements",
        "sensor-01",
        "key-v1",
        body,
        timestamp=now,
        nonce="redis-verify-once",
    )
    guard = RedisReplayGuard(_FakeRedis(), ttl_seconds=600)
    policy = AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600)

    device_id = verify_request(
        headers,
        "POST",
        "/api/v1/measurements",
        body,
        _key_lookup,
        guard,
        settings=policy,
        now=now,
    )
    assert device_id == "sensor-01"

    with pytest.raises(AuthenticationError, match="Replay"):
        verify_request(
            headers,
            "POST",
            "/api/v1/measurements",
            body,
            _key_lookup,
            guard,
            settings=policy,
            now=now + 1,
        )



def test_device_key_store_reads_json_from_a_secret_file(tmp_path, monkeypatch) -> None:
    import json

    from iot_sensor_integrity.security.auth import DeviceKeyStore

    secret = "device-secret-with-at-least-32-bytes"
    secret_file = tmp_path / "device-keys.json"
    secret_file.write_text(
        json.dumps({"sensor-01": {"key-v1": secret}}),
        encoding="utf-8",
    )
    monkeypatch.delenv("IOT_DEVICE_KEYS_JSON", raising=False)
    monkeypatch.setenv("IOT_DEVICE_KEYS_JSON_FILE", str(secret_file))

    store = DeviceKeyStore.from_environment()

    assert store.get("sensor-01", "key-v1") == secret.encode("utf-8")


def test_device_key_store_rejects_ambiguous_environment_and_file_sources(
    tmp_path, monkeypatch
) -> None:
    from iot_sensor_integrity.security.auth import DeviceKeyStore

    secret_file = tmp_path / "device-keys.json"
    secret_file.write_text("{}", encoding="utf-8")
    monkeypatch.setenv(
        "IOT_DEVICE_KEYS_JSON",
        '{"sensor-01":{"key-v1":"device-secret-with-at-least-32-bytes"}}',
    )
    monkeypatch.setenv("IOT_DEVICE_KEYS_JSON_FILE", str(secret_file))

    with pytest.raises(AuthenticationError, match="either"):
        DeviceKeyStore.from_environment()


def test_device_key_store_fails_closed_for_an_unreadable_secret_file(monkeypatch) -> None:
    from iot_sensor_integrity.security.auth import DeviceKeyStore

    monkeypatch.delenv("IOT_DEVICE_KEYS_JSON", raising=False)
    monkeypatch.setenv("IOT_DEVICE_KEYS_JSON_FILE", "/path/that/does/not/exist")

    with pytest.raises(AuthenticationError, match="Unable to read"):
        DeviceKeyStore.from_environment()


def test_memory_replay_guard_health_check_is_ready() -> None:
    assert MemoryReplayGuard().health_check() is True


def test_redis_replay_guard_health_check_uses_ping_and_fails_closed() -> None:
    from iot_sensor_integrity.security.auth import RedisReplayGuard

    assert RedisReplayGuard(_FakeRedis()).health_check() is True

    class UnavailableRedis(_FakeRedis):
        def ping(self):
            raise ConnectionError("private connection detail")

    with pytest.raises(AuthenticationError, match="unavailable"):
        RedisReplayGuard(UnavailableRedis()).health_check()


def test_device_key_store_rotates_and_revokes_keys_after_atomic_reload(
    tmp_path, monkeypatch
) -> None:
    import json

    from iot_sensor_integrity.security.auth import DeviceKeyStore

    secret_file = tmp_path / "device-keys.json"
    old_secret = "device-secret-version-one-at-least-32-bytes"
    new_secret = "device-secret-version-two-at-least-32-bytes"
    monkeypatch.delenv("IOT_DEVICE_KEYS_JSON", raising=False)
    monkeypatch.setenv("IOT_DEVICE_KEYS_JSON_FILE", str(secret_file))

    secret_file.write_text(
        json.dumps({"sensor-01": {"key-v1": old_secret}}),
        encoding="utf-8",
    )
    store = DeviceKeyStore.from_environment()
    assert store.get("sensor-01", "key-v1") == old_secret.encode("utf-8")

    # Stage a rolling rotation: both key IDs are accepted during device rollout.
    secret_file.write_text(
        json.dumps(
            {"sensor-01": {"key-v1": old_secret, "key-v2": new_secret}}
        ),
        encoding="utf-8",
    )
    store.reload_from_environment()
    assert store.get("sensor-01", "key-v1") == old_secret.encode("utf-8")
    assert store.get("sensor-01", "key-v2") == new_secret.encode("utf-8")

    # Revoke the old key by removing it from the source and refreshing the store.
    secret_file.write_text(
        json.dumps({"sensor-01": {"key-v2": new_secret}}),
        encoding="utf-8",
    )
    store.reload_from_environment()
    assert store.get("sensor-01", "key-v2") == new_secret.encode("utf-8")
    with pytest.raises(AuthenticationError, match="Unknown device or key"):
        store.get("sensor-01", "key-v1")


def test_device_key_store_keeps_active_keys_when_rotation_source_is_invalid(
    tmp_path, monkeypatch
) -> None:
    import json

    from iot_sensor_integrity.security.auth import DeviceKeyStore

    secret_file = tmp_path / "device-keys.json"
    active_secret = "device-secret-active-version-at-least-32-bytes"
    secret_file.write_text(
        json.dumps({"sensor-01": {"key-v1": active_secret}}),
        encoding="utf-8",
    )
    monkeypatch.delenv("IOT_DEVICE_KEYS_JSON", raising=False)
    monkeypatch.setenv("IOT_DEVICE_KEYS_JSON_FILE", str(secret_file))

    store = DeviceKeyStore.from_environment()
    secret_file.write_text(
        json.dumps({"sensor-01": {"key-v2": "too-short"}}),
        encoding="utf-8",
    )

    with pytest.raises(AuthenticationError, match="at least 32 bytes"):
        store.reload_from_environment()

    # Reload is all-or-nothing: a failed candidate never clears live credentials.
    assert store.get("sensor-01", "key-v1") == active_secret.encode("utf-8")
    with pytest.raises(AuthenticationError, match="Unknown device or key"):
        store.get("sensor-01", "key-v2")



def test_memory_replay_guard_can_release_a_nonce_for_a_retryable_online_delivery():
    guard = MemoryReplayGuard(ttl_seconds=600)
    assert guard.claim("device-01", "retryable-nonce", now=100)
    assert guard.release("device-01", "retryable-nonce") is True
    assert guard.claim("device-01", "retryable-nonce", now=101) is True
    assert guard.release("device-01", "missing-nonce") is False


def test_redis_replay_guard_can_release_a_claimed_nonce_key():
    from iot_sensor_integrity.security.auth import RedisReplayGuard

    client = _FakeRedis()
    guard = RedisReplayGuard(client, ttl_seconds=600)
    assert guard.claim("device-01", "retryable-nonce")
    assert guard.release("device-01", "retryable-nonce") is True
    assert guard.claim("device-01", "retryable-nonce") is True
    assert guard.release("device-01", "not-claimed") is False
    assert len(client.values) == 1
