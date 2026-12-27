# Research Manuscript Positioning and Submission Plan

**Evidence baseline:** HAI 21.03 five-capture experiment (Actions run 51826653382; artifact 17865250380) and PIADE 1.0 cross-device experiment (Actions run 51817697066; artifact 17863907316). Both result reports are committed alongside this document.

## 1. Recommended research framing

The two public datasets support a coherent study of how online sensor-integrity detectors behave under distribution shift, but they represent different ground-truth tasks:

- **HAI 21.03:** publisher-labelled attack presence in a HIL-based industrial control testbed.
- **PIADE 1.0:** operational impairment (downtime/performance loss) across industrial packaging machines; not cybersecurity attacks.

They must be analyzed in separate result sections with distinct label definitions and denominators. Do not pool their observations, F1 values, events, or confidence intervals.

A defensible cross-dataset message is that point-level detection scores can conceal poor event localization and alarm utility under capture/device shift. Treat this as an empirical finding from the tested baseline configurations, not as proof that all online detectors fail.

## 2. Suggested manuscript title

**When Point-Level Scores Mislead: Event-Aware Evaluation of Online Sensor-Integrity Detectors under Industrial Distribution Shift**

Alternative, narrower title for a HAI-focused manuscript:

**Event-Aware Multi-Capture Evaluation of Online Anomaly Detection for Industrial Control-System Sensor Integrity**

Alternative, narrower title for a PIADE-focused manuscript:

**Cross-Device Transfer of Online Sensor-Integrity Detectors under Industrial Operational Impairment**

The first title is appropriate only if the final paper keeps HAI and PIADE tasks explicitly separate and explains their complementary role.

## 3. Research questions

- **RQ1 — Capture shift:** How stable are frozen online statistical detector configurations when a normal-only source capture is applied to separate labelled HAI target captures?
- **RQ2 — Device shift:** How do frozen online statistical detectors transfer from healthy production observations on one PIADE machine to operational-impairment observations on another machine?
- **RQ3 — Metric sensitivity:** How different are point-level and event-level conclusions, and what happens to event recall, eTaPR and false-alarm burden when point-level F1 appears high?
- **RQ4 — Calibration trade-off:** Does a threshold calibrated on a normal-only source holdout control false positives on shifted targets, and what sensitivity is sacrificed?

## 4. Contributions currently supported by evidence

1. A reproducible, checksum-pinned evaluation pipeline for two public industrial sensor datasets with different ground-truth semantics.
2. Five independent labelled HAI 21.03 target-capture evaluations using a fixed normal-only train1 reference, with scalar sensor-stream and process-level results kept separate.
3. Complete directed cross-device PIADE 1.0 evaluation over five machines, 20 ordered transfers, three channels and five predeclared detector/control methods.
4. Leakage controls that withhold target labels from fitting, calibration, threshold selection and prediction; plus explicit negative-control checks and artifact manifests.
5. A comparative analysis showing that high point-level recall/F1 can coexist with poor event recall, high FPR or unacceptable false-alarm behavior.

These contributions support an empirical benchmark/evaluation paper. They do **not** yet support a claim of a novel detector or production-grade sensor-integrity solution.

## 5. Results that must be highlighted accurately

### HAI 21.03

- Five target captures contain 402,005 timestamps and 3,216,040 selected sensor-stream observations.
- Only test4 and test5 occur later in timestamp order than train1; test1–test3 precede the source capture. The overall evaluation is a capture/file holdout, not a pure future-time holdout.
- Scalar CUSUM has mean recall 0.8686 but mean FPR 0.7229 and mean event F1 0.0543.
- Process-level CUSUM OR has mean recall 0.9130 but mean FPR 0.7532 and mean event F1 0.0362.
- Isolation Forest thresholds calibrated to nominal 0.5% and 1% FPR on normal-only train1 holdout maintain target mean FPR around 0.44% and 0.92%, respectively, but mean process recall is only 0.51% and 0.98%.
- No tested configuration is production-ready.

Full values and capture-time details are in [HAI_21_03_FIVE_CAPTURE_RESULTS.md](HAI_21_03_FIVE_CAPTURE_RESULTS.md).

### PIADE 1.0

- 429,394 records across five machines; 20 directed transfers; 100 pair/method and 300 channel/pair/method evaluations.
- The positive label is downtime or performance_loss. Do not describe this as attack detection.
- CUSUM mean point F1 is 0.6570, but its mean FPR is 0.9902 and event recall is 0.0000357.
- Robust Z-score and the 2-of-3 ensemble have point F1 around 0.45, but event recall remains below 0.6%.
- EWMA has mean FPR around 2.16%, but mean event recall is still below 0.8%.
- The 20 ordered pairs reuse the same five devices and are not independent experimental replicates; their SDs are descriptive, not confidence intervals.

Full values and label semantics are in [PIADE_V1_PUBLIC_BENCHMARK_RESULTS.md](PIADE_V1_PUBLIC_BENCHMARK_RESULTS.md).

## 6. Recommended paper structure

