# BATADAL — Independent Normal-Only Water-SCADA Benchmark

**Status:** positive-control implementation and test suite completed successfully in GitHub Actions run [#51849177064](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51849177064), with artifact [17873491733](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51849177064/artifacts/17873491733), archive SHA-256 `7ead1c977438b9a9166bfe6891957e7b08eac90f378113b6fa3d8c7bb480740c`. The run validated 17 result rows, 119 event-delay rows, all seven output hashes, and the official Always-Attack score of 0.75. The per-hour false-positive burden field was then renamed for semantic clarity; its final field-name-validation workflow is in progress, while model predictions and metric values are unchanged.

## Official-score positive-control audit

The final implementation includes an always-attack positive control that predicts an attack at every test hour. The official BATADAL rules describe this naive always-alarm strategy and assign it (S_{TTD}=1), (S_{CM}=0.5), and therefore (S=0.75), despite specificity being zero. The always-normal control receives (S=0.25). In the executed run, always-attack produced precision 0.1948, recall 1.0, point F1 0.3261, FPR 1.0, event F1 0.25, eTaPR F1 0.0, 1,000 false-positive hourly observations per 1,000 normal hours, and an official score of 0.75.

This control is not a candidate detector; it is a sanity check on the scoring rule. It also exposes a limitation of the one-to-one event-episode metric: the all-period alert forms one continuous predicted interval, which overlaps one true event and is counted as one matched event (event recall 1/7, event F1 0.25) and zero false-alarm episodes. Yet it raises false alarms for all 1,682 normal hours and eTaPR is zero. Therefore, event-episode counts must be accompanied by point-level FPR, false-positive-hour burden and eTaPR. The official aggregate score is not a stand-alone measure of operational utility. See the [official BATADAL rules](https://www.batadal.net/images/rules.pdf).

## Measured results

The final verified run generated 17 method rows (15 model/threshold pairs plus always-normal and always-attack controls), 15 source-calibration records and 119 attack/method delay rows. The final workflow checked complete coverage and verified every output file against its SHA-256 manifest. The same run used exact four-decimal operating-point identifiers, avoiding collisions in the low-budget threshold names.

The nominal normal-only calibration budgets are 0.25%, 0.5%, 1%, 2% and 5%. The final 20% of the normal-only source series contains 1,753 observations. Empirical exceedance rates are respectively 0.228%, 0.456%, 0.970%, 1.997% and 4.963% (threshold quantiles are taken only from this source-normal segment).

| Method | Calibration budget | Precision | Recall | Point F1 | Target FPR | Event precision | Event recall | Event F1 | eTaPR F1 | Official S | FP observations / 1000 normal hours | False-alarm events |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Always normal | N/A | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.250 | 0.0 | 0 |
| Always attack | N/A | 0.1948 | 1.0000 | 0.3261 | 1.0000 | 1.0000 | 0.1429 | 0.2500 | 0.0000 | **0.750** | **1000.0** | 0 |
| Isolation Forest | 0.25% | 0.5000 | 0.0123 | 0.0240 | 0.0030 | 0.2222 | 0.2857 | 0.2500 | 0.1319 | 0.361 | 2.97 | 7 |
| Isolation Forest | 0.5% | 0.4286 | 0.0147 | 0.0285 | 0.0048 | 0.2308 | 0.4286 | 0.3000 | 0.1225 | 0.412 | 4.76 | 10 |
| Isolation Forest | 1% | 0.3429 | 0.0295 | 0.0543 | 0.0137 | 0.1667 | 0.7143 | 0.2703 | 0.0918 | 0.506 | 13.67 | 25 |
| Isolation Forest | 2% | 0.3115 | 0.0467 | 0.0812 | 0.0250 | 0.1395 | 1.0000 | 0.2456 | 0.0761 | 0.517 | 24.97 | 43 |
| Isolation Forest | 5% | 0.3276 | 0.0934 | 0.1453 | 0.0464 | 0.0810 | 1.0000 | 0.1505 | 0.2072 | 0.646 | 46.37 | 79 |
| Mahalanobis | 0.25% | 0.3847 | 0.7666 | 0.5123 | 0.2967 | 0.0382 | 1.0000 | 0.0736 | 0.3881 | 0.862 | 296.67 | 176 |
| Mahalanobis | 0.5% | 0.3122 | 0.8231 | 0.4527 | 0.4388 | 0.0411 | 1.0000 | 0.0790 | 0.3451 | 0.842 | 438.76 | 162 |
| Mahalanobis | 1% | 0.2870 | 0.8624 | 0.4307 | 0.5184 | 0.0490 | 1.0000 | 0.0934 | 0.3339 | 0.834 | 518.43 | 137 |
| Mahalanobis | 2% | 0.2654 | 0.8771 | 0.4075 | 0.5874 | 0.0575 | 1.0000 | 0.1087 | 0.3292 | 0.820 | 587.40 | 113 |
| Mahalanobis | 5% | 0.2514 | 0.9140 | 0.3943 | 0.6587 | 0.0638 | 1.0000 | 0.1199 | 0.3094 | 0.812 | 658.74 | 103 |
| PCA reconstruction | 0.25% | **0.8676** | 0.2899 | 0.4346 | **0.0107** | **0.1892** | 1.0000 | **0.3182** | 0.6547 | 0.777 | 10.70 | 30 |
| PCA reconstruction | 0.5% | 0.8148 | 0.3243 | 0.4640 | 0.0178 | 0.1296 | 1.0000 | 0.2295 | **0.7133** | 0.806 | 17.84 | 47 |
| PCA reconstruction | 1% | 0.7273 | 0.3538 | 0.4760 | 0.0321 | 0.0962 | 1.0000 | 0.1750 | 0.6699 | 0.809 | 32.10 | 66 |
| PCA reconstruction | 2% | 0.6844 | 0.4103 | 0.5131 | 0.0458 | 0.0753 | 1.0000 | 0.1400 | 0.6617 | 0.820 | 45.78 | 86 |
| PCA reconstruction | 5% | 0.5783 | 0.4988 | **0.5356** | 0.0880 | 0.0611 | 1.0000 | 0.1148 | 0.6074 | 0.836 | 87.99 | 108 |


### Attack-wise detection delay

For PCA reconstruction, the time-to-detection in hours for official attack IDs 8–14 is:
- 0.25% calibration: 15, 1, 0, 0, 5, 4, 8 (all 7 detected);
- 0.5%, 1% and 2% calibration: 2, 1, 0, 0, 5, 0, 6 (all 7 detected);
- 5% calibration: 2, 1, 0, 0, 3, 0, 5 (all 7 detected).

For the 0.25% PCA point, all seven attack windows are detected with 30 false-alarm events, point precision 0.868, target FPR 1.07%, event precision 0.189, event recall 1.0, event F1 0.318 and eTaPR F1 0.655. The 0.5% PCA point has the highest eTaPR (0.713) and lower point FPR than higher budgets, but event F1 is lower (0.230) and false-alarm episodes increase to 47. At 5%, point F1 rises to 0.536, but target FPR reaches 8.80%, event F1 falls to 0.115 and false alarms rise to 108. These operating points expose an explicit precision/recall/event-burden trade-off; no threshold is chosen by optimizing target labels.

Mahalanobis obtains the highest official aggregate S (0.862 at 0.25%) and detects all seven attack intervals, but target FPR remains 29.7%, event precision is only 0.038 and it produces 176 false-alarm events. Its high official score does not make it operationally preferred. Isolation Forest moves from low FPR and missed events toward seven-of-seven event coverage only at 2%/5% calibration budgets, while point recall remains at or below 0.093 and false-alarm events rise sharply.

The best balanced event-level point among these tested normal-only baselines is PCA at a 0.25% normal calibration budget, while PCA at 0.5% gives the largest eTaPR. This is a trade-off, not a uniformly optimal detector. BATADAL remains a simulated C-Town benchmark and does not establish field readiness.

## Research objective

Evaluate whether normal-only multivariate anomaly scores calibrated on a year of ordinary water-distribution SCADA operation can identify published attack periods in a later three-month BATADAL test series. This is an independent dataset-domain replication of the normal-only HAI experiments, not transfer of fitted weights between HAI and BATADAL.

## Dataset and provenance

The original BATADAL website describes an hourly SCADA dataset for the simulated C-Town water distribution network. Training Dataset 1 is generated from a one-year simulation and contains no attacks. The three-month test set was originally released without row-level labels. The competition's official test-attack table publishes seven attack intervals (IDs 8–14), with their start, end and duration.

The workflow uses a public GitHub mirror pinned to commit f3cc2dcd519af5015f4e2bf58091bd26cfeddf6f. It checks:
- dataset03.csv: 2,931,627 bytes, Git blob SHA-1 7e337dfda4266b34982f39be535a0d58da14724f;
- test_dataset.csv: 519,311 bytes, Git blob SHA-1 29abe5b39d708aa75716c6bef50c67e04ab07ec2;
- SHA-256 values are recorded in the machine-readable output manifest.

The official event table is treated as the authority for target labels. The mirror ATT_FLAG column is read only after predictions have been frozen, solely to cross-check that all reconstructed point labels agree exactly with the official seven event windows. The experiment aborts on any mismatch.

## Dataset inspection

The pinned mirror has 8,761 hourly normal-only source rows and 2,089 hourly test rows, with 43 numerical telemetry channels. The test data cover 4 January 2017 through 1 April 2017. The public dataset does not identify a time zone; all event matching therefore uses its native timestamp labels without assigning UTC. The seven official event durations sum to 407 attack-hour observations:

| Attack ID | Start (dataset time; zone unspecified) | End (dataset time; zone unspecified) | Duration (h) |
|---:|---|---|---:|
| 8 | 16 Jan 2017 09:00 | 19 Jan 2017 06:00 | 70 |
| 9 | 30 Jan 2017 08:00 | 2 Feb 2017 00:00 | 65 |
| 10 | 9 Feb 2017 03:00 | 10 Feb 2017 09:00 | 31 |
| 11 | 12 Feb 2017 01:00 | 13 Feb 2017 07:00 | 31 |
| 12 | 24 Feb 2017 05:00 | 28 Feb 2017 08:00 | 100 |
| 13 | 10 Mar 2017 14:00 | 13 Mar 2017 21:00 | 80 |
| 14 | 25 Mar 2017 20:00 | 27 Mar 2017 01:00 | 30 |
| **Total** | | | **407** |

The test mirror's ATT_FLAG was checked against these exact timestamps and durations: its 407 positive hourly rows fall into exactly these seven intervals. The official original test data were unlabeled, so the manuscript must describe these as time-window-derived point labels, not as originally supplied pointwise ground truth.

## Leakage-safe protocol

1. Use only Training Dataset 1 for model development. Confirm every source ATT_FLAG value is zero.
2. Keep the final 20% of source observations, in chronological order, exclusively for normal-only threshold calibration. Fit median imputation and standardization on the first 80% only.
3. Fit three independent unsupervised methods on the first 80%: Isolation Forest, Ledoit-Wolf Mahalanobis distance and PCA reconstruction error.
4. For each score family, freeze the upper-tail calibration thresholds corresponding to nominal source-normal FPR targets of 0.25%, 0.5%, 1%, 2% and 5%.
5. Apply the 15 frozen model/threshold combinations, an always-normal negative control and an always-attack positive control to the complete test series.
6. Only after every prediction is frozen, reconstruct test labels from the official event table and compare them row-wise with the mirror ATT_FLAG for integrity.
7. Report point, event and official competition metrics. No test label is used for model fitting, preprocessing, threshold selection or prediction.

All 43 numerical telemetry channels are used. The feature list excludes DATETIME, ATT_FLAG and the internal timestamp column. Missing-value handling and standardization are fitted on the source training partition only.

## Metrics

Point-level precision, recall, F1, accuracy, false-positive rate and specificity are reported. Event-level reporting includes event precision/recall/F1, missed/detected/false-alarm event counts, detection delay and eTaPR F1. False-alarm burden is measured per 1,000 normal hourly observations.

The scoring implementation is unit-tested against the perfect detector, always-normal control and the official always-alarm edge case (S=0.75). The official BATADAL competition score is also implemented:
- S_TTD = 1 − mean(TTD_i / duration_i), where an undetected event receives TTD equal to its complete duration;
- S_CM = (TPR + TNR) / 2;
- S = 0.5 × S_TTD + 0.5 × S_CM.

This makes event-time detection and false-alarm control visible in addition to point F1.

## Reproducible execution

The dedicated Actions workflow downloads the two pinned CSV files, verifies sizes and Git blob SHA-1 values, installs a pinned eTaPR implementation, runs Ruff and focused tests, evaluates all 15 model/threshold pairs and both degenerate controls, validates seven attack windows and 407 positive rows, checks both controls and the Always-Attack score of 0.75, verifies every output SHA-256, and uploads the evidence archive.

Local execution after obtaining the pinned data and scoring dependency:

~~~bash
python -m experiments.scripts.run_batadal_benchmark --train-csv data/external/batadal/dataset03.csv --test-csv data/external/batadal/test_dataset.csv --output-dir artifacts/batadal --calibration-fprs 0.0025 0.005 0.01 0.02 0.05
~~~

## Limitations

- BATADAL is a simulated C-Town network, not an operational field deployment.
- Source and test represent one simulated network and one benchmark scenario; this is a second dataset and telemetry domain, not an independent physical plant.
- Attack point labels are reconstructed from published intervals; compromised component localization is not established by these labels.
- The public mirror is used because the official download links are not directly consumable by the execution environment; the mirror is pinned and checksummed, and its flag column is cross-checked against the official published event table.
- BATADAL and HAI detectors are independently trained and calibrated. This is multi-dataset evaluation, not cross-dataset transfer learning.
- No production-readiness or field generalization claim is supported.

## Citation

Taormina, R., Galelli, S., Tippenhauer, N. O., Salomons, E., Ostfeld, A., et al. (2018). The Battle Of The Attack Detection Algorithms: Disclosing Cyber Attacks On Water Distribution Networks. *Journal of Water Resources Planning and Management*, 144(8). https://doi.org/10.1061/(ASCE)WR.1943-5452.0000969

Official BATADAL data and event table: https://www.batadal.net/data.html
