# Manuscript Evidence and Scientific Positioning

## Recommended manuscript scope

**Working title:** *Beyond Pointwise Accuracy: Leakage-Controlled, Event-Aware Evaluation of Unsupervised Anomaly Detection in Industrial Telemetry*

The evidence currently supports a comparative, reproducible evaluation paper about the relationship between point-level quality, event-level detection, calibration and operational alarm burden. It does **not** support claiming a new high-accuracy detector or production-ready cyber-defense system.

The defensible contribution is methodological and empirical:

1. A reproducible evaluation pipeline with pinned data provenance, frozen normal-only calibration, explicit negative controls and machine-verifiable output manifests.
2. Side-by-side point, event, delay and alarm-burden metrics rather than ranking methods by point F1 alone.
3. A documented comparison across two distinct public ICS/SCADA benchmark domains, with dataset-specific protocols and no claim that the results are directly pooled.
4. A transparent account of where high recall or a high benchmark aggregate score hides unacceptable false alarms or poor event precision.

The manuscript should not claim methodological novelty for Isolation Forest, Mahalanobis distance, PCA reconstruction, CUSUM, EWMA, Robust Z-score, Logistic Regression, Random Forest or Gradient Boosting. These are comparison methods. A novel detector would require a separately defined algorithm, an ablation isolating its contribution, statistically sound comparisons and evidence on additional independent sites.

## Evidence map

| Evidence stream | Learning setup | Unit and dataset | What it supports | What it does not support |
|---|---|---|---|---|
| HAI 21.03 five-capture baseline | Normal-only calibration | ICS testbed; five labelled captures | Baseline comparison of point and event metrics under frozen normal reference | Fully chronological forward validation across all targets; independent-plant validation |
| HAI feature-dimension ablation | Normal-only novelty detection | Same HAI source and five target captures; K=2,4,8 | Feature-budget/model sensitivity and calibration trade-offs | Generalization to another plant or high-performing detection |
| HAI supervised leave-one-capture-out | Supervised; corrected 5-fold run passed and manifest verified | Five outer folds; four labelled captures train, one capture held out | Within-testbed capture transfer and label-availability trade-off | Normal-only learning; cross-plant generalization |
| BATADAL normal-only benchmark | Normal-only calibration | Simulated C-Town water SCADA; separate domain | Replication of calibration/point/event trade-offs on a second dataset | Physical field-site validation or transfer of HAI-fitted weights |
| PIADE operational-impairment benchmark | Cross-device operational anomaly detection | Five industrial machines; downtime/performance-loss labels | Evidence about operational impairment detection and cross-device alarm burden | Cyberattack detection; PIADE labels are not attack labels |

Do not merge HAI, BATADAL and PIADE scores into one average. They have different target definitions, sampling units, label provenance and experimental protocols. In particular PIADE is an operational impairment benchmark, not a cybersecurity attack dataset.

## HAI 21.03 evidence

The five-capture scalar benchmark has 60 method/capture results and 12 descriptive macro rows. It reveals a poor alarm/recall trade-off: for example, process-level CUSUM OR reaches recall 0.913 with FPR 0.753, while Isolation Forest at the 0.5% and 1% train-normal calibration settings has target recall 0.005–0.010. These are important negative baselines, not competitive detector results.

The multivariate ablation completed five-capture coverage with 95 method/capture rows, 380 process/capture rows, 72 calibration records and 19 descriptive macro rows. Its best point-level row was Ledoit-Wolf Mahalanobis at K=4 and nominal source calibration FPR 0.5%: precision 0.1757, recall 0.1096, point F1 0.1335 (descriptive capture SD 0.0378), target FPR 0.0059, event F1 0.0287, eTaPR F1 0.0600 and 13.09 false alarms/process-hour. Absolute event detection remains weak.

The original five HAI target captures come from one HIL-based testbed. Moreover, test1–test3 precede the train1 time interval while test4–test5 follow it. The five-capture experiment is therefore not a uniform forward chronological split. Report per-capture dates and results, and do not call the five files five independent plants.

