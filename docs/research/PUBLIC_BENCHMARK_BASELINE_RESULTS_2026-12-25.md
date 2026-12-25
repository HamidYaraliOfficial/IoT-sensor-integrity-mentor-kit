# Public Benchmark Baseline Results — 25 December 2026

**Evidence status:** the HAI five-capture and PIADE public benchmark workflows completed successfully. Their artifacts were downloaded and all top-level/nested artifact SHA-256 manifests were independently checked. Synthetic results are recorded separately and must not be presented as real industrial evidence.

## 1. HAI 21.03 — labelled ICS attack presence

### Provenance and coverage

- Dataset: HAI (HIL-based Augmented ICS) Security Dataset, version 21.03.
- Source: official repository commit `2a814cebc9a66b06c9e5cd545e2d72e65d383737`.
- Licence: CC BY-SA 4.0.
- Citation DOI: 10.1145/3474718.3474719.
- Source reference: normal-only `train1.csv.gz`.
- Target files: all five labelled files `test1.csv.gz`–`test5.csv.gz`, each evaluated separately against the same source reference.
- Selected scalar tags: two per process, selected by source CSV column order before target labels are read.
- Target labels and event IDs were excluded from fit, calibration, threshold selection and prediction; the workflow asserts this and validates the negative control.
- GitHub Actions run: [51825153446](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51825153446).
- Uploaded artifact ID: 17863644208; name: `hai-21-03-five-capture-benchmark`.
- Runtime: approximately 531.0 seconds.
- Verified coverage: 60 method/capture rows, 12 descriptive method/family summaries, 70 nested result artifacts and four consolidated outputs.

### Capture and temporal audit

| Capture | Timestamps | Attack-labelled sensor-stream observations | Forward-time relative to train1? |
|---|---:|---:|---|
| test1 | 43,201 | 2,516 | No |
| test2 | 118,801 | 13,488 | No |
| test3 | 108,001 | 6,488 | No |
| test4 | 39,601 | 5,454 | Yes |
| test5 | 92,401 | 9,666 | Yes |

The timestamp audit matters: train1 starts on 11 July 2020, while test1 and test2 start earlier; test3 also ends before train1 ends. Only test4 and test5 begin after the train1 source range. Therefore, the five-capture study is a multi-capture within-testbed evaluation, **not** a blanket future-time holdout. The five files are from one HIL-based testbed and do not represent five independent plants.

### Scalar tag-stream methods

Capture-level means are unweighted across the five target files. F1, FPR, event F1 and eTaPR are different metrics and must be read together.

| Method | Point F1 mean | Precision mean | Recall mean | FPR mean | Internal event F1 mean | eTaPR F1 mean |
|---|---:|---:|---:|---:|---:|---:|
| Always normal | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| Robust Z-score | 0.0240 | 0.0134 | 0.1323 | 0.1161 | 0.0103 | 0.0071 |
| EWMA | 0.0180 | 0.0100 | 0.0977 | 0.1145 | 0.0023 | 0.0079 |
| CUSUM | 0.0280 | 0.0143 | 0.8686 | 0.7229 | 0.0543 | 0.0073 |
| 2-of-3 ensemble | 0.0252 | 0.0138 | 0.1670 | 0.1429 | 0.0066 | 0.0115 |

### Process-level methods

| Method | Point F1 mean | Precision mean | Recall mean | FPR mean | Internal event F1 mean | eTaPR F1 mean |
|---|---:|---:|---:|---:|---:|---:|
| Always normal | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| Robust Z-score | 0.0291 | 0.0155 | 0.2556 | 0.1914 | 0.0108 | 0.0133 |
| EWMA | 0.0190 | 0.0100 | 0.1952 | 0.2289 | 0.0023 | 0.0159 |
| CUSUM | 0.0283 | 0.0144 | 0.9130 | 0.7532 | 0.0362 | 0.0011 |
| 2-of-3 ensemble | 0.0295 | 0.0155 | 0.3248 | 0.2450 | 0.0065 | 0.0220 |
| Isolation Forest, 0.5% source FPR | 0.0075 | 0.0149 | 0.0051 | 0.0044 | 0.0215 | 0.0020 |
| Isolation Forest, 1.0% source FPR | 0.0109 | 0.0130 | 0.0098 | 0.0092 | 0.0136 | 0.0011 |

### Interpretation

The frozen detectors have a poor attack-detection trade-off on this HAI split family. CUSUM has high recall but marks roughly 72–75% of normal process/tag observations as false positives. Isolation Forest holds target FPR near 0.4–0.9%, but its recall is below 1% in the process-level aggregate. Robust Z-score and the 2-of-3 ensemble have the strongest point F1 among the current baselines, but their F1 remains only about 0.024–0.030.

These results do **not** support a production-readiness claim. They justify a controlled feature-dimension and multivariate-model ablation, whose protocol is documented in [HAI_21_03_FEATURE_DIMENSION_ABLATION.md](HAI_21_03_FEATURE_DIMENSION_ABLATION.md).

