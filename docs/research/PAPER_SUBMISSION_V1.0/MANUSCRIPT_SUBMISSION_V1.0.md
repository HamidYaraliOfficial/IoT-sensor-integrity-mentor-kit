# Protocol Sensitivity and Event-Level Reliability in Industrial Telemetry Anomaly Detection: A Reproducible Evaluation of HAI 21.03 and BATADAL

**Manuscript version:** 1.0 (26 December 2026)  
**Article type:** Original research / reproducible empirical evaluation  
**Authors:** Hamid Yarali¹; Hamed Yarali²  
**Affiliations:** ¹ [Verify Hamid Yarali's current institutional affiliation]; ² [Verify Hamed Yarali's current institutional affiliation]. If both authors share one affiliation, use a single shared affiliation.  
**Corresponding author:** Hamid Yarali — [Insert and verify corresponding e-mail before submission]  
**Target journal:** To be selected; this is a venue-neutral manuscript draft.

## Abstract

Industrial control-system (ICS) anomaly detectors are commonly summarized by point-wise precision, recall and F1, although operators experience attacks and abnormal process behaviour as intervals and must manage false-alarm workload. This study examines how validation protocol, feature representation and source-normal threshold calibration alter the apparent reliability of industrial telemetry detectors. We conduct separate, leakage-controlled experiments on the HIL-based HAI 21.03 ICS dataset and the simulated C-Town BATADAL water-distribution dataset. On HAI, a five-fold leave-one-complete-capture-out (LOCO) experiment evaluates Random Forest, Extra Trees and Histogram Gradient Boosting using causal temporal features and either process-local or global telemetry context. For the publisher-wide global `attack` target, the best descriptive Extra Trees operating point using all-process causal-temporal input (fixed probability threshold 0.75) yields mean point F1 0.7166, event F1 0.4959 and eTaPR F1 0.6716 across five held-out captures, with a target false-positive rate (FPR) of 0.0070 and 1.00 false-alarm episode per process-hour. At threshold 0.90, event F1 and eTaPR increase to 0.5149 and 0.6990, respectively, while point recall decreases and the mean detection delay rises. A matched feature ablation shows a substantial observed point-F1 increase when global P1-P4 telemetry and causal temporal features are used together, but the five-capture exact Wilcoxon test is borderline and event-F1 improvement is not established. A separate supervised LOCO ablation evaluates a 34-dimensional control-loop feature set adapted from the per-loop concepts in [10]. Its third cross-loop feature is a 60-s Pearson inflow/outflow correlation, rather than the published pump-power/flow energy-balance deviation. The adapted features do not show a statistically supported incremental benefit beyond the temporal baseline. HAI normal-only multivariate calibration remains weak: the best configuration has mean point F1 0.1335 and event F1 0.0287. On BATADAL, PCA reconstruction calibrated at a 0.25% source-normal FPR budget detects all seven published attack windows, with point F1 0.4346, event F1 0.3182, eTaPR F1 0.6547 and target FPR 0.0107; increasing the budget raises point recall but increases false alarms and can reduce event F1. A pathological always-attack control receives an official BATADAL score of 0.75 despite FPR=1 and eTaPR F1=0, demonstrating that an aggregate competition score must be accompanied by point-level and alarm-burden measures. The results support a protocol-aware evaluation framework and a set of reproducible empirical observations, not a new detector, zero-day capability or production-readiness claim. HAI captures originate from one HIL testbed and BATADAL is a simulation; independent-site validation remains necessary.

**Keywords:** industrial control systems; SCADA; time-series anomaly detection; event-based evaluation; calibration transfer; false-alarm rate; HAI 21.03; BATADAL; eTaPR; leave-one-capture-out.

---

## 1. Introduction

Industrial control systems couple physical processes, field sensors, actuators, programmable logic controllers and supervisory systems. Their monitoring data are multivariate and temporally dependent: a cyber-physical attack may alter a sensor reading, actuator command or controller response for an extended interval, while ordinary process transitions can also produce unusual measurements. An anomaly detector is therefore useful only when its output is both diagnostically meaningful and operationally manageable. High point-wise recall may coexist with a large number of fragmented alerts; a conservative threshold may reduce alarms but miss entire attack intervals; and a metric that rewards any overlap with an attack interval can conceal weak point-wise localization.

Three evaluation choices are especially consequential. First, the data split defines the generalization task. A random row-wise split within one capture allows temporally adjacent samples and observations from the same attack episode to appear in both training and test partitions. A chronological split tests a later segment of a known capture. A leave-one-complete-capture-out split (LOCO) tests a file-level holdout, although it does not by itself establish transfer to an independent plant. These protocols answer different questions and should not be compared as interchangeable estimates of deployment performance. Industrial anomaly-detection research has already documented that model rankings can vary by dataset and evaluation configuration [6,8].

Second, point-based metrics do not describe the integrity of predicted event intervals. Range-based precision and recall were introduced to account for temporally extended anomalies [3]. The enhanced time-series-aware Precision and Recall metric (eTaPR) provides another event-aware view [4]; the official HAI repository recommends it for HAI evaluation [14]. The literature also warns that point adjustment can inflate time-series anomaly-detection scores by converting a partial hit into a fully detected event [5]. We therefore preserve frozen, unadjusted predictions and report point F1 alongside event F1, eTaPR, detection delay and false-alarm episode counts.

Third, thresholds calibrated on a normal-only source segment do not guarantee the same false-positive rate on a later or shifted target series. In operational monitoring, the number and duration of alarms matter as much as the detection score. Recent work has explicitly studied alarm-budgeted event-level evaluation on SWaT and WADI [12]. This study does not claim that alarm-budgeted evaluation is new. Instead, it provides a complementary evaluation on HAI 21.03 and hourly BATADAL, emphasizing capture-split sensitivity, event-level metrics and the gap between source-normal calibration targets and target alarm burden.

We use two public ICS/SCADA telemetry domains. HAI 21.03 is derived from a hardware-in-the-loop (HIL) augmented ICS testbed containing boiler, turbine, water-treatment and HIL simulation processes [1]. BATADAL is based on the simulated C-Town water-distribution SCADA system; its official first training set is a one-year normal-only simulation, while its competition test set contains attacks without native row-wise labels [2,15]. The datasets are analyzed independently: models, features and thresholds are not transferred between HAI and BATADAL, and their metrics are never pooled into a single score.

### 1.1. Research questions

The study addresses five questions:

- **RQ1 — Split sensitivity:** How do within-capture random, within-capture chronological and complete-capture holdout protocols change the interpretation of HAI anomaly-detection results?
- **RQ2 — Global and temporal context:** Under a strict five-fold HAI LOCO protocol, does causal temporal context and access to coupled P1-P4 telemetry improve the measured global-attack detection trade-off?
- **RQ3 — Control-loop feature ablation:** Does a 34-dimensional HAI control-loop feature set, adapting the published per-loop PID feature concepts [10] but modifying the cross-loop feature construction, add measurable value beyond the temporal/global telemetry representation under supervised complete-capture LOCO?
- **RQ4 — Normal-only calibration transfer:** How closely do nominal source-normal false-positive budgets transfer to target FPR and event-level workload on HAI and BATADAL?
- **RQ5 — Metric reliability:** Can point, event and official aggregate metrics rank the same detector differently, and what additional workload measures are needed to interpret those scores?

