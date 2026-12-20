"""Integration tests for the HMAC-authenticated HTTP ingestion API."""

from __future__ import annotations

import json
from typing import Any

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from iot_sensor_integrity.api import create_app  # noqa: E402
from iot_sensor_integrity.api.app import (  # noqa: E402
    _create_oidc_verifier,
    _environment_settings,
)
from iot_sensor_integrity.security.auth import (  # noqa: E402
    AuthSettings,
    DeviceKeyStore,
    MemoryReplayGuard,
    sign_request,
)

DEVICE_ID = "device-test-01"
KEY_ID = "key-v1"
SECRET = b"test-device-secret-at-least-32-bytes-long"


class FakeMeasurementStore:
    """Collect writes while preserving the DataFrame contract."""

    def __init__(self) -> None:
        self.batches: list[Any] = []

    def store_dataframe(self, data, *, generator_version="0.1.0", random_seed=42):
        self.batches.append(data.copy(deep=True))
        return len(data)

    def health_check(self):
        return {"status": "ok"}


@pytest.fixture
def api_client():
    store = FakeMeasurementStore()
    key_store = DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}})
    app = create_app(
        key_store=key_store,
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
    )
    with TestClient(app) as client:
        yield client, store


def make_request(
    client: TestClient,
    payload: list[dict[str, Any]],
    *,
    nonce: str = "nonce-test-001",
    timestamp: int | None = None,
):
    import time

    sent_at = int(time.time()) if timestamp is None else timestamp
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        **sign_request(
            SECRET,
            "POST",
            "/api/v1/measurements",
            DEVICE_ID,
            KEY_ID,
            body,
            timestamp=sent_at,
            nonce=nonce,
        ),
    }
    return client.post("/api/v1/measurements", content=body, headers=headers)


def valid_payload(**overrides: Any) -> list[dict[str, Any]]:
    record: dict[str, Any] = {
        "timestamp": "2026-12-20T12:00:00Z",
        "event_time": "2026-12-20T11:59:59Z",
        "sensor_id": "temperature-01",
        "sensor_type": "temperature",
        "value": 34.2,
        "unit": "degC",
        "sequence_number": 17,
        "source_record_id": "temperature-01:17",
    }
    record.update(overrides)
    return [record]


def test_signed_measurement_is_persisted_with_server_owned_identity_and_ingress_time(
    api_client,
) -> None:
    client, store = api_client

    response = make_request(client, valid_payload())

    assert response.status_code == 201
    assert response.json()["accepted_records"] == 1
    assert response.json()["device_id"] == DEVICE_ID
    assert len(store.batches) == 1
    persisted = store.batches[0].iloc[0]
    assert persisted["device_id"] == DEVICE_ID
    assert persisted["received_at"].tzinfo is not None
    assert persisted["scenario_id"] == "device-api-v1"
    assert "label" not in store.batches[0].columns
    assert "attack_type" not in store.batches[0].columns


def test_replay_of_the_same_signed_request_is_rejected(api_client) -> None:
    client, store = api_client
    payload = valid_payload()

    first = make_request(client, payload, nonce="nonce-replay")
    second = make_request(client, payload, nonce="nonce-replay")

    assert first.status_code == 201
    assert second.status_code == 401
    assert len(store.batches) == 1


def test_body_tampering_without_resigning_is_rejected(api_client) -> None:
    client, store = api_client
    payload = valid_payload()
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        **sign_request(
            SECRET,
            "POST",
            "/api/v1/measurements",
            DEVICE_ID,
            KEY_ID,
            body,
            nonce="nonce-tamper",
        ),
    }
    altered = json.dumps(valid_payload(value=88.0), separators=(",", ":")).encode("utf-8")

    response = client.post(
        "/api/v1/measurements",
        content=altered,
        headers=headers,
    )

    assert response.status_code == 401
    assert store.batches == []


def test_payload_cannot_impersonate_another_device(api_client) -> None:
    client, store = api_client

    response = make_request(
        client,
        valid_payload(device_id="device-victim"),
        nonce="nonce-spoof",
    )

    assert response.status_code == 403
    assert store.batches == []


def test_ground_truth_fields_are_rejected_from_device_payload(api_client) -> None:
    client, store = api_client

    response = make_request(
        client,
        valid_payload(label=1),
        nonce="nonce-ground-truth",
    )

    assert response.status_code == 422
    assert store.batches == []


def test_invalid_timestamp_is_rejected_before_persistence(api_client) -> None:
    client, store = api_client

    response = make_request(
        client,
        valid_payload(timestamp="not-a-timestamp"),
        nonce="nonce-invalid-time",
    )

    assert response.status_code == 422
    assert store.batches == []


def test_query_string_and_non_json_content_are_rejected(api_client) -> None:
    client, store = api_client

    query_response = client.post("/api/v1/measurements?debug=true", content=b"")
    media_response = client.post("/api/v1/measurements", content=b"[]")

    assert query_response.status_code == 400
    assert media_response.status_code == 415
    assert store.batches == []



