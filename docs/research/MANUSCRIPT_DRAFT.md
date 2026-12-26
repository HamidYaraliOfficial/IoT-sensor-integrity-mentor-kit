# Manuscript Draft — Calibration Transfer and Event-Level Reliability in Industrial Telemetry Anomaly Detection

**Draft status:** v0.3, evidence-led working draft. The HAI normal-only ablation, BATADAL five-budget benchmark and corrected five-fold HAI supervised leave-one-capture-out experiment have successful Actions runs with verified output manifests. The manuscript is not yet venue-ready: references, publisher formatting, and an external independent-site validation should be completed before submission.

## Proposed title

**Calibration Transfer and Event-Level Reliability in Industrial Telemetry Anomaly Detection: A Reproducible Evaluation Across HAI and BATADAL**

Alternative: **When Normal-Only Calibration Breaks: Event-Aware Evaluation of Industrial Telemetry Anomaly Detectors**

## Abstract

Industrial control-system (ICS) anomaly detectors are frequently compared using pointwise precision, recall and F1, although cyber-physical attacks occur as temporally extended events and the operational cost of false alarms can dominate deployment decisions. Moreover, a false-positive-rate (FPR) budget estimated from normal training data need not transfer to later or different operating conditions. This paper presents a reproducible, evidence-led evaluation of these issues using two public ICS/SCADA benchmark domains: the HIL-based HAI 21.03 dataset and the simulated C-Town BATADAL water-distribution dataset. We compare normal-only Isolation Forest, Ledoit–Wolf Mahalanobis distance and PCA reconstruction models under frozen, source-normal calibration, and report point-level, event-level, eTaPR, time-to-detection and alarm-burden metrics without point adjustment. A HAI feature-dimension ablation evaluates 18 model/feature-budget/threshold combinations over five labelled captures. Its best five-capture point F1 is 0.134, while event F1 is 0.029, showing that better point detection does not imply reliable event detection. A strict forward-time sensitivity analysis restricted to HAI test4 and test5 likewise yields a maximum event F1 of 0.047. On BATADAL, a five-budget calibration sweep finds that PCA reconstruction at a 0.25% source-normal calibration budget detects all seven published attack windows with precision 0.868, point F1 0.435, event F1 0.318 and target FPR 0.0107, while producing 30 false-alarm episodes. Mahalanobis obtains the highest official BATADAL aggregate score (0.862) but incurs a 0.2967 target FPR and 176 false-alarm episodes. The official score also assigns 0.75 to an always-attack control with FPR=1; this control flags all 1,682 normal hours, while the one-to-one event matcher counts one matched event and no separate false-alarm episode. This demonstrates why point FPR, false-positive-hour burden and eTaPR must accompany official and event-episode scores. A separately reported supervised HAI leave-one-capture-out experiment shows a different trade-off: Random Forest at a fixed probability threshold of 0.75 achieves precision 0.716 and event F1 0.256, but recall is only 0.080 and event recall 0.314. Across the normal-only experiments, the transfer of a nominal source FPR is strongly model- and dataset-dependent. The results support an evaluation protocol and comparative evidence, not a new detector or a production-readiness claim. Both primary benchmarks are laboratory/simulation environments, and the HAI captures originate from one HIL-based testbed.

**Keywords:** industrial control systems; SCADA; anomaly detection; calibration transfer; false-positive rate; event-based evaluation; time-series; HAI 21.03; BATADAL; eTaPR

## 1. Introduction

Industrial control systems (ICSs) combine sensors, controllers, actuators and supervisory applications to regulate physical processes. An anomaly detector for such environments must do more than classify individual samples: it should detect temporally extended abnormal behaviour, do so with useful delay, and maintain an alarm rate that operators can sustain. A model that labels most attack samples correctly but emits thousands of fragmented alerts can be operationally unsuitable. Conversely, an extremely conservative model may generate few false alarms while missing most attacks.

Many time-series anomaly-detection studies report pointwise metrics, sometimes combined with point adjustment. Range-based anomalies, however, persist over time and may be partially detected, fragmented into many alerts, or detected only after a significant delay. Tatbul et al. formalized range-based precision and recall to address the mismatch between point-based scoring and temporally extended anomalies. Hwang et al. introduced the enhanced time-series aware Precision and Recall (eTaPR) metric, which is recommended by the HAI dataset maintainers. Separately, Kim et al. demonstrated that point-adjustment can substantially overstate time-series anomaly-detection performance. These findings motivate reporting unadjusted point metrics alongside event-aware measures, rather than selecting a model from a single F1 value.

A second issue concerns threshold calibration. Unsupervised anomaly detectors often estimate a threshold from a held-out segment of normal training data, for example to target a nominal source-normal FPR of 0.5% or 1%. That target is not a guarantee of the same FPR on a later capture or another process domain. Distribution shift, process variation, sensor operating regimes and model-score geometry may cause target alarm rates to differ greatly from the calibration budget. The gap between source-normal calibration and target false alarms must therefore be measured rather than assumed away.

This paper investigates these issues using two distinct public ICS/SCADA dataset domains. HAI 21.03 was collected using a HIL-based augmented ICS testbed; BATADAL concerns the simulated C-Town water-distribution SCADA system. We train and calibrate models independently within each dataset. We do not transfer fitted weights from HAI to BATADAL and do not pool their scores into a single aggregate.

The paper asks four research questions:

