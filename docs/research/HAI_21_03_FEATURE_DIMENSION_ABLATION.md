# HAI 21.03 — Normal-Only Multivariate Feature-Dimension Ablation

**Status:** implementation and CI workflow are committed on the HAI multivariate ablation research branch. No performance number in this protocol is claimed as an empirical result until the full GitHub Actions run completes its validation and uploads an artifact whose manifest hashes verify.

## 1. Motivation

The five-capture scalar and two-feature Isolation Forest benchmark shows that the current default detectors have an unsatisfactory precision/recall/FPR trade-off. The two selected tags per process are also a narrow view of the process state. This experiment tests whether increasing the number of source-order sensor features and modelling their joint distribution improves operational detection.

The ablation is designed to avoid target-label tuning. All model fitting and threshold selection use only normal-only HAI 21.03 train1. The five labelled test captures are used only after predictions have been frozen.

## 2. Dataset and provenance

- Dataset: HAI (HIL-based Augmented ICS) Security Dataset, version 21.03.
- Official repository: https://github.com/icsdataset/hai
- Pinned source commit: `2a814cebc9a66b06c9e5cd545e2d72e65d383737`.
- Source: `hai-21.03/train1.csv.gz`, expected size 30,651,421 bytes and Git blob SHA-1 `2940eeeb2018c68fc01586da77986a5771b12585`.
- Targets: `test1.csv.gz` through `test5.csv.gz`; each file is downloaded and verified independently by the CI workflow.
- Licence: CC BY-SA 4.0. Dataset attribution and ShareAlike obligations apply.
- The official eTaPR 22.6.1 wheel is pinned to source commit `af9e7aed35cfd160cbe0d04c8ec4c102502cb677`; its Git blob SHA-1 is checked before installation.
- Raw datasets and downloaded metric wheels are not committed into the repository.

Required citation:

