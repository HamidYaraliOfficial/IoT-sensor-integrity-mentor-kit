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
    client.device_key_store = key_store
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


def test_device_key_reload_endpoint_requires_admin_role_and_rotate_scope(
    monkeypatch,
) -> None:
    from iot_sensor_integrity.security.audit import SecurityAuditEvent

    participant = UserPrincipal(
        subject="mentor-01",
        issuer="https://identity.example.test/",
        audience=("iot-api",),
        roles=frozenset({"mentor"}),
        scopes=frozenset({"device-keys:rotate"}),
        claims={"sub": "mentor-01"},
    )
    client = build_client(
        verifier=FakeOIDCVerifier(participant),
        registry=FakeRegistry(),
    )
    with client:
        response = client.post(
            "/api/v1/admin/device-keys/reload",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 403
    event = client.audit_store.audit_events[-1]
    assert isinstance(event, SecurityAuditEvent)
    assert event.reason == "device_key_reload_role_denied"
    assert event.actor_sub == "mentor-01"
    assert "valid-token" not in event.to_message()


def test_device_key_reload_endpoint_rejects_admin_without_rotate_scope() -> None:
    administrator = UserPrincipal(
        subject="admin-without-scope",
        issuer="https://identity.example.test/",
        audience=("iot-api",),
        roles=frozenset({"administrator"}),
        scopes=frozenset({"models:read"}),
        claims={"sub": "admin-without-scope"},
    )
    client = build_client(
        verifier=FakeOIDCVerifier(administrator),
        registry=FakeRegistry(),
    )
    with client:
        response = client.post(
            "/api/v1/admin/device-keys/reload",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 403
    assert client.audit_store.audit_events[-1].reason == "device_key_reload_scope_denied"


def test_device_key_reload_endpoint_reloads_only_the_current_api_process(
    monkeypatch,
) -> None:
    import json

    administrator = UserPrincipal(
        subject="admin-01",
        issuer="https://identity.example.test/",
        audience=("iot-api",),
        roles=frozenset({"administrator"}),
        scopes=frozenset({"device-keys:rotate"}),
        claims={"sub": "admin-01"},
    )
    new_secret = "device-key-v2-secret-with-at-least-32-bytes"
    monkeypatch.delenv("IOT_DEVICE_KEYS_JSON_FILE", raising=False)
    monkeypatch.setenv(
        "IOT_DEVICE_KEYS_JSON",
        json.dumps({"sensor-01": {"key-v2": new_secret}}),
    )
    client = build_client(
        verifier=FakeOIDCVerifier(administrator),
        registry=FakeRegistry(),
    )

    with client:
        response = client.post(
            "/api/v1/admin/device-keys/reload",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 200
    assert response.headers["x-request-id"] == response.json()["request_id"]
    assert response.json()["scope"] == "this_api_process"
    assert client.device_key_store.get("sensor-01", "key-v2") == new_secret.encode("utf-8")
    from iot_sensor_integrity.security.auth import AuthenticationError
    with pytest.raises(AuthenticationError, match="Unknown device or key"):
        client.device_key_store.get("device-test", "key-v1")

    assert [event.reason for event in client.audit_store.audit_events] == [
        "device_key_reload_requested",
        "device_key_reload_succeeded",
    ]
    assert all("valid-token" not in event.to_message() for event in client.audit_store.audit_events)
    assert all(new_secret not in event.to_message() for event in client.audit_store.audit_events)


def test_device_key_reload_endpoint_fails_closed_and_keeps_old_keys_on_invalid_config(
    monkeypatch,
) -> None:
    import json

    administrator = UserPrincipal(
        subject="admin-01",
        issuer="https://identity.example.test/",
        audience=("iot-api",),
        roles=frozenset({"administrator"}),
        scopes=frozenset({"device-keys:rotate"}),
        claims={"sub": "admin-01"},
    )
    monkeypatch.delenv("IOT_DEVICE_KEYS_JSON_FILE", raising=False)
    monkeypatch.setenv(
        "IOT_DEVICE_KEYS_JSON",
        json.dumps({"sensor-01": {"key-v2": "too-short"}}),
    )
    client = build_client(
        verifier=FakeOIDCVerifier(administrator),
        registry=FakeRegistry(),
    )

    with client:
        response = client.post(
            "/api/v1/admin/device-keys/reload",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 503
    assert "existing active key mapping was retained" in response.json()["detail"]
    assert client.device_key_store.get("device-test", "key-v1") == (
        b"a-long-test-secret-with-at-least-32-bytes"
    )
    assert [event.reason for event in client.audit_store.audit_events] == [
        "device_key_reload_requested",
        "device_key_reload_failed",
    ]
    assert all("too-short" not in event.to_message() for event in client.audit_store.audit_events)


def test_device_key_reload_endpoint_does_not_reload_when_intent_audit_fails(
    monkeypatch,
) -> None:
    import json

    administrator = UserPrincipal(
        subject="admin-01",
        issuer="https://identity.example.test/",
        audience=("iot-api",),
        roles=frozenset({"administrator"}),
        scopes=frozenset({"device-keys:rotate"}),
        claims={"sub": "admin-01"},
    )
    monkeypatch.delenv("IOT_DEVICE_KEYS_JSON_FILE", raising=False)
    monkeypatch.setenv(
        "IOT_DEVICE_KEYS_JSON",
        json.dumps({"sensor-01": {"key-v2": "device-key-v2-secret-with-at-least-32-bytes"}}),
    )
    failing_store = FailingAuditStore()
    client = build_client(
        verifier=FakeOIDCVerifier(administrator),
        registry=FakeRegistry(),
        store=failing_store,
    )

    with client:
        response = client.post(
            "/api/v1/admin/device-keys/reload",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 503
    assert "reload was not attempted" in response.json()["detail"]
    assert client.device_key_store.get("device-test", "key-v1") == (
        b"a-long-test-secret-with-at-least-32-bytes"
    )


def test_device_key_reload_endpoint_reports_uncertain_audit_after_reload(
    monkeypatch,
) -> None:
    import json

    administrator = UserPrincipal(
        subject="admin-01",
        issuer="https://identity.example.test/",
        audience=("iot-api",),
        roles=frozenset({"administrator"}),
        scopes=frozenset({"device-keys:rotate"}),
        claims={"sub": "admin-01"},
    )
    new_secret = "device-key-v2-secret-with-at-least-32-bytes"
    monkeypatch.delenv("IOT_DEVICE_KEYS_JSON_FILE", raising=False)
    monkeypatch.setenv(
        "IOT_DEVICE_KEYS_JSON",
        json.dumps({"sensor-01": {"key-v2": new_secret}}),
    )

    class FailsOnFinalAudit(FakeMeasurementStore):
        def record_security_event(self, event):
            if self.audit_events:
                raise RuntimeError("private audit persistence failure")
            self.audit_events.append(event)
            return len(self.audit_events)

    audit_store = FailsOnFinalAudit()
    client = build_client(
        verifier=FakeOIDCVerifier(administrator),
        registry=FakeRegistry(),
        store=audit_store,
    )

    with client:
        response = client.post(
            "/api/v1/admin/device-keys/reload",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 503
    assert "reload completed" in response.json()["detail"]
    assert client.device_key_store.get("sensor-01", "key-v2") == new_secret.encode("utf-8")
    assert [event.reason for event in audit_store.audit_events] == [
        "device_key_reload_requested"
    ]
    assert "valid-token" not in audit_store.audit_events[0].to_message()


def test_device_key_reload_endpoint_requires_bearer_and_audits_denial() -> None:
    client = build_client(
        verifier=FakeOIDCVerifier(),
        registry=FakeRegistry(),
    )
    with client:
        response = client.post("/api/v1/admin/device-keys/reload")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.headers["x-request-id"]
    event = client.audit_store.audit_events[-1]
    assert event.reason == "device_key_reload_missing_bearer"
    assert event.outcome == "denied"


def test_device_key_reload_endpoint_rejects_invalid_oidc_token() -> None:
    client = build_client(
        verifier=FakeOIDCVerifier(),
        registry=FakeRegistry(),
    )
    with client:
        response = client.post(
            "/api/v1/admin/device-keys/reload",
            headers={"Authorization": "Bearer invalid"},
        )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    event = client.audit_store.audit_events[-1]
    assert event.reason == "device_key_reload_invalid_token"
    assert event.actor_sub is None
    assert event.outcome == "denied"
    assert "Authorization" not in event.to_message()


def test_device_key_reload_endpoint_is_disabled_without_oidc_configuration(
    monkeypatch,
) -> None:
    for name in (
        "IOT_OIDC_ISSUER",
        "IOT_OIDC_AUDIENCE",
        "IOT_OIDC_JWKS_URL",
    ):
        monkeypatch.delenv(name, raising=False)

    client = build_client(verifier=None, registry=FakeRegistry())
    with client:
        response = client.post(
            "/api/v1/admin/device-keys/reload",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 503
    event = client.audit_store.audit_events[-1]
    assert event.reason == "device_key_reload_oidc_not_configured"
    assert event.outcome == "denied"


def test_device_key_reload_endpoint_supports_a_separately_configured_operator_role(
    monkeypatch,
) -> None:
    import json

    operator = UserPrincipal(
        subject="security-operator-01",
        issuer="https://identity.example.test/",
        audience=("iot-api",),
        roles=frozenset({"security-operator"}),
        scopes=frozenset({"device-keys:rotate"}),
        claims={"sub": "security-operator-01"},
    )
    monkeypatch.setenv("IOT_OIDC_KEY_ROTATION_ROLES", "security-operator")
    monkeypatch.delenv("IOT_DEVICE_KEYS_JSON_FILE", raising=False)
    monkeypatch.setenv(
        "IOT_DEVICE_KEYS_JSON",
        json.dumps(
            {"sensor-01": {"key-v2": "device-key-v2-secret-with-at-least-32-bytes"}}
        ),
    )
    client = build_client(
        verifier=FakeOIDCVerifier(operator),
        registry=FakeRegistry(),
    )

    with client:
        response = client.post(
            "/api/v1/admin/device-keys/reload",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 200
    assert response.json()["scope"] == "this_api_process"
    assert client.audit_store.audit_events[-1].reason == "device_key_reload_succeeded"
