# HAI 21.03 — Multi-Protocol Results and Split-Sensitivity Analysis

**Dataset:** official HAI 21.03, pinned to upstream commit `2a814cebc9a66b06c9e5cd545e2d72e65d383737`.
**Purpose:** report the measured results under three different validation scopes without presenting them as interchangeable.

## Executive summary

| Protocol | What is held out? | Best reported setting | Point F1 | Event F1 | eTaPR F1 | Interpretation |
|---|---|---|---:|---:|---:|---|
| Stratified random 80/20 within each capture, three seeds | Random rows only | Random Forest, threshold 0.25 | **0.9869** | Not reported | Not reported | Within-capture interpolation; optimistic for autocorrelated time series |
| Chronological within-capture, first 80% train / final 20% test | Contiguous future suffix of a known capture | Extra Trees, global temporal, threshold 0.50 | 0.4642 (five-file macro) / 0.5802 (four positive suffixes only) | 0.3873 / 0.4841 | 0.6672 | Future-segment detection in a known capture |
| Leave-one-complete-capture-out (LOCO) | One entire capture per outer fold | Extra Trees, all-process temporal, threshold 0.75 | **0.7166** | **0.4959** | **0.6716** | Transfer to a complete capture unseen during training |

The protocols answer different questions. Random row splitting can place temporally adjacent samples or rows from the same attack episode in both partitions. The chronological split keeps the future suffix contiguous, while LOCO holds out the entire capture. Only LOCO supports a claim about transfer to a complete capture unseen during training.

## 1. Within-capture random split

- Five official labelled captures evaluated independently.
- Three predeclared stratified 80/20 random splits per capture.
- Publisher global attack label; all validated numeric P1-P4 telemetry levels.
- Decision Tree and Random Forest; thresholds 0.25, 0.50 and 0.75.
- Random Forest macro result at threshold 0.25: Precision 0.9821, Recall 0.9917, Point F1 0.9869, Accuracy 0.9994, FPR approximately 0.00045, PR-AUC 0.9992, ROC-AUC approximately 1.0.
- Event metrics are omitted because the interleaved random test rows do not form contiguous event timelines.

**Boundary:** this is not capture-transfer evidence. It is included to explain why papers using within-file random splits can report results close to 99%.

## 2. Chronological within-capture split

- Each test file is sorted by time.
- The first 80% of each capture is used for supervised training; the contiguous final 20% is held out.
- Imputation, constant-feature removal and feature selection are fitted only on the training prefix.
- Global attack target; two feature variants: all-process levels and all-process causal temporal features.
- Models: Random Forest, Extra Trees and Histogram Gradient Boosting.
- Thresholds 0.25, 0.50 and 0.75 were fixed before scoring.
- All five captures, 90 per-capture result rows and 18 aggregate rows were produced.
- eTaPR was available and scored by the pinned package; held-out labels were used only for scoring.

### Chronological operating point

For Extra Trees with global temporal features at threshold 0.50:

| Scope | Precision | Recall | Point F1 | Event F1 | eTaPR F1 | FPR | False alarms / process-hour |
|---|---:|---:|---:|---:|---:|---:|---:|
| Macro over all five suffixes | 0.6622 | 0.3958 | 0.4642 | 0.3873 | 0.6672* | 0.00336 | 1.177 |
| Macro over four suffixes containing attacks | 0.8278 | 0.4947 | 0.5802 | 0.4841 | 0.6672* | 0.00420 | 1.472 |

*eTaPR is averaged over the four suffixes with ground-truth attack events. The final 20% of test1 contains no attack rows, so eTaPR is undefined for that suffix. It is not treated as a zero eTaPR score.*

Capture-level test suffix details:

| Capture | Test rows | Attack rows | Attack events | Boundary note |
|---|---:|---:|---:|---|
| test1 | 8,641 | 0 | 0 | Attack-free suffix; useful for false-alarm measurement |
| test2 | 23,761 | 337 | 3 | Positive future suffix |
| test3 | 21,601 | 365 | 2 | Positive future suffix |
| test4 | 7,921 | 61 | 1 | Attack already active at the split boundary (left-censored) |
| test5 | 18,481 | 644 | 3 | Positive future suffix |

**Boundary:** this experiment evaluates the future portion of a capture that is already represented in training. It is not zero-day, new-capture or cross-plant validation. A left-censored event at the test boundary is explicitly flagged.

## 3. Leave-one-complete-capture-out

