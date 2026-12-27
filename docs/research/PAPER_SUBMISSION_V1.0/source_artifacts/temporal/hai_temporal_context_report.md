# HAI 21.03 Temporal-Context LOCO Benchmark

This experiment is a supervised five-fold leave-one-complete-capture-out evaluation.
P1-P3 use process-local telemetry. The publisher's global attack label is evaluated in four P4/global feature variants: local/global telemetry, each with level-only or temporal features.
Features are causal trailing-window statistics and residuals. Imputation and ANOVA feature selection are fitted only on the four outer-training captures.

## Primary results: P4 global attack detection

| Feature variant | Model | Threshold | Point F1 | Event F1 | eTaPR F1 | Recall | FPR | False alarms/process-hour |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| p4_local_level | random_forest | 0.25 | 0.0633 | 0.0099 | 0.03992685328484087 | 0.7222 | 0.4674 | 87.966 |
| p4_local_level | random_forest | 0.50 | 0.1479 | 0.0146 | 0.06551246517145058 | 0.4895 | 0.1115 | 57.888 |
| p4_local_level | random_forest | 0.75 | 0.3466 | 0.0696 | 0.219548087268496 | 0.3524 | 0.0145 | 8.765 |
| p4_local_level | random_forest | 0.90 | 0.3388 | 0.2007 | 0.3576499845868396 | 0.2407 | 0.0030 | 1.824 |
| p4_local_level | extra_trees | 0.25 | 0.0494 | 0.0215 | 0.032773409242819795 | 0.8500 | 0.7309 | 41.252 |
| p4_local_level | extra_trees | 0.50 | 0.1497 | 0.0154 | 0.06668467924368421 | 0.4470 | 0.1005 | 47.561 |
| p4_local_level | extra_trees | 0.75 | 0.3936 | 0.2276 | 0.4156151372378606 | 0.2775 | 0.0019 | 1.329 |
| p4_local_level | extra_trees | 0.90 | 0.1590 | 0.2522 | 0.24714756875084656 | 0.0893 | 0.0002 | 0.740 |
| p4_local_level | hist_gradient_boosting | 0.25 | 0.0633 | 0.0099 | 0.042055048240295316 | 0.6882 | 0.4446 | 86.442 |
| p4_local_level | hist_gradient_boosting | 0.50 | 0.1364 | 0.0122 | 0.06290651340992603 | 0.5084 | 0.1337 | 67.630 |
| p4_local_level | hist_gradient_boosting | 0.75 | 0.3439 | 0.0454 | 0.19025011753012996 | 0.4161 | 0.0225 | 14.264 |
| p4_local_level | hist_gradient_boosting | 0.90 | 0.4553 | 0.1749 | 0.3882789625611746 | 0.3777 | 0.0056 | 3.047 |
| p4_local_temporal | random_forest | 0.25 | 0.1029 | 0.0155 | 0.04885403367854952 | 0.6809 | 0.2571 | 54.009 |
| p4_local_temporal | random_forest | 0.50 | 0.3040 | 0.0412 | 0.13948928876102135 | 0.5441 | 0.0471 | 16.514 |
| p4_local_temporal | random_forest | 0.75 | 0.4695 | 0.2101 | 0.39280500582739025 | 0.4277 | 0.0096 | 4.282 |
| p4_local_temporal | random_forest | 0.90 | 0.4068 | 0.3109 | 0.40915704988156654 | 0.2872 | 0.0020 | 1.196 |
| p4_local_temporal | extra_trees | 0.25 | 0.0757 | 0.0146 | 0.040030151741228634 | 0.7261 | 0.3893 | 57.579 |
| p4_local_temporal | extra_trees | 0.50 | 0.3047 | 0.0507 | 0.14998999330827248 | 0.5082 | 0.0400 | 13.579 |
| p4_local_temporal | extra_trees | 0.75 | 0.4792 | 0.2453 | 0.43568010709417393 | 0.3821 | 0.0042 | 1.747 |
| p4_local_temporal | extra_trees | 0.90 | 0.3224 | 0.3372 | 0.3642223653998372 | 0.2083 | 0.0011 | 0.728 |
| p4_local_temporal | hist_gradient_boosting | 0.25 | 0.1128 | 0.0154 | 0.05254416475325976 | 0.6373 | 0.2152 | 54.178 |
| p4_local_temporal | hist_gradient_boosting | 0.50 | 0.2496 | 0.0259 | 0.10018451964221706 | 0.5557 | 0.0647 | 25.730 |
| p4_local_temporal | hist_gradient_boosting | 0.75 | 0.4495 | 0.0942 | 0.28787977917063795 | 0.5004 | 0.0182 | 7.432 |
| p4_local_temporal | hist_gradient_boosting | 0.90 | 0.5139 | 0.2635 | 0.4418764415133642 | 0.4545 | 0.0069 | 3.275 |
| global_level | random_forest | 0.25 | 0.2629 | 0.0456 | 0.1378528435172866 | 0.8067 | 0.1267 | 38.191 |
| global_level | random_forest | 0.50 | 0.5373 | 0.2902 | 0.4861546626057392 | 0.7235 | 0.0436 | 11.029 |
| global_level | random_forest | 0.75 | 0.5329 | 0.3321 | 0.5795126868311474 | 0.5081 | 0.0175 | 2.487 |
| global_level | random_forest | 0.90 | 0.2548 | 0.4007 | 0.3293511753270692 | 0.1626 | 0.0012 | 0.723 |
| global_level | extra_trees | 0.25 | 0.2696 | 0.0713 | 0.16943663229644107 | 0.7485 | 0.1034 | 15.180 |
| global_level | extra_trees | 0.50 | 0.5714 | 0.3737 | 0.5631616191300471 | 0.5847 | 0.0216 | 2.317 |
| global_level | extra_trees | 0.75 | 0.5306 | 0.4465 | 0.5802092546765151 | 0.3992 | 0.0022 | 0.694 |
| global_level | extra_trees | 0.90 | 0.2360 | 0.3939 | 0.2847073926489543 | 0.1397 | 0.0005 | 0.322 |
| global_level | hist_gradient_boosting | 0.25 | 0.3973 | 0.1341 | 0.26017054237844556 | 0.7267 | 0.0728 | 21.208 |
| global_level | hist_gradient_boosting | 0.50 | 0.5477 | 0.2719 | 0.4526266554539895 | 0.6876 | 0.0430 | 9.975 |
| global_level | hist_gradient_boosting | 0.75 | 0.5838 | 0.4324 | 0.5693005549460038 | 0.6355 | 0.0343 | 3.275 |
| global_level | hist_gradient_boosting | 0.90 | 0.5262 | 0.3752 | 0.5594431164248075 | 0.5238 | 0.0313 | 1.599 |
| global_temporal | random_forest | 0.25 | 0.3572 | 0.0558 | 0.1811083231266512 | 0.9261 | 0.1209 | 23.784 |
| global_temporal | random_forest | 0.50 | 0.5151 | 0.1941 | 0.36873436992962116 | 0.8786 | 0.0609 | 10.180 |
| global_temporal | random_forest | 0.75 | 0.6113 | 0.3390 | 0.49443562944748004 | 0.7656 | 0.0233 | 7.017 |
| global_temporal | random_forest | 0.90 | 0.6117 | 0.3625 | 0.6172722983833969 | 0.5419 | 0.0048 | 2.014 |
| global_temporal | extra_trees | 0.25 | 0.4108 | 0.0808 | 0.23256227421410997 | 0.9051 | 0.0850 | 18.330 |
| global_temporal | extra_trees | 0.50 | 0.6425 | 0.3204 | 0.5081161694397305 | 0.8395 | 0.0177 | 3.569 |
| global_temporal | extra_trees | 0.75 | 0.7166 | 0.4959 | 0.6715939127210991 | 0.7489 | 0.0070 | 1.003 |
| global_temporal | extra_trees | 0.90 | 0.6734 | 0.5149 | 0.6989706716283312 | 0.5886 | 0.0032 | 0.794 |
| global_temporal | hist_gradient_boosting | 0.25 | 0.5213 | 0.1714 | 0.36452572282685464 | 0.8677 | 0.0625 | 13.781 |
| global_temporal | hist_gradient_boosting | 0.50 | 0.5830 | 0.2235 | 0.4260293040581176 | 0.8371 | 0.0386 | 10.674 |
| global_temporal | hist_gradient_boosting | 0.75 | 0.6374 | 0.2829 | 0.5151314117207034 | 0.7897 | 0.0195 | 7.848 |
| global_temporal | hist_gradient_boosting | 0.90 | 0.6902 | 0.2970 | 0.5969670918540151 | 0.7267 | 0.0086 | 3.763 |

## Interpretation constraints

- Capture-level means and standard deviations are descriptive, not confidence intervals.
- P1/P2/P3 are process-specific tasks; P4 is a global task and must not be added to them as if the streams were disjoint.
- The five captures share one HIL testbed. Results do not establish external-site or production generalization.
- The threshold sweep is predeclared. Select an operating point using a separate validation policy, never by maximizing the outer held-out score.
