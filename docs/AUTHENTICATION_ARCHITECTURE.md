# Authentication Architecture and Request Lifecycle

This document describes the authentication mechanisms that are implemented in this repository. It is intentionally code-backed: paths and symbols below refer to the current source tree, not to proposed or external features.

## 1. Scope and security boundaries

The service has two distinct trust boundaries:

1. **Device ingestion** uses a per-device shared secret and request-scoped HMAC-SHA256 authentication.
2. **Human administration** accepts externally issued OIDC/JWT access tokens and validates them as a resource server. The Identity Provider (IdP), not this repository, performs user sign-in and issues tokens.

These mechanisms are not interchangeable. A device HMAC signature is not a bearer token, and a human access token does not authenticate a sensor-ingestion request.

The implementation does not provide a local password database, login page, account registration, password reset, MFA, authorization-code flow, access-token issuance, or refresh-token issuance. Those account and session lifecycle responsibilities remain with the configured IdP.

### Implemented HTTP endpoints

| Method and path | Caller | Authentication and authorization |
|---|---|---|
| `POST /api/v1/measurements` | Device or trusted gateway | HMAC-SHA256, timestamp, nonce, shared replay protection, and per-device rate limit |
| `GET /api/v1/admin/models` | Human user | OIDC/JWT validation, configured role allowlist, and `models:read` scope |
| `POST /api/v1/admin/device-keys/reload` | Device-key administrator | OIDC/JWT validation, configured administration role, and `device-keys:rotate` scope |
| `GET /healthz` | Operator / health probe | No user authentication on the FastAPI ingestion API; reports service, storage, replay-guard, and rate-limiter health |
| `GET /metrics`, `GET /healthz` on the standalone Prometheus exporter | Prometheus scraper / monitoring operator | Optional Bearer token on loopback; mandatory Bearer token of at least 32 characters on non-loopback binds; both routes are protected when a token is configured |

The endpoint wiring is in `src/iot_sensor_integrity/api/app.py::create_app`.

## 2. Device authentication components

The device-authentication implementation is in `src/iot_sensor_integrity/security/auth.py`.

| Component | Responsibility |
|---|---|
| `DeviceKeyStore` | Resolves a device secret using `device_id` and `key_id`; loads JSON from an environment variable or mounted file and supports validated in-process reload |
| `canonical_request` | Builds the exact UTF-8 byte sequence that is signed and verified |
| `sign_request` | Generates the request timestamp, nonce, HMAC signature, and five authentication headers |
| `verify_request` | Validates headers, timestamp, key, signature, and replay claim before returning the authenticated device ID |
| `AuthSettings` | Defines the permitted clock skew and nonce retention interval |
| `MemoryReplayGuard` | Bounded, process-local replay protection for development and tests |
| `RedisReplayGuard` | Shared replay protection using atomic Redis `SET NX EX` |

### 2.1 Device credentials

A device is identified by the pair `device_id` and `key_id`. The key ID is a public identifier for a key version; the secret value is confidential.

The key store reads exactly one configured source:

- `IOT_DEVICE_KEYS_JSON`: JSON content for local development.
- `IOT_DEVICE_KEYS_JSON_FILE`: path to a UTF-8 JSON secret file, suitable for a read-only secret mount.

Setting both sources is rejected. Each configured secret must contain at least 32 UTF-8 bytes. Unknown device/key pairs and malformed configurations fail closed.

Example shape only (not a usable credential):

```json
{
  "sensor-01": {
    "key-v1": "REPLACE_WITH_A_RANDOM_SECRET_OF_AT_LEAST_32_BYTES"
  }
}
```

Real secrets must not be committed to Git, copied into issue comments, printed in application logs, or stored in test artifacts. Production secret delivery, file ownership, file permissions, backup, and rotation scheduling are deployment responsibilities. The current key store is not a KMS, HSM, or Vault integration.

### 2.2 Canonical request and signature

The signer and verifier must use the same HTTP method, path, identifiers, timestamp, nonce, and exact body bytes. The canonical byte sequence is the following newline-delimited representation:

