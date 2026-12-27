# Branch Integration Audit — 27 December 2026

Repository: `HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit`

## 1. Integration target and main status

- Consolidation branch: `research/manuscript-finalized-2026-12-25`
- Consolidation HEAD at this audit: `b2132116d43378c487f54d906b9f77834a2aa15ae0581b8b99efce8f831f9314`
- Protected `main` HEAD: `b0f8238292506c4ac5ec42af1d46702c8c0fc25c7ca08eec4130a5374e22be23`
- GitHub compare result: **643 commits ahead, 0 behind**.
- PR #29 targets `main` and is technically mergeable. It remains open and still requires an independent approving review from a collaborator with Write access.
- `main` was not force-pushed, bypassed, or modified by this consolidation. The protected-main merge is intentionally left to PR #29 after its required checks and independent approval.

The consolidation branch is the single integration point for the research, manuscript, release-security and authentication changes. All branch merge commits preserve their parent histories. Where an older branch was superseded by newer code, its old file versions were not copied over the current tree.

## 2. Pull requests merged into the consolidation branch

The following PRs are now closed with `merged=true` into the consolidation branch:

| PR | Integrated scope | Integration commit |
|---:|---|---|
| #19 | Dependency scope, SBOM, VEX, release rights gate and artifact-promotion workflow | `3899fc4b95245192e63e5712136a6331e1074d2b10b039a887fb40c7f36daa12` |
| #21 | OIDC/RBAC documentation, authenticated ingestion, security audit, governance tests and branch-protection helper | `cc51faf9d20f572b8e3f97770e6741516a8530bace72bc1561a79c9594fc1a48` |
| #23 | PIADE batch-scoring parity and cross-device evaluation optimization | `daf7a4eb50c566daba4227f65a48947d01eafce20c7e58c7ec2384c0efc013cf` |
| #24 | HAI five-capture and PIADE public benchmark evidence and reports | `a40948237593315382e858425f105e6a07fc4d515c6c4a01af042f79b65e3b35` |
| #25 | HAI feature-dimension ablation protocol | `9d1ad64892af5ffd4b57f03d1155f2ef757ca8cd0498951ed67b59e5270713fd` |
| #26 | Supervised HAI leave-one-capture-out evaluation | `7107ab61e05024fcd21f846b2c8163172e3d2561f68fcc1b4d74749f75242020` |
| #27 | Independent normal-only BATADAL SCADA benchmark | `43b49cbf95e796f32d91e873117109dcc00b5c91c2cb3acaffe5770e95b5df87` |
| #30 | Causal temporal-context HAI LOCO | `de714ffb4f9a92e62039a7cd4ab1ce936aa8ec182d692bffe04186520acde7de` |
| #31 | HAI within-capture random split diagnostic | `0bf15ec1846ed7b066fc56b8df6536cc5fc1079d89f7b907610b932b4e662af4` |
| #32 | Random-split sensitivity and chronological protocol integration | `2151942d087347d79923dec43a83f938a525f2d68c0c2586ee37180e8f2d9be5` |
| #33 | Forward-time chronological HAI evaluation | `473a11f4bc1ad4401d6b4eecb3def6227fe1baa584dd42450fc64a3f147e7d0c` |
| #34 | PID/physics-informed HAI feature ablation | `9efbd8c5b904727828e07f31685f6b938109cc696faedae00083407e78a962c0` |

The PR #21 overlap was resolved by retaining the newer release-rights and GitHub finalization guides from PR #19 while integrating PR #21's authentication documentation, tests, and stricter branch-protection helper.

## 3. Previously merged into main

The earlier repository PRs already merged into `main` remain part of the baseline and are not duplicated:

- PRs #1–#8: authentication hardening, streaming monitor, end-to-end pipeline, PostgreSQL store, HMAC ingestion, permutation explainability, speaker-script fix and split-conformal uncertainty.
- PRs #11–#14: Dependabot GitHub Actions, pandas and Redis updates.
- PR #16: GitHub-only finalization guide.
- PR #18: post-PR16 closeout evidence refresh.

## 4. Superseded branch histories included without reverting current files

The following histories are recorded as additional parents of consolidation commit `b2132116...`. Their outdated snapshots were not copied over the newer current tree.

