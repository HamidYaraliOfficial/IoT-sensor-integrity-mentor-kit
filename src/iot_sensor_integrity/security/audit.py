"""Structured, secret-safe audit records for security authorization decisions."""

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
    }
)
_REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{8,128}$")


@dataclass(frozen=True)
class SecurityAuditEvent:
    """Immutable authorization decision; never contains a credential or raw token."""

    request_id: str
    occurred_at: datetime
    outcome: AuditOutcome
    reason: str
    actor_sub: str | None = None
    actor_issuer: str | None = None
    roles: tuple[str, ...] = ()
    scopes: tuple[str, ...] = ()
    models_returned: int | None = None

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
        if (self.outcome == "allowed") != (self.reason == "access_granted"):
            raise ValueError("access_granted is only valid for an allowed outcome")
        if self.outcome == "error" and self.reason != "registry_read_failed":
            raise ValueError("unsupported audit error reason")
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

    @property
    def level(self) -> str:
        """Map authorization decisions to a conservative log severity."""
        if self.outcome == "allowed":
            return "INFO"
        if self.outcome == "denied":
            return "WARNING"
        return "ERROR"

    def to_message(self) -> str:
        """Serialize only bounded identity/decision metadata, never credentials."""
        payload = {
            "schema_version": 1,
            "action": "read",
            "resource": "model_registry",
            "outcome": self.outcome,
            "reason": self.reason,
            "actor_sub": self.actor_sub,
            "actor_issuer": self.actor_issuer,
            "roles": list(self.roles),
            "scopes": list(self.scopes),
            "models_returned": self.models_returned,
        }
        return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    def occurred_at_utc(self) -> datetime:
        """Return the event timestamp normalized to UTC."""
        return self.occurred_at.astimezone(timezone.utc)
