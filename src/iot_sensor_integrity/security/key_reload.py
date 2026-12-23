"""Coordinated device-key reload client for multi-process API deployments."""
from __future__ import annotations

import argparse
import ipaddress
import json
import math
import os
import ssl
import sys
import urllib.error
import urllib.request
from urllib.request import HTTPRedirectHandler
from dataclasses import asdict, dataclass
from typing import Any, Callable
from urllib.parse import urlsplit

RELOAD_PATH = "/api/v1/admin/device-keys/reload"
WORKER_URLS_ENV = "IOT_DEVICE_KEY_RELOAD_WORKER_URLS_JSON"
BEARER_TOKEN_ENV = "IOT_DEVICE_KEY_RELOAD_BEARER_TOKEN"
TIMEOUT_ENV = "IOT_DEVICE_KEY_RELOAD_TIMEOUT_SECONDS"
CA_BUNDLE_ENV = "IOT_DEVICE_KEY_RELOAD_CA_BUNDLE"
MAX_WORKERS = 128
MAX_RESPONSE_BYTES = 64 * 1024


class _RejectRedirectHandler(HTTPRedirectHandler):
    """Refuse redirects so a worker cannot redirect an operator Bearer token."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None


@dataclass(frozen=True)
class WorkerReloadResult:
    """Credential-free outcome for one directly addressed API process."""

    endpoint: str
    success: bool
    status_code: int | None
    reason: str
    request_id: str | None = None


def _validate_endpoint(value: str) -> str:
    """Validate a direct worker URL without allowing credentials or URL tricks."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("worker URLs must be non-empty strings")
    endpoint = value.strip()
    try:
        parsed = urlsplit(endpoint)
        _ = parsed.port
    except ValueError as exc:
        raise ValueError("worker URL is malformed") from exc

    hostname = parsed.hostname
    if parsed.scheme not in {"https", "http"} or not hostname:
        raise ValueError("worker URL must be an absolute HTTP(S) URL")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("worker URL must not contain embedded credentials")
    if parsed.query or parsed.fragment:
        raise ValueError("worker URL must not contain a query string or fragment")
    if parsed.path != RELOAD_PATH:
        raise ValueError(f"worker URL path must be exactly {RELOAD_PATH}")

    if parsed.scheme == "http":
        try:
            loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            loopback = hostname.lower().rstrip(".") == "localhost"
        if not loopback:
            raise ValueError("plain HTTP is permitted only for loopback test workers")
    return endpoint


def parse_worker_urls(raw: str) -> list[str]:
    """Parse and validate a JSON array of unique, direct worker endpoint URLs."""
    try:
        payload = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError(f"{WORKER_URLS_ENV} must contain a JSON array") from exc
    if not isinstance(payload, list) or not payload:
        raise ValueError(f"{WORKER_URLS_ENV} must be a non-empty JSON array")
    if len(payload) > MAX_WORKERS:
        raise ValueError(f"at most {MAX_WORKERS} worker URLs may be configured")

    endpoints = [_validate_endpoint(item) for item in payload]
    normalized: set[tuple[str, str, int | None, str]] = set()
    for endpoint in endpoints:
        parsed = urlsplit(endpoint)
        key = (
            parsed.scheme.lower(),
            (parsed.hostname or "").lower(),
            parsed.port,
            parsed.path,
        )
        if key in normalized:
            raise ValueError("worker URL list contains a duplicate endpoint")
        normalized.add(key)
    return endpoints


def _endpoint_label(endpoint: str) -> str:
    parsed = urlsplit(endpoint)
    host = parsed.hostname or "unknown"
    if parsed.port is not None:
        host = f"{host}:{parsed.port}"
    return host


