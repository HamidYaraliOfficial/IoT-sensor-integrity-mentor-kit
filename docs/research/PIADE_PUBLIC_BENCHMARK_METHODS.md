# PIADE Public Cross-Device Benchmark — Experimental Protocol

**Status:** protocol and runner added; final empirical results are produced by the GitHub Actions run linked from the research PR. Do not copy placeholder or test-fixture numbers into a paper.

## 1. Research question

How well do the repository's frozen online statistical detectors transfer from healthy production measurements on one industrial packaging machine to operational-state anomalies on a different, unseen machine?

This is a **cross-device operational-impairment benchmark**. It is not a cybersecurity attack-detection benchmark: PIADE ground truth identifies production states such as downtime and performance loss, not malicious tampering, replay, false-data injection, DoS, or other cyberattacks.

## 2. Public dataset and provenance

- Dataset: Packaging Industry Anomaly DEtection (PIADE), Version 1.0.0.
- DOI: https://doi.org/10.5281/zenodo.7071747.
- Record: https://zenodo.org/records/7071747.
- License stated by the record: Creative Commons Attribution 4.0 International (CC BY 4.0). Cite the dataset and attribute its authors in any publication or redistribution.
- Raw file used: "raw_data.csv".
- Measurements used: inlet pressure ("pi"), outlet pressure ("po"), and machine speed ("speed"); machine identity, timestamps, state, and alarm fields support grouping and evaluation.
- The repository's "iot-integrity piade-download" command checks the official MD5 value pinned in the downloader, computes SHA-256, and writes "piade_download_manifest.json". The benchmark refuses to proceed unless the manifest records an official MD5 verification and its SHA-256 still matches the raw file.

Citation:

> Tosato, D., Convento, E., Masiero, C., Susto, G. A., & Beghi, A. (2022). *Packaging Industry Anomaly DEtection (PIADE) Dataset* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.7071747

## 3. Label policy

The positive class is the union of the original operational states "downtime" and "performance_loss". "production" is used as the healthy source-reference state. "idle" and "scheduled_downtime" are not treated as positive events; they remain non-positive under the current adapter policy. Original state and alarm values are retained in per-device profiling.

This operational label definition must be used consistently in the title, abstract, tables, figure captions, and conclusions. Avoid the word “attack” when referring to this dataset's positive class.

## 4. Cross-device protocol

There are five physical machine identifiers in PIADE Version 1.0.0. The runner constructs all directed source-target combinations without self-pairs:

- each machine is used once as the source for every other machine;
- each machine is also evaluated as the target against every other source;
- this yields 5 × 4 = 20 ordered transfers;
- all three scalar sensor channels are scored separately.

For each ordered pair:

1. Build the source reference exclusively from "production" rows of the source machine.
2. Build the target measurement stream from every target-machine interval, without label or event fields.
3. Build target ground truth in a separate table keyed by immutable record IDs.
4. Fit/freeze the online detector on source healthy values only.
5. Score the target stream in timestamp order. No target label, state, alarm code, or event identifier is passed into fitting or prediction.
6. Join the target truth only after every target prediction has been finalized.
7. Compute point- and event-level metrics separately for each channel.

The implementation verifies that the prediction function received no ground-truth columns and records an explicit "ground_truth_used_for_fit_or_prediction = false" field in every result row.

## 5. Compared methods

Thresholds are predeclared using the repository's default configuration; no target-label tuning is performed.

| Method | Configuration |
|---|---|
| always_normal | Negative control: all three alarm thresholds disabled at 1e12 |
| robust_zscore_only | Robust Z-score threshold 3.5; EWMA/CUSUM disabled |
| ewma_only | EWMA threshold 3.0, alpha 0.2; other detectors disabled |
| cusum_only | CUSUM threshold 5.0, drift 0.5; other detectors disabled |
| ensemble_2_of_3 | Robust Z-score 3.5, EWMA 3.0, CUSUM 5.0; at least two votes required |

All methods require at least 30 finite healthy source-reference observations per channel. The always-normal control is checked to ensure it emits no positive predictions.

