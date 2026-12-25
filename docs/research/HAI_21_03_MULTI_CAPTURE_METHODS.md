# HAI 21.03 — Five-Capture Public Attack Benchmark Protocol

**Status:** implementation and CI workflow are committed on the HAI research branch. Final empirical values must be taken only from the successful five-capture GitHub Actions artifact and its SHA-256 manifest. This protocol contains no fabricated or fixture-derived performance values.

## 1. Research question and scope

Does the repository's normal-only online statistical monitoring approach, and a process-level multivariate Isolation Forest variant calibrated on a held-out normal segment, detect publisher-labelled attack activity across the five HAI 21.03 test captures?

The source reference is the normal-only `train1.csv.gz` capture. Each labelled target capture (`test1.csv.gz` through `test5.csv.gz`) is evaluated independently against that same source reference. The five target files are not concatenated before scoring, and no target-capture labels are used for fitting, threshold calibration, feature selection or prediction.

This is a **within-dataset, multi-capture evaluation on one HIL-based testbed**. It is not a cross-plant benchmark, does not establish field-deployment performance, and is not automatically a forward chronological holdout.

## 2. Dataset provenance and licence

- Dataset: HAI (HIL-based Augmented ICS) Security Dataset, version 21.03.
- Official repository: https://github.com/icsdataset/hai
- Pinned source commit: `2a814cebc9a66b06c9e5cd545e2d72e65d383737`.
- Licence stated by the source repository: Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0).
- Source capture: `hai-21.03/train1.csv.gz`, expected Git blob SHA-1 `2940eeeb2018c68fc01586da77986a5771b12585`, 30,651,421 bytes.
- Target captures are downloaded and verified individually:

| Target file | Expected bytes | Expected Git blob SHA-1 |
|---|---:|---|
| test1.csv.gz | 6,149,549 | `7dee74e72e440cbf2d18fd61fc8de3a7066dda29` |
| test2.csv.gz | 16,765,328 | `bef13733742259bbd54912cde2ee6ec5fcb2fe54` |
| test3.csv.gz | 15,477,098 | `12d16f3c2d59250be667bb6a942a85137ccf35b6` |
| test4.csv.gz | 5,602,841 | `9c9c5ae3a6a0586dc8398006cc31d1023fbbbce2` |
| test5.csv.gz | 13,199,829 | `a63954461979734ca056e2f6aee3abf0397e36b4` |

The CI workflow checks the exact byte count, Git blob SHA-1 and GZip integrity for all six files before parsing. It also downloads the upstream eTaPR 22.6.1 wheel from a pinned source commit and verifies its Git blob SHA-1 before installation. Source data and metric wheels are not committed into this repository.

### Required dataset citation

