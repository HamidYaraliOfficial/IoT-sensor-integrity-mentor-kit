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
from iot_sensor_integrity.security.rate_limit import (
    MemorySlidingWindowRateLimiter,
    RateLimitUnavailable,
)

DEVICE_ID = "device-test-01"
KEY_ID = "key-v1"
SECRET = b"test-device-secret-at-least-32-bytes-long"


class FakeMeasurementStore:
    """Collect writes while preserving the DataFrame contract."""

    def __init__(self, *, fail_audit: bool = False) -> None:
        self.batches: list[Any] = []
        self.audit_events: list[Any] = []
        self.outbox_events: list[dict[str, Any]] = []
        self.fail_audit = fail_audit

    def store_dataframe(
        self,
        data,
        *,
        generator_version="0.1.0",
        random_seed=42,
        security_event=None,
        outbox_events=None,
    ):
        if security_event is not None:
            if self.fail_audit:
                raise RuntimeError("private audit persistence failure")
            self.audit_events.append(security_event)
        self.batches.append(data.copy(deep=True))
        self.outbox_events.extend(outbox_events or [])
        return len(data)

    def record_security_event(self, event):
        if self.fail_audit:
            raise RuntimeError("private audit persistence failure")
        self.audit_events.append(event)
        return len(self.audit_events)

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
    assert len(store.audit_events) == 1
    audit = store.audit_events[0]
    assert audit.event_type == "security.ingestion"
    assert audit.actor_device_id == DEVICE_ID
    assert audit.records_received == 1
    assert audit.records_accepted == 1
    assert audit.request_id == response.headers["x-request-id"]
    assert audit.request_id == response.json()["request_id"]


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


def test_authenticated_device_rate_limit_returns_429_and_writes_audit() -> None:
    store = FakeMeasurementStore()
    limiter = MemorySlidingWindowRateLimiter(limit=1, window_seconds=60)
    app = create_app(
        key_store=DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}}),
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
        rate_limiter=limiter,
    )
    with TestClient(app) as client:
        accepted = make_request(client, valid_payload(), nonce="rate-limit-accepted")
        limited = make_request(client, valid_payload(sequence_number=18), nonce="rate-limit-denied")

    assert accepted.status_code == 201
    assert accepted.headers["x-ratelimit-limit"] == "1"
    assert accepted.headers["x-ratelimit-remaining"] == "0"
    assert limited.status_code == 429
    assert int(limited.headers["retry-after"]) >= 1
    assert limited.headers["x-ratelimit-remaining"] == "0"
    assert len(store.batches) == 1
    rejection = store.audit_events[-1]
    assert rejection.actor_device_id == DEVICE_ID
    assert rejection.reason == "measurement_request_rejected"
    assert rejection.http_status == 429


def test_rate_limit_backend_failure_fails_closed_after_device_authentication() -> None:
    class UnavailableRateLimiter:
        def check(self, identity: str):
            raise RateLimitUnavailable("private backend error")

        def health_check(self):
            raise RateLimitUnavailable("private backend error")

    store = FakeMeasurementStore()
    app = create_app(
        key_store=DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}}),
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
        rate_limiter=UnavailableRateLimiter(),
    )
    with TestClient(app) as client:
        response = make_request(client, valid_payload(), nonce="rate-limit-backend-down")

    assert response.status_code == 503
    assert store.batches == []
    event = store.audit_events[-1]
    assert event.actor_device_id == DEVICE_ID
    assert event.reason == "measurement_request_error"
    assert event.http_status == 503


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



def test_rejected_device_request_is_audited_without_trusting_unverified_device_id(
    api_client,
) -> None:
    client, store = api_client

    response = client.post(
        "/api/v1/measurements",
        content=b"[]",
        headers={
            "Content-Type": "application/json",
            "X-Device-ID": "forged-device",
        },
    )

    assert response.status_code == 401
    assert response.headers["x-request-id"]
    event = store.audit_events[-1]
    assert event.outcome == "denied"
    assert event.reason == "measurement_request_rejected"
    assert event.actor_device_id is None
    assert event.request_id == response.headers["x-request-id"]
    assert "forged-device" not in event.to_message()


