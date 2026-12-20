"""HMAC-authenticated HTTP ingestion endpoint.

The API verifies the raw request body before JSON parsing, binds device identity
to the authenticated header, rejects client-supplied ground truth, and writes
the resulting measurements through an injected persistence adapter.
"""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any, Protocol

import pandas as pd
from fastapi import FastAPI, HTTPException, Request, status

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.ingestion import validate_measurements
from iot_sensor_integrity.security.auth import (
    AuthenticationError,
    AuthSettings,
    DeviceKeyStore,
    MemoryReplayGuard,
    RedisReplayGuard,
)

LOGGER = logging.getLogger(__name__)
MEASUREMENTS_PATH = "/api/v1/measurements"
_ALLOWED_RECORD_FIELDS = {
    "timestamp",
    "event_time",
    "sensor_id",
    "sensor_type",
    "value",
    "unit",
    "sequence_number",
    "source_record_id",
    "device_id",
}
_GROUND_TRUTH_FIELDS = {
    "label",
    "point_label",
    "attack_type",
    "attack_event_id",
    "original_value",
    "predicted_label",
    "anomaly_score",
}


class MeasurementStore(Protocol):
    """Minimum store interface required by the HTTP ingestion API."""

    def store_dataframe(
        self,
        data: pd.DataFrame,
        *,
        generator_version: str = "0.1.0",
        random_seed: int = 42,
    ) -> int:
        """Persist a batch of measurement rows."""

    def health_check(self) -> dict[str, Any]:
        """Return a database connectivity status."""


def _environment_settings() -> AuthSettings:
    """Load auth timing settings from environment variables."""
    try:
        skew = int(os.getenv("IOT_AUTH_MAX_CLOCK_SKEW", "300"))
        ttl = int(os.getenv("IOT_AUTH_NONCE_TTL", "600"))
        return AuthSettings(
            max_clock_skew_seconds=skew,
            nonce_ttl_seconds=ttl,
        )
    except (TypeError, ValueError) as exc:
        raise RuntimeError("Invalid IOT_AUTH_MAX_CLOCK_SKEW/IOT_AUTH_NONCE_TTL") from exc


def _runtime_dependencies() -> tuple[DeviceKeyStore, Any, MeasurementStore, AuthSettings, bool]:
    """Build local or production dependencies without unsafe production fallbacks."""
    environment = os.getenv("IOT_ENV", "development").strip().lower()
    production = environment in {"prod", "production"}
    key_store = DeviceKeyStore.from_environment()

    redis_url = os.getenv("IOT_REDIS_URL")
    if redis_url:
        try:
            import redis
        except ImportError as exc:  # pragma: no cover - optional runtime dependency
            raise RuntimeError(
                "Install the 'auth-distributed' extra to use IOT_REDIS_URL"
            ) from exc
        redis_client = redis.Redis.from_url(redis_url, decode_responses=True)
        replay_guard = RedisReplayGuard(redis_client)
    elif production:
        raise RuntimeError("IOT_REDIS_URL is required in production; MemoryReplayGuard is unsafe")
    else:
        replay_guard = MemoryReplayGuard()

    postgres_url = os.getenv("IOT_POSTGRES_URL")
    if postgres_url:
        try:
            from iot_sensor_integrity.database import PostgresStore
        except ImportError as exc:  # pragma: no cover - package import is stable
            raise RuntimeError("PostgreSQL adapter is unavailable") from exc
        store = PostgresStore(postgres_url)
        store.initialize()
    elif production:
        raise RuntimeError("IOT_POSTGRES_URL is required in production")
    else:
        store = SQLiteStore(os.getenv("IOT_SQLITE_PATH", "data/iot_integrity.sqlite3"))
        store.initialize()

    return key_store, replay_guard, store, _environment_settings(), True


