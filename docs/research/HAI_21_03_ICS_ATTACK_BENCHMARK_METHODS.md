# HAI 21.03 Labelled ICS Attack Benchmark — Protocol

**Study status:** the benchmark runner and automated workflow are included in this branch. Final empirical values must be taken only from the successful GitHub Actions artifact for the exact commit under review. Do not copy fixture-test values into a manuscript.

## 1. Research question and scope

Can the repository's frozen online statistical detectors, calibrated only on normal HAI 21.03 train1, detect labelled attack activity in the separate test1 capture from the HIL-based Augmented ICS testbed?

This is a **within-testbed temporal/file-split evaluation**. It is not a cross-device, cross-plant, or field-deployment experiment. It complements the PIADE benchmark, which evaluates industrial operational impairment but has no malicious-attack ground truth. The two datasets must be reported separately:

- **HAI 21.03:** publisher-labelled HIL-based ICS attack activity.
- **PIADE 1.0:** operational downtime/performance-loss labels, not cyberattack labels.

## 2. Dataset provenance and license

- Dataset: HAI (HIL-based Augmented ICS) Security Dataset, version 21.03.
- Official repository: https://github.com/icsdataset/hai
- Pinned source commit: 2a814cebc9a66b06c9e5cd545e2d72e65d383737.
- Source capture: hai-21.03/train1.csv.gz, expected Git blob SHA-1 2940eeeb2018c68fc01586da77986a5771b12585, 30,651,421 bytes.
- Target capture: hai-21.03/test1.csv.gz, expected Git blob SHA-1 7dee74e72e440cbf2d18fd61fc8de3a7066dda29, 6,149,549 bytes.
- License stated by the dataset repository: Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0). Attribute the dataset authors and comply with the ShareAlike terms when redistributing adapted material.
- The workflow downloads the two compressed files from raw GitHub URLs pinned to the commit above, checks their exact byte counts and Git blob SHA-1 values, and validates each GZip stream before parsing.
- The dataset itself and the eTaPR wheel are not committed into this repository.

### Required citation

