"""Device authentication and request integrity helpers."""

from .oidc import OIDCAuthenticationError, OIDCSettings, OIDCVerifier, UserPrincipal
from .auth import (
    AuthenticationError,
    DeviceKeyStore,
    MemoryReplayGuard,
    ReplayGuard,
    RedisReplayGuard,
    sign_request,
    verify_request,
)

__all__ = [
    "AuthenticationError",
    "OIDCAuthenticationError",
    "OIDCSettings",
    "OIDCVerifier",
    "UserPrincipal",
    "DeviceKeyStore",
    "MemoryReplayGuard",
    "ReplayGuard",
    "RedisReplayGuard",
    "sign_request",
    "verify_request",
]