- **RQ1 — Calibration transfer:** How closely does a nominal FPR budget measured on normal source data match the FPR observed on labelled target data?
- **RQ2 — Event reliability:** How do model rankings change when point-level scores are considered alongside event precision/recall/F1, eTaPR, false-alarm episodes and alarm-budget constraints?
- **RQ3 — Representation sensitivity:** Does increasing the number of process sensor features improve normal-only multivariate detection on HAI 21.03?
- **RQ4 — Label availability:** How does supervised training on other labelled captures compare with normal-only novelty detection when a complete capture is withheld?
- **RQ5 — Alarm-budget policy:** On hourly BATADAL data, how does source-normal point-FPR calibration compare with source-normal event-FAE calibration under a duty-cycle cap?

The contributions are empirical and methodological:

1. A reproducible evaluation workflow with pinned dataset versions, checksummed inputs, source-only preprocessing and threshold calibration, explicit negative controls, and machine-verifiable output manifests.
2. A five-capture HAI multivariate ablation across three model families, three feature budgets and two nominal normal calibration budgets.
3. A five-budget BATADAL operating-point sweep with seven official attack intervals reconstructed from the published event table and checked against a pinned public mirror.
4. A separate supervised HAI leave-one-capture-out evaluation that makes the distinction between normal-only and label-supervised evidence explicit.
5. An analysis of the calibration-to-target FPR gap and the divergence between point-level and event-level conclusions.
6. A BATADAL-specific comparison of point-FPR and event-FAE calibration, including the three conservative budgets (0.01/0.025/0.05 events per hour) and the published Heydari–Nyarko budgets (0.1/0.2/0.5 events per hour), all with a 25% A1 duty cap.

This work does not introduce a new anomaly-detection algorithm. The evaluated models are established baselines. The contribution is a careful comparative evaluation and an explicit account of the conditions under which apparently favourable metrics fail to reflect event-level or operational quality.

## 2. Related Work

### 2.1 ICS and SCADA anomaly-detection datasets

Public datasets are central to reproducible ICS security research, but they represent different physical processes, collection protocols, labels and threat scenarios. Shin et al. describe the HIL-based Augmented ICS testbed and the HAI 21.03 dataset, which includes process variables and attack scenarios from a coupled control environment. The HAI dataset is not a collection of five independent plants: its five target files are captures from the same HIL-based testbed and share one normal-only training reference.

The BATADAL competition evaluated cyber-physical attack detection in the C-Town water-distribution network. The public benchmark provides a one-year normal-only training series and a later test series with seven published attack intervals. The original test file was distributed without row-level labels; the official event schedule provides the basis for reconstructing point labels. These two datasets offer different process telemetry domains, but both are laboratory/simulation benchmarks rather than independent live industrial deployments.

Other public resources address complementary observation layers. The ICS-ADD dataset provides raw ICS network traffic under simulated DoS, man-in-the-middle and malware scenarios, together with OSSIM and Suricata outputs [8]. It is complementary to HAI and BATADAL, which are used here for process/sensor time-series evaluation; the datasets are not merged because their observation units, labels and attack semantics differ.

### 2.2 Point-level and event-level evaluation

Pointwise precision and recall treat each time sample as an independent scoring unit. This can hide fragmented alerts and does not directly describe whether an entire attack episode is identified. Tatbul et al. introduced range-based precision and recall to account for anomaly intervals. The HAI competition ecosystem recommends eTaPR, an enhanced time-series-aware metric. We therefore report point metrics and event-aware measures side by side.

We do not use point adjustment. Point adjustment changes the prediction sequence after consulting the ground-truth anomaly interval and can reward a detector for only one or a few correctly predicted points within a long event. Kim et al. show that this protocol can lead to misleadingly high anomaly-detection rankings. Bhattacharya et al. similarly argue that conventional point adjustment may overestimate performance and propose balanced point adjustment as an alternative evaluation protocol [11]. We retain the unadjusted predictions rather than applying either post-hoc adjustment; our aim is to report the original detector output alongside event-aware measures.

A 2026 problem-oriented taxonomy organizes more than twenty time-series anomaly metrics around six evaluation objectives, including timeliness, annotation uncertainty, human-audit cost, random-score robustness and cross-dataset comparability [12]. This perspective supports reporting multiple complementary measures rather than treating one aggregate score as a universal ranking. Our always-attack BATADAL audit is a dataset-specific instance of this principle: the official score is 0.75 even though the predictor labels every normal hour as anomalous.

A closely related 2026 study by Heydari and Nyarko explicitly calibrates industrial anomaly detectors to event-alarm-rate budgets with a duty-cycle guardrail, then evaluates missed incidents and detection delay on SWaT and WADI [13]. It also studies post-processing sensitivity and workload trade-offs. We therefore do not claim that alarm-budgeted event-level evaluation is new. Our complementary question is whether point-FPR quantiles calibrated on a normal-only source segment transfer to event-alarm workload and event-level performance on a different, hourly SCADA benchmark, BATADAL, and how point-FPR and event-FAE operating policies compare on that same A1/A2 split. The comparison is dataset- and sampling-resolution-specific: the published SWaT/WADI settings operate at high-rate telemetry, whereas BATADAL is hourly, so eventization parameters and numerical budgets are not copied as though their time units were interchangeable.

### 2.3 Normal-only calibration and supervised detection

Normal-only anomaly detection fits a model using data assumed to represent normal operating behaviour, then identifies deviations at inference time. Isolation Forest, shrinkage-covariance Mahalanobis distance and PCA reconstruction error provide complementary score geometries. A threshold derived from a normal calibration partition controls the observed source-normal exceedance rate, but distribution changes may alter target FPR.

