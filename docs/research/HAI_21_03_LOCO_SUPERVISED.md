# HAI 21.03 — Supervised Leave-One-Capture-Out Evaluation

**Status:** protocol, runner, regression tests and a checksum-pinned Actions workflow are committed. Empirical results are not considered validated until the workflow completes its final coverage and SHA-256 checks and uploads its result artifact.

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