### 1.2. Contributions and scope

The contributions are empirical and methodological:

1. A five-fold, complete-capture HAI supervised evaluation with causal temporal features, process-local and global telemetry scopes, and predeclared probability thresholds.
2. A matched HAI representation ablation that separates local-versus-global telemetry context and level-only-versus-temporal features.
3. A supervised LOCO ablation of a 34-dimensional HAI control-loop feature set adapted from the per-loop tracking-error, valve-mismatch and sensor-liveness concepts in [10]. Its third cross-loop feature is a 60-s Pearson inflow/outflow correlation rather than that paper's pump-power/flow energy-balance deviation; no novelty is claimed for the core per-loop feature concepts.
4. A normal-only HAI multivariate ablation and a separate five-budget BATADAL calibration experiment, both using source-only fitting and threshold selection.
5. A split-sensitivity analysis that explicitly distinguishes random interpolation, future-segment prediction and held-out-capture transfer.
6. An audit of event and official scoring behaviour, including an always-attack negative-control failure case in BATADAL.

The work does **not** introduce a new anomaly-detection algorithm. It does not claim independent-plant generalization, zero-day attack detection, attack-family classification, real-time inference suitability or production readiness. It is an evidence-led evaluation of established baselines and evaluation protocols.

## 2. Related work

### 2.1. Public ICS and SCADA datasets

Shin et al. introduced HAI 21.03 as a dataset from an augmented HIL ICS testbed that connects multiple process systems and provides normal and attack scenarios [1]. The official HAI repository recommends eTaPR for dataset evaluation [14]. Its README licence section states CC BY-SA 4.0, while the repository's embedded Dataset Metadata block lists CC BY 4.0; this inconsistency is retained as a provenance caveat rather than resolved by assumption. The HAI testbed includes a boiler process (P1), turbine process (P2), water-treatment process (P3) and HIL simulation process (P4). These components are coupled within one testbed; the five labelled capture files are not five independent industrial sites.

BATADAL was organized to evaluate cyber-attack detection on a simulated water-distribution system. The official data page distinguishes a one-year normal-only Training Dataset 1, a partially labelled Training Dataset 2 and a three-month test set that was released without row-wise labels [2,15]. The public attack timetable supplies the seven test-window intervals used in this study. Because BATADAL is hourly, it represents a lower sampling resolution than high-rate HIL telemetry; its time-to-detection values are expressed in hours and are not directly comparable to HAI delays in seconds.

Other public ICS datasets capture different modalities. ICS-ADD provides packet-level network traffic, including simulated DoS, man-in-the-middle and malware scenarios, together with OSSIM and Suricata outputs [9]. Those data are complementary to HAI and BATADAL process telemetry, but the observation units and label semantics differ. We therefore do not combine ICS-ADD with the sensor time-series results. PIADE describes industrial packaging-machine operating states and alarms; its labels represent operational downtime and performance loss rather than malicious cyberattacks [11]. It is included only as a supplementary operational-integrity experiment.

### 2.2. Time-series evaluation metrics

Classical precision and recall treat each time point as a separate unit. Tatbul et al. introduced range-based precision and recall to measure how well a detector covers temporally extended ground-truth intervals and how well predicted intervals align with them [3]. Hwang et al. proposed eTaPR, which is used in the HAI evaluation ecosystem [4]. These measures complement point-wise metrics but do not remove the need to inspect alert burden or delay.

Kim et al. showed that point adjustment can overstate time-series anomaly-detection performance [5]. Under point adjustment, detecting a small part of an attack interval may be credited as detecting the entire interval. This study does not apply point adjustment. Instead, it records predictions before target labels are used for scoring and computes point metrics and interval metrics on the frozen predictions. Sørbø and Ruocco's metric taxonomy similarly motivates matching evaluation metrics to the decision objective rather than treating one score as universally sufficient [7]. A later problem-oriented taxonomy organizes more than twenty time-series anomaly metrics into six evaluation dimensions, including timeliness, tolerance to annotation uncertainty, audit-cost penalties and event-miss penalties [16].

### 2.3. Industrial anomaly detection and operational budgets

Kim et al. compared multiple time-series anomaly-detection methods on SWaT and HAI and found that model rankings differed across datasets [6]. TimeSeriesBench broadened industrial testing to more than 168 evaluation settings and highlighted the distinction between future segments and previously unseen time series [8]. These findings reinforce the need to state the validation protocol alongside the metric. Complementary work on cross-domain representation learning constructs graph-based representations that connect network behaviour with physical-process telemetry [13]. The present study is narrower: it uses the public process telemetry supplied by HAI and BATADAL, does not fuse packet captures with sensor streams, and does not propose a new graph representation or multimodal detector.

Recent work by Heydari and Nyarko calibrates ICS detectors to false-alarm-event-per-hour budgets with duty-cycle guardrails and evaluates missed incidents and detection delay on SWaT and WADI [12]. We acknowledge this as directly related work and make no novelty claim for alarm-budgeted event-level evaluation. The present experiments are complementary in their datasets and protocols: HAI is used for complete-capture supervised transfer, representation ablation and normal-only process telemetry; BATADAL is used for hourly source-normal point-FPR calibration and its target workload consequences.

Chahine and Noura [10] provide a closely related HAI 21.03 control-loop feature design. Their per-loop template includes tracking error and its first difference, valve mismatch and its first difference, and sensor liveness; their global features include two 60-s Pearson correlations, a pump-power/flow energy-balance deviation and a freeze-count feature. The present 34-dimensional ablation adopts the per-loop concepts and the two shared correlations, but its third cross-loop component is a Pearson inflow/outflow correlation rather than the energy-balance deviation in [10]. It is therefore an adapted feature set, not an exact reproduction of their published vector. Their study evaluates an Isolation Forest/maximum-z-score detector and a semi-supervised temporal cascade, with point-adjusted F1 operating-point selection on HAI 21.03 and HAI 23.05. Our distinct question is whether this adapted feature set adds incremental value inside a supervised five-fold complete-capture LOCO protocol, using Random Forest, Extra Trees and Histogram Gradient Boosting, fixed probability thresholds, unadjusted point F1, event F1, eTaPR and false-alarm burden. The protocols, detectors, label usage and metrics differ; numerical scores from the two studies are therefore not directly comparable. For loops without setpoint or valve-feedback observability in HAI 21.03, the corresponding four per-loop tracking/valve dimensions remain degenerate/zero; we do not reconstruct missing process signals from unrelated telemetry.

## 3. Datasets and label provenance

