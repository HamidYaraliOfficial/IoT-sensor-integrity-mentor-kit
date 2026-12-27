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

The official challenge describes the first dataset as a one-year normal-only C-Town simulation and the original competition test set as unlabeled when distributed; labels were released later. The official aggregate score is \(S=0.5S_{TTD}+0.5S_{CM}\). Crucially, the official rules also describe the naive always-alarm edge case: always detecting attacks receives \(S=0.75\), whereas an always-normal detector receives \(S=0.25\). This makes a positive-control audit necessary when interpreting the score. https://www.batadal.net/images/rules.pdf

The pinned public mirror contains 8,761 hourly source rows and 2,089 hourly test rows with 43 numerical telemetry channels. The published test attack schedule reconstructs 407 positive hourly observations across seven non-overlapping events. The reconstructed row labels were compared against the mirror's ATT_FLAG after all predictions had been frozen; the workflow fails if any row differs.

| Method | Calibration target | Precision | Recall | Point F1 | Target FPR | Event F1 | eTaPR F1 | Official S | FP observations / 1,000 normal hours | False-alarm episodes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Always normal | N/A | 0.000 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.250 | 0.0 | 0 |
| Always attack | N/A | 0.195 | 1.000 | 0.326 | 1.0000 | 0.250 | 0.000 | **0.750** | **1000.0** | 0 |
| Isolation Forest | 0.25% | 0.500 | 0.012 | 0.024 | 0.0030 | 0.250 | 0.132 | 0.361 | 2.97 | 7 |
| Isolation Forest | 0.5% | 0.429 | 0.015 | 0.029 | 0.0048 | 0.300 | 0.122 | 0.412 | 4.76 | 10 |
| Isolation Forest | 1% | 0.343 | 0.029 | 0.054 | 0.0137 | 0.270 | 0.092 | 0.506 | 13.67 | 25 |
| Isolation Forest | 2% | 0.312 | 0.047 | 0.081 | 0.0250 | 0.246 | 0.076 | 0.517 | 24.97 | 43 |
| Isolation Forest | 5% | 0.328 | 0.093 | 0.145 | 0.0464 | 0.151 | 0.207 | 0.646 | 46.37 | 79 |
| Mahalanobis | 0.25% | 0.385 | 0.767 | 0.512 | 0.2967 | 0.074 | 0.388 | 0.862 | 296.67 | 176 |
| Mahalanobis | 0.5% | 0.312 | 0.823 | 0.453 | 0.4388 | 0.080 | 0.345 | 0.842 | 438.76 | 162 |
| Mahalanobis | 1% | 0.287 | 0.862 | 0.431 | 0.5184 | 0.093 | 0.334 | 0.834 | 518.43 | 137 |
| Mahalanobis | 2% | 0.265 | 0.877 | 0.408 | 0.5874 | 0.110 | 0.329 | 0.820 | 587.40 | 113 |
| Mahalanobis | 5% | 0.251 | 0.914 | 0.394 | 0.6587 | 0.120 | 0.309 | 0.812 | 658.74 | 103 |
| PCA reconstruction | 0.25% | **0.868** | 0.290 | 0.435 | **0.0107** | **0.318** | 0.655 | 0.777 | 10.70 | 30 |
| PCA reconstruction | 0.5% | 0.815 | 0.324 | 0.464 | 0.0178 | 0.230 | **0.713** | 0.806 | 17.84 | 47 |
| PCA reconstruction | 1% | 0.727 | 0.354 | 0.476 | 0.0321 | 0.175 | 0.670 | 0.809 | 32.10 | 66 |
| PCA reconstruction | 2% | 0.684 | 0.410 | 0.513 | 0.0458 | 0.140 | 0.662 | 0.820 | 45.78 | 86 |
| PCA reconstruction | 5% | 0.578 | 0.499 | **0.536** | 0.0880 | 0.115 | 0.607 | 0.836 | 87.99 | 108 |

The five-budget normal-only experiment is defined by source-only fit and calibration: the first 80% of the source series trains the models and the final 20% estimates thresholds. Target labels are read only after predictions are frozen. Empirical source-calibration exceedance rates are 0.228%, 0.456%, 0.970%, 1.997% and 4.963% for the requested 0.25%, 0.5%, 1%, 2% and 5% budgets.

### Positive-control interpretation and event-metric caveat

