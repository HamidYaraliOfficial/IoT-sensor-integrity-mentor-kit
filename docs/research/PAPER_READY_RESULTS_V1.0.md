# Paper-ready experimental results addendum (26 December 2026)

This addendum consolidates the latest reproducible HAI 21.03, BATADAL and supplementary PIADE experiments for the manuscript branch. It is an evidence report, not a production-readiness claim. Detailed plots, raw outputs, original Actions artifacts and package manifests are distributed in the accompanying research bundle.

## Recommended positioning

**Protocol-Aware Evaluation of Industrial Sensor Anomaly Detection: Capture Transfer, Temporal Context, and Event-Level Calibration**

The defensible contribution is an empirical study of protocol sensitivity, event-level reliability and calibration transfer. The work does not introduce a new detector architecture. Keep supervised HAI, normal-only HAI/BATADAL and PIADE operational-integrity tasks separate.

## Public datasets and boundaries

| Dataset | Evaluation role | Boundary |
|---|---|---|
| HAI 21.03 | Supervised capture-transfer, temporal feature and PID-inspired ablation | Five labelled target captures come from one HIL-based testbed, not five independent plants. Source dataset commit: `2a814cebc9a66b06c9e5cd545e2d72e65d383737`. |
| BATADAL | Normal-only calibration-transfer benchmark on simulated C-Town water SCADA | 8,761 normal source hours; 2,089 target hours; 43 channels; 407 attack hours across seven official event windows. Point labels reconstructed from the official timetable and cross-checked against the pinned mirror's ATT_FLAG. |
| PIADE 1.0 | Supplementary operational sensor-integrity benchmark | Five packaging machines and 20 directed device transfers; downtime/performance-loss labels are not cyberattack labels. DOI: 10.5281/zenodo.7071747. |

## HAI split sensitivity and supervised temporal-context results

Do not pool these split protocols. Random within-capture split is only a diagnostic; chronological 80/20 is a future suffix within a known capture; LOCO holds out one complete target capture in each of five folds. All HAI target captures remain from the same HIL testbed.

| Protocol | Point F1 | Event F1 | eTaPR F1 | FPR | False alarms / process-hour |
|---|---:|---:|---:|---:|---:|
| Random within-capture RF diagnostic | 0.9869 | n/a | n/a | 0.00045 | n/a |
| Chronological 80/20, Extra Trees + global temporal, threshold 0.50 | 0.4642 ± 0.3237 | 0.3873 ± 0.3858 | 0.6672 ± 0.2316 | 0.0034 | 1.177 |
| LOCO, Extra Trees + global temporal, threshold 0.75 | 0.7166 ± 0.0996 | 0.4959 ± 0.1765 | 0.6716 | 0.0070 | 1.003 |
| LOCO, Extra Trees + global temporal, threshold 0.90 | 0.6734 ± 0.1185 | 0.5149 ± 0.0658 | 0.6990 | 0.0032 | 0.794 |

The ± values are sample standard deviations across five held-out captures, not confidence intervals. At threshold 0.75 the model has PR-AUC 0.7342 and ROC-AUC 0.9593. Threshold 0.90 trades lower point F1 for higher event/eTaPR F1 and a lower alarm rate. Report the full predeclared threshold sweep rather than selecting a target-optimal operating point.

At threshold 0.75, temporal feature variants within the same supervised experiment yield:
- P4-local level: Point F1 0.3936; Event F1 0.2276; eTaPR 0.4156.
- P4-local temporal: Point F1 0.4792; Event F1 0.2453; eTaPR 0.4357.
- Global level: Point F1 0.5306; Event F1 0.4465; eTaPR 0.5802.
- Global temporal: Point F1 0.7166; Event F1 0.4959; eTaPR 0.6716.

