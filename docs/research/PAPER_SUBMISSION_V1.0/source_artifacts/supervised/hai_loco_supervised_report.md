# HAI 21.03 — Leave-One-Capture-Out Supervised Evaluation

**Protocol:** five-fold outer capture holdout. In each fold, the four non-held-out labelled captures train the models. The complete held-out capture is used for scoring only after all predictions are frozen. No held-out row or label enters fitting, imputation, scaling or threshold selection.

- Dataset: HAI (HIL-based Augmented ICS) Security Dataset, version 21.03, pinned commit 2a814cebc9a66b06c9e5cd545e2d72e65d383737.
- Licence: CC-BY-SA-4.0; attribution and ShareAlike obligations apply.
- Source-only feature rule: first 8 numeric process-prefixed tags in original normal-only train1 column order with at least 99% finite source coverage.
- Features: current sensor values and causal first differences; gap boundaries reset the first difference.
- Imputation: median values and missingness indicators fitted on the four training captures only.
- Models: class-weighted Logistic Regression, Random Forest and HistGradientBoosting; always-normal negative control.
- Fixed probability thresholds: 0.25, 0.50, 0.75; no held-out threshold tuning.
- Training labels: publisher-provided labels from the four non-held-out captures only.

## Cross-capture descriptive results

| Method | Threshold | Point F1 | Recall | FPR | Event F1 | eTaPR F1 | PR-AUC | ROC-AUC | False alarms/process-hour |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| always_normal | — | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0119 | 0.5000 | 0.0000 |
| hist_gradient_boosting_p25 | 0.25 | 0.0452 | 0.6520 | 0.3295 | 0.0063 | 0.1605 | 0.1313 | 0.7279 | 92.0298 |
| hist_gradient_boosting_p50 | 0.50 | 0.0621 | 0.3952 | 0.1356 | 0.0065 | 0.1780 | 0.1313 | 0.7279 | 76.8729 |
| hist_gradient_boosting_p75 | 0.75 | 0.1378 | 0.1185 | 0.0082 | 0.0496 | 0.2229 | 0.1313 | 0.7279 | 10.6468 |
| logistic_regression_p25 | 0.25 | 0.0310 | 0.9846 | 0.7362 | 0.0776 | 0.0559 | 0.1186 | 0.7256 | 3.7771 |
| logistic_regression_p50 | 0.50 | 0.0454 | 0.6138 | 0.2988 | 0.0073 | 0.1375 | 0.1186 | 0.7256 | 87.6582 |
| logistic_regression_p75 | 0.75 | 0.1263 | 0.1023 | 0.0057 | 0.0861 | 0.1947 | 0.1186 | 0.7256 | 1.4113 |
| random_forest_p25 | 0.25 | 0.0560 | 0.4642 | 0.1770 | 0.0079 | 0.1629 | 0.1102 | 0.6904 | 75.5547 |
| random_forest_p50 | 0.50 | 0.1108 | 0.1479 | 0.0174 | 0.0177 | 0.2559 | 0.1102 | 0.6904 | 21.2323 |
| random_forest_p75 | 0.75 | 0.1426 | 0.0796 | 0.0003 | 0.2562 | 0.2728 | 0.1102 | 0.6904 | 0.3898 |

All five outer folds reuse the same five HAI files from one HIL-based testbed. Cross-capture means and sample SDs are descriptive; they are not confidence intervals and do not imply independent-site generalization.

## Scientific boundaries

- This is a supervised classification experiment and must be reported separately from the normal-only novelty-detection experiment.
- Four target-capture label sets are available to each outer-fold model; the fifth capture is fully withheld and used only for scoring.
- Feature selection is based on the normal-only train1 schema and numeric coverage; missing target columns are imputed from training-fold medians.
- The probability thresholds are predeclared operating points, not values selected by examining the held-out labels.
- P1/P2/P3 use publisher process labels; P4 uses the publisher global attack label. P4 may overlap process-specific streams.
- The five captures share one HIL-based testbed. This does not establish cross-plant, cross-vendor or field deployment effectiveness.
- The benchmark does not classify attack families and does not support a production-readiness claim.

## Dataset citation

Shin, H.-K., Lee, W., Yun, J.-H., & Min, B.-G. (2021). Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed. Cyber Security Experimentation and Test Workshop, 36-40. https://doi.org/10.1145/3474718.3474719