The always-attack control predicts all 2,089 test hours as anomalous. It has point precision 0.1948, recall 1.0, point F1 0.3261, FPR 1.0, event F1 0.25, eTaPR F1 0.0, 1,000 false-positive hourly observations per 1,000 normal hours and official \(S=0.75\). It creates one uninterrupted predicted interval. The one-to-one event matcher associates that single interval with one true attack window (event recall 1/7, event F1 0.25) and records zero separate false-alarm episodes, despite 1,682 normal hours being flagged. This is a concrete example of why episode counts alone are insufficient; hourly false-positive burden and eTaPR are required alongside event matching and official S.

PCA reconstruction at a 0.25% normal-calibration budget gives the strongest event-F1/precision balance among the tested learned baselines: all seven attack windows are detected, precision is 0.868, point F1 is 0.435, event F1 is 0.318 and target FPR is 1.07%, with 30 false-alarm episodes. PCA at 0.5% gives the largest eTaPR (0.713), while at 5% it gives the largest point F1 (0.536) but target FPR rises to 8.80%, event F1 falls to 0.115 and false alarms rise to 108.

Mahalanobis obtains the largest official S (0.862 at 0.25%) and detects all seven attack windows, but target FPR is 29.7%, event precision is 0.038 and it produces 176 false-alarm episodes. The official S value is only 0.112 above the always-attack control (0.75), despite the large operational burden. Thus, the official score by itself is not a suitable detector-selection rule. Isolation Forest stays closer to nominal source-calibration FPR (target/nominal ratio 0.93–1.37), but point recall remains at or below 0.093 and multiple events are missed at stricter calibration budgets.

A calibration-transfer diagnostic is target FPR divided by nominal source calibration FPR. Across budgets, this ratio is 0.93–1.37 for Isolation Forest, 1.76–4.28 for PCA and 13.17–118.67 for Mahalanobis. For Mahalanobis at the strictest budget, target FPR is nearly 119 times the nominal calibration budget. The ratio is descriptive, not a confidence interval. In the HAI K=4 ablation at nominal 0.5%, target FPR is approximately 1.18 times the budget for Mahalanobis and 0.86 times for PCA; calibration transfer is model- and dataset-dependent.

The original official test data were not row-labelled at release. The manuscript must state that point labels are reconstructed from the later-published attack intervals and checked against a pinned public mirror; do not describe the original distributed test file as having native pointwise ground truth. The official attack schedule's time zone is unspecified. Report timestamps in native dataset time and do not attach UTC without independent evidence.


## PIADE evidence and boundary

PIADE uses operational downtime and performance-loss labels. It is not a DDoS, cyberattack or malicious-manipulation dataset. The benchmark shows severe divergence between point F1 and event F1; CUSUM point-level F1 is inflated by a very high false-positive rate while event detection is poor. These results belong in a separate operational reliability paper or a clearly separated supplemental section, not in the primary cyberattack target table.

## Related-work references to cite