- Five outer folds; four complete labelled captures train and the fifth complete capture is held out.
- P1/P2/P3 use their matching process labels and process-local telemetry.
- P4 uses the publisher's global attack label. Four matched variants compare P4-only versus all P1-P4 telemetry, each with level-only versus causal temporal features.
- Temporal features use levels, first/fifth differences, trailing 5/30-sample means and standard deviations, and deviations from rolling means. All history resets at timestamp discontinuities.
- Imputation and ANOVA feature selection are fitted only on the four outer-training captures.
- Held-out captures are not sampled and are not used for fitting, feature selection or prediction.
- The final eTaPR-enabled artifact contains 420 result rows and 84 summary rows, from GitHub Actions run 51914338197 (artifact 17898922530). Its eTaPR package availability, held-out-label isolation and SHA-256 manifest were all validated.

### Matched Extra Trees ablation at threshold 0.75

| P4 feature variant | Point F1 | Event F1 | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|
| P4-only levels | 0.3936 | 0.2276 | 0.3295 | 0.7037 |
| P4-only temporal | 0.4792 | 0.2454 | 0.4033 | 0.7727 |
| All P1-P4 levels | 0.5306 | 0.4465 | 0.5608 | 0.8916 |
| All P1-P4 temporal | **0.7166** | **0.4959** | **0.7342** | **0.9593** |

For the all-process temporal variant, Extra Trees at threshold 0.75 has Precision 0.7006, Recall 0.7489, FPR 0.00703 and 1.003 false alarms per process-hour. At threshold 0.90, Point F1 is 0.6734, Event F1 is 0.5149, Precision is 0.8025, Recall is 0.5886, FPR is 0.00319 and the false-alarm burden is 0.794 per process-hour. These fixed operating points expose the expected trade-off between recall and false alarms.

### Earlier LOCO baseline

The earlier supervised LOCO baseline reported Random Forest at threshold 0.75 with Point F1 0.1426 ± 0.0428, Recall 0.0796, FPR 0.0003, Event F1 0.2562 and 0.39 false-alarm events per process-hour. The measured new all-process temporal Extra Trees result at the same fixed threshold raises Point F1 to 0.7166 and Recall to 0.7489, while increasing FPR and the false-alarm burden. This is a material improvement, but it is not free of an operating-point trade-off.

**eTaPR status:** final LOCO eTaPR is available. For Extra Trees/global-temporal at threshold 0.75, eTaPR F1 is 0.6716; at threshold 0.90 it is 0.6990. The final workflow installed pinned headless OpenCV and eTaPR 22.6.1, ran the import/score smoke test, checked non-empty prediction streams and verified the artifact manifest. The earlier NA-only artifact is superseded by this final run.

## 4. Relation to published HAI numbers

A 2023 review reports Random Forest F1 values around 99% for HAI 21.03 test1–test5. The random-split diagnostic above is consistent with that within-file performance regime, but the strict LOCO and chronological metrics are intentionally lower because they impose harder time/capture boundaries. These values must not be ranked against one another as though the validation protocols were identical.

A 2026 paper by Chahine and Noura reports HAI 21.03 Stage-1 PA-F1 0.8945, eTaPR-F1 0.6347 and AUROC 0.8903 using physics-informed control-loop features and Isolation Forest + MaxZ. Its HAI 21.03 protocol scores the full 402,005 test rows and selects a PA-F1-optimal score threshold on that evaluation set. PA-F1 is not standard point F1: it credits an entire attack window when any point in that window is detected. Therefore its PA-F1 must not be compared numerically with the Point F1 or eTaPR figures above. The paper does, however, motivate a separate physics-informed feature ablation for future work.

## 5. Scientific limitations and next work

- All five labelled captures originate from one HIL-based testbed. No result here establishes cross-plant or real-production generalization.
- P1/P2/P3 process labels and P4 global labels overlap in meaning and are not independent incident counts.
- Random splitting is a diagnostic only; LOCO remains the primary capture-transfer validation.
- The chronological split is a within-capture future-segment evaluation and is not equivalent to LOCO.
- Means and sample standard deviations across five captures are descriptive; they are not population confidence intervals.
- The next feature experiment should implement the published PID-derived tracking-error, valve-mismatch and sensor-liveness templates only where their underlying signals exist in HAI 21.03, with missing setpoint loops represented as unavailable/degenerate rather than fabricated values. Thresholds should be calibrated on training/validation data, never optimized on the final held-out labels.

## References

1. Chahine, K.; Noura, H.N. “Features over Architecture: Physics-Informed Anomaly Detection in Industrial Control Systems.” Future Internet 2026, 18(6), 308. DOI: 10.3390/fi18060308.
2. HAI dataset maintainers. HAI Security Dataset, official GitHub repository: https://github.com/icsdataset/hai.