def test_authenticated_but_invalid_payload_audit_uses_verified_device_identity(
    api_client,
) -> None:
    client, store = api_client

    response = make_request(client, valid_payload(label=1), nonce="audit-ground-truth")

    assert response.status_code == 422
    event = store.audit_events[-1]
    assert event.actor_device_id == DEVICE_ID
    assert event.reason == "measurement_request_rejected"
    assert event.http_status == 422
    assert event.records_received == 1
    assert event.records_accepted is None


def test_success_is_not_acknowledged_when_atomic_audit_write_fails() -> None:
    store = FakeMeasurementStore(fail_audit=True)
    app = create_app(
        key_store=DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}}),
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
    )
    with TestClient(app) as client:
        response = make_request(client, valid_payload(), nonce="audit-store-down")

    assert response.status_code == 503
    assert store.batches == []


def test_sqlite_measurement_and_audit_insert_share_one_transaction(tmp_path) -> None:
    from iot_sensor_integrity.database import SQLiteStore

    store = SQLiteStore(tmp_path / "api-audit-atomic.sqlite3")
    store.initialize()
    with store.connect() as connection:
        connection.executescript(
            """
            CREATE TRIGGER reject_security_audit
            BEFORE INSERT ON system_logs
            BEGIN
                SELECT RAISE(ABORT, 'audit insert rejected');
            END;
            """
        )
    app = create_app(
        key_store=DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}}),
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
    )
    with TestClient(app) as client:
        response = make_request(client, valid_payload(), nonce="atomic-audit-trigger")

    assert response.status_code == 503
    assert store.measurement_count() == 0


def test_online_stream_consumer_is_wired_into_authenticated_http_ingestion(tmp_path):
    import numpy as np

    from iot_sensor_integrity.database import SQLiteStore
    from iot_sensor_integrity.detection.online import OnlineDetectorConfig
    from iot_sensor_integrity.ingestion.online_stream import (
        BoundedOnlineStreamConsumer,
        OnlineStreamProcessor,
    )

    store = SQLiteStore(tmp_path / "api-online-stream.sqlite3")
    store.initialize()
    processor = OnlineStreamProcessor(
        store,
        config=OnlineDetectorConfig(min_reference_samples=10, min_votes=1),
    )
    initial_measurement_count = store.measurement_count()
    processor.register_device(
        DEVICE_ID,
        {"temperature-01": np.linspace(20.0, 21.0, 30)},
        initial_sequence=16,
    )
    consumer = BoundedOnlineStreamConsumer(processor, max_queue_size=8)
    app = create_app(
        key_store=DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}}),
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
        online_consumer=consumer,
    )
    try:
        with TestClient(app) as client:
            first = make_request(client, valid_payload(), nonce="online-stream-first")
            second = make_request(client, valid_payload(), nonce="online-stream-redelivery")

        assert first.status_code == 201
        assert second.status_code == 201
        first_outcome = first.json()["online_detections"][0]
        second_outcome = second.json()["online_detections"][0]
        assert first_outcome["status"] == "processed"
        assert second_outcome["status"] == "duplicate"
        assert first_outcome["detection"] == second_outcome["detection"]
        assert store.measurement_count() == initial_measurement_count + 2
    finally:
        consumer.close()
        store.close()


def test_online_http_ingestion_returns_retryable_status_for_sequence_gap(tmp_path):
    import numpy as np

    from iot_sensor_integrity.database import SQLiteStore
    from iot_sensor_integrity.detection.online import OnlineDetectorConfig
    from iot_sensor_integrity.ingestion.online_stream import (
        BoundedOnlineStreamConsumer,
        OnlineStreamProcessor,
    )

    store = SQLiteStore(tmp_path / "api-online-gap.sqlite3")
    store.initialize()
    processor = OnlineStreamProcessor(
        store,
        config=OnlineDetectorConfig(min_reference_samples=10, min_votes=1),
    )
    initial_measurement_count = store.measurement_count()
    processor.register_device(
        DEVICE_ID,
        {"temperature-01": np.linspace(20.0, 21.0, 30)},
        initial_sequence=16,
    )
    consumer = BoundedOnlineStreamConsumer(processor, max_queue_size=4)
    app = create_app(
        key_store=DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}}),
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
        online_consumer=consumer,
    )
    try:
        with TestClient(app) as client:
            # First delivery is out of order. The API must release its nonce
            # because MQTT QoS-1 will redeliver the exact same signed message.
            delayed = valid_payload(sequence_number=18, source_record_id="temperature-01:18")
            response = make_request(client, delayed, nonce="online-stream-gap")
            assert response.status_code == 425
            assert response.json()["detail"]["expected_sequence"] == 17
            assert store.measurement_count() == initial_measurement_count

            # Commit the missing sequence, then retry the same delivery/nonce.
            preceding = make_request(
                client,
                valid_payload(sequence_number=17, source_record_id="temperature-01:17"),
                nonce="online-stream-preceding",
            )
            assert preceding.status_code == 201
            retried = make_request(client, delayed, nonce="online-stream-gap")
            assert retried.status_code == 201
            assert retried.json()["online_detections"][0]["status"] == "processed"
            assert store.measurement_count() == initial_measurement_count + 2
    finally:
        consumer.close()
        store.close()


