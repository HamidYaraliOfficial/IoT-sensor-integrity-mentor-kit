# PIADE 1.0 — Public Cross-Device Operational-Impairment Results

**Evidence status:** the complete public-data experiment succeeded in GitHub Actions run [51817697066](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51817697066). The 11-file result package was uploaded as artifact [17863907316](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51817697066/artifacts/17863907316); its file hashes and sizes were validated by the workflow.

## 1. Dataset and experiment coverage

- Dataset: Packaging Industry Anomaly DEtection (PIADE), version 1.0.0.
- DOI: https://doi.org/10.5281/zenodo.7071747.
- Licence: CC BY 4.0.
- Raw records: 429,394; raw file size: 49,342,406 bytes.
- Official Zenodo MD5 verified: `a0fc01fbfc9414b0f754cd0a8e70c429`.
- Raw SHA-256: `b52561a399d714aa3b084520d6bf86d66c1d2f010fc8cbe1d85b2332806fcb72`.
- Machines: `s_1` through `s_5` (five devices).
- Ordered source-to-target transfers: 20 (every source/target pair without self-pairs).
- Methods: five, yielding 100 pair/method evaluations.
- Channels: inlet pressure (`pi`), outlet pressure (`po`), and speed; 300 channel/pair/method evaluations.
- Runtime: 3,997.28 seconds (about 66.6 minutes) on Python 3.12.16.

### State distribution

| Original state | Records |
|---|---:|
| production | 146,795 |
| downtime | 92,084 |
| performance_loss | 118,584 |
| idle | 50,149 |
| scheduled_downtime | 21,782 |

The positive operational-impairment class is the union of `downtime` and `performance_loss`. Healthy source references use `production`. `idle` and `scheduled_downtime` remain non-positive under the declared policy. This is an **operational impairment task**, not a cybersecurity attack task: PIADE has no ground-truth labels for replay, false-data injection, DoS, malicious tampering, or attack family.

## 2. Cross-device evaluation protocol

For every ordered pair, the detector is calibrated only on production rows of the source device. The target stream is scored without state, alarm, event, or target label fields. Target labels are joined only after predictions have been finalized. Target-label tuning is disabled. The implementation and workflow validate label isolation and the always-normal negative control.

The five directed transfers reuse the same five physical machines. The 20 pairs are not independent experimental replicates. The reported means and sample standard deviations describe pairwise transfer variability; they are **not confidence intervals or p-values**.

## 3. Aggregate results

Values are mean ± sample standard deviation across the 20 directed pairs. Event scores refer to one-to-one operational-event matching on each sensor-channel stream.

| Method | Point F1 | Precision | Recall | FPR | Event F1 | Event precision | Event recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Always normal | 0.000 ± 0.000 | 0.000 | 0.000 | 0.000 | 0.000 ± 0.000 | 0.000 | 0.000 |
| Robust Z-score | 0.446 ± 0.191 | 0.491 | 0.502 | 0.502 | 0.0069 ± 0.0120 | 0.960 | 0.0035 |
| EWMA | 0.042 ± 0.047 | 0.459 | 0.023 | 0.022 | 0.0153 ± 0.0169 | 0.855 | 0.0078 |
| CUSUM | 0.657 ± 0.014 | 0.492 | 0.990 | 0.990 | 0.000071 ± 0.000053 | 1.000 | 0.000036 |
| 2-of-3 ensemble | 0.454 ± 0.184 | 0.492 | 0.515 | 0.514 | 0.0110 ± 0.0140 | 0.869 | 0.0056 |

The always-normal control emitted no positive predictions. CUSUM's point F1 is highest, but it labels almost all normal observations as impaired (mean FPR 99.02%); its event recall is only 0.0036%. The Robust Z-score and ensemble also have point F1 values that appear moderate, while their event recall is below 0.6%. EWMA has the lowest FPR among the non-control methods but also very low point/event recall.

## 4. Interpretation and metric caveats

The point-level F1 results are not evidence of a practically useful event detector. The CUSUM point-level sensitivity is almost complete, but at the cost of a 99% false-positive rate. Robust Z-score and ensemble transfer produce FPRs near 50%. EWMA reduces mean FPR to 2.16%, but mean event recall remains below 0.8%.

The large gap between point and event metrics is a primary finding and a reason to report both. In particular, CUSUM's very high point recall must not be interpreted as successful operational-event detection: the event-level recall is nearly zero. The event-matching output should be inspected alongside point metrics and raw per-channel traces before making any claim about alarm utility. A broad or nearly continuous alarm interval can produce a very different point/event profile from a detector that correctly localizes separate incidents.

PIADE channels are scored separately; cross-channel joint modelling is not evaluated. The experiment is cross-device transfer within one packaging-industry dataset, not cross-plant validation, future-time holdout, or a cyberattack-detection study.

## 5. Reproducibility

- GitHub Actions run: [51817697066](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51817697066).
- Artifact: [piade-public-benchmark, ID 17863907316](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51817697066/artifacts/17863907316).
- Dataset manifest SHA-256: `ed24895d2accc182c00b27fd604ee936fdef14a95e7ab183cd07e3b8da0c9008`.
- Results manifest SHA-256: `3dde9917eb260f7a9b4509fb3276aee8a7204561d62878c98a59beb548ccaf6e`.
- Result files include pairwise and per-channel metrics, device profiles, method summaries, figures, report, JSON summary, and SHA-256 manifest.

Dataset citation:

Tosato, D., Convento, E., Masiero, C., Susto, G. A., & Beghi, A. (2022). *Packaging Industry Anomaly DEtection (PIADE) Dataset* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.7071747