```text
METHOD
PATH
DEVICE_ID
KEY_ID
TIMESTAMP
NONCE
SHA256(BODY)
```

The implementation in `canonical_request()`:

1. Uppercases and trims the HTTP method.
2. Retains the supplied path exactly.
3. appends the device ID, key ID, Unix timestamp, and nonce.
4. Appends the hexadecimal SHA-256 digest of the raw body.
5. Rejects line breaks in canonical fields and encodes the joined fields as UTF-8.

The signature is:

```python
message = canonical_request(method, path, device_id, key_id, timestamp, nonce, body)
signature = hmac.new(secret, message, hashlib.sha256).hexdigest()
```

`sign_request()` uses the current Unix time unless a timestamp is supplied. It generates a fresh nonce with `secrets.token_urlsafe(24)` unless one is explicitly supplied. It returns these headers:

| Header | Purpose |
|---|---|
| `X-Device-ID` | Device identity claimed by the signer |
| `X-Key-ID` | Secret version identifier |
| `X-Timestamp` | Unix timestamp in seconds |
| `X-Nonce` | Per-request random value |
| `X-Signature` | Hex-encoded HMAC-SHA256 |

A valid signature proves possession of the configured shared secret for the signed request. It does **not** prove that the physical sensor reading is truthful or accurate.

### 2.3 Verification order

`verify_request()` applies the following checks:

1. Validate the authentication timing policy, including that the nonce TTL is at least twice the maximum clock skew.
2. Normalize header names and require all five authentication headers.
3. Validate nonce shape and parse the timestamp.
4. Reject timestamps outside the configured clock-skew window.
5. Resolve the secret using the claimed device ID and key ID.
6. Rebuild the canonical message and recompute HMAC-SHA256.
7. Compare the calculated and supplied signatures with `hmac.compare_digest()`.
8. Atomically claim the nonce in the configured replay guard.
9. Return the device ID only after all checks succeed.

The nonce is claimed only after timestamp and signature verification. A duplicate nonce is rejected. Redis failures are converted to authentication failures; the API does not silently downgrade a distributed deployment to process-local replay protection.

## 3. Device HTTP request flow

The ingestion route is `POST /api/v1/measurements` in `src/iot_sensor_integrity/api/app.py`.

1. The API rejects query parameters on the signed route and requires `Content-Type: application/json`.
2. It enforces the body-size limit while streaming the request, including when a client omits `Content-Length`. The configured/default implementation limit is 1 MiB.
3. It passes the exact raw body bytes, method, path, headers, key lookup, and replay guard to the HMAC verifier. JSON parsing has not happened yet.
4. After HMAC and replay checks succeed, the verified device ID is attached to request state.
5. The rate limiter consumes a budget for that authenticated device. The default is 120 requests per 60-second sliding window; `IOT_DEVICE_RATE_LIMIT_REQUESTS` and `IOT_DEVICE_RATE_LIMIT_WINDOW_SECONDS` configure it.
6. The API parses UTF-8 JSON and validates the non-empty measurement batch, with a maximum of 5,000 records.
7. It rejects server-owned ground-truth fields, unsupported fields, malformed values, invalid sequence numbers, and a payload device ID that does not match the authenticated device.
8. The API binds the stored device identity to the authenticated header identity rather than trusting a caller-supplied device ID.
9. The measurement data and successful ingestion audit are committed together by the configured SQLite or PostgreSQL store. An audit-write failure prevents a successful acknowledgement.

The order matters: an unauthenticated caller cannot consume another device's rate-limit budget by merely supplying that device's ID, and malformed or modified body bytes cannot pass signature verification unless they are re-signed with the device secret.

### 3.1 Replay protection and rate limiting

`MemoryReplayGuard` is bounded and process-local. It is intended for development and tests, not multi-worker production.