Supervised classifiers instead learn from labelled examples of both normal and anomalous states. Their operating threshold may be fixed in advance or selected using training-only validation. This paper reports supervised HAI leave-one-capture-out results separately from normal-only HAI results because the learning assumptions and information available to the model differ.

Comparative work on HAI and SWaT has shown that the top-performing anomaly detector can differ by dataset, reinforcing the need to avoid generalizing a model ranking from one testbed [7]. TimeSeriesBench broadens this concern to newly arriving and previously unseen time series, and evaluates more than 168 industrial settings [10]. Recent ICS cross-domain representation learning combines network and physical-process signals through graph representations and multi-task learning [9]. Those model-development studies address complementary questions; the present work concentrates on the calibration and evaluation behaviour of established baselines, does not fuse network packets with process sensors, and does not claim a new representation learner.

## 3. Datasets and Label Provenance

### 3.1 HAI 21.03

HAI 21.03 is a HIL-based augmented ICS dataset. The official training file used here is *train1.csv.gz*, pinned to repository commit 2a814cebc9a66b06c9e5cd545e2d72e65d383737. The source capture contains 216,001 timestamps and is treated as normal-only. The target files are *test1.csv.gz* through *test5.csv.gz*, containing 402,005 timestamps in aggregate in the scalar benchmark. Each file and the pinned eTaPR wheel is checked against a recorded Git blob identifier before execution; SHA-256 values for experiment outputs are retained in each run manifest.

The five captures are not independent sites. In addition, test1–test3 precede train1 in the timestamp ordering, while test4 and test5 follow train1. The five-capture results are therefore a within-testbed multi-capture evaluation, not a uniform forward-time validation. We provide a separate sensitivity analysis restricted to test4 and test5 to show the results on the temporally future subset.

The label streams distinguish P1, P2 and P3 process labels from P4, which is the publisher's global attack label. P4 may overlap with the process-specific streams. Process stream observations should not be interpreted as unique physical incidents, and results across P1–P4 should not be summed as if they were disjoint attack populations.

### 3.2 BATADAL

BATADAL is a simulated water-distribution SCADA benchmark for the C-Town network. The pinned public mirror is *SYChen123/Baseline-outlier-detection-algorithms-on-BATADAL-dataset* at commit f3cc2dcd519af5015f4e2bf58091bd26cfeddf6f. The normal source file *dataset03.csv* contains 8,761 hourly rows. The target file *test_dataset.csv* contains 2,089 hourly rows and 43 telemetry channels.

The original test data did not include native row-level attack labels. We reconstruct the hourly binary point labels from the official BATADAL attack timetable (IDs 8–14), which specifies seven start/end intervals and durations. The resulting labels contain 407 attack-hour observations. The reconstructed labels are cross-checked row by row against the pinned mirror's ATT_FLAG column after all model predictions have been frozen. The workflow fails if any label differs. The public dataset does not identify a time zone; all matching uses native dataset timestamps without assigning UTC.

The dataset and output files are pinned by byte size, Git blob SHA-1 and SHA-256. The official BATADAL paper and event timetable remain the authority for dataset interpretation and attack windows.

### 3.3 Dataset separation

HAI and BATADAL are trained and calibrated independently. No feature selection, fitted model weights or thresholds are transferred between them. The comparison is across dataset domains and experimental protocols, not cross-dataset transfer learning. PIADE is not included in the attack-detection results because its labels describe downtime and performance loss rather than cyberattacks.

## 4. Methods and Experimental Protocols

### 4.1 Common preprocessing and leakage controls

For each normal-only experiment, all model fitting, imputation, scaling, feature selection and threshold calibration use source training data only. Target predictions are frozen before target labels are read for scoring. A negative-control detector that always predicts normal is included and must emit zero positive predictions.

No point-adjustment is applied. Thresholds used in the test series are fixed before scoring and are not tuned on target labels. The complete raw output, dataset provenance, software environment and SHA-256 manifest are retained.

### 4.2 HAI normal-only multivariate ablation

The HAI ablation compares three methods:

- Isolation Forest, with anomaly scores based on the negative score_samples output.
- Ledoit–Wolf Mahalanobis distance, using a shrinkage covariance fitted on source-normal data.
- PCA reconstruction error, using a PCA model that retains 95% of variance in the standardized source-fit partition.

For each process P1–P4, candidate features are numeric process-prefixed tags selected in original train1.csv.gz column order. The requested feature budgets are K = 2, 4 and 8. Candidates require complete finite coverage in train1 and all five target files. Because only seven tags for P3 meet the common-coverage condition, its actual K=8 feature budget is capped at seven; actual per-process feature dimensions are recorded.

The first chronological 80% of train1 is used for model fitting and preprocessing. The final 20% is used only for normal calibration. Two nominal source-normal calibration budgets are evaluated: 0.5% and 1%. Score-direction-specific quantiles are computed from the calibration partition and frozen for test1–test5. The five captures are evaluated independently against the same source reference.

The ablation yields 18 learned model/feature-budget/calibration combinations plus the always-normal negative control per capture, producing 95 consolidated method/capture rows, 380 process/capture/method rows and 72 calibration records. Cross-capture means and sample standard deviations are descriptive; they are not confidence intervals because the five captures share one testbed and source reference.

### 4.3 BATADAL normal-only five-budget sweep

The 43 telemetry channels are extracted from the BATADAL source and test files. The first 80% of the chronological normal-only source series is used for fitting; the final 20% is used for calibration. Median imputation and standardization are fitted on the first 80% only.