## 6. Metrics

**Point / interval level:** TP, TN, FP, FN, accuracy, precision, recall, F1, and false-positive rate.

**Event level:** true operational events, predicted alarm episodes, one-to-one matched events, missed events, false-alarm events, event precision/recall/F1, mean and median detection delay, false alarms per normal sensor-hour, and false-alarm rate per normal interval.

An operational event is defined as a contiguous run of positive target intervals with an unchanged impairment state (downtime or performance_loss), where the next interval starts no more than 60 seconds after the previous interval ends. A non-positive interval, a transition between impairment states, or a gap longer than 60 seconds ends the event. An alarm-code change alone does not split an otherwise continuous episode; the alarm field records a stop reason and can change within one interruption. Event counts are reported per sensor-channel stream, so one machine-level interval/event is represented once in each of the three channel streams. The same 60-second continuity rule creates event-evaluation segments, preventing predicted alarm episodes from being joined across long gaps in the recording. These are not independent physical incidents. The 60-second continuity tolerance is fixed before scoring and is not tuned against target labels.

## 7. Summary statistics and dependence

The result bundle reports mean, sample standard deviation, median, minimum, and maximum across the 20 directed transfers for each detector. It also reports metrics by target machine and by channel.

The 20 pairs reuse the same five machines; they are **not independent experimental replicates**. Pairwise standard deviations are descriptive measures of transfer variability and must not be presented as inferential confidence intervals or p-values. With only five machines in one plant/domain, external validity is limited. Do not claim population-level generalization from this dataset alone.

## 8. Reproducible execution

Install the project with its development and plotting extras:

~~~bash
python -m pip install -e ".[dev,ml]"
~~~

Download the official raw CSV and verify its pinned checksum:

~~~bash
iot-integrity piade-download \
  --output-dir data/external/piade \
  --files raw_data.csv \
  --timeout 120
~~~

Run the all-pairs experiment:

~~~bash
python experiments/scripts/run_piade_public_benchmark.py \
  --raw-csv data/external/piade/raw_data.csv \
  --output-dir artifacts/piade-public-benchmark
~~~

The same experiment is wired into GitHub Actions. Its run is expected to upload a versioned artifact containing raw pairwise CSVs, per-channel results, device profiles, method summaries, figures, a Markdown report, a JSON summary, and a SHA-256 manifest. The action log and artifact are the authoritative record for the exact run SHA, run ID, dataset hash, and measured results.

## 9. Output files

- "piade_pairwise_metrics.csv": one row per ordered pair and detector (20 × 5 = 100 rows).
- "piade_channel_metrics.csv": one row per ordered pair, detector, and channel (20 × 5 × 3 = 300 rows).
- "piade_method_summary.csv": descriptive aggregate across directed pairs.
- "piade_target_device_summary.csv": summary by target machine and detector.
- "piade_channel_summary.csv": summary by detector and channel.
- "piade_device_profile.csv": original state counts, missing values, alarms, time span, and impairment prevalence by machine.
- "piade_method_comparison.png": point- and event-level F1 by method.
- "piade_ensemble_pairwise_heatmap.png": event F1 for the ensemble across directed source-target transfers.
- "piade_benchmark_report.md": concise research report with protocol and caveats.
- "piade_benchmark_summary.json": machine-readable run summary and environment.
- "piade_benchmark_manifest.json": SHA-256 and size for every generated output file.

## 10. Limits and next study

This benchmark evaluates transfer of scalar online statistical detectors across machines in one industrial packaging dataset. It does not evaluate:

- malicious attack detection or security incident attribution;
- cross-channel multivariate anomaly detection;
- unseen plant/site generalization;
- future-time holdout within each device;
- online adaptation, threshold tuning, or calibration using target labels;
- physical gateway/sensor/HIL latency or production deployment.

For an article specifically about cyberattack detection, a second public dataset with independently labelled attacks is required (for example, an IoT intrusion dataset with explicit attack classes). PIADE can complement such a study as a real-industrial operational transfer test, but it cannot replace attack ground truth.
