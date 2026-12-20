"""FastAPI tests for OIDC-protected human model-registry access."""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from iot_sensor_integrity.api import create_app  # noqa: E402
from iot_sensor_integrity.security.auth import (  # noqa: E402
    AuthSettings,
    DeviceKeyStore,
    MemoryReplayGuard,
)
from iot_sensor_integrity.security.oidc import (  # noqa: E402
    OIDCAuthenticationError,
    UserPrincipal,
)


class FakeOIDCVerifier:
    def __init__(self, principal: UserPrincipal | None = None) -> None:
        self.principal = principal or UserPrincipal(
            subject="mentor-01",
            issuer="https://identity.example.test/",
            audience=("iot-api",),
            roles=frozenset({"mentor"}),
            scopes=frozenset({"models:read"}),
            claims={"sub": "mentor-01"},
        )

    def verify(self, token: str) -> UserPrincipal:
        if token == "invalid":
            raise OIDCAuthenticationError("bad token")
        return self.principal


class FakeRegistry:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail

    def list_models(self):
        if self.fail:
            raise RuntimeError("private registry failure detail")
        return [
            {
                "model_name": "sensor-detector",
                "version": "1.0.0",
                "sha256": "a" * 64,
            }
        ]


class FakeMeasurementStore:
    def __init__(self) -> None:
        self.audit_events = []

    def store_dataframe(self, data, *, generator_version="0.1.0", random_seed=42):
        return len(data)

    def health_check(self):
        return {"status": "ok"}

    def record_security_event(self, event):
        self.audit_events.append(event)
        return len(self.audit_events)


class FailingAuditStore(FakeMeasurementStore):
    def record_security_event(self, event):
        raise RuntimeError("private database failure detail")


def build_client(*, verifier=None, registry=None, store=None):
    key_store = DeviceKeyStore(
        {"device-test": {"key-v1": "a-long-test-secret-with-at-least-32-bytes"}}
    )
    app = create_app(
        key_store=key_store,
        replay_guard=MemoryReplayGuard(),
        store=store or FakeMeasurementStore(),
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
        oidc_verifier=verifier,
        model_registry=registry,
    )
    client = TestClient(app)
    client.audit_store = app.state.measurement_store
    return client


def test_human_model_registry_endpoint_accepts_allowed_role() -> None:
    with build_client(
        verifier=FakeOIDCVerifier(),
        registry=FakeRegistry(),
    ) as client:
        response = client.get(
            "/api/v1/admin/models",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 200
    assert response.json()["subject"] == "mentor-01"
    assert response.json()["models"][0]["model_name"] == "sensor-detector"
    assert len(client.audit_store.audit_events) == 1
    audit = client.audit_store.audit_events[0]
    assert audit.outcome == "allowed"
    assert audit.reason == "access_granted"
    assert audit.models_returned == 1
    assert "valid-token" not in audit.to_message()


def test_human_model_registry_endpoint_rejects_missing_bearer_token() -> None:
    with build_client(
        verifier=FakeOIDCVerifier(),
        registry=FakeRegistry(),
    ) as client:
        response = client.get("/api/v1/admin/models")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert client.audit_store.audit_events[0].reason == "missing_bearer"


def test_human_model_registry_endpoint_rejects_invalid_oidc_token() -> None:
    with build_client(
        verifier=FakeOIDCVerifier(),
        registry=FakeRegistry(),
    ) as client:
        response = client.get(
            "/api/v1/admin/models",
            headers={"Authorization": "Bearer invalid"},
        )

    assert response.status_code == 401
    assert client.audit_store.audit_events[0].reason == "invalid_token"
    assert "bad token" not in client.audit_store.audit_events[0].to_message()
    assert "Bearer " not in client.audit_store.audit_events[0].to_message()


def test_human_model_registry_endpoint_enforces_roles() -> None:
    participant = UserPrincipal(
        subject="participant-01",
        issuer="https://identity.example.test/",
        audience=("iot-api",),
        roles=frozenset({"participant"}),
        scopes=frozenset(),
        claims={"sub": "participant-01"},
    )
    with build_client(
        verifier=FakeOIDCVerifier(participant),
        registry=FakeRegistry(),
    ) as client:
        response = client.get(
            "/api/v1/admin/models",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 403
    assert client.audit_store.audit_events[0].reason == "role_denied"


def test_human_model_registry_endpoint_requires_models_read_scope() -> None:
    principal = UserPrincipal(
        subject="mentor-without-scope",
        issuer="https://identity.example.test/",
        audience=("iot-api",),
        roles=frozenset({"mentor"}),
        scopes=frozenset({"monitoring:read"}),
        claims={"sub": "mentor-without-scope"},
    )
    with build_client(
        verifier=FakeOIDCVerifier(principal),
        registry=FakeRegistry(),
    ) as client:
        response = client.get(
            "/api/v1/admin/models",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 403
    assert client.audit_store.audit_events[0].reason == "scope_denied"
    assert "valid-token" not in client.audit_store.audit_events[0].to_message()


def test_human_model_registry_endpoint_is_disabled_without_oidc_configuration() -> None:
    with build_client(verifier=None, registry=FakeRegistry()) as client:
        response = client.get(
            "/api/v1/admin/models",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 503
    assert client.audit_store.audit_events[0].reason == "oidc_not_configured"


def test_human_model_registry_endpoint_requires_registry() -> None:
    with build_client(verifier=FakeOIDCVerifier(), registry=None) as client:
        response = client.get(
            "/api/v1/admin/models",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 503



def test_human_model_registry_endpoint_audits_registry_failures() -> None:
    with build_client(
        verifier=FakeOIDCVerifier(),
        registry=FakeRegistry(fail=True),
    ) as client:
        response = client.get(
            "/api/v1/admin/models",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 503
    event = client.audit_store.audit_events[0]
    assert event.outcome == "error"
    assert event.reason == "registry_read_failed"
    assert "private registry failure detail" not in event.to_message()


def test_human_model_registry_endpoint_fails_closed_when_audit_store_is_down() -> None:
    with build_client(
        verifier=FakeOIDCVerifier(),
        registry=FakeRegistry(),
        store=FailingAuditStore(),
    ) as client:
        response = client.get("/api/v1/admin/models")

    assert response.status_code == 503
    assert response.json()["detail"] == "Security audit storage is unavailable"
