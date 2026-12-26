# PIADE Public Cross-Device Benchmark

**Research scope:** online detection of operational impairment across unseen industrial packaging machines.

## Dataset and provenance

- Dataset: Packaging Industry Anomaly DEtection (PIADE), version 1.0.0.
- DOI: https://doi.org/10.5281/zenodo.7071747
- License: CC-BY-4.0 (attribution required).
- Raw file: raw_data.csv; rows: 429,394; SHA-256: b52561a399d714aa3b084520d6bf86d66c1d2f010fc8cbe1d85b2332806fcb72.
- Equipment IDs: s_1, s_2, s_3, s_4, s_5 (5 machines).
- Directed source-to-target device pairs: 20.
- Sensor streams: pi, po, speed (evaluated separately).

## Label policy and protocol

- Source calibration uses only production intervals from the source machine.
- Target positive labels are downtime and performance_loss.
- idle and scheduled_downtime are excluded from positive labels and remain negative.
- This is an operational impairment task. It is not a cybersecurity attack dataset and does not provide cyberattack ground truth.
- Target labels are withheld from fitting and prediction and are joined only after all predictions are complete.
- Each of the 5 machines is used as target against each of the other 4 source machines (20 ordered transfer pairs).
- Three sensor channels are scored independently; event metrics are reported at sensor-channel event level.
- Thresholds are fixed a priori from repository defaults; no target-label tuning is performed.
- The 20 ordered pairs reuse the same five machines and are not independent replicates. Pairwise mean/SD are descriptive, not inferential confidence intervals.

## Detector configurations

| Method | Configuration |
|---|---|
| always_normal | Control; all detector thresholds disabled (1e12) |
| robust_zscore_only | Robust Z-score threshold 3.5 |
| ewma_only | EWMA threshold 3.0; alpha 0.2 |
| cusum_only | CUSUM threshold 5.0; drift 0.5 |
| ensemble_2_of_3 | Robust Z-score 3.5, EWMA 3.0, CUSUM 5.0; at least 2 votes |

## Aggregate results

| Method | Point F1 | Event F1 | Event recall | Event precision | False alarms / sensor-hour | FPR |
|---|---:|---:|---:|---:|---:|---:|
| always_normal | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 |
| cusum_only | 0.657 ± 0.014 | 0.000 ± 0.000 | 0.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.990 ± 0.040 |
| ensemble_2_of_3 | 0.454 ± 0.184 | 0.011 ± 0.014 | 0.006 ± 0.007 | 0.869 ± 0.152 | 0.002 ± 0.003 | 0.514 ± 0.279 |
| ewma_only | 0.042 ± 0.047 | 0.015 ± 0.017 | 0.008 ± 0.009 | 0.855 ± 0.121 | 0.003 ± 0.004 | 0.022 ± 0.023 |
| robust_zscore_only | 0.446 ± 0.191 | 0.007 ± 0.012 | 0.003 ± 0.006 | 0.960 ± 0.062 | 0.001 ± 0.003 | 0.502 ± 0.279 |

The table reports mean ± sample standard deviation over directed device pairs. The standard deviation describes pairwise variability and must not be interpreted as a confidence interval because devices are reused across pairs.

## Device coverage

| Device | Raw intervals | Production | Downtime | Performance loss | Idle | Scheduled downtime | Impairment rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| s_1 | 127,676 | 45,745 | 32,614 | 28,220 | 9,720 | 11,377 | 47.647% |
| s_2 | 69,765 | 23,720 | 17,361 | 16,797 | 8,585 | 3,302 | 48.962% |
| s_3 | 34,454 | 10,609 | 7,805 | 9,190 | 5,219 | 1,631 | 49.327% |
| s_4 | 96,644 | 35,506 | 18,250 | 31,310 | 10,159 | 1,419 | 51.281% |
| s_5 | 100,855 | 31,215 | 16,054 | 33,067 | 16,466 | 4,053 | 48.705% |

## Reproducibility

- Runtime: 3997.28 seconds.
- The raw PIADE file is downloaded using the repository downloader, which checks the official Zenodo MD5 and records a local SHA-256.
- Pairwise results, device profiles, channel metrics, configuration, and output hashes are included alongside this report.
- The full experiment can be rerun with the command documented in docs/research/PIADE_PUBLIC_BENCHMARK_METHODS.md.

## Interpretation limits

- PIADE records packaging-process intervals and operational states. Its labels cannot support claims of malicious sensor tampering, replay, false-data injection, DoS, or other cybersecurity attacks.
- Source calibration uses healthy production records from a different machine; this is cross-device transfer, not a future-time holdout.
- The channels are treated as separate scalar streams; cross-channel joint modelling is not evaluated here.
- The default detector thresholds are not optimized on PIADE; results quantify the transfer behavior of the frozen configuration.
- Operational events are contiguous positive intervals with the same impairment state and no more than 60 seconds between the previous interval end and next interval start. A non-positive interval, impairment-state change, or larger gap ends an event; alarm-code changes alone do not split an episode.
- Event-level observations are counted per sensor channel because the same machine interval is represented in three channel streams.
- Both ground-truth events and predicted alarm episodes are scoped to contiguous capture segments; segments are separated when the next interval starts more than 60 seconds after the previous interval ends.
- These are benchmark results on one public dataset and are not proof of field or production performance.

## Dataset citation

Tosato, D., Convento, E., Masiero, C., Susto, G. A., & Beghi, A. (2022). Packaging Industry Anomaly DEtection (PIADE) Dataset [Data set]. Zenodo. https://doi.org/10.5281/zenodo.7071747

Dataset record: https://zenodo.org/records/7071747