A strict forward-time sensitivity analysis was computed by filtering the frozen multivariate-ablation outputs to test4 and test5 only, the only target files after train1. Across those two captures, Ledoit–Wolf Mahalanobis at K=4 and nominal source FPR 0.5% gives the largest point F1 among the 18 learned configurations (precision 0.215, recall 0.137, F1 0.167, target FPR 0.0077, event F1 0.0305, eTaPR 0.085 and 17.59 false alarms/process-hour). PCA reconstruction at K=4 and nominal source FPR 0.5% gives the largest event F1 in this subset (point F1 0.070, FPR 0.0053, event F1 0.047, eTaPR 0.067 and 10.09 false alarms/process-hour). Restricting the experiment to chronologically future captures does not change the main conclusion: event-level detection remains weak. These are descriptive means over only two captures from the same testbed, not independent-site evidence.

The supervised HAI leave-one-capture-out runner is a separate protocol: for each fold, four labelled target captures train the models and the remaining complete capture is held out. The held-out labels are accessed only after predictions are frozen. The corrected final run succeeded in [Actions run #51846644495](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51846644495), with final [artifact 17873060660](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51846644495/artifacts/17873060660); all five folds, 50 capture/method rows, 200 process rows, held-out-label checks and all seven SHA-256 manifest checks passed. Actual feature dimensions were independently confirmed as P1=8, P2=8, P3=7 and P4=8. Random Forest at fixed threshold 0.75 obtained descriptive mean point precision 0.716, recall 0.080, F1 0.143 (sample SD 0.043), FPR 0.00035, event precision 0.223, event recall 0.314, event F1 0.256 and eTaPR F1 0.273. This setting detects only about 31% of attack events. Keep this table distinct from normal-only HAI results.

## BATADAL measured evidence

The official challenge describes the first dataset as a one-year normal-only C-Town simulation and the original competition test set as unlabeled when distributed; labels were released later. The official challenge defines an aggregate score from detection delay and confusion-matrix quality with equal weighting (gamma = 0.5). https://www.batadal.net/images/rules.pdf

The pinned public mirror contains 8,761 hourly source rows and 2,089 hourly test rows with 43 numerical telemetry channels. The published test attack schedule reconstructs 407 positive hourly observations across seven non-overlapping events. The reconstructed row labels were compared against the mirror's ATT_FLAG after all predictions had been frozen; the workflow fails if any row differs.

| Method | Calibration target | Precision | Recall | Point F1 | Target FPR | Event F1 | eTaPR F1 | Official S | False-alarm events |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest | 0.25% | 0.500 | 0.012 | 0.024 | 0.0030 | 0.250 | 0.132 | 0.361 | 7 |
| Isolation Forest | 0.5% | 0.429 | 0.015 | 0.029 | 0.0048 | 0.300 | 0.122 | 0.412 | 10 |
| Isolation Forest | 1% | 0.343 | 0.029 | 0.054 | 0.0137 | 0.270 | 0.092 | 0.506 | 25 |
| Isolation Forest | 2% | 0.312 | 0.047 | 0.081 | 0.0250 | 0.246 | 0.076 | 0.517 | 43 |
| Isolation Forest | 5% | 0.328 | 0.093 | 0.145 | 0.0464 | 0.151 | 0.207 | 0.646 | 79 |
| Mahalanobis | 0.25% | 0.385 | 0.767 | 0.512 | 0.2967 | 0.074 | 0.388 | 0.862 | 176 |
| Mahalanobis | 0.5% | 0.312 | 0.823 | 0.453 | 0.4388 | 0.080 | 0.345 | 0.842 | 162 |
| Mahalanobis | 1% | 0.287 | 0.862 | 0.431 | 0.5184 | 0.093 | 0.334 | 0.834 | 137 |
| Mahalanobis | 2% | 0.265 | 0.877 | 0.408 | 0.5874 | 0.110 | 0.329 | 0.820 | 113 |
| Mahalanobis | 5% | 0.251 | 0.914 | 0.394 | 0.6587 | 0.120 | 0.309 | 0.812 | 103 |
| PCA reconstruction | 0.25% | **0.868** | 0.290 | 0.435 | **0.0107** | **0.318** | 0.655 | 0.777 | **30** |
| PCA reconstruction | 0.5% | 0.815 | 0.324 | 0.464 | 0.0178 | 0.230 | **0.713** | 0.806 | 47 |
| PCA reconstruction | 1% | 0.727 | 0.354 | 0.476 | 0.0321 | 0.175 | 0.670 | 0.809 | 66 |
| PCA reconstruction | 2% | 0.684 | 0.410 | 0.513 | 0.0458 | 0.140 | 0.662 | 0.820 | 86 |
| PCA reconstruction | 5% | 0.578 | 0.499 | **0.536** | 0.0880 | 0.115 | 0.607 | 0.836 | 108 |


The nominal 0.5% and 1% operating points are calibrated only from the final 20% of the normal-only source series. Empirical calibration exceedance rates are 0.456% and 0.970%, respectively. They are not fitted to the test set.

### Attack-wise detection delay

| Method | Attack 8 | 9 | 10 | 11 | 12 | 13 | 14 | Detected |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest, 0.5% | 20h | 23h | missed | 4h | missed | missed | missed | 3/7 |
| Isolation Forest, 1% | 19h | 23h | 10h | 4h | missed | missed | 12h | 5/7 |
| Mahalanobis, 0.5% | 2h | 0h | 0h | 0h | 0h | 0h | 1h | 7/7 |
| Mahalanobis, 1% | 2h | 0h | 0h | 0h | 0h | 0h | 0h | 7/7 |
| PCA reconstruction, both thresholds | 2h | 1h | 0h | 0h | 5h | 0h | 6h | 7/7 |

### Interpretation

PCA reconstruction at the 0.5% normal-calibration operating point is the most balanced of the tested methods: it detects all seven attack intervals, reaches point precision 0.815, point F1 0.464, event F1 0.230 and eTaPR F1 0.713, with target FPR 1.78%. It emits 47 false-alarm events, so the operational burden is still material and should not be hidden. The 1% PCA point increases point recall slightly and raises point F1 to 0.476, but FPR rises to 3.21%, event F1 falls to 0.175 and false-alarm events increase to 66. The 0.5% operating point is therefore the more conservative event-level choice, not a post-hoc maximum-F1 selection.

A calibration-transfer diagnostic is the target FPR divided by the nominal source calibration budget. Across the five budgets, this ratio is 0.93–1.37 for Isolation Forest, 1.76–4.28 for PCA reconstruction and 13.17–118.67 for Mahalanobis. For Mahalanobis at the strictest budget, target FPR is nearly 119 times the nominal calibration budget. This is a descriptive target-shift indicator, not a confidence interval. In the HAI K=4 ablation at nominal 0.5%, target FPR is approximately 1.18 times the budget for Mahalanobis and 0.86 times for PCA; calibration transfer is therefore both model- and dataset-dependent.

Mahalanobis obtains the largest official BATADAL aggregate score (0.842 at 0.5%) and detects all events almost immediately. However, it flags 43.9% of normal hours, produces 162 false-alarm events and has event precision 0.041. Its high official score does not make it the operationally preferred method. The official score weights time-to-detection and the balanced confusion-matrix score equally; pointwise false-alarm burden and event fragmentation remain important supplementary measurements.

Isolation Forest is conservative, but misses two to four of the seven attacks and has very low point recall. The main empirical finding is therefore a trade-off, not a uniformly superior detector: PCA gives the strongest balance in this baseline suite, Mahalanobis favors rapid detection at an unacceptable alarm rate, and Isolation Forest suppresses alarms at the cost of missed attacks. These results are useful as a reproducible comparative baseline; they do not prove production readiness.

The original official test data were not row-labelled at release. The manuscript must state that point labels are reconstructed from the later-published attack intervals and checked against a pinned public mirror; do not describe the original distributed test file as having native pointwise ground truth. The official attack schedule's time zone is unspecified. Report timestamps in native dataset time and do not attach UTC without independent evidence.

## PIADE evidence and boundary

PIADE uses operational downtime and performance-loss labels. It is not a DDoS, cyberattack or malicious-manipulation dataset. The benchmark shows severe divergence between point F1 and event F1; CUSUM point-level F1 is inflated by a very high false-positive rate while event detection is poor. These results belong in a separate operational reliability paper or a clearly separated supplemental section, not in the primary cyberattack target table.

## Related-work references to cite

- HAI 21.03 dataset: H.-K. Shin, W. Lee, J.-H. Yun, and B.-G. Min, “Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed,” *Cyber Security Experimentation and Test Workshop (CSET '21)*, 2021, pp. 36–40, doi:10.1145/3474718.3474719.
- BATADAL: R. Taormina et al., “The Battle Of The Attack Detection Algorithms: Disclosing Cyber Attacks On Water Distribution Networks,” *Journal of Water Resources Planning and Management*, vol. 144, no. 8, 2018, doi:10.1061/(ASCE)WR.1943-5452.0000969.
- Event-aware precision and recall: N. Tatbul, T. J. Lee, S. Zdonik, M. Alam, and J. Gottschlich, “Precision and Recall for Time Series,” *Advances in Neural Information Processing Systems (NeurIPS)*, 2018.
- eTaPR: W.-S. Hwang, J.-H. Yun, J. Kim, and B.-G. Min, “Do You Know Existing Accuracy Metrics Overrate Time-Series Anomaly Detections?” *Proceedings of the 37th ACM/SIGAPP Symposium on Applied Computing*, 2022, pp. 403–412, doi:10.1145/3477314.3507024.
- Point-adjustment caveat: S. Kim, K. Choi, H.-S. Choi, B. Lee, and S. Yoon, “Towards a Rigorous Evaluation of Time-Series Anomaly Detection,” *Proceedings of the AAAI Conference on Artificial Intelligence*, vol. 36, no. 7, 2022, pp. 7194–7201, doi:10.1609/aaai.v36i7.20680.
- Metric taxonomy: S. Sørbø and M. Ruocco, “Navigating the Metric Maze: A Taxonomy of Evaluation Metrics for Anomaly Detection in Time Series,” *Data Mining and Knowledge Discovery*, doi:10.1007/s10618-023-00988-8.

## Statistical and reporting requirements

- Report exact counts, point metrics, event metrics, detection delays and false-alarm burden for each capture/dataset.
- Report mean and sample SD across captures only as descriptive summaries. The five captures share a single HIL testbed, and PIADE device pairs reuse the same five devices; neither supports treating the reported SD as a confidence interval.
- Do not use the test labels for feature selection, imputation, model fitting, threshold calibration, hyperparameter tuning or prediction.
- Keep the always-normal negative control.
- Preserve the exact data commit, file hashes, software versions and output manifests.
- If the paper makes comparisons across methods, use paired per-capture differences and an appropriate resampling/design that respects capture dependence. Avoid p-values that assume independent rows from the same time series.
- Report class prevalence. With rare attacks, accuracy alone is uninformative.
- Show alarm burden alongside recall and event coverage.
- Do not claim real-time suitability without measured end-to-end inference/stream processing latency under a stated throughput and hardware setting.
- Do not claim detection of attack families or localization unless the corresponding labels and protocol are actually evaluated.
- Do not use terms such as "high accuracy", "near-perfect", "production-ready" or "generalizes across plants" for these results.

## Recommended paper structure

1. Introduction: point-level scores can conceal event fragmentation, false alarms and poor time-to-detection.
2. Related work: industrial control-system anomaly detection; unsupervised normal-only calibration; point-vs-event metrics; public ICS/SCADA benchmarks.
3. Research questions: (RQ1) how do baseline methods trade off detection and false-alarm burden? (RQ2) does multivariate feature dimension change the trade-off? (RQ3) do these findings recur on a second telemetry domain?
4. Datasets and label provenance: HAI and BATADAL separately; explicit limits of simulated benchmarks and reconstructed test labels.
5. Leakage-controlled evaluation protocol: temporal source fit/calibration, frozen target predictions, negative controls and event construction.
6. Results: dataset-specific point, event, delay, eTaPR and false-alarm tables; per-capture variation.
7. Discussion: why point F1/official aggregate scores can mislead; operating-point selection; limits of simulated data.
8. Threats to validity and reproducibility.
9. Conclusion: comparative empirical insight, not a new detector or production claim.

## Reproducibility links

- [HAI five-capture results](HAI_21_03_FIVE_CAPTURE_RESULTS.md)
- [HAI multivariate feature-dimension ablation](HAI_21_03_FEATURE_DIMENSION_ABLATION.md)
- [HAI supervised leave-one-capture-out protocol](HAI_21_03_LOCO_SUPERVISED.md)
- [BATADAL independent benchmark and measured results](BATADAL_INDEPENDENT_BENCHMARK.md)
- [PIADE cross-device operational benchmark](PIADE_V1_PUBLIC_BENCHMARK_RESULTS.md)
