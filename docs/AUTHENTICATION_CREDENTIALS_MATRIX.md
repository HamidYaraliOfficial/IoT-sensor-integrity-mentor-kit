# Authentication and Credential Inventory

This inventory is the compact cross-component reference for authentication in
this repository. It distinguishes mechanisms implemented in source code from
external identity, transport, and deployment responsibilities. The code-backed
narrative is in [Authentication Architecture](AUTHENTICATION_ARCHITECTURE.md);
the [sequence diagram](diagrams/authentication_flow.mmd) shows the request
boundaries together.

## 1. Trust boundaries at a glance

| Boundary | Caller / identity | Mechanism | Main implementation |
|---|---|---|---|
| Device to HTTP ingestion | Sensor or trusted gateway | Per-request HMAC-SHA256, timestamp, nonce, shared replay protection, authenticated-device rate limit | `security/auth.py`, `api/app.py` |
| Human administration | Human user | External OIDC access token, JWT/JWKS validation, role and scope authorization | `security/oidc.py`, `api/app.py` |
| Operator to API workers | Trusted operator process | OIDC Bearer token plus explicit direct worker URL inventory; sequential process-scoped reload | `security/key_reload.py`, `api/app.py` |
| MQTT transport | MQTT Bridge process | MQTT 5 client certificate authentication using mutual TLS | `ingestion/mqtt_bridge.py` |
| MQTT device publisher | Sensor or gateway publishing to Broker | Broker-side client certificate authentication and per-device topic ACL; deployment/Broker policy | Broker configuration; the bridge does not create Broker policy |
| Prometheus scrape | Monitoring scraper | Dedicated static Bearer token when exporter binds off-loopback | `ingestion/prometheus_exporter.py` |
| Infrastructure access | API, exporter, worker | PostgreSQL and Redis connection credentials | Deployment connection URLs and secret delivery |

These are separate credentials. A device HMAC signature is not a JWT or a
reusable Bearer token. The Prometheus Bearer token is not an OIDC access token.
The MQTT Bridge certificate identifies the bridge process to the Broker; it
does not replace the per-device HMAC proof checked by the HTTP API.

## 2. Credential inventory and handling

