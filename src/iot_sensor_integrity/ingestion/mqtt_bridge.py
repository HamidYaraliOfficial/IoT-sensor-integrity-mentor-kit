"""Secure MQTT 5 bridge that forwards signed device payloads to the HTTP API.

The bridge deliberately does not implement a second authentication or persistence
pipeline. It forwards the exact payload bytes and device HMAC properties to the
existing HTTP ingestion endpoint, preserving its validation, replay protection,
and transactional audit guarantees.
"""
from __future__ import annotations

import logging
import os
import re
import signal
import ssl
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit
from typing import Any

LOGGER = logging.getLogger(__name__)

_REQUIRED_PROPERTIES = frozenset(
    {"x-device-id", "x-key-id", "x-timestamp", "x-nonce", "x-signature"}
)
_DEVICE_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,256}$")
_TRANSIENT_HTTP_STATUSES = frozenset({408, 425, 429})
_MEASUREMENTS_PATH = "/api/v1/measurements"


class MQTTBridgeConfigurationError(ValueError):
    """Raised when MQTT bridge settings are unsafe or incomplete."""


@dataclass(frozen=True)
class MQTTBridgeSettings:
    """Validated TLS and forwarding settings for one MQTT bridge process."""

    broker_host: str
    ca_certfile: str
    client_certfile: str
    client_keyfile: str
    api_url: str = "http://127.0.0.1:8000/api/v1/measurements"
    broker_port: int = 8883
    client_id: str = "iot-integrity-mqtt-bridge"
    topic_prefix: str = "iot/v1/devices"
    keepalive_seconds: int = 60
    request_timeout_seconds: float = 10.0
    max_payload_bytes: int = 1_000_000

    def __post_init__(self) -> None:
        if not self.broker_host.strip():
            raise MQTTBridgeConfigurationError("broker_host is required")
        if isinstance(self.broker_port, bool) or not 1 <= self.broker_port <= 65535:
            raise MQTTBridgeConfigurationError("broker_port must be between 1 and 65535")
        if not self.client_id.strip() or len(self.client_id) > 128:
            raise MQTTBridgeConfigurationError("client_id must contain 1-128 characters")
        prefix_parts = self.topic_prefix.strip("/").split("/")
        if (
            not self.topic_prefix
            or any(not part or "+" in part or "#" in part for part in prefix_parts)
        ):
            raise MQTTBridgeConfigurationError("topic_prefix must be a concrete MQTT path")
        if self.keepalive_seconds <= 0:
            raise MQTTBridgeConfigurationError("keepalive_seconds must be positive")
        if self.request_timeout_seconds <= 0:
            raise MQTTBridgeConfigurationError("request_timeout_seconds must be positive")
        if self.max_payload_bytes <= 0 or self.max_payload_bytes > 10_000_000:
            raise MQTTBridgeConfigurationError("max_payload_bytes must be between 1 and 10000000")

        parsed = urlsplit(self.api_url)
        loopback_http = parsed.scheme == "http" and parsed.hostname in {
            "127.0.0.1",
            "localhost",
            "::1",
        }
        if parsed.scheme != "https" and not loopback_http:
            raise MQTTBridgeConfigurationError(
                "api_url must use HTTPS; plain HTTP is allowed only for a loopback API"
            )
        if parsed.path != _MEASUREMENTS_PATH or parsed.query or parsed.fragment:
            raise MQTTBridgeConfigurationError(
                f"api_url path must be exactly {_MEASUREMENTS_PATH}"
            )

        for label, raw_path in (
            ("ca_certfile", self.ca_certfile),
            ("client_certfile", self.client_certfile),
            ("client_keyfile", self.client_keyfile),
        ):
            if not raw_path or not Path(raw_path).is_file():
                raise MQTTBridgeConfigurationError(f"{label} must reference an existing file")

    @classmethod
    def from_environment(cls) -> "MQTTBridgeSettings":
        """Build settings from the documented IOT_MQTT_* variables."""
        try:
            return cls(
                broker_host=os.environ["IOT_MQTT_BROKER_HOST"],
                broker_port=int(os.getenv("IOT_MQTT_BROKER_PORT", "8883")),
                client_id=os.getenv(
                    "IOT_MQTT_CLIENT_ID", "iot-integrity-mqtt-bridge"
                ),
                topic_prefix=os.getenv("IOT_MQTT_TOPIC_PREFIX", "iot/v1/devices"),
                api_url=os.getenv(
                    "IOT_MQTT_API_URL",
                    "http://127.0.0.1:8000/api/v1/measurements",
                ),
                ca_certfile=os.environ["IOT_MQTT_CA_CERTFILE"],
                client_certfile=os.environ["IOT_MQTT_CLIENT_CERTFILE"],
                client_keyfile=os.environ["IOT_MQTT_CLIENT_KEYFILE"],
                keepalive_seconds=int(os.getenv("IOT_MQTT_KEEPALIVE_SECONDS", "60")),
                request_timeout_seconds=float(
                    os.getenv("IOT_MQTT_REQUEST_TIMEOUT_SECONDS", "10")
                ),
                max_payload_bytes=int(
                    os.getenv("IOT_MQTT_MAX_PAYLOAD_BYTES", "1000000")
                ),
            )
        except KeyError as exc:
            raise MQTTBridgeConfigurationError(
                f"Missing required environment variable: {exc.args[0]}"
            ) from exc
        except ValueError as exc:
            if isinstance(exc, MQTTBridgeConfigurationError):
                raise
            raise MQTTBridgeConfigurationError(
                "One or more numeric IOT_MQTT_* settings are invalid"
            ) from exc