def test_invalid_json_is_parsed_only_after_a_valid_hmac(api_client) -> None:
    client, store = api_client
    body = b"{not-json"
    import time

    headers = {
        "Content-Type": "application/json",
        **sign_request(
            SECRET,
            "POST",
            "/api/v1/measurements",
            DEVICE_ID,
            KEY_ID,
            body,
            timestamp=int(time.time()),
            nonce="nonce-invalid-json",
        ),
    }

    response = client.post("/api/v1/measurements", content=body, headers=headers)

    assert response.status_code == 400
    assert "valid UTF-8 JSON" in response.json()["detail"]
    assert store.batches == []


def test_production_mode_forbids_in_memory_replay_guard(api_client, monkeypatch) -> None:
    from iot_sensor_integrity.api import create_app
    from iot_sensor_integrity.database import SQLiteStore

    monkeypatch.setenv("IOT_ENV", "production")
    key_store = DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}})
    store = SQLiteStore(":memory:")
    with pytest.raises(RuntimeError, match="MemoryReplayGuard is forbidden"):
        create_app(
            key_store=key_store,
            replay_guard=MemoryReplayGuard(ttl_seconds=600),
            store=store,
            settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
        )


def test_oversized_signed_request_is_rejected_before_authentication(api_client) -> None:
    client, store = api_client
    body = b" " * 128
    # Construct an app with a strict limit to test streaming protection.
    from iot_sensor_integrity.api import create_app

    key_store = DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}})
    app = create_app(
        key_store=key_store,
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
        max_body_bytes=32,
    )
    with TestClient(app) as small_client:
        response = small_client.post(
            "/api/v1/measurements",
            content=body,
            headers={"Content-Type": "application/json"},
        )
    assert response.status_code == 413
    assert store.batches == []



def test_auth_environment_uses_documented_seconds_variables(monkeypatch) -> None:
    monkeypatch.setenv("IOT_AUTH_MAX_CLOCK_SKEW_SECONDS", "120")
    monkeypatch.setenv("IOT_AUTH_NONCE_TTL_SECONDS", "240")
    monkeypatch.delenv("IOT_AUTH_MAX_CLOCK_SKEW", raising=False)
    monkeypatch.delenv("IOT_AUTH_NONCE_TTL", raising=False)

    settings = _environment_settings()

    assert settings.max_clock_skew_seconds == 120
    assert settings.nonce_ttl_seconds == 240


def test_auth_environment_keeps_legacy_variable_names(monkeypatch) -> None:
    monkeypatch.delenv("IOT_AUTH_MAX_CLOCK_SKEW_SECONDS", raising=False)
    monkeypatch.delenv("IOT_AUTH_NONCE_TTL_SECONDS", raising=False)
    monkeypatch.setenv("IOT_AUTH_MAX_CLOCK_SKEW", "150")
    monkeypatch.setenv("IOT_AUTH_NONCE_TTL", "300")

    settings = _environment_settings()

    assert settings.max_clock_skew_seconds == 150
    assert settings.nonce_ttl_seconds == 300


def test_documented_auth_environment_variables_take_precedence(monkeypatch) -> None:
    monkeypatch.setenv("IOT_AUTH_MAX_CLOCK_SKEW_SECONDS", "90")
    monkeypatch.setenv("IOT_AUTH_NONCE_TTL_SECONDS", "180")
    monkeypatch.setenv("IOT_AUTH_MAX_CLOCK_SKEW", "300")
    monkeypatch.setenv("IOT_AUTH_NONCE_TTL", "600")

    settings = _environment_settings()

    assert settings.max_clock_skew_seconds == 90
    assert settings.nonce_ttl_seconds == 180


def test_invalid_auth_environment_variables_are_rejected(monkeypatch) -> None:
    monkeypatch.setenv("IOT_AUTH_MAX_CLOCK_SKEW_SECONDS", "not-an-integer")
    monkeypatch.setenv("IOT_AUTH_NONCE_TTL_SECONDS", "600")

    with pytest.raises(RuntimeError, match="MAX_CLOCK_SKEW_SECONDS"):
        _environment_settings()


def test_production_oidc_rejects_plain_http_issuer_and_jwks(monkeypatch) -> None:
    monkeypatch.setenv("IOT_ENV", "production")
    monkeypatch.setenv("IOT_OIDC_ISSUER", "http://identity.example.test/")
    monkeypatch.setenv("IOT_OIDC_AUDIENCE", "iot-api")
    monkeypatch.setenv(
        "IOT_OIDC_JWKS_URL",
        "http://identity.example.test/.well-known/jwks.json",
    )

    with pytest.raises(RuntimeError, match="must use HTTPS"):
        _create_oidc_verifier()


def test_healthz_reports_storage_and_replay_protection(api_client) -> None:
    client, _store = api_client

    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["storage"] == "ok"
    assert response.json()["replay_protection"] == "ok"


def test_healthz_fails_when_replay_protection_is_unhealthy() -> None:
    class UnhealthyReplayGuard(MemoryReplayGuard):
        def health_check(self):
            return False

    store = FakeMeasurementStore()
    app = create_app(
        key_store=DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}}),
        replay_guard=UnhealthyReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
    )
    with TestClient(app) as client:
        response = client.get("/healthz")

    assert response.status_code == 503
    assert response.json()["detail"] == "Replay protection unavailable"
