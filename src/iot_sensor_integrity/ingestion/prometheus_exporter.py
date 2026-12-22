"""Read-only Prometheus exporter for online ingestion and detection telemetry."""
from __future__ import annotations

import hmac
import ipaddress
import logging
import os
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable
from urllib.parse import urlsplit

from iot_sensor_integrity.database import PostgresStore
from iot_sensor_integrity.ingestion.redis_stream import RedisOnlineEventQueue
from iot_sensor_integrity.ingestion.redis_worker import _create_queue, _required_environment

LOGGER = logging.getLogger(__name__)


def _is_loopback_host(host: str) -> bool:
    """Return whether a bind host is local-only."""
    normalized = host.strip().lower()
    if normalized == "localhost":
        return True
    try:
        return ipaddress.ip_address(normalized).is_loopback
    except ValueError:
        return False


def _collect_online_metrics() -> dict[str, Any]:
    """Collect a single read-only snapshot from PostgreSQL and Redis."""
    postgres_url = _required_environment("IOT_POSTGRES_URL")
    redis_url = _required_environment("IOT_REDIS_URL")
    try:
        import redis
    except ImportError as exc:  # pragma: no cover - optional extra
        raise RuntimeError(
            "Prometheus exporter requires the 'auth-distributed' extra"
        ) from exc

    store: PostgresStore | None = None
    client: Any | None = None
    try:
        store = PostgresStore(postgres_url)
        store.health_check()
        client = redis.Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
        )
        if not client.ping():
            raise RuntimeError("Redis health check failed")
        queue: RedisOnlineEventQueue = _create_queue(client)
        queue_status = queue.status_snapshot()
        return {
            "outbox_counts": {
                state: store.outbox_count(state)
                for state in ("pending", "leased", "published")
            },
            "outbox_ages": {
                state: store.outbox_oldest_age_seconds(state)
                for state in ("pending", "leased")
            },
            "outbox_expired_leases": store.outbox_expired_lease_count(),
            "redis_stream_entries": queue_status["stream_entries"],
            "redis_pending_entries": queue_status["pending_entries"],
            "redis_consumer_lag": queue_status.get("consumer_lag"),
            "redis_consumer_count": queue_status.get("consumer_count"),
            "redis_consumer_group_exists": queue_status.get("consumer_group_exists"),
            "redis_dead_letter_entries": queue_status["dead_letter_entries"],
            "redis_stream_capacity": queue_status["max_stream_length"],
        }
    finally:
        if client is not None:
            client.close()
        if store is not None:
            store.close()


def render_prometheus_metrics(
    snapshot: dict[str, Any],
    *,
    scrape_success: bool,
    last_success_timestamp: float,
) -> str:
    """Render a stable Prometheus text exposition without identity/secret labels."""
    lines: list[str] = []
    defined_metrics: set[str] = set()

    def gauge(name: str, help_text: str, value: float | int, labels: str = "") -> None:
        numeric = float(value)
        if not (numeric == numeric and abs(numeric) != float("inf")):
            return
        label_text = f"{{{labels}}}" if labels else ""
        if name not in defined_metrics:
            lines.append(f"# HELP {name} {help_text}")
            lines.append(f"# TYPE {name} gauge")
            defined_metrics.add(name)
        lines.append(f"{name}{label_text} {numeric:.12g}")

    for state, count in snapshot.get("outbox_counts", {}).items():
        if state in {"pending", "leased", "published"}:
            gauge(
                "iot_online_outbox_rows",
                "Transactional outbox rows by delivery state.",
                count,
                f'state="{state}"',
            )

    for state, age in snapshot.get("outbox_ages", {}).items():
        if state not in {"pending", "leased"}:
            continue
        available = age is not None
        gauge(
            "iot_online_outbox_oldest_age_seconds",
            "Age of the oldest outbox row in the selected delivery state.",
            age if available else 0,
            f'state="{state}"',
        )
        gauge(
            "iot_online_outbox_oldest_age_available",
            "Whether an oldest outbox row exists for the selected state.",
            1 if available else 0,
            f'state="{state}"',
        )

    scalar_metrics = (
        ("outbox_expired_leases", "Expired outbox leases."),
        ("redis_stream_entries", "Entries currently retained in the Redis event stream."),
        ("redis_pending_entries", "Redis consumer-group entries awaiting acknowledgement."),
        ("redis_dead_letter_entries", "Entries retained in the Redis dead-letter stream."),
        ("redis_stream_capacity", "Configured maximum length of the Redis event stream."),
        ("redis_consumer_count", "Number of consumers in the Redis consumer group."),
        ("redis_consumer_lag", "Redis consumer-group lag when supported by the Redis server."),
    )
    for key, help_text in scalar_metrics:
        value = snapshot.get(key)
        if value is not None:
            gauge(f"iot_online_{key}", help_text, value)

    group_exists = snapshot.get("redis_consumer_group_exists")
    if group_exists is not None:
        gauge(
            "iot_online_redis_consumer_group_exists",
            "Whether the configured Redis consumer group exists.",
            1 if group_exists else 0,
        )

    gauge(
        "iot_online_exporter_scrape_success",
        "Whether the most recent data collection succeeded.",
        1 if scrape_success else 0,
    )
    gauge(
        "iot_online_exporter_last_success_timestamp_seconds",
        "Unix timestamp of the most recent successful data collection; zero if none.",
        last_success_timestamp,
    )
    return "\n".join(lines) + "\n"