class MQTTIngestionBridge:
    """Forward MQTT 5 device messages to the authenticated HTTP ingestion API.

    MQTT user properties must carry the five X-Device authentication headers.
    Devices sign the raw JSON array using POST and /api/v1/measurements, exactly
    as they would for HTTP ingestion. Broker ACLs must restrict each device
    certificate to its own iot/v1/devices/{device_id}/measurements topic.
    """

    def __init__(
        self,
        settings: MQTTBridgeSettings,
        *,
        mqtt_client: Any | None = None,
        http_client: Any | None = None,
    ) -> None:
        self.settings = settings
        self._client = mqtt_client
        if http_client is None:
            try:
                import httpx
            except ImportError as exc:  # pragma: no cover - optional runtime dependency
                raise RuntimeError(
                    "Install the 'mqtt' extra to use the MQTT bridge"
                ) from exc
            http_client = httpx.Client(
                timeout=settings.request_timeout_seconds,
                follow_redirects=False,
            )
            self._owns_http_client = True
        else:
            self._owns_http_client = False
        self._http = http_client
        self._started = False
        self._subscription_ready = threading.Event()
        self._subscription_failed = threading.Event()

        if self._client is not None:
            self._configure_callbacks()

    def _configure_callbacks(self) -> None:
        self._client.on_connect = self._on_connect
        self._client.on_subscribe = self._on_subscribe
        self._client.on_message = self._on_message

    def start(self) -> None:
        """Connect using MQTT 5 and mandatory mutual TLS, then subscribe QoS 1."""
        if self._started:
            return
        if self._client is None:
            try:
                import paho.mqtt.client as mqtt
            except ImportError as exc:  # pragma: no cover - optional runtime dependency
                raise RuntimeError(
                    "Install the 'mqtt' extra to use the MQTT bridge"
                ) from exc
            self._client = mqtt.Client(
                callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                client_id=self.settings.client_id,
                protocol=mqtt.MQTTv5,
                manual_ack=True,
            )
            self._configure_callbacks()

        self._client.tls_set(
            ca_certs=self.settings.ca_certfile,
            certfile=self.settings.client_certfile,
            keyfile=self.settings.client_keyfile,
            tls_version=ssl.PROTOCOL_TLS_CLIENT,
        )
        self._client.tls_insecure_set(False)
        self._client.connect(
            self.settings.broker_host,
            self.settings.broker_port,
            keepalive=self.settings.keepalive_seconds,
        )
        self._client.loop_start()
        self._started = True

    def _on_connect(
        self,
        client: Any,
        _userdata: Any,
        _connect_flags: Any,
        reason_code: Any,
        _properties: Any,
    ) -> None:
        try:
            failed = int(getattr(reason_code, "value", reason_code)) != 0
        except (TypeError, ValueError):
            failed = True
        if failed:
            self._subscription_failed.set()
            LOGGER.error("MQTT broker connection was rejected")
            return
        self._subscription_ready.clear()
        self._subscription_failed.clear()
        topic_filter = f"{self.settings.topic_prefix}/+/measurements"
        result, _message_id = client.subscribe(topic_filter, qos=1)
        if int(result) != 0:
            self._subscription_failed.set()
            LOGGER.error("MQTT measurements subscription failed")

    def _on_subscribe(
        self,
        _client: Any,
        _userdata: Any,
        _message_id: int,
        reason_codes: Any,
        _properties: Any,
    ) -> None:
        """Expose the broker's SUBACK result for readiness checks and orchestration."""
        try:
            rejected = any(int(getattr(code, "value", code)) >= 128 for code in reason_codes)
        except (TypeError, ValueError):
            rejected = True
        if rejected:
            self._subscription_failed.set()
            LOGGER.error("MQTT broker rejected the measurements subscription")
            return
        self._subscription_ready.set()

    def wait_until_subscribed(self, timeout: float = 10.0) -> bool:
        """Wait for a successful SUBACK rather than assuming subscribe is immediate."""
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        if not self._subscription_ready.wait(timeout):
            return False
        return not self._subscription_failed.is_set()

    def _topic_device_id(self, topic: str) -> str | None:
        expected_prefix = self.settings.topic_prefix.strip("/") + "/"
        if not topic.startswith(expected_prefix):
            return None
        suffix = topic[len(expected_prefix) :]
        parts = suffix.split("/")
        if len(parts) != 2 or parts[1] != "measurements":
            return None
        device_id = parts[0]
        if not _DEVICE_ID_PATTERN.fullmatch(device_id):
            return None
        return device_id

    @staticmethod
    def _user_properties(message: Any) -> dict[str, str] | None:
        properties = getattr(message, "properties", None)
        raw_pairs = getattr(properties, "UserProperty", None)
        if not isinstance(raw_pairs, (list, tuple)):
            return None
        result: dict[str, str] = {}
        for pair in raw_pairs:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                return None
            name, value = str(pair[0]).lower(), str(pair[1]).strip()
            if name in result or name not in _REQUIRED_PROPERTIES or not value:
                return None
            result[name] = value
        if set(result) != _REQUIRED_PROPERTIES:
            return None
        return result

    def _ack(self, client: Any, message: Any) -> None:
        try:
            client.ack(message.mid, message.qos)
        except Exception as exc:  # noqa: BLE001 - broker will redeliver if ack fails
            LOGGER.warning("MQTT acknowledgement failed (%s)", type(exc).__name__)

    def _on_message(self, client: Any, _userdata: Any, message: Any) -> None:
        """Forward one QoS-1 message; leave transient failures unacknowledged."""
        if int(getattr(message, "qos", 0)) != 1:
            LOGGER.warning("MQTT delivery rejected because QoS 1 is required")
            return

        body = getattr(message, "payload", b"")
        if not isinstance(body, bytes) or not body or len(body) > self.settings.max_payload_bytes:
            LOGGER.warning("MQTT delivery rejected because payload size is invalid")
            self._ack(client, message)
            return

        topic_device_id = self._topic_device_id(str(getattr(message, "topic", "")))
        headers = self._user_properties(message)
        if topic_device_id is None or headers is None:
            LOGGER.warning("MQTT delivery rejected because topic or authentication metadata is invalid")
            self._ack(client, message)
            return
        if headers["x-device-id"] != topic_device_id:
            LOGGER.warning("MQTT delivery rejected because topic and device identity differ")
            self._ack(client, message)
            return

        forwarded_headers = {
            "X-Device-ID": headers["x-device-id"],
            "X-Key-ID": headers["x-key-id"],
            "X-Timestamp": headers["x-timestamp"],
            "X-Nonce": headers["x-nonce"],
            "X-Signature": headers["x-signature"],
            "Content-Type": "application/json",
        }
        try:
            response = self._http.post(
                self.settings.api_url,
                content=body,
                headers=forwarded_headers,
            )
            status_code = int(response.status_code)
        except Exception as exc:  # noqa: BLE001 - preserve message for broker retry
            LOGGER.warning("MQTT forwarding failed; delivery will be retried (%s)", type(exc).__name__)
            return

        if 200 <= status_code < 300:
            self._ack(client, message)
        elif 400 <= status_code < 500 and status_code not in _TRANSIENT_HTTP_STATUSES:
            # The API has audited and rejected this signed delivery. Repeated
            # redelivery cannot change a permanent schema/authentication error.
            self._ack(client, message)
        else:
            LOGGER.warning(
                "MQTT API returned retryable HTTP status %s; delivery remains unacknowledged",
                status_code,
            )

    def close(self) -> None:
        """Stop the MQTT network loop and release owned HTTP resources."""
        if self._client is not None:
            if self._started:
                self._client.disconnect()
                self._client.loop_stop()
            self._started = False
        if self._owns_http_client:
            self._http.close()


def main() -> int:
    """Run the standalone MQTT bridge until SIGINT or SIGTERM."""
    logging.basicConfig(
        level=os.getenv("IOT_MQTT_LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    settings = MQTTBridgeSettings.from_environment()
    bridge = MQTTIngestionBridge(settings)
    shutdown = threading.Event()

    def request_shutdown(_signum: int, _frame: Any) -> None:
        shutdown.set()

    signal.signal(signal.SIGINT, request_shutdown)
    signal.signal(signal.SIGTERM, request_shutdown)
    bridge.start()
    try:
        while not shutdown.wait(1.0):
            time.sleep(0)
    finally:
        bridge.close()
    return 0


if __name__ == "__main__":  # pragma: no cover - command-line entry point
    raise SystemExit(main())
