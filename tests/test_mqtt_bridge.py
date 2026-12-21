"""Unit tests for the secure MQTT 5 to authenticated HTTP bridge."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import time

import pytest

from iot_sensor_integrity.ingestion.mqtt_bridge import (  # noqa: E402
    MQTTBridgeConfigurationError,
    MQTTBridgeSettings,
    MQTTIngestionBridge,
)
from iot_sensor_integrity.security.auth import (
    AuthSettings,
    DeviceKeyStore,
    MemoryReplayGuard,
    sign_request,
    verify_request,
)


class FakeHTTPResponse:
    def __init__(self, status_code: int) -> None:
        self.status_code = status_code


class FakeHTTPClient:
    def __init__(self, status_code: int = 201, *, fail: bool = False) -> None:
        self.status_code = status_code
        self.fail = fail
        self.calls: list[dict[str, Any]] = []

    def post(self, url: str, *, content: bytes, headers: dict[str, str]):
        if self.fail:
            raise OSError("private transport error")
        self.calls.append({"url": url, "content": content, "headers": headers})
        return FakeHTTPResponse(self.status_code)

    def close(self) -> None:
        return None


class FakeMQTTClient:
    def __init__(self) -> None:
        self.acks: list[tuple[int, int]] = []
        self.subscriptions: list[tuple[str, int]] = []
        self.tls_args: dict[str, Any] | None = None
        self.insecure: bool | None = None
        self.connected: tuple[str, int, int] | None = None
        self.loop_started = False
        self.disconnected = False
        self.on_connect = None
        self.on_subscribe = None
        self.on_message = None

    def ack(self, mid: int, qos: int) -> tuple[int, int]:
        self.acks.append((mid, qos))
        return 0, mid

    def subscribe(self, topic: str, qos: int = 0):
        self.subscriptions.append((topic, qos))
        return 0, 1

    def tls_set(self, **kwargs: Any) -> None:
        self.tls_args = kwargs

    def tls_insecure_set(self, value: bool) -> None:
        self.insecure = value

    def connect(self, host: str, port: int, keepalive: int) -> None:
        self.connected = (host, port, keepalive)

    def loop_start(self) -> None:
        self.loop_started = True

    def disconnect(self) -> None:
        self.disconnected = True

    def loop_stop(self) -> None:
        self.loop_started = False


@pytest.fixture
def settings(tmp_path: Path) -> MQTTBridgeSettings:
    ca = tmp_path / "ca.pem"
    cert = tmp_path / "client.pem"
    key = tmp_path / "client.key"
    ca.write_text("test-ca", encoding="utf-8")
    cert.write_text("test-client-cert", encoding="utf-8")
    key.write_text("test-client-key", encoding="utf-8")
    return MQTTBridgeSettings(
        broker_host="broker.example.test",
        ca_certfile=str(ca),
        client_certfile=str(cert),
        client_keyfile=str(key),
        api_url="https://api.example.test/api/v1/measurements",
    )


def make_message(
    *,
    topic: str = "iot/v1/devices/device-01/measurements",
    qos: int = 1,
    properties: list[tuple[str, str]] | None = None,
    payload: bytes = b'[{"sensor_id":"t-01","value":22.0}]',
    mid: int = 42,
):
    pairs = properties or [
        ("x-device-id", "device-01"),
        ("x-key-id", "key-01"),
        ("x-timestamp", "1797768000"),
        ("x-nonce", "mqtt-nonce-01"),
        ("x-signature", "a" * 64),
    ]
    return SimpleNamespace(
        topic=topic,
        qos=qos,
        payload=payload,
        mid=mid,
        properties=SimpleNamespace(UserProperty=pairs),
    )


def test_mqtt_authentication_properties_verify_with_the_http_hmac_contract(settings) -> None:
    secret = b"mqtt-test-secret-that-is-at-least-32-bytes-long"
    body = b'[{"sensor_id":"t-01","value":22.0}]'
    signed_headers = sign_request(
        secret,
        "POST",
        "/api/v1/measurements",
        "device-01",
        "key-01",
        body,
        timestamp=int(time.time()),
        nonce="mqtt-hmac-roundtrip",
    )
    properties = [(key.lower(), value) for key, value in signed_headers.items()]
    mqtt = FakeMQTTClient()
    http = FakeHTTPClient()
    bridge = MQTTIngestionBridge(settings, mqtt_client=mqtt, http_client=http)

    bridge._on_message(
        mqtt,
        None,
        make_message(payload=body, properties=properties),
    )

    assert len(http.calls) == 1
    forwarded = http.calls[0]
    device_id = verify_request(
        forwarded["headers"],
        "POST",
        "/api/v1/measurements",
        forwarded["content"],
        DeviceKeyStore({"device-01": {"key-01": secret.decode("utf-8")}}).get,
        MemoryReplayGuard(ttl_seconds=600),
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
    )
    assert device_id == "device-01"
    assert mqtt.acks == [(42, 1)]


def test_bridge_forwards_exact_payload_and_authentication_properties(settings) -> None:
    mqtt = FakeMQTTClient()
    http = FakeHTTPClient()
    bridge = MQTTIngestionBridge(settings, mqtt_client=mqtt, http_client=http)
    message = make_message()
    bridge._on_message(mqtt, None, message)

    assert len(http.calls) == 1
    call = http.calls[0]
    assert call["url"] == settings.api_url
    assert call["content"] is message.payload
    assert call["headers"] == {
        "X-Device-ID": "device-01",
        "X-Key-ID": "key-01",
        "X-Timestamp": "1797768000",
        "X-Nonce": "mqtt-nonce-01",
        "X-Signature": "a" * 64,
        "Content-Type": "application/json",
    }
    assert mqtt.acks == [(42, 1)]


@pytest.mark.parametrize(
    "message",
    [
        make_message(topic="iot/v1/devices/device-02/measurements"),
        make_message(properties=[("x-device-id", "device-01")]),
        make_message(
            properties=[
                ("x-device-id", "device-01"),
                ("x-device-id", "device-01"),
                ("x-key-id", "key-01"),
                ("x-timestamp", "1797768000"),
                ("x-nonce", "n"),
                ("x-signature", "a" * 64),
            ]
        ),
        make_message(topic="iot/v1/devices/+/measurements"),
    ],
)
def test_invalid_topic_or_authentication_properties_are_rejected(settings, message) -> None:
    mqtt = FakeMQTTClient()
    http = FakeHTTPClient()
    bridge = MQTTIngestionBridge(settings, mqtt_client=mqtt, http_client=http)

    bridge._on_message(mqtt, None, message)

    assert http.calls == []
    assert mqtt.acks == [(message.mid, 1)]


def test_payload_limit_is_enforced_before_http_forwarding(settings) -> None:
    mqtt = FakeMQTTClient()
    http = FakeHTTPClient()
    limited = MQTTBridgeSettings(
        broker_host=settings.broker_host,
        ca_certfile=settings.ca_certfile,
        client_certfile=settings.client_certfile,
        client_keyfile=settings.client_keyfile,
        api_url=settings.api_url,
        max_payload_bytes=16,
    )
    bridge = MQTTIngestionBridge(limited, mqtt_client=mqtt, http_client=http)
    message = make_message(payload=b"x" * 17)

    bridge._on_message(mqtt, None, message)

    assert http.calls == []
    assert mqtt.acks == [(42, 1)]


@pytest.mark.parametrize("status_code,should_ack", [(201, True), (422, True), (401, True), (408, False), (425, False), (429, False), (500, False), (503, False)])
def test_http_status_controls_mqtt_acknowledgement(settings, status_code, should_ack) -> None:
    mqtt = FakeMQTTClient()
    http = FakeHTTPClient(status_code=status_code)
    bridge = MQTTIngestionBridge(settings, mqtt_client=mqtt, http_client=http)

    bridge._on_message(mqtt, None, make_message())

    assert mqtt.acks == ([(42, 1)] if should_ack else [])


def test_transient_http_transport_failure_leaves_message_unacknowledged(settings) -> None:
    mqtt = FakeMQTTClient()
    http = FakeHTTPClient(fail=True)
    bridge = MQTTIngestionBridge(settings, mqtt_client=mqtt, http_client=http)

    bridge._on_message(mqtt, None, make_message())

    assert mqtt.acks == []


def test_qos_zero_delivery_is_not_forwarded(settings) -> None:
    mqtt = FakeMQTTClient()
    http = FakeHTTPClient()
    bridge = MQTTIngestionBridge(settings, mqtt_client=mqtt, http_client=http)

    bridge._on_message(mqtt, None, make_message(qos=0))

    assert http.calls == []
    assert mqtt.acks == []


def test_start_requires_verified_mtls_and_subscribes_qos_one(settings) -> None:
    mqtt = FakeMQTTClient()
    bridge = MQTTIngestionBridge(settings, mqtt_client=mqtt, http_client=FakeHTTPClient())

    bridge.start()

    assert mqtt.tls_args is not None
    assert mqtt.tls_args["ca_certs"] == settings.ca_certfile
    assert mqtt.tls_args["certfile"] == settings.client_certfile
    assert mqtt.tls_args["keyfile"] == settings.client_keyfile
    assert mqtt.insecure is False
    assert mqtt.connected == ("broker.example.test", 8883, 60)
    assert mqtt.loop_started is True

    mqtt.on_connect(mqtt, None, None, 0, None)
    assert mqtt.subscriptions == [("iot/v1/devices/+/measurements", 1)]
    mqtt.on_subscribe(mqtt, None, 1, [0], None)
    assert bridge.wait_until_subscribed(timeout=0.1) is True

    bridge.close()
    assert mqtt.disconnected is True
    assert mqtt.loop_started is False


def test_subscription_readiness_rejects_broker_suback_failure(settings) -> None:
    mqtt = FakeMQTTClient()
    bridge = MQTTIngestionBridge(settings, mqtt_client=mqtt, http_client=FakeHTTPClient())
    mqtt.on_connect(mqtt, None, None, 0, None)
    mqtt.on_subscribe(mqtt, None, 1, [128], None)

    assert bridge.wait_until_subscribed(timeout=0.1) is False


def test_non_loopback_http_api_url_is_rejected(settings) -> None:
    with pytest.raises(MQTTBridgeConfigurationError, match="HTTPS"):
        MQTTBridgeSettings(
            broker_host=settings.broker_host,
            ca_certfile=settings.ca_certfile,
            client_certfile=settings.client_certfile,
            client_keyfile=settings.client_keyfile,
            api_url="http://api.example.test/api/v1/measurements",
        )


def test_api_url_must_target_the_signed_measurements_endpoint(settings) -> None:
    with pytest.raises(MQTTBridgeConfigurationError, match="path must be exactly"):
        MQTTBridgeSettings(
            broker_host=settings.broker_host,
            ca_certfile=settings.ca_certfile,
            client_certfile=settings.client_certfile,
            client_keyfile=settings.client_keyfile,
            api_url="https://api.example.test/admin",
        )


def test_settings_require_existing_ca_and_client_certificate_files(tmp_path) -> None:
    with pytest.raises(MQTTBridgeConfigurationError, match="ca_certfile"):
        MQTTBridgeSettings(
            broker_host="broker.example.test",
            ca_certfile=str(tmp_path / "missing-ca.pem"),
            client_certfile=str(tmp_path / "client.pem"),
            client_keyfile=str(tmp_path / "client.key"),
        )
