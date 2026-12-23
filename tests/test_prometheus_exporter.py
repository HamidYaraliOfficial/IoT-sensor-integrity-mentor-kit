"""Security and exposition tests for the standalone Prometheus exporter."""
from __future__ import annotations

from http.server import ThreadingHTTPServer
import sys
import threading
import urllib.error
import urllib.request
from types import SimpleNamespace

import pytest

from iot_sensor_integrity.ingestion import prometheus_exporter as exporter


def _snapshot() -> dict:
    return {
        "outbox_counts": {"pending": 3, "leased": 2, "published": 10},
        "outbox_ages": {"pending": 12.5, "leased": None},
        "outbox_expired_leases": 1,
        "redis_stream_entries": 5,
        "redis_pending_entries": 4,
        "redis_consumer_lag": 2,
        "redis_consumer_count": 2,
        "redis_consumer_group_exists": True,
        "redis_dead_letter_entries": 0,
        "redis_stream_capacity": 100,
        "model_monitoring_reports": [],
        "trust_calibration_reports": [],
    }


def test_prometheus_render_emits_one_help_and_type_per_metric() -> None:
    rendered = exporter.render_prometheus_metrics(
        _snapshot(),
        scrape_success=True,
        last_success_timestamp=1_700_000_000.0,
    )
    assert rendered.count("# HELP iot_online_outbox_rows ") == 1
    assert rendered.count("# TYPE iot_online_outbox_rows gauge") == 1
    assert 'iot_online_outbox_rows{state="pending"} 3' in rendered
    assert 'iot_online_outbox_rows{state="leased"} 2' in rendered
    assert 'iot_online_outbox_oldest_age_seconds{state="pending"} 12.5' in rendered
    assert 'iot_online_outbox_oldest_age_available{state="leased"} 0' in rendered
    assert "iot_online_outbox_expired_leases 1" in rendered
    assert "iot_online_redis_pending_entries 4" in rendered
    assert "iot_online_redis_consumer_lag 2" in rendered
    assert "iot_online_redis_dead_letter_entries 0" in rendered
    assert "iot_online_redis_consumer_group_exists 1" in rendered
    assert "iot_online_exporter_scrape_success 1" in rendered
    assert "device_id" not in rendered
    assert "sensor_id" not in rendered


def test_prometheus_renderer_omits_unknown_lag_and_never_emits_nan() -> None:
    snapshot = _snapshot()
    snapshot["redis_consumer_lag"] = None
    snapshot["outbox_counts"]["pending"] = float("nan")
    rendered = exporter.render_prometheus_metrics(
        snapshot,
        scrape_success=False,
        last_success_timestamp=0,
    )
    assert "iot_online_redis_consumer_lag" not in rendered
    assert "nan" not in rendered.lower()
    assert "iot_online_exporter_scrape_success 0" in rendered


def test_metrics_cache_retains_last_snapshot_but_marks_failed_refresh_unhealthy() -> None:
    attempts = 0

    def collector():
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return _snapshot()
        raise ConnectionError("secret-hostname-and-credential-must-not-leak")

    cache = exporter.PrometheusMetricsCache(collector)
    assert cache.refresh() is True
    assert cache.healthy is True
    assert cache.refresh() is False
    assert cache.healthy is False
    rendered = cache.render()
    assert 'iot_online_outbox_rows{state="pending"} 3' in rendered
    assert "iot_online_exporter_scrape_success 0" in rendered
    assert "credential" not in rendered
    assert "secret-hostname" not in rendered


def test_metrics_collector_reads_postgres_and_redis_and_closes_connections(monkeypatch) -> None:
    created = {}

    class FakeStore:
        def __init__(self, url):
            created["postgres_url"] = url
            self.closed = False

        def health_check(self):
            return {"status": "ok"}

        def outbox_count(self, state):
            return {"pending": 3, "leased": 2, "published": 10}[state]

        def outbox_oldest_age_seconds(self, state):
            return {"pending": 12.5, "leased": None}[state]

        def outbox_expired_lease_count(self):
            return 1

        def latest_monitoring_reports(self, *, limit):
            assert limit == 100
            return []

        def trust_calibration_history(self, *, limit):
            assert limit == 1
            return []

        def close(self):
            self.closed = True

    class FakeClient:
        def __init__(self):
            self.closed = False

        def ping(self):
            return True

        def close(self):
            self.closed = True

    class FakeQueue:
        def __init__(self, client):
            assert client is fake_client

        def status_snapshot(self):
            return {
                "stream_entries": 5,
                "pending_entries": 4,
                "consumer_lag": 2,
                "consumer_count": 2,
                "consumer_group_exists": True,
                "dead_letter_entries": 0,
                "max_stream_length": 100,
            }

    fake_store = FakeStore("postgresql://runtime/db")
    fake_client = FakeClient()
    monkeypatch.setattr(exporter, "PostgresStore", lambda url: fake_store)
    monkeypatch.setattr(exporter, "_create_queue", FakeQueue)
    monkeypatch.setenv("IOT_POSTGRES_URL", "postgresql://runtime/db")
    monkeypatch.setenv("IOT_REDIS_URL", "redis://redis/db")
    monkeypatch.setitem(
        sys.modules,
        "redis",
        SimpleNamespace(
            Redis=SimpleNamespace(
                from_url=lambda url, **kwargs: (
                    created.update(redis_url=url, redis_kwargs=kwargs) or fake_client
                )
            )
        ),
    )

    snapshot = exporter._collect_online_metrics()
    assert snapshot == _snapshot()
    assert created["postgres_url"] == "postgresql://runtime/db"
    assert created["redis_url"] == "redis://redis/db"
    assert created["redis_kwargs"]["decode_responses"] is True
    assert fake_store.closed is True
    assert fake_client.closed is True