- HAI 21.03 dataset: H.-K. Shin, W. Lee, J.-H. Yun, and B.-G. Min, “Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed,” *Cyber Security Experimentation and Test Workshop (CSET '21)*, 2021, pp. 36–40, doi:10.1145/3474718.3474719.
- BATADAL: R. Taormina et al., “Battle of the Attack Detection Algorithms: Disclosing Cyber Attacks on Water Distribution Networks,” *Journal of Water Resources Planning and Management*, vol. 144, no. 8, article 04018048, 2018, doi:10.1061/(ASCE)WR.1943-5452.0000969.
- Event-aware precision and recall: N. Tatbul, T. J. Lee, S. Zdonik, M. Alam, and J. Gottschlich, “Precision and Recall for Time Series,” *Advances in Neural Information Processing Systems (NeurIPS)*, 2018, pp. 1920–1930.
- eTaPR: W.-S. Hwang, J.-H. Yun, J. Kim, and B. G. Min, “Do You Know Existing Accuracy Metrics Overrate Time-Series Anomaly Detections?” *Proceedings of the 37th ACM/SIGAPP Symposium on Applied Computing*, 2022, pp. 403–412, doi:10.1145/3477314.3507024.
- Point-adjustment caveat: S. Kim, K. Choi, H.-S. Choi, B. Lee, and S. Yoon, “Towards a Rigorous Evaluation of Time-Series Anomaly Detection,” *Proceedings of the AAAI Conference on Artificial Intelligence*, vol. 36, no. 7, 2022, pp. 7194–7201, doi:10.1609/aaai.v36i7.20680.
- Metric taxonomy: S. Sørbø and M. Ruocco, “Navigating the Metric Maze: A Taxonomy of Evaluation Metrics for Anomaly Detection in Time Series,” *Data Mining and Knowledge Discovery*, vol. 38, no. 3, pp. 1027–1068, 2024, doi:10.1007/s10618-023-00988-8.

## Recent related work and positioning

- Comparative ICS baselines: B. Kim et al., “A Comparative Study of Time Series Anomaly Detection Models for Industrial Control Systems,” *Sensors*, 23(3), 1310 (2023), doi:10.3390/s23031310. The study compares InterFusion, RANSynCoder, GDN, LSTM-ED and USAD on SWaT and HAI, finding dataset-dependent model rankings. This motivates reporting results per dataset rather than inferring a universal winner.
- Complementary network-traffic modality: G. B. Gaggero et al., “Industrial Control System-Anomaly Detection Dataset (ICS-ADD) for Cyber-Physical Security Monitoring in Smart Industry Environments,” *IEEE Access*, 12, 64140–64149 (2024), doi:10.1109/ACCESS.2024.3395991. ICS-ADD contains packet-level network traffic and simulated DoS/MITM/malware scenarios; it is complementary to the process/sensor telemetry used in this paper and is not pooled with HAI/BATADAL.
- Cross-domain ICS representations: D. Zhan et al., “Anomaly Detection in Industrial Control Systems Based on Cross-Domain Representation Learning,” *IEEE Transactions on Dependable and Secure Computing*, 22(3), 2505–2518 (2025), doi:10.1109/TDSC.2024.3520155. This graph-based work fuses network and physical-process behaviours; the current study instead audits established baseline calibration and metric behaviour, without claiming a new multimodal representation.
- Industrial benchmark protocol: H. Si et al., “TimeSeriesBench: An Industrial-Grade Benchmark for Time Series Anomaly Detection Models,” *ISSRE 2024*, pp. 61–72, doi:10.1109/ISSRE62328.2024.00017. Its many evaluation settings and attention to unseen time series reinforce the importance of separating within-series temporal testing from new-capture generalization.
- Point-adjustment alternatives: D. Bhattacharya et al., “Towards Unbiased Evaluation of Time-series Anomaly Detector,” NeurIPS 2024 Workshop. The authors propose balanced point adjustment as an alternative to conventional point adjustment. Our study does not apply either post-hoc adjustment; frozen predictions are scored directly.
- Metric robustness: K. Yang et al., “A Problem-Oriented Taxonomy of Evaluation Metrics for Time Series Anomaly Detection,” *Neurocomputing*, 701, 134547 (2026), doi:10.1016/j.neucom.2026.134547. Its objective-oriented metric taxonomy and random-score robustness analysis support the use of complementary point, event, eTaPR and alarm-burden measures.

## Direct comparison with alarm-budgeted ICS evaluation (2026)

Heydari and Nyarko (2026), *IEEE Access*, 14, 17585–17609, DOI 10.1109/ACCESS.2026.3659034, calibrate detectors to false-alarm-event-per-hour budgets with a duty-cycle guardrail and compare event-level Miss/TTD across SWaT and WADI. That work is directly related and must be cited; do not claim novelty for alarm-budgeted event-level evaluation in general.

The BATADAL extension in this repository is a dataset/resolution-specific complementary experiment: it contrasts source-normal point-FPR quantile calibration with A1 event-FAE calibration at six budgets (0.01/0.025/0.05 conservative, plus the 0.1/0.2/0.5 events/hour values used by Heydari–Nyarko) and a 25% duty cap on hourly data. It evaluates seven A2 attack windows and reports off-window alarm workload separately from confirmed attack-window detection. Because BATADAL is hourly, its eventization uses contiguous positive hourly samples (minimum one hour, no dilation, zero cooldown); the numerical budgets and post-processing settings are not directly equated with the high-rate SWaT/WADI settings in the 2026 paper.

The intended empirical distinction is the transfer relation between (i) nominal point-FPR budgets and observed event/alert workload, and (ii) A1 FAE/duty budgets and A2 off-window workload, Point/Event/eTaPR metrics and the official BATADAL score. Eventization uses contiguous positive hourly runs, no dilation, one-hour minimum duration and zero cooldown; the resulting numerical FAE budgets are hourly and are not directly equated with the high-rate SWaT/WADI settings. This is a comparative replication/extension, not a new detector and not a claim to be the first event-budgeted ICS evaluation.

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