| Credential / material | Owner and consumer | Source / configuration | Validation or use | Important boundary |
|---|---|---|---|---|
| Device HMAC secret | Individual device; API verifier | `IOT_DEVICE_KEYS_JSON` or `IOT_DEVICE_KEYS_JSON_FILE` | At least 32 UTF-8 bytes; resolved by `device_id + key_id`; used for HMAC-SHA256 | Secret is held in the API process key store. Use a protected, read-only mounted file or a managed secret provider in production. Never commit or log it. |
| Device `key_id` | Device and API | HMAC request header `X-Key-ID` | Selects a key version for the authenticated device | Identifier is not secret; a key ID without the secret cannot sign a valid request. |
| HMAC signature | One signed request | `X-Signature` header / MQTT 5 User Property | Recomputed from method, path, device ID, key ID, timestamp, nonce, and raw-body digest; constant-time comparison | Request-scoped integrity/authentication proof, not a bearer credential. |
| Timestamp and nonce | One signed request | `X-Timestamp`, `X-Nonce` | Clock-skew validation; nonce claimed only after valid HMAC | Nonces are retained by a bounded in-memory guard in local development or shared Redis in distributed deployments. Raw nonce is not stored in the Redis key name. |
| OIDC access token | Human user; API resource server | Authorization header: `Bearer <access-token>`; issuer/audience/JWKS configured with `IOT_OIDC_ISSUER`, `IOT_OIDC_AUDIENCE`, `IOT_OIDC_JWKS_URL` | Signature, allowed asymmetric algorithm, `kid`, issuer, audience, required `sub/exp/iat`, then role and scope | Issued by an external IdP. Do not send an ID token. The repository does not issue, store, refresh, or introspect tokens. |
| Operator reload access token | Trusted rotation operator; reload CLI | `IOT_DEVICE_KEY_RELOAD_BEARER_TOKEN`, injected from a deployment secret store | Sent as an Authorization Bearer header to each direct worker URL; API validates OIDC, role and `device-keys:rotate` scope | Never pass as a CLI argument, URL/query parameter, output, or log. Redirects are rejected rather than followed. The token is not stored by the CLI. |
| OIDC role and scope claims | Human user; API authorization layer | JWT claims such as `roles`, `groups`, Keycloak realm/client roles, and `scope`/`scp` | Role allowlist plus required scope are evaluated separately | Registry read requires `models:read`; device-key reload requires `device-keys:rotate` and the configured key-administration role. |
| JWKS public signing key | API verifier | Retrieved from configured JWKS URL | Selected by JWT `kid`, cached by the JWKS client | Public material; HTTPS and availability of the external IdP/JWKS endpoint are production dependencies. |
| MQTT Bridge client certificate | MQTT Bridge process; Broker | `IOT_MQTT_CLIENT_CERTFILE` | Presented in MQTT 5 TLS handshake | Identifies the Bridge client, not every publishing device. Certificate issuance, renewal, revocation, and private-key protection are deployment-owned. |
| MQTT Bridge private key | MQTT Bridge process | `IOT_MQTT_CLIENT_KEYFILE` | Proves possession of the Bridge certificate's private key during mTLS | Store with restrictive filesystem permissions or a platform secret facility; never commit or log it. |
| MQTT Broker CA bundle | MQTT Bridge process | `IOT_MQTT_CA_CERTFILE` | Validates the Broker certificate; certificate verification remains enabled | Must be a trusted CA bundle for the target Broker. The code does not operate a production CA. |
| Prometheus Bearer token | Monitoring system; standalone exporter | `IOT_METRICS_BEARER_TOKEN` | When configured, compared with `Authorization: Bearer ...` using `hmac.compare_digest()` | Optional only for loopback binding; required and at least 32 characters for a non-loopback bind. It does not provide transport encryption. |
| PostgreSQL credentials | API, monitoring exporter, workers | `IOT_POSTGRES_URL` and related migration URL | PostgreSQL driver connection and database role permissions | Infrastructure credential; deliver through a secret manager and use a least-privilege runtime role. |
| Redis credentials | API, workers, exporter | `IOT_REDIS_URL` (use `rediss://` when Redis TLS is configured) | Redis client connection for replay guard, rate limiting, streams, and monitoring | Infrastructure credential; Redis ACL/TLS, HA, persistence, and rotation must be configured by deployment. |

## 3. Device HTTP request flow

1. The device serializes the exact body bytes and creates a timestamp and unique nonce.
2. `canonical_request()` binds the HTTP method, request path, device ID, key ID,
   timestamp, nonce, and SHA-256 digest of the exact body bytes.
3. `sign_request()` signs the canonical bytes with the device's HMAC secret and
   emits `X-Device-ID`, `X-Key-ID`, `X-Timestamp`, `X-Nonce`, and
   `X-Signature`.
4. The API enforces the signed route, content type, and streamed body-size
   limit. `verify_request()` validates the timestamp, resolves the key,
   recomputes and compares the HMAC, then claims the nonce atomically.
5. The rate limiter is applied to the authenticated device ID. Only then does
   the API parse JSON, validate the batch and sensor ownership, and persist the
   measurements with the corresponding audit event.

The default request budget is 120 requests per 60 seconds per device. The
request body limit defaults to 1 MB and the batch limit to 5,000 records.
Production rejects process-local replay and rate-limit implementations and
requires shared Redis and PostgreSQL configuration.

## 4. Human OIDC request flow

1. The user authenticates with the external Identity Provider.
2. The IdP issues an access token for this API audience.
3. The client sends the token in the HTTP Authorization Bearer header.
4. `OIDCVerifier.verify()` resolves the signing key using `kid` and JWKS,
   restricts the allowed asymmetric algorithm, and validates the signature,
   issuer, audience, expiry, issued-at time, and required claims.
