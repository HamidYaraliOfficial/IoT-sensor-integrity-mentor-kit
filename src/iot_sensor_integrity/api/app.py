"""HMAC-authenticated HTTP ingestion endpoint.

The API verifies the raw request body before JSON parsing, binds device identity
to the authenticated header, rejects client-supplied ground truth, and writes
the resulting measurements through an injected persistence adapter.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
from datetime import datetime, timezone
from uuid import uuid4
from typing import Any, Protocol

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.ingestion import validate_measurements
from iot_sensor_integrity.ingestion.online_stream import (
    OnlineStreamBackpressureError,
    OnlineStreamEvent,
    OnlineStreamReplayError,
    OnlineStreamSequenceGapError,
)
from iot_sensor_integrity.ingestion.redis_stream import RedisOnlineEventQueue
from iot_sensor_integrity.security.auth import (
    AuthenticationError,
    AuthSettings,
    DeviceKeyStore,
    MemoryReplayGuard,
    RedisReplayGuard,
)
from iot_sensor_integrity.security.rate_limit import (
    MemorySlidingWindowRateLimiter,
    RateLimitUnavailable,
    RedisSlidingWindowRateLimiter,
)
from iot_sensor_integrity.security.audit import SecurityAuditEvent
from iot_sensor_integrity.security.oidc import (
    OIDCAuthenticationError,
    OIDCSettings,
    OIDCVerifier,
)
from iot_sensor_integrity.registry import ModelArtifactRegistry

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
        security_event: SecurityAuditEvent | None = None,
    ) -> int:
        """Persist a batch and, when supplied, its audit event atomically."""

    def health_check(self) -> dict[str, Any]:
        """Return a database connectivity status."""

    def record_security_event(self, event: SecurityAuditEvent) -> int:
        """Persist one security authorization decision without credentials."""


def _environment_settings() -> AuthSettings:
    """Load auth timing settings, preferring the documented *_SECONDS names.

    The legacy names remain accepted for deployments created before v1.6.
    """
    try:
        skew_raw = os.getenv("IOT_AUTH_MAX_CLOCK_SKEW_SECONDS")
        if skew_raw is None:
            skew_raw = os.getenv("IOT_AUTH_MAX_CLOCK_SKEW", "300")
        ttl_raw = os.getenv("IOT_AUTH_NONCE_TTL_SECONDS")
        if ttl_raw is None:
            ttl_raw = os.getenv("IOT_AUTH_NONCE_TTL", "600")
        return AuthSettings(
            max_clock_skew_seconds=int(skew_raw),
            nonce_ttl_seconds=int(ttl_raw),
        )
    except (TypeError, ValueError) as exc:
        raise RuntimeError(
            "Invalid IOT_AUTH_MAX_CLOCK_SKEW_SECONDS/IOT_AUTH_NONCE_TTL_SECONDS"
        ) from exc


def _create_replay_guard() -> tuple[Any, Any | None]:
    """Create Redis replay storage, or a local in-memory guard outside production."""
    environment = os.getenv("IOT_ENV", "development").strip().lower()
    production = environment in {"prod", "production"}
    redis_url = os.getenv("IOT_REDIS_URL")
    if not redis_url:
        if production:
            raise RuntimeError(
                "IOT_REDIS_URL is required in production; MemoryReplayGuard is unsafe"
            )
        return MemoryReplayGuard(), None

    try:
        import redis
    except ImportError as exc:  # pragma: no cover - optional runtime dependency
        raise RuntimeError(
            "Install the 'auth-distributed' extra to use IOT_REDIS_URL"
        ) from exc
    client = redis.Redis.from_url(redis_url, decode_responses=True)
    return RedisReplayGuard(client), client





def _online_queue_enabled() -> bool:
    """Read the explicit opt-in flag for the shared Redis Streams transport."""
    value = os.getenv("IOT_ONLINE_QUEUE_ENABLED", "false").strip().lower()
    if value in {"1", "true", "yes", "on"}:
        return True
    if value in {"", "0", "false", "no", "off"}:
        return False
    raise RuntimeError("IOT_ONLINE_QUEUE_ENABLED must be a boolean value")


def _create_online_queue(
    redis_client: Any | None = None,
) -> tuple[RedisOnlineEventQueue | None, Any | None]:
    """Create the opt-in shared queue and return a separately owned Redis client."""
    if not _online_queue_enabled():
        return None, None

    owns_client = redis_client is None
    client = redis_client
    if client is None:
        redis_url = os.getenv("IOT_REDIS_URL")
        if not redis_url:
            raise RuntimeError("IOT_REDIS_URL is required when IOT_ONLINE_QUEUE_ENABLED is true")
        try:
            import redis
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise RuntimeError(
                "Install the 'auth-distributed' extra to enable the Redis online queue"
            ) from exc
        client = redis.Redis.from_url(redis_url, decode_responses=True)

    try:
        try:
            max_length = int(os.getenv("IOT_ONLINE_QUEUE_MAX_LENGTH", "100000"))
        except ValueError as exc:
            raise RuntimeError("IOT_ONLINE_QUEUE_MAX_LENGTH must be a positive integer") from exc
        queue = RedisOnlineEventQueue(
            client,
            stream_name=os.getenv("IOT_ONLINE_STREAM_NAME", "iot:online:events"),
            group_name=os.getenv("IOT_ONLINE_CONSUMER_GROUP", "iot-online-processors"),
            dead_letter_stream=os.getenv("IOT_ONLINE_DEAD_LETTER_STREAM") or None,
            max_stream_length=max_length,
        )
        if not queue.health_check():
            raise RuntimeError("Redis online queue health check failed")
        return queue, client if owns_client else None
    except Exception:
        if owns_client:
            close = getattr(client, "close", None)
            if callable(close):
                close()
        raise


def _create_store() -> MeasurementStore:
    """Create PostgreSQL in production and SQLite only for local development."""
    environment = os.getenv("IOT_ENV", "development").strip().lower()
    production = environment in {"prod", "production"}
    postgres_url = os.getenv("IOT_POSTGRES_URL")
    if postgres_url:
        from iot_sensor_integrity.database import PostgresStore

        postgres_store = PostgresStore(postgres_url)
        if production:
            # Production migrations must run with a separate schema-owner
            # credential before the API starts; the runtime role must not need DDL.
            LOGGER.info(
                "PostgreSQL runtime store opened without schema DDL; "
                "verify Alembic migrations before serving traffic"
            )
        else:
            postgres_store.initialize()
        return postgres_store
    if production:
        raise RuntimeError("IOT_POSTGRES_URL is required in production")
    sqlite_store = SQLiteStore(os.getenv("IOT_SQLITE_PATH", "data/iot_integrity.sqlite3"))
    sqlite_store.initialize()
    return sqlite_store





def _create_oidc_verifier() -> OIDCVerifier | None:
    """Enable human-user OIDC validation only when all IdP settings are present."""
    issuer = os.getenv("IOT_OIDC_ISSUER")
    audience = os.getenv("IOT_OIDC_AUDIENCE")
    jwks_url = os.getenv("IOT_OIDC_JWKS_URL")
    configured = [bool(value) for value in (issuer, audience, jwks_url)]
    if not any(configured):
        return None
    if not all(configured):
        raise RuntimeError(
            "IOT_OIDC_ISSUER, IOT_OIDC_AUDIENCE and IOT_OIDC_JWKS_URL "
            "must be configured together"
        )
    environment = os.getenv("IOT_ENV", "development").strip().lower()
    if environment in {"prod", "production"} and any(
        not value.lower().startswith("https://") for value in (issuer or "", jwks_url or "")
    ):
        raise RuntimeError(
            "Production OIDC issuer and JWKS endpoints must use HTTPS"
        )
    algorithms = tuple(
        value.strip()
        for value in os.getenv("IOT_OIDC_ALGORITHMS", "RS256").split(",")
        if value.strip()
    )
    try:
        leeway = int(os.getenv("IOT_OIDC_LEEWAY_SECONDS", "30"))
    except ValueError as exc:
        raise RuntimeError("IOT_OIDC_LEEWAY_SECONDS must be an integer") from exc
    settings = OIDCSettings(
        issuer=issuer or "",
        audience=audience or "",
        jwks_url=jwks_url or "",
        algorithms=algorithms,
        leeway_seconds=leeway,
        role_claim=os.getenv("IOT_OIDC_ROLE_CLAIM", "roles"),
        keycloak_client_id=os.getenv("IOT_OIDC_KEYCLOAK_CLIENT_ID") or None,
    )
    return OIDCVerifier(settings)


def create_app(
    *,
    key_store: DeviceKeyStore | None = None,
    replay_guard: Any | None = None,
    store: MeasurementStore | None = None,
    settings: AuthSettings | None = None,
    max_body_bytes: int = 1_000_000,
    max_records: int = 5_000,
    oidc_verifier: Any | None = None,
    model_registry: Any | None = None,
    rate_limiter: Any | None = None,
    online_consumer: Any | None = None,
    online_queue: Any | None = None,
) -> FastAPI:
    """Create the optional authenticated ingestion API.

    For local development, omitted dependencies are created from environment
    variables with SQLite and the in-memory replay guard. In production,
    IOT_REDIS_URL and IOT_POSTGRES_URL are mandatory; no unsafe fallback is
    silently selected. Optional OIDC validation protects the human-user
    model-registry read endpoint; user accounts, login pages, password flows,
    token issuance and an Identity Provider remain external responsibilities.
    """
    if max_body_bytes <= 0 or max_records <= 0:
        raise ValueError("max_body_bytes and max_records must be positive")
    if online_consumer is not None and online_queue is None and _online_queue_enabled():
        raise ValueError("online_consumer cannot be combined with IOT_ONLINE_QUEUE_ENABLED")

    owns_store = store is None
    owns_replay_client = False
    owns_online_queue_client = False
    online_queue_client = None
    replay_client = None
    if key_store is None:
        key_store = DeviceKeyStore.from_environment()
    if replay_guard is None:
        replay_guard, replay_client = _create_replay_guard()
        owns_replay_client = replay_client is not None
    environment = os.getenv("IOT_ENV", "development").strip().lower()
    production = environment in {"prod", "production"}
    if production and isinstance(replay_guard, MemoryReplayGuard):
        raise RuntimeError("MemoryReplayGuard is forbidden in production")

    if store is None:
        store = _create_store()
    if online_queue is None:
        online_queue, online_queue_client = _create_online_queue(replay_client)
        owns_online_queue_client = online_queue_client is not None
    if settings is None:
        settings = _environment_settings()
    if oidc_verifier is None:
        oidc_verifier = _create_oidc_verifier()
    if rate_limiter is None:
        try:
            rate_limit_requests = int(os.getenv("IOT_DEVICE_RATE_LIMIT_REQUESTS", "120"))
            rate_limit_window = int(os.getenv("IOT_DEVICE_RATE_LIMIT_WINDOW_SECONDS", "60"))
        except ValueError as exc:
            raise RuntimeError(
                "IOT_DEVICE_RATE_LIMIT_REQUESTS and "
                "IOT_DEVICE_RATE_LIMIT_WINDOW_SECONDS must be integers"
            ) from exc
        if rate_limit_requests <= 0 or rate_limit_window <= 0:
            raise RuntimeError("Device rate-limit settings must be positive")
        if replay_client is not None:
            rate_limiter = RedisSlidingWindowRateLimiter(
                replay_client,
                limit=rate_limit_requests,
                window_seconds=rate_limit_window,
            )
        elif os.getenv("IOT_ENV", "development").strip().lower() in {"prod", "production"}:
            raise RuntimeError(
                "A shared Redis rate limiter is required in production; "
                "configure IOT_REDIS_URL or inject rate_limiter"
            )
        else:
            rate_limiter = MemorySlidingWindowRateLimiter(
                limit=rate_limit_requests,
                window_seconds=rate_limit_window,
            )
    if model_registry is None:
        registry_path = os.getenv("IOT_MODEL_REGISTRY_PATH")
        if registry_path:
            model_registry = ModelArtifactRegistry(registry_path)

    environment = os.getenv("IOT_ENV", "development").strip().lower()
    if environment in {"prod", "production"}:
        if isinstance(replay_guard, MemoryReplayGuard):
            raise RuntimeError("MemoryReplayGuard is forbidden in production")
        if isinstance(store, SQLiteStore):
            raise RuntimeError("SQLiteStore is forbidden in production")
        if isinstance(rate_limiter, MemorySlidingWindowRateLimiter):
            raise RuntimeError("MemorySlidingWindowRateLimiter is forbidden in production")

    assert key_store is not None
    assert replay_guard is not None
    assert store is not None
    assert settings is not None
    assert rate_limiter is not None
    if online_consumer is not None and online_queue is not None:
        raise ValueError("online_consumer and online_queue are mutually exclusive")
    if (online_consumer is not None or online_queue is not None) and not callable(
        getattr(replay_guard, "release", None)
    ):
        raise ValueError(
            "online processing requires a replay_guard with release(device_id, nonce) support "
            "so signed broker retries can reuse the same authenticated delivery"
        )

    app = FastAPI(
        title="IoT Sensor Integrity Authenticated Ingestion",
        version="0.1.0",
        description=(
            "HMAC-authenticated device telemetry ingestion with optional OIDC "
            "validation for human model-registry read access. MQTT uses the separate "
            "MQTT 5 bridge and forwards messages through this same ingestion endpoint."
        ),
    )
    app.state.measurement_store = store
    app.state.replay_guard = replay_guard
    app.state.key_store = key_store
    app.state.oidc_verifier = oidc_verifier
    app.state.model_registry = model_registry
    app.state.device_rate_limiter = rate_limiter
    app.state.online_stream_consumer = online_consumer
    app.state.online_stream_queue = online_queue

    bearer_scheme = HTTPBearer(auto_error=False)

    @app.middleware("http")
    async def audit_device_ingestion(request: Request, call_next):
        """Audit every device-ingestion decision without trusting unverified IDs."""
        if request.url.path != MEASUREMENTS_PATH or request.method.upper() != "POST":
            return await call_next(request)

        request_id = uuid4().hex
        request.state.security_request_id = request_id
        try:
            response = await call_next(request)
        except Exception as exc:  # noqa: BLE001 - record unexpected endpoint failures
            LOGGER.error(
                "Device ingestion failed request_id=%s error_type=%s",
                request_id,
                type(exc).__name__,
            )
            response = JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": "Measurement ingestion failed"},
            )

        if 200 <= response.status_code < 300:
            if not getattr(request.state, "security_audit_persisted", False):
                LOGGER.error(
                    "Device ingestion success lacks atomic audit request_id=%s",
                    request_id,
                )
                response = JSONResponse(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    content={
                        "detail": "Security audit storage is unavailable",
                        "request_id": request_id,
                    },
                )
        else:
            is_server_error = response.status_code >= 500
            event = SecurityAuditEvent(
                request_id=request_id,
                occurred_at=datetime.now(timezone.utc),
                outcome="error" if is_server_error else "denied",
                reason=(
                    "measurement_request_error"
                    if is_server_error
                    else "measurement_request_rejected"
                ),
                action="ingest",
                resource="measurements",
                actor_device_id=getattr(request.state, "audit_device_id", None),
                http_status=response.status_code,
                records_received=getattr(request.state, "audit_records_received", None),
            )
            recorder = getattr(store, "record_security_event", None)
            try:
                if not callable(recorder):
                    raise RuntimeError("Security audit sink is unavailable")
                recorder(event)
            except Exception as exc:  # noqa: BLE001 - an unaudited rejection is not accepted
                LOGGER.error(
                    "Device ingestion audit failed request_id=%s error_type=%s",
                    request_id,
                    type(exc).__name__,
                )
                response = JSONResponse(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    content={
                        "detail": "Security audit storage is unavailable",
                        "request_id": request_id,
                    },
                )

        response.headers["X-Request-ID"] = request_id
        limit = getattr(request.state, "rate_limit_limit", None)
        remaining = getattr(request.state, "rate_limit_remaining", None)
        if limit is not None:
            response.headers["X-RateLimit-Limit"] = str(limit)
        if remaining is not None:
            response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response

    def write_model_registry_audit(
        *,
        request_id: str,
        outcome: str,
        reason: str,
        principal: Any | None = None,
        models_returned: int | None = None,
    ) -> None:
        """Write an authorization event before returning the corresponding response."""
        event = SecurityAuditEvent(
            request_id=request_id,
            occurred_at=datetime.now(timezone.utc),
            outcome=outcome,  # type: ignore[arg-type]
            reason=reason,
            actor_sub=principal.subject if principal is not None else None,
            actor_issuer=principal.issuer if principal is not None else None,
            roles=tuple(sorted(principal.roles)) if principal is not None else (),
            scopes=tuple(sorted(principal.scopes)) if principal is not None else (),
            models_returned=models_returned,
        )
        recorder = getattr(store, "record_security_event", None)
        if not callable(recorder):
            LOGGER.error(
                "Security audit sink is unavailable request_id=%s", request_id
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Security audit storage is unavailable",
            )
        try:
            recorder(event)
        except Exception as exc:  # noqa: BLE001 - never bypass an unavailable audit sink
            LOGGER.error(
                "Security audit persistence failed request_id=%s error_type=%s",
                request_id,
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Security audit storage is unavailable",
            ) from exc

    @app.get("/api/v1/admin/models", tags=["human-admin"])
    async def list_registered_models(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),  # noqa: B008
    ) -> dict[str, Any]:
        request_id = uuid4().hex
        if credentials is None or credentials.scheme.lower() != "bearer":
            write_model_registry_audit(
                request_id=request_id,
                outcome="denied",
                reason="missing_bearer",
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Bearer access token is required",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if oidc_verifier is None:
            write_model_registry_audit(
                request_id=request_id,
                outcome="denied",
                reason="oidc_not_configured",
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Human OIDC access is not configured",
            )
        if model_registry is None:
            write_model_registry_audit(
                request_id=request_id,
                outcome="denied",
                reason="registry_not_configured",
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Model registry is not configured",
            )
        try:
            principal = oidc_verifier.verify(credentials.credentials)
        except OIDCAuthenticationError as exc:
            write_model_registry_audit(
                request_id=request_id,
                outcome="denied",
                reason="invalid_token",
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Human access token is invalid",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

        allowed_roles = {
            value.strip()
            for value in os.getenv(
                "IOT_OIDC_MODEL_READ_ROLES", "administrator,mentor,researcher"
            ).split(",")
            if value.strip()
        }
        if not principal.has_any_role(allowed_roles):
            write_model_registry_audit(
                request_id=request_id,
                outcome="denied",
                reason="role_denied",
                principal=principal,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="The authenticated user does not have a model-read role",
            )
        if not principal.has_all_scopes({"models:read"}):
            write_model_registry_audit(
                request_id=request_id,
                outcome="denied",
                reason="scope_denied",
                principal=principal,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="The authenticated user does not have the models:read scope",
            )
        try:
            models = model_registry.list_models()
        except Exception as exc:  # noqa: BLE001 - registry errors must be audited
            write_model_registry_audit(
                request_id=request_id,
                outcome="error",
                reason="registry_read_failed",
                principal=principal,
            )
            LOGGER.error(
                "Model registry read failed request_id=%s error_type=%s",
                request_id,
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Model registry is unavailable",
            ) from exc
        write_model_registry_audit(
            request_id=request_id,
            outcome="allowed",
            reason="access_granted",
            principal=principal,
            models_returned=len(models),
        )
        return {
            "subject": principal.subject,
            "models": models,
            "request_id": request_id,
        }

    def write_device_key_reload_audit(
        *,
        request_id: str,
        outcome: str,
        reason: str,
        principal: Any | None = None,
        failure_detail: str = "Security audit storage is unavailable",
    ) -> None:
        """Persist a credential-free audit decision for a current-process key reload."""
        event = SecurityAuditEvent(
            request_id=request_id,
            occurred_at=datetime.now(timezone.utc),
            outcome=outcome,  # type: ignore[arg-type]
            reason=reason,
            actor_sub=principal.subject if principal is not None else None,
            actor_issuer=principal.issuer if principal is not None else None,
            roles=tuple(sorted(principal.roles)) if principal is not None else (),
            scopes=tuple(sorted(principal.scopes)) if principal is not None else (),
            action="rotate",
            resource="device_keys",
        )
        recorder = getattr(store, "record_security_event", None)
        try:
            if not callable(recorder):
                raise RuntimeError("Security audit sink is unavailable")
            recorder(event)
        except Exception as exc:  # noqa: BLE001 - never reload without a durable audit record
            LOGGER.error(
                "Device key administration audit failed request_id=%s error_type=%s",
                request_id,
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=failure_detail,
                headers={"X-Request-ID": request_id},
            ) from exc

    @app.post("/api/v1/admin/device-keys/reload", tags=["human-admin"])
    async def reload_device_keys(
        response: Response,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),  # noqa: B008
    ) -> dict[str, Any]:
        """Reload keys in this API process; this route does not fan out to other workers."""
        request_id = uuid4().hex
        request_headers = {"X-Request-ID": request_id}
        if credentials is None or credentials.scheme.lower() != "bearer":
            write_device_key_reload_audit(
                request_id=request_id,
                outcome="denied",
                reason="device_key_reload_missing_bearer",
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Bearer access token is required",
                headers={**request_headers, "WWW-Authenticate": "Bearer"},
            )
        if oidc_verifier is None:
            write_device_key_reload_audit(
                request_id=request_id,
                outcome="denied",
                reason="device_key_reload_oidc_not_configured",
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Human OIDC access is not configured",
                headers=request_headers,
            )
        try:
            principal = oidc_verifier.verify(credentials.credentials)
        except OIDCAuthenticationError as exc:
            write_device_key_reload_audit(
                request_id=request_id,
                outcome="denied",
                reason="device_key_reload_invalid_token",
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Human access token is invalid",
                headers={**request_headers, "WWW-Authenticate": "Bearer"},
            ) from exc

        allowed_roles = {
            value.strip()
            for value in os.getenv(
                "IOT_OIDC_KEY_ROTATION_ROLES", "administrator"
            ).split(",")
            if value.strip()
        }
        if not principal.has_any_role(allowed_roles):
            write_device_key_reload_audit(
                request_id=request_id,
                outcome="denied",
                reason="device_key_reload_role_denied",
                principal=principal,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="The authenticated user does not have a device-key administration role",
                headers=request_headers,
            )
        if not principal.has_all_scopes({"device-keys:rotate"}):
            write_device_key_reload_audit(
                request_id=request_id,
                outcome="denied",
                reason="device_key_reload_scope_denied",
                principal=principal,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="The authenticated user does not have the device-keys:rotate scope",
                headers=request_headers,
            )

        # Persist an intent event before changing the active in-process key map.
        write_device_key_reload_audit(
            request_id=request_id,
            outcome="allowed",
            reason="device_key_reload_requested",
            principal=principal,
            failure_detail="Security audit storage is unavailable; key reload was not attempted",
        )
        try:
            key_store.reload_from_environment()
        except Exception as exc:  # noqa: BLE001 - hide source paths and secret-provider details
            LOGGER.error(
                "Device key reload failed request_id=%s error_type=%s",
                request_id,
                type(exc).__name__,
            )
            write_device_key_reload_audit(
                request_id=request_id,
                outcome="error",
                reason="device_key_reload_failed",
                principal=principal,
                failure_detail=(
                    "Device key reload failed; the existing active key mapping was retained"
                ),
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Device key reload failed; the existing active key mapping was retained",
                headers=request_headers,
            ) from exc

        # The operation has already happened in this process. If its result
        # cannot be audited, return an explicit state-uncertain response.
        write_device_key_reload_audit(
            request_id=request_id,
            outcome="allowed",
            reason="device_key_reload_succeeded",
            principal=principal,
            failure_detail=(
                "Device key reload completed, but the result audit could not be persisted; "
                "verify this worker's active key mapping before retrying"
            ),
        )
        response.headers["X-Request-ID"] = request_id
        return {
            "status": "reloaded",
            "scope": "this_api_process",
            "request_id": request_id,
        }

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

        replay_health = getattr(replay_guard, "health_check", None)
        replay_status = "not_reported"
        if callable(replay_health):
            try:
                if not replay_health():
                    raise RuntimeError("Replay store reported unhealthy")
                replay_status = "ok"
            except Exception as exc:  # noqa: BLE001 - do not mask replay-store outages
                LOGGER.warning(
                    "Replay protection health check failed: %s", type(exc).__name__
                )
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Replay protection unavailable",
                ) from exc
        rate_health = getattr(rate_limiter, "health_check", None)
        rate_limit_status = "not_reported"
        if callable(rate_health):
            try:
                if not rate_health():
                    raise RuntimeError("Device rate limiter reported unhealthy")
                rate_limit_status = "ok"
            except Exception as exc:  # noqa: BLE001 - production admission must fail closed
                LOGGER.warning(
                    "Device rate-limit health check failed: %s", type(exc).__name__
                )
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Device rate limiting unavailable",
                ) from exc
        return {
            "status": "ok",
            "storage": store_status.get("status", "ok"),
            "replay_protection": replay_status,
            "device_rate_limiting": rate_limit_status,
        }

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

        # Enforce the limit while streaming, including clients that omit
        # Content-Length. Do not buffer an unbounded body before checking it.
        chunks: list[bytes] = []
        received_bytes = 0
        async for chunk in request.stream():
            received_bytes += len(chunk)
            if received_bytes > max_body_bytes:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Request body is too large",
                )
            chunks.append(chunk)
        raw_body = b"".join(chunks)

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

        request.state.audit_device_id = device_id

        def release_retryable_nonce() -> None:
            """Allow the exact signed delivery to be retried after a temporary pre-commit error."""
            if online_consumer is None and online_queue is None:
                return
            nonce = request.headers.get("x-nonce", "").strip()
            try:
                released = replay_guard.release(device_id, nonce)
            except Exception as exc:  # noqa: BLE001 - do not expose replay-store internals
                LOGGER.error(
                    "Unable to release retryable device nonce request_id=%s error_type=%s",
                    getattr(request.state, "security_request_id", "unknown"),
                    type(exc).__name__,
                )
                return
            if not released:
                LOGGER.error(
                    "Retryable device nonce was not found request_id=%s",
                    getattr(request.state, "security_request_id", "unknown"),
                )

        try:
            decision = rate_limiter.check(device_id)
        except RateLimitUnavailable as exc:
            release_retryable_nonce()
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Device rate limiting unavailable",
            ) from exc
        except Exception as exc:  # noqa: BLE001 - do not bypass an unknown limiter failure
            release_retryable_nonce()
            LOGGER.error(
                "Device rate-limit decision failed request_id=%s error_type=%s",
                getattr(request.state, "security_request_id", "unknown"),
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Device rate limiting unavailable",
            ) from exc
        request.state.rate_limit_limit = decision.limit
        request.state.rate_limit_remaining = decision.remaining
        if not decision.allowed:
            release_retryable_nonce()
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Device request rate limit exceeded",
                headers={
                    "Retry-After": str(decision.retry_after_seconds),
                    "X-RateLimit-Limit": str(decision.limit),
                    "X-RateLimit-Remaining": "0",
                },
            )

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Request body is not valid UTF-8 JSON",
            ) from exc

        if isinstance(payload, list):
            request.state.audit_records_received = len(payload)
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
            if (
                isinstance(sequence, bool)
                or not isinstance(sequence, int)
                or sequence < 0
                or sequence > 9_223_372_036_854_775_807
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Record {index} sequence_number must be a non-negative 64-bit integer",
                )
            for field in ("timestamp", "sensor_id", "sensor_type", "unit"):
                if not isinstance(item[field], str) or not item[field].strip():
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=f"Record {index} field {field} must be a non-empty string",
                    )
            if "event_time" in item and (
                not isinstance(item["event_time"], str) or not item["event_time"].strip()
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Record {index} field event_time must be a non-empty string",
                )
            if isinstance(item["value"], bool) or not isinstance(item["value"], (int, float)):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Record {index} value must be numeric",
                )

            source_id = item.get("source_record_id")
            if source_id is not None and (
                not isinstance(source_id, str) or not source_id.strip()
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Record {index} source_record_id must be a non-empty string",
                )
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

        online_detections: list[dict[str, Any]] = []
        if online_consumer is not None:
            # Return HTTP success only after durable state + replay-ledger commit.
            for row in frame.to_dict(orient="records"):
                online_event = OnlineStreamEvent(
                    device_id=device_id,
                    sensor_id=str(row["sensor_id"]),
                    sequence_number=int(row["sequence_number"]),
                    source_record_id=str(row["source_record_id"]),
                    value=row["value"],
                )
                try:
                    pending = online_consumer.submit(online_event)
                    outcome = await asyncio.wrap_future(pending)
                    online_detections.append(outcome)
                except OnlineStreamBackpressureError as exc:
                    release_retryable_nonce()
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Online stream queue is full; retry this signed batch",
                        headers={"Retry-After": "1"},
                    ) from exc
                except OnlineStreamSequenceGapError as exc:
                    release_retryable_nonce()
                    raise HTTPException(
                        status_code=425,
                        detail={
                            "message": "Online stream sequence gap; retry after missing events",
                            "expected_sequence": exc.expected_sequence,
                            "received_sequence": exc.received_sequence,
                        },
                        headers={"Retry-After": "1"},
                    ) from exc
                except OnlineStreamReplayError as exc:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Online stream event conflicts with the committed sequence ledger",
                    ) from exc
                except KeyError as exc:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Online stream is not registered or sensor calibration is missing",
                    ) from exc
                except Exception as exc:  # noqa: BLE001
                    release_retryable_nonce()
                    LOGGER.error(
                        "Online stream processing failed request_id=%s error_type=%s",
                        getattr(request.state, "security_request_id", "unknown"),
                        type(exc).__name__,
                    )
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail="Online stream processing is unavailable; retry the signed batch",
                        headers={"Retry-After": "1"},
                    ) from exc
        request_id = request.state.security_request_id
        ingestion_audit = SecurityAuditEvent(
            request_id=request_id,
            occurred_at=datetime.now(timezone.utc),
            outcome="allowed",
            reason="measurement_batch_accepted",
            action="ingest",
            resource="measurements",
            actor_device_id=device_id,
            http_status=status.HTTP_201_CREATED,
            records_received=len(frame),
            records_accepted=len(frame),
        )
        try:
            accepted = store.store_dataframe(
                frame,
                generator_version="device-api-v1",
                random_seed=0,
                security_event=ingestion_audit,
            )
            request.state.security_audit_persisted = True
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

        queued_events: list[dict[str, Any]] = []
        if online_queue is not None:
            # Measurements and audit are committed before publishing to Redis.
            # Delivery is at-least-once: the database stream ledger makes worker
            # redelivery idempotent if a request is retried after partial enqueue.
            for row in frame.to_dict(orient="records"):
                online_event = OnlineStreamEvent(
                    device_id=device_id,
                    sensor_id=str(row["sensor_id"]),
                    sequence_number=int(row["sequence_number"]),
                    source_record_id=str(row["source_record_id"]),
                    value=row["value"],
                )
                try:
                    message_id = online_queue.enqueue(online_event)
                    queued_events.append(
                        {
                            "message_id": str(message_id),
                            "sensor_id": online_event.sensor_id,
                            "sequence_number": online_event.sequence_number,
                            "source_record_id": online_event.source_record_id,
                        }
                    )
                except OnlineStreamBackpressureError as exc:
                    release_retryable_nonce()
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail=(
                            "Online event queue is full; retry the signed batch. "
                            "Measurements were retained and duplicate delivery is safe."
                        ),
                        headers={"Retry-After": "1"},
                    ) from exc
                except Exception as exc:  # noqa: BLE001
                    release_retryable_nonce()
                    LOGGER.error(
                        "Online queue publish failed request_id=%s error_type=%s",
                        request_id,
                        type(exc).__name__,
                    )
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail=(
                            "Online event queue is unavailable; retry the signed batch. "
                            "Measurements were retained."
                        ),
                        headers={"Retry-After": "1"},
                    ) from exc

        response_payload = {
            "status": "accepted",
            "device_id": device_id,
            "accepted_records": accepted,
            "warnings": report.warnings,
            "request_id": request_id,
        }
        if online_consumer is not None:
            response_payload["online_detections"] = online_detections
        if online_queue is not None:
            response_payload["online_queue"] = {
                "status": "queued",
                "messages": queued_events,
            }
        return response_payload

    if owns_store or owns_replay_client or owns_online_queue_client:
        @app.on_event("shutdown")
        def close_owned_dependencies() -> None:
            if owns_store:
                close = getattr(store, "close", None)
                if callable(close):
                    close()
            if owns_replay_client and replay_client is not None:
                close = getattr(replay_client, "close", None)
                if callable(close):
                    close()
            if owns_online_queue_client and online_queue_client is not None:
                close = getattr(online_queue_client, "close", None)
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