> Shin, H.-K., Lee, W., Yun, J.-H., & Min, B.-G. (2021). Two ICS Security Datasets and Anomaly Detection Contest on the HIL-Based Augmented ICS Testbed. *Cyber Security Experimentation and Test Workshop (CSET '21)*, 36–40. https://doi.org/10.1145/3474718.3474719

## 3. Capture split and label policy

train1 is used as the normal-only calibration capture. The runner stops if the publisher's global attack label contains any positive row in train1; it does not silently filter attack rows and continue.

test1 is the independent labelled evaluation capture. The process-specific labels are resolved case-insensitively:

| Process | Evaluation label |
|---|---|
| P1 — boiler | attack_P1 |
| P2 — turbine | attack_P2 |
| P3 — water treatment | attack_P3 |
| P4 — HIL / coupled system | global attack |

The repository's HAI 21.03 README describes the global attack column and the three process-specific labels. The benchmark uses the process-specific labels for P1/P2/P3 and the global label for P4. It does not claim attack-family classification: the binary labels state whether attack activity is present in a process, not which attack family occurred.

## 4. Sensor/tag selection

To avoid selecting tags based on their observed attack performance, selection is fixed before scoring and before inspecting labels:

1. Group available measurement columns by the published prefixes P1_, P2_, P3_, and P4_.
2. Within each process, retain the first two numeric columns in the original CSV column order.
3. Require 100% finite coverage in the target test1 capture. This is necessary because eTaPR evaluates the complete ordered stream; the benchmark does not silently remove time points.
4. Use only finite, normal-labelled values from the same tag in train1 to calibrate the corresponding test stream.

The default protocol therefore evaluates at most eight scalar tag streams (two per process). The actual selected tag names and counts are emitted in the run summary and report. This is a deliberately bounded, predeclared subset; results must not be described as evaluation over every HAI sensor tag.

## 5. Leakage controls

The benchmark creates three separate structures:

- source reference: sensor ID and numeric values from normal-only train1;
- target measurements: record ID, sensor ID, numeric value, timestamp, and capture-segment ID from test1;
- target truth: record ID, binary process attack label, event ID, and process identity from test1.

The prediction API receives only target measurements. Target labels and event IDs are joined only after the predictions have been generated. The report records target_labels_used_for_fit_or_prediction = false and stores a hash of the prediction stream. The eTaPR replay must reproduce that exact prediction hash before its scores are accepted.

## 6. Event construction

For each process-specific binary label stream, an attack event is a contiguous run of positive rows. A gap larger than twice the median positive timestamp interval starts a new event and a new evaluation segment. The gap threshold is computed from timestamps only, not from attack labels or detector outputs.

The internal event metric uses one-to-one interval matching and reports event precision, event recall, event F1, missed events, false-alarm episodes, and detection delay. This repository-specific event metric is kept separate from eTaPR.

## 7. Compared online detectors

The same fixed set of methods is applied to every selected tag:

| Method | Configuration |
|---|---|
| always_normal | Negative control; all three alarm thresholds disabled at 1e12 |
| robust_zscore_only | Robust Z-score threshold 3.5 |
| ewma_only | EWMA threshold 3.0, alpha 0.2 |
| cusum_only | CUSUM threshold 5.0, drift 0.5 |
| ensemble_2_of_3 | Robust Z-score 3.5, EWMA 3.0, CUSUM 5.0; at least two votes |

Each stream requires at least 30 finite normal calibration observations. The threshold values are fixed before evaluation and are not tuned on test1. The always-normal control must produce zero positive predictions.

## 8. Metrics

**Point / interval level:** TP, TN, FP, FN, accuracy, precision, recall, F1, and false-positive rate.

**Internal event level:** event precision/recall/F1, missed events, false alarm episodes, detection delay, and false alarms per normal sensor-hour.

**Official eTaPR:** the HAI maintainers recommend the enhanced Time-series-aware Precision and Recall (eTaPR) metric for time-series attack evaluation. The benchmark uses the upstream Python implementation, pinned wheel:

- Project: https://github.com/wshw4ng/eTaPR
- Upstream commit: af9e7aed35cfd160cbe0d04c8ec4c102502cb677
- Wheel: eTaPR-22.6.1-py3-none-any.whl
- Git blob SHA-1: bcb2ac6719f4c61a11d241dbca4491978899fc0f
- Fixed parameters: theta_p = 0.5, theta_r = 0.1, delta = 0.0.

eTaPR is computed separately for each selected tag stream. The summary reports the macro mean across selected tags for eTaP, eTaR, and the eTaPR F1 returned by the upstream library. Per-tag eTaP/eTaR/F1 and eTaPR false-alarm counts are saved in hai_etapr_sensor_metrics.csv. Do not substitute the repository's internal event F1 for eTaPR or call the two metrics interchangeable.

## 9. Reproducible execution

The GitHub Actions workflow downloads and verifies the official files and pinned metric wheel, installs the project and OpenCV headless dependency, runs the fixture tests and then executes the full train1 → test1 protocol.

For a local rerun after obtaining the official compressed files and pinned eTaPR wheel:

~~~bash
python -m pip install -e ".[dev,ml]"
python -m pip install opencv-python-headless==4.11.0.86
python -m pip install --no-deps eTaPR-22.6.1-py3-none-any.whl

python experiments/scripts/run_hai_ics_attack_benchmark.py \
  --train-csv-gz data/external/hai-21.03/train1.csv.gz \
  --test-csv-gz data/external/hai-21.03/test1.csv.gz \
  --output-dir artifacts/hai-ics-attack-benchmark \
  --max-tags-per-process 2
~~~

## 10. Output files

- hai_method_summary.csv: five methods with point, internal event, eTaPR, false-alarm, and detection-delay results.
- hai_sensor_metrics.csv: point metrics by selected tag and method.
- hai_etapr_sensor_metrics.csv: eTaP/eTaR/eTaPR F1 and false-alarm counts for each tag and method.
- hai_event_matches.csv: internal one-to-one event matches.
- hai_method_comparison.png: point F1, internal event F1, and FPR by method.
- hai_sensor_heatmap.png: point F1 by method and selected tag.
- hai_benchmark_report.md: publication-oriented report.
- hai_benchmark_summary.json: machine-readable results, dataset metadata, environment, protocol, and limitations.
- hai_benchmark_manifest.json: SHA-256, byte count, source commit, dataset file hashes, and metric-wheel provenance.

## 11. Interpretation limits

- This is one file-level HAI 21.03 split (train1 → test1) from one HIL-based testbed. It is not cross-site or cross-version validation.
- HAI's attacks are scripted HIL-based ICS scenarios; they do not represent every field attack or all physical sensor failure modes.
- Only up to two tags per process are evaluated. The remaining measurement tags are outside this run.
- Process labels indicate attack presence, not attack-family identity; no attack-type classification claim is made.
- The normal-only source capture and labelled target capture share the same HAI testbed. Do not call this cross-device or cross-plant generalization.
- The result is a research benchmark, not a production or hardware-in-the-loop acceptance certification.
