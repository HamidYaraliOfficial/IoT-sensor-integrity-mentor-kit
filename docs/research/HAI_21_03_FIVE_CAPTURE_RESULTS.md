# HAI 21.03 — Five-Capture Results and Manuscript Interpretation

**Evidence status:** measured on the official HAI 21.03 captures by GitHub Actions run [51826653382](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51826653382). The run completed successfully, validated the output manifests, and uploaded artifact [17865250380](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51826653382/artifacts/17865250380). This report records the full five-capture experiment; it supersedes using the earlier test1-only result as the entire HAI evaluation.

## 1. Dataset and reproducibility

- Dataset: HAI (HIL-based Augmented ICS) Security Dataset, version 21.03.
- Official repository commit: `2a814cebc9a66b06c9e5cd545e2d72e65d383737`.
- Licence: CC BY-SA 4.0; cite the dataset authors and comply with attribution and ShareAlike obligations.
- Normal-only source capture: `train1.csv.gz`, 216,001 timestamps; SHA-256 `fdd0162315b32817ba665e2cc8990eb09c47c4edc29683a86b11dc9df062b3a9`.
- Target captures: all five official labelled files, `test1.csv.gz` through `test5.csv.gz`.
- Eight numeric streams were selected per target capture (two predeclared tags for each of P1–P4, selected in CSV column order before looking at labels).
- Runtime: 474.31 seconds on Python 3.12.16; environment and per-capture file hashes are stored in the machine-readable output.

The output package contains per-capture scalar and process-level reports, CSV metrics, event matches, figures, JSON summaries, and SHA-256 manifests. The outer manifest SHA-256 is `b03bef88308f831e3c2618f1557bb64925b00dc221ab9796e5e48fece3d4a335`.

### Capture coverage and temporal-order audit

| Target capture | Timestamps | Attack-labelled sensor observations | Sensor-observation prevalence | Target time range (UTC) | After train1 in time? |
|---|---:|---:|---:|---|---|
| test1 | 43,201 | 2,516 | 0.728% | 2020-07-07 15:00 – 2020-07-08 03:00 | No |
| test2 | 118,801 | 13,488 | 1.419% | 2020-07-09 15:00 – 2020-07-11 00:00 | No |
| test3 | 108,001 | 6,488 | 0.751% | 2020-07-13 00:00 – 2020-07-14 06:00 | No |
| test4 | 39,601 | 5,454 | 1.722% | 2020-07-28 12:00 – 2020-07-28 23:00 | Yes |
| test5 | 92,401 | 9,666 | 1.308% | 2020-07-30 10:50 – 2020-07-31 12:30 | Yes |

The five targets contain 402,005 timestamps and 3,216,040 sensor-stream observations across eight selected tags; 37,612 of those observations are attack-labelled. These are **sensor-stream observations**, not unique timestamps or physical incidents. A process label is replicated over two selected tags, and P4 uses the publisher's global attack label, which can overlap P1/P2 process-specific windows.

The source-to-target split is a file/capture holdout, **not uniformly a forward-time holdout**. test1–test3 precede the normal train1 capture in timestamp order; only test4 and test5 follow it. Do not describe the combined five-capture evaluation as future-time testing. All captures belong to the same HIL-based testbed and do not provide cross-plant evidence.

## 2. Evaluation families and metrics

Two metric families are deliberately kept separate:

1. **Scalar sensor-stream evaluation:** the five frozen online methods are fitted on normal train1 references and scored on each selected scalar tag. Point and event metrics pool sensor-stream records; eTaPR is macro-averaged over attack-positive selected tag streams. False alarms are normalized per sensor-hour.
2. **Process-level multivariate evaluation:** the same five baselines are OR-aggregated across the two tags per process, then compared with two normal-only calibrated Isolation Forest variants. Metrics pool process timestamps; false alarms are normalized per process-hour.

The two families have different units, denominators, and aggregation policies. Their F1 values must not be compared as if they were one common benchmark. Across-capture values below are **unweighted descriptive means and sample standard deviations across five files**. The five captures share one testbed and one source reference; these standard deviations are not confidence intervals and are not inferential statistics.

### 2.1 Scalar sensor-stream results across five captures

| Method | Precision mean | Recall mean | Point F1 (mean ± SD) | FPR mean | Internal event F1 mean | eTaPR macro F1 mean | False alarms / sensor-hour |
|---|---:|---:|---:|---:|---:|---:|---:|
| Robust Z-score | 0.0134 | 0.1323 | 0.0240 ± 0.0104 | 0.1161 | 0.0103 | 0.0071 | 13.745 |
| EWMA | 0.0100 | 0.0977 | 0.0180 ± 0.0055 | 0.1145 | 0.0023 | 0.0079 | 98.881 |
| CUSUM | 0.0143 | 0.8686 | 0.0280 ± 0.0105 | 0.7229 | 0.0543 | 0.0073 | 4.671 |
| 2-of-3 ensemble | 0.0138 | 0.1670 | 0.0252 ± 0.0100 | 0.1429 | 0.0066 | 0.0115 | 26.438 |

