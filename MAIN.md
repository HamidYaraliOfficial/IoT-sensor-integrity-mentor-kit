# IoT Sensor Integrity & Trust Analytics — Master Project Record

**Repository:** [HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit)  
**Maintainer:** Hamid Yarali  
**Authors listed in the current research manuscript:** Hamid Yarali; Hamed Yarali  
**Snapshot:** 27 December 2026

> This is the central technical and research index for the repository. It distinguishes implemented software, CI-verified behaviour, empirical results and external production acceptance. The presence of code or a passing CI job does not, by itself, establish deployment in a live industrial environment.

## گزارش تکمیل و وضعیت یکپارچه‌سازی

- [گزارش تکمیل و یکپارچه‌سازی پروژه](PROJECT_COMPLETION_REPORT_FA.txt)

## 1. Purpose and scope

The project is a software and hands-on research platform for assessing the trustworthiness of IoT and industrial sensor telemetry. It separates:
- **Authenticity:** whether a request was signed by a device credential accepted by the service.
- **Integrity:** whether the signed request body and request context match the verified signature.
- **Measurement trust:** whether a sensor value is plausible in view of temporal behaviour, operating limits and relationships among sensors.

A valid HMAC proves possession of a device key and protects the signed request. It does not prove that the physical value is correct; a compromised device with a valid key can still transmit a false measurement.

The repository covers synthetic-data and attack generation, authenticated ingestion, feature extraction, statistical/ML detection, event-level evaluation, storage, monitoring, dataset provenance and Persian educational material.

## 2. Architecture and repository map

The end-to-end processing path is:

`Data source → Ingestion → Schema/time/authentication checks → Feature extraction → Detector → Event aggregation/evaluation → Storage/audit → Reporting`

| Layer | Main locations | Responsibility |
|---|---|---|
| Data and simulation | `src/iot_sensor_integrity/simulation/`, `attacks/` | Deterministic telemetry and sensor manipulation scenarios |
| Ingestion | `src/iot_sensor_integrity/ingestion/`, `api/` | HTTP API, MQTT bridge, payload validation |
| Security | `src/iot_sensor_integrity/security/` | HMAC, replay control, OIDC/JWT, rate limiting, key reload |
| Detection and features | `detection/`, `features/` | Statistical and optional ML/DL detection; temporal features |
| Evaluation | `evaluation/` | Point, event, cross-domain, synthetic and robustness metrics |
| Registry and persistence | `registry/`, `database/`, `migrations/` | Dataset/model metadata, SQLite/PostgreSQL and integrity manifests |
| Monitoring and explanations | `monitoring/`, `explainability/`, `dashboard/` | Drift/trust monitoring, explainability and dashboards |
| Tests | `tests/`, `tests/integration/` | Unit and service-backed integration checks |
| Research | `experiments/scripts/`, `experiments/results/`, `docs/research/` | Public-dataset protocols, runners and evidence |

Architecture references:
- [System architecture diagram](docs/diagrams/system_architecture_overview.svg)
- [Authentication flow diagram](docs/diagrams/authentication_flow.mmd)
- [Authentication architecture](docs/AUTHENTICATION_ARCHITECTURE.md)

## 3. Authentication: components, request flow and credential handling

### 3.1 Device-authentication components

Primary code and tests:
- `src/iot_sensor_integrity/security/auth.py`
- `src/iot_sensor_integrity/security/rate_limit.py`
- `src/iot_sensor_integrity/api/app.py`
- `tests/test_auth.py`
- `tests/integration/test_ingestion_api.py`
- `tests/integration/test_redis_replay_guard.py`
- `tests/integration/test_redis_rate_limiter.py`

The HTTP measurement request is signed with HMAC-SHA256 over a canonical representation binding the HTTP method, request path, device identity, key identifier, timestamp, nonce and request-body digest. The server:
1. Enforces body-size and content-type limits.
2. Checks the timestamp against the configured clock-skew window.
3. Resolves the Device ID/Key ID in the configured key store.
4. Recomputes the HMAC and compares signatures in constant time.
5. Claims the nonce atomically to reject replay.
6. Parses and validates the JSON measurement payload.
7. Applies the device rate limit and persists the measurement with its required audit event.