> Shin, H.-K., Lee, W., Yun, J.-H., & Min, B.-G. (2021). Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed. *Cyber Security Experimentation and Test Workshop (CSET '21)*, 36–40. https://doi.org/10.1145/3474718.3474719

## 3. Capture protocol and temporal interpretation

The model source is normal-only train1. Every target file (test1–test5) is evaluated independently against this same source reference. The runner records source and target time ranges and whether a target begins after the latest source timestamp.

The five captures belong to one HIL-based testbed and are not five independent plants. The original test1, test2 and test3 ranges do not form future-time holdouts relative to train1; only test4 and test5 begin after the train1 end time. The experiment is therefore a multi-capture within-testbed transfer evaluation, not a blanket forward-time validation or cross-site generalization study.

## 4. Label-blind feature selection

For each process P1–P4:

1. Candidate features are numeric columns with the process prefix (for example P1_).
2. Candidate ordering is the original source train1 CSV column order.
3. A feature must have complete finite coverage in train1 and in all five target captures.
4. Up to K valid features are selected, where K is 2, 4 or 8. If fewer than K complete common tags are available for a process, all available tags are used as long as the minimum requested dimension (K=2) is met.
5. The same source-order feature list is used for every target capture.
6. No attack label, event ID, alarm label, target performance metric or target-label correlation is used for feature selection.

This policy keeps the feature-selection rule fixed and auditable. The selected feature names, requested budget, actual feature dimension per process, source order, capture hashes and timestamp ranges are retained in the output summary and manifest.

## 5. Compared model families

Each model is trained independently for each process and feature dimension.

| Model | Score | Direction |
|---|---|---|
| Isolation Forest | scikit-learn score_samples | Lower scores are more anomalous |
| Ledoit–Wolf Mahalanobis | Shrinkage-covariance squared Mahalanobis distance | Higher scores are more anomalous |
| PCA reconstruction | Mean squared reconstruction error after StandardScaler and PCA retaining 95% source-fit variance | Higher scores are more anomalous |

All models use the same source-only preprocessing policy:
- Chronological first 80% of train1: fit partition.
- Final 20% of train1: normal-only calibration partition.
- StandardScaler is fitted only on the fit partition.
- Isolation Forest uses 200 trees, max_samples up to 256, contamination=auto, one worker and fixed random state 20261225 (with deterministic process/dimension offsets).
- Ledoit–Wolf covariance is fitted only on standardized fit observations.
- PCA is fitted only on standardized fit observations with n_components=0.95 and svd_solver=full.

No target labels are used to choose features, fit models, calibrate thresholds, generate scores, select thresholds or make predictions.

## 6. Threshold calibration

Two nominal normal calibration FPRs are predeclared: 0.5% and 1.0%. The final 20% of train1 is normal-only and is used to calculate each model's threshold.

- Isolation Forest uses the lower tail of calibration score_samples.
- Ledoit–Wolf Mahalanobis and PCA reconstruction use the upper tail of their calibration scores.
- The observed empirical calibration FPR is saved for every process, feature dimension, model and nominal FPR.
- The frozen threshold is applied to test1–test5 without target-label adaptation.

A source calibration FPR is not a guarantee of the same target FPR under capture/domain shift. The report therefore provides target FPR, precision, recall, F1, event metrics and eTaPR rather than assuming calibration transfers unchanged.

## 7. Metrics and aggregation

The result bundle includes:
- Point-level TP, TN, FP, FN, precision, recall, F1, accuracy and FPR.
- Process-level event precision, event recall, event F1, missed events, false-alarm episodes and detection delay.
- Upstream eTaPR macro F1 across processes with at least one ground-truth attack event in that capture. Processes without positive attack events are marked not applicable and excluded from the macro denominator.
- False alarms per normal process-hour.
- Per-process and per-capture metrics, prediction hashes and calibration metadata.

The always-normal method is retained as a negative control and must emit zero positive predictions.

Five-capture means and sample standard deviations are **descriptive only**, not confidence intervals or p-values. The five captures share one physical testbed, dataset version and normal-only source capture. They do not constitute independent site-level replicates.

## 8. Expected coverage and reproducible execution

The full protocol evaluates:
- 3 requested feature budgets (K=2, 4, 8). The K=8 budget is capped at seven for P3 because only seven tags have complete finite coverage across train1 and all five targets; this process remains included and its actual dimension is recorded.
- 3 model families (Isolation Forest, Ledoit–Wolf Mahalanobis, PCA reconstruction).
- 2 nominal FPR targets (0.5%, 1.0%).
- 4 processes.
- 5 target captures.
- 1 always-normal negative control.

This yields 18 learned model/threshold methods plus one negative control per target capture (95 consolidated method/capture rows), 380 method/process/capture rows and 72 process/dimension/model/FPR calibration records. For the requested K=8 budget, P3 uses actual K=7 because its eighth candidate is not complete across all five target captures; actual K is recorded alongside the requested budget for every process.

The CI workflow downloads and verifies all official files and the pinned eTaPR wheel, compiles the runner, applies Ruff, executes unit tests, runs the five-capture experiment, checks label-isolation assertions, coverage counts, negative controls and all SHA-256 manifest entries, and then uploads the results artifact.

Local command after obtaining the pinned data and verified eTaPR wheel:

~~~bash
python -m experiments.scripts.run_hai_feature_dimension_ablation \
  --train-csv-gz data/external/hai-21.03/train1.csv.gz \
  --test-csv-gz data/external/hai-21.03/test1.csv.gz \
  --test-csv-gz data/external/hai-21.03/test2.csv.gz \
  --test-csv-gz data/external/hai-21.03/test3.csv.gz \
  --test-csv-gz data/external/hai-21.03/test4.csv.gz \
  --test-csv-gz data/external/hai-21.03/test5.csv.gz \
  --output-dir artifacts/hai-feature-ablation \
  --dimensions 2 4 8 \
  --target-fprs 0.005 0.01 \
  --fit-fraction 0.80 \
  --n-estimators 200
~~~

## 9. Outputs

- `hai_feature_ablation_results.csv`: one row per method and target capture.
- `hai_feature_ablation_process_metrics.csv`: process-level point, event and eTaPR metrics.
- `hai_feature_ablation_event_matches.csv`: one-to-one event matches and detection delay.
- `hai_feature_ablation_calibration.csv`: per-process source-only threshold and empirical calibration FPR.
- `hai_feature_ablation_macro_summary.csv`: descriptive cross-capture means and sample SDs.
- `hai_feature_ablation_report.md`: paper-oriented protocol and summary.
- `hai_feature_ablation_summary.json`: machine-readable results and provenance.
- `hai_feature_ablation_comparison.png`: feature-dimension/model F1 and FPR comparison.
- `hai_feature_ablation_manifest.json`: SHA-256 and byte size for all output files.

## 10. Interpretation limits

- The results concern one HIL-based testbed and one normal-only train1 source reference.
- The test captures are not independent device/site replicates.
- The first K source-order tags are selected by complete finite coverage; they are not selected by attack relevance. A per-process feature budget may be capped when fewer common finite tags exist; this is recorded explicitly.
- A low nominal calibration FPR can still produce low recall and poor event coverage on target captures.
- The benchmark uses publisher-provided binary attack-presence labels and does not classify attack families.
- Results do not establish production readiness, field deployment effectiveness, DDoS detection or cross-plant generalization.