The always-normal control emitted no positive predictions in all five captures. CUSUM has the highest scalar point recall, but its mean FPR is 72.29% and mean precision is only 1.43%; it is not an operationally acceptable detector at this configuration. EWMA and Robust Z-score have substantially lower recall and still weak precision. The 2-of-3 ensemble does not resolve the point/event trade-off.

### 2.2 Process-level multivariate results across five captures

| Method | Precision mean | Recall mean | Point F1 (mean ± SD) | FPR mean | Internal event F1 mean | eTaPR macro F1 mean | False alarms / process-hour |
|---|---:|---:|---:|---:|---:|---:|---:|
| Robust Z-score OR | 0.0155 | 0.2556 | 0.0291 ± 0.0127 | 0.1914 | 0.0108 | 0.0133 | 24.077 |
| EWMA OR | 0.0100 | 0.1952 | 0.0190 ± 0.0061 | 0.2289 | 0.0023 | 0.0159 | 197.736 |
| CUSUM OR | 0.0144 | 0.9130 | 0.0283 ± 0.0107 | 0.7532 | 0.0362 | 0.0011 | 3.065 |
| 2-of-3 ensemble OR | 0.0155 | 0.3248 | 0.0295 ± 0.0118 | 0.2450 | 0.0065 | 0.0220 | 49.463 |
| Isolation Forest, 0.5% train calibration FPR | 0.0149 | 0.0051 | 0.0075 ± 0.0044 | 0.0044 | 0.0215 | 0.0020 | 11.655 |
| Isolation Forest, 1.0% train calibration FPR | 0.0130 | 0.0098 | 0.0109 ± 0.0035 | 0.0092 | 0.0136 | 0.0011 | 21.674 |

Isolation Forest is fitted separately per process with two numeric features, 200 trees, `max_samples=256`, and `random_state=20261225`. The first 80% of normal-only train1 rows are used for fitting; the final 20% calibrate the lower-tail anomaly threshold. The two thresholds target 0.5% and 1.0% normal calibration FPR. Across target files, the model keeps mean FPR low (0.44% and 0.92%) but mean recall is only 0.51% and 0.98%, respectively. This is a conservative false-alarm operating point, not evidence of superior attack detection.

## 3. Main scientific findings

- **No tested configuration provides a satisfactory balance.** The strongest point-level sensitivity comes from CUSUM, but it is accompanied by FPR around 72–75% and very low precision.
- **Point-level scores overstate operational usefulness.** Across both evaluation families, event-level F1 remains low (the best five-capture mean is 0.0543 for scalar CUSUM), and eTaPR macro F1 remains at or below 0.0221. Point F1 must not be the only headline metric.
- **Normal-only calibration constrains false positives but loses attack coverage.** The two Isolation Forest variants reduce average FPR below 1%, yet recall remains below 1%.
- **The ensemble is not a robust solution.** Its process-level mean Point F1 is the highest in that family (0.0295), but mean FPR is 24.50%, event F1 is 0.0065, and false alarms average 49.46 per process-hour.
- **Cross-capture variation is descriptive only.** All target files come from one HIL testbed, and all methods share train1 as the normal reference. No confidence interval, hypothesis test, or cross-plant generalization claim follows from these five file-level results.

## 4. What the experiment establishes—and what it does not

**Supported:** the current frozen univariate statistics, OR-aggregated process baselines, and two-feature Isolation Forest configurations have poor precision/event-detection trade-offs under the stated HAI 21.03 protocol. The output is reproducible for the pinned dataset files, selected tags, detector configuration, and eTaPR implementation.

**Not supported:** production readiness; detection of every ICS attack family; cross-plant/cross-site generalization; generic IoT/DDoS detection; complete multivariate process modelling; or validation on physical equipment. Only two tags per process are included, and the HAI labels identify attack presence rather than attack-family identity.

## 5. Provenance and citation

- GitHub Actions run: [51826653382](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51826653382).
- Artifact: [hai-21-03-five-capture-benchmark, ID 17865250380](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51826653382/artifacts/17865250380).
- Dataset commit: `2a814cebc9a66b06c9e5cd545e2d72e65d383737`.
- eTaPR: version 22.6.1, source commit `af9e7aed35cfd160cbe0d04c8ec4c102502cb677`, Git blob SHA-1 `bcb2ac6719f4c61a11d241dbca4491978899fc0f`, SHA-256 `3cbcd34ce101c281a9fdb20681a1c5b9c7c4bfaf7b553a76058fd7ced481a8de`.
- Five-capture manifest SHA-256: `b03bef88308f831e3c2618f1557bb64925b00dc221ab9796e5e48fece3d4a335`.

Dataset citation:

Shin, H.-K., Lee, W., Yun, J.-H., & Min, B.-G. (2021). Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed. *Cyber Security Experimentation and Test Workshop (CSET '21)*, 36–40. https://doi.org/10.1145/3474718.3474719
