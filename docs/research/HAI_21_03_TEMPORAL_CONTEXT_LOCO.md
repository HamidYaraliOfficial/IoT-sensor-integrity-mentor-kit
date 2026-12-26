# HAI 21.03 — Temporal-Context and Global-Context Supervised LOCO Benchmark

**Status:** new, independent experiment. Results are not yet measured on the official HAI files. The existing supervised LOCO results remain the baseline until the five-fold Actions run completes.

## Motivation

The existing supervised LOCO experiment selected at most eight source-order tags for each process and gave the global-label task only P4-prefixed telemetry. The publisher describes the `attack` label as applicable to all processes, while `attack_P1`/`P2`/`P3` are process-specific. This experiment therefore keeps P1-P3 process-local and runs a matched four-way ablation for the global label: P4-local level-only, P4-local temporal, all-process level-only, and all-process temporal features.

The HAI testbed couples a boiler, a turbine, water treatment and an HIL simulation. Global attacks can therefore manifest in more than one telemetry group. This experiment tests whether preserving that context helps; it does not assume that it will.

## Protocol

- Dataset: official HAI 21.03, pinned to commit `2a814cebc9a66b06c9e5cd545e2d72e65d383737`.
- Five-fold leave-one-complete-capture-out (LOCO): four labelled captures train; the fifth is held out entirely.
- `train1.csv.gz` is normal-only and is used only for the sensor schema and numeric-coverage check.
- P1/P2/P3 are evaluated against `attack_P1`, `attack_P2`, and `attack_P3` using the matching process's telemetry.
- The publisher's global `attack` label is evaluated separately in four feature variants: `p4_local_level`, `p4_local_temporal`, `global_level`, and `global_temporal`.
- Features are causal: current values, first and fifth differences, trailing 5/30-sample means and standard deviations, and residuals from each trailing mean. Differencing and rolling windows reset at timestamp discontinuities; no future samples are used.
- Median imputation and `SelectKBest(f_classif)` are fitted only on the four outer-training captures for each task. The held-out capture is not used for fitting, feature selection or prediction.
- Within each outer-training capture, a deterministic bounded row subsample is used (up to 12,000 rows per class per capture). If a capture contains only one label, rows from its available class are sampled; both classes are required only across the combined outer-training fold. Causal features are computed over the complete capture before training rows are sampled. The held-out capture is never sampled. Sample weights balance capture contribution and class mass. Models: Random Forest, Extra Trees and Histogram Gradient Boosting.
- Fixed thresholds 0.25/0.50/0.75/0.90 are reported as operating-point sweeps. No threshold is selected from outer test labels.
- Point, event, eTaPR, false-alarm burden, PR-AUC and ROC-AUC are emitted by capture and process.

## Reporting rules

P1/P2/P3 process-specific labels and P4 global attack labels overlap. They are reported separately and are not pooled as if they were disjoint physical attacks. Capture means and sample standard deviations are descriptive, not confidence intervals. The five captures come from one HIL testbed; this experiment does not establish cross-plant generalization.

The factorial comparison isolates two changes for the global attack label: local P4 telemetry versus all coupled P1-P4 telemetry, and level-only versus causal temporal features. A higher point F1 is not sufficient by itself: event F1, eTaPR, FPR and false alarms per process-hour must also be considered. If performance does not improve consistently, the earlier model remains the primary result and the negative finding is reported.

## Reproduction

The workflow `HAI 21.03 temporal-context supervised LOCO benchmark` downloads the pinned HAI files, verifies byte sizes and Git blob SHA-1 values, installs a pinned eTaPR wheel, runs regression tests, executes all five folds and uploads CSV/JSON/Markdown results with a SHA-256 manifest.

## Current limitations

- This is still within-testbed capture transfer, not independent-site validation.
- P4 global evaluation is not directly comparable to P1/P2/P3 process-local evaluation.
- Threshold values are predeclared and should not be chosen after inspecting the outer test metrics.
- HAI 21.03 is a single HIL-based dataset release; independent testbeds and field data remain necessary.

## First successful full-data run — 26 December 2026

GitHub Actions run [#51911005318](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51911005318) completed all five outer folds and the result/manifest validation. Its artifact is [hai-21-03-temporal-context-loco](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51911005318/artifacts/17898072171). The run produced 420 model/threshold/process/feature-variant/capture rows, 84 aggregate rows, five fold records and five prediction-hash groups.

For the publisher's global P4 attack label, Extra Trees with the all-process causal temporal representation (`global_temporal`) at the predeclared probability threshold 0.75 achieved a descriptive five-capture mean point F1 of approximately **0.717** and event F1 of approximately **0.496**. At threshold 0.90, event F1 was approximately **0.515** while point F1 decreased to approximately **0.673**. These are capture-transfer results under supervised LOCO: four labelled captures train each fold and the fifth is held out. They must not be conflated with the within-capture random split result.

**Metric qualification:** this first successful run did not load the optional eTaPR dependency because the workflow omitted its OpenCV runtime dependency. Its Point-F1 and repository Event-F1 results are measured, but eTaPR values from this run are unavailable and must not be reported. The workflow now installs and explicitly tests the pinned eTaPR package and OpenCV before running the benchmark; a new eTaPR-complete run is required before the result table is considered final.

This remains within-testbed transfer across five HAI files, not independent-plant validation. The five captures originate from one HIL-based testbed.