### 3.1. HAI 21.03

The experiments use the official HAI 21.03 release at upstream Git commit `2a814cebc9a66b06c9e5cd545e2d72e65d383737`. The normal reference file is `train1.csv.gz` (216,001 one-second records). The five labelled target captures are `test1.csv.gz` through `test5.csv.gz`, with 43,201, 118,801, 108,001, 39,601 and 92,401 records, respectively (402,005 records in total). File-level SHA-256 digests are recorded in the experiment manifests. Raw dataset files are downloaded at run time and are not committed to this repository.

HAI 21.03 contains 78 telemetry variables per timestamp, sampled at one-second intervals. The testbed represents a coupled HIL system; its four process groupings do not represent four independent facilities. The publisher provides process-specific labels for P1-P3 and a global `attack` label for the overall testbed. These labels can overlap in time and must not be summed as if they were disjoint physical incidents. The global `attack` target and the process-local P1-P3 targets are reported separately; P4 is an input telemetry grouping, not a fourth process-specific attack label.

The timestamp order is also important. The labelled target captures do not form a uniform forward-time holdout relative to `train1`; test1-test3 are earlier than or partly overlap the source interval, while test4 and test5 are later. Consequently, the five-capture LOCO result is a capture/file holdout within one testbed, not a strict chronological holdout relative to `train1` and not independent-site validation.

### 3.2. BATADAL

The normal source and target files are pinned to public mirror commit `f3cc2dcd519af5015f4e2bf58091bd26cfeddf6f`. The source file `dataset03.csv` contains 8,761 hourly normal records. The target file `test_dataset.csv` contains 2,089 hourly observations over 43 telemetry channels. The official seven attack windows (IDs 8-14) sum to 407 attack-hours. The official dataset page specifies that the test data were released without row-level labels [2].

We reconstruct the hourly binary labels from the published attack timetable after all predictions have been frozen. The workflow checks that each official attack window contains its expected duration and that windows do not overlap. The reconstructed labels are then checked row by row against the pinned public mirror's `ATT_FLAG` column. A mismatch fails the experiment. No time zone is inferred or assigned; matching follows the native dataset timestamps. The raw data and label reconstruction script are not redistributed as a substitute for the original source.

### 3.3. PIADE supplementary dataset

PIADE 1.0 contains 429,394 production-interval records from five industrial packaging machines and is available through Zenodo DOI 10.5281/zenodo.7071747 [11]. The run verifies the published raw-file MD5 and SHA-256 digests. Twenty directed source-to-target device transfers are evaluated using three available channels (`pi`, `po`, `speed`) and five predeclared detector/control methods. The labels describe operating conditions such as downtime and performance loss, not cyberattack ground truth. The Zenodo record's Rights section lists Creative Commons Attribution 4.0 International (CC BY 4.0) for this record (verified against the public record on 26 December 2026). This manuscript does not redistribute raw PIADE files; any later redistribution must comply with the published license and account for any separate third-party or file-specific restrictions. These results are supplementary and are never included in the HAI/BATADAL attack-detection tables.

## 4. Methods

### 4.1. Shared leakage controls

Every experiment records its dataset version, source file hashes, software environment, workflow run identifier, output-file sizes and SHA-256 values. All predictions are frozen before held-out labels are used for scoring. Target labels are not used for preprocessing, feature selection, fitting, threshold calibration, hyperparameter selection or prediction. The always-normal control is included in the normal-only benchmarks; the always-attack control is included in BATADAL to test the behaviour of the official score under a degenerate prediction stream.

No point adjustment is applied. All thresholds in the reported sweeps are fixed before target scoring. Unless stated otherwise, summary values are unweighted arithmetic means across the five HAI target captures, with sample standard deviations shown descriptively. The captures share one testbed and a common dataset release; their standard deviations are not population confidence intervals. The paired analyses use one summary per capture (n=5), not individual time points as independent observations. Exact two-sided Wilcoxon signed-rank p-values and paired t-test intervals are reported as exploratory analyses; p-values are not adjusted for the multiple exploratory comparisons.

### 4.2. HAI supervised leave-one-complete-capture-out

Five outer folds are constructed. In each fold, four complete labelled target captures are used for training and one complete target capture is held out. The normal-only `train1` file is used for schema and numeric-coverage validation, not as labelled attack training data in this supervised task. P1-P3 are evaluated with process-specific labels and process-local telemetry. The publisher-wide `attack` label is evaluated separately using either telemetry restricted to the P4 HIL-simulation process or all available P1-P4 numeric telemetry. P4 identifies an input process grouping here, not a separate attack-label class.

The principal representation uses causal temporal features. For each numeric telemetry signal, the candidate set contains the current level, first and fifth backward differences, trailing 5- and 30-sample means and standard deviations, and deviations from those trailing means. Rolling windows and differencing are reset at timestamp discontinuities; no future samples are used. For the global `attack` target, the all-process causal-temporal input matrix produces 711 candidate features, of which 64 are selected by an ANOVA F-score procedure fitted only on the four outer-training captures. Median imputation and feature selection are likewise fitted within each outer-training fold. A deterministic class-balanced training sampler caps rows at 12,000 per class per training capture; sampling is applied only to the training captures, and the held-out capture is not sampled. The three predeclared classifiers are Random Forest, Extra Trees and Histogram Gradient Boosting.

Probability thresholds 0.25, 0.50, 0.75 and 0.90 are evaluated without selecting them from held-out labels. We report all four threshold operating points. The Extra Trees results are highlighted because they give the strongest mean point-F1 and event-F1 trade-off among the reported global-`attack` temporal operating points, but this is a descriptive selection from the fixed sweep, not an independently validated model-selection rule.

### 4.3. HAI event and point metrics

Point precision, recall, F1 and FPR are computed from the frozen binary predictions. For event evaluation, observations are grouped by sensor and scenario. Consecutive positive predictions in a stream are merged into one predicted episode (the evaluated HAI configuration uses a zero-second merge gap). Ground-truth events are grouped by event identifier, sensor and scenario. A predicted episode can match at most one ground-truth event, and matching requires temporal overlap on the same sensor/scenario stream; the selected match is the overlapping predicted episode whose start is closest to the ground-truth start. Unmatched predicted episodes count as false-alarm events. Detection delay is the elapsed time from the ground-truth event start to the first predicted positive within the matched event. False alarms per process-hour divide unmatched predicted episodes by accumulated normal exposure across the monitored process streams; this is a process-hour exposure unit, not a wall-clock alarm rate.

The official HAI eTaPR implementation is pinned and smoke-tested in CI. We use `theta_p=0.5`, `theta_r=0.1` and `delta=0.0` consistently. Point F1, event F1, eTaPR, detection delay, FPR and false-alarm burden are kept distinct because they answer different questions [3-5].

### 4.4. HAI split-sensitivity diagnostics

