"""OIDC/JWT validation for human users, separate from device HMAC."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


class OIDCAuthenticationError(ValueError):
    """Raised when an external identity token is invalid."""


_ALLOWED_ASYMMETRIC_ALGORITHMS = frozenset(
    {
        "RS256", "RS384", "RS512",
        "PS256", "PS384", "PS512",
        "ES256", "ES384", "ES512",
        "EdDSA",
    }
)


class SigningKey(Protocol):
    key: Any


class JWKSClient(Protocol):
    def get_signing_key_from_jwt(self, token: str) -> SigningKey:
        """Resolve the signing key identified by a JWT kid."""


@dataclass(frozen=True)
class OIDCSettings:
    """OIDC resource-server validation policy; this module never issues tokens."""

    issuer: str
    audience: str
    jwks_url: str
    algorithms: tuple[str, ...] = ("RS256",)
    leeway_seconds: int = 30
    role_claim: str = "roles"
    keycloak_client_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.issuer, str) or not self.issuer.strip():
            raise ValueError("OIDC issuer must be a non-empty string")
        if not isinstance(self.audience, str) or not self.audience.strip():
            raise ValueError("OIDC audience must be a non-empty string")
        if not isinstance(self.jwks_url, str) or not self.jwks_url.startswith(("https://", "http://")):
            raise ValueError("OIDC JWKS URL must be an HTTP(S) URL")
        if not self.algorithms or any(
            not isinstance(item, str) or item not in _ALLOWED_ASYMMETRIC_ALGORITHMS
            for item in self.algorithms
        ):
            raise ValueError(
                "OIDC algorithms must be approved asymmetric signing algorithms"
            )
        if isinstance(self.leeway_seconds, bool) or self.leeway_seconds < 0:
            raise ValueError("leeway_seconds cannot be negative")
        if not isinstance(self.role_claim, str) or not self.role_claim.strip():
            raise ValueError("role_claim must be a non-empty string")


@dataclass(frozen=True)
class UserPrincipal:
    """Validated human-user identity and authorization claims."""

    subject: str
    issuer: str
    audience: tuple[str, ...]
    roles: frozenset[str]
    scopes: frozenset[str]
    claims: dict[str, Any]

    def has_any_role(self, allowed_roles: set[str] | frozenset[str]) -> bool:
        """Return whether the principal holds at least one allowed role."""
        return bool(self.roles.intersection(allowed_roles))

    def has_all_scopes(self, required_scopes: set[str] | frozenset[str]) -> bool:
        """Return whether all requested OAuth scopes are present."""
        return set(required_scopes).issubset(self.scopes)


class OIDCVerifier:
    """Validate signed OIDC access tokens against a configured issuer/JWKS.

    The verifier is a resource-server component only. User registration,
    password handling, authorization-code flows, refresh tokens, and token
    issuance belong to the external Identity Provider.
    """

    def __init__(
        self,
        settings: OIDCSettings,
        *,
        jwks_client: JWKSClient | None = None,
    ) -> None:
        self.settings = settings
        if jwks_client is None:
            try:
                import jwt
            except ImportError as exc:  # pragma: no cover - optional extra
                raise RuntimeError(
                    "Install the 'auth-user' extra to validate OIDC/JWT tokens"
                ) from exc
            jwks_client = jwt.PyJWKClient(
                settings.jwks_url,
                cache_keys=True,
            )
        self._jwks_client = jwks_client

    @staticmethod
    def _as_string_set(value: Any, field: str) -> set[str]:
        if value is None:
            return set()
        if isinstance(value, str):
            values = value.split()
        elif isinstance(value, (list, tuple, set)):
            values = list(value)
        else:
            raise OIDCAuthenticationError(f"JWT claim {field!r} has an invalid type")
        if any(not isinstance(item, str) or not item.strip() for item in values):
            raise OIDCAuthenticationError(f"JWT claim {field!r} contains invalid values")
        return {item.strip() for item in values}

    def _extract_roles(self, claims: dict[str, Any]) -> set[str]:
        roles = self._as_string_set(
            claims.get(self.settings.role_claim),
            self.settings.role_claim,
        )
        if not roles:
            roles = self._as_string_set(claims.get("groups"), "groups")

        # Keycloak commonly nests realm/client roles rather than placing them
        # at the top level. These are merged with the configured direct claim.
        realm_access = claims.get("realm_access")
        if isinstance(realm_access, dict):
            roles.update(self._as_string_set(realm_access.get("roles"), "realm_access.roles"))

        client_id = self.settings.keycloak_client_id
        resource_access = claims.get("resource_access")
        if client_id and isinstance(resource_access, dict):
            client_access = resource_access.get(client_id)
            if isinstance(client_access, dict):
                roles.update(
                    self._as_string_set(
                        client_access.get("roles"),
                        f"resource_access.{client_id}.roles",
                    )
                )
        return roles

    def verify(self, token: str) -> UserPrincipal:
        """Verify signature, issuer, audience, expiry and required claims."""
        if not isinstance(token, str) or not token.strip():
            raise OIDCAuthenticationError("Bearer token is required")
        try:
            import jwt

            header = jwt.get_unverified_header(token)
            algorithm = header.get("alg")
            key_id = header.get("kid")
            if algorithm not in self.settings.algorithms:
                raise OIDCAuthenticationError("JWT algorithm is not allowed")
            if not isinstance(key_id, str) or not key_id:
                raise OIDCAuthenticationError("JWT key identifier is missing")

            signing_key = self._jwks_client.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=list(self.settings.algorithms),
                issuer=self.settings.issuer,
                audience=self.settings.audience,
                leeway=self.settings.leeway_seconds,
                options={
                    "require": ["iss", "aud", "sub", "exp", "iat"],
                    "verify_signature": True,
                    "verify_iss": True,
                    "verify_aud": True,
                    "verify_exp": True,
                    "verify_iat": True,
                },
            )
        except OIDCAuthenticationError:
            raise
        except Exception as exc:  # noqa: BLE001 - do not leak JWT/JWKS internals
            raise OIDCAuthenticationError("OIDC token validation failed") from exc

        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject.strip():
            raise OIDCAuthenticationError("OIDC subject is invalid")

        audience_claim = claims.get("aud")
        audiences = (
            (audience_claim,)
            if isinstance(audience_claim, str)
            else tuple(audience_claim)
            if isinstance(audience_claim, list) and all(isinstance(x, str) for x in audience_claim)
            else ()
        )
        return UserPrincipal(
            subject=subject,
            issuer=str(claims["iss"]),
            audience=audiences,
            roles=frozenset(self._extract_roles(claims)),
            scopes=frozenset(
                self._as_string_set(claims.get("scope", claims.get("scp")), "scope")
            ),
            claims=dict(claims),
        )
