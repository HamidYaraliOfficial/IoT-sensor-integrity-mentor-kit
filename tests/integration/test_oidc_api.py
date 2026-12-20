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
    def list_models(self):
        return [
            {
                "model_name": "sensor-detector",
                "version": "1.0.0",
                "sha256": "a" * 64,
            }
        ]


class FakeMeasurementStore:
    def store_dataframe(self, data, *, generator_version="0.1.0", random_seed=42):
        return len(data)

    def health_check(self):
        return {"status": "ok"}


def build_client(*, verifier=None, registry=None):
    key_store = DeviceKeyStore(
        {"device-test": {"key-v1": "a-long-test-secret-with-at-least-32-bytes"}}
    )
    app = create_app(
        key_store=key_store,
        replay_guard=MemoryReplayGuard(),
        store=FakeMeasurementStore(),
        settings=AuthSettings(max_clock_skew_seconds=300, nonce_ttl_seconds=600),
        oidc_verifier=verifier,
        model_registry=registry,
    )
    return TestClient(app)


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


def test_human_model_registry_endpoint_rejects_missing_bearer_token() -> None:
    with build_client(
        verifier=FakeOIDCVerifier(),
        registry=FakeRegistry(),
    ) as client:
        response = client.get("/api/v1/admin/models")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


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


def test_human_model_registry_endpoint_is_disabled_without_oidc_configuration() -> None:
    with build_client(verifier=None, registry=FakeRegistry()) as client:
        response = client.get(
            "/api/v1/admin/models",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 503


def test_human_model_registry_endpoint_requires_registry() -> None:
    with build_client(verifier=FakeOIDCVerifier(), registry=None) as client:
        response = client.get(
            "/api/v1/admin/models",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 503