def test_online_http_ingestion_exposes_queue_backpressure_as_retryable_429():
    from iot_sensor_integrity.ingestion.online_stream import OnlineStreamBackpressureError

    class FullConsumer:
        def submit(self, _event):
            raise OnlineStreamBackpressureError("queue saturated")

    store = FakeMeasurementStore()
    app = create_app(
        key_store=DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}}),
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
        online_consumer=FullConsumer(),
    )
    with TestClient(app) as client:
        response = make_request(client, valid_payload(), nonce="online-stream-backpressure")
    assert response.status_code == 429
    assert response.headers["retry-after"] == "1"
    assert store.batches == []


def _queue_api_client():
    store = FakeMeasurementStore()
    key_store = DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}})
    app = create_app(
        key_store=key_store,
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
        online_queue=True,
    )
    return TestClient(app), store


def test_authenticated_ingestion_commits_measurement_audit_and_outbox_together():
    client, store = _queue_api_client()
    try:
        response = make_request(
            client,
            valid_payload(),
            nonce="nonce-online-outbox-success",
        )
        assert response.status_code == 201
        outbox = response.json()["online_queue"]
        assert outbox["status"] == "outbox_committed"
        assert len(outbox["outbox_ids"]) == 1
        assert store.outbox_events[0]["outbox_id"] == outbox["outbox_ids"][0]
        event = store.outbox_events[0]["event"]
        assert event["device_id"] == DEVICE_ID
        assert event["sequence_number"] == 17
        assert len(store.batches) == 1
        assert len(store.audit_events) == 1
    finally:
        client.close()


def test_outbox_mode_does_not_require_redis_during_api_start_or_request(monkeypatch):
    monkeypatch.setenv("IOT_ONLINE_QUEUE_ENABLED", "true")
    monkeypatch.setenv("IOT_REDIS_URL", "redis://unavailable.invalid:6379/0")
    store = FakeMeasurementStore()
    app = create_app(
        key_store=DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}}),
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
    )
    assert app.state.online_stream_queue_enabled is True
    with TestClient(app) as client:
        response = make_request(client, valid_payload(), nonce="outbox-no-redis")
    assert response.status_code == 201
    assert len(store.outbox_events) == 1


def test_outbox_mode_does_not_ack_when_database_transaction_fails():
    store = FakeMeasurementStore(fail_audit=True)
    app = create_app(
        key_store=DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}}),
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
        online_queue=True,
    )
    with TestClient(app) as client:
        response = make_request(client, valid_payload(), nonce="outbox-db-failure")
    assert response.status_code == 503
    assert store.batches == []
    assert store.outbox_events == []

def test_environment_flag_enables_transactional_outbox_without_redis_client(monkeypatch):
    monkeypatch.setenv("IOT_ONLINE_QUEUE_ENABLED", "true")
    monkeypatch.setenv("IOT_REDIS_URL", "redis://unavailable.invalid:6379/0")
    store = FakeMeasurementStore()
    app = create_app(
        key_store=DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}}),
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
    )
    assert app.state.online_stream_queue_enabled is True
    with TestClient(app) as client:
        response = make_request(client, valid_payload(), nonce="outbox-env-enabled")
    assert response.status_code == 201
    assert len(store.outbox_events) == 1


def test_environment_queue_flag_rejects_invalid_values(monkeypatch):
    monkeypatch.setenv("IOT_ONLINE_QUEUE_ENABLED", "sometimes")
    from iot_sensor_integrity.api.app import _online_queue_enabled

    with pytest.raises(RuntimeError, match="must be a boolean"):
        _online_queue_enabled()


