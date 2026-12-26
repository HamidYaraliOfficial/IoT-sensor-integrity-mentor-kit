# HAI 21.03 — Normal-Only Multivariate Calibration Protocol

**Status:** reproducible experiment added to the HAI research workflow. The measured result is the GitHub Actions artifact produced by the calibrated multivariate benchmark job; no target metrics in this protocol are prefilled or inferred.

## 1. Research question

Can a two-feature, process-level unsupervised detector, with its decision threshold calibrated to a fixed false-positive budget using only normal training data, improve the precision–recall and event-detection trade-off over the repository's frozen scalar online baselines on a separate HAI 21.03 labelled test capture?

This is a method comparison on one HIL-based testbed split. It is not cross-site or cross-version validation.

## 2. Dataset and label isolation

- Dataset: HAI 21.03, pinned source commit 2a814cebc9a66b06c9e5cd545e2d72e65d383737.
- Source: train1.csv.gz, which must contain zero global and process-specific attack-positive rows.
- Target: test1.csv.gz, with publisher-provided P1/P2/P3 process labels and the global P4 attack label.
- Two numeric tags per process are selected using CSV column order before the target labels are read.
- Each process is represented by a two-dimensional feature vector at each timestamp.
- The target label columns, attack event IDs, and process event metadata are excluded from model fitting, score generation, threshold calibration, and prediction. They are read only after predictions have been produced for every method.
- P3 has no positive labels in this particular test1 capture. It remains in point/internal-event metrics; its eTaPR score is not applicable and is excluded from the eTaPR macro average.

## 3. Normal-only temporal calibration split

The normal-only train1 capture is sorted by its timestamp. For each process independently:

1. The first 80% of rows are used to fit the model.
2. The final 20% are used as a held-out normal calibration segment.
3. No labels are used to select features, fit the model, or calibrate its threshold.
4. The calibrated threshold is then frozen and applied to the separate test1 capture.

The calibration set is not a second attack-labelled validation set. It is a normal-only threshold-calibration segment. The experiment records both the target false-positive budget and the empirical calibration FPR for each process.

## 4. Multivariate detector

The primary additional model is scikit-learn IsolationForest fitted independently for each process.

| Parameter | Value |
|---|---:|
| Features | 2 numeric tags per process |
| Trees | 200 |
| Maximum samples per tree | 256 |
| Random state | 20261225 |
| Contamination | auto (score threshold is set separately) |
| Fit/calibration split | 80% / 20%, chronological |
| Calibration targets | 0.5% and 1.0% normal FPR |

score_samples returns higher scores for more normal observations. The anomaly threshold is selected from the lower tail of the held-out normal calibration scores using NumPy quantile with method higher. A test observation is flagged when its score is less than or equal to the frozen threshold. Ties are retained, and the empirical calibration FPR is reported rather than assumed to equal the nominal target exactly.

The two calibrated variants are named isolation_forest_fpr_0.5pct and isolation_forest_fpr_1pct.

## 5. Scalar baseline comparison

The five existing online methods are re-evaluated in the same process-level test space:

- always_normal
- robust_zscore_only
- ewma_only
- cusum_only
- ensemble_2_of_3

Each scalar detector is fit on the full normal-only train1 stream for each of the two selected tags. The two tag predictions are combined with logical OR to obtain one process-level prediction per timestamp. This produces a seven-method process-level comparison: five frozen scalar baselines and two train-only calibrated Isolation Forest variants.

The scalar baselines and the Isolation Forest use different feature dimensionality and calibration policies. This is deliberate and disclosed; the comparison tests whether process-level multivariate modelling plus normal-only threshold calibration changes the operational trade-off. The result is not described as an identical-parameter ablation.

## 6. Metrics

Point-level metrics are pooled over the four process streams: TP, TN, FP, FN, accuracy, precision, recall, F1, and FPR.

Event-level metrics are computed independently for each process stream using process-specific positive-label runs, one-to-one interval matching, and the HAI test capture's two-second maximum event gap.

The upstream eTaPR implementation is used with fixed parameters theta_p=0.5, theta_r=0.1, and delta=0.0. The macro average includes P1, P2, and P4 only because P3 has no ground-truth attack events in this file. The report also includes false alarms per sensor-hour and the measured normal calibration FPR by process.

## 7. Reproducible execution

The HAI GitHub Actions workflow downloads the checksum-pinned train1.csv.gz and test1.csv.gz captures and the pinned eTaPR wheel. After the original scalar benchmark, it executes:

~~~bash
python -m experiments.scripts.run_hai_multivariate_calibration \
  --train-csv-gz data/external/hai-21.03/train1.csv.gz \
  --test-csv-gz data/external/hai-21.03/test1.csv.gz \
  --output-dir artifacts/hai-multivariate-calibration \
  --fit-fraction 0.80 \
  --n-estimators 200
~~~

The workflow validates the number of methods/process rows, negative control, label isolation, file sizes, and SHA-256 values before uploading the results artifact.

## 8. Output files

- hai_multivariate_method_summary.csv: pooled method comparison.
- hai_multivariate_process_metrics.csv: per-method, per-process results and calibration FPR.
- hai_multivariate_event_matches.csv: one-to-one event matches.
- hai_multivariate_calibration_comparison.png: point F1, eTaPR macro F1, and FPR.
- hai_multivariate_calibration_report.md: paper-oriented report and limitations.
- hai_multivariate_calibration_summary.json: machine-readable protocol, metrics, and environment.
- hai_multivariate_calibration_manifest.json: SHA-256 and byte size for every generated output.

## 9. Interpretation limits

- A calibration FPR measured on the train1 normal holdout does not guarantee that the same FPR will hold on test1; any increase is evidence of distribution shift.
- This remains one HAI 21.03 train1-to-test1 split, not cross-version, cross-site, or real-world field validation.
- Only two tags per process are used. The multivariate method is two-dimensional and does not model the full plant topology or all process tags.
- P4 uses the publisher's global attack label and can overlap P1/P2 process-specific attack windows. Process-stream observations must not be summed and described as unique physical incidents.
- The baseline scalar detectors use frozen repository defaults while Isolation Forest uses a train-only FPR calibration procedure. State this asymmetry explicitly when interpreting the comparison.
- No attack-family classification is attempted.