Ground Truth fields are not accepted as device-supplied measurement features. A successful response contains a request identifier. An audit failure prevents the measurement batch from being committed.

### 3.2 Credential storage and rotation

- Device secrets are keyed by Device ID and Key ID and must contain at least 32 bytes.
- Configured sources are `IOT_DEVICE_KEYS_JSON` or `IOT_DEVICE_KEYS_JSON_FILE`; configuring both simultaneously is rejected.
- The production-oriented file path is intended to be mounted read-only from outside Git, with restricted process permissions.
- `DeviceKeyStore.reload_from_environment()` validates a candidate key map before atomically replacing the active in-process map. Failed validation preserves the prior map.
- `POST /api/v1/admin/device-keys/reload` reloads the receiving API process only.
- `iot-integrity-reload-device-keys` can contact a supplied list of direct worker URLs sequentially and verify each process-scoped response. It is not service discovery and does not provide distributed rollback.
- Direct KMS/HSM/Vault integration, automatic secret watching and authoritative worker discovery remain incomplete/external.

Never commit real secrets, access tokens, private keys or signing credentials to source control, screenshots or logs.

### 3.3 Replay protection and rate limiting

`RedisReplayGuard` uses an atomic Redis `SET NX EX` claim, with a digest-based key rather than storing the raw nonce. Production configuration fails closed when shared Redis is unavailable. The in-memory replay guard is limited to local development and tests; it is not a multi-worker replay defense. The shared Redis rate limiter uses atomic operations and is tested with independent clients.

Production guidance requires Redis TLS, ACL credentials, network restriction, suitable persistence and failover validation. Those environment-level guarantees must be demonstrated by the deployment operator.

### 3.4 Human administration and tokens

Primary code and tests:
- `src/iot_sensor_integrity/security/oidc.py`
- `tests/test_oidc_auth.py`
- `tests/integration/test_oidc_api.py`
- `docs/OIDC_RBAC_FA.md`

The service acts as an OIDC/JWT resource server. It validates externally issued access tokens using the configured issuer, audience, allowed signing algorithms, JWKS signing key, signature and required time/identity claims. The verified principal exposes roles and scopes for route authorization.

Protected administrative operations include model-registry access and device-key reload. The key-reload route requires an allowed administrative role and the exact `device-keys:rotate` scope, with an audit intent/result event.

The repository does **not** implement the identity provider's login page, password storage/reset, account lifecycle, MFA, authorization-code/PKCE exchange, access/refresh-token issuance or refresh-token storage. Those responsibilities belong to the configured external identity provider. The API validates access tokens; it does not mint them.

### 3.5 MQTT bridge boundary

The MQTT bridge forwards device messages to the authenticated HTTP ingestion path. Mutual TLS authenticates the bridge's connection to the broker; it does not automatically authenticate every publishing device. Device certificates, broker topic ACLs, CA lifecycle, rotation and revocation must be configured and tested on the real broker.

### 3.6 Sequence diagram

```mermaid
sequenceDiagram
    participant D as IoT Device
    participant A as FastAPI Ingestion API
    participant K as DeviceKeyStore
    participant R as Redis ReplayGuard
    participant L as Redis RateLimiter
    participant DB as Database and Audit Store
    D->>A: POST measurement + device/key/timestamp/nonce/signature
    A->>A: Size, content-type and timestamp checks
    A->>K: Resolve device/key secret
    K-->>A: Secret for HMAC verification
    A->>A: Verify canonical HMAC in constant time
    A->>R: Atomic nonce claim (SET NX EX)
    R-->>A: New nonce accepted / duplicate rejected
    A->>A: Parse JSON and validate measurement schema
    A->>L: Apply device rate limit
    L-->>A: Allowed / rate limit exceeded
    A->>DB: Store measurement and audit in one transaction
    DB-->>A: Commit / rollback
    A-->>D: Result + request ID
```

