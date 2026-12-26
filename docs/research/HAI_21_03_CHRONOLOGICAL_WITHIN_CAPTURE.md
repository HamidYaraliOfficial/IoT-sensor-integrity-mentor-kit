# HAI 21.03 — Chronological Within-Capture Evaluation

**Purpose:** test forward-time generalization within each labelled HAI capture, as a companion to both random within-capture interpolation and leave-one-complete-capture-out (LOCO).

## Protocol

- Dataset: official HAI 21.03, pinned to commit 2a814cebc9a66b06c9e5cd545e2d72e65d383737.
- Target: publisher global attack label.
- Each capture is sorted by timestamp and split chronologically: first 80% for training, final 20% for testing.
- P1-P4 sensor telemetry is available to the global P4 task.
- Two feature variants are compared: all available telemetry levels, and causal temporal features (first/fifth differences, trailing means/standard deviations and rolling residuals).
- Median imputation, constant-feature removal and ANOVA feature selection are fitted only on the first 80%.
- Models: Random Forest, Extra Trees and Histogram Gradient Boosting.
- Thresholds: 0.25, 0.50 and 0.75, fixed before examining test labels.
- eTaPR edge handling: if a ground-truth attack exists but the model predicts no positive sample, eTaPR F1 is explicitly 0.0. If the third-party eTaPR implementation fails on a non-empty prediction stream, the result stays NA and CI fails rather than silently accepting an incomplete metrics table.
- Metrics: Point Precision/Recall/F1/FPR, Event Precision/Recall/F1, eTaPR F1, false alarms per process-hour, PR-AUC and ROC-AUC.

## Temporal boundary handling

Causal rolling features for a test row may use sensor values observed earlier in the training segment, but never future rows or labels. The test timeline is contiguous. If an attack is already active at the first test row, that initial episode is marked as left-censored in the results; its measured detection delay starts at the test boundary and must not be interpreted as the true incident start delay. If the training prefix contains only one class, the runner uses a constant predictor for the sole training class rather than fitting a model that requires two classes; this fallback is decided from training labels only.

## Interpretation boundary

This protocol measures future-segment performance within a capture whose earlier labelled segment was used for supervised training. It is not a held-out-capture, zero-day, cross-plant or deployment evaluation. It is stricter than random row-level splitting because neighbouring rows do not appear on both sides, but it does not demonstrate transfer to a new capture.

The comparison should be read alongside:
- the within-capture random split diagnostic (interpolation setting);
- the strict five-fold leave-one-complete-capture-out benchmark (capture transfer).

The three protocols answer different questions and must not be combined into one score.
