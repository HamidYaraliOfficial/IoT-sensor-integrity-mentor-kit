# HAI 21.03 — Within-Capture Random-Split Diagnostic

**Purpose:** reproduce a commonly reported classification setting for comparison, not to replace the strict capture-transfer benchmark.

## Why this experiment is separate

A 2023 review reports Random Forest F1 values near 99% for several HAI 21.03 test files (for example 99.31% on test1). Its HAI subsection presents those values but does not state a sufficiently detailed train/test protocol to establish whether they are directly comparable to leave-one-capture-out (LOCO). The paper also distinguishes point-wise from point-adjusted event metrics. We therefore do not treat the reported values as a directly comparable generalization baseline.

## Protocol implemented here

- Dataset: official HAI 21.03, pinned to commit 2a814cebc9a66b06c9e5cd545e2d72e65d383737.
- Target: publisher global attack label, "attack".
- Features: all source-schema-validated numeric P1-P4 telemetry levels.
- For each labelled capture test1-test5 independently, perform repeated stratified 80/20 row-level random splits with three fixed seeds.
- Fit imputation only on the random training rows. No held-out rows or labels are used for fitting, feature selection or prediction.
- Compare Decision Tree and Random Forest at predeclared thresholds 0.25, 0.50 and 0.75.
- Report point Precision, Recall, F1, Accuracy, FPR, PR-AUC and ROC-AUC; include per-capture and macro summaries with sample SDs.
- Event metrics are deliberately omitted because the random test partition is interleaved over time and is not a contiguous time-series segment.

## Interpretation boundary

This split answers whether the model interpolates among labelled rows from a capture it has already seen. Since adjacent observations and even rows belonging to the same attack episode may land in both partitions, it is optimistic for temporally autocorrelated signals. It is not capture-transfer, zero-day, cross-plant or deployment evidence. These results must be presented separately from the five-fold leave-one-complete-capture-out benchmark.

The primary generalization claim must continue to rely on held-out complete captures and report point and event metrics together. If random-split F1 is high while LOCO remains low, the difference is a measured split-sensitivity result, not a reason to replace the stricter score.

## Reproduction

The GitHub Actions workflow downloads the pinned HAI source files, checks byte sizes, Git blob SHA-1 and GZip integrity, runs unit tests and the repeated splits, then uploads CSV/JSON/Markdown results plus a SHA-256 manifest.

## Measured result — 26 December 2026

**Successful run:** GitHub Actions run [#51910127796](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51910127796).  
**Artifact:** [hai-21-03-within-capture-random-diagnostic](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51910127796/artifacts/17897780938).  
**Artifact ID:** \`17897780938\`; output manifest SHA-256: \`fe68645c07bf2818702a60a39da7ab16947dc05d198d857b84819920f9e9d581\`. All four files listed in the internal manifest were independently checked against their recorded byte sizes and SHA-256 values.

Three fixed seeds were evaluated independently within each of the five target captures. The Random Forest macro mean across captures and seeds was:

| Threshold | Precision | Recall | Point F1 | Accuracy | FPR | PR-AUC | ROC-AUC |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.25 | 0.9821 | 0.9917 | **0.9869** | 0.9994 | 0.00045 | 0.9992 | 1.0000 |
| 0.50 | 0.9950 | 0.9775 | 0.9861 | 0.9994 | 0.00012 | 0.9992 | 1.0000 |
| 0.75 | 0.9984 | 0.9307 | 0.9632 | 0.9984 | 0.00004 | 0.9992 | 1.0000 |

At threshold 0.25, per-capture mean F1 was: test1 0.9894, test2 0.9873, test3 0.9870, test4 0.9829, and test5 0.9878. The macro mean is the unweighted average of these five per-capture means; it is not a confidence interval.

The Decision Tree macro F1 ranged from 0.9664 to 0.9703 across the three thresholds. The Random Forest result is therefore not a single lucky seed; it is stable across the three predeclared seeds and all five files under this split.

### Essential interpretation limit

These numbers **must not be described as HAI capture-transfer performance**. The random 80/20 split places rows from the same capture in both train and test. HAI telemetry is temporally autocorrelated, and rows from the same attack episode can also be present on both sides. The split measures within-capture interpolation, not future-time prediction, capture transfer, cross-plant generalization, or deployment readiness. Event-level metrics are deliberately omitted because the test partition is interleaved over time.

The strict leave-one-complete-capture-out experiment remains the relevant transfer test. The gap between its scores and the random-split scores is itself a material finding about protocol sensitivity and must be discussed rather than hidden.