Isolation Forest, Ledoit–Wolf Mahalanobis distance and PCA reconstruction error are fitted independently on the source fitting partition. Five nominal normal calibration budgets are evaluated: 0.25%, 0.5%, 1%, 2% and 5%. The selected thresholds are frozen and applied to the full BATADAL test sequence.

A second calibration policy targets false-alarm events per hour (FAE), with A1 budgets of 0.01, 0.025 and 0.05 events/hour and a 25% duty-cycle cap. For each model and budget, the threshold is selected from the final 20% normal-only A1 segment as the lowest score threshold satisfying both constraints. The BATADAL sampling interval is one hour; an alarm event is a contiguous run of positive hourly samples, without second-level dilation, with minimum duration one hour and zero cooldown. These hourly eventization rules are intentionally not copied from the second-level SWaT/WADI implementation of Heydari and Nyarko. This yields nine additional model/FAE operating points.

The A1 FAE and duty constraints are measured only on the normal-only calibration segment. On A2, in addition to point/event metrics and official S, we report the alarm-segment rate and duty fraction outside the seven published attack windows. Because the original A2 stream has no native row-level labels outside the official attack windows, this is termed *off-window alarm workload*, not confirmed false-alarm workload. A target-label-blind always-normal negative control and the official-score always-attack audit control are also retained. The complete run therefore emits 15 point-FPR settings, nine event-FAE settings and two controls (26 method/control rows).

After predictions are frozen, labels are reconstructed from the seven official attack intervals and cross-checked with the pinned mirror ATT_FLAG. The official BATADAL score is also computed:

- S_TTD = 1 - mean(TTD_i / duration_i), with a missed event assigned its full duration as detection delay;
- S_CM = (TPR + TNR) / 2;
- S = 0.5 S_TTD + 0.5 S_CM.

The official aggregate is reported alongside point and event metrics; it is not used as the sole model-selection criterion.

A second source-normal calibration policy constrains the number of contiguous alarm episodes per hour (false-alarm emission, FAE) and a maximum 25% time-under-alarm duty cap. Six A1 FAE budgets are evaluated: 0.01, 0.025 and 0.05 events/hour as conservative hourly operating points, plus 0.1, 0.2 and 0.5 events/hour to match the budget values used by Heydari and Nyarko [13]. For hourly BATADAL, an alarm event is a contiguous run of positive hourly samples; no dilation, merge-gap, minimum-length filtering beyond one hour, or cooldown is applied. The lowest score threshold satisfying the A1 FAE budget and duty cap is selected using an inclusive score comparison (score ≥ threshold). The policy is calibrated without A2 labels.

The A2 evaluation additionally reports off-window alarm workload: contiguous positive segments and duty outside the seven published attack windows. Because the original test release has no native row-level labels outside those windows, A2 off-window workload is not called confirmed false-alarm time. These hourly eventization rules are a resolution-specific adaptation, not a literal reproduction of the post-processing pipeline used on high-rate SWaT/WADI in [13].

### 4.4 HAI supervised leave-one-capture-out experiment

This is a distinct, supervised protocol. Five outer folds are used. In each fold, four labelled target captures are available to fit the classifiers, and the fifth complete capture is held out. The held-out labels are accessed only after all predictions for that fold are frozen. Feature selection uses the normal-only train1 schema and source numeric coverage. Sensor-level values and causal first differences are used; gap boundaries reset the first difference. Median imputation and missingness indicators are fitted using the four training captures only. Logistic Regression additionally uses a scaler fitted only on its training fold.

The classifiers are class-weighted Logistic Regression, Random Forest and Histogram Gradient Boosting. Three fixed probability thresholds (0.25, 0.50 and 0.75) are retained as predeclared reference operating points. In addition, we evaluate nested out-of-fold (OOF) normal-score calibration at nominal inner-normal FPR budgets of 0.5%, 1% and 2%. For each outer fold, each of the four outer-training captures is held out once for inner validation; the corresponding model is trained on the other three captures. Predicted scores from inner-validation rows labelled normal are pooled by process and model, and upper-tail quantiles are computed with the higher-quantile rule. The resulting thresholds are applied to a final model fitted on all four outer-training captures, using a strict score-greater-than comparison.

This nested calibration uses the inner validation labels to identify normal rows for the calibration pool; it does not use inner attack labels to choose thresholds, and no label or score from the outer held-out capture enters fitting, calibration or prediction. It is therefore a supervised, known-normal calibration procedure, not label-free or normal-only detection. Because the inner calibration models are fitted on three captures while the final outer model is fitted on four, score-scale transfer is an explicit limitation; the observed outer-test FPR is reported rather than assumed to equal the nominal budget. The always-normal negative control is retained. This experiment measures within-testbed capture transfer under labelled training availability and does not establish cross-plant generalization.

### 4.5 Evaluation metrics

For each frozen binary prediction sequence, we report point-level precision, recall, F1 and FPR. Accuracy is secondary because the target labels are highly imbalanced. Event-level matching is one-to-one, with the capture's estimated sampling gap used as the event merge interval for HAI and one hour for BATADAL. We report event precision, event recall, event F1, missed/detected event counts and mean detection delay. Upstream eTaPR is computed with fixed parameters theta_p=0.5, theta_r=0.1, and delta=0.0. Operational alarm burden is measured as false-alarm events per process-hour for HAI and false-alarm events per 1,000 normal hours for BATADAL.

For the supervised HAI LOCO experiment, average precision and ROC-AUC are computed on the concatenated process observations within each held-out capture and then averaged equally over the five captures. These are capture-level pooled-process summaries, not process-macro averages.