Against the global-level variant, the global-temporal point-F1 paired difference across the same five captures is +0.1861 (paired t 95% CI [0.1341, 0.2380], p=0.0006; exact Wilcoxon p=0.0625). Event-F1 changes by +0.0494 (95% CI [-0.1231, 0.2219], p=0.471; Wilcoxon p=0.625), while FPR increases by +0.0048 (paired t p=0.0019; Wilcoxon p=0.0625). Thus the result is a strong observed pointwise gain with an alarm-rate trade-off, but event-level improvement is not established by the small-sample exact test. It does not establish zero-day detection or independent-plant generalization.

## PID-inspired feature ablation

The separate five-fold LOCO ablation uses 34 nominal causal features from available PID telemetry (tracking errors/derivatives, valve mismatch, sensor liveness, cross-loop correlations and global freeze count). Missing signals are not fabricated; unavailable setpoint/feedback channels are represented as degenerate features. Imputation and ANOVA feature selection are fitted only on outer-training captures.

| Extra Trees feature set | Threshold | Point F1 | Event F1 | eTaPR F1 | FPR | False alarms/hour |
|---|---:|---:|---:|---:|---:|---:|
| Physics only | 0.75 | 0.5232 ± 0.0904 | 0.3362 ± 0.0711 | 0.5568 | 0.0016 | 0.901 |
| Global temporal only | 0.75 | 0.6417 ± 0.1171 | 0.4986 ± 0.1006 | 0.7139 | 0.0017 | 0.851 |
| Global temporal + physics | 0.75 | 0.6189 ± 0.1533 | 0.5034 ± 0.0831 | 0.7192 | 0.0016 | 0.797 |

Paired five-fold differences (temporal+physics minus temporal-only) are not significant at α=0.05. At threshold 0.90, Event-F1 Δ=+0.0460 (95% paired t CI [-0.0295, +0.1216], p=0.166) and eTaPR Δ=+0.0484 (95% CI [-0.0160, +0.1129], p=0.105; exact Wilcoxon p=0.188). At threshold 0.75, Event-F1 Δ=+0.0049 (p=0.931) and eTaPR Δ=+0.0053 (p=0.717). With only five captures from one testbed, describe this as an inconclusive, exploratory signal—not a confirmed incremental gain.

## BATADAL normal-only calibration transfer

PCA reconstruction results across five source-normal calibration budgets:

| Budget | Precision | Recall | Point F1 | Target FPR | Event F1 | eTaPR F1 | Events detected | False-alarm episodes | Mean delay |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.25% | 0.8676 | 0.2899 | 0.4346 | 0.0107 | 0.3182 | 0.6547 | 7/7 | 30 | 4.71 h |
| 0.5% | 0.8148 | 0.3243 | 0.4640 | 0.0178 | 0.2295 | 0.7133 | 7/7 | 47 | 2.00 h |
| 1% | 0.7273 | 0.3538 | 0.4760 | 0.0321 | 0.1750 | 0.6699 | 7/7 | 66 | 2.00 h |
| 2% | 0.6844 | 0.4103 | 0.5131 | 0.0458 | 0.1400 | 0.6617 | 7/7 | 86 | 2.00 h |
| 5% | 0.5783 | 0.4988 | 0.5356 | 0.0880 | 0.1148 | 0.6074 | 7/7 | 108 | 1.57 h |

PCA at 0.25% is a higher-precision operating point; increasing the calibration budget improves point recall but increases alarm burden and reduces Event F1. Mahalanobis at 0.25% attains official BATADAL score 0.862 but target FPR 0.2967 and 176 false-alarm episodes. The always-attack control scores 0.75 under the official aggregate despite FPR=1, flagging all 1,682 normal hours and attaining eTaPR F1=0. Therefore the official score must not be reported alone; accompany it with FPR, alarm episodes and event-aware metrics.

## PIADE supplementary result

For operational downtime/performance-loss labels only, CUSUM-only achieves point F1 0.657 and recall 0.990 but FPR 0.990 and Event F1 0.000071. This is supplementary operational-integrity evidence and must not be described as cybersecurity detection.