`RedisReplayGuard` uses atomic Redis `SET key value NX EX ttl` semantics. The Redis key is derived from a SHA-256 digest of the device ID and nonce rather than exposing the raw nonce in the key name. The TTL must cover the complete timestamp acceptance interval.

`RedisSlidingWindowRateLimiter` in `src/iot_sensor_integrity/security/rate_limit.py` uses one Lua script to prune old events, count the active window, admit or reject a request, and update expiry atomically. Redis server time is authoritative across API workers. Device identifiers are hashed before being used as Redis key material.

When the rate limit is exceeded, the API returns HTTP 429 with `Retry-After` and rate-limit headers. If the Redis rate-limit backend is unavailable, the API fails closed with HTTP 503. A retryable online-processing failure may release a previously claimed nonce so the exact signed delivery can be retried; that behavior is limited to the configured online-processing path.

## 4. Human OIDC/JWT authentication

Human-token validation is implemented in `src/iot_sensor_integrity/security/oidc.py::OIDCVerifier`. The component is an OIDC resource-server verifier; it does not authenticate passwords or issue tokens.

### 4.1 Configuration

The verifier is enabled only when all three settings are provided:

| Environment variable | Meaning |
|---|---|
| `IOT_OIDC_ISSUER` | Expected token issuer |
| `IOT_OIDC_AUDIENCE` | Expected API audience |
| `IOT_OIDC_JWKS_URL` | JWKS endpoint used to resolve signing keys |

The optional settings include:

- `IOT_OIDC_ALGORITHMS`: comma-separated asymmetric algorithms; the default is `RS256`. The verifier rejects algorithms outside its hard-coded approved asymmetric set.
- `IOT_OIDC_LEEWAY_SECONDS`: allowed clock leeway; default 30 seconds.
- `IOT_OIDC_ROLE_CLAIM`: primary role claim; default `roles`.
- `IOT_OIDC_KEYCLOAK_CLIENT_ID`: enables extraction of client roles from Keycloak's `resource_access` claim.

In production, the API startup check requires HTTPS for the issuer and JWKS URL. The IdP, its signing keys, user lifecycle, and availability remain external dependencies.

### 4.2 Token validation

For a supplied bearer token, `OIDCVerifier.verify()`:

1. Reads the unverified JWT header only to identify the algorithm and `kid`; it does not trust those values as proof of identity.
2. Rejects algorithms not explicitly allowed and requires a non-empty key ID.
3. Resolves the public signing key through the configured JWKS client.
4. Uses the configured algorithm allowlist to verify the JWT signature.
5. Validates the configured issuer and audience.
6. Requires `iss`, `aud`, `sub`, `exp`, and `iat` claims and validates expiry and issued-at time with the configured leeway.
7. Extracts roles and scopes and returns a `UserPrincipal`.

The implementation does not configure an introspection or revocation-list lookup. A previously issued, correctly signed JWT is therefore evaluated according to its claims and expiry; emergency revocation and session termination are IdP/deployment concerns unless an additional revocation mechanism is introduced.

### 4.3 Role and scope extraction

The verifier extracts roles from the configured role claim (default `roles`), falling back to `groups` when the primary set is empty. It also merges Keycloak `realm_access.roles` and, when a client ID is configured, `resource_access.<client_id>.roles`.

Scopes are read from the `scope` claim or, when absent, from `scp`. A string is split on whitespace; a list/tuple/set is treated as individual values.

Authentication and authorization are separate decisions:

- An invalid or missing bearer token is an authentication failure (HTTP 401).
- A valid token whose principal lacks an allowed role or the required scope is denied (HTTP 403).
- An unavailable OIDC configuration or audit store causes a service failure (HTTP 503).

## 5. Human-protected endpoints

### 5.1 Model registry read

`GET /api/v1/admin/models` requires:

- A valid OIDC access token.
- At least one role in `IOT_OIDC_MODEL_READ_ROLES`; the default allowlist is `administrator,mentor,researcher`.
- The exact scope `models:read`.

Role and scope are checked independently. Holding an allowed role without the required scope is insufficient.