1. **Introduction:** industrial sensor integrity, distribution shift, why event localization and operational alarm burden matter.
2. **Problem formulation:** define the two tasks separately; formalize normal-only source calibration, target label isolation, point detection and event detection.
3. **Datasets and provenance:** HAI 21.03 and PIADE 1.0; licence, version, hashes, sampling, label meaning, selected signals and target coverage.
4. **Evaluation protocol:** HAI train1→test1..test5; PIADE all 20 directed transfers; fixed detector settings; calibration split; no target-label tuning.
5. **Metrics:** confusion matrix, precision/recall/F1, FPR, event precision/recall/F1, missed events, detection delay, false alarms per unit time and eTaPR where applicable.
6. **Results I — HAI:** capture-level and cross-capture tables; temporal-order audit; scalar vs process-level family distinction.
7. **Results II — PIADE:** all-pairs transfer and channel/device breakdown; point/event discrepancy.
8. **Discussion:** why distribution shift hurts frozen thresholds; operational meaning of long alarm episodes; calibration versus sensitivity.
9. **Threats to validity:** one HAI HIL testbed, five target capture files, selected two tags/process, five PIADE devices in one domain, repeated source/target devices, dependence between transfers, dataset-specific labels.
10. **Conclusion:** summarize baseline limitations; do not claim production readiness or generalization to unseen plants.

## 7. Required figures and tables

- Dataset/task comparison table (HAI attack labels vs PIADE operational labels).
- HAI target capture chronology figure relative to train1.
- HAI point F1 / event F1 / FPR by method, with separate panels for scalar and process evaluation.
- HAI capture-by-method heatmap and per-process table.
- PIADE directed source→target transfer matrix, per-channel metric table and point-vs-event comparison.
- Calibration FPR vs target FPR/recall plot for Isolation Forest.
- Confusion counts and false alarms per sensor-hour or process-hour.

The workflow artifacts already contain core CSVs and figures. For the paper, regenerate publication-quality vector graphics from the CSVs, use consistent axis limits and units, and preserve the original raw CSVs/manifest for auditability.

## 8. Additional experiments required before claiming a new method

The current results establish a baseline failure analysis, not a successful new detection algorithm. To make a stronger algorithmic paper:

- Add at least one method with a justified temporal or cross-sensor model, such as a calibrated multivariate residual detector or a sequence model, and compare it with the frozen baselines.
- Keep all feature selection, normalization, model fitting and threshold selection inside normal-only source training/validation data.
- Do not use any target labels for detector selection or hyperparameter tuning. Report target labels only after predictions are frozen.
- Run a predeclared threshold-sensitivity curve using normal-only validation data; report the resulting target FPR/recall trade-off without selecting the best target-label score.
- Add a public, independently labelled attack dataset from a different testbed or domain before making cross-testbed claims. Verify its licence, label semantics, version and file hashes before using it.
- Add uncertainty analysis at the correct independent unit. The current five HAI files and 20 PIADE ordered pairs are dependent and do not justify naïve independent-sample confidence intervals.
- Audit event matching and long continuous alarm episodes, particularly the PIADE CUSUM behavior, before interpreting alarm precision or event utility.
- If the contribution is a benchmark rather than an algorithm, state that explicitly and frame the paper as a reproducible empirical evaluation.

## 9. Claims to avoid

- Do not state that PIADE evaluates cyberattacks, DDoS, false-data injection or malicious tampering.
- Do not describe the combined HAI train1→test1..test5 study as a forward chronological split.
- Do not add process counts, tag-stream observations and physical incident counts together.
- Do not pool scalar-stream and process-level metrics into one aggregate.
- Do not call capture/pair SD a confidence interval or p-value.
- Do not describe any of the current detector configurations as deployment-ready.
- Do not claim cross-plant generalization, field effectiveness, or full sensor coverage.

## 10. Submission readiness checklist

- [x] Dataset versions, sources, licence declarations and file hashes recorded.
- [x] Five HAI target captures evaluated and artifact manifests validated.
- [x] PIADE all-pairs public dataset experiment completed and artifact manifest validated.
- [x] Target-label leakage and always-normal negative controls tested.
- [x] Point/event metrics and label semantics documented separately.
- [x] README, QA report and progress log link the measured results.
- [ ] Independent algorithmic improvement or an explicitly benchmark-focused novelty statement.
- [ ] Additional independent testbed/dataset for cross-domain generalization.
- [ ] Statistical analysis that respects repeated devices/captures.
- [ ] Publication-quality vector figures and complete manuscript text.
- [ ] Independent scientific review and repository PR approvals.
- [ ] Production/HIL tests, if a deployment claim is intended.

## 11. Dataset citations

**HAI 21.03**

Shin, H.-K., Lee, W., Yun, J.-H., & Min, B.-G. (2021). Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed. *Cyber Security Experimentation and Test Workshop (CSET '21)*, 36–40. https://doi.org/10.1145/3474718.3474719

**PIADE 1.0**

Tosato, D., Convento, E., Masiero, C., Susto, G. A., & Beghi, A. (2022). *Packaging Industry Anomaly DEtection (PIADE) Dataset* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.7071747