5. The API extracts roles/scopes and evaluates the endpoint policy.
6. Authorization outcomes are written to `system_logs`; if the audit store is
   unavailable, the protected endpoint fails closed.

| Endpoint | Required policy | Resulting privilege |
|---|---|---|
| `GET /api/v1/admin/models` | Valid access token + configured role allowlist (default: administrator, mentor, researcher) + `models:read` | Read model-registry metadata; model files are not returned by this endpoint |
| `POST /api/v1/admin/device-keys/reload` | Valid access token + `IOT_OIDC_KEY_ROTATION_ROLES` (default: administrator) + `device-keys:rotate` | Atomically reload the key map in the receiving API process only |

The API is a resource server, not an Identity Provider. Login, password
handling, registration, password reset, MFA, authorization-code/PKCE flow,
token issuance, refresh, account lifecycle, and emergency token revocation
remain external IdP responsibilities. The verifier does not call an OAuth
introspection or revocation endpoint.

## 5. MQTT Bridge flow and mutual TLS semantics

1. A device publishes to the Broker using a device certificate. Production
   Broker policy must require/validate that certificate and restrict that
   device to its own topic.
2. The Bridge independently connects as an MQTT 5 client with its own
   certificate and private key, validating the Broker certificate against the
   configured CA bundle.
3. The device's five HMAC request fields are transported as MQTT 5 User
   Properties with the original payload bytes.
4. The Bridge checks the topic device ID against `X-Device-ID` and forwards
   the payload bytes and properties to the signed HTTP measurements endpoint.
5. The HTTP API performs the authoritative HMAC, timestamp, nonce, replay,
   rate-limit, schema, and audit/storage checks. MQTT mTLS is an additional
   transport/client-identity boundary, not a replacement for this check.

The CI `mqtt-bridge` job creates temporary mTLS identities and a test Broker
with ACL rules. This verifies the software bridge flow; it does not prove that
a production Broker, certificate authority, device certificate fleet, topic
ACL policy, failover, or gateway hardware has been deployed and accepted.

## 6. Prometheus exporter flow

The exporter is a standalone HTTP process, separate from FastAPI and OIDC.
It binds to loopback by default. A loopback-only process may omit the token.
For any non-loopback bind, startup requires
`IOT_METRICS_BEARER_TOKEN` with at least 32 characters. If configured, the
same Bearer token is required on both `/metrics` and `/healthz`; invalid or
missing credentials receive 401. Authentication uses a constant-time
comparison.

A Bearer token alone does not encrypt the transport. For a remote scraper,
keep the exporter on a private network or use a TLS-terminating reverse proxy;
store the token in the Prometheus-side secret facility. The exporter omits
device IDs, sensor IDs, database URLs, and secret values from metric labels and
HTTP responses.

## 7. Audit and sensitive-data handling

The `SecurityAuditEvent` model supports ingestion, authorization, and
credential-management events. Successful ingestion and its audit event are
committed atomically. Human authorization and device-key reload decisions are
persisted in `system_logs`. The current audit payload intentionally excludes:

- Device secrets, MQTT private keys, PostgreSQL/Redis passwords, and Bearer
  token values.
- `Authorization` header contents, JWTs, HMAC signatures, and raw nonces.
- Raw measurement request bodies and raw exception text.

The application-level audit store is not a central SIEM, WORM archive,
tamper-evident remote log service, retention policy, or alert-routing system.

## 8. Rotation and deployment ownership

