# HAI 21.03 — Normal-Only Multivariate Feature-Dimension Ablation

**Status:** completed and verified by GitHub Actions run [#51843837035](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51843837035). The run completed all five captures, validated 95 method/capture rows, 380 process/capture/method rows, 72 calibration records, 19 descriptive macro rows and the SHA-256 manifest. [Result artifact 17871830509](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51843837035/artifacts/17871830509). Downloaded archive SHA-256: `e7b4a057391e2b9c5565c378071d9e7733c5867381e01b8589ce4635d869f0a4`; internal manifest SHA-256: `71e4a2b1ace83df8989f20b07f70e98917cc103fe742ac3e7bab6e0b4375edd9`.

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



## 7. Measured cross-capture results

The final result artifact reports unweighted descriptive means across five captures. The reported standard deviation is the sample standard deviation across those five files; it is **not** a confidence interval. The requested K=8 budget is capped at seven for P3 because only seven process-prefixed tags have complete finite coverage in train1 and all five targets.

| Model | Requested K | Nominal source FPR | Precision | Recall | Point F1 (sample SD) | Target FPR | Event F1 | eTaPR F1 | False alarms/process-hour |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest | 2 | 0.5% | 0.0090 | 0.0031 | 0.0045 (0.0015) | 0.0043 | 0.0183 | 0.0004 | 10.85 |
| Isolation Forest | 2 | 1.0% | 0.0129 | 0.0100 | 0.0109 (0.0034) | 0.0092 | 0.0135 | 0.0011 | 22.35 |
| Isolation Forest | 4 | 0.5% | 0.0956 | 0.0439 | 0.0580 (0.0215) | 0.0053 | 0.0176 | 0.0596 | 11.28 |
| Isolation Forest | 4 | 1.0% | 0.0763 | 0.0676 | 0.0683 (0.0197) | 0.0096 | 0.0132 | 0.0266 | 17.27 |
| Isolation Forest | 8 | 0.5% | 0.0873 | 0.0444 | 0.0568 (0.0281) | 0.0061 | 0.0153 | 0.0477 | 11.89 |
| Isolation Forest | 8 | 1.0% | 0.0576 | 0.0583 | 0.0555 (0.0225) | 0.0120 | 0.0114 | 0.0328 | 20.19 |
| Ledoit–Wolf Mahalanobis | 2 | 0.5% | 0.0117 | 0.0038 | 0.0056 (0.0032) | 0.0041 | 0.0226 | 0.0013 | 9.08 |
| Ledoit–Wolf Mahalanobis | 2 | 1.0% | 0.0121 | 0.0082 | 0.0095 (0.0031) | 0.0080 | 0.0162 | 0.0012 | 16.27 |
| Ledoit–Wolf Mahalanobis | 4 | 0.5% | **0.1757** | **0.1096** | **0.1335 (0.0378)** | 0.0059 | 0.0287 | 0.0600 | **13.09** |
| Ledoit–Wolf Mahalanobis | 4 | 1.0% | 0.1078 | 0.1145 | 0.1093 (0.0305) | 0.0109 | 0.0191 | 0.0377 | 21.54 |
| Ledoit–Wolf Mahalanobis | 8 | 0.5% | 0.1611 | 0.0963 | 0.1197 (0.0342) | 0.0061 | 0.0306 | 0.0569 | 12.34 |
| Ledoit–Wolf Mahalanobis | 8 | 1.0% | 0.0962 | 0.0994 | 0.0966 (0.0270) | 0.0108 | 0.0212 | 0.0446 | 19.09 |
| PCA reconstruction | 2 | 0.5% | 0.0189 | 0.0033 | 0.0055 (0.0014) | 0.0021 | 0.0221 | 0.0031 | 6.72 |
| PCA reconstruction | 2 | 1.0% | 0.0183 | 0.0060 | 0.0088 (0.0011) | 0.0039 | 0.0172 | 0.0019 | 10.94 |
| PCA reconstruction | 4 | 0.5% | 0.1406 | 0.0631 | 0.0859 (0.0320) | 0.0043 | **0.0412** | **0.0923** | 7.24 |
| PCA reconstruction | 4 | 1.0% | 0.0706 | 0.0687 | 0.0682 (0.0222) | 0.0107 | 0.0190 | 0.0359 | 19.65 |
| PCA reconstruction | 8 | 0.5% | 0.1243 | 0.0786 | 0.0944 (0.0343) | 0.0067 | 0.0234 | 0.0314 | 11.38 |
| PCA reconstruction | 8 | 1.0% | 0.0744 | 0.0873 | 0.0788 (0.0278) | 0.0129 | 0.0163 | 0.0253 | 18.88 |

The best five-capture point-level result is Mahalanobis at K=4 and 0.5% calibration (F1=0.1335, precision=0.1757, recall=0.1096). Its event F1 is only 0.0287 and eTaPR F1 0.0600, so its pointwise advantage must not be interpreted as reliable event detection. The best K=4 PCA point has a lower point F1 (0.0859) but a higher event F1 (0.0412) and eTaPR F1 (0.0923), with lower target FPR (0.0043).

### Forward-time sensitivity

Only test4 and test5 begin after the train1 source interval. Filtering the already frozen outputs to these two captures (without changing features, models or thresholds) gives:
- K=4 Mahalanobis, 0.5%: point F1 0.167, precision 0.215, recall 0.137, target FPR 0.0077, event F1 0.0305, eTaPR 0.085 and 17.59 false alarms/process-hour.
- K=4 PCA, 0.5%: point F1 0.070, target FPR 0.0053, event F1 0.047, eTaPR 0.067 and 10.09 false alarms/process-hour.

Thus, the two-capture future-only subset does not change the main interpretation: event-level detection remains weak. The subset contains only two captures from the same HIL testbed and is descriptive, not independent-site evidence.


## 10. Interpretation limits

- The results concern one HIL-based testbed and one normal-only train1 source reference.
- The test captures are not independent device/site replicates.
- The first K source-order tags are selected by complete finite coverage; they are not selected by attack relevance. A per-process feature budget may be capped when fewer common finite tags exist; this is recorded explicitly.
- A low nominal calibration FPR can still produce low recall and poor event coverage on target captures.
- The benchmark uses publisher-provided binary attack-presence labels and does not classify attack families.
- Results do not establish production readiness, field deployment effectiveness, DDoS detection or cross-plant generalization.

