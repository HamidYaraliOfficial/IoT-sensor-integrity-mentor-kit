# HAI 21.03 — Supervised Leave-One-Capture-Out Evaluation

**Status:** the five-fold experiment completed successfully in Actions run [#51844702151](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51844702151), with all five folds, 50 capture/method rows, 200 process rows, held-out-label flags and artifact SHA-256 checks validated. A subsequent audit found that the P3 process-row feature-dimension metadata was reporting the final process's eight-feature count instead of P3's actual seven selected tags. Model predictions and reported metrics are unaffected; the runner and a regression test have been corrected, and a final artifact rerun is in progress. Use the corrected rerun's artifact as the manuscript supplement.

## Measured cross-capture results (initial successful run; numerical metrics unchanged by the metadata correction)

All values below are unweighted descriptive means across five held-out captures; ± values are sample standard deviations, **not confidence intervals**.

| Method / fixed threshold | Precision | Recall | Point F1 | FPR | Event precision | Event recall | Event F1 | eTaPR F1 | False alarms / process-hour |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression 0.25 | 0.0158 | 0.9846 | 0.0310 ± 0.0112 | 0.7362 | 0.0467 | 0.2983 | 0.0776 | 0.0559 | 3.78 |
| Logistic Regression 0.50 | 0.0236 | 0.6138 | 0.0454 ± 0.0116 | 0.2988 | 0.0037 | 0.6881 | 0.0073 | 0.1375 | 87.66 |
| Logistic Regression 0.75 | 0.1871 | 0.1023 | 0.1263 ± 0.0479 | 0.0057 | 0.0786 | 0.1268 | 0.0861 | 0.1947 | 1.41 |
| Random Forest 0.25 | 0.0300 | 0.4642 | 0.0560 ± 0.0140 | 0.1770 | 0.0040 | 0.6670 | 0.0079 | 0.1629 | 75.55 |
| Random Forest 0.50 | 0.0899 | 0.1479 | 0.1108 ± 0.0255 | 0.0174 | 0.0090 | 0.5192 | 0.0177 | 0.2559 | 21.23 |
| Random Forest 0.75 | **0.7160** | 0.0796 | **0.1426 ± 0.0428** | **0.0003** | **0.2232** | 0.3138 | **0.2562** | **0.2728** | **0.39** |
| HistGradientBoosting 0.25 | 0.0236 | 0.6520 | 0.0452 ± 0.0146 | 0.3295 | 0.0032 | 0.6813 | 0.0063 | 0.1605 | 92.03 |
| HistGradientBoosting 0.50 | 0.0339 | 0.3952 | 0.0621 ± 0.0121 | 0.1356 | 0.0033 | 0.6362 | 0.0065 | 0.1780 | 76.87 |
| HistGradientBoosting 0.75 | 0.2084 | 0.1185 | 0.1378 ± 0.0245 | 0.0082 | 0.0274 | 0.3741 | 0.0496 | 0.2229 | 10.65 |

The best current point/event trade-off is Random Forest at the predeclared 0.75 probability threshold: point precision 0.716, point F1 0.143, FPR 0.0003, event precision 0.223, event recall 0.314, event F1 0.256 and 0.39 false-alarm events per process-hour. The low false-alarm burden comes at the cost of very low point recall (0.080) and detection of only about 31% of attack events. This is not a high-recall detector.

At lower thresholds the classifiers move toward high point recall but very high false-positive rates and severe event fragmentation. For example, Logistic Regression at 0.25 reaches recall 0.985 but FPR 0.736 and point F1 only 0.031. The continuous-score macro PR-AUC is 0.119 for Logistic Regression, 0.110 for Random Forest and 0.131 for HistGradientBoosting; macro ROC-AUC is 0.726, 0.690 and 0.728 respectively. These values show only moderate ranking quality.

The supervised result is not a direct improvement over the normal-only HAI experiment: it answers a different question by using four labelled captures in each fold. All captures originate from one HIL testbed, so this is within-testbed capture transfer, not external-site generalization. The experiment provides useful evidence about the trade-off under label availability, but does not support a production-readiness claim.

## Research question

Can supervised sensor-integrity classifiers trained on labelled HAI captures transfer to a completely withheld capture from the same HIL-based testbed, and how sensitive are point-level and event-level conclusions to the operating threshold?

This is distinct from the normal-only novelty-detection benchmark. Its supervised models intentionally use publisher labels from four captures during training. It must not be presented as a normal-only or unsupervised detector.

## Data and provenance

- Dataset: HAI (HIL-based Augmented ICS) Security Dataset, version 21.03.
- Official repository: https://github.com/icsdataset/hai
- Pinned source commit: 2a814cebc9a66b06c9e5cd545e2d72e65d383737.
- Normal-only train1.csv.gz is used only to define source-order numeric feature candidates and source numeric coverage.
- Labelled target captures: test1.csv.gz through test5.csv.gz.
- Licence: CC BY-SA 4.0; attribution and ShareAlike obligations apply.
- The CI workflow checks exact upstream file sizes, Git blob SHA-1, GZip integrity, and the pinned eTaPR wheel.

Required dataset citation:

> Shin, H.-K., Lee, W., Yun, J.-H., & Min, B.-G. (2021). Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed. *Cyber Security Experimentation and Test Workshop (CSET '21)*, 36–40. https://doi.org/10.1145/3474718.3474719

## Outer validation protocol

Five-fold leave-one-complete-capture-out evaluation is used:

1. One of test1–test5 is held out in its entirety.
2. The other four labelled captures are used for supervised fitting.
3. The held-out labels are not accessed by feature transformation, model fitting, threshold selection or prediction.
4. Only after all predictions for that held-out capture are frozen are its labels loaded for scoring.
5. The process is repeated until every capture has served once as the outer holdout.

This evaluates transfer between capture files within one HIL-based testbed. It is not independent-site, cross-plant, cross-vendor or field validation. The five folds reuse the same five captures and are not independent experimental replicates.

## Features and preprocessing

For each process P1–P4, the feature budget is up to eight numeric process-prefixed tags selected in original train1 CSV column order. A candidate must have at least 99% finite numeric coverage in normal-only train1. Target labels and target performance are not used in feature selection.

Each stream includes:
- Current sensor values.
- Causal first differences within the same capture.
- Difference reset at detected sampling-gap boundaries.
- Median imputation and missingness indicators fitted only on the four training captures.
- StandardScaler fitted only on the training fold for Logistic Regression.

If a selected feature is absent from a target file, it is represented as missing and imputed from that fold's training data; it is not silently selected or dropped by inspecting the held-out labels.

## Compared methods

- Logistic Regression with class-balanced loss.
- Random Forest with balanced-subsample class weights.
- Histogram Gradient Boosting with balanced class weights.
- Always-normal negative control.

Three fixed probability thresholds are reported for each learned model: 0.25, 0.50 and 0.75. They are predeclared operating points, not thresholds optimized against the held-out capture. The resulting experiment produces 50 capture/method rows and 200 process/capture/method rows.

## Metrics

Point-level precision, recall, F1, accuracy and FPR are reported together with:
- One-to-one event precision, recall and F1.
- Missed and false-alarm event counts.
- Mean detection delay.
- Upstream eTaPR F1.
- False alarms per normal process-hour.
- PR-AUC and ROC-AUC from the continuous predicted probabilities.

Point-level and event-level values must be interpreted together. The global P4 stream uses the publisher's global attack label and can overlap P1/P2/P3 process-specific streams; stream observations are not unique physical incidents.

## Reproducible execution

The dedicated workflow downloads the pinned HAI source and target files, verifies provenance, runs Ruff and focused regression tests, executes all five outer folds, validates label-isolation flags and exact output coverage, verifies all manifest hashes, and uploads the result bundle.

Local command after obtaining the pinned data and eTaPR wheel:

~~~bash
python -m experiments.scripts.run_hai_capture_loco_supervised --source-train-csv-gz data/external/hai-21.03/train1.csv.gz --target-csv-gz data/external/hai-21.03/test1.csv.gz --target-csv-gz data/external/hai-21.03/test2.csv.gz --target-csv-gz data/external/hai-21.03/test3.csv.gz --target-csv-gz data/external/hai-21.03/test4.csv.gz --target-csv-gz data/external/hai-21.03/test5.csv.gz --output-dir artifacts/hai-loco-supervised --feature-budget 8 --thresholds 0.25 0.50 0.75 --rf-trees 120 --hgb-iterations 100
~~~

## Scientific limitations

- All target files originate from one HIL-based testbed and one dataset release.
- The experiment is supervised: labels from the four training captures are available to each fold's models.
- The five outer folds reuse source captures and should not be treated as independent population replicates.
- A fixed probability threshold is not necessarily optimal for an operational alarm budget.
- Publisher labels indicate attack presence; this experiment does not classify attack families.
- Results do not establish production readiness, field deployment effectiveness, DDoS detection or cross-plant generalization.