For normal-only calibration transfer, we additionally examine the ratio:

R_FPR = target FPR / nominal source calibration FPR.

A ratio near one indicates that the target FPR is close to the source calibration budget; a large ratio indicates calibration degradation under target shift. This ratio is descriptive and is not a confidence interval.

## 5. Results

### 5.1 HAI normal-only multivariate ablation

Across the five target captures, the best point-level configuration is Ledoit–Wolf Mahalanobis with K=4 and a nominal source calibration FPR of 0.5%. It achieves mean precision 0.1757, recall 0.1096, point F1 0.1335 (sample SD 0.0378), target FPR 0.0059, event F1 0.0287, eTaPR F1 0.0600 and 13.09 false alarms/process-hour. This is a material improvement over the K=2 configurations, but absolute event recall remains poor.

The K=4 PCA configuration at 0.5% source calibration achieves mean point F1 0.0859, event F1 0.0412 and eTaPR 0.0923, with target FPR 0.0043 and 7.24 false alarms/process-hour. K=8 does not consistently improve the trade-off; P3 is capped at seven common features. These results do not support the claim that increasing feature count monotonically improves detection.

Table 1 presents the full HAI feature-dimension and nominal-calibration sweep. Values are equally weighted means across five captures; the F1 dispersion is sample SD, not a confidence interval.

| Model | K | Source FPR | Precision | Recall | Point F1 (SD) | Target FPR | Event F1 | eTaPR F1 | False alarms/process-hour |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest | 2 | 0.5% | 0.0090 | 0.0031 | 0.0045 (0.0015) | 0.0043 | 0.0183 | 0.0004 | 10.85 |
| Isolation Forest | 2 | 1.0% | 0.0129 | 0.0100 | 0.0109 (0.0034) | 0.0092 | 0.0135 | 0.0011 | 22.35 |
| Isolation Forest | 4 | 0.5% | 0.0956 | 0.0439 | 0.0580 (0.0215) | 0.0053 | 0.0176 | 0.0596 | 11.28 |
| Isolation Forest | 4 | 1.0% | 0.0763 | 0.0676 | 0.0683 (0.0197) | 0.0096 | 0.0132 | 0.0266 | 17.27 |
| Isolation Forest | 8 | 0.5% | 0.0873 | 0.0444 | 0.0568 (0.0281) | 0.0061 | 0.0153 | 0.0477 | 11.89 |
| Isolation Forest | 8 | 1.0% | 0.0576 | 0.0583 | 0.0555 (0.0225) | 0.0120 | 0.0114 | 0.0328 | 20.19 |
| Mahalanobis | 2 | 0.5% | 0.0117 | 0.0038 | 0.0056 (0.0032) | 0.0041 | 0.0226 | 0.0013 | 9.08 |
| Mahalanobis | 2 | 1.0% | 0.0121 | 0.0082 | 0.0095 (0.0031) | 0.0080 | 0.0162 | 0.0012 | 16.27 |
| Mahalanobis | 4 | 0.5% | **0.1757** | **0.1096** | **0.1335 (0.0378)** | 0.0059 | 0.0287 | 0.0600 | 13.09 |
| Mahalanobis | 4 | 1.0% | 0.1078 | 0.1145 | 0.1093 (0.0305) | 0.0109 | 0.0191 | 0.0377 | 21.54 |
| Mahalanobis | 8 | 0.5% | 0.1611 | 0.0963 | 0.1197 (0.0342) | 0.0061 | 0.0306 | 0.0569 | 12.34 |
| Mahalanobis | 8 | 1.0% | 0.0962 | 0.0994 | 0.0966 (0.0270) | 0.0108 | 0.0212 | 0.0446 | 19.09 |
| PCA reconstruction | 2 | 0.5% | 0.0189 | 0.0033 | 0.0055 (0.0014) | 0.0021 | 0.0221 | 0.0031 | 6.72 |
| PCA reconstruction | 2 | 1.0% | 0.0183 | 0.0060 | 0.0088 (0.0011) | 0.0039 | 0.0172 | 0.0019 | 10.94 |
| PCA reconstruction | 4 | 0.5% | 0.1406 | 0.0631 | 0.0859 (0.0320) | 0.0043 | **0.0412** | **0.0923** | 7.24 |
| PCA reconstruction | 4 | 1.0% | 0.0706 | 0.0687 | 0.0682 (0.0222) | 0.0107 | 0.0190 | 0.0359 | 19.65 |
| PCA reconstruction | 8 | 0.5% | 0.1243 | 0.0786 | 0.0944 (0.0343) | 0.0067 | 0.0234 | 0.0314 | 11.38 |
| PCA reconstruction | 8 | 1.0% | 0.0744 | 0.0873 | 0.0788 (0.0278) | 0.0129 | 0.0163 | 0.0253 | 18.88 |
| Always normal | N/A | N/A | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.00 |


A strict forward-time analysis restricted to test4 and test5 yields a best point F1 of 0.167 for K=4 Mahalanobis at 0.5% calibration (precision 0.215, recall 0.137, FPR 0.0077, event F1 0.0305 and 17.59 false alarms/process-hour). The best event F1 in that future-only subset is 0.047 for K=4 PCA at 0.5% (point F1 0.070, FPR 0.0053 and eTaPR 0.067). The temporal sensitivity analysis therefore confirms the weakness of event-level detection even when earlier test captures are excluded.

### 5.2 BATADAL calibration and event-level trade-offs

