# HAI 21.03 within-capture random-split diagnostic

**This is not a capture-transfer or deployment-generalization experiment.**
Rows are randomly stratified within each labelled capture. Temporally adjacent observations and samples from the same attack episode can therefore occur in both train and test. Point metrics are reported; event metrics are intentionally omitted for this interleaved evaluation.

- Pinned dataset commit: 2a814cebc9a66b06c9e5cd545e2d72e65d383737
- Captures: 5
- Seeds per capture: 3
- Split: stratified random 80/20 within each capture
- Target: publisher global attack label
- Features: all source-schema-validated numeric P1-P4 telemetry levels
- Imputation is fitted on each random training partition only.
- No held-out rows or labels are used for fitting, feature selection or prediction.

## Macro results across the five captures

| Model | Threshold | Point F1 | Precision | Recall | FPR | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|
| decision_tree | 0.25 | 0.9664 | 0.9642 | 0.9688 | 0.0009 | 0.9510 | 0.9842 |
| decision_tree | 0.50 | 0.9671 | 0.9658 | 0.9687 | 0.0009 | 0.9510 | 0.9842 |
| decision_tree | 0.75 | 0.9703 | 0.9811 | 0.9600 | 0.0005 | 0.9510 | 0.9842 |
| random_forest | 0.25 | 0.9869 | 0.9821 | 0.9917 | 0.0004 | 0.9992 | 1.0000 |
| random_forest | 0.50 | 0.9861 | 0.9950 | 0.9775 | 0.0001 | 0.9992 | 1.0000 |
| random_forest | 0.75 | 0.9632 | 0.9984 | 0.9307 | 0.0000 | 0.9992 | 1.0000 |

## Interpretation boundary

- These values answer whether the model interpolates among labelled rows from the same capture.
- They must not be compared as equivalent to leave-one-complete-capture-out scores.
- Random row splitting is optimistic for autocorrelated time series because neighbouring observations can appear in both partitions.
- Event-level metrics are not reported because the test partition is interleaved across the timeline.
- All five captures are from the same HIL testbed; they are not independent plants.