Two separate supervised diagnostics are retained to explain split dependence. The random diagnostic applies three fixed stratified 80/20 row-level splits within each of the five target captures and evaluates the global `attack` label using Random Forest and Decision Tree. Since test rows are interleaved in time, no event metrics are reported. This protocol measures within-capture interpolation and can place neighbouring observations or parts of the same event in both partitions.

The chronological diagnostic sorts each target capture by time, trains on the first 80% and evaluates on the contiguous final 20%. Imputation, constant-feature filtering and ANOVA selection are fitted only on the prefix. It evaluates level-only and causal temporal representations with three classifiers and fixed thresholds 0.25, 0.50 and 0.75. The final 20% of test1 contains no attack event; test4 contains an event already active at the split boundary and is therefore flagged as left-censored. This is future-segment performance within a known capture, not full-capture transfer.

### 4.5. HAI normal-only multivariate ablation

This experiment uses the normal-only `train1` source. The first chronological 80% is used to fit preprocessing and models; the final 20% is used only for threshold calibration. Candidate process-prefixed numeric tags are chosen in original source column order, before target labels are accessed, and must have complete finite coverage in the source and all five targets. Requested feature dimensions are K=2, 4 and 8; P3 is capped at seven because only seven eligible features satisfy the common-coverage condition.

The three methods are Isolation Forest, Ledoit-Wolf shrinkage-covariance Mahalanobis distance and PCA reconstruction error (PCA retains 95% of source-fit variance). Two nominal source-normal calibration targets (0.5% and 1%) are used to set score thresholds; those thresholds are frozen on test1-test5. P1-P4 process streams are evaluated separately. An always-normal negative control must produce no alerts. Target labels are used only after prediction for point and event scoring.

### 4.6. BATADAL normal-only calibration benchmark

The BATADAL source is split chronologically: the first 80% (7,008 rows) for model fitting and source preprocessing, and the final 20% (1,753 rows) for normal-only threshold calibration. Median imputation and standardization are fitted on the source fitting partition. The three methods are Isolation Forest, Ledoit-Wolf Mahalanobis distance and PCA reconstruction error, each using all 43 telemetry channels. Five nominal source-normal FPR budgets are evaluated: 0.25%, 0.5%, 1%, 2% and 5%. The selected thresholds are applied unchanged to the 2,089-hour target series.

After predictions are frozen, target labels are reconstructed from the official seven-event timetable and checked against the pinned mirror's `ATT_FLAG`. Point metrics, event metrics, eTaPR, false-positive observations per 1,000 normal hours, false-alarm episodes and attack-wise detection delay are reported. The official BATADAL score is also reported as a historical benchmark measure, but not used alone to rank practical alarm behaviour. The source experiment includes always-normal and always-attack controls. BATADAL eventization is hourly: contiguous positive hours form one predicted interval, without dilation or cooldown; the exact event-matching implementation and official score calculation are retained in the reproducibility scripts.

### 4.7. Adapted PID/control-loop feature ablation

This experiment evaluates a 34-dimensional HAI 21.03 control-loop feature set whose per-loop design is closely related to the published PID features in Chahine and Noura [10]. It is not an exact reproduction of their full 34-feature vector. Both designs include six loop families with five per-loop features: tracking error, its first difference, valve-command/feedback mismatch, its first difference and 15-s sensor liveness. Both also use two 60-s Pearson correlations (P1 pressure-flow and P1 pressure-level) and one global freeze-count feature. The third cross-loop feature differs: [10] uses an energy-balance deviation comparing pump power with measured flow, whereas this experiment uses a 60-s Pearson correlation between inflow and outflow. Thus, our feature set adapts the published per-loop feature concepts but modifies one cross-loop component; it should not be described as the same published vector. The 34 dimensions include degenerate entries where HAI 21.03 does not expose the corresponding setpoint or valve-feedback signal (notably P2-SC and P3-LC); these values are not inferred from unrelated signals. The present study compares `physics_only`, `global_temporal_only` and `global_temporal_plus_physics` under the same five-fold supervised complete-capture LOCO design, the same three model families and fixed thresholds 0.25, 0.50, 0.75 and 0.90. Imputation and ANOVA selection use only the four outer-training captures. The contribution is the controlled LOCO comparison and its statistical interpretation, not a new core PID feature design.

### 4.8. Statistical analysis

For the matched global-context HAI ablation, per-capture differences are computed between `global_temporal` and `global_level` for the same classifier and threshold. Paired t-test confidence intervals and p-values are accompanied by exact two-sided Wilcoxon signed-rank p-values. The PID increment is tested by paired differences between `global_temporal_plus_physics` and `global_temporal_only`. Each analysis has only five capture-level pairs, and the capture observations are not independent sites. Consequently, the tests are exploratory, underpowered for modest effects and not used as population-level evidence. No confirmatory hypothesis testing or multiple-comparison-adjusted claim is made.

## 5. Results

### 5.1. HAI supervised LOCO: threshold operating points

Table 1 reports Extra Trees results for the publisher-wide `attack` label using all-process causal-temporal input features. All point and event metrics are unweighted means across five held-out captures. The sample standard deviations apply to the point-F1 and event-F1 columns only; the remaining entries are descriptive means.

**Table 1. HAI 21.03 global `attack`-label Extra Trees performance under five-fold LOCO.**

| Probability threshold | Precision | Recall | Point F1 (SD) | Event F1 (SD) | eTaPR F1 | FPR | False alarms / process-hour | Mean detection delay (s) | Detected / total events |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.25 | 0.2863 | 0.9051 | 0.4108 (0.1630) | 0.0808 (0.0558) | 0.2326 | 0.0850 | 18.330 | 7.70 | 50 / 50 |
| 0.50 | 0.5326 | 0.8395 | 0.6425 (0.0704) | 0.3204 (0.2008) | 0.5081 | 0.0177 | 3.569 | 10.41 | 48 / 50 |
| 0.75 | 0.7006 | 0.7489 | **0.7166 (0.0996)** | 0.4959 (0.1765) | 0.6716 | 0.0070 | 1.003 | 15.45 | 45 / 50 |
| 0.90 | **0.8025** | 0.5886 | 0.6734 (0.1185) | **0.5149 (0.0658)** | **0.6990** | **0.0032** | **0.794** | 25.24 | 44 / 50 |

The threshold changes the ranking depending on the objective. Threshold 0.75 produces the highest mean point F1 and recall among the four operating points, but also more false alarms than threshold 0.90. Threshold 0.90 has higher event F1 and eTaPR, fewer false alarms and lower point FPR, but it detects one fewer ground-truth event and has a lower point recall. Its mean detection delay is also larger. Thus, the 0.75 and 0.90 thresholds represent different operating points rather than a single universally optimal configuration.

The five folds contain 50 ground-truth events for the publisher-wide `attack` label in total. At threshold 0.75, 45 are matched; at 0.90, 44 are matched. The remaining false-alarm burden is non-trivial even at these thresholds. Table 1 should not be read as a claim of deployment-level alarm suitability: the denominator is the repository's process-hour exposure, and the study does not include an operator workload study or alert triage trial.