For human administration, the separate path is: external Identity Provider issues an access token; the API validates its JWT/JWKS claims; role/scope checks authorize the requested operation; the operation is audited. Device HMAC credentials and human OIDC tokens are distinct credential classes.

## 4. Public datasets and research evaluation

The manuscript is an empirical evaluation of established baselines. It does not claim a new detector architecture, zero-day detection, independent-plant generalization or production readiness.

| Dataset / experiment | Role and boundary | Principal result cited in the paper package |
|---|---|---|
| HAI 21.03 supervised LOCO | Five complete target captures from one HIL testbed; capture holdout, not five independent plants | Extra Trees, global temporal representation, threshold 0.75: mean Point F1 0.7166, Event F1 0.4959, eTaPR F1 0.6716 |
| HAI normal-only multivariate | Source-normal calibration transferred to five labelled captures; separate from supervised LOCO | Best reported mean Point F1 0.1335 and Event F1 0.0287; weak normal-only separation |
| HAI temporal-context LOCO | Five-fold complete-capture evaluation of causal temporal/global context | Observed pointwise gain; event-level gain not established by the exact small-sample test |
| HAI chronological within-capture | Future suffix within a known capture; not independent-capture transfer | Point F1 0.4642 ± 0.3237 and Event F1 0.3873 ± 0.3858 in the reported 80/20 protocol |
| HAI random within-capture | Diagnostic only; random split can expose temporal/capture leakage | Random-split RF Point F1 0.9869; interpret only beside the strict chronological/LOCO results |
| HAI PID-inspired ablation | Exploratory adapted feature set; unavailable control signals are not fabricated | No statistically supported incremental benefit beyond temporal features was established |
| BATADAL | Simulated C-Town water SCADA; normal-only calibration transfer, seven official attack windows | PCA at 0.25% source-normal FPR budget: Point F1 0.4346, Event F1 0.3182, eTaPR F1 0.6547; detected 7/7 events, target FPR 0.0107 |
| PIADE 1.0 | Operational downtime/performance-loss labels, not cyberattack ground truth | CUSUM Point F1 0.657 but FPR 0.990 and Event F1 0.000071; supplementary operational-integrity result only |

Raw third-party datasets are downloaded from pinned public sources at experiment runtime and are not redistributed in this repository. The HAI repository contains conflicting licence notices; the PIADE Zenodo Rights section lists CC BY 4.0; BATADAL file-specific terms are checked separately. Licence provenance and redistribution caveats are documented in the manuscript package.

## 4.1 Supplemental historical benchmark reports

The following reports preserve the original public-data evidence recorded on 25 December 2026. They are historical, protocol-specific records; where the 26 December reruns or the final submission package provide newer evidence, the newer SHA-bound artifacts and the manuscript package take precedence.

- [HAI 21.03 five-capture results](docs/research/HAI_21_03_FIVE_CAPTURE_RESULTS.md)
- [Initial PIADE public cross-device results](docs/research/PIADE_V1_PUBLIC_BENCHMARK_RESULTS.md)
- [Public benchmark baseline comparison](docs/research/PUBLIC_BENCHMARK_BASELINE_RESULTS_2026-12-25.md)
- [Manuscript positioning and research plan](docs/research/MANUSCRIPT_POSITIONING_AND_PLAN.md)

## 5. Reproducibility and experiment provenance

The submission package stores eight original experiment output groups and their GitHub Actions artifact metadata; eight experiment manifests and 48 manifest-listed output files verified by byte size and SHA-256; 16 derived CSV/JSON result tables; five PNG publication figures and five editable SVG sources; manuscript and supplementary information in Markdown, DOCX and PDF; reproduction scripts and the complete submission ZIP.

