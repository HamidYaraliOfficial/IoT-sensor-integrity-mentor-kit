# HAI 21.03 — Measured Temporal/Global-Context LOCO Results

**Status:** Measured five-fold LOCO result from official HAI 21.03. A rerun with the pinned eTaPR dependency and strict metric assertions is in progress. The first measured artifact has valid point/event/PR/ROC results but does not contain eTaPR scores because the optional package could not import its OpenCV plotting dependency in that environment. Do not copy eTaPR cells from that first run into a paper table.

## Dataset and validation protocol

- Dataset: official HAI 21.03, pinned to upstream commit 2a814cebc9a66b06c9e5cd545e2d72e65d383737.
- Five outer folds: each fold trains on four complete labelled captures and evaluates on the remaining complete capture.
- train1.csv.gz is normal-only and is used only for the sensor schema/numeric-coverage check.
- P1/P2/P3 are process-specific tasks with their matching publisher labels.
- P4 is the publisher's global attack label. Four predeclared feature variants are compared: P4-only level, P4-only temporal, all-process level, and all-process temporal.
- Temporal features are causal: current levels, first/fifth differences, trailing 5/30-sample means and standard deviations, and deviations from those rolling means. Temporal history resets at timestamp gaps.
- Imputation and ANOVA feature selection are fitted only on the four outer-training captures. A deterministic capped class-balanced sampler is applied only within outer-training captures. Held-out captures are neither sampled nor used for fitting, feature selection or prediction.
- Models: Random Forest, Extra Trees and Histogram Gradient Boosting.
- Thresholds 0.25/0.50/0.75/0.90 were fixed before scoring; no threshold is selected from outer test labels.
- Means and sample standard deviations across five captures are descriptive statistics, not confidence intervals.

## Primary measured result: global P4 task

The following values come from the first complete measured artifact (five folds, 420 row-level results, 84 aggregate rows). eTaPR F1 is deliberately marked NA in this artifact because eTaPR was unavailable in the runtime; event F1 below is from the project's independent event-matching implementation.

| Model | Threshold | Point F1 | Event F1 | Precision | Recall | FPR | False alarms / process-hour | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Extra Trees | 0.75 | **0.7166** | 0.4959 | 0.7006 | 0.7489 | 0.0070 | 1.003 | **0.7342** | **0.9593** |
| Extra Trees | 0.90 | 0.6734 | **0.5149** | **0.8025** | 0.5886 | **0.0032** | **0.794** | **0.7342** | **0.9593** |
| HistGradientBoosting | 0.90 | 0.6902 | 0.2970 | 0.6713 | 0.7267 | 0.0086 | 3.763 | 0.7326 | 0.9513 |
| Random Forest | 0.75 | 0.6113 | 0.3390 | 0.5393 | 0.7656 | 0.0233 | 7.017 | 0.6418 | 0.9572 |
| Random Forest | 0.90 | 0.6117 | 0.3625 | 0.7169 | 0.5419 | 0.0048 | 2.014 | 0.6418 | 0.9572 |

**Operating-point interpretation.** Extra Trees at 0.75 gives the highest point F1 and stronger point recall. Moving to 0.90 reduces FPR and the false-alarm burden, while event F1 increases slightly and point F1/recall fall. These are different operating points, not a basis for selecting a threshold after examining the outer test labels.

## Matched P4 feature ablation

All rows below use Extra Trees at the same predeclared probability threshold of 0.75 and the same five outer capture folds. This isolates the contribution of the telemetry scope and temporal features.

| P4 feature variant | Point F1 | Event F1 | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|
| P4-only levels | 0.3936 | 0.2276 | 0.3295 | 0.7037 |
| P4-only temporal | 0.4792 | 0.2454 | 0.4033 | 0.7727 |
| All P1-P4 levels | 0.5306 | 0.4465 | 0.5608 | 0.8916 |
| All P1-P4 temporal | **0.7166** | **0.4959** | **0.7342** | **0.9593** |

The matched comparison indicates that both changes matter. Temporal features improve the P4-only representation, but the larger gain occurs when the global attack label is allowed to use the coupled P1-P4 telemetry context. The combined temporal/global configuration gives the strongest capture-held-out scores.

## Comparison with the earlier LOCO baseline

The previous LOCO report's best fixed operating point was Random Forest at 0.75 with point F1 0.1426 ± 0.0428, recall 0.0796, FPR 0.0003, event F1 0.2562, and 0.39 false-alarm events per process-hour. The new Extra Trees/global-temporal result at 0.75 has point F1 0.7166, recall 0.7489, FPR 0.0070, event F1 0.4959, and 1.003 false alarms per process-hour.

This is a substantial measured improvement in capture-held-out attack detection, with a higher false-alarm burden than the highly conservative baseline. It should not be summarized as a free improvement: the recall/FPR/false-alarm trade-off must remain visible.

## Why published values near 99% are not the same claim

A 2023 review reports Random Forest F1 values around 99% for HAI 21.03 test1–test5. A repeated stratified random 80/20 split performed separately within each HAI file in this repository produced a macro Random Forest point F1 of 0.9869 (precision 0.9821, recall 0.9917, FPR approximately 0.00045). This is consistent with the high within-file values seen in the literature, but it answers an easier interpolation question: neighbouring/autocorrelated observations and rows from the same attack episode can land in both partitions.

The random-split result is therefore not a substitute for LOCO. The strict LOCO result is the primary evidence for transfer to a complete capture not seen during training. A chronological first-80%/last-20% evaluation is being run separately to measure future-segment prediction within a known capture.

## Metric and reproducibility status

- The first LOCO artifact passed five-fold coverage, held-out-label isolation and SHA-256 manifest validation.
- eTaPR F1 is not available in that first artifact. A pinned eTaPR 22.6.1 wheel, pinned headless OpenCV dependency, import/score smoke test and strict CI assertions have since been added. The new run must complete and its artifact must be inspected before eTaPR results are claimed.
- The five HAI files are from one HIL-based testbed. This is not independent-plant or production validation.
- P1/P2/P3 process labels and P4 global labels overlap in meaning and must not be pooled as independent incidents.
- The measured row-level/aggregate means describe five captures; they are not a population confidence interval.

## Current conclusion for a paper

The defensible headline is not “99% detection on unseen HAI captures.” The measured headline is that causal temporal features combined with cross-process telemetry context substantially improve strict five-fold HAI capture-held-out detection over the earlier LOCO baseline, while increasing the false-alarm burden. The near-99% random-split score should appear only as a separate split-sensitivity diagnostic.