def test_outbox_transaction_failure_releases_nonce_for_same_signed_retry():
    class FailOnceStore(FakeMeasurementStore):
        def __init__(self):
            super().__init__()
            self.fail_once = True

        def store_dataframe(
            self,
            data,
            *,
            generator_version="0.1.0",
            random_seed=42,
            security_event=None,
            outbox_events=None,
        ):
            if self.fail_once:
                self.fail_once = False
                raise RuntimeError("temporary database connection failure")
            return super().store_dataframe(
                data,
                generator_version=generator_version,
                random_seed=random_seed,
                security_event=security_event,
                outbox_events=outbox_events,
            )

    store = FailOnceStore()
    app = create_app(
        key_store=DeviceKeyStore({DEVICE_ID: {KEY_ID: SECRET.decode("utf-8")}}),
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
        online_queue=True,
    )
    with TestClient(app) as client:
        failed = make_request(
            client,
            valid_payload(),
            nonce="same-outbox-retry-after-db-failure",
        )
        retried = make_request(
            client,
            valid_payload(),
            nonce="same-outbox-retry-after-db-failure",
        )
    assert failed.status_code == 503
    assert retried.status_code == 201
    assert retried.json()["online_queue"]["status"] == "outbox_committed"
    assert len(store.batches) == 1
    assert len(store.outbox_events) == 1

@pytest.mark.parametrize(
    "redis_url",
    [
        "redis://cache.example.test:6379/0",
        "http://cache.example.test:6379/0",
        "rediss://cache.example.test:6380/0",
    ],
)
def test_production_redis_transport_requires_tls(redis_url: str) -> None:
    from iot_sensor_integrity.api.app import _validate_production_redis_transport

    with pytest.raises(RuntimeError, match="rediss://"):
        _validate_production_redis_transport(redis_url)


def test_production_redis_transport_accepts_rediss() -> None:
    from iot_sensor_integrity.api.app import _validate_production_redis_transport

    _validate_production_redis_transport("rediss://iot-api:REDACTED@cache.example.test:6380/2")


@pytest.mark.parametrize(
    "postgres_url",
    [
        "postgresql+psycopg://runtime:secret@db.example.test:5432/iot",
        "postgresql+psycopg://runtime:secret@db.example.test:5432/iot?sslmode=require",
        "postgresql://runtime:secret@db.example.test:5432/iot?sslmode=verify-full",
        "postgresql+psycopg://runtime:secret@db.example.test:5432/iot?sslmode=verify-full&sslmode=disable",
    ],
)
def test_production_postgres_transport_requires_verify_full(postgres_url: str) -> None:
    from iot_sensor_integrity.api.app import _validate_production_postgres_transport

    with pytest.raises(RuntimeError, match="sslmode=verify-full"):
        _validate_production_postgres_transport(postgres_url)


def test_production_postgres_transport_accepts_verify_full() -> None:
    from iot_sensor_integrity.api.app import _validate_production_postgres_transport

    _validate_production_postgres_transport(
        "postgresql+psycopg://runtime:secret@db.example.test:5432/iot"
        "?sslmode=verify-full"
    )


def test_production_replay_guard_rejects_plain_redis_before_client_creation(
    monkeypatch,
) -> None:
    from iot_sensor_integrity.api.app import _create_replay_guard

    monkeypatch.setenv("IOT_ENV", "production")
    monkeypatch.setenv("IOT_REDIS_URL", "redis://cache.example.test:6379/0")

    with pytest.raises(RuntimeError, match="rediss://"):
        _create_replay_guard()

def test_production_redis_transport_rejects_missing_acl_credentials() -> None:
    from iot_sensor_integrity.api.app import _validate_production_redis_transport

    with pytest.raises(RuntimeError, match="ACL username/password"):
        _validate_production_redis_transport("rediss://cache.example.test:6380/2")


def test_production_redis_transport_rejects_username_without_password() -> None:
    from iot_sensor_integrity.api.app import _validate_production_redis_transport

    with pytest.raises(RuntimeError, match="ACL username/password"):
        _validate_production_redis_transport("rediss://iot-api@cache.example.test:6380/2")