### 5.2 Device-key reload

`POST /api/v1/admin/device-keys/reload` requires:

- A valid OIDC access token.
- At least one role in `IOT_OIDC_KEY_ROTATION_ROLES`; the default is `administrator`.
- The exact scope `device-keys:rotate`.

The endpoint writes a credential-free `device_key_reload_requested` audit event before it attempts a reload. It calls `DeviceKeyStore.reload_from_environment()`, which reads and validates the complete candidate mapping before atomically replacing the active mapping in that API process. If the candidate is invalid, the previous mapping is retained and a failure event is written. The result is audited after the operation.

A successful response contains `scope=this_api_process`. This is deliberately narrow: the endpoint reloads only the process that received the request and does not broadcast to other workers or hosts. The route must be exposed only through a restricted management network and a properly secured TLS deployment.

### 5.3 Coordinated reload across API processes

The operator-side utility `src/iot_sensor_integrity/security/key_reload.py` provides the console command `iot-integrity-reload-device-keys`. It consumes an explicit JSON array of direct worker URLs from `IOT_DEVICE_KEY_RELOAD_WORKER_URLS_JSON`; it does not discover workers and must not be pointed at a load balancer. Each URL must use the exact reload path, contain no credentials/query/fragment, and use HTTPS unless it targets loopback for local testing. The list is limited to 128 endpoints.

The utility reads the OIDC access token from `IOT_DEVICE_KEY_RELOAD_BEARER_TOKEN`, never from command-line arguments. The token must have the same configured key-administration role and exact `device-keys:rotate` scope required by the API. `IOT_DEVICE_KEY_RELOAD_CA_BUNDLE` optionally supplies a private CA bundle, and `IOT_DEVICE_KEY_RELOAD_TIMEOUT_SECONDS` sets the per-worker timeout (1–300 seconds).

Run `iot-integrity-reload-device-keys --dry-run` to validate the endpoint list without sending requests, then run `iot-integrity-reload-device-keys` to perform the sequential reload. Every worker is attempted even after an earlier failure. A worker is counted as successful only when its response is HTTP 2xx and contains `status=reloaded`, `scope=this_api_process`, and a non-empty `request_id`. HTTP redirects are not followed; a redirect is reported as a failed HTTP response so the Bearer token is not forwarded to a different target. Exit code 0 means every configured endpoint was confirmed; 1 means partial/uncertain completion; 2 means invalid local configuration. A partial run has no automatic rollback: some workers may already have loaded the new map, so operators must reconcile each result before declaring fleet-wide rotation complete. The utility is an auditable execution client for a supplied worker inventory, not a central fleet controller, service-discovery mechanism, or KMS/Vault/HSM integration.

## 6. Credentials, tokens, and secret handling

| Material | Used by | Handling in this repository |
|---|---|---|
| Device HMAC secret | Sensor/gateway and API | Loaded from environment JSON or a mounted UTF-8 file; held in process memory by the key store; never intended for logs |
| `key_id` | Device request | Public version selector, not a secret |
| HMAC signature | One device request | Recomputed for every request and compared in constant time |
| Nonce | One device request | Random request identifier; claimed in replay storage with TTL |
| OIDC access token | Human caller | Supplied as a Bearer token and validated against JWKS/issuer/audience/claims |
| Operator reload access token | Multi-worker reload CLI | Read from `IOT_DEVICE_KEY_RELOAD_BEARER_TOKEN`; sent only as the Authorization header to each explicitly configured worker; never included in the report |
| Refresh token | Human/IdP session | Not issued, stored, or refreshed by this repository |
| JWKS public key | API verifier | Resolved from the configured IdP JWKS endpoint; public verification material |
| Prometheus exporter Bearer token | Prometheus scraper | Read from `IOT_METRICS_BEARER_TOKEN`; required for a non-loopback bind; compared in constant time and never logged |
| MQTT Bridge client certificate and private key | MQTT Bridge process | File paths from `IOT_MQTT_CLIENT_CERTFILE` and `IOT_MQTT_CLIENT_KEYFILE`; used for the bridge's mTLS client identity to the Broker |
| MQTT Broker CA certificate | MQTT Bridge process | File path from `IOT_MQTT_CA_CERTFILE`; used to validate the Broker certificate; certificate and key distribution/rotation remain deployment responsibilities |
| PostgreSQL / Redis connection credentials | API, exporter, and workers | Supplied through deployment connection URLs such as `IOT_POSTGRES_URL` and `IOT_REDIS_URL`; they are infrastructure credentials, not user/device tokens, and must be delivered through the deployment secret store |