| Experiment | Dataset | Exact Actions artifact source commit | Runner path (source blob SHA) | Actions run / artifact |
|---|---|---|---|---|
| HAI supervised complete-capture LOCO | HAI 21.03 | `764c2fc959874d8b1bd57dddd2db0506694cc363855428e8b98a269aaecd97ad` | `experiments/scripts/run_hai_capture_loco_supervised.py` (`1057221b77f3e70772270498991b0770f0dafd9a3aa7424596ca3af6e06f77a3`) | [51846644495](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51846644495) / 17873060660 |
| HAI normal-only multivariate calibration | HAI 21.03 | `92c2f534bc2515bf2d9bebf9c7d27eabd80f69497086fb8e290ccf86c1b82c33` | `experiments/scripts/run_hai_feature_dimension_ablation.py` (`405d04a2cf09ae991d10be172480384566be61fac41345a3f0c203b47ad4377a`) | [51843837035](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51843837035) / 17871830509 |
| HAI temporal-context LOCO | HAI 21.03 | `f21caf5123fb36b62b537bd82719abbca6ffbd91a4790e8c3640fb36826211ab` | `experiments/scripts/run_hai_temporal_context_loco.py` (`78e4791acd08a666be47666b2c5ac94ed871d39b94577aa4bd01c672c3b90316`) | [51915630566](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51915630566) / 17899877106 |
| HAI PID-inspired LOCO | HAI 21.03 | `094c7729e2c9a38127b10e2e2ea77a6ee6c96088e8b008296b7e71f51800dbff` | `experiments/scripts/run_hai_physics_loco.py` (`6a5b0f8e0f33b05a4df643ee0909ffea85d86aed062500012476c08aea22111c`) | [51915415790](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51915415790) / 17901280803 |
| HAI chronological within-capture | HAI 21.03 | `7a62944faa52ee4f9c7b90743ab1baca93a4d07086fbeb335d9433054fdc58d0` | `experiments/scripts/run_hai_chronological.py` (`9479f650a2f293224f8f1e4ef89a63703aaa3832760e7c7c4fa58328a9fc8889`) | [51913664064](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51913664064) / 17898349972 |
| HAI random within-capture diagnostic | HAI 21.03 | `70fd83449ff39c4a023e5e9a5caeb791bd5a35fcb7dd5e8ad49a62259f72cfdb` | `experiments/scripts/run_hai_within_capture_random.py` (`a6cc1841b0f2d60057a60adfbaaf826cf021ca0823e0bb729faa0a6dce8f3263`) | [51910127796](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51910127796) / 17897780938 |
| BATADAL normal-only calibration transfer | BATADAL | `f54a2a10178f1c98b372e12bc78d9a08ea40aef0373716eab00d7c1a7aa28362` | `experiments/scripts/run_batadal_benchmark.py` (`e3f6c61da8da996f608cb7ae25c6709609fdd6836771d2ce8a2499ac94142873`) | [51849763923](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51849763923) / 17872783137 |
| PIADE cross-device operational-integrity evaluation | PIADE 1.0 | `5a89c822efdb68efcddf8bf40d8941c7f85e1c5ee137dfa7281bba305c65fda8` | `experiments/scripts/run_piade_public_benchmark.py` (`925330e6c23289b1445e39545378002242e59d447609f6cb5856c29ec4a7243d`) | [51817697066](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51817697066) / 17863907316 |

The original paper artifact source commits remain preserved in the provenance table below. Independent validation reruns completed on 26 December 2026—including the five-fold PID ablation and all 20 PIADE directed transfers—are separately documented with artifact hashes, integrity checks, paired statistics and reproducibility comparisons in [the rerun validation record](docs/research/EXPERIMENT_RERUN_VALIDATION_2026-12-26.md).

The source commit in this table is the exact `workflow_run.head_sha` embedded in the retained Actions artifact metadata. The runner blob SHA identifies the file version present in that commit. It is intentionally not replaced by a later branch head, even when later commits updated documentation or refactored the runner.
 
### Reproduction commands

From `docs/research/PAPER_SUBMISSION_V1.0/`:

```bash
python reproduce_results.py --artifacts-root source_artifacts --output-dir data
python build_figures.py --data-dir data --output-dir figures
python validate_submission_package.py
python build_paper_assets.py --root .
```

The result reproduction step validates original artifacts and rebuilds derived tables. It does not retrain models or regenerate original predictions. Full model reruns require the public datasets, dependencies and the experiment-runner scripts under `experiments/scripts/`.