def create_app(
    *,
    key_store: DeviceKeyStore | None = None,
    replay_guard: Any | None = None,
    store: MeasurementStore | None = None,
    settings: AuthSettings | None = None,
    max_body_bytes: int = 1_000_000,
    max_records: int = 5_000,
) -> FastAPI:
    """Create the optional authenticated ingestion API.

    For local development, omitted dependencies are created from environment
    variables with SQLite and the in-memory replay guard. In production,
    IOT_REDIS_URL and IOT_POSTGRES_URL are mandatory; no unsafe fallback is
    silently selected. KMS/HSM, TLS termination and human OIDC remain
    deployment responsibilities and are not implemented by this module.
    """
    if max_body_bytes <= 0 or max_records <= 0:
        raise ValueError("max_body_bytes and max_records must be positive")

    owns_dependencies = False
    if key_store is None or replay_guard is None or store is None or settings is None:
        defaults = _runtime_dependencies()
        default_key_store, default_guard, default_store, default_settings, owns_dependencies = defaults
        key_store = key_store or default_key_store
        replay_guard = replay_guard or default_guard
        store = store or default_store
        settings = settings or default_settings

    assert key_store is not None
    assert replay_guard is not None
    assert store is not None
    assert settings is not None

    app = FastAPI(
        title="IoT Sensor Integrity Authenticated Ingestion",
        version="0.1.0",
        description=(
            "HMAC-authenticated device telemetry ingestion. This API does not "
            "implement human login, JWT/OIDC, or MQTT."
        ),
    )
    app.state.measurement_store = store
    app.state.replay_guard = replay_guard
    app.state.key_store = key_store

    @app.get("/healthz", tags=["health"])
    async def healthz() -> dict[str, Any]:
        try:
            store_status = store.health_check()
        except Exception as exc:  # noqa: BLE001 - response must not leak DB details
            LOGGER.warning("Ingestion storage health check failed: %s", type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Storage unavailable",
            ) from exc
        return {"status": "ok", "storage": store_status.get("status", "ok")}

    @app.post(
        MEASUREMENTS_PATH,
        status_code=status.HTTP_201_CREATED,
        tags=["ingestion"],
    )
    async def ingest_measurements(request: Request) -> dict[str, Any]:
        if request.url.query:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Query parameters are not accepted on the signed ingestion path",
            )

        content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Content-Type must be application/json",
            )

        content_length = request.headers.get("content-length")
        if content_length:
            try:
                declared_length = int(content_length)
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid Content-Length",
                ) from exc
            if declared_length < 0 or declared_length > max_body_bytes:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Request body is too large",
                )

        raw_body = await request.body()
        if len(raw_body) > max_body_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Request body is too large",
            )

        try:
            # Authenticate exactly the bytes received, before parsing JSON.
            device_id = verify_device_request(
                request,
                raw_body,
                key_store,
                replay_guard,
                settings,
            )
        except AuthenticationError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Device authentication failed",
                headers={"WWW-Authenticate": "HMAC"},
            ) from exc

        try:
            payload = json.loads(raw_body)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Request body is not valid UTF-8 JSON",
            ) from exc

        if not isinstance(payload, list) or not payload:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="JSON body must be a non-empty array of measurement objects",
            )
        if len(payload) > max_records:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Batch exceeds the {max_records} record limit",
            )

        received_at = datetime.now(timezone.utc)
        rows: list[dict[str, Any]] = []
        for index, item in enumerate(payload):
            if not isinstance(item, dict):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Record {index} must be a JSON object",
                )
            supplied_ground_truth = _GROUND_TRUTH_FIELDS.intersection(item)
            if supplied_ground_truth:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Record {index} contains server-owned fields",
                )
            unknown = set(item) - _ALLOWED_RECORD_FIELDS
            if unknown:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Record {index} contains unsupported fields",
                )

            claimed_device_id = item.get("device_id")
            if claimed_device_id is not None and str(claimed_device_id) != device_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Record {index} device identity does not match authenticated device",
                )

            required = {
                "timestamp",
                "sensor_id",
                "sensor_type",
                "value",
                "unit",
                "sequence_number",
            }
            missing = required - set(item)
            if missing:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Record {index} is missing required fields",
                )
            sequence = item["sequence_number"]
            if isinstance(sequence, bool) or not isinstance(sequence, int):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Record {index} sequence_number must be an integer",
                )

            source_id = item.get("source_record_id")
            if source_id is None:
                source_id = f"{device_id}:{sequence}"
            event_time = item.get("event_time", item["timestamp"])
            rows.append(
                {
                    "timestamp": item["timestamp"],
                    "received_at": received_at,
                    "event_time": event_time,
                    "sensor_id": item["sensor_id"],
                    "device_id": device_id,
                    "sensor_type": item["sensor_type"],
                    "value": item["value"],
                    "unit": item["unit"],
                    "sequence_number": sequence,
                    "source_record_id": source_id,
                    "scenario_id": "device-api-v1",
                }
            )

        frame = pd.DataFrame.from_records(rows)
        report = validate_measurements(frame)
        if not report.is_valid:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "message": "Measurement schema validation failed",
                    "errors": report.errors,
                },
            )

        try:
            accepted = store.store_dataframe(
                frame,
                generator_version="device-api-v1",
                random_seed=0,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Measurement batch violates storage constraints",
            ) from exc
        except Exception as exc:  # noqa: BLE001 - do not leak SQL or infrastructure errors
            LOGGER.error(
                "Measurement persistence failed for device %s (%s)",
                device_id,
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Measurement storage unavailable",
            ) from exc

        return {
            "status": "accepted",
            "device_id": device_id,
            "accepted_records": accepted,
            "warnings": report.warnings,
        }

    if owns_dependencies:
        @app.on_event("shutdown")
        def close_owned_dependencies() -> None:
            close = getattr(store, "close", None)
            if callable(close):
                close()

    return app


def verify_device_request(
    request: Request,
    raw_body: bytes,
    key_store: DeviceKeyStore,
    replay_guard: Any,
    settings: AuthSettings,
) -> str:
    """Verify the HMAC over the exact HTTP method/path/body bytes."""
    if request.url.path != MEASUREMENTS_PATH:
        raise AuthenticationError("Unexpected signed request path")
    from iot_sensor_integrity.security.auth import verify_request

    return verify_request(
        request.headers,
        request.method,
        request.url.path,
        raw_body,
        key_store.get,
        replay_guard,
        settings=settings,
    )
