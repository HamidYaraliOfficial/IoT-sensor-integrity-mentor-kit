"""OIDC/JWT validation tests using a local RSA key and an injected JWKS client."""

from __future__ import annotations

import time
from types import SimpleNamespace
from typing import Any

import pytest

pytest.importorskip("jwt")
pytest.importorskip("cryptography")

import jwt  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402

from iot_sensor_integrity.security import (  # noqa: E402
    OIDCAuthenticationError,
    OIDCSettings,
    OIDCVerifier,
)


class StaticJWKS:
    def __init__(self, public_key: Any, key_id: str = "test-key") -> None:
        self.public_key = public_key
        self.key_id = key_id

    def get_signing_key_from_jwt(self, token: str):
        header = jwt.get_unverified_header(token)
        if header.get("kid") != self.key_id:
            raise KeyError("unknown key id")
        return SimpleNamespace(key=self.public_key)


@pytest.fixture
def oidc_material():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    settings = OIDCSettings(
        issuer="https://identity.example.test/",
        audience="iot-sensor-api",
        jwks_url="https://identity.example.test/.well-known/jwks.json",
        algorithms=("RS256",),
        leeway_seconds=0,
    )
    verifier = OIDCVerifier(
        settings,
        jwks_client=StaticJWKS(private_key.public_key()),
    )
    return private_key, settings, verifier


def make_token(private_key, settings, **overrides):
    now = int(time.time())
    claims = {
        "iss": settings.issuer,
        "aud": settings.audience,
        "sub": "user-123",
        "iat": now,
        "exp": now + 300,
        "roles": ["mentor", "researcher"],
        "scope": "models:read monitoring:read",
    }
    claims.update(overrides)
    return jwt.encode(
        claims,
        private_key,
        algorithm="RS256",
        headers={"kid": "test-key"},
    )


def test_valid_oidc_token_returns_user_roles_scopes_and_audience(oidc_material):
    private_key, settings, verifier = oidc_material

    principal = verifier.verify(make_token(private_key, settings))

    assert principal.subject == "user-123"
    assert principal.issuer == settings.issuer
    assert principal.audience == (settings.audience,)
    assert principal.has_any_role({"mentor"})
    assert principal.has_any_role({"administrator", "researcher"})
    assert principal.has_all_scopes({"models:read"})
    assert not principal.has_all_scopes({"models:write"})


@pytest.mark.parametrize(
    "overrides",
    [
        {"iss": "https://attacker.example.test/"},
        {"aud": "different-api"},
        {"exp": 1},
        {"sub": ""},
    ],
)
def test_invalid_issuer_audience_expiry_or_subject_is_rejected(oidc_material, overrides):
    private_key, settings, verifier = oidc_material
    token = make_token(private_key, settings, **overrides)

    with pytest.raises(OIDCAuthenticationError):
        verifier.verify(token)


def test_missing_required_claims_are_rejected(oidc_material):
    private_key, settings, verifier = oidc_material
    now = int(time.time())
    token = jwt.encode(
        {
            "iss": settings.issuer,
            "aud": settings.audience,
            "iat": now,
            "exp": now + 300,
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "test-key"},
    )

    with pytest.raises(OIDCAuthenticationError):
        verifier.verify(token)


def test_unapproved_algorithm_is_rejected_before_key_lookup(oidc_material):
    private_key, settings, verifier = oidc_material
    token = jwt.encode(
        {
            "iss": settings.issuer,
            "aud": settings.audience,
            "sub": "user-123",
            "iat": int(time.time()),
            "exp": int(time.time()) + 300,
        },
        key=None,
        algorithm="none",
        headers={"kid": "test-key"},
    )

    with pytest.raises(OIDCAuthenticationError, match="algorithm"):
        verifier.verify(token)


def test_unknown_key_id_and_signature_tampering_are_rejected(oidc_material):
    private_key, settings, verifier = oidc_material
    token = make_token(private_key, settings)
    segments = token.split(".")
    tampered = ".".join([segments[0], segments[1], "AAAA"])

    with pytest.raises(OIDCAuthenticationError):
        verifier.verify(tampered)

    with pytest.raises(OIDCAuthenticationError):
        verifier.verify(
            jwt.encode(
                {
                    "iss": settings.issuer,
                    "aud": settings.audience,
                    "sub": "user-123",
                    "iat": int(time.time()),
                    "exp": int(time.time()) + 300,
                },
                private_key,
                algorithm="RS256",
                headers={"kid": "unknown-key"},
            )
        )


def test_keycloak_nested_roles_are_supported(oidc_material):
    private_key, settings, _ = oidc_material
    verifier = OIDCVerifier(
        OIDCSettings(
            issuer=settings.issuer,
            audience=settings.audience,
            jwks_url=settings.jwks_url,
            keycloak_client_id="iot-api",
        ),
        jwks_client=StaticJWKS(private_key.public_key()),
    )
    token = make_token(
        private_key,
        settings,
        roles=None,
        realm_access={"roles": ["administrator"]},
        resource_access={"iot-api": {"roles": ["model-reader"]}},
    )

    principal = verifier.verify(token)

    assert principal.has_any_role({"administrator"})
    assert principal.has_any_role({"model-reader"})


def test_invalid_oidc_settings_are_rejected():
    with pytest.raises(ValueError, match="issuer"):
        OIDCSettings("", "api", "https://identity.example.test/jwks")
    with pytest.raises(ValueError, match="algorithms"):
        OIDCSettings(
            "https://idp.example.test/",
            "api",
            "https://idp.example.test/jwks",
            algorithms=("none",),
        )