The service audit model is defined in `src/iot_sensor_integrity/security/audit.py::SecurityAuditEvent`. It stores bounded identity and decision metadata such as request ID, outcome, reason, verified actor subject/issuer, roles/scopes, and ingestion counts. The design deliberately excludes bearer tokens, authorization headers, device secrets, HMAC signatures, raw nonces, and raw measurement bodies from audit messages.

### 6.1 File-based key rotation

The current key lifecycle mechanism supports file-based rotation, not centralized secret orchestration:

1. Create a new random secret and a new key ID using an approved secret-delivery mechanism.
2. Temporarily configure both old and new key IDs for the device.
3. Atomically replace the mounted secret file with correct ownership and restrictive permissions.
4. Reload each API process through the protected administration route, use `iot-integrity-reload-device-keys` with a direct URL for every worker, or perform a controlled rolling restart.
5. Move the device to the new key ID and verify successful signed requests.
6. Remove the old key ID from the secret file, publish the file atomically, and refresh every API process again.
7. Confirm that the old key ID is rejected and the new key ID remains accepted.

Deleting a key from the file does not remove the old key from a process that has not reloaded. Do not declare a fleet-wide revocation complete until every relevant worker/host has been refreshed and verified. See [Device Key Rotation Runbook](DEVICE_KEY_ROTATION_RUNBOOK_FA.md).

## 7. Security audit behavior

The ingestion middleware in `api/app.py` creates a request ID and audits rejected/error outcomes. The unverified `X-Device-ID` value is not stored as an authenticated actor. It is associated with an audit event only after HMAC and replay checks succeed.

For successful ingestion, the measurement batch and its corresponding audit event are stored atomically. For human administration, authorization outcomes and device-key reload intent/result events are written to `system_logs`. If the audit store is unavailable, protected operations fail closed rather than proceeding without the required record.

This is durable application-level audit storage. It is not, by itself, a central SIEM, immutable/WORM archive, tamper-evident remote log service, retention policy, or alert-routing system.

### 7.1 Prometheus Exporter Bearer authentication

The standalone monitoring exporter is a separate HTTP service implemented in
`src/iot_sensor_integrity/ingestion/prometheus_exporter.py`; it does not reuse
the FastAPI OIDC verifier and it does not issue or validate OIDC JWTs.

- Configuration: `IOT_METRICS_BEARER_TOKEN`, `IOT_METRICS_BIND_HOST`,
  `IOT_METRICS_PORT`, and `IOT_METRICS_REFRESH_SECONDS`.
- The default bind address is loopback (`127.0.0.1`). A loopback-only
  deployment may omit the Bearer token.
- A non-loopback bind is rejected unless a token is configured. The token must
  contain at least 32 characters.
- When configured, the same `Authorization: Bearer <token>` check protects
  both `GET /metrics` and `GET /healthz`. The comparison uses
  `hmac.compare_digest()`; failed requests receive HTTP 401 and a Bearer
  challenge.
- The HTTP handler does not log authorization headers or query strings.
  The token is read from the process environment and must not be put in Git,
  command-line arguments, public configuration, or logs.

This Bearer token is a monitoring-service credential, not an OIDC access
token and not a device HMAC secret. It grants access to the exporter's
read-only telemetry endpoints only. A Bearer token does not encrypt HTTP
traffic: when Prometheus runs on another host, keep the exporter on a private
network or place it behind a TLS-terminating reverse proxy and configure
Prometheus to read the token from its own secret store. Do not expose the
plain HTTP exporter directly to the public Internet.

