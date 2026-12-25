# BATADAL — Independent Normal-Only Water-SCADA Benchmark

**Status:** implementation, official-event reconstruction tests, checksum-pinned workflow and this protocol are committed. The numerical results are pending a complete successful GitHub Actions run; no detector-performance claim should be taken from this protocol document alone.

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
4. For each score family, freeze the upper-tail calibration thresholds corresponding to nominal source normal FPR targets of 0.5% and 1%.
5. Apply the six frozen model/threshold combinations and an always-normal negative control to the complete test series.
6. Only after every prediction is frozen, reconstruct test labels from the official event table and compare them row-wise with the mirror ATT_FLAG for integrity.
7. Report point, event and official competition metrics. No test label is used for model fitting, preprocessing, threshold selection or prediction.

All 43 numerical telemetry channels are used. The feature list excludes DATETIME, ATT_FLAG and the internal timestamp column. Missing-value handling and standardization are fitted on the source training partition only.

## Metrics

Point-level precision, recall, F1, accuracy, false-positive rate and specificity are reported. Event-level reporting includes event precision/recall/F1, missed/detected/false-alarm event counts, detection delay and eTaPR F1. False-alarm burden is measured per 1,000 normal hourly observations.

The official BATADAL competition score is also implemented:
- S_TTD = 1 − mean(TTD_i / duration_i), where an undetected event receives TTD equal to its complete duration;
- S_CM = (TPR + TNR) / 2;
- S = 0.5 × S_TTD + 0.5 × S_CM.

This makes event-time detection and false-alarm control visible in addition to point F1.

## Reproducible execution

The dedicated Actions workflow downloads the two pinned CSV files, verifies sizes and Git blob SHA-1 values, installs a pinned eTaPR implementation, runs Ruff and focused tests, evaluates all methods, validates seven attack windows and 407 positive rows, checks the always-normal negative control, verifies every output SHA-256, and uploads the evidence archive.

Local execution after obtaining the pinned data and scoring dependency:

~~~bash
python -m experiments.scripts.run_batadal_benchmark --train-csv data/external/batadal/dataset03.csv --test-csv data/external/batadal/test_dataset.csv --output-dir artifacts/batadal --calibration-fprs 0.005 0.01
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
