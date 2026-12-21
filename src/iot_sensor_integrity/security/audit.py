"""Structured, secret-safe audit records for human and device security events."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

AuditOutcome = Literal["allowed", "denied", "error"]
_AUDIT_REASONS = frozenset(
    {
        "access_granted",
        "missing_bearer",
        "oidc_not_configured",
        "registry_not_configured",
        "invalid_token",
        "role_denied",
        "scope_denied",
        "registry_read_failed",
        "measurement_batch_accepted",
        "measurement_request_rejected",
        "measurement_request_error",
        "device_key_reload_missing_bearer",
        "device_key_reload_oidc_not_configured",
        "device_key_reload_invalid_token",
        "device_key_reload_role_denied",
        "device_key_reload_scope_denied",
        "device_key_reload_requested",
        "device_key_reload_succeeded",
        "device_key_reload_failed",
    }
)
_EXPECTED_OUTCOMES = {
    "access_granted": "allowed",
    "measurement_batch_accepted": "allowed",
    "registry_read_failed": "error",
    "measurement_request_error": "error",
    "device_key_reload_requested": "allowed",
    "device_key_reload_succeeded": "allowed",
    "device_key_reload_failed": "error",
}
_REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{8,128}$")


@dataclass(frozen=True)
class SecurityAuditEvent:
    """Immutable, credential-free audit record for human and device requests."""

    request_id: str
    occurred_at: datetime
    outcome: AuditOutcome
    reason: str
    actor_sub: str | None = None
    actor_issuer: str | None = None
    roles: tuple[str, ...] = ()
    scopes: tuple[str, ...] = ()
    models_returned: int | None = None
    action: str = "read"
    resource: str = "model_registry"
    actor_device_id: str | None = None
    http_status: int | None = None
    records_received: int | None = None
    records_accepted: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.request_id, str) or not _REQUEST_ID_PATTERN.fullmatch(
            self.request_id
        ):
            raise ValueError("request_id must be 8-128 safe characters")
        if not isinstance(self.occurred_at, datetime) or self.occurred_at.tzinfo is None:
            raise ValueError("occurred_at must be timezone-aware")
        if self.occurred_at.utcoffset() is None:
            raise ValueError("occurred_at must have a valid UTC offset")
        if self.outcome not in {"allowed", "denied", "error"}:
            raise ValueError("unsupported audit outcome")
        if self.reason not in _AUDIT_REASONS:
            raise ValueError("unsupported audit reason")
        if self.outcome != _EXPECTED_OUTCOMES.get(self.reason, "denied"):
            raise ValueError("audit reason and outcome are inconsistent")
        if (self.action, self.resource) not in {
            ("read", "model_registry"),
            ("ingest", "measurements"),
            ("rotate", "device_keys"),
        }:
            raise ValueError("unsupported audit action/resource pair")
        if self.action == "read" and (
            self.reason.startswith("measurement_")
            or self.reason.startswith("device_key_reload_")
        ):
            raise ValueError("device audit reasons require their matching action")
        if self.action == "ingest" and self.reason not in {
            "measurement_batch_accepted",
            "measurement_request_rejected",
            "measurement_request_error",
        }:
            raise ValueError("device ingestion audit requires a measurement reason")
        if self.action == "rotate":
            if self.reason not in {
                "device_key_reload_missing_bearer",
                "device_key_reload_oidc_not_configured",
                "device_key_reload_invalid_token",
                "device_key_reload_role_denied",
                "device_key_reload_scope_denied",
                "device_key_reload_requested",
                "device_key_reload_succeeded",
                "device_key_reload_failed",
            }:
                raise ValueError("device-key rotation audit requires a reload reason")
            if self.reason in {
                "device_key_reload_requested",
                "device_key_reload_succeeded",
                "device_key_reload_failed",
            } and (not self.actor_sub or not self.actor_issuer):
                raise ValueError("device-key reload operation requires a verified user identity")
        if self.actor_device_id is not None and (
            self.action != "ingest"
            or not isinstance(self.actor_device_id, str)
            or not self.actor_device_id.strip()
            or len(self.actor_device_id) > 256
        ):
            raise ValueError("actor_device_id is invalid for this audit event")
        if self.action == "ingest":
            if (
                isinstance(self.http_status, bool)
                or not isinstance(self.http_status, int)
                or not 100 <= self.http_status <= 599
            ):
                raise ValueError("ingestion audit requires a valid HTTP status")
            for field_name, value in (
                ("records_received", self.records_received),
                ("records_accepted", self.records_accepted),
            ):
                if value is not None and (
                    isinstance(value, bool) or not isinstance(value, int) or value < 0
                ):
                    raise ValueError(f"{field_name} must be a non-negative integer")
            if (
                self.records_received is not None
                and self.records_accepted is not None
                and self.records_accepted > self.records_received
            ):
                raise ValueError("records_accepted cannot exceed records_received")
            if self.reason == "measurement_batch_accepted":
                if (
                    not 200 <= self.http_status < 300
                    or self.actor_device_id is None
                    or self.records_received is None
                    or self.records_accepted != self.records_received
                ):
                    raise ValueError(
                        "accepted ingestion audit requires authenticated, complete counts"
                    )
            elif self.reason == "measurement_request_rejected":
                if not 400 <= self.http_status < 500 or self.records_accepted is not None:
                    raise ValueError("rejected ingestion audit requires a 4xx status")
            elif self.http_status < 500 or self.records_accepted is not None:
                raise ValueError("error ingestion audit requires a 5xx status")
        elif any(
            value is not None
            for value in (
                self.actor_device_id,
                self.http_status,
                self.records_received,
                self.records_accepted,
            )
        ):
            raise ValueError("device and HTTP fields are not valid for human registry audit")
        if self.actor_sub is not None and (
            not isinstance(self.actor_sub, str) or len(self.actor_sub) > 256
        ):
            raise ValueError("actor_sub must be at most 256 characters")
        if self.actor_issuer is not None and (
            not isinstance(self.actor_issuer, str) or len(self.actor_issuer) > 512
        ):
            raise ValueError("actor_issuer must be at most 512 characters")
        for field_name, values in (("roles", self.roles), ("scopes", self.scopes)):
            if not isinstance(values, tuple) or len(values) > 32:
                raise ValueError(f"{field_name} must be a tuple with at most 32 entries")
            if any(
                not isinstance(value, str) or not value or len(value) > 128
                for value in values
            ):
                raise ValueError(f"{field_name} contains an invalid entry")
        if self.models_returned is not None and (
            isinstance(self.models_returned, bool)
            or not isinstance(self.models_returned, int)
            or self.models_returned < 0
        ):
            raise ValueError("models_returned must be a non-negative integer")
        if self.action != "read" and self.models_returned is not None:
            raise ValueError("models_returned is only valid for model-registry audit")

    @property
    def event_type(self) -> str:
        """Return the persisted event type for this audited resource."""
        if self.action == "ingest":
            return "security.ingestion"
        if self.action == "rotate":
            return "security.credential_management"
        return "security.authorization"

    @property
    def level(self) -> str:
        """Map authorization decisions to a conservative log severity."""
        if self.outcome == "allowed":
            return "INFO"
        if self.outcome == "denied":
            return "WARNING"
        return "ERROR"

    def to_message(self) -> str:
        """Serialize bounded decision metadata, never credentials or request bodies."""
        payload = {
            "schema_version": 1,
            "action": self.action,
            "resource": self.resource,
            "outcome": self.outcome,
            "reason": self.reason,
            "actor_sub": self.actor_sub,
            "actor_issuer": self.actor_issuer,
            "actor_device_id": self.actor_device_id,
            "roles": list(self.roles),
            "scopes": list(self.scopes),
            "models_returned": self.models_returned,
            "http_status": self.http_status,
            "records_received": self.records_received,
            "records_accepted": self.records_accepted,
        }
        return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    def occurred_at_utc(self) -> datetime:
        """Return the event timestamp normalized to UTC."""
        return self.occurred_at.astimezone(timezone.utc)