## 6. Manuscript and publication assets

- [Manuscript Markdown](docs/research/PAPER_SUBMISSION_V1.0/MANUSCRIPT_SUBMISSION_V1.0.md)
- [Supplementary information Markdown](docs/research/PAPER_SUBMISSION_V1.0/SUPPLEMENTARY_INFORMATION_V1.0.md)
- [Manuscript DOCX](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Manuscript_V1.0.docx)
- [Manuscript PDF](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Manuscript_V1.0.pdf)
- [Supplement DOCX](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Supplementary_Information_V1.0.docx)
- [Supplement PDF](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Supplementary_Information_V1.0.pdf)
- [Complete ZIP bundle](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Submission_Bundle_V1.0.zip)
- [Author finalization checklist](docs/research/PAPER_SUBMISSION_V1.0/AUTHOR_FINALIZATION_CHECKLIST_V1.0.md)
- [Rights and bibliography audit](docs/research/PAPER_SUBMISSION_V1.0/qa/REFERENCE_AND_LICENCE_AUDIT.md)

The manuscript lists **Hamid Yarali** and **Hamed Yarali**. Both authors must confirm the author order, actual affiliations, CRediT contributions, corresponding-author email, funding/competing-interest declarations and final approval. No affiliation, contribution, email or author consent is invented here.

## 7. Verification and CI