def test_non_loopback_bind_requires_bearer_token(monkeypatch, capsys) -> None:
    monkeypatch.delenv("IOT_METRICS_BEARER_TOKEN", raising=False)
    with pytest.raises(SystemExit) as error:
        exporter.main(["--host", "0.0.0.0"])
    assert error.value.code == 2
    assert "IOT_METRICS_BEARER_TOKEN is required" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("host", "expected"),
    [
        ("127.0.0.1", True),
        ("::1", True),
        ("localhost", True),
        ("0.0.0.0", False),
        ("192.0.2.10", False),
        ("metrics.internal.example", False),
    ],
)
def test_loopback_host_detection(host: str, expected: bool) -> None:
    assert exporter._is_loopback_host(host) is expected


def test_http_exporter_auth_health_and_metrics_routes() -> None:
    cache = exporter.PrometheusMetricsCache(lambda: _snapshot())
    assert cache.refresh()
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        exporter._make_request_handler(cache, "test-bearer-secret"),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    try:
        with pytest.raises(urllib.error.HTTPError) as unauthorized:
            urllib.request.urlopen(f"{base_url}/metrics", timeout=3)
        assert unauthorized.value.code == 401
        assert unauthorized.value.headers["WWW-Authenticate"] == "Bearer"

        request = urllib.request.Request(
            f"{base_url}/healthz",
            headers={"Authorization": "Bearer test-bearer-secret"},
        )
        with urllib.request.urlopen(request, timeout=3) as response:
            assert response.status == 200
            assert response.read() == b"ok\n"

        request = urllib.request.Request(
            f"{base_url}/metrics",
            headers={"Authorization": "Bearer test-bearer-secret"},
        )
        with urllib.request.urlopen(request, timeout=3) as response:
            body = response.read().decode("utf-8")
            assert response.status == 200
            assert "text/plain; version=0.0.4" in response.headers["Content-Type"]
            assert 'iot_online_outbox_rows{state="pending"} 3' in body

        request = urllib.request.Request(
            f"{base_url}/unknown",
            headers={"Authorization": "Bearer test-bearer-secret"},
        )
        with pytest.raises(urllib.error.HTTPError) as missing:
            urllib.request.urlopen(request, timeout=3)
        assert missing.value.code == 404
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
        assert not thread.is_alive()


def test_http_health_endpoint_reports_failed_initial_collection() -> None:
    cache = exporter.PrometheusMetricsCache(
        lambda: (_ for _ in ()).throw(ConnectionError("database unavailable"))
    )
    assert cache.refresh() is False
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        exporter._make_request_handler(cache, None),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with pytest.raises(urllib.error.HTTPError) as response:
            urllib.request.urlopen(
                f"http://127.0.0.1:{server.server_port}/healthz",
                timeout=3,
            )
        assert response.value.code == 503
        assert response.value.read() == b"unhealthy\n"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_non_loopback_bind_rejects_short_bearer_token(monkeypatch, capsys) -> None:
    monkeypatch.setenv("IOT_METRICS_BEARER_TOKEN", "too-short-token")
    with pytest.raises(SystemExit) as error:
        exporter.main(["--host", "0.0.0.0"])
    assert error.value.code == 2
    assert "at least 32 characters" in capsys.readouterr().err