Across the five normal calibration budgets, PCA at 0.25% detects all seven published attack windows with precision 0.8676, recall 0.2899, point F1 0.4346, target FPR 0.0107, event F1 0.3182, eTaPR F1 0.6547 and 30 false-alarm episodes. PCA at 0.5% achieves the highest eTaPR (0.7133), with point F1 0.4640, event F1 0.2295, FPR 0.0178 and 47 false-alarm episodes. PCA at 5% achieves the largest point F1 (0.5356) but its target FPR increases to 0.0880 and event F1 decreases to 0.1148, with 108 false-alarm episodes.

Mahalanobis obtains the highest official BATADAL aggregate score (0.8620 at 0.25%) and detects all seven events, but its target FPR is 0.2967, event precision is 0.0382 and it produces 176 false-alarm episodes. The official score does not sufficiently penalize the operational alarm burden to make this model preferable. Isolation Forest tracks its nominal source FPR budget more closely (target/nominal ratio 0.93–1.37), but its point recall remains at or below 0.0934 and it misses attacks at the stricter calibration budgets.

Table 2 reports all operating points and both degenerate controls. Thresholds are calibrated using only the final 20% of the normal-only source series. “False-positive observations / 1,000 normal hours” counts incorrectly flagged hourly observations, not distinct alert episodes.

| Method | Source calibration | Precision | Recall | Point F1 | Target FPR | Event precision | Event recall | Event F1 | eTaPR F1 | Official S | FP observations / 1,000 normal hours | False-alarm episodes |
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

The official BATADAL rules explicitly document the naive always-alarm edge case: it receives \(S_{TTD}=1\), \(S_{CM}=0.5\), and therefore \(S=0.75\), even though specificity is zero. In our 2,089-hour test sequence, the always-attack control has precision 0.1948, recall 1.0, point F1 0.3261, FPR 1.0, event F1 0.25 and eTaPR F1 0.0. It produces 1,682 false-positive hourly observations, or 1,000 per 1,000 normal hours. Because it creates one uninterrupted predicted alert interval that overlaps one ground-truth event, the one-to-one event matcher counts one matched event (event recall 1/7, event F1 0.25) and zero false-alarm episodes. This is precisely why event-episode counts must be accompanied by false-positive-hour burden and eTaPR; neither the official aggregate score nor event precision alone is sufficient.

The target-to-source FPR ratio is model dependent: 0.93–1.37 for Isolation Forest, 1.76–4.28 for PCA and 13.17–118.67 for Mahalanobis. Thus, a nominal source-normal FPR budget is not a guarantee of target alarm rate. The effect depends on model score geometry and dataset shift. The main interpretation remains a trade-off: PCA at 0.25% offers the strongest event-F1/precision balance in this suite; PCA at 0.5% gives the largest eTaPR; Mahalanobis has the largest official S but an unacceptable false-positive burden.

### 5.3 HAI supervised leave-one-capture-out results