| Item | Implemented behavior | Remaining owner/action |
|---|---|---|
| Device HMAC key | Validated file/environment reload with atomic in-process map replacement; protected OIDC admin route records intent/result; operator CLI can sequentially address a supplied worker list | Secret manager/KMS/Vault/HSM integration; maintain an authoritative worker inventory; verify every worker and fleet-wide revocation; no automatic service discovery or distributed rollback |
| OIDC signing keys | API resolves public keys from configured JWKS | IdP owns signing-key lifecycle, token issuance, account lifecycle and revocation policy |
| Prometheus token | Read from process environment and checked per HTTP request | Generate/rotate via secret store; restart/reload exporter under deployment control |
| MQTT certificates | Bridge requires configured CA, client certificate and private key files | Operate CA, enrollment, issuance, expiry, revocation, ACLs and trust-bundle rotation |
| PostgreSQL/Redis credentials | Read from deployment connection URLs; API Production startup requires PostgreSQL `sslmode=verify-full` and Redis `rediss://` | Rotate through deployment secret manager; verify CA/hostname, ACL, HA/failover, connection-pool recovery and service restart/rollover |

The API now enforces `rediss://` for Redis and `sslmode=verify-full` for PostgreSQL at Production startup. Provisioning valid CA trust and hostnames is still an environment responsibility.

Production acceptance still requires TLS termination and network policy,
Redis HA/failover/ACL/TLS/persistence/capacity tests, KMS/HSM/Vault integration,
fleet-wide key rotation, operational IdP configuration, central audit delivery,
real Broker/device ACL and PKI validation, hardware-in-the-loop tests, and
production load/latency testing.

## 9. Code, documentation, and test map

| Concern | Source / evidence |
|---|---|
| Device HMAC, key store, canonical request, replay protection | `src/iot_sensor_integrity/security/auth.py`; `tests/test_auth.py` |
| HTTP ingestion, rate limiting, audit, storage binding | `src/iot_sensor_integrity/api/app.py`; `src/iot_sensor_integrity/security/rate_limit.py`; `tests/integration/test_ingestion_api.py` |
| OIDC/JWT, JWKS and principal extraction | `src/iot_sensor_integrity/security/oidc.py`; `tests/test_oidc_auth.py` |
| OIDC endpoints and key reload | `tests/integration/test_oidc_api.py` |
| Operator-side multi-worker reload | `src/iot_sensor_integrity/security/key_reload.py`; `tests/test_key_reload.py`; CLI `iot-integrity-reload-device-keys` |
| Redis replay and rate limiter | `tests/integration/test_redis_replay_guard.py`; `tests/integration/test_redis_rate_limiter.py` |
| PostgreSQL/Redis end-to-end ingestion | `tests/integration/test_api_postgres_redis_e2e.py` |
| MQTT mTLS bridge | `src/iot_sensor_integrity/ingestion/mqtt_bridge.py`; `tests/test_mqtt_bridge.py`; CI job `mqtt-bridge` |
| Prometheus Bearer authentication | `src/iot_sensor_integrity/ingestion/prometheus_exporter.py`; `tests/test_prometheus_exporter.py` |
| English architecture | `docs/AUTHENTICATION_ARCHITECTURE.md` |
| Production deployment runbook | `docs/AUTHENTICATION_PRODUCTION_READINESS_FA.md` |
| Persian code walkthrough and security guides | `docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md`; `docs/SECURITY_AUTHENTICATION_FA.md`; `docs/OIDC_RBAC_FA.md` |
| MQTT/Prometheus operations | `docs/MQTT_BRIDGE_FA.md`; `docs/DISTRIBUTED_ONLINE_WORKER_FA.md` |
| Unified request sequence | `docs/diagrams/authentication_flow.mmd` |
| Safe environment-variable placeholders for OIDC, MQTT Bridge, Prometheus, and the multi-worker reload CLI | `.env.example` |

Focused local checks:

```bash
pytest -q tests/test_auth.py tests/test_oidc_auth.py
pytest -q tests/integration/test_ingestion_api.py tests/integration/test_oidc_api.py
pytest -q tests/integration/test_redis_replay_guard.py tests/integration/test_redis_rate_limiter.py
pytest -q tests/test_key_reload.py
pytest -q tests/test_mqtt_bridge.py tests/test_prometheus_exporter.py
ruff check src tests
```