def _positive_timeout(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("timeout must be a number of seconds")
    timeout = float(value)
    if not math.isfinite(timeout) or timeout <= 0 or timeout > 300:
        raise ValueError("timeout must be greater than 0 and no more than 300 seconds")
    return timeout


def reload_workers(
    worker_urls: list[str],
    bearer_token: str,
    *,
    timeout_seconds: float = 10.0,
    ca_bundle: str | None = None,
    opener: Callable[..., Any] | None = None,
) -> list[WorkerReloadResult]:
    """Reload each directly addressed API process sequentially.

    The caller must pass worker URLs, not a load-balanced service URL. The
    bearer token is used only in the Authorization header and is never returned
    in results or included in error messages.
    """
    if not isinstance(bearer_token, str) or not bearer_token.strip():
        raise ValueError(f"{BEARER_TOKEN_ENV} must be configured")
    timeout = _positive_timeout(timeout_seconds)
    endpoints = [_validate_endpoint(url) for url in worker_urls]
    if not endpoints:
        raise ValueError("at least one worker URL is required")
    if len(endpoints) > MAX_WORKERS:
        raise ValueError(f"at most {MAX_WORKERS} worker URLs may be configured")

    context = (
        ssl.create_default_context(cafile=ca_bundle or None)
        if any(urlsplit(url).scheme == "https" for url in endpoints)
        else None
    )
    if opener is None:
        handlers: list[Any] = [_RejectRedirectHandler()]
        if context is not None:
            handlers.append(urllib.request.HTTPSHandler(context=context))
        send = urllib.request.build_opener(*handlers).open
        send_kwargs = {"timeout": timeout}
    else:
        send = opener
        send_kwargs = {"timeout": timeout, "context": context}
    results: list[WorkerReloadResult] = []

    for endpoint in endpoints:
        label = _endpoint_label(endpoint)
        request = urllib.request.Request(
            endpoint,
            data=b"{}",
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {bearer_token.strip()}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with send(request, **send_kwargs) as response:
                status_code = int(response.status)
                body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                results.append(
                    WorkerReloadResult(label, False, status_code, "response_too_large")
                )
                continue
            if not 200 <= status_code < 300:
                results.append(
                    WorkerReloadResult(label, False, status_code, f"http_{status_code}")
                )
                continue
            try:
                payload = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                results.append(
                    WorkerReloadResult(label, False, status_code, "invalid_json_response")
                )
                continue
            if (
                not isinstance(payload, dict)
                or payload.get("status") != "reloaded"
                or payload.get("scope") != "this_api_process"
                or not isinstance(payload.get("request_id"), str)
                or not payload["request_id"].strip()
            ):
                results.append(
                    WorkerReloadResult(label, False, status_code, "unexpected_reload_response")
                )
                continue
            results.append(
                WorkerReloadResult(
                    label,
                    True,
                    status_code,
                    "reloaded",
                    payload["request_id"],
                )
            )
        except urllib.error.HTTPError as exc:
            try:
                exc.close()
            except Exception:  # noqa: BLE001 - response cleanup must not hide the result
                pass
            results.append(WorkerReloadResult(label, False, exc.code, f"http_{exc.code}"))
        except (urllib.error.URLError, TimeoutError, OSError, ssl.SSLError) as exc:
            reason = "tls_or_transport_error"
            if isinstance(exc, TimeoutError):
                reason = "timeout"
            results.append(WorkerReloadResult(label, False, None, reason))
        except Exception as exc:  # noqa: BLE001 - keep credentials and response data private
            results.append(
                WorkerReloadResult(label, False, None, f"client_error_{type(exc).__name__}")
            )
    return results


def main(argv: list[str] | None = None) -> int:
    """Run the environment-configured multi-worker key reload operation."""
    parser = argparse.ArgumentParser(
        prog="iot-integrity-reload-device-keys",
        description=(
            "Reload device keys on each directly addressed API worker. "
            "The bearer token is read from the environment, never command-line arguments."
        ),
    )
    parser.add_argument("--timeout-seconds", type=float, default=None)
    parser.add_argument("--ca-bundle", default=None)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="validate and list worker endpoints without sending requests",
    )
    args = parser.parse_args(argv)

    try:
        raw_urls = os.getenv(WORKER_URLS_ENV, "")
        endpoints = parse_worker_urls(raw_urls)
        timeout_raw = (
            args.timeout_seconds
            if args.timeout_seconds is not None
            else float(os.getenv(TIMEOUT_ENV, "10"))
        )
        timeout = _positive_timeout(timeout_raw)
        ca_bundle = args.ca_bundle or os.getenv(CA_BUNDLE_ENV) or None

        if args.dry_run:
            report = {
                "status": "validated",
                "worker_count": len(endpoints),
                "workers": [_endpoint_label(url) for url in endpoints],
                "requests_sent": 0,
            }
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0

        token = os.getenv(BEARER_TOKEN_ENV, "")
        results = reload_workers(
            endpoints,
            token,
            timeout_seconds=timeout,
            ca_bundle=ca_bundle,
        )
        succeeded = sum(result.success for result in results)
        complete = bool(results) and succeeded == len(results)
        report = {
            "status": "completed" if complete else "incomplete",
            "workers_total": len(results),
            "workers_reloaded": succeeded,
            "workers_failed": len(results) - succeeded,
            "results": [asdict(result) for result in results],
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if complete else 1
    except (OSError, TypeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover - console entry point
    raise SystemExit(main())
