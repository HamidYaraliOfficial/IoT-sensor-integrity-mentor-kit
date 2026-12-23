"""Tests for safe, sequential multi-worker device-key reload operations."""
from __future__ import annotations

import json
import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from iot_sensor_integrity.security.key_reload import (
    BEARER_TOKEN_ENV,
    RELOAD_PATH,
    _positive_timeout,
    main,
    parse_worker_urls,
    reload_workers,
)


class FakeResponse:
    def __init__(self, payload: dict, status: int = 200) -> None:
        self.status = status
        self._body = json.dumps(payload).encode("utf-8")

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *_args) -> None:
        return None

    def read(self, size: int = -1) -> bytes:
        return self._body[:size]


def _endpoint(host: str) -> str:
    return f"https://{host}{RELOAD_PATH}"


def _success(request_id: str = "request-123") -> dict:
    return {
        "status": "reloaded",
        "scope": "this_api_process",
        "request_id": request_id,
    }


def test_worker_url_parser_accepts_tls_and_loopback_http() -> None:
    endpoints = parse_worker_urls(
        json.dumps(
            [
                _endpoint("worker-1.internal"),
                "http://127.0.0.1:8000" + RELOAD_PATH,
            ]
        )
    )
    assert endpoints[0] == _endpoint("worker-1.internal")
    assert endpoints[1].startswith("http://127.0.0.1:8000")


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://worker-1.internal" + RELOAD_PATH,
        "https://user:password@worker-1.internal" + RELOAD_PATH,
        _endpoint("worker-1.internal") + "?token=secret",
        "https://worker-1.internal/unprotected",
        "https://worker-1.internal" + RELOAD_PATH + "#fragment",
    ],
)
def test_worker_url_parser_rejects_unsafe_or_ambiguous_endpoints(
    endpoint: str,
) -> None:
    with pytest.raises(ValueError):
        parse_worker_urls(json.dumps([endpoint]))


def test_worker_url_parser_rejects_duplicates_and_empty_lists() -> None:
    endpoint = _endpoint("worker-1.internal")
    with pytest.raises(ValueError, match="duplicate"):
        parse_worker_urls(json.dumps([endpoint, endpoint]))
    with pytest.raises(ValueError, match="non-empty"):
        parse_worker_urls("[]")


def test_timeout_must_be_finite_and_bounded() -> None:
    assert _positive_timeout(10) == 10.0
    for value in (0, -1, float("inf"), float("nan"), 301):
        with pytest.raises(ValueError):
            _positive_timeout(value)


def test_reload_workers_runs_sequentially_and_verifies_each_process_scope() -> None:
    calls: list[str] = []

    def opener(request, *, timeout, context):
        assert request.get_method() == "POST"
        assert request.data == b"{}"
        assert request.get_header("Authorization") == "Bearer private-test-token"
        assert timeout == 7.0
        assert context is not None
        calls.append(request.full_url)
        return FakeResponse(_success(f"request-{len(calls)}"))

    endpoints = [_endpoint("worker-1.internal"), _endpoint("worker-2.internal")]
    results = reload_workers(
        endpoints,
        "private-test-token",
        timeout_seconds=7,
        opener=opener,
    )

    assert calls == endpoints
    assert len(results) == 2
    assert all(result.success for result in results)
    assert [result.request_id for result in results] == ["request-1", "request-2"]
    assert "private-test-token" not in repr(results)


def test_reload_workers_continues_after_one_worker_fails() -> None:
    calls: list[str] = []

    def opener(request, *, timeout, context):
        calls.append(request.full_url)
        if len(calls) == 1:
            raise urllib.error.HTTPError(
                request.full_url, 503, "unavailable", hdrs=None, fp=None
            )
        return FakeResponse(_success())

    results = reload_workers(
        [_endpoint("worker-1.internal"), _endpoint("worker-2.internal")],
        "private-test-token",
        opener=opener,
    )

    assert len(calls) == 2
    assert [result.success for result in results] == [False, True]
    assert results[0].reason == "http_503"


def test_reload_workers_rejects_a_load_balancer_scope_response() -> None:
    def opener(_request, *, timeout, context):
        return FakeResponse(
            {"status": "reloaded", "scope": "load_balancer", "request_id": "id"}
        )

    results = reload_workers(
        [_endpoint("worker-1.internal")],
        "private-test-token",
        opener=opener,
    )
    assert results[0].success is False
    assert results[0].reason == "unexpected_reload_response"


def test_reload_workers_rejects_redirects_without_following_them() -> None:
    requests: list[str] = []

    class RedirectHandler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            requests.append(self.path)
            self.send_response(302)
            self.send_header("Location", "/redirect-target")
            self.end_headers()

        def do_GET(self) -> None:
            requests.append("GET " + self.path)
            body = json.dumps(_success("redirected")).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, _format: str, *_args) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), RedirectHandler)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        endpoint = f"http://127.0.0.1:{server.server_port}{RELOAD_PATH}"
        results = reload_workers([endpoint], "private-test-token")
        assert results[0].success is False
        assert results[0].status_code == 302
        assert results[0].reason == "http_302"
        assert requests == [RELOAD_PATH]
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=3)


def test_reload_workers_does_not_send_without_a_bearer_token() -> None:
    calls = 0

    def opener(_request, **_kwargs):
        nonlocal calls
        calls += 1
        raise AssertionError("network must not be used")

    with pytest.raises(ValueError, match=BEARER_TOKEN_ENV):
        reload_workers([_endpoint("worker-1.internal")], " ", opener=opener)
    assert calls == 0


def test_cli_dry_run_validates_targets_without_requiring_token(
    monkeypatch, capsys
) -> None:
    monkeypatch.setenv(
        "IOT_DEVICE_KEY_RELOAD_WORKER_URLS_JSON",
        json.dumps([_endpoint("worker-1.internal"), _endpoint("worker-2.internal")]),
    )
    monkeypatch.delenv(BEARER_TOKEN_ENV, raising=False)

    assert main(["--dry-run"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["status"] == "validated"
    assert output["worker_count"] == 2
    assert output["requests_sent"] == 0


def test_cli_returns_nonzero_when_no_worker_was_confirmed(
    monkeypatch, capsys
) -> None:
    monkeypatch.setenv(
        "IOT_DEVICE_KEY_RELOAD_WORKER_URLS_JSON",
        json.dumps([_endpoint("worker-1.internal")]),
    )
    monkeypatch.setenv(BEARER_TOKEN_ENV, "private-test-token")
    monkeypatch.setattr(
        "iot_sensor_integrity.security.key_reload.reload_workers",
        lambda *_args, **_kwargs: [],
    )

    assert main([]) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["status"] == "incomplete"
    assert output["workers_total"] == 0