### 7.2 MQTT 5 Bridge mutual TLS and forwarded device authentication

The MQTT adapter in `src/iot_sensor_integrity/ingestion/mqtt_bridge.py`
establishes an MQTT 5 client connection to the Broker using mutual TLS:

- `IOT_MQTT_CA_CERTFILE` supplies the CA bundle used to validate the Broker.
- `IOT_MQTT_CLIENT_CERTFILE` and `IOT_MQTT_CLIENT_KEYFILE` supply the
  bridge process's client certificate and private key.
- The bridge calls Paho's TLS setup with the CA, certificate, and key, and
  explicitly disables insecure certificate verification
  (`tls_insecure_set(False)`). Missing certificate files are rejected.
- The bridge's mTLS identity authenticates the **bridge client** to the
  Broker. It does not by itself authenticate every sensor publisher. The
  Broker must independently require client certificates for device
  publishers and enforce per-device topic ACLs, for example restricting a
  certificate to `iot/v1/devices/{device_id}/measurements`.
- A device signs the exact HTTP-equivalent request using the existing
  `sign_request()` contract. The five HMAC headers are carried as MQTT 5
  User Properties. The bridge checks that the topic's device ID matches
  `X-Device-ID`, then forwards the unchanged payload bytes and authentication
  properties to `POST /api/v1/measurements`.
- The HTTP API remains the final authentication authority: it verifies the
  HMAC, timestamp, nonce, replay claim, rate limit, schema, and audit/storage
  transaction. The MQTT certificate is not a replacement for the device
  HMAC credential.

The default bridge-to-API URL is loopback HTTP. A non-loopback API URL must
use HTTPS; production deployments still need a valid API certificate chain,
private network policy, Broker PKI lifecycle, device-side mTLS, and Broker ACL
configuration. The repository tests exercise the bridge using temporary mTLS
identities and an ACL-configured test Broker in CI, but those tests do not
deploy or operate the production Broker or its certificate authority.

## 8. HTTP response behavior

The following table summarizes the main status categories. The exact response body is route-specific.

| Status | Meaning in the authentication flows |
|---|---|
| 200 | Human authorization succeeded; for key reload, the current process was reloaded |
| 201 | Signed measurement batch accepted |
| 400 | Invalid signed-route query usage, request framing, or JSON syntax |
| 401 | Missing/invalid human bearer token or invalid device authentication |
| 403 | Authenticated human lacks role/scope, or payload identity conflicts with the authenticated device |
| 409 | Online sequence/replay conflict |
| 413 | Body or batch exceeds configured limits |
| 415 | Ingestion content type is not `application/json` |
| 422 | Authenticated payload fails structural or measurement validation |
| 425 | Online event arrived before a required prior sequence |
| 429 | Device rate limit or online queue backpressure |
| 503 | Required OIDC, database, Redis, rate-limit, or audit service is unavailable |

## 9. Configuration and local test commands

Install the relevant optional dependencies from the repository root:

```bash
python -m pip install -e ".[api,database,auth-distributed,auth-user]"
```

The documented device settings are shown in `.env.example`. Never replace the placeholders with real values in a committed file.

Run the focused tests:

```bash
pytest -q tests/test_auth.py tests/test_oidc_auth.py
pytest -q tests/integration/test_ingestion_api.py tests/integration/test_oidc_api.py
pytest -q tests/integration/test_redis_replay_guard.py tests/integration/test_redis_rate_limiter.py
pytest -q tests/test_key_reload.py
ruff check src tests
```

The GitHub Actions `api-integration` job installs the API, database, distributed-auth, and user-auth extras and runs the authenticated HTTP, OIDC, and PostgreSQL/Redis end-to-end tests. Separate jobs exercise Redis and PostgreSQL integration against service containers.

## 10. Verified implementation versus deployment work

### Implemented and exercised by repository tests