![HAI 21.03 threshold operating points for Extra Trees under complete-capture LOCO.](figures/Figure_1_HAI_threshold_operating_points.png)

*Figure 1. Point F1, event F1, eTaPR F1 and target FPR at the four predeclared probability thresholds. The two vertical axes are used because FPR and the three F1-like measures have different scales.*

### 5.2. Model-family comparison at the same representation

At the fixed threshold 0.75, the all-process temporal representation for the publisher-wide `attack` target yields point F1 0.7166 for Extra Trees, 0.6374 for Histogram Gradient Boosting and 0.6113 for Random Forest. Their corresponding event F1 values are 0.4959, 0.2829 and 0.3390, respectively. Extra Trees also has the highest eTaPR F1 (0.6716) and the lowest average false-alarm burden among the three models at this threshold (1.003 versus 7.848 and 7.017 false alarms per process-hour). This is a descriptive comparison over the fixed five-fold sweep; it is not an independent external validation of model selection.

### 5.3. Global telemetry and causal temporal features

Table 2 compares four Extra Trees feature variants at threshold 0.75 under the same five outer capture folds. This matched comparison separates telemetry scope (P4-only input versus all P1-P4 input) and temporal representation (levels versus causal temporal features) for prediction of the same publisher-wide `attack` label.

**Table 2. Matched global-attack feature ablation at fixed threshold 0.75.**

| Feature variant | Point F1 | Event F1 | eTaPR F1 | FPR | False alarms / process-hour |
|---|---:|---:|---:|---:|---:|
| P4-only input levels | 0.3936 | 0.2276 | 0.4156 | 0.0019 | 1.329 |
| P4-only input temporal | 0.4792 | 0.2453 | 0.4357 | 0.0042 | 1.747 |
| All P1-P4 levels | 0.5306 | 0.4465 | 0.5802 | 0.0022 | 0.694 |
| All P1-P4 temporal | **0.7166** | **0.4959** | **0.6716** | 0.0070 | 1.003 |

The largest observed point-F1 difference is between all-process levels and all-process temporal features: +0.1861 across the five capture means. The paired t-test gives a 95% interval of [0.1341, 0.2380] and p=0.0006, whereas the exact two-sided Wilcoxon p-value is 0.0625. With only five capture-level pairs, the latter cannot reach a two-sided p below 0.05 for five differences all in the same direction. We therefore describe the point-F1 gain as a strong observed effect in this dataset/protocol, not as a robust population-level significance claim. The corresponding event-F1 difference is +0.0494, with a paired t 95% interval [-0.1231, 0.2219], p=0.4711 and exact Wilcoxon p=0.6250. Event-F1 improvement is not established. The FPR also increases by 0.0048 on average. This indicates a point-detection gain accompanied by a false-alarm-rate trade-off rather than a free improvement.

![Matched global and temporal feature ablation on HAI 21.03.](figures/Figure_2_HAI_global_temporal_feature_ablation.png)

*Figure 2. Matched global-attack feature ablation at threshold 0.75, comparing P4-only versus all-process telemetry and level-only versus causal temporal features.*

At threshold 0.90, the temporal/global variant again has higher observed point F1 and eTaPR than the all-process level variant, but the exact signed-rank tests remain limited by n=5. The full paired comparison table, including fold-level differences and both test families, is supplied in the supplementary material.

### 5.4. HAI split sensitivity

The within-capture random diagnostic obtains a Random Forest macro point F1 of 0.9869 (precision 0.9821, recall 0.9917, FPR 0.00045) across five captures and three fixed random splits per capture. Event metrics are omitted because the random test rows are interleaved in time and do not form a contiguous test timeline. This value should not be presented as capture-transfer performance: rows from the same capture and temporally adjacent observations can be represented in both train and test partitions.

The chronological first-80%/last-20% diagnostic, using Extra Trees with global temporal features at threshold 0.50, yields a five-suffix macro point F1 of 0.4642, event F1 of 0.3873 and eTaPR F1 of 0.6672. The final test1 suffix contains no attack, so eTaPR is averaged over the four attack-positive suffixes only. The test4 suffix begins with an attack already active at the training/test boundary and is flagged as left-censored. This is a future-segment test within a known capture.

The LOCO value in Table 1 answers a different question: the model is trained on four complete labelled captures and tested on the fifth. The random, chronological and LOCO results are not directly comparable because their training/test populations, model variants and scoring units differ. Their purpose is to demonstrate that a reported F1 is inseparable from the split protocol.

![HAI 21.03 performance under within-capture random, chronological and full-capture holdout protocols.](figures/Figure_3_HAI_split_protocol_sensitivity.png)

*Figure 3. Split-protocol sensitivity. The random-split point F1 is an interpolation diagnostic; event metrics are intentionally not reported for its interleaved test rows. Models and training/test populations differ across protocols, so the bars are not a controlled head-to-head model comparison.*

### 5.5. HAI normal-only multivariate calibration

The strongest mean point-F1 configuration in the HAI normal-only feature ablation is Ledoit-Wolf Mahalanobis with K=4 and a nominal 0.5% source-normal calibration budget. Its mean point F1 is 0.1335 (sample SD 0.0378), precision 0.1757, recall 0.1096 and target FPR 0.0059. Event F1 is 0.0287 and eTaPR macro F1 is 0.0600, while false alarms average 13.09 per process-hour. PCA with K=4 at the same calibration budget has lower point F1 (0.0859) but higher event F1 (0.0412) and eTaPR (0.0923), with a lower false-alarm burden (7.24 per process-hour). Increasing feature dimension from K=4 to K=8 does not improve the Mahalanobis point F1. These results indicate weak normal-only separation in this protocol and another example of a point/event ranking difference.

The five HAI test captures share a single normal-only source reference and one HIL testbed. In addition, test1-test3 are not uniformly later than `train1`. Thus, this benchmark is a normal-only source-to-capture comparison within a dataset release, not independent-site or strict chronological generalization.

### 5.6. BATADAL calibration transfer and event reliability

Table 3 reports all five PCA source-normal operating points. All five configurations detect the seven official attack windows, but point precision/recall, event F1 and alarm burden change substantially as the threshold budget changes.

**Table 3. BATADAL PCA reconstruction under five source-normal calibration budgets.**

| Nominal source FPR | Precision | Recall | Point F1 | Target FPR | Event F1 | eTaPR F1 | Attacks detected | False-alarm episodes | Mean delay (h) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.25% | **0.8676** | 0.2899 | 0.4346 | **0.0107** | **0.3182** | 0.6547 | 7/7 | 30 | 4.71 |
| 0.5% | 0.8148 | 0.3243 | 0.4640 | 0.0178 | 0.2295 | **0.7133** | 7/7 | 47 | 2.00 |
| 1% | 0.7273 | 0.3538 | 0.4760 | 0.0321 | 0.1750 | 0.6699 | 7/7 | 66 | 2.00 |
| 2% | 0.6844 | 0.4103 | 0.5131 | 0.0458 | 0.1400 | 0.6617 | 7/7 | 86 | 2.00 |
| 5% | 0.5783 | **0.4988** | **0.5356** | 0.0880 | 0.1148 | 0.6074 | 7/7 | 108 | 1.57 |