def test_prometheus_render_exports_bounded_trust_calibration_metrics() -> None:
    snapshot = _snapshot()
    snapshot["trust_calibration_reports"] = [
        {
            "model_name": "sensor-trust",
            "model_version": "1.0.0",
            "policy_sha256": "a" * 64,
            "dataset_fingerprint": "b" * 64,
            "label_policy_fingerprint": "c" * 64,
            "window_id": "window-sensitive-id",
            "observed_at": "2026-12-22T12:00:00+00:00",
            "sample_count": 40,
            "trusted_label_count": 20,
            "untrusted_label_count": 20,
            "status": "alert",
            "window_metrics": {
                "brier_score": 0.20,
                "log_loss": 0.55,
                "expected_calibration_error": 0.25,
                "maximum_calibration_error": 0.4,
                "false_accept_rate": 0.10,
                "trusted_recall": 0.80,
            },
            "alerts": [
                "calibration:brier_degradation",
                "decision:false_accept_rate",
                "private_sensor_name:secret-id",
            ],
        }
    ]
    rendered = exporter.render_prometheus_metrics(
        snapshot,
        scrape_success=True,
        last_success_timestamp=1_700_000_000.0,
    )
    assert 'iot_trust_calibration_latest_window_present 1' in rendered
    assert 'iot_trust_calibration_latest_window_status{status="alert"} 1' in rendered
    assert 'iot_trust_calibration_latest_window_status{status="ok"} 0' in rendered
    assert 'iot_trust_calibration_latest_brier_score 0.2' in rendered
    assert 'iot_trust_calibration_latest_log_loss 0.55' in rendered
    assert 'iot_trust_calibration_latest_expected_calibration_error 0.25' in rendered
    assert 'iot_trust_calibration_latest_false_accept_rate 0.1' in rendered
    assert 'iot_trust_calibration_latest_trusted_recall 0.8' in rendered
    assert 'category="calibration_brier_degradation"} 1' in rendered
    assert 'category="decision_false_accept_rate"} 1' in rendered
    assert "private_sensor_name" not in rendered
    assert "window-sensitive-id" not in rendered
    assert "policy_sha256" not in rendered
    assert '"model_name"' not in rendered


def test_prometheus_render_distinguishes_insufficient_samples_without_fake_metrics() -> None:
    snapshot = _snapshot()
    snapshot["trust_calibration_reports"] = [
        {
            "status": "insufficient_samples",
            "observed_at": "2026-12-22T12:00:00+00:00",
            "sample_count": 3,
            "trusted_label_count": 2,
            "untrusted_label_count": 1,
            "window_metrics": {},
            "alerts": ["insufficient_samples_or_class_support"],
        }
    ]
    rendered = exporter.render_prometheus_metrics(
        snapshot,
        scrape_success=True,
        last_success_timestamp=1_700_000_000.0,
    )
    assert 'iot_trust_calibration_latest_window_status{status="insufficient_samples"} 1' in rendered
    assert "iot_trust_calibration_latest_brier_score " not in rendered
    assert "iot_trust_calibration_latest_brier_score_available 0" in rendered
    assert 'category="insufficient_samples_or_class_support"} 1' in rendered


def test_prometheus_render_reports_no_trust_calibration_window() -> None:
    rendered = exporter.render_prometheus_metrics(
        _snapshot(),
        scrape_success=True,
        last_success_timestamp=1_700_000_000.0,
    )
    assert "iot_trust_calibration_latest_window_present 0" in rendered
    assert 'iot_trust_calibration_latest_window_status{status="ok"} 0' in rendered
    assert "iot_trust_calibration_latest_alert_count 0" in rendered


def test_prometheus_render_exports_model_health_without_feature_labels() -> None:
    snapshot = _snapshot()
    snapshot["model_monitoring_reports"] = [
        {
            "model_name": 'sensor"detector\nalpha',
            "model_version": "v1.2.0",
            "observed_at": "2026-12-22T12:00:00+00:00",
            "sample_count": 250,
            "anomaly_rate": 0.12,
            "latency_p50_ms": 8.5,
            "latency_p95_ms": 24.0,
            "missing_rates": {"temperature_z": 0.1, "pressure_delta": 0.2},
            "psi_by_feature": {"temperature_z": 0.3, "pressure_delta": None},
            "alerts": ["feature_drift:temperature_z", "missing_rate:pressure_delta"],
            "labelled_metrics": {
                "precision": 0.91,
                "recall": 0.82,
                "private_metric": 999,
            },
        }
    ]
    rendered = exporter.render_prometheus_metrics(
        snapshot,
        scrape_success=True,
        last_success_timestamp=1_700_000_000.0,
    )
    assert 'iot_model_monitor_latest_sample_count{model_name="sensor\\"detector\\nalpha",model_version="v1.2.0"} 250' in rendered
    assert "iot_model_monitor_latest_anomaly_rate" in rendered
    assert "iot_model_monitor_latest_latency_p95_ms" in rendered
    assert "iot_model_monitor_mean_missing_rate" in rendered
    assert 'iot_model_monitor_max_feature_psi{model_name="sensor\\"detector\\nalpha",model_version="v1.2.0"} 0.3' in rendered
    assert "iot_model_monitor_active_alerts" in rendered
    assert 'category="feature_drift"} 1' in rendered
    assert 'category="missing_rate"} 1' in rendered
    assert "iot_model_monitor_labelled_precision" in rendered
    assert "iot_model_monitor_labelled_recall" in rendered
    assert "private_metric" not in rendered
    assert "temperature_z" not in rendered
    assert "pressure_delta" not in rendered
    assert rendered.count("# HELP iot_model_monitor_alerts_by_category ") == 1