## Reproducibility and test evidence

Successful experiment workflows:
- HAI temporal-context LOCO, eTaPR-complete rerun: [Actions 51915630566](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51915630566), five folds, 420 result rows, 84 summaries.
- HAI PID-inspired LOCO: [Actions 51915415790](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51915415790), five folds, 180 result rows, 36 summaries.
- HAI chronological 80/20: [Actions 51913664064](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51913664064), five captures, 90 result rows, 18 summaries.
- HAI supervised LOCO: [Actions 51846644495](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51846644495).
- BATADAL normal-only benchmark: [Actions 51849763923](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51849763923).
- PIADE directed cross-device benchmark: [Actions 51817697066](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51817697066).

Main-branch CI at commit `b0f8238292506c4ac5ec42af1d46702c8c0fc25c7ca08eec4130a5374e22be23`:
- Python 3.11 and 3.12: 700 passed and 18 skipped each.
- API 74; PostgreSQL 28; TimescaleDB 15; MQTT 23; Redis 12 passed.
- Windows/Ubuntu × Python 3.11/3.12: 4/4 acceptance jobs passed.
- Gitleaks full-history scan passed.
The 18 minimal-job skips are optional-dependency tests; the separate service integration jobs installed their dependencies and passed. These checks refer to the main snapshot. The recent research workflows execute on open PR branches, not yet all merged into main.

All 36 files referenced by the six experiment manifests that were present in the downloaded artifacts were verified by byte size and SHA-256. All seven downloaded ZIP files (six experiment archives plus the consolidated bundle) passed ZIP integrity checks. The experiment manifests also retain pinned dataset/source provenance and workflow identifiers.

## Claims and limitations

**Supported:** split strategy materially changes measured performance; global temporal context yields a large observed point-F1 gain over global-level features in the same HAI supervised protocol, but the exact five-fold nonparametric test is borderline and Event-F1 improvement is not established; source-normal calibration does not guarantee target false-alarm rate or event workload; point/aggregate metrics may hide pathological alarms.

**Not supported:** independent-plant generalization; zero-day detection; learned-weight transfer from HAI to BATADAL; statistically significant PID-feature improvement; production readiness; or cyberattack detection on PIADE.

Before journal submission: freeze one primary hypothesis and a label-independent operating-point rule; add an independently collected ICS dataset/site; repeat stochastic models across seeds; report event-delay and false-alarm-duration distributions; verify references, dataset/eTaPR citations and licenses; apply venue formatting and independent proofreading. Merge the research PR chain only after independent review; do not bypass protected-main rules.

## Core references

1. Shin, H.-K., Lee, W., Yun, J.-H., & Min, B.-G. (2021). Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed. DOI: [10.1145/3474718.3474719](https://doi.org/10.1145/3474718.3474719). [HAI repository](https://github.com/icsdataset/hai).
2. Taormina, R., et al. (2018). The Battle of the Attack Detection Algorithms: Disclosing Cyber Attacks on Water Distribution Networks. *Journal of Water Resources Planning and Management*, 144(8). [BATADAL data](https://www.batadal.net/data.html).
3. Vrachimis, S. G., et al. (2018). Model-based approach for cyber-physical attack detection in water distribution systems. *Water Research*, 139, 132–143. DOI: [10.1016/j.watres.2018.03.039](https://doi.org/10.1016/j.watres.2018.03.039).
4. Chahine, K., & Noura, H. N. (2026). Features over Architecture: Physics-Informed Anomaly Detection in Industrial Control Systems. *Future Internet*, 18(6), 308. DOI: [10.3390/fi18060308](https://doi.org/10.3390/fi18060308).
5. Tosato, D., Convento, E., Masiero, C., Susto, G. A., & Beghi, A. (2022). PIADE Dataset, v1.0.0. Zenodo. DOI: [10.5281/zenodo.7071747](https://doi.org/10.5281/zenodo.7071747).