The 0.25% PCA point is the most conservative operating point in this sweep: it has the highest precision and event F1 and the lowest target FPR and false-alarm count, but its mean time-to-detection is the largest. Raising the nominal source budget increases recall and point F1 and reduces delay, while target FPR and false-alarm episodes increase and event F1 decreases. The 0.5% point has the highest eTaPR F1, but it also produces 47 false-alarm episodes. No single point dominates all measures.

Mahalanobis at the 0.25% source-normal budget attains a high official BATADAL aggregate score of 0.862, but its target FPR is 0.2967 and it generates 176 false-alarm episodes. The always-attack control receives an official score of 0.75 despite predicting every target hour as anomalous (FPR=1, 1,682 false-positive normal hours and eTaPR F1=0). Under the repository's one-to-one event matcher, the continuous all-period alarm interval can match one of the seven event windows, yielding event recall 1/7 and event F1 0.25 while six events are missed and no separate false-alarm episode is counted. This is a concrete metric pathology: point FPR, false-positive-hour burden and eTaPR are necessary alongside event-episode and official scores. The always-attack model is a scoring control, not a candidate detector.

![BATADAL PCA operating points across five normal-only calibration budgets.](figures/Figure_4_BATADAL_PCA_calibration_tradeoff.png)

*Figure 4. BATADAL PCA calibration trade-off. Increasing the source-normal budget raises point F1 and recall, while event F1 and target FPR move in different directions. The dashed series uses the secondary FPR axis.*

### 5.7. Supervised LOCO ablation of an adapted PID/control-loop feature set

Using the adapted 34-dimensional control-loop feature set described in Section 4.7, at threshold 0.75, Extra Trees with physics-only features yields point F1 0.5232, event F1 0.3362 and eTaPR F1 0.5568. The global temporal-only variant yields point F1 0.6417, event F1 0.4986 and eTaPR F1 0.7139. The combined temporal-plus-physics variant yields point F1 0.6189, event F1 0.5034 and eTaPR F1 0.7192. The combined representation slightly raises event F1 and eTaPR descriptively, but reduces point F1 relative to temporal-only. Paired differences across five folds do not support an incremental gain: at threshold 0.75 the combined-minus-temporal-only differences are -0.0227 for point F1 (paired t p=0.516; exact Wilcoxon p=1.000), +0.0049 for event F1 (p=0.931; Wilcoxon p=0.8125) and +0.0053 for eTaPR (p=0.717; Wilcoxon p=0.8125). At threshold 0.90, event-F1 and eTaPR differences remain non-significant. The PID features should therefore be described as exploratory, not as a confirmed performance improvement.

The per-loop feature concepts in the 34-dimensional construction follow [10], but the complete vector is adapted rather than identical: the third cross-loop feature is an inflow/outflow correlation rather than the energy-balance deviation in [10]. Some HAI control-loop signals are unavailable for the P2-SC and P3-LC templates. The corresponding four per-loop tracking/valve dimensions are kept at the published degenerate/zero setting; no setpoints, valve commands or feedback values are synthesized. This limitation narrows the interpretation of the combined feature ablation: it tests the incremental utility of this adapted feature vector in HAI 21.03, not a complete PID feature set across every process loop.

![Adapted PID/control-loop feature ablation under five-fold HAI LOCO.](figures/Figure_5_HAI_PID_feature_ablation.png)

*Figure 5. Extra Trees results for physics-only, global-temporal-only and combined global-temporal-plus-physics feature sets at threshold 0.75. Error bars show sample standard deviations across five held-out captures; no significant incremental PID-feature gain was established.*

### 5.8. Supplementary PIADE operational-integrity experiment

The PIADE experiment evaluates five operating-state methods over 20 directed transfers among five packaging machines and three numeric channels. For the CUSUM-only method, the mean point F1 is 0.6570 and recall is 0.9904, but the mean FPR is 0.9902 and event F1 is 0.000071. This result is an operational-integrity illustration of why point recall/F1 alone can mislead. Since PIADE labels describe downtime/performance-loss, it is not evidence of cyberattack detection and is not included in the primary HAI/BATADAL comparisons.

## 6. Discussion

### 6.1. Split protocol is part of the scientific claim

The difference between a within-capture random split and a full-capture holdout is not a minor implementation detail. The random diagnostic answers whether a model can interpolate among rows drawn from the same capture. It can benefit from temporal autocorrelation, repeated operating conditions and observations associated with the same incident appearing in both partitions. The chronological split answers whether a model trained on the earlier portion of a known capture can detect anomalies in its later portion. LOCO asks whether a model trained on four labelled captures can transfer to a fifth complete capture from the same testbed. These estimates should be labelled explicitly in the title, abstract, tables and discussion.

The results are consistent with previous benchmark research that emphasizes unseen-series and future-segment evaluation [6,8]. They do not prove that the LOCO score will transfer to a new plant. All HAI target captures originate from the same HIL-based testbed and a common dataset release. The appropriate claim is within-testbed capture transfer.

### 6.2. Point and event metrics answer different questions

The threshold sweep demonstrates that an operating point with better point recall can generate more alert episodes and a lower event F1. At threshold 0.75, Extra Trees has the highest point F1 and detects 45 of 50 HAI global-attack events, but produces 114 false-alarm episodes. At threshold 0.90, it detects 44 events and has lower recall, yet event F1 and eTaPR are higher and the false-alarm count is lower. The mean detection delay increases. The preferred threshold therefore depends on the relative cost of missed attacks, false alerts and delayed detection; no deployment cost function or operator preference was measured in this study.

The BATADAL controls provide a second, independent example. The official score can assign a high value to a model that raises an alarm at every hour. A continuous predicted interval can also be matched to one true event under one-to-one event counting, even while the alarm covers every normal hour. Event precision/recall and eTaPR must therefore be interpreted with the underlying alarm intervals and point-level false-positive hours. This observation is consistent with the broader metric-evaluation literature [3-5,7,12,16].

### 6.3. Global and temporal context

The matched HAI ablation shows that prediction of the global `attack` label benefits substantially in point F1 when the model uses coupled P1-P4 telemetry rather than P4-only input levels. Causal temporal features further improve the point-level result in the matched Extra Trees sweep. However, the small number of held-out captures produces fragile inference: the exact signed-rank test does not reach 0.05, and event-F1 improvement is not established. The practical conclusion is that global temporal context is a promising representation for this testbed and validation protocol, but its performance and alarm trade-offs require independent replication.

### 6.4. Normal-only thresholds do not transport automatically

