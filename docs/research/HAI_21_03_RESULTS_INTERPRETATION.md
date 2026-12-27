# HAI 21.03 — Verified Results and Manuscript Interpretation

**Evidence status:** generated from GitHub Actions run 51807299738, whose complete benchmark, validation step, and artifact upload all succeeded. The artifact manifest was independently checked after download: all eight output files match both their recorded byte sizes and SHA-256 values.

## 1. Dataset and evaluation coverage

| Item | Verified value |
|---|---:|
| Dataset | HAI 21.03 |
| Pinned source commit | 2a814cebc9a66b06c9e5cd545e2d72e65d383737 |
| Training capture | train1.csv.gz — 216,001 timestamps |
| Test capture | test1.csv.gz — 43,201 timestamps |
| Selected scalar tags | 8 (two per process, selected by CSV column order before label inspection) |
| Target sensor-stream records | 345,608 |
| Positive sensor-stream observations | 2,516 (0.728%) |
| Process P1 positive timestamps | 480 |
| Process P2 positive timestamps | 149 |
| Process P3 positive timestamps | 0 |
| Process P4/global positive timestamps | 629 |
| Sampling interval (median) | 1 second |
| Event/segment gap | 2 seconds |
| Calibration policy | normal-only train1 |
| Target-label leakage | none; labels joined only after prediction |
| Runtime | 59.07 seconds |

The 2,516 positives are **sensor-stream observations**, not unique timestamps or physical incidents. Each selected process label is replicated over that process's two selected tags. P4 uses the publisher's global attack label; its time windows can overlap the P1/P2 process-specific labels. The process-level counts and stream-level counts must therefore not be added together and described as unique real-world incidents.

P3 has no positive labels in this particular test1 capture. Its two tags remain in the point-level and internal event-level aggregate metrics, but eTaPR is not applicable to those two streams. eTaPR macro metrics average the six tag streams with at least one ground-truth attack event (two each for P1, P2, and P4). This denominator is explicitly recorded as eTaPR_sensor_count = 6 for every method.

## 2. Aggregate results