class PrometheusMetricsCache:
    """Thread-safe cached metrics snapshot refreshed independently of HTTP scrapes."""

    def __init__(self, collector: Callable[[], dict[str, Any]] = _collect_online_metrics) -> None:
        if not callable(collector):
            raise TypeError("collector must be callable")
        self._collector = collector
        self._lock = threading.Lock()
        self._snapshot: dict[str, Any] = {}
        self._scrape_success = False
        self._last_success_timestamp = 0.0

    def refresh(self) -> bool:
        """Refresh metrics; on failure retain the last data but mark the scrape unhealthy."""
        try:
            snapshot = self._collector()
            if not isinstance(snapshot, dict):
                raise TypeError("metrics collector must return a dictionary")
        except Exception as exc:  # noqa: BLE001 - expose state, never connection details
            with self._lock:
                self._scrape_success = False
            LOGGER.warning("Prometheus metrics collection failed error_type=%s", type(exc).__name__)
            return False
        with self._lock:
            self._snapshot = snapshot
            self._scrape_success = True
            self._last_success_timestamp = time.time()
        return True

    @property
    def healthy(self) -> bool:
        with self._lock:
            return self._scrape_success

    def render(self) -> str:
        with self._lock:
            snapshot = dict(self._snapshot)
            success = self._scrape_success
            last_success = self._last_success_timestamp
        return render_prometheus_metrics(
            snapshot,
            scrape_success=success,
            last_success_timestamp=last_success,
        )


def _make_request_handler(
    cache: PrometheusMetricsCache,
    bearer_token: str | None,
) -> type[BaseHTTPRequestHandler]:
    """Build an HTTP handler with constant-time optional Bearer authentication."""

    class MetricsHandler(BaseHTTPRequestHandler):
        server_version = "iot-online-exporter"
        sys_version = ""

        def _authorized(self) -> bool:
            if not bearer_token:
                return True
            header = self.headers.get("Authorization", "")
            expected = f"Bearer {bearer_token}"
            return hmac.compare_digest(header.encode("utf-8"), expected.encode("utf-8"))

        def _respond(
            self,
            status: int,
            body: bytes,
            content_type: str,
            extra_headers: dict[str, str] | None = None,
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            for name, value in (extra_headers or {}).items():
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler interface
            if not self._authorized():
                self.send_header("WWW-Authenticate", "Bearer")
                self._respond(401, b"unauthorized\n", "text/plain; charset=utf-8")
                return

            route = urlsplit(self.path).path
            if route == "/healthz":
                healthy = cache.healthy
                self._respond(
                    200 if healthy else 503,
                    b"ok\n" if healthy else b"unhealthy\n",
                    "text/plain; charset=utf-8",
                )
                return
            if route == "/metrics":
                payload = cache.render().encode("utf-8")
                self._respond(200, payload, "text/plain; version=0.0.4; charset=utf-8")
                return
            self._respond(404, b"not found\n", "text/plain; charset=utf-8")

        def log_message(self, format: str, *args: Any) -> None:
            # Do not log request headers, query strings, or authentication material.
            route = urlsplit(self.path).path
            LOGGER.info("metrics_http client=%s route=%s", self.client_address[0], route)

    return MetricsHandler


def main(argv: list[str] | None = None) -> int:
    """Run the Prometheus exporter with local-only defaults."""
    import argparse

    parser = argparse.ArgumentParser(
        prog="iot-integrity-online-exporter",
        description="Expose read-only online pipeline telemetry in Prometheus text format.",
    )
    parser.add_argument("--host", default=os.getenv("IOT_METRICS_BIND_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("IOT_METRICS_PORT", "9108")))
    parser.add_argument(
        "--refresh-seconds",
        type=int,
        default=int(os.getenv("IOT_METRICS_REFRESH_SECONDS", "15")),
    )
    args = parser.parse_args(argv)
    host = args.host.strip()
    if not host:
        parser.error("--host must be a non-empty bind address")
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    if args.refresh_seconds < 1:
        parser.error("--refresh-seconds must be positive")

    bearer_token = os.getenv("IOT_METRICS_BEARER_TOKEN", "").strip() or None
    if not _is_loopback_host(host) and not bearer_token:
        parser.error(
            "IOT_METRICS_BEARER_TOKEN is required when binding outside localhost"
        )
    if bearer_token is not None and len(bearer_token) < 32:
        parser.error("IOT_METRICS_BEARER_TOKEN must contain at least 32 characters")

    cache = PrometheusMetricsCache()
    cache.refresh()
    stop_event = threading.Event()

    def refresh_loop() -> None:
        while not stop_event.wait(args.refresh_seconds):
            cache.refresh()

    refresh_thread = threading.Thread(
        target=refresh_loop,
        name="iot-online-metrics-refresh",
        daemon=True,
    )
    refresh_thread.start()
    server_class: type[ThreadingHTTPServer] = ThreadingHTTPServer
    try:
        if ipaddress.ip_address(host).version == 6:
            class IPv6ThreadingHTTPServer(ThreadingHTTPServer):
                address_family = socket.AF_INET6

            server_class = IPv6ThreadingHTTPServer
    except ValueError:
        pass
    server = server_class(
        (host, args.port),
        _make_request_handler(cache, bearer_token),
    )
    server.daemon_threads = True
    LOGGER.info(
        "Prometheus exporter listening host=%s port=%s refresh_seconds=%s",
        host,
        args.port,
        args.refresh_seconds,
    )
    try:
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        LOGGER.info("Prometheus exporter stopping")
    finally:
        stop_event.set()
        server.server_close()
        refresh_thread.join(timeout=6)
    return 0


if __name__ == "__main__":  # pragma: no cover - exercised as an installed script
    raise SystemExit(main())