- Per-device HMAC-SHA256 request signing and verification.
- Raw-body authentication before JSON parsing.
- Timestamp validation and nonce TTL consistency checks.
- Bounded in-memory replay protection and atomic Redis replay protection.
- Shared Redis sliding-window per-device rate limiting with fail-closed behavior.
- OIDC/JWT validation using configured issuer, audience, JWKS, asymmetric algorithms, and required claims.
- Role and scope enforcement for model-registry read and device-key reload.
- Operator-side multi-worker key reload client validation, sequential execution, response-scope verification, and failure reporting (`tests/test_key_reload.py`).
- Credential-free audit records for accepted/rejected ingestion and human authorization/key administration.
- Atomic file-based key-map reload within one API process.
- API integration tests using Redis and PostgreSQL service containers in GitHub Actions.
- Prometheus Exporter Bearer authentication, loopback/non-loopback bind policy, constant-time comparison, and HTTP route tests.
- MQTT 5 Bridge mandatory client mTLS, Broker certificate verification, HMAC User Property forwarding, and a CI test Broker/ACL path.

### Not provided or not proven as a production deployment

- KMS, HSM, or Vault-backed key storage and automated secret delivery.
- Automatic worker discovery, centrally maintained fleet membership, distributed rollback/revocation orchestration, and background file watching. The operator CLI can address a supplied direct-worker inventory sequentially but cannot prove that the inventory contains every live process.
- A deployed production TLS terminator, certificate lifecycle, and network policy for the FastAPI API and non-loopback exporter. The API requires PostgreSQL `sslmode=verify-full` in production, but the CA chain, hostname, certificate lifecycle, and database-side TLS policy must still be provisioned and tested.
- Production MQTT Broker PKI, device-publisher mTLS enforcement, per-device ACLs, certificate issuance/revocation/rotation, and Broker/network operations.
- Production Redis HA/failover, persistence, capacity, and monitoring. The API rejects `redis://` and also rejects `rediss://` URLs without both an ACL username and password; CA trust, ACL policy, HA, and operational drills still require deployment evidence.
- Production IdP provisioning, account lifecycle, MFA, login UX, token issuance/refresh/revocation, and organization-specific role governance.
- Central SIEM forwarding, immutable audit archive, operational retention, and alert routing.
- Hardware-in-the-loop validation on real gateways/sensors and production traffic/load testing.

These are explicit deployment and operations boundaries. They must not be described as implemented merely because the local code or CI tests pass.

## 11. Code and documentation map

| Concern | Primary source |
|---|---|
| Device key loading, canonical request, HMAC, replay guards | `src/iot_sensor_integrity/security/auth.py` |
| OIDC/JWT validation and principal extraction | `src/iot_sensor_integrity/security/oidc.py` |
| Per-device rate limiting | `src/iot_sensor_integrity/security/rate_limit.py` |
| Prometheus Exporter Bearer authentication | `src/iot_sensor_integrity/ingestion/prometheus_exporter.py` |
| MQTT 5 Bridge mTLS and HMAC forwarding | `src/iot_sensor_integrity/ingestion/mqtt_bridge.py` |
| Security audit event model | `src/iot_sensor_integrity/security/audit.py` |
| Operator-side multi-worker key reload client | `src/iot_sensor_integrity/security/key_reload.py`; `tests/test_key_reload.py`; command `iot-integrity-reload-device-keys` |
| HTTP routes, middleware, request validation, storage wiring | `src/iot_sensor_integrity/api/app.py` |
| Device-authentication unit tests | `tests/test_auth.py` |
| OIDC verifier unit tests | `tests/test_oidc_auth.py` |
| Device HTTP integration tests | `tests/integration/test_ingestion_api.py` |
| Human OIDC and key-reload API tests | `tests/integration/test_oidc_api.py` |
| Redis replay and rate-limit integration tests | `tests/integration/test_redis_replay_guard.py`, `tests/integration/test_redis_rate_limiter.py` |
| PostgreSQL/Redis end-to-end ingestion test | `tests/integration/test_api_postgres_redis_e2e.py` |
| Prometheus Bearer, route, and bind-policy tests | `tests/test_prometheus_exporter.py` |
| MQTT bridge mTLS, HMAC-forwarding, and delivery tests | `tests/test_mqtt_bridge.py`; CI job `mqtt-bridge` starts temporary mTLS identities and an ACL-configured Mosquitto Broker |
| Authentication sequence diagram | `docs/diagrams/authentication_flow.mmd` |
| Persian code walkthrough | `docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md` |
| Production readiness and deployment runbook | `docs/AUTHENTICATION_PRODUCTION_READINESS_FA.md` |
| Persian security guide | `docs/SECURITY_AUTHENTICATION_FA.md` |
| Persian OIDC/RBAC guide | `docs/OIDC_RBAC_FA.md` |
| Authenticated ingestion API guide | `docs/AUTHENTICATED_INGESTION_API_FA.md` |
| Key rotation runbook | `docs/DEVICE_KEY_ROTATION_RUNBOOK_FA.md` |
| MQTT bridge and Broker requirements | `docs/MQTT_BRIDGE_FA.md` |
| Prometheus exporter deployment and Bearer policy | `docs/DISTRIBUTED_ONLINE_WORKER_FA.md` |
| Security audit and implementation status | `docs/FINAL_SECURITY_AUTHENTICATION_AUDIT_V1.6.md` |

