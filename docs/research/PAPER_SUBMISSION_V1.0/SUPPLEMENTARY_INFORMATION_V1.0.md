# Supplementary Information

**For:** Protocol Sensitivity and Event-Level Reliability in Industrial Telemetry Anomaly Detection: A Reproducible Evaluation of HAI 21.03 and BATADAL  
**Authors:** Hamid Yarali; Hamed Yarali  
**Corresponding author:** Hamid Yarali — [Insert and verify corresponding e-mail before submission]  
**Version:** 1.0 (26 December 2026)

## S1. Reproduction environment and source pins

The source data and result artifacts are pinned as follows:

| Resource | Version / pin | Data-use note |
|---|---|---|
| HAI 21.03 | Upstream Git commit `2a814cebc9a66b06c9e5cd545e2d72e65d383737` | Upstream README says CC BY-SA 4.0; embedded metadata says CC BY 4.0. Resolve with maintainers before redistribution. |
| BATADAL mirror | `SYChen123/Baseline-outlier-detection-algorithms-on-BATADAL-dataset`, commit `f3cc2dcd519af5015f4e2bf58091bd26cfeddf6f` | Competition dataset is referenced, not rehosted; see official BATADAL rules/data page |
| PIADE 1.0 | Zenodo DOI `10.5281/zenodo.7071747`; published MD5 and SHA-256 verified | The Zenodo Rights section lists CC BY 4.0. Attribute the record and check any file-specific or third-party restrictions before redistribution; operational-impairment labels only. |

The GitHub Actions workflows download the public inputs, verify file sizes, Git blob IDs or official checksums, and validate gzip integrity where applicable. Licence provenance is kept distinct from technical accessibility: the HAI repository contains conflicting licence statements, while the PIADE Zenodo record's Rights section lists CC BY 4.0; no raw dataset is redistributed in this package. Each result directory contains a manifest with the run ID, environment, source pin and SHA-256/byte size for every listed output. The eight experiment manifests and 48 manifest-listed output files were independently verified in the paper preparation environment. Eight original GitHub Actions artifact ZIP archives passed ZIP CRC/integrity inspection. The accompanying `reproduce_results.py` rebuilds the summary tables from the saved CSV result files; it does not retrain the models or regenerate predictions.

## S2. HAI supervised LOCO protocol details

Five outer folds hold out `test1.csv.gz` through `test5.csv.gz` in turn. The other four complete target captures form each supervised training fold. The publisher-wide `attack` label is evaluated separately from the P1-P3 process labels; P4 denotes the HIL telemetry grouping, not a fourth process-specific attack label. Causal temporal features are computed before row sampling and reset at timestamp discontinuities. The global temporal feature matrix contains 711 candidates; ANOVA feature selection retains 64 per fold. Median imputation and feature selection are fitted only on the outer training fold. Each training capture is deterministically sampled with a cap of 12,000 rows per class. Held-out captures are never sampled, and held-out labels are used only for scoring.

The three model families are Random Forest, Extra Trees and Histogram Gradient Boosting. Probability thresholds are fixed at 0.25, 0.50, 0.75 and 0.90. The main article reports all Extra Trees operating points for the publisher-wide `attack` label using the all-process temporal representation, plus a matched four-way comparison of P4-only versus all-process telemetry and level-only versus temporal features, together with model-family comparisons at threshold 0.75. All model/threshold/capture rows remain in `source_artifacts/temporal/hai_temporal_context_results.csv` and the selected-feature file.

## S3. HAI event metric implementation

The repository event evaluator uses the gateway receive-time column if available and otherwise the event-time column. Streams are separated by sensor and scenario. Consecutive positive predictions are merged into episodes; the HAI configuration uses `merge_gap_seconds=0`. Ground-truth events are grouped by attack-event ID, sensor and scenario. A predicted episode can be matched to one ground-truth event at most, and matching requires temporal overlap on the same sensor/scenario stream with zero time tolerance in the reported experiments. When multiple candidates overlap a ground-truth event, the match with the predicted start closest to the ground-truth start is selected. Unmatched ground-truth intervals are missed events; unmatched predicted episodes are false alarms. Delay is the elapsed time from the ground-truth start to the first predicted positive within the matched interval. False-alarm rate is reported per sensor/process-hour exposure rather than per wall-clock hour.

The eTaPR implementation is pinned in the HAI workflows and uses `theta_p=0.5`, `theta_r=0.1`, and `delta=0.0`. No point-adjustment is used.

<!-- PAGEBREAK -->

## S4. HAI temporal feature comparison: paired capture differences

The table below reports the paired `global_temporal - global_level` differences for Extra Trees using the same five outer folds for the publisher-wide global `attack` target. The exact two-sided Wilcoxon p-value is included because a five-pair exact test has coarse resolution. Paired t intervals are descriptive small-sample intervals, not population-level evidence.