The corrected five-fold run completed successfully in GitHub Actions run [#51846644495](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51846644495); its final artifact is [hai-21-03-loco-supervised](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51846644495/artifacts/17873060660). Five folds, 50 capture/method rows, 200 process rows, held-out-label checks and all seven SHA-256 manifest entries passed. The output metadata independently confirms actual feature dimensions P1=8, P2=8, P3=7 and P4=8.

All values are unweighted descriptive means across five held-out captures; sample standard deviations are not confidence intervals.

| Model | Threshold | Precision | Recall | Point F1 | FPR | Event precision | Event recall | Event F1 | eTaPR F1 | False alarms/process-hour |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 0.25 | 0.0158 | 0.9846 | 0.0310 | 0.7362 | 0.0467 | 0.2983 | 0.0776 | 0.0559 | 3.78 |
| Logistic Regression | 0.50 | 0.0236 | 0.6138 | 0.0454 | 0.2988 | 0.0037 | 0.6881 | 0.0073 | 0.1375 | 87.66 |
| Logistic Regression | 0.75 | 0.1871 | 0.1023 | 0.1263 | 0.0057 | 0.0786 | 0.1268 | 0.0861 | 0.1947 | 1.41 |
| Random Forest | 0.25 | 0.0300 | 0.4642 | 0.0560 | 0.1770 | 0.0040 | 0.6670 | 0.0079 | 0.1629 | 75.55 |
| Random Forest | 0.50 | 0.0899 | 0.1479 | 0.1108 | 0.0174 | 0.0090 | 0.5192 | 0.0177 | 0.2559 | 21.23 |
| Random Forest | 0.75 | **0.7160** | 0.0796 | **0.1426** | **0.00035** | **0.2232** | 0.3138 | **0.2562** | **0.2728** | **0.39** |
| HistGradientBoosting | 0.25 | 0.0236 | 0.6520 | 0.0452 | 0.3295 | 0.0032 | 0.6813 | 0.0063 | 0.1605 | 92.03 |
| HistGradientBoosting | 0.50 | 0.0339 | 0.3952 | 0.0621 | 0.1356 | 0.0033 | 0.6362 | 0.0065 | 0.1780 | 76.87 |
| HistGradientBoosting | 0.75 | 0.2084 | 0.1185 | 0.1378 | 0.0082 | 0.0274 | 0.3741 | 0.0496 | 0.2229 | 10.65 |

At lower thresholds the classifiers move toward high recall but very high FPR and severe event fragmentation. Logistic Regression at threshold 0.25 reaches recall 0.9846 but FPR 0.7362 and point F1 0.0310. Continuous-score average precision (AP) is 0.1186 for Logistic Regression, 0.1102 for Random Forest and 0.1313 for Histogram Gradient Boosting; ROC-AUC is 0.7256, 0.6904 and 0.7279, respectively. For each held-out capture, AP and ROC-AUC are computed after pooling the four process streams; the displayed values are unweighted means across the five held-out captures, not process-macro averages.

These are supervised results and must not be presented as a direct improvement over normal-only HAI detection. They answer a different question because four labelled captures are available to each outer-fold model. Random Forest at 0.75 achieves low false-alarm burden but detects only about 31% of attack events, so the results do not support high-recall or production-readiness claims.

### 5.4 Consolidated answer to the research questions

- **RQ1:** Source-normal calibration does not reliably transfer to every method and dataset. BATADAL target FPR inflation ranges from approximately onefold for Isolation Forest to more than two orders of magnitude for Mahalanobis at the strictest budget.
- **RQ2:** Point metrics and event metrics can rank methods differently. The largest official BATADAL score belongs to Mahalanobis, but it produces a very high target FPR and false-alarm count. PCA provides a more favourable event/precision trade-off at stricter calibration budgets.
- **RQ3:** More features improve some HAI configurations, particularly K=4 Mahalanobis compared with K=2, but the improvement is not monotonic and does not produce strong event detection.
- **RQ4:** Label-supervised training yields a high-precision, low-FPR operating point, but recall and event coverage remain low. It is not equivalent to normal-only novelty detection.

## 6. Discussion

### 6.1 Pointwise performance is not event reliability

The experiments demonstrate that point F1, event F1 and alarm burden describe different behaviours. BATADAL Mahalanobis attains a high point recall and the highest official aggregate score, yet it emits a large number of false-alarm episodes. PCA at stricter calibration detects all attack windows with substantially better precision and fewer false alarms. In HAI, the difference between point F1 and event F1 is even more pronounced: the best multivariate point F1 is 0.134 while its event F1 is 0.029. A model-selection policy based on point F1 alone would miss this weakness.

### 6.2 Nominal FPR budgets are not deployment guarantees

The BATADAL results show a large range in calibration transfer. Isolation Forest's target FPR stays relatively close to the requested normal calibration budget, while Mahalanobis exhibits extreme FPR inflation. PCA is intermediate. A model's calibration threshold must therefore be accompanied by target-domain verification, event coverage and alarm burden. A fixed quantile on a normal holdout does not prove that the operational false-alarm rate will remain within budget under changing process conditions.

### 6.3 Feature dimension does not guarantee improvement

The HAI ablation shows that moving from two features to four can improve some model families, but further increasing the feature budget does not yield monotonic gains. Correlated process tags, process-specific signal quality and the finite common-feature set affect each model differently. Feature dimension should be treated as an experimental factor rather than a proxy for model quality.

### 6.4 Label-supervised learning changes the question

The supervised HAI experiment illustrates the difference between operating under label availability and normal-only learning. A high threshold can sharply reduce false positives and improve precision, but it can also reduce recall and event coverage. It would be invalid to combine these supervised scores with normal-only scores as though they estimate the same task.

## 7. Threats to Validity

1. **External validity:** HAI uses one HIL-based testbed; BATADAL is a simulated water-distribution network. Neither establishes performance on independent live industrial plants.
2. **Temporal validity:** HAI test1–test3 precede train1 in timestamp ordering. The test4/test5 subset addresses only the available future captures and contains just two files.
3. **Label validity:** BATADAL point labels are reconstructed from published event intervals and cross-checked against a pinned mirror; they were not native row-level labels in the original test release.
4. **Capture dependence:** HAI captures share the same testbed and source reference. Cross-capture standard deviations are descriptive, not confidence intervals.
5. **Threshold validity:** fixed source-normal calibration budgets do not guarantee target FPR; thresholds were not selected using target labels.
6. **Event definition:** event matching depends on event construction and merge-gap policy. BATADAL's event-FAE arm uses one-hour contiguous runs with no dilation, zero merge gap and zero cooldown because the source data are hourly; this is not directly interchangeable with the second-level alarm post-processing used in the SWaT/WADI study [13]. We disclose these parameters and report eTaPR alongside the repository's one-to-one event metrics.
7. **Metric validity:** no single event or point metric fully expresses operator workload or process safety. The paper therefore reports multiple complementary metrics.
8. **Operational validity:** throughput, hardware latency, failover, alert triage and closed-loop mitigation were not evaluated in these benchmark runs. No real-time or production-readiness claim is made.
9. **Supervised-label availability:** leave-one-capture-out results use labels from four captures for fitting; they cannot be interpreted as unsupervised or zero-day detection.

## 8. Reproducibility and Availability

The repository includes pinned experiment runners, tests, workflow definitions, output reports and manifest checks:

- HAI five-capture baseline: *docs/research/HAI_21_03_FIVE_CAPTURE_RESULTS.md*.
- HAI multivariate ablation: *docs/research/HAI_21_03_FEATURE_DIMENSION_ABLATION.md*.
- HAI supervised capture holdout: *docs/research/HAI_21_03_LOCO_SUPERVISED.md*.
- BATADAL protocol and measured results: *docs/research/BATADAL_INDEPENDENT_BENCHMARK.md*.
- Evidence-positioning note: *docs/research/MANUSCRIPT_EVIDENCE_AND_POSITIONING.md*.

All result bundles contain CSV tables, machine-readable summaries, plots and SHA-256 manifests. Dataset archives are downloaded at pinned commits and are not committed into the repository. The HAI and BATADAL result artifacts are retained as GitHub Actions artifacts.

Verified workflow evidence:
- HAI multivariate ablation: [run #51843837035](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51843837035), [artifact 17871830509](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51843837035/artifacts/17871830509).
- HAI supervised leave-one-capture-out corrected run: [run #51846644495](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51846644495), [artifact 17873060660](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51846644495/artifacts/17873060660).
- BATADAL five-budget normal-only benchmark: [run #51849763923](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51849763923), [artifact 17872783137](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51849763923/artifacts/17872783137).

## 9. Conclusion

This study evaluates source-normal threshold calibration, point-level detection, event-level reliability and operational alarm burden across two public ICS/SCADA benchmark domains. The experiments show that normal calibration budgets can transfer well for some model/dataset combinations but fail dramatically for others. They also show that pointwise recall and official aggregate scores can obscure excessive false alarms or weak event precision. Multivariate feature expansion and supervised label availability improve selected operating points but do not produce uniformly reliable event detection.

The evidence supports a reproducible comparative evaluation and a recommendation to report point, event, eTaPR, time-to-detection and false-alarm burden together. It does not support a new detector claim, cross-plant generalization or production readiness. Future work should test additional independent physical plants, longer time periods, realistic operating-regime changes and alarm-budget-aware threshold selection.

## References

[1] H.-K. Shin, W. Lee, J.-H. Yun, and B.-G. Min, “Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed,” *Cyber Security Experimentation and Test Workshop (CSET '21)*, 2021, pp. 36–40, doi:10.1145/3474718.3474719.

[2] R. Taormina et al., “Battle of the Attack Detection Algorithms: Disclosing Cyber Attacks on Water Distribution Networks,” *Journal of Water Resources Planning and Management*, vol. 144, no. 8, article 04018048, 2018, doi:10.1061/(ASCE)WR.1943-5452.0000969.

[3] N. Tatbul, T. J. Lee, S. Zdonik, M. Alam, and J. Gottschlich, “Precision and Recall for Time Series,” *Advances in Neural Information Processing Systems (NeurIPS)*, 2018, pp. 1920–1930.

[4] W.-S. Hwang, J.-H. Yun, J. Kim, and B. G. Min, “Do You Know Existing Accuracy Metrics Overrate Time-Series Anomaly Detections?” *Proceedings of the 37th ACM/SIGAPP Symposium on Applied Computing*, 2022, pp. 403–412, doi:10.1145/3477314.3507024.

[5] S. Kim, K. Choi, H.-S. Choi, B. Lee, and S. Yoon, “Towards a Rigorous Evaluation of Time-Series Anomaly Detection,” *Proceedings of the AAAI Conference on Artificial Intelligence*, vol. 36, no. 7, 2022, pp. 7194–7201, doi:10.1609/aaai.v36i7.20680.

[6] S. Sørbø and M. Ruocco, “Navigating the Metric Maze: A Taxonomy of Evaluation Metrics for Anomaly Detection in Time Series,” *Data Mining and Knowledge Discovery*, vol. 38, no. 3, pp. 1027–1068, 2024, doi:10.1007/s10618-023-00988-8.

[7] B. Kim, M. A. Alawami, E. Kim, S. Oh, J. Park, and H. Kim, “A Comparative Study of Time Series Anomaly Detection Models for Industrial Control Systems,” *Sensors*, vol. 23, no. 3, article 1310, 2023, doi:10.3390/s23031310.

[8] G. B. Gaggero, A. Armellin, G. Portomauro, and M. Marchese, “Industrial Control System-Anomaly Detection Dataset (ICS-ADD) for Cyber-Physical Security Monitoring in Smart Industry Environments,” *IEEE Access*, vol. 12, pp. 64140–64149, 2024, doi:10.1109/ACCESS.2024.3395991.

[9] D. Zhan, W. Zhang, L. Ye, X. Yu, H. Zhang, and Z. He, “Anomaly Detection in Industrial Control Systems Based on Cross-Domain Representation Learning,” *IEEE Transactions on Dependable and Secure Computing*, vol. 22, no. 3, pp. 2505–2518, 2025, doi:10.1109/TDSC.2024.3520155.

[10] H. Si, J. Li, C. Pei, H. Cui, J. Yang, Y. Sun, S. Zhang, J. Li, H. Zhang, J. Han, D. Pei, and G. Xie, “TimeSeriesBench: An Industrial-Grade Benchmark for Time Series Anomaly Detection Models,” in *Proceedings of the 2024 IEEE 35th International Symposium on Software Reliability Engineering (ISSRE)*, 2024, pp. 61–72, doi:10.1109/ISSRE62328.2024.00017.

[11] D. Bhattacharya, S. Mukherjee, K. Chandramouli, V. E, A. Jati, and P. Dayama, “Towards Unbiased Evaluation of Time-series Anomaly Detector,” *NeurIPS 2024 Workshop Paper*, 2024.

[12] K. Yang, J. Liu, Y. Song, S. Yang, and Y. Zhou, “A Problem-Oriented Taxonomy of Evaluation Metrics for Time Series Anomaly Detection,” *Neurocomputing*, vol. 701, article 134547, 2026, doi:10.1016/j.neucom.2026.134547.

[13] V. Heydari and K. Nyarko, “Alarm-Budgeted Event-Level Evaluation of ICS Anomaly Detection: Lessons from SWaT and WADI,” *IEEE Access*, vol. 14, pp. 17585–17609, 2026, doi:10.1109/ACCESS.2026.3659034.
