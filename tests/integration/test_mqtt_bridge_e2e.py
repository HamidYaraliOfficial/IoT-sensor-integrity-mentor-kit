"""Real Mosquitto mTLS -> MQTT bridge -> authenticated FastAPI -> store test.

The test is enabled in the dedicated CI job, which provides a temporary
Mosquitto broker and short-lived CA/client certificates.
"""
from __future__ import annotations

import json
import os
import socket
import threading
import time
from datetime import datetime, timezone
from typing import Any

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
pytest.importorskip("uvicorn")
mqtt = pytest.importorskip("paho.mqtt.client")
from fastapi import FastAPI  # noqa: E402

from iot_sensor_integrity.api import create_app  # noqa: E402
from iot_sensor_integrity.ingestion.mqtt_bridge import (  # noqa: E402
    MQTTBridgeSettings,
    MQTTIngestionBridge,
)
from iot_sensor_integrity.security.auth import (  # noqa: E402
    AuthSettings,
    DeviceKeyStore,
    MemoryReplayGuard,
    sign_request,
)


class RecordingStore:
    """Thread-safe in-memory store for the real HTTP/API integration path."""

    def __init__(self) -> None:
        self.batches: list[Any] = []
        self.audit_events: list[Any] = []
        self.outbox_events: list[dict[str, Any]] = []
        self.received = threading.Event()
        self.lock = threading.Lock()

    def store_dataframe(
        self,
        data,
        *,
        generator_version="0.1.0",
        random_seed=42,
        security_event=None,
        outbox_events=None,
    ):
        with self.lock:
            self.batches.append(data.copy(deep=True))
            if security_event is not None:
                self.audit_events.append(security_event)
            self.outbox_events.extend(outbox_events or [])
        self.received.set()
        return len(data)

    def record_security_event(self, event):
        with self.lock:
            self.audit_events.append(event)
        return len(self.audit_events)

    def health_check(self):
        return {"status": "ok"}


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_server(server: Any, thread: threading.Thread) -> None:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if server.started:
            return
        if not thread.is_alive():
            break
        time.sleep(0.05)
    raise RuntimeError("FastAPI test server did not start")


def test_device_mqtt_message_is_authenticated_and_committed_via_http_api() -> None:
    required = {
        "IOT_MQTT_TEST_HOST",
        "IOT_MQTT_TEST_PORT",
        "IOT_MQTT_TEST_CA_CERTFILE",
        "IOT_MQTT_TEST_BRIDGE_CERTFILE",
        "IOT_MQTT_TEST_BRIDGE_KEYFILE",
        "IOT_MQTT_TEST_DEVICE_CERTFILE",
        "IOT_MQTT_TEST_DEVICE_KEYFILE",
    }
    missing = sorted(name for name in required if not os.getenv(name))
    if missing:
        pytest.skip("real MQTT broker integration variables are missing")

    host = os.environ["IOT_MQTT_TEST_HOST"]
    broker_port = int(os.environ["IOT_MQTT_TEST_PORT"])
    ca_file = os.environ["IOT_MQTT_TEST_CA_CERTFILE"]
    bridge_cert = os.environ["IOT_MQTT_TEST_BRIDGE_CERTFILE"]
    bridge_key = os.environ["IOT_MQTT_TEST_BRIDGE_KEYFILE"]
    device_cert = os.environ["IOT_MQTT_TEST_DEVICE_CERTFILE"]
    device_key = os.environ["IOT_MQTT_TEST_DEVICE_KEYFILE"]

    device_id = "device-01"
    key_id = "integration-key"
    secret = b"real-mqtt-integration-secret-at-least-32-bytes"
    store = RecordingStore()
    app: FastAPI = create_app(
        key_store=DeviceKeyStore(
            {device_id: {key_id: secret.decode("utf-8")}}
        ),
        replay_guard=MemoryReplayGuard(ttl_seconds=600),
        store=store,
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
    )

    api_port = _free_port()
    import uvicorn

    server = uvicorn.Server(
        uvicorn.Config(
            app,
            host="127.0.0.1",
            port=api_port,
            log_level="error",
            access_log=False,
        )
    )
    server_thread = threading.Thread(target=server.run, daemon=True)
    bridge = None
    publisher = None
    try:
        server_thread.start()
        _wait_for_server(server, server_thread)

        bridge_settings = MQTTBridgeSettings(
            broker_host=host,
            broker_port=broker_port,
            ca_certfile=ca_file,
            client_certfile=bridge_cert,
            client_keyfile=bridge_key,
            api_url=f"http://127.0.0.1:{api_port}/api/v1/measurements",
            client_id="iot-integrity-mqtt-bridge-ci",
            request_timeout_seconds=5,
        )
        bridge = MQTTIngestionBridge(bridge_settings)
        bridge.start()
        if not bridge.wait_until_subscribed(timeout=10):
            raise RuntimeError("MQTT bridge did not receive a successful SUBACK")

        connect_event = threading.Event()
        publisher = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id="iot-device-01-ci",
            protocol=mqtt.MQTTv5,
        )
        publisher.tls_set(
            ca_certs=ca_file,
            certfile=device_cert,
            keyfile=device_key,
        )
        publisher.tls_insecure_set(False)
        publisher.on_connect = (
            lambda _client, _userdata, _flags, reason_code, _properties:
            connect_event.set() if reason_code == 0 else None
        )
        publisher.connect(host, broker_port, keepalive=30)
        publisher.loop_start()
        if not connect_event.wait(10):
            raise RuntimeError("MQTT device publisher could not connect")

        now = datetime.now(timezone.utc).isoformat()
        payload = [
            {
                "timestamp": now,
                "event_time": now,
                "sensor_id": "temperature-01",
                "sensor_type": "temperature",
                "value": 24.7,
                "unit": "degC",
                "sequence_number": 1,
                "source_record_id": "temperature-01:1",
            }
        ]
        raw_body = json.dumps(
            payload, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
        headers = sign_request(
            secret,
            "POST",
            "/api/v1/measurements",
            device_id,
            key_id,
            raw_body,
            timestamp=int(time.time()),
            nonce="real-mqtt-e2e-nonce",
        )
        from paho.mqtt.packettypes import PacketTypes
        from paho.mqtt.properties import Properties

        properties = Properties(PacketTypes.PUBLISH)
        properties.UserProperty = [
            (name.lower(), value) for name, value in headers.items()
        ]
        topic = f"iot/v1/devices/{device_id}/measurements"
        info = publisher.publish(
            topic,
            payload=raw_body,
            qos=1,
            properties=properties,
        )
        info.wait_for_publish(timeout=10)
        assert info.is_published()
        assert store.received.wait(10), "the API did not persist the MQTT delivery"

        with store.lock:
            assert len(store.batches) == 1
            persisted = store.batches[0]
            assert persisted.iloc[0]["device_id"] == device_id
            assert persisted.iloc[0]["sensor_id"] == "temperature-01"
            assert len(store.audit_events) == 1
            audit = store.audit_events[0]
            assert audit.reason == "measurement_batch_accepted"
            assert audit.actor_device_id == device_id
    finally:
        if publisher is not None:
            publisher.disconnect()
            publisher.loop_stop()
        if bridge is not None:
            bridge.close()
        server.should_exit = True
        if server_thread.is_alive():
            server_thread.join(timeout=10)
