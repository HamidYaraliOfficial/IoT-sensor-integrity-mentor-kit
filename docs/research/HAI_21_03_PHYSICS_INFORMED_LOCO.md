# HAI 21.03 — Physics-Informed PID Feature Ablation under LOCO

**Purpose:** test whether control-loop features inspired by recent physics-informed ICS anomaly detection improve the existing HAI 21.03 capture-transfer benchmark. This is a separate ablation; it does not replace the temporal/global-context LOCO result.

## Motivation and scope

Recent physics-informed work constructs features from PID control-loop relationships rather than treating every telemetry point as unrelated. Typical features include setpoint tracking error, tracking-error derivative, valve command/feedback mismatch, its derivative, sensor liveness, cross-loop correlations and global freeze count.

HAI 21.03 does not expose a complete setpoint/actuator template for every control loop. The implementation therefore uses only the mapped tags that exist in the official HAI 21.03 captures. It does not infer or fabricate missing setpoints, valve commands or feedback signals. Loops without the needed signals retain their available sensor-liveness feature, while unavailable tracking/valve features are explicitly recorded as degenerate zero columns.

## Feature design

The script generates 34 causal features:

- Six loop templates × five signals: tracking error, its first difference, mean absolute valve-command/feedback mismatch, its first difference, and 15-sample sensor-liveness (rolling standard deviation).
- Three 60-sample trailing cross-loop correlations: pressure/flow, pressure/level, and inflow/outflow proxy.
- One global 15-sample freeze count.

Mapped loops:

| Loop | Setpoint | Process variable | Actuator command / feedback |
|---|---|---|---|
| P1-PC | P1_B2016 | P1_PIT01 | P1_PCV01D/Z, P1_PCV02D/Z |
| P1-LC | P1_B3004 | P1_LIT01 | P1_LCV01D/Z |
| P1-FC | P1_B3005 | P1_FT03 | P1_FCV03D/Z |
| P1-TC | P1_B4022 | P1_TIT01 | P1_FCV01D/Z, P1_FCV02D/Z |
| P2-SC | unavailable in HAI 21.03 | P2_SIT01 | unavailable |
| P3-LC | unavailable in HAI 21.03 | P3_LIT01 | unavailable |

The P2-SC and P3-LC templates are therefore marked as unavailable for tracking and valve mismatch; the code does not synthesize missing tags. The inflow/outflow correlation is a measurable proxy, not the exact energy-balance feature from the cited publication.

## Validation protocol

- Dataset: official HAI 21.03 pinned to commit 2a814cebc9a66b06c9e5cd545e2d72e65d383737.
- Five-fold leave-one-complete-capture-out (LOCO): four labelled captures train; the fifth is held out.
- Target: publisher global attack label.
- Three matched feature variants: (1) 34 physics-only features; (2) global causal temporal/raw telemetry features only; and (3) the same global temporal features concatenated with the 34 physics-informed features. This isolates the incremental contribution of physics features.
- Imputation and ANOVA SelectKBest are fitted only on the four outer-training captures.
- Training weights balance each capture and the class mass.
- Models: Random Forest, Extra Trees and Histogram Gradient Boosting.
- Thresholds: 0.25, 0.50, 0.75 and 0.90, fixed before scoring.
- Metrics: Point Precision/Recall/F1/FPR, Event Precision/Recall/F1, eTaPR F1, false alarms per process-hour, PR-AUC and ROC-AUC.
- Causal rolling features reset at timestamp discontinuities; no future rows or labels are used.
- The workflow verifies source file sizes, Git blob hashes and GZip integrity, installs pinned eTaPR and headless OpenCV, smoke-tests eTaPR, runs tests, validates leakage flags and artifact SHA-256 values.

## Interpretation boundaries

The primary baseline remains the measured global-temporal Extra Trees LOCO result. The three-way ablation compares physics-only, global-temporal-only and combined global-temporal-plus-physics features under the same capture-holdout protocol. The combined-vs-temporal-only comparison is the test of whether explicit PID/control-loop features add value beyond the established temporal baseline.

The recent physics-informed paper reports PA-F1, which credits an attack window when any point within it is detected, and calibrates a score threshold on its full HAI evaluation set. PA-F1 is not standard point F1, event F1 or eTaPR. Its numerical score is not a direct benchmark target for this LOCO experiment. The paper motivates feature construction only.

All five HAI captures originate from one HIL-based testbed. Results do not establish cross-plant or real-production generalization. P1/P2/P3 process labels overlap semantically with the P4 global attack label and are not pooled as independent incidents.

## Reference

Chahine, K.; Noura, H.N. “Features over Architecture: Physics-Informed Anomaly Detection in Industrial Control Systems.” Future Internet 2026, 18(6), 308. DOI: 10.3390/fi18060308.