> Shin, H.-K., Lee, W., Yun, J.-H., & Min, B.-G. (2021). Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed. *Cyber Security Experimentation and Test Workshop (CSET '21)*, 36–40. https://doi.org/10.1145/3474718.3474719

Redistributed dataset-derived material must comply with CC BY-SA 4.0 attribution and ShareAlike obligations.

## 3. Capture timestamp audit

The runner records source and target timestamp ranges for each capture and sets `is_forward_temporal_holdout` only when the latest source timestamp is earlier than the earliest target timestamp.

This check is material: the previously evaluated `test1` file starts on 7 July 2020, whereas `train1` starts on 11 July 2020. Therefore, the original `train1 → test1` result is a capture/file holdout, **not a future-time holdout**. The all-capture report must retain the measured timestamp ranges and the Boolean ordering result separately for all five target files. Do not describe the combined study as a chronological future holdout unless every relevant target range supports that statement.

## 4. Label semantics and leakage controls

The benchmark uses publisher-provided binary labels:

| Process | Label |
|---|---|
| P1 — boiler | `attack_P1` when present |
| P2 — turbine | `attack_P2` when present |
| P3 — water treatment | `attack_P3` when present |
| P4 — coupled / HIL system | global `attack` |

The process-specific labels indicate attack presence; they do not identify the attack family. P4's global label can overlap P1/P2 process-specific attack windows. Process-stream counts must therefore not be added and described as unique physical incidents.

The implementation separates source reference values, target measurements and target truth. Sensor selection is fixed by CSV column order before target labels are examined. Target label columns and attack event IDs are loaded for scoring only after all predictions have been generated. Each inner run records `target_labels_used_for_fit_or_prediction = false`; the outer runner rejects a result that does not retain this assertion. The always-normal negative control must produce zero positive predictions.

## 5. Evaluation families

The runner reports two families separately because their aggregation units and denominators differ.

### 5.1 Scalar tag-stream benchmark

Five frozen online detectors are evaluated independently on the first two finite numeric tags per process, selected by original CSV column order:

- always_normal — negative control.
- robust_zscore_only — Robust Z-score threshold 3.5.
- ewma_only — EWMA threshold 3.0, alpha 0.2.
- cusum_only — CUSUM threshold 5.0, drift 0.5.
- ensemble_2_of_3 — at least two of the three detectors vote positive.

The source reference uses normal-labelled `train1` observations. Target predictions are scored at the sensor-record level. Point metrics pool the selected tag-stream records. The official eTaPR package is run per selected tag stream and macro-averaged over tag streams with at least one ground-truth attack event in that target capture. Streams with no positive attack event are explicitly marked not applicable and excluded from the eTaPR macro denominator.

### 5.2 Process-level multivariate benchmark

The same five scalar detectors are evaluated in the process-timestamp space by OR-aggregating the two selected tag predictions within each process.

Two further variants use one Isolation Forest per process, fitted to the two selected normal-only source features:

| Parameter | Value |
|---|---:|
| Features | Two numeric tags per process |
| Trees | 200 |
| Maximum samples per tree | 256 |
| Random state | 20261225 |
| Source fit / calibration split | 80% / 20%, chronological |
| Calibration capture | Final 20% of normal-only train1 |
| Target FPRs | 0.5% and 1.0% |

Isolation Forest score thresholds are calibrated using only the lower tail of held-out normal source scores. Target labels are not used to fit, tune or select a threshold. The two variants are named `isolation_forest_fpr_0.5pct` and `isolation_forest_fpr_1pct`.

The scalar tag-stream and process multivariate results must not be ranked against one another as if their observations or denominators were identical.

## 6. Metrics and aggregation

Each target capture reports:

- Point-level TP, TN, FP, FN, precision, recall, F1 and false-positive rate.
- Event-level precision, recall, F1, missed events, false-alarm episodes and detection delay.
- Upstream eTaPR, separately from the repository's internal event metric.
- False alarms per normal sensor-hour for the scalar tag-stream family.
- False alarms per normal process-hour for the process multivariate family.
- Per-tag and per-process metrics, prediction hashes and event-match records.

For across-capture summaries, the runner calculates unweighted means, sample standard deviations, minima and maxima over the available capture-level metric values for each method and evaluation family. These are **descriptive summaries, not confidence intervals, standard errors or p-values**. The five captures share a single HIL-based testbed, dataset version and normal-only source reference; they must not be treated as five independent plants or independent population-level replicates.

The report must keep these distinctions visible:
- sensor-record observations are not unique timestamps or physical incidents;
- process-level counts can overlap because the P4 global label can overlap P1/P2;
- a per-capture eTaPR macro denominator may differ when a process/tag has no attack-positive interval;
- internal event F1 and upstream eTaPR are different metrics;
- a nominal source calibration FPR does not guarantee the same FPR on shifted target captures.

## 7. Reproducible execution

Install the project and research dependencies, obtain the pinned eTaPR wheel, and download the six official compressed files using the workflow. The all-capture runner is invoked as follows:

~~~bash
python experiments/scripts/run_hai_multi_capture_benchmark.py \
  --train-csv-gz data/external/hai-21.03/train1.csv.gz \
  --test-csv-gz data/external/hai-21.03/test1.csv.gz \
  --test-csv-gz data/external/hai-21.03/test2.csv.gz \
  --test-csv-gz data/external/hai-21.03/test3.csv.gz \
  --test-csv-gz data/external/hai-21.03/test4.csv.gz \
  --test-csv-gz data/external/hai-21.03/test5.csv.gz \
  --output-dir artifacts/hai-multi-capture \
  --fit-fraction 0.80 \
  --n-estimators 200 \
  --max-tags-per-process 2
~~~

The runner requires all five unique target files. It executes the existing scalar and multivariate runners separately per target, checks each inner artifact manifest, builds the consolidated tables and report, and writes an outer SHA-256 manifest. CI validates five captures, 60 method/capture rows, 12 descriptive family/method rows, leakage assertions, negative controls and all artifact hashes before uploading the results bundle.

## 8. Output files

- `hai_multi_capture_results.csv`: all per-capture, per-family and per-method results.
- `hai_multi_capture_macro_summary.csv`: descriptive across-capture mean, sample SD, minimum and maximum.
- `hai_multi_capture_report.md`: capture timestamp audit, per-capture results, descriptive summary and limitations.
- `hai_multi_capture_summary.json`: machine-readable dataset, protocol, metrics, environment and inner-artifact provenance.
- `hai_multi_capture_manifest.json`: source/target capture hashes and SHA-256 values for the consolidated output files.
- Per-capture subdirectories: scalar and multivariate CSV, JSON, report, event-match, plot and manifest files.

## 9. Interpretation limits

- All five target files belong to one HAI 21.03 HIL testbed; they do not demonstrate cross-plant generalization.
- The target captures are evaluated independently against one normal-only train1 reference; this is not five-fold cross-validation.
- The timestamp ordering differs by target file and is reported explicitly; do not make a blanket forward-time claim.
- Only two tags per process are used. The multivariate method is two-dimensional and does not model all plant tags, topology or process-graph dependencies.
- HAI labels in this protocol are attack-presence labels, not attack-family labels.
- The results do not establish production readiness, hardware-in-the-loop acceptance, field performance, DDoS detection or general IoT attack coverage.
- Descriptive capture-level standard deviations are not inferential statistics. Stronger generalization claims require independent sites, devices or datasets.