Both normal-only benchmarks calibrate thresholds on a held-out source-normal segment and then freeze them. In HAI, even the best source-normal multivariate result has low point and event F1. On BATADAL, the calibration budget controls source-normal exceedances but does not map linearly to target FPR, event workload or event F1. Increasing the PCA source budget improves point recall and F1 but increases the target FPR and false-alarm episodes. These findings do not establish a universal calibration-transfer law; the two datasets have different physical processes, sample rates and label construction. Instead, they show that nominal source FPR should be reported as a calibration policy, not interpreted as a guarantee about target workload.

### 6.5. Adapted control-loop features require an observability audit

The per-loop feature concepts used here follow the previously published HAI 21.03 design [10], but our 34-dimensional vector is not identical to theirs because the third cross-loop component is a Pearson inflow/outflow correlation rather than their pump-power/flow energy-balance deviation. The present paper contributes a supervised LOCO comparison of this adapted vector, not a new underlying PID-feature concept. Under this protocol, the feature set did not establish incremental benefit beyond the global temporal feature baseline. This is not a negative result about all physics-informed detection. It is specific to the signal subset observable in HAI 21.03, the five capture folds and the tested classifier family. Some loops lack complete setpoint and valve telemetry. Future work should evaluate control-loop features on datasets where the relevant controller signals are complete and independently validated by process engineers, and should separate feature availability from model selection.

### 6.6. Positioning relative to recent alarm-budget and physics-informed studies

The 2026 alarm-budgeted SWaT/WADI study establishes that detector performance should be evaluated under explicit alarm event budgets and duty-cycle constraints [12]. The present study does not claim novelty for that general idea. It supplies complementary empirical evidence on HAI complete-capture supervised transfer and hourly BATADAL normal-only calibration. Because BATADAL is sampled hourly and SWaT/WADI operate at much higher rates, the numerical eventization parameters and alarm budgets are not transferable without a separate temporal-resolution analysis.

The 2026 PID-feature study [10] motivates control-theoretic per-loop feature construction. Our HAI experiment adopts its core tracking-error, mismatch and liveness concepts, but uses a modified cross-loop feature set and tests it in supervised complete-capture LOCO with fixed thresholds and unadjusted event-aware scores. The absent controller inputs are handled as degenerate features rather than fabricated. Since the incremental gain is inconclusive, we frame this as an exploratory adapted-feature ablation, not a new feature method or a reproduction of the published model/results.

## 7. Threats to validity

**External validity.** HAI provides five labelled captures from a single HIL-based testbed, not five plants. BATADAL is a simulated C-Town network. PIADE provides real industrial packaging-machine intervals but labels operating-state impairment rather than cyberattack. None establishes generalization to independent operational plants.

**Construct validity.** Point F1, event F1, eTaPR and official BATADAL score measure different properties. The one-to-one episode matcher and the official score can underrepresent continuous alarm burden, as the always-attack control demonstrates. False-positive observations and alarm episode counts are therefore reported separately. Event definitions, sampling units and time bases are documented.

**Internal validity and leakage.** Imputation, scaling, feature selection, model fitting and threshold selection are confined to source/outer-training data. Target predictions are frozen before labels are used for scoring. However, the supervised HAI LOCO task trains on labels from four other captures in the same dataset release; it is not a normal-only or zero-day setting. The random split diagnostic is intentionally not treated as a generalization test.

**Statistical validity.** HAI summary means and sample standard deviations are computed across five captures that share a testbed and training context. They are descriptive and not population confidence intervals. The paired tests have only five pairs; exact Wilcoxon results demonstrate the limits of inferential claims at this sample size. The reported tests are exploratory and no multiple-comparison correction is applied.

**Dataset and label validity.** BATADAL point labels are reconstructed from official time windows because the competition test release did not include native row-wise labels. A pinned mirror's `ATT_FLAG` is used as a row-wise integrity check after prediction. This provides a reproducibility check but does not create independent ground truth. HAI process-specific labels may overlap the global label. PIADE operating-state labels do not imply adversarial activity.

**Implementation validity.** Workflows validate source pins, SHA-256 output manifests, fold coverage and held-out label-isolation flags. The CI runs establish software reproducibility for those commits and environments, not proof of correct sensor semantics or field performance. End-to-end edge latency, load, failover, hardware-in-the-loop revalidation, operator alert burden and production cybersecurity controls were not measured in this paper.

## 8. Reproducibility and data availability

The complete, versioned submission package is stored under `docs/research/PAPER_SUBMISSION_V1.0/`. It contains the manuscript and supplementary information in DOCX/PDF and Markdown, five PNG/SVG figure pairs, derived CSV tables, original experiment result artifacts, manifests, the reproduction and build scripts, the bibliography, the author checklist and quality-assurance reports. The experiment source, result tables, artifact manifests and build scripts are also retained in the repository under `experiments/` and `docs/research/`. The public HAI 21.03 files are pinned to upstream commit `2a814cebc9a66b06c9e5cd545e2d72e65d383737`; BATADAL source files are pinned to mirror commit `f3cc2dcd519af5015f4e2bf58091bd26cfeddf6f`; PIADE is identified by Zenodo DOI 10.5281/zenodo.7071747. Source datasets are not duplicated in the repository; the scripts download the pinned inputs and verify byte sizes, Git blob identifiers and SHA-256 digests before execution. Result artifacts preserve workflow run IDs and file hashes.

The reported GitHub Actions experiment runs are: HAI LOCO temporal-context run 51915630566; PID-inspired LOCO run 51915415790; chronological HAI diagnostic run 51913664064; random-split diagnostic run 51910127796; HAI normal-only ablation run 51843837035; supervised HAI LOCO run 51846644495; BATADAL benchmark run 51849763923; and supplementary PIADE benchmark run 51817697066. Main-branch CI at commit `b0f8238292506c4ac5ec42af1d46702c8c0fc25c7ca08eec4130a5374e22be23` completed the Python, API, PostgreSQL, Redis, TimescaleDB and MQTT jobs, four Windows/Ubuntu clean-OS acceptance jobs and the Gitleaks scan. These are repository-level software checks, not experiment-specific external validation.

The HAI repository's README licence section states CC BY-SA 4.0, but its embedded Dataset Metadata block lists CC BY 4.0 [14]; this discrepancy should be resolved with the maintainers before any redistribution. The PIADE Zenodo record's Rights section lists CC BY 4.0 [11]. Attribute the dataset and check for any separate third-party or file-specific restrictions before redistribution. This repository does not rehost raw PIADE files. The BATADAL official page publishes the competition files and states CC BY 4.0 site terms, but dataset-specific file terms should be checked before redistribution [15]. This repository does not rehost any raw dataset files.

## 9. Conclusions

