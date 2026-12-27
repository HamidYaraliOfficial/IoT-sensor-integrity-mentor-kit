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