| Threshold | Metric | Mean paired difference | Paired t 95% CI | Paired t p | Exact Wilcoxon p |
|---:|---|---:|---:|---:|---:|
| 0.75 | Point F1 | +0.1861 | [0.1341, 0.2380] | 0.0006 | 0.0625 |
| 0.75 | Event F1 | +0.0494 | [-0.1231, 0.2219] | 0.4711 | 0.6250 |
| 0.75 | eTaPR F1 | +0.0914 | [-0.0399, 0.2227] | 0.1254 | 0.0625 |
| 0.75 | FPR | +0.0048 | [0.0030, 0.0066] | 0.0019 | 0.0625 |
| 0.90 | Point F1 | +0.4374 | [0.2495, 0.6253] | 0.0030 | 0.0625 |
| 0.90 | Event F1 | +0.1210 | [-0.0077, 0.2497] | 0.0594 | 0.1250 |
| 0.90 | eTaPR F1 | +0.4143 | [0.1843, 0.6442] | 0.0075 | 0.0625 |
| 0.90 | FPR | +0.0027 | [0.0006, 0.0047] | 0.0235 | 0.0625 |

The point-F1 difference is consistently positive across the five folds, but the exact two-sided Wilcoxon test does not reach 0.05 because n=5. The event-F1 differences are variable and do not support a reliable improvement. This is why the manuscript avoids a confirmatory claim about temporal features and emphasizes the limited number and dependence of HAI captures.

## S5. Adapted PID/control-loop feature ablation: paired differences

The per-loop tracking-error, valve-mismatch and sensor-liveness concepts follow Chahine and Noura [10], but the 34-dimensional vector is not identical to theirs: the third cross-loop feature is a 60-s inflow/outflow correlation rather than their pump-power/flow energy-balance deviation. The `global_temporal_plus_physics - global_temporal_only` comparison is evaluated on the same five outer folds and the same Extra Trees model. At threshold 0.75, the mean point-F1 difference is -0.0227 (paired t 95% CI [-0.1113, 0.0659], p=0.5156; exact Wilcoxon p=1.0000), Event-F1 difference is +0.0049 (CI [-0.1415, 0.1513], p=0.9308; Wilcoxon p=0.8125), and eTaPR difference is +0.0053 (CI [-0.0325, 0.0431], p=0.7170; Wilcoxon p=0.8125). At threshold 0.90, event-F1 difference is +0.0460 (CI [-0.0295, 0.1216], p=0.1660; Wilcoxon p=0.1875) and eTaPR difference is +0.0484 (CI [-0.0160, 0.1129], p=0.1051; Wilcoxon p=0.1875). No statistically supported incremental effect is established.

## S6. HAI normal-only ablation

The normal-only HAI benchmark uses 80% of the chronological `train1` source data for fitting and the final 20% for calibration. Feature budgets are K=2, 4 and 8 (P3 actual K=8 is capped at seven due to common finite coverage). Models are Isolation Forest, Ledoit-Wolf Mahalanobis and PCA reconstruction. Nominal source-normal calibration budgets are 0.5% and 1%. Targets are test1-test5. The top point-F1 configuration is Mahalanobis K=4, 0.5% budget: mean point F1 0.1335, sample SD 0.0378; precision 0.1757; recall 0.1096; target FPR 0.0059; event F1 0.0287; eTaPR macro F1 0.0600; and 13.09 false alarms per process-hour. PCA K=4 at 0.5% has point F1 0.0859, event F1 0.0412, eTaPR 0.0923 and 7.24 false alarms per process-hour. The method ranking changes across point and event metrics.

## S7. BATADAL label reconstruction and controls

The seven official windows in the test timetable are IDs 8-14, with durations 70, 65, 31, 31, 100, 80 and 30 hours (407 attack-hours total). The run validates expected hourly record counts and checks the reconstructed point labels row-wise against the pinned mirror's `ATT_FLAG` after all predictions are frozen. The official source data page explicitly says Training Dataset 1 is generated from a one-year C-Town simulation without attacks and that the test data contain attacks but were released without labels.

The all-attack control predicts every target hour as positive. In the final run it has point FPR 1.0, 1,682 false-positive normal hours, point F1 0.3261, event F1 0.25, eTaPR F1 0.0 and an official BATADAL score of 0.75. The one-to-one event matcher reports one matched interval and six misses because the continuous alert interval overlaps one true interval. This demonstrates that false-positive hours and eTaPR are essential companion measures to episode counts and the official score.

## S8. PIADE supplementary benchmark

The PIADE experiment uses 429,394 raw production-interval records and five machines. Each ordered source-to-target pair is evaluated in both directions (20 directed pairs) using three available numeric channels (`pi`, `po`, `speed`) and five predeclared methods, including an always-normal control. The official raw-file MD5 and SHA-256 values are validated. CUSUM-only yields mean point F1 0.6570 and recall 0.9904 but FPR 0.9902 and event F1 0.000071. These labels indicate operational downtime/performance loss, not cyberattacks; the result is not combined with HAI/BATADAL attack detection.

## S9. Reproducibility artifacts

The directory `source_artifacts/` contains the exact result CSV/JSON/Markdown output files retained from successful GitHub Actions workflows, grouped by experiment. The directory `data/` contains derived tables and the reproduction script. The `manifests/` directory contains the original per-experiment SHA-256 manifests. The `figures/` directory contains editable SVG source figures and PNG renderings used in the manuscript. Raw public datasets are not included; use the pinned dataset commits/DOIs in the main manuscript.