This reproducible study shows that reported industrial telemetry anomaly-detection performance depends strongly on the validation split, feature context, threshold policy and scoring metric. On HAI 21.03, an Extra Trees model with global causal temporal features reaches mean point F1 0.7166 and event F1 0.4959 at threshold 0.75 under five-fold complete-capture LOCO, while threshold 0.90 trades lower recall for a lower false-alarm rate and higher event-aware scores. The matched ablation supports an observed point-wise gain from coupled global temporal context, but the small capture count and exact nonparametric test do not establish broad inferential generalization. The adapted PID/control-loop feature increment does not yield a statistically supported gain in this experiment.

Normal-only results reveal a separate challenge. HAI multivariate novelty detection has low event-level performance under source-normal calibration, and BATADAL thresholds that satisfy a source-normal budget do not fix target alarm workload. The always-attack control demonstrates that official aggregate metrics can reward a pathological alert stream. Point-wise, event-wise, delay and false-alarm-hour measures should therefore be reported together.

The principal contribution is a documented evaluation protocol and a set of reproducible empirical observations, not a new detector. Independent physical-site validation, more diverse attack scenarios, repeated independent datasets, operator-centred alarm utility and measured edge inference performance remain necessary before operational generalization or deployment claims can be made.

## Declarations

**Author contributions (CRediT):** [Hamid Yarali and Hamed Yarali must jointly confirm each author's substantive contributions and allocate only the CRediT roles actually performed; no role allocation is inferred in this draft.]  
**Funding:** [Both authors must confirm funding status; list funders and grant numbers if applicable, or state that no external funding was received only after confirmation.]  
**Institutional review:** Not applicable to this study of existing public benchmark datasets; confirm the target journal's required wording.  
**Data availability:** Public source datasets and pinned experiment outputs are identified in Section 8; raw datasets are not rehosted.  
**Code availability:** Experiment scripts, result tables, manifests, figures and paper-generation sources are included in the repository branch accompanying this manuscript.  
**Competing interests:** [Each author must disclose relevant interests; state that none exist only after confirmation by both authors.]  
**Acknowledgements:** [Both authors must approve acknowledgements; include only contributors who consent, or state none after confirmation.]  
**Author approval:** Both authors must review and approve the exact final version before submission.  
**AI-assisted tools disclosure:** Check the selected journal's current policy and accurately disclose any applicable use of AI-assisted tools in writing, analysis, coding or figure preparation.

<!-- PAGEBREAK -->

## References

[1] H.-K. Shin, W. Lee, J.-H. Yun, and B.-G. Min, “Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed,” in *Proceedings of the Cyber Security Experimentation and Test Workshop (CSET ’21)*, 2021, pp. 36-40. doi: 10.1145/3474718.3474719.

[2] R. Taormina et al., “Battle of the Attack Detection Algorithms: Disclosing Cyber Attacks on Water Distribution Networks,” *Journal of Water Resources Planning and Management*, vol. 144, no. 8, art. 04018048, 2018. doi: 10.1061/(ASCE)WR.1943-5452.0000969.

[3] N. Tatbul, T. J. Lee, S. Zdonik, M. Alam, and J. Gottschlich, “Precision and Recall for Time Series,” in *Advances in Neural Information Processing Systems 31*, 2018, pp. 1920-1930.

[4] W.-S. Hwang, J.-H. Yun, J. Kim, and B.-G. Min, “Do You Know Existing Accuracy Metrics Overrate Time-Series Anomaly Detections?,” in *Proceedings of the 37th ACM/SIGAPP Symposium on Applied Computing*, 2022, pp. 403-412. doi: 10.1145/3477314.3507024.

[5] S. Kim, K. Choi, H.-S. Choi, B. Lee, and S. Yoon, “Towards a Rigorous Evaluation of Time-Series Anomaly Detection,” in *Proceedings of the AAAI Conference on Artificial Intelligence*, vol. 36, no. 7, 2022, pp. 7194-7201. doi: 10.1609/aaai.v36i7.20680.

[6] B. Kim, M. A. Alawami, E. Kim, S. Oh, J. Park, and H. Kim, “A Comparative Study of Time Series Anomaly Detection Models for Industrial Control Systems,” *Sensors*, vol. 23, no. 3, art. 1310, 2023. doi: 10.3390/s23031310.

[7] S. Sørbø and M. Ruocco, “Navigating the Metric Maze: A Taxonomy of Evaluation Metrics for Anomaly Detection in Time Series,” *Data Mining and Knowledge Discovery*, vol. 38, no. 3, pp. 1027-1068, 2024. doi: 10.1007/s10618-023-00988-8.

[8] H. Si et al., “TimeSeriesBench: An Industrial-Grade Benchmark for Time Series Anomaly Detection Models,” in *Proceedings of the 2024 IEEE 35th International Symposium on Software Reliability Engineering*, 2024, pp. 61-72. doi: 10.1109/ISSRE62328.2024.00017.

[9] G. B. Gaggero, A. Armellin, G. Portomauro, and M. Marchese, “Industrial Control System-Anomaly Detection Dataset (ICS-ADD) for Cyber-Physical Security Monitoring in Smart Industry Environments,” *IEEE Access*, vol. 12, pp. 64140-64149, 2024. doi: 10.1109/ACCESS.2024.3395991.

[10] K. Chahine and H. N. Noura, “Features over Architecture: Physics-Informed Anomaly Detection in Industrial Control Systems,” *Future Internet*, vol. 18, no. 6, art. 308, 2026. doi: 10.3390/fi18060308.

[11] D. Tosato, E. Convento, C. Masiero, G. A. Susto, and A. Beghi, “Packaging Industry Anomaly DEtection (PIADE) Dataset,” Zenodo, version 1.0.0, 2022. doi: 10.5281/zenodo.7071747.

[12] V. Heydari and K. Nyarko, “Alarm-Budgeted Event-Level Evaluation of ICS Anomaly Detection: Lessons from SWaT and WADI,” *IEEE Access*, vol. 14, pp. 17585-17609, 2026. doi: 10.1109/ACCESS.2026.3659034.

[13] D. Zhan, W. Zhang, L. Ye, X. Yu, H. Zhang, and Z. He, “Anomaly Detection in Industrial Control Systems Based on Cross-Domain Representation Learning,” *IEEE Transactions on Dependable and Secure Computing*, vol. 22, no. 3, pp. 2505-2518, 2025. doi: 10.1109/TDSC.2024.3520155.

[14] HAI Dataset Maintainers, “HAI Security Datasets: HAI 21.03, HAICon 2020 and HAICon 2021,” GitHub repository. Available: https://github.com/icsdataset/hai. Accessed: 26 Dec. 2026.

[15] BATADAL Organizing Committee, “BATADAL: Datasets,” official competition website. Available: https://www.batadal.net/data.html. Accessed: 26 Dec. 2026.

[16] K. Yang, J. Liu, Y. Song, S. Yang, and Y. Zhou, “A Problem-Oriented Taxonomy of Evaluation Metrics for Time Series Anomaly Detection,” *Neurocomputing*, vol. 701, art. 134547, 2026. doi: 10.1016/j.neucom.2026.134547.
