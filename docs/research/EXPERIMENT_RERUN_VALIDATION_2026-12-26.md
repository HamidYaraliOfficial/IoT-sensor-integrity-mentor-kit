# Independent Experiment Rerun Validation — 26 December 2026

**Repository:** [HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit)  
**PR:** [#29](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/29)  
**Experiment branch head:** `3b4b515ee02566a5bf8f50dc6c8e5297bd27cf68fca300d62ac3250b41237e26`  
**PR merge checkout used by Actions:** `0a425fb2807f6006d1d4efd91f442fa81fff08a6cedcece38fe761f1898c9381`  
**Generated paper-assets head:** `92a3d0ae856e7906cce4984620f25fe6d98c370809edf1074e65820d4f9c622e`

This record documents the independent validation reruns performed after the original paper evidence was assembled. The original source-artifact provenance in [EXPERIMENT_REPRODUCIBILITY_INDEX.md](EXPERIMENT_REPRODUCIBILITY_INDEX.md) is deliberately retained: these reruns validate the retained results and runner behaviour; they do not silently replace the historical source artifacts from which the current paper tables and figures were built.

## 1. Rerun status

All listed experiment runs completed successfully. The associated result ZIP archives are retained by GitHub Actions and linked below.

| Experiment | Actions run | Artifact ID | Artifact SHA-256 |
|---|---:|---:|---|
| HAI temporal-context five-fold LOCO | [52017297971](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52017297971) | 17938254155 | `8fb03ec1c82a91f29e5016acc024407ff4835086ca56aea0f3fc37a8c9546427` |
| HAI random within-capture diagnostic | [52017298028](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52017298028) | 17939238157 | `63a6b3c3e5b20112a0b9a918d3e72118db4d729eb92fe4a3b7e8dd0fcb075065` |
| HAI chronological within-capture 80/20 | [52017297948](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52017297948) | 17938184005 | `0cfe160c6bbf4b88aba0243dbde4a79f7c11a04641084fbb75dd5fa3ea210676` |
| HAI normal-only feature/model ablation | [52017297995](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52017297995) | 17939835164 | `299eb5d3ac5fb3c7c6ad2cc5f8dd7aec585df875ef5b72937f5a9d302a7e91f` |
| HAI supervised five-fold capture LOCO baseline | [52017297967](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52017297967) | 17940020984 | `31c6149138ba35dfa9a52ad987e6fe05c4fee5f1fef52c22096d2ace89e5925a` |
| HAI normal-only scalar/multivariate five-capture benchmark | [52017297962](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52017297962) | 17938814634 | `abf37292bc286d0210b3d37cb486364bdc88b43622a7be2dfdd8daf970f0850a` |
| HAI adapted physics/PID five-fold LOCO ablation | [52017298011](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52017298011) | 17939319890 | `056469fa5098f47f887cc2356b34c18efa932790cf03ea3fe5d5305ef22304ab` |
| BATADAL normal-only calibration transfer | [52017298093](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52017298093) | 17939490784 | `3fc572e5efa947276fa7d86efbff263ba4eedf77d7f4be40ae68d3242910210b` |
| PIADE all-directed cross-device benchmark | [52017298032](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52017298032) | 17942617846 | `f3112f9ccb95f035de222dadc1239a3c5c8e07a8e6960e1e74d7e68c49c2316d` |
| Synthetic multi-seed detector and robustness benchmark | [52017298032](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52017298032) | 17937924660 | `aa893c59752aadabb0b23f54be77894d4d512ac93ccde36151d3a04fe75e6ae8` |

The experiment workflows used the PR head `3b4b515e...`; GitHub Actions checked out the corresponding PR merge commit `0a425fb...`. The current generated-assets commit `92a3d0ae...` was created by the successful paper-build workflow. Runner, test and experiment-workflow blobs were verified unchanged between the experiment-validation head and generated-assets head. The paper-build output commit itself has no direct new PR Check Run because it was created by the workflow using `GITHUB_TOKEN`; see the PR for this exact-head status-check limitation.

## 2. HAI adapted physics/PID LOCO result

Run #52017298011 evaluated five complete-capture folds. Each fold trained on four complete captures and held the fifth capture out. The experiment produced 180 result rows (3 feature variants × 3 model families × 4 thresholds × 5 held-out captures) and 36 descriptive cross-capture summaries.

The 34-dimensional adapted control-loop representation includes available tracking-error, derivative, valve-mismatch, sensor-liveness, cross-loop correlation and freeze-count features. P2-SC and P3-LC lack the setpoint/feedback signals needed for some tracking/valve features; these dimensions are explicitly degenerate rather than synthesized. The third cross-loop feature is an inflow/outflow correlation proxy, not the energy-balance feature in the cited PID-feature paper.

### Extra Trees at fixed probability threshold 0.75

| Feature variant | Point F1 | Event F1 | eTaPR F1 | Recall | FPR |
|---|---:|---:|---:|---:|---:|
| Physics-only | 0.5232 | 0.3362 | 0.5568 | 0.3854 | 0.0016 |
| Global-temporal-only | **0.6417** | 0.4986 | 0.7139 | 0.5164 | 0.0017 |
| Global-temporal + physics | 0.6189 | **0.5034** | **0.7192** | 0.4930 | 0.0016 |

### Paired incremental comparison: combined minus temporal-only

| Metric | Mean paired difference | Paired t-test p | Exact two-sided Wilcoxon p |
|---|---:|---:|---:|
| Point F1 | -0.0227 | 0.5156 | 1.0000 |
| Event F1 | +0.0049 | 0.9308 | 0.8125 |
| eTaPR F1 | +0.0053 | 0.7170 | 0.8125 |

**Interpretation:** adding the adapted physics/PID features did not establish a statistically supported incremental benefit under this five-fold HAI protocol. Point F1 decreased relative to global-temporal-only; event and eTaPR changes were small and non-significant. These findings are consistent with the paper's existing Section 5.7 and do not support a new-detector or physics-feature-superiority claim. The five captures originate from one HIL testbed, so this is not cross-plant validation.

### PID artifact reproducibility comparison

The new ZIP archive SHA-256 is `056469fa5098f47f887cc2356b34c18efa932790cf03ea3fe5d5305ef22304ab`, matching the GitHub artifact digest. ZIP CRC passed. All four files listed in `hai_physics_loco_manifest.json` matched both recorded byte sizes and SHA-256 values.

Compared with the previously retained PID artifact (ID 17901280803), the report, all three CSV outputs and the manifest are byte-for-byte identical. The summary JSON differs only in the elapsed-time field (2,307.771 s in the earlier run versus 2,246.985 s in the rerun); the five-fold results and summary metrics are unchanged.

## 3. PIADE all-directed cross-device result

Run #52017298032 evaluated all 20 ordered transfers among five devices, with each of the three channels (`pi`, `po`, `speed`) scored separately. It generated 100 pair/method evaluations and 300 channel/pair/method evaluations across five predeclared methods.

The run records 20 source-target pairs, 5 methods, 3 sensor channels and per-device profiles for all five machines. The raw PIADE file contains 429,394 records. The official Zenodo MD5 (`a0fc01fbfc9414b0f754cd0a8e70c429`) was verified; raw-file SHA-256 is `b52561a399d714aa3b084520d6bf86d66c1d2f010fc8cbe1d85b2332806fcb72`.

Target labels (downtime/performance_loss) were not used for fitting or prediction, and no target-label threshold tuning was performed. Idle and scheduled-downtime states were excluded from positive labels. The labels denote operational impairment; they are not cybersecurity attack ground truth.

### Mean over 20 directed device pairs

| Method | Point F1 (mean ± SD) | Event F1 (mean) | Recall (mean) | Precision (mean) | FPR (mean) |
|---|---:|---:|---:|---:|---:|
| Always normal | 0.0000 ± 0.0000 | 0.000000 | 0.0000 | 0.0000 | 0.0000 |
| CUSUM | **0.6570 ± 0.0144** | 0.000071 | **0.9904** | 0.4919 | **0.9902** |
| Ensemble 2-of-3 | 0.4543 ± 0.1841 | 0.010967 | 0.5154 | 0.4918 | 0.5141 |
| EWMA | 0.0416 ± 0.0469 | 0.015341 | 0.0229 | 0.4590 | 0.0216 |
| Robust Z-score | 0.4455 ± 0.1911 | 0.006856 | 0.5025 | 0.4906 | 0.5023 |

The standard deviations describe the 20 directed-pair results only; the pairs reuse five devices and are statistically dependent, so these are descriptive spreads, not confidence intervals. CUSUM's near-unity recall and comparatively high point F1 coincide with an FPR of approximately 99% and near-zero event recall/F1. It is not a suitable operational detector at the frozen default threshold. EWMA has a substantially lower FPR but also very low point/event recall. The ensemble and robust Z-score retain high false-positive rates and near-zero event F1.

### PIADE artifact reproducibility comparison

The new ZIP archive SHA-256 is `f3112f9ccb95f035de222dadc1239a3c5c8e07a8e6960e1e74d7e68c49c2316d`, matching the GitHub artifact digest. ZIP CRC passed. All ten files listed in `piade_benchmark_manifest.json` matched both recorded byte sizes and SHA-256 values.

Compared with the previously retained PIADE artifact (ID 17863907316), all six result/summary CSV files and both PNG figures are byte-for-byte identical. The report differs only in elapsed runtime. The summary JSON and manifest differ only in run-specific metadata (creation/retrieval time, runtime, runner environment/platform, workflow run ID and corresponding manifest hashes). The raw dataset MD5 and SHA-256, all scored predictions, pairwise metrics, channel metrics and figures are unchanged.

## 4. Other independent reruns and controls

- HAI temporal-context LOCO: five folds, 420 result rows, 84 summaries; core manuscript metrics reproduced.
- HAI random within-capture diagnostic: 90 rows, 30 summaries and six macro summaries; no event metrics are claimed for interleaved test rows.
- HAI chronological within-capture 80/20: 90 results; documented Extra Trees/global-temporal threshold-0.50 result reproduces Point F1 0.4642, Event F1 0.3873 and eTaPR F1 0.6672. The test1 held-out suffix contains no attack-positive sample, and the test4 suffix is left-censored at the split boundary.
- HAI normal-only feature/model ablation: 95 method/capture rows, 380 process-metric rows, 72 calibration records and 19 cross-capture summaries.
- HAI supervised five-fold LOCO baseline: five folds, 50 capture/method/threshold results, 200 process metrics and 10 cross-capture summaries; held-out labels are scoring-only. This is a separate baseline diagnostic and not the paper's principal Extra Trees/global-temporal table.
- HAI normal-only scalar/multivariate five-capture benchmark: five targets, 60 method/capture rows. CUSUM aggregation yields mean recall 0.9130 but point F1 0.0283, event F1 0.0362, eTaPR F1 0.0011 and FPR 0.7532; this is not an operationally acceptable joint result.
- BATADAL: 8,761 training rows, 2,089 target rows, 43 channels, 407 positive attack hours and seven official attack windows. PCA at 0.25% source-normal budget reproduces Point F1 0.4346, Event F1 0.3182, eTaPR F1 0.6547 and target FPR 0.0107; all seven windows are detected.
- Synthetic detector/robustness: 10 seeds × 3 levels × 6 detectors (180 model runs) plus 1,260 controlled stress cases and 42 scenario-detector aggregates. These are synthetic stress cases, not empirical field-failure distributions.

## 5. Software and package checks

- Python CI: Python 3.11 and 3.12 each passed 755 tests with 16 optional skips; coverage was 88.80%.
- Clean platform acceptance: Windows and Ubuntu × Python 3.11 and 3.12, 4/4 passed.
- Service integration: API/OIDC, PostgreSQL, TimescaleDB, Redis and MQTT passed.
- Dataset Registry/Quality and PIADE focused tests: 79 and 24 passed.
- Release validation, branch coverage, type checks, static security checks, Ruff/lint, SBOM, Dependency Review, Gitleaks and manuscript validation passed.
- The paper build regenerated and validated the 13-page manuscript PDF, 2-page supplement PDF, DOCX files and 48 manifest-listed package outputs. The complete package ZIP and rendered-page QA bundle are available from [paper build run #52017290076](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52017290076).

## 6. Merge and submission boundaries

The current PR branch head is `92a3d0ae...`; the experiment/code validation head is `3b4b515e...`. Runner, test and experiment-workflow blobs are unchanged between those commits. The successful paper-build workflow produced the generated-assets commit using `GITHUB_TOKEN`, so that commit did not automatically trigger a new PR event or direct Check Runs. The GitHub connection also cannot read branch-protection settings (403). Therefore, a green `mergeable` field must not be interpreted as proof that required Check contexts or approvals are satisfied on the exact current head.

At the time of the original validation snapshot, PR #29 remained open and had no recorded independent approving review. This historical merge-gate statement is superseded by Section 7 below: PR #29 was merged into protected main on 27 December 2026. Author order, affiliations, CRediT roles, corresponding email, funding/conflict declarations, and both authors' final approval also remain subject to author confirmation; a target journal and its template must be selected before submission.


## 7. Repository integration update — 27 December 2026

The merge-gate statement in Section 6 describes the state at the time of the original rerun report and is now historical. PR #29 was subsequently merged into the protected main branch.

- PR: [#29](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/29)
- Merged at: 2026-12-27T17:42:59Z
- Merge commit and verified main SHA: af19e286aa59b67673953d332e2033edd3e5a8e2cc2f290dd460c636f2283fbf
- The merged tree was checked for the master project record, Persian completion report and the complete PAPER_SUBMISSION_V1.0 package, including manuscript DOCX/PDF, supplementary DOCX/PDF, ZIP bundle, five PNG/SVG figure pairs, result CSVs, source artifacts, manifests and QA/reproduction files.
- Post-merge CI runs are specific to their own commit SHA; current outcomes are linked from [main branch Actions](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions?query=branch%3Amain).
- The v1.6 package build and validation passed in [run #52146919364](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52146919364). The separate promotion workflow [run #52147648622](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52147648622) failed to open a PR because repository secret V1_6_PROMOTION_TOKEN was not configured. This does not invalidate the successful package build/validation; it means that this newly built artifact was not automatically promoted into the repository tree.

The merge of the consolidated research package is complete. Author confirmations, affiliations/CRediT/contact and declaration fields, journal selection, third-party rights clearance, independent field validation and Production acceptance remain external submission/deployment gates.