| Branch / PR | Reason for retaining current file contents |
|---|---|
| PR #9 — `feat/environmental-scenario-generator` | Its PR was closed as superseded after its implementation, tests and documentation were copied to main. The simulation package, environmental guide and test are present in main and the consolidation tree. |
| PR #10 — `feat/model-artifact-registry` | Its PR was closed as superseded after its implementation, tests and documentation were copied to main. The registry package, guide and tests are present in main and the consolidation tree. |
| PR #20 — `docs/pillow-advisory-closeout` | Its VEX/Pillow closeout is superseded by the later dependency/security release work integrated through PR #19. The current advisory scope and status are preserved. |
| PR #28 — `research/manuscript-bibliography-2026-12-25` | Its earlier manuscript draft, evidence map and references are superseded by the later final submission package and refreshed manuscript evidence. |
| No PR — `feat/paired-inference-cross-sensor-ensemble` | Its ensemble source and tests are already present in the consolidation tree. Four old release `requirements.txt` files from that snapshot were not reintroduced because the later release-specific `requirements-dev.txt` files replace them. |

The initial public PIADE branch (`research/piade-public-benchmark-2026-12-25`, PR #22) is already in the consolidation history through the PIADE batch-scoring branch merged in PR #23; it was not copied a second time.

## 5. Research branch convergence

The current branch contains the HAI/BATADAL/PIADE research runners and corresponding workflows, including:

- Supervised five-fold HAI capture LOCO.
- Causal temporal-context LOCO.
- Random within-capture split diagnostic (explicitly diagnostic, not primary generalization evidence).
- Chronological within-capture forward-suffix evaluation.
- PID/physics-informed feature ablation.
- HAI feature-dimension ablation and labelled ICS benchmark.
- BATADAL normal-only SCADA benchmark.
- PIADE all-directed cross-device operational-integrity benchmark.

Each evaluation remains separately identified by dataset semantics. PIADE operational downtime/performance-loss labels are not treated as cyberattack ground truth; BATADAL is simulated SCADA; the five HAI captures originate from one HIL testbed and do not establish cross-plant generalization.

## 6. Latest validation snapshot

On the exact consolidation HEAD `b2132116...`, GitHub had created **16 PR workflow runs**. At the latest snapshot recorded during this audit:

- 11 queued
- 2 pending
- 3 in progress
- 0 completed at that snapshot
- 0 failed at that snapshot

These are new-head checks and must not be reported as passed until they finish. Earlier 15/15 results apply only to their explicitly recorded older validation SHA, not to this HEAD.

## 7. Remaining release gates

1. Obtain at least one independent approving review on PR #29 from a collaborator with Write access.
2. Wait for all 16 checks on the exact latest PR HEAD to complete successfully; diagnose any failure before merge.
3. Merge PR #29 into protected `main` using GitHub's normal merge path.
4. Keep v1.6 publication blocked until the rights holder approves all required asset scopes and the protected `v1.6-public-release` Environment is configured and independently approved.
5. Obtain both authors' final confirmation of author order, affiliations, CRediT roles, corresponding email, funding/conflict declarations and the manuscript version.
6. Treat independent physical-site data, field/HIL/Gateway, GPU/CUDA and production security/HA/DR as external acceptance tasks, not as completed because CI passed.

No force-push, self-approval, fabricated rights approval or production-acceptance claim was used.


## 8. وضعیت پس از ادغام — ۲۷ دسامبر ۲۰۲۶

این بخش، وضعیت قدیمیِ مرحلهٔ ادغام در بخش‌های ۶ و ۷ را به‌روزرسانی می‌کند. PR شمارهٔ ۲۹ در ۲۷ دسامبر ۲۰۲۶ ساعت 17:42:59 UTC با موفقیت به شاخهٔ محافظت‌شدهٔ main ادغام شد.

- [PR #29](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/29) اکنون بسته و Merged است.
- Commit ادغام: af19e286aa59b67673953d332e2033edd3e5a8e2cc2f290dd460c636f2283fbf.
- SHA شاخهٔ زندهٔ main پس از ادغام با همین مقدار برابر بررسی شد.
- بستهٔ پژوهشی docs/research/PAPER_SUBMISSION_V1.0/، فایل‌های مقاله و Supplementary، پنج جفت شکل PNG/SVG، جداول نتایج، Manifestها، Artifactهای منبع و ابزارهای بازتولید روی main تأیید شدند.
- نتایج CI باید همواره برای SHA مربوط به همان اجرا خوانده شوند. [Actions شاخهٔ main](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions?query=branch%3Amain) مرجع وضعیت جاری است.
- ساخت و اعتبارسنجی v1.6 موفق بود؛ انتقال Artifact تازه به مخزن به دلیل Secret تنظیم‌نشدهٔ V1_6_PROMOTION_TOKEN در Workflow ترویج، متوقف شد. انتشار نسخه و تأیید حقوق دارایی‌ها هنوز یک دروازهٔ جداگانه است.

ادغام PR #29 تکمیل شده است. موارد باقی‌مانده شامل پاک‌سازی ایمن شاخه‌های منسوخ پس از بررسی تفاوت هر شاخه، تکمیل فرایند انتشار v1.6، تأیید اطلاعات نویسندگان و ژورنال، رفع ابهام مجوز دارایی‌های ثالث، و اعتبارسنجی میدانی/Production است. هیچ‌یک از این موارد نباید صرفاً به‌دلیل ادغام PR تکمیل‌شده تلقی شوند.


## 9. Documentation follow-up and exact-SHA post-merge checks — 27 December 2026

PR [#38](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/38) was merged after the original research consolidation. It updated README.md, MAIN.md, PROJECT_COMPLETION_REPORT_FA.txt, this audit and the experiment rerun validation report. Merge commit: [fe3c9a01e2b5dea15c77d0f23ffee09673eb21bc223f836949ad7b0f5f6b659e](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/commit/fe3c9a01e2b5dea15c77d0f23ffee09673eb21bc223f836949ad7b0f5f6b659e).

On that exact merge SHA, all four post-merge workflows completed successfully (13/13 jobs):
- Python CI: 7/7 jobs — [run #52152274090](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52152274090).
- Clean OS acceptance, Windows/Ubuntu × Python 3.11/3.12: 4/4 jobs — [run #52152274123](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52152274123).
- Gitleaks full-history scan: 1/1 job — [run #52152274080](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52152274080).
- Manuscript structure, citations and scope validation: 1/1 job — [run #52152274121](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52152274121).

The old snapshots in Sections 6–8 are retained as historical audit records and are superseded for current status by this section. The branch histories were integrated, but old branch refs are not thereby deleted. The currently available GitHub integration does not expose a branch-ref deletion operation; no deletion is claimed. A maintainer with branch administration access should separately inspect whether each remaining ref is protected, active, or needed before removing it.

The successful checks are commit-specific and do not clear author declarations, target-journal selection, third-party dataset/figure rights, v1.6 promotion, independent field validation or Production acceptance.


## 10. Final PR consolidation and exact-main-SHA validation — 27 December 2026

PR #39 merged the direct research links and synchronized closeout documentation. Its merge commit was `6ff4568aa787b23f0ac0ce2a14a2c86918f6317bbb82683b28af1f3302819ebf`.

PR #40 consolidated the three open Dependabot changes on a branch based on the then-current main:
- `actions/dependency-review-action` v5.0.1, pinned to commit `bbc44d14a204704ccc493733616cd1e93a0321ec`.
- `numpy==2.5.5` and `matplotlib==3.11.2` in v1.4, v1.5 and v1.6 release-builder development requirements.
- PRs #35, #36 and #37 were closed as superseded after PR #40 successfully merged.

PR #40 merge commit and verified main ref: `03d78d33e50ce9d0e4dd5bd2bbf6024de5181c6a464d378fee4fa741e777ce96`.

Post-merge CI on that exact main SHA completed with **7/7 workflows and 16/16 jobs successful**:
- Python CI 7 jobs — run 52156100604.
- Windows/Ubuntu clean OS acceptance 4 jobs — run 52156100616.
- Full-history Gitleaks 1 job — run 52156100650.
- v1.4 package build/validation 1 job — run 52156100686.
- v1.5 package build/validation 1 job — run 52156100638.
- v1.6 release validation 1 job — run 52156100617.
- v1.6 package build/upload 1 job — run 52156100712.

Each job concluded `success`; no job in these seven post-merge workflows failed. These checks cover CI, clean-environment installation/acceptance, secret scanning and automated release-package generation/validation. They do not prove real-world production deployment, external dataset rights, final manuscript author approvals or independent field/HIL outcomes.

The branch API listed 38 total refs at this review point (main plus 37 non-main refs). Old branch refs have not been deleted. Branch convergence and branch-ref deletion are separate operations; do not infer deletion from merged histories or closed pull requests. The historical comparison showed many old refs simply behind main, and the three open dependency changes were consolidated in PR #40; two older Dependabot refs from already-closed PRs may remain as stale refs. A final branch-protection-aware cleanup remains administrative work.