## 12. Current CI evidence

The current `main` snapshot reviewed on 25 December 2026 is
`b0f8238292506c4ac5ec42af1d46702c8c0fc25c7ca08eec4130a5374e22be23`.
The following GitHub Actions push runs completed successfully for this
revision:

| Workflow | Run | Result |
|---|---:|---|
| Python CI | [51730804132](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51730804132) | 7/7 jobs successful |
| Clean OS acceptance | [51730804096](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51730804096) | 4/4 runners successful: Ubuntu/Windows × Python 3.11/3.12 |
| Gitleaks full-history scan | [51730804153](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51730804153) | Successful |

The Python CI run reported the following results:

| Test group | Result |
|---|---:|
| General unit suite, Python 3.11 | 700 passed, 18 skipped |
| General unit suite, Python 3.12 | 700 passed, 18 skipped |
| Authenticated API/OIDC integration | 74 passed |
| PostgreSQL integration | 28 passed |
| Redis replay/rate-limit/online-stream integration | 12 passed |
| TimescaleDB integration | 15 passed |
| MQTT 5 Bridge and test Broker | 23 passed |
| Ruff | Passed in the relevant jobs |

The 18 skips in each general unit job are optional-dependency tests not
installed in that minimal job; the OIDC unit test is among them because
PyJWT is not installed there. The dedicated `api-integration` job installs
the user-authentication extra and ran `tests/test_oidc_auth.py` together
with the authenticated API integration suites (74 passed). PostgreSQL,
Redis, TimescaleDB, and MQTT tests also ran in their dedicated service-backed
jobs; their results are not inferred from the general unit suite.

The multi-worker reload implementation and its HTTP-redirect rejection were
previously validated on code revision
`224de7deb294e6e3a47254c490ad708a0d4e2bd47d744dc86d7c91af648c0830`
(Python CI run `51273073116`, 7/7 jobs; Clean OS run `51273312687`,
4/4 runners; Gitleaks run `51273312683`). The newer `main` run above
is the current repository snapshot evidence. Historical test counts must
remain attached to their own commit SHA and must not be mixed with results
from another revision.

PR #19 is a separate, unmerged branch. Its successful checks do not change
the fact that its changes are not part of `main` until the required
independent review and merge have occurred.

CI success verifies only the code paths and hosted service containers
exercised by those jobs. It does not prove a production IdP, KMS/HSM/Vault,
TLS terminator, MQTT PKI/ACL, Redis/PostgreSQL HA, central SIEM/WORM,
hardware-in-the-loop, or production load deployment.
