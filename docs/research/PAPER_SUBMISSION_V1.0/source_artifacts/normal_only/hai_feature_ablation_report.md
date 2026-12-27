# HAI 21.03 — Multivariate Feature-Dimension and Detector Ablation

**Protocol:** models are fitted using only the first chronological fraction of normal-only train1; thresholds are calibrated using only its final normal-only holdout. The five labelled target captures are evaluated separately. Target labels are joined only after all predictions are frozen.

- Dataset: HAI (HIL-based Augmented ICS) Security Dataset, version 21.03, commit 2a814cebc9a66b06c9e5cd545e2d72e65d383737.
- Licence: CC-BY-SA-4.0; attribution and ShareAlike obligations apply.
- Requested feature budgets: 2, 4, 8 tags per process; the actual count is capped by the number of complete finite source/target tags available for that process.
- Models: isolation_forest, ledoit_wolf_mahalanobis, pca_reconstruction.
- Source calibration FPRs: 0.500%, 1.000%.
- Fit/calibration split: 80%/20%; trees=200.

## Feature selection

For each process, up to K numeric process-prefixed columns in original train1 CSV order are selected. A tag must have complete finite coverage in train1 and every included target capture. If fewer than K tags satisfy that criterion, the model uses all available common tags and records the actual dimension per process. No target label, attack event ID or target metric is used for feature selection.

| Process | Selected feature order (maximum K) | Actual maximum feature count |
|---|---|
| P1 | P1_B2004, P1_B2016, P1_B3004, P1_B3005, P1_B4002, P1_B4005, P1_B400B, P1_B4022 | 8 |
| P2 | P2_24Vdc, P2_ASD, P2_AutoGO, P2_CO_rpm, P2_Emerg, P2_HILout, P2_MSD, P2_ManualGO | 8 |
| P3 | P3_FIT01, P3_LCP01D, P3_LCV01D, P3_LH, P3_LIT01, P3_LL, P3_PIT01 | 7 |
| P4 | P4_HT_FD, P4_HT_LD, P4_HT_PO, P4_HT_PS, P4_LD, P4_ST_FD, P4_ST_GOV, P4_ST_LD | 8 |

## Cross-capture descriptive results

| Model | K | Nominal FPR | Mean Point F1 | SD | Mean Recall | Mean FPR | Mean eTaPR F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| negative_control | 0 | 0.0 | 0.0000 | 0.0 | 0.0000 | 0.0000 | 0.0 |
| isolation_forest | 2 | 0.005 | 0.0045 | 0.0014851641924078706 | 0.0031 | 0.0043 | 0.00044356358662696284 |
| isolation_forest | 2 | 0.01 | 0.0109 | 0.003361719908962053 | 0.0100 | 0.0092 | 0.0010829571584952242 |
| isolation_forest | 4 | 0.005 | 0.0580 | 0.02150694244448788 | 0.0439 | 0.0053 | 0.05961430357724591 |
| isolation_forest | 4 | 0.01 | 0.0683 | 0.01971185756672404 | 0.0676 | 0.0096 | 0.02657374627234431 |
| isolation_forest | 8 | 0.005 | 0.0568 | 0.028098194278456168 | 0.0444 | 0.0061 | 0.047682212694173325 |
| isolation_forest | 8 | 0.01 | 0.0555 | 0.02250298909504535 | 0.0583 | 0.0120 | 0.032796524536242225 |
| ledoit_wolf_mahalanobis | 2 | 0.005 | 0.0056 | 0.003173240672691282 | 0.0038 | 0.0041 | 0.0012809439157647792 |
| ledoit_wolf_mahalanobis | 2 | 0.01 | 0.0095 | 0.0031127131554355113 | 0.0082 | 0.0080 | 0.0011790575249934 |
| ledoit_wolf_mahalanobis | 4 | 0.005 | 0.1335 | 0.03782522293231189 | 0.1096 | 0.0059 | 0.06004153473056382 |
| ledoit_wolf_mahalanobis | 4 | 0.01 | 0.1093 | 0.030469339850804678 | 0.1145 | 0.0109 | 0.03765135630391415 |
| ledoit_wolf_mahalanobis | 8 | 0.005 | 0.1197 | 0.034182958138417124 | 0.0963 | 0.0061 | 0.056859222330720514 |
| ledoit_wolf_mahalanobis | 8 | 0.01 | 0.0966 | 0.02700851323253688 | 0.0994 | 0.0108 | 0.044638879607623444 |
| pca_reconstruction | 2 | 0.005 | 0.0055 | 0.0014136403182745643 | 0.0033 | 0.0021 | 0.003147137164569628 |
| pca_reconstruction | 2 | 0.01 | 0.0088 | 0.0010751912883453433 | 0.0060 | 0.0039 | 0.0019381683215017101 |
| pca_reconstruction | 4 | 0.005 | 0.0859 | 0.03204123282960739 | 0.0631 | 0.0043 | 0.09232415069690088 |
| pca_reconstruction | 4 | 0.01 | 0.0682 | 0.022240326239691757 | 0.0687 | 0.0107 | 0.035924878203706975 |
| pca_reconstruction | 8 | 0.005 | 0.0944 | 0.03431922960301184 | 0.0786 | 0.0067 | 0.03140994184992389 |
| pca_reconstruction | 8 | 0.01 | 0.0788 | 0.027839777201912202 | 0.0873 | 0.0129 | 0.025334303082000256 |

The five HAI captures belong to one HIL-based testbed and share one source reference. Means and sample standard deviations are descriptive; they are not confidence intervals and do not establish independent-site generalization.

## Interpretation limits

- K denotes a requested feature budget. The actual count can be lower for a process if fewer tags have complete finite coverage across train1 and every target; the per-process actual dimension is reported.
- Only source-order finite sensor tags are evaluated; this is not full-plant or topology-level modelling.
- Ledoit-Wolf Mahalanobis distance and PCA reconstruction error are normal-only novelty scores, not attack-family classifiers.
- Source calibration FPR does not guarantee target FPR under capture/domain shift.
- P4 uses the publisher's global attack label and can overlap P1/P2 labels; process stream counts are not unique physical incidents.
- These experiments do not establish field deployment effectiveness, production readiness, DDoS detection or cross-plant generalization.

## Dataset citation

Shin, H.-K., Lee, W., Yun, J.-H., & Min, B.-G. (2021). Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed. Cyber Security Experimentation and Test Workshop, 36-40. https://doi.org/10.1145/3474718.3474719

