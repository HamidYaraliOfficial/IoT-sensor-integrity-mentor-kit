# BATADAL — Independent Normal-Only Water-SCADA Benchmark

**Protocol:** normal-only source training, chronological 80/20 source fit/calibration split, frozen thresholds, and independent test-series scoring. No test label enters fitting, preprocessing, threshold selection or prediction.

- Pinned public mirror: SYChen123/Baseline-outlier-detection-algorithms-on-BATADAL-dataset, commit f3cc2dcd519af5015f4e2bf58091bd26cfeddf6f.
- Source: 8761 hourly records; 43 telemetry variables; every source flag is normal.
- Test: 2089 hourly records from 2017-01-04T00:00:00 to 2017-04-01T00:00:00.
- Labels reconstructed from the official seven published attack windows and cross-checked against the pinned mirror ATT_FLAG after predictions are frozen.
- Models: Isolation Forest, Ledoit-Wolf Mahalanobis distance and PCA reconstruction error.
- Nominal normal-only calibration FPRs: 0.250%, 0.500%, 1.000%, 2.000%, 5.000%.
- All 43 telemetry channels are used; imputation and standardization are fitted on the source training partition only.

| Method | Precision | Recall | Point F1 | FPR | Event F1 | eTaPR F1 | S_TTD | S_CM | Official S | False alarms / 1000 normal hours |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| always_normal | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.5000 | 0.2500 | 0.0000 |
| always_attack | 0.1948 | 1.0000 | 0.3261 | 1.0000 | 0.2500 | 0.0000 | 1.0000 | 0.5000 | 0.7500 | 1000.0000 |
| isolation_forest_cal_0.0025 | 0.5000 | 0.0123 | 0.0240 | 0.0030 | 0.2500 | 0.1319 | 0.2167 | 0.5047 | 0.3607 | 2.9727 |
| isolation_forest_cal_0.0050 | 0.4286 | 0.0147 | 0.0285 | 0.0048 | 0.3000 | 0.1225 | 0.3188 | 0.5050 | 0.4119 | 4.7562 |
| isolation_forest_cal_0.0100 | 0.3429 | 0.0295 | 0.0543 | 0.0137 | 0.2703 | 0.0918 | 0.5033 | 0.5079 | 0.5056 | 13.6742 |
| isolation_forest_cal_0.0200 | 0.3115 | 0.0467 | 0.0812 | 0.0250 | 0.2456 | 0.0761 | 0.5237 | 0.5109 | 0.5173 | 24.9703 |
| isolation_forest_cal_0.0500 | 0.3276 | 0.0934 | 0.1453 | 0.0464 | 0.1505 | 0.2072 | 0.7679 | 0.5235 | 0.6457 | 46.3734 |
| mahalanobis_cal_0.0025 | 0.3847 | 0.7666 | 0.5123 | 0.2967 | 0.0737 | 0.3881 | 0.9890 | 0.7350 | 0.8620 | 296.6706 |
| mahalanobis_cal_0.0050 | 0.3122 | 0.8231 | 0.4527 | 0.4388 | 0.0795 | 0.3451 | 0.9912 | 0.6922 | 0.8417 | 438.7634 |
| mahalanobis_cal_0.0100 | 0.2870 | 0.8624 | 0.4307 | 0.5184 | 0.0927 | 0.3339 | 0.9959 | 0.6720 | 0.8340 | 518.4304 |
| mahalanobis_cal_0.0200 | 0.2654 | 0.8771 | 0.4075 | 0.5874 | 0.1102 | 0.3292 | 0.9959 | 0.6449 | 0.8204 | 587.3960 |
| mahalanobis_cal_0.0500 | 0.2514 | 0.9140 | 0.3943 | 0.6587 | 0.1197 | 0.3094 | 0.9959 | 0.6276 | 0.8118 | 658.7396 |
| pca_reconstruction_cal_0.0025 | 0.8676 | 0.2899 | 0.4346 | 0.0107 | 0.3182 | 0.6547 | 0.9148 | 0.6396 | 0.7772 | 10.7015 |
| pca_reconstruction_cal_0.0050 | 0.8148 | 0.3243 | 0.4640 | 0.0178 | 0.2295 | 0.7133 | 0.9580 | 0.6532 | 0.8056 | 17.8359 |
| pca_reconstruction_cal_0.0100 | 0.7273 | 0.3538 | 0.4760 | 0.0321 | 0.1750 | 0.6699 | 0.9580 | 0.6609 | 0.8094 | 32.1046 |
| pca_reconstruction_cal_0.0200 | 0.6844 | 0.4103 | 0.5131 | 0.0458 | 0.1400 | 0.6617 | 0.9580 | 0.6823 | 0.8201 | 45.7788 |
| pca_reconstruction_cal_0.0500 | 0.5783 | 0.4988 | 0.5356 | 0.0880 | 0.1148 | 0.6074 | 0.9656 | 0.7054 | 0.8355 | 87.9905 |

## Protocol and label provenance

The original BATADAL test data were released without row-level labels. This experiment reconstructs hourly point labels from the BATADAL team's published attack table (IDs 8–14), which states start, end and duration for each event. This yields 407 attack-hour observations in seven non-overlapping events. The pinned public mirror ATT_FLAG column is used only as a post-prediction integrity check; the run fails if any row differs from the official timetable.

The published BATADAL score is S_TTD = 1 − mean(TTD_i / duration_i), S_CM = (TPR + TNR) / 2, and S = 0.5 × S_TTD + 0.5 × S_CM. An undetected attack is assigned a TTD equal to its full duration, as specified by the competition rules.

## Limitations

- BATADAL is a simulated C-Town water-distribution SCADA benchmark, not an operational field site.
- Source and test represent one simulated network and one benchmark scenario; this is a second dataset domain, not an independent physical plant.
- The point labels represent published time windows, not component-level compromised-sensor labels.
- The public mirror is pinned by commit, Git blob SHA-1, file size and SHA-256; official BATADAL pages are the authority for attack times.
- No model weights transfer from HAI to BATADAL; each dataset is independently trained and calibrated.
- No production-readiness or field generalization claim is supported.

## Citation

Taormina, R., Galelli, S., Tippenhauer, N. O., Salomons, E., Ostfeld, A., et al. (2018). The Battle Of The Attack Detection Algorithms: Disclosing Cyber Attacks On Water Distribution Networks. Journal of Water Resources Planning and Management, 144(8). https://doi.org/10.1061/(ASCE)WR.1943-5452.0000969

Official data and event table: https://www.batadal.net/data.html