| Method | Point F1 | Precision | Recall | FPR | Internal event F1 | eTaP macro | eTaR macro | eTaPR F1 macro | False alarms / sensor-hour | Mean delay (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| always_normal | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.00 | — |
| robust_zscore_only | 0.0108 | 0.0058 | 0.0751 | 0.0937 | 0.0060 | 0.0028 | 0.0870 | 0.0054 | 13.81 | 30.50 |
| ewma_only | 0.0126 | 0.0067 | 0.1053 | 0.1145 | 0.0013 | 0.0034 | 0.1945 | 0.0067 | 99.03 | 11.00 |
| cusum_only | **0.0172** | 0.0087 | **0.8605** | **0.7205** | **0.0507** | 0.0022 | 0.0892 | 0.0042 | **4.63** | **3.25** |
| ensemble_2_of_3 | 0.0131 | 0.0069 | 0.1149 | 0.1206 | 0.0031 | 0.0025 | 0.0928 | 0.0049 | 26.47 | 19.25 |

**Metric definitions and denominator:** point F1/precision/recall/FPR pool all 345,608 scored target sensor records from the eight tags. Internal event metrics use the repository's one-to-one event matching and its contiguous-run event definition. eTaPR is the upstream eTaPR-22.6.1 implementation, run separately for each applicable tag and then macro-averaged over six attack-positive tag streams. Fixed parameters: theta_p=0.5, theta_r=0.1, delta=0.0. False alarms per sensor-hour is normalized by normal observation time across the selected tag streams.

## 3. Confusion counts

| Method | TP | TN | FP | FN |
|---|---:|---:|---:|---:|
| always_normal | 0 | 343,092 | 0 | 2,516 |
| robust_zscore_only | 189 | 310,947 | 32,145 | 2,327 |
| ewma_only | 265 | 303,821 | 39,271 | 2,251 |
| cusum_only | 2,165 | 95,903 | 247,189 | 351 |
| ensemble_2_of_3 | 289 | 301,719 | 41,373 | 2,227 |

## 4. Main findings

### 4.1 High recall does not imply useful detection

CUSUM has the highest point recall (86.05%) and the highest internal event recall (60%). Its false-positive rate is 72.05%, however, and precision is only 0.87%. It produces 247,189 false-positive sensor records and 4.63 false-alarm episodes per normal sensor-hour. The method therefore captures much of the labelled attack activity but also marks a large fraction of normal operation as anomalous. Its maximum point F1 (0.0172) must not be interpreted as evidence that the frozen CUSUM configuration is deployment-ready.

### 4.2 Lower false-positive rates still come with very low precision

Robust Z-score and EWMA reduce FPR to 9.37% and 11.45%, respectively, but their precision remains below 0.7% and recall below 10.6%. EWMA has the highest eTaPR macro F1 (0.0067) among the compared methods and a mean detection delay of 11 seconds, but it produces approximately 99 false-alarm episodes per normal sensor-hour under the tested definition. This is not an acceptable operational alarm burden.

### 4.3 The ensemble does not resolve the trade-off

The 2-of-3 ensemble achieves point F1 0.0131, recall 11.49%, FPR 12.06%, and eTaPR macro F1 0.0049. It does not improve the precision/recall/false-alarm trade-off sufficiently over the individual detectors. Majority voting alone is not enough to compensate for the cross-capture distribution shift and sensor-specific behaviour.

### 4.4 Accuracy is inappropriate as the headline metric

The attack-positive prevalence is only 0.728% at the selected sensor-record level. The always-normal negative control therefore has 99.27% accuracy while detecting no attacks at all (recall 0, F1 0). Accuracy should not be used as the primary performance claim for this imbalanced test capture. Precision, recall, FPR, event coverage, eTaPR, and false alarms per sensor-hour are more informative.

### 4.5 Event-aware scoring is stricter than point-level scoring

For the selected process streams, the aggregate ground-truth event count is 20 tag-stream event instances: P1 contributes 3 events × 2 tags, P2 contributes 2 × 2, P4/global contributes 5 × 2, and P3 contributes none. This is not 20 unique physical attack incidents; the same process attack window is represented by two tags, and the P4 global label can overlap process-specific labels. CUSUM detects 12 of these 20 stream-level events and misses 8, but produces 441 unmatched false-alarm events. Its internal event F1 is 0.0507. The official eTaPR macro F1 is lower (0.0042), reflecting the poor precision and timing/extent alignment under the upstream metric.

## 5. Manuscript-ready interpretation

The following paragraph can be adapted for the Results section:

> On the HAI 21.03 normal-train to labelled-test split, the frozen online detectors exhibited a pronounced precision–recall trade-off. CUSUM achieved the highest point-level recall (0.8605) and internal event recall (0.60), but this sensitivity was accompanied by a 0.7205 false-positive rate and a point precision of only 0.0087. Robust Z-score and EWMA reduced the false-positive rate to 0.0937 and 0.1145, respectively, but their point-level recall remained below 0.106. The 2-of-3 ensemble did not substantially improve this trade-off. The highest macro eTaPR F1 was 0.0067 for EWMA, averaged over the six selected tag streams containing ground-truth attack events. The always-normal control achieved 0.9927 accuracy despite zero attack recall, demonstrating why accuracy is misleading at the observed 0.728% sensor-record attack prevalence. Overall, none of the predeclared detector configurations provided a satisfactory precision, recall, and false-alarm balance on this split.

## 6. What this result does and does not establish

**Supported:** the current frozen univariate Robust Z-score/EWMA/CUSUM/2-of-3 configurations do not generalize well from the normal-only HAI train1 capture to this labelled HAI test1 capture, particularly in precision and false-alarm burden. The results are reproducible for the eight preselected scalar tags and the pinned testbed version.

**Not supported:** cross-plant generalization, field deployment effectiveness, detection of all ICS attack families, detection of DDoS or generic IoT attacks, multivariate sensor-dependency learning, or production-ready thresholds. Only two tags per process are included, and P3 has no attack-positive intervals in this particular target file.

## 7. Provenance for citation and reproducibility

- HAI repository commit: 2a814cebc9a66b06c9e5cd545e2d72e65d383737.
- Dataset licence: CC BY-SA 4.0.
- HAI paper DOI: 10.1145/3474718.3474719.
- eTaPR source commit: af9e7aed35cfd160cbe0d04c8ec4c102502cb677.
- eTaPR wheel Git blob SHA-1: bcb2ac6719f4c61a11d241dbca4491978899fc0f.
- eTaPR wheel SHA-256: 3cbcd34ce101c281a9fdb20681a1c5b9c7c4bfaf7b553a76058fd7ced481a8de.
- GitHub Actions run: 51807299738.
- Validated artifact ID: 17856769519.
- Run runtime: 59.07 seconds on Python 3.12.16, pandas 2.3.3, NumPy 2.5.5, Linux x86_64.
- Artifact manifest SHA-256 values are in hai_benchmark_manifest.json; all eight generated files were independently verified against the manifest after download.

### Dataset citation

Shin, H.-K., Lee, W., Yun, J.-H., & Min, B.-G. (2021). Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed. *Cyber Security Experimentation and Test Workshop (CSET '21)*, 36–40. https://doi.org/10.1145/3474718.3474719

## 8. Normal-only calibrated multivariate process-level comparison

**Additional experiment status:** completed on the same pinned HAI 21.03 train1/test1 captures. The final workflow run is [51822652177](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51822652177), which completed successfully after the dedicated Ruff checks, the 27-test HAI research suite, the original scalar benchmark, the multivariate experiment, and both artifact validation steps. The final artifacts are `hai-ics-attack-benchmark` (ID `17862124498`) and `hai-multivariate-calibration` (ID `17862774345`). All 8 baseline files and all 6 multivariate files were independently checked against their manifest byte sizes and SHA-256 values.

### Process-level results

This experiment uses four process streams (P1–P4), each represented by two numeric tags aggregated with logical OR for the scalar baselines. It therefore has 172,804 process-time rows (4 × 43,201) and 1,258 positive process labels. It is not the same evaluation unit as Section 2's eight scalar tag streams.

| Method | Point F1 | Precision | Recall | FPR | Internal event F1 | eTaPR macro F1 (P1/P2/P4) | False alarms / process-hour |
|---|---:|---:|---:|---:|---:|---:|---:|
| always_normal | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.000 |
| robust_zscore_only OR | 0.0140 | 0.0074 | 0.1502 | 0.1485 | 0.0068 | 0.0108 | 24.217 |
| ewma_only OR | 0.0130 | 0.0067 | 0.2107 | 0.2289 | 0.0013 | **0.0134** | 198.013 |
| cusum_only OR | **0.0169** | 0.0085 | **0.8816** | 0.7527 | **0.0351** | 0.0000 | 2.140 |
| ensemble_2_of_3 OR | 0.0159 | 0.0083 | 0.2297 | 0.2023 | 0.0034 | 0.0098 | 49.545 |
| Isolation Forest, 0.5% train calibration FPR | 0.0054 | 0.0084 | 0.0040 | **0.0035** | 0.0180 | 0.0000 | 11.332 |
| Isolation Forest, 1.0% train calibration FPR | 0.0085 | 0.0083 | 0.0087 | 0.0077 | 0.0099 | 0.0000 | 20.880 |

Isolation Forest is fitted separately per process using two numeric tags, 200 trees, `max_samples=256`, and `random_state=20261225`. The first 80% of chronologically sorted normal-only `train1` rows are used for fitting; the final 20% calibrate the lower-tail score thresholds. The nominal calibration budgets are 0.5% and 1.0%. The measured train1 holdout FPRs are approximately 0.502–0.542% and 1.002–1.197%, respectively, depending on process. All test1 predictions are generated before test1 label arrays are read; target labels are used only for the subsequent metrics.

**Interpretation:** Isolation Forest controls test1 FPR to 0.35% and 0.77%, respectively, but detects only 5 and 11 of the 1,258 process-positive rows. The corresponding process-level Recall is 0.40% and 0.87%. Normal-only threshold calibration therefore constrains false alarms but does not restore attack sensitivity under this train1-to-test1 distribution shift. This is a conservative operating point, not evidence that the multivariate detector is superior.

The scalar and process-level result tables must remain separate. The first pools eight sensor streams; the second pools four process streams. In addition, the process-level baseline methods use frozen thresholds and OR aggregation, whereas Isolation Forest uses a train-only normal-FPR calibration protocol. This asymmetry must be disclosed.

### Updated execution provenance

- Final successful HAI workflow run: `51822652177`.
- Final baseline artifact ID: `17862124498`; final multivariate artifact ID: `17862774345`.
- HAI test capture SHA-256: `532de41bed372206941609d05b763958f59abecfd63c8c123649f823452e445e`.
- Normal training capture SHA-256: `fdd0162315b32817ba665e2cc8990eb09c47c4edc29683a86b11dc9df062b3a9`.
- The multivariate workflow validates seven methods × four processes = 28 process/method result rows, verifies the always-normal negative control, asserts no target-label leakage, and verifies all output SHA-256 values.