## 2. PIADE 1.0.0 — cross-device operational impairment

### Provenance and coverage

- Dataset: Packaging Industry Anomaly DEtection (PIADE), version 1.0.0.
- Dataset DOI: https://doi.org/10.5281/zenodo.7071747.
- Licence: CC BY 4.0.
- 429,394 raw observations from five packaging machines: s_1–s_5.
- Official Zenodo MD5 verified: `a0fc01fbfc9414b0f754cd0a8e70c429`.
- Downloaded raw-file SHA-256: `b52561a399d714aa3b084520d6bf86d66c1d2f010fc8cbe1d85b2332806fcb72`.
- 20 ordered source-to-target device transfers; three independent scalar channels (pi, po, speed); five detector configurations; 100 method/transfer evaluations and 300 channel/transfer evaluations.
- GitHub Actions run: [51817697066](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51817697066).
- Uploaded artifact ID: 17863907316; name: `piade-public-benchmark`.
- Runtime: approximately 3,997.3 seconds.
- All 10 files in the result artifact match the recorded size and SHA-256 values.

**Label semantics:** PIADE positives are operational `downtime` and `performance_loss`; `idle` and `scheduled_downtime` are excluded from the positive class. PIADE is **not a cybersecurity attack dataset** and must not be reported as DDoS, false-data injection, replay or malicious tampering detection.

### Aggregate cross-device results

| Method | Point F1 mean | Precision mean | Recall mean | FPR mean | Event F1 mean | Event recall mean |
|---|---:|---:|---:|---:|---:|---:|
| Always normal | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| Robust Z-score | 0.4455 | 0.4906 | 0.5025 | 0.5023 | 0.0069 | 0.0035 |
| EWMA | 0.0416 | 0.4590 | 0.0229 | 0.0216 | 0.0153 | 0.0078 |
| CUSUM | 0.6570 | 0.4919 | 0.9904 | 0.9902 | 0.0001 | 0.00004 |
| 2-of-3 ensemble | 0.4543 | 0.4918 | 0.5154 | 0.5141 | 0.0110 | 0.0056 |

The 20 ordered pairs reuse the same five devices, so pairwise means and standard deviations are descriptive and not inferential confidence intervals. CUSUM's high point F1 is accompanied by an approximately 99% FPR and near-zero event recall. EWMA has a substantially lower FPR but low point recall and F1. Robust Z-score and the ensemble show a roughly balanced but weak point-level result with FPR around 50%; their event-level scores are very low. These results demonstrate poor transfer of the frozen scalar detectors across devices under the declared operational-state labels.

## 3. Synthetic and robustness benchmarks

The PR #23 synthetic benchmark and controlled sensor-robustness experiment also completed successfully. Their artifact (ID 17861556168) was independently checked against its manifests.

- Main synthetic benchmark: 10 seeds × 3 anomaly levels × 6 detectors = 180 detector runs.
- Controlled robustness benchmark: 10 seeds × 3 levels × 7 sensor scenarios × 6 detectors = 1,260 detector runs.
- In the synthetic multi-level benchmark, Robust Z-score achieved Point F1 of approximately 0.099, 0.124 and 0.167 at levels 1, 2 and 3, but FPR remained approximately 47–48%.
- CUSUM's mean synthetic event F1 was approximately 0.54, while its point FPR was approximately 96%.
- In robustness scenarios, Robust Z-score mean F1 was approximately 0.131 with FPR approximately 46%; CUSUM event F1 was approximately 0.538 with FPR approximately 96%.

These are controlled synthetic results, useful for testing reproducibility and sensitivity to simulated faults. They are **not real-world industrial validation** and should be reported in a separate subsection.

## 4. Cross-dataset conclusions that are currently supportable

1. The repository's frozen univariate statistical detectors do not show a satisfactory point/event/FPR trade-off on the HAI labelled ICS captures.
2. The same frozen scalar detectors do not transfer reliably across PIADE machines for operational-impairment detection.
3. High point-level recall or F1 alone can conceal an unacceptable FPR and very weak event detection.
4. HAI and PIADE evaluate different targets and label semantics. Their scores must not be pooled or directly ranked in one aggregate metric.
5. The results are reproducible for the pinned public dataset versions and protocol, but they do not prove cross-plant generalization, production readiness or real-world cybersecurity effectiveness.

## 5. References

- HAI: Shin, H.-K., Lee, W., Yun, J.-H., & Min, B.-G. (2021). Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed. *CSET '21*. https://doi.org/10.1145/3474718.3474719
- PIADE: Tosato, D., Convento, E., Masiero, C., Susto, G. A., & Beghi, A. (2022). *Packaging Industry Anomaly DEtection (PIADE) Dataset*. Zenodo. https://doi.org/10.5281/zenodo.7071747
- eTaPR: upstream implementation pinned in the HAI workflow to source commit `af9e7aed35cfd160cbe0d04c8ec4c102502cb677`, version 22.6.1.
