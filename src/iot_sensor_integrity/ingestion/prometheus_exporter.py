"""Read-only Prometheus exporter for online ingestion and detection telemetry."""
from __future__ import annotations

import hmac
import ipaddress
import logging
import os
import socket
import threading
import time
from datetime import datetime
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
            "model_monitoring_reports": store.latest_monitoring_reports(limit=100),
            "trust_calibration_reports": store.trust_calibration_history(limit=1),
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

    model_reports = snapshot.get("model_monitoring_reports", [])
    alert_categories = {
        "missing_rate",
        "feature_drift",
        "anomaly_rate",
        "inference_latency_p95",
    }
    labelled_metric_names = {
        "precision",
        "recall",
        "f1",
        "accuracy",
        "specificity",
        "false_positive_rate",
        "balanced_accuracy",
    }

    def escape_label(value: Any) -> str:
        return str(value).replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')

    for report in model_reports:
        model_name = escape_label(report["model_name"])
        model_version = escape_label(report["model_version"])
        model_labels = f'model_name="{model_name}",model_version="{model_version}"'
        gauge(
            "iot_model_monitor_latest_sample_count",
            "Sample count in the latest persisted monitoring window.",
            report["sample_count"],
            model_labels,
        )
        gauge(
            "iot_model_monitor_latest_anomaly_rate",
            "Positive prediction rate in the latest persisted monitoring window.",
            report["anomaly_rate"],
            model_labels,
        )
        gauge(
            "iot_model_monitor_latest_latency_p50_ms",
            "p50 inference latency in milliseconds in the latest monitoring window.",
            report["latency_p50_ms"],
            model_labels,
        )
        gauge(
            "iot_model_monitor_latest_latency_p95_ms",
            "p95 inference latency in milliseconds in the latest monitoring window.",
            report["latency_p95_ms"],
            model_labels,
        )
        observed_at = datetime.fromisoformat(
            str(report["observed_at"]).replace("Z", "+00:00")
        )
        gauge(
            "iot_model_monitor_latest_snapshot_age_seconds",
            "Age of the latest persisted monitoring window.",
            max(0.0, time.time() - observed_at.timestamp()),
            model_labels,
        )

        missing_values = [
            float(value)
            for value in report.get("missing_rates", {}).values()
            if isinstance(value, (int, float)) and not isinstance(value, bool)
        ]
        gauge(
            "iot_model_monitor_mean_missing_rate",
            "Mean feature missing rate in the latest monitoring window.",
            sum(missing_values) / len(missing_values) if missing_values else 0,
            model_labels,
        )
        gauge(
            "iot_model_monitor_mean_missing_rate_available",
            "Whether the latest monitoring window contains feature missing-rate values.",
            1 if missing_values else 0,
            model_labels,
        )

        psi_values = [
            float(value)
            for value in report.get("psi_by_feature", {}).values()
            if isinstance(value, (int, float))
            and not isinstance(value, bool)
            and value >= 0
        ]
        gauge(
            "iot_model_monitor_max_feature_psi",
            "Maximum feature PSI in the latest monitoring window.",
            max(psi_values) if psi_values else 0,
            model_labels,
        )
        gauge(
            "iot_model_monitor_max_feature_psi_available",
            "Whether a finite feature PSI value is available in the latest monitoring window.",
            1 if psi_values else 0,
            model_labels,
        )

        alerts = report.get("alerts", [])
        gauge(
            "iot_model_monitor_active_alerts",
            "Number of active alerts in the latest monitoring window.",
            len(alerts),
            model_labels,
        )
        categories: dict[str, int] = {}
        for alert in alerts:
            category = str(alert).split(":", 1)[0]
            category = category if category in alert_categories else "other"
            categories[category] = categories.get(category, 0) + 1
        for category in sorted(alert_categories | {"other"}):
            gauge(
                "iot_model_monitor_alerts_by_category",
                "Active alerts by fixed alert category in the latest monitoring window.",
                categories.get(category, 0),
                f'{model_labels},category="{category}"',
            )

        labelled = report.get("labelled_metrics")
        if isinstance(labelled, dict):
            for metric_name in sorted(labelled_metric_names):
                value = labelled.get(metric_name)
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    gauge(
                        f"iot_model_monitor_labelled_{metric_name}",
                        f"Latest trusted labelled quality metric: {metric_name}.",
                        value,
                        model_labels,
                    )

    trust_reports = snapshot.get("trust_calibration_reports", [])
    trust_statuses = ("ok", "alert", "insufficient_samples")
    trust_categories = (
        "calibration:brier_degradation",
        "calibration:log_loss_degradation",
        "calibration:expected_calibration_error",
        "decision:false_accept_rate",
        "decision:trusted_recall_drop",
        "insufficient_samples_or_class_support",
    )
    if trust_reports:
        report = trust_reports[0]
        if isinstance(report, dict) and report.get("status") in trust_statuses:
            status = str(report["status"])
            gauge(
                "iot_trust_calibration_latest_window_present",
                "Whether a persisted Trust Calibration evaluation window is available.",
                1,
            )
            for selected_status in trust_statuses:
                gauge(
                    "iot_trust_calibration_latest_window_status",
                    "One-hot status of the latest persisted Trust Calibration evaluation window.",
                    1 if selected_status == status else 0,
                    f'status="{selected_status}"',
                )
            gauge(
                "iot_trust_calibration_latest_sample_count",
                "Sample count in the latest persisted Trust Calibration evaluation window.",
                report.get("sample_count", 0),
            )
            gauge(
                "iot_trust_calibration_latest_trusted_label_count",
                "Trusted label count in the latest persisted Trust Calibration evaluation window.",
                report.get("trusted_label_count", 0),
            )
            gauge(
                "iot_trust_calibration_latest_untrusted_label_count",
                "Untrusted label count in the latest persisted Trust Calibration evaluation window.",
                report.get("untrusted_label_count", 0),
            )
            observed_at = datetime.fromisoformat(
                str(report["observed_at"]).replace("Z", "+00:00")
            )
            gauge(
                "iot_trust_calibration_latest_window_timestamp_seconds",
                "Unix timestamp of the latest persisted Trust Calibration evaluation window.",
                observed_at.timestamp(),
            )
            gauge(
                "iot_trust_calibration_latest_window_age_seconds",
                "Age of the latest persisted Trust Calibration evaluation window.",
                max(0.0, time.time() - observed_at.timestamp()),
            )

            window_metrics = report.get("window_metrics", {})
            metric_names = (
                "brier_score",
                "log_loss",
                "expected_calibration_error",
                "maximum_calibration_error",
                "false_accept_rate",
                "trusted_recall",
            )
            if not isinstance(window_metrics, dict):
                window_metrics = {}
            for metric_name in metric_names:
                raw_value = window_metrics.get(metric_name)
                available = (
                    isinstance(raw_value, (int, float))
                    and not isinstance(raw_value, bool)
                    and float(raw_value) == float(raw_value)
                    and abs(float(raw_value)) != float("inf")
                )
                gauge(
                    f"iot_trust_calibration_latest_{metric_name}_available",
                    f"Whether {metric_name} is available in the latest Trust Calibration window.",
                    1 if available else 0,
                )
                if available:
                    gauge(
                        f"iot_trust_calibration_latest_{metric_name}",
                        f"{metric_name} in the latest persisted Trust Calibration window.",
                        float(raw_value),
                    )

            alerts = report.get("alerts", [])
            if not isinstance(alerts, (list, tuple)):
                alerts = []
            gauge(
                "iot_trust_calibration_latest_alert_count",
                "Number of alerts in the latest persisted Trust Calibration evaluation window.",
                len(alerts),
            )
            active_alerts = {str(item) for item in alerts}
            for category in trust_categories:
                gauge(
                    "iot_trust_calibration_latest_alerts",
                    "Latest Trust Calibration alerts by fixed, bounded alert category.",
                    1 if category in active_alerts else 0,
                    f'category="{category.replace(":", "_")}"',
                )
    else:
        gauge(
            "iot_trust_calibration_latest_window_present",
            "Whether a persisted Trust Calibration evaluation window is available.",
            0,
        )
        for selected_status in trust_statuses:
            gauge(
                "iot_trust_calibration_latest_window_status",
                "One-hot status of the latest persisted Trust Calibration evaluation window.",
                0,
                f'status="{selected_status}"',
            )
        gauge(
            "iot_trust_calibration_latest_alert_count",
            "Number of alerts in the latest persisted Trust Calibration evaluation window.",
            0,
        )
        for category in trust_categories:
            gauge(
                "iot_trust_calibration_latest_alerts",
                "Latest Trust Calibration alerts by fixed, bounded alert category.",
                0,
                f'category="{category.replace(":", "_")}"',
            )

    gauge(
        "iot_model_monitor_versions_exported",
        "Number of latest model-version monitoring snapshots included in this scrape.",
        len(model_reports),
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
                self._respond(
                    401,
                    b"unauthorized\n",
                    "text/plain; charset=utf-8",
                    extra_headers={"WWW-Authenticate": "Bearer"},
                )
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