The current `main` snapshot remains at commit `b0f8238292506c4ac5ec42af1d46702c8c0fc25c7ca08eec4130a5374e22be23`; the complete research integration is proposed by [PR #29](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/29) from `research/manuscript-finalized-2026-12-25`. The PR page is the live source for its current HEAD SHA. The following **15/15** pull-request workflows completed successfully on the exact validation HEAD `16eb19b703ba2fb743e6fe0d33565e23717b2984e063e3fe31bc4939a25c621b` on 27 December 2026:

| Check | Actions run | Result |
|---|---:|---|
| Python CI (7 jobs; Python 3.11/3.12 and service integrations) | 52069946247 | Pass |
| Windows/Ubuntu × Python 3.11/3.12 | 52069946273 | Pass |
| Gitleaks full-history scan | 52069946261 | Pass |
| Dependency Review | 52069946271 | Pass |
| SBOM and supply-chain audit | 52069946241 | Pass |
| Manuscript and bibliography validation | 52069946326 | Pass |
| BATADAL benchmark | 52069946211 | Pass |
| HAI multivariate feature-dimension ablation | 52069946181 | Pass |
| HAI supervised capture LOCO | 52069946239 | Pass |
| HAI five-capture attack benchmark | 52069946237 | Pass |
| HAI chronological within-capture | 52069946253 | Pass |
| HAI random-split diagnostic | 52069946281 | Pass |
| HAI temporal-context LOCO | 52069946232 | Pass |
| HAI physics-informed LOCO | 52069946221 | Pass |
| Synthetic detector/robustness benchmark | 52069946210 | Pass |

The dedicated Python CI run completed all seven jobs successfully, including API/OIDC, Redis, PostgreSQL, TimescaleDB and MQTT integration on validation SHA `16eb19b...`. Later documentation-only commits triggered a fresh set of 15 workflows on the live PR HEAD. Their results must be checked against that exact SHA in the PR before claiming a pass; the earlier 15/15 result must not be transferred to a later commit. These results do not mean the research files are already merged into `main`. PR #29 remains open, technically mergeable, and has no independent approving review. No branch protection bypass or self-approval has been used.

A passing workflow validates only the specific commit and configured test scope. It does not imply a configured external identity provider/MFA tenant; production KMS/Vault/HSM or broker PKI; independent physical-site ground truth; production gateway/sensor/HIL testing; CUDA/GPU performance on target hardware; or SIEM/WORM, operational failover or disaster recovery acceptance.

## 8. Outstanding external and author-side gates

1. **Authorship and paper declarations:** both authors must confirm authorship, order, affiliation, CRediT roles, corresponding email, funding, conflicts and approval.
2. **Journal selection:** choose a venue and apply its template, reference rules, length/figure limits and publication declarations.
3. **Dataset and asset rights:** resolve the HAI licence metadata conflict; for PIADE, preserve CC BY 4.0 attribution and verify any file-specific/third-party restrictions; verify BATADAL file-specific terms before redistributing source data or third-party assets.
4. **Independent validation:** obtain a separately collected physical-site or independently operated testbed dataset with auditable labels before claiming cross-plant generalization.
5. **Production security:** configure and test real IdP/MFA, TLS/PKI, KMS/HSM/Vault, broker device certificates/ACLs, Redis/PostgreSQL HA, SIEM/WORM, backup and recovery.
6. **Hardware acceptance:** test actual sensors/gateways and CUDA/GPU/edge resource requirements on target hardware.
7. **Repository governance and release:** obtain an independent approval and merge PR #29; PR #19 and PR #21 have already been integrated into the consolidation branch; verify branch-protection contexts; obtain rights-holder approval and execute the official release workflow.

Do not mark any of these external gates complete without evidence from the responsible owner or environment.

## 9. Maintainer and author record

- **Primary maintainer:** [Hamid Yarali](https://github.com/HamidYaraliOfficial)
- **Paper author list currently drafted:** Hamid Yarali; Hamed Yarali
- **GitHub:** https://github.com/HamidYaraliOfficial
- **Repository:** https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit


## 10. Branch integration and protected-main status

The full branch audit is recorded in [BRANCH_INTEGRATION_AUDIT_2026-12-27.md](docs/BRANCH_INTEGRATION_AUDIT_2026-12-27.md).

- Consolidation branch: `research/manuscript-finalized-2026-12-25`, HEAD `b2132116d43378c487f54d906b9f77834a2aa15ae0581b8b99efce8f831f9314` (audit snapshot; subsequent documentation commits may advance it).
- Protected `main` remains at `b0f8238292506c4ac5ec42af1d46702c8c0fc25c7ca08eec4130a5374e22be23`; compare was 643 ahead and 0 behind at the audit snapshot.
- PR #19, #21, #23–#27 and #30–#34 have been merged into the consolidation branch. Earlier PR #1–#8, #11–#14, #16 and #18 remain merged into `main`.
- PR #9, #10, #20, #28 and the no-PR paired-inference branch are retained in integration history without reverting newer file versions. PR #22 is already an ancestor through the PIADE branch.
- PR #29 is the consolidation PR to `main`. It is technically mergeable but requires an independent approving review. The exact-head CI snapshot at the audit SHA had 16 runs: 11 queued, 2 pending and 3 in progress; these are not passes.

Do not treat a successful workflow on an earlier SHA as validation of a later HEAD. Do not bypass main protection or publish v1.6 without genuine rights-holder approval.


## 11. Post-merge repository status — 27 December 2026

**This section supersedes the pre-merge status snapshots in Sections 8 and 10 above.** Those sections accurately describe the state at the time they were written, but PR #29 has since been merged.

- PR [#29](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/29) was merged into protected main on 27 December 2026 at 17:42:59 UTC.
- Merge commit: af19e286aa59b67673953d332e2033edd3e5a8e2cc2f290dd460c636f2283fbf.
- The live main branch was checked after the merge and returned the exact same SHA.
- The merged tree contains MAIN.md, PROJECT_COMPLETION_REPORT_FA.txt, the full docs/research/PAPER_SUBMISSION_V1.0/ package, five figure pairs, result CSVs, source artifacts, manifests, reproduction utilities and QA records.
- Post-merge workflows are tracked on [GitHub Actions](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions?query=branch%3Amain). Their status is commit-specific; results from an earlier SHA must not be reassigned to the merge commit or later commits.
- The package build and validation for v1.6 completed successfully in workflow run [#52146919364](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52146919364). Its separate promotion workflow [#52147648622](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52147648622) did not create a promotion PR because the repository secret V1_6_PROMOTION_TOKEN was not configured at run time.

The merge to main is complete. It does not complete author declarations, journal selection, third-party rights clearance, independent field validation or Production infrastructure acceptance.


## 12. Latest documentation integration and post-merge verification — 27 December 2026

This section supersedes the older main/PR status snapshots above.

- PR [#29](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/29) merged the consolidated research/code package into protected `main`; merge commit: [af19e286aa59b67673953d332e2033edd3e5a8e2cc2f290dd460c636f2283fbf](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/commit/af19e286aa59b67673953d332e2033edd3e5a8e2cc2f290dd460c636f2283fbf).
- PR [#38](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/38) then merged the research workflow, result summaries, manuscript links, figures gallery and closeout-document updates; merge commit: [fe3c9a01e2b5dea15c77d0f23ffee09673eb21bc223f836949ad7b0f5f6b659e](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/commit/fe3c9a01e2b5dea15c77d0f23ffee09673eb21bc223f836949ad7b0f5f6b659e).
- On the exact PR #38 merge SHA `fe3c9a01...`, four post-merge Actions workflows completed successfully: Python CI (7/7 jobs), Windows/Ubuntu clean-OS acceptance (4/4), Gitleaks (1/1) and manuscript/bibliography validation (1/1). Total: **13/13 jobs passed**.
  - [Python CI run #52152274090](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52152274090)
  - [Clean OS run #52152274123](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52152274123)
  - [Gitleaks run #52152274080](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52152274080)
  - [Manuscript validation run #52152274121](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52152274121)

The repository includes editable and PDF manuscript files, supplementary Word/PDF documents, the ZIP submission bundle, five PNG/SVG figure pairs, sixteen derived CSV result tables, eight source-artifact groups, manifests, Persian translation and comprehensive Persian summary. See the [README research package index](README.md#research-completion-and-results) and [package index](docs/research/PAPER_SUBMISSION_V1.0/PAPER_SUBMISSION_V1.0_INDEX.md).

The CI result above validates only the specified software and documentation test scope on that exact SHA. It does not complete the author confirmations, journal selection, dataset/third-party rights clearance, v1.6 artifact promotion, independent industrial field validation, or production infrastructure acceptance. Old branch refs are not considered deleted merely because their commit histories have been integrated; branch cleanup remains a separately verified repository-governance task.


## 13. Final integration and post-merge validation — 27 December 2026

This section supersedes earlier current-status references to the PR #38 merge SHA.

- PR #39 (documentation links/status) merged into protected `main`: `6ff4568aa787b23f0ac0ce2a14a2c86918f6317bbb82683b28af1f3302819ebf`.
- PR #40 (Dependabot consolidation) merged into protected `main`: `03d78d33e50ce9d0e4dd5bd2bbf6024de5181c6a464d378fee4fa741e777ce96`.
- PR #40 updated the pinned Dependency Review action to v5.0.1 and aligned the v1.4/v1.5/v1.6 release-builder development pins to NumPy 2.5.5 and Matplotlib 3.11.2. Dependabot PRs #35/#36/#37 were closed as superseded by the merged consolidated change.
- GitHub's main ref was read back and confirmed at the exact SHA `03d78d33e50ce9d0e4dd5bd2bbf6024de5181c6a464d378fee4fa741e777ce96`.

Post-merge GitHub Actions on that exact SHA: **7 workflows, 16 jobs, all successful**:
- Python CI — 7/7: [run 52156100604](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100604).
- Clean OS acceptance — 4/4: [run 52156100616](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100616).
- Gitleaks — 1/1: [run 52156100650](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100650).
- v1.4 package build — 1/1: [run 52156100686](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100686).
- v1.5 package build — 1/1: [run 52156100638](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100638).
- v1.6 release validation — 1/1: [run 52156100617](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100617).
- v1.6 package build — 1/1: [run 52156100712](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100712).

The source, manuscript and reproducibility bundle remain in the research package linked from README. This software/release CI evidence does not clear authorship/journal decisions, third-party dataset rights, the missing `V1_6_PROMOTION_TOKEN` needed for repository promotion, or independent Production/HIL/field acceptance. Historical branch refs also remain to be reviewed separately; integration into `main` must not be described as deletion of those refs.
