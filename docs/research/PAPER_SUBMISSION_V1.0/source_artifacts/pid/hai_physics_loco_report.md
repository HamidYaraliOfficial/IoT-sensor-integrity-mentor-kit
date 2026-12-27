# HAI 21.03 physics-informed feature LOCO ablation

Five-fold leave-one-complete-capture-out supervised evaluation using the publisher's global attack label.
The feature representation encodes available PID tracking errors, derivatives, valve mismatch, valve-mismatch derivatives, 15-s sensor liveness, three 60-s cross-loop correlations, and global freeze count.
HAI21 loops without setpoint and valve feedback signals retain only sensor-liveness; unavailable features are explicitly recorded as degenerate, not synthesized.

| Feature variant | Model | Threshold | Point F1 | Event F1 | eTaPR F1 | Recall | FPR | PR-AUC | ROC-AUC |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| physics_only | random_forest | 0.25 | 0.5703 | 0.1008 | 0.35616623531073915 | 0.7701 | 0.0205 | 0.6395 | 0.9202 |
| physics_only | random_forest | 0.50 | 0.6377 | 0.2597 | 0.5888047508785517 | 0.6147 | 0.0066 | 0.6395 | 0.9202 |
| physics_only | random_forest | 0.75 | 0.4914 | 0.2624 | 0.5437148462713227 | 0.3616 | 0.0020 | 0.6395 | 0.9202 |
| physics_only | random_forest | 0.90 | 0.2282 | 0.2736 | 0.4114083701941484 | 0.1310 | 0.0002 | 0.6395 | 0.9202 |
| physics_only | extra_trees | 0.25 | 0.2612 | 0.0274 | 0.10403924474160402 | 0.8261 | 0.1120 | 0.6365 | 0.9176 |
| physics_only | extra_trees | 0.50 | 0.6219 | 0.3221 | 0.5623117099820901 | 0.5964 | 0.0069 | 0.6365 | 0.9176 |
| physics_only | extra_trees | 0.75 | 0.5232 | 0.3362 | 0.5567983045824171 | 0.3854 | 0.0016 | 0.6365 | 0.9176 |
| physics_only | extra_trees | 0.90 | 0.1645 | 0.3150 | 0.30309949343822645 | 0.0902 | 0.0001 | 0.6365 | 0.9176 |
| physics_only | hist_gradient_boosting | 0.25 | 0.4184 | 0.0429 | 0.19660149562942505 | 0.7788 | 0.0480 | 0.6383 | 0.9047 |
| physics_only | hist_gradient_boosting | 0.50 | 0.5657 | 0.1076 | 0.3730721047696991 | 0.7302 | 0.0191 | 0.6383 | 0.9047 |
| physics_only | hist_gradient_boosting | 0.75 | 0.6435 | 0.1980 | 0.5386686362564974 | 0.6690 | 0.0086 | 0.6383 | 0.9047 |
| physics_only | hist_gradient_boosting | 0.90 | 0.6430 | 0.2587 | 0.6437885633598843 | 0.5787 | 0.0045 | 0.6383 | 0.9047 |
| global_temporal_only | random_forest | 0.25 | 0.5829 | 0.2388 | 0.4645345013608217 | 0.8360 | 0.0390 | 0.7349 | 0.9616 |
| global_temporal_only | random_forest | 0.50 | 0.6483 | 0.3361 | 0.5653973104265231 | 0.6839 | 0.0109 | 0.7349 | 0.9616 |
| global_temporal_only | random_forest | 0.75 | 0.5755 | 0.4431 | 0.6641216148869906 | 0.4549 | 0.0019 | 0.7349 | 0.9616 |
| global_temporal_only | random_forest | 0.90 | 0.2966 | 0.3335 | 0.4152450609213671 | 0.1881 | 0.0003 | 0.7349 | 0.9616 |
| global_temporal_only | extra_trees | 0.25 | 0.5658 | 0.1840 | 0.38126822939941224 | 0.8569 | 0.0354 | 0.7826 | 0.9595 |
| global_temporal_only | extra_trees | 0.50 | 0.7412 | 0.4323 | 0.7084021447046912 | 0.7558 | 0.0060 | 0.7826 | 0.9595 |
| global_temporal_only | extra_trees | 0.75 | 0.6417 | 0.4986 | 0.7139136531945413 | 0.5164 | 0.0017 | 0.7826 | 0.9595 |
| global_temporal_only | extra_trees | 0.90 | 0.3993 | 0.4041 | 0.49784027176246215 | 0.2662 | 0.0002 | 0.7826 | 0.9595 |
| global_temporal_only | hist_gradient_boosting | 0.25 | 0.5196 | 0.1445 | 0.32109874056770193 | 0.8278 | 0.0496 | 0.7571 | 0.9479 |
| global_temporal_only | hist_gradient_boosting | 0.50 | 0.6043 | 0.2119 | 0.4378293335206579 | 0.7762 | 0.0271 | 0.7571 | 0.9479 |
| global_temporal_only | hist_gradient_boosting | 0.75 | 0.6800 | 0.2787 | 0.5674788083967003 | 0.7254 | 0.0109 | 0.7571 | 0.9479 |
| global_temporal_only | hist_gradient_boosting | 0.90 | 0.7007 | 0.3190 | 0.6561467270309729 | 0.6365 | 0.0038 | 0.7571 | 0.9479 |
| global_temporal_plus_physics | random_forest | 0.25 | 0.5907 | 0.2283 | 0.44027484084566276 | 0.8464 | 0.0309 | 0.7463 | 0.9616 |
| global_temporal_plus_physics | random_forest | 0.50 | 0.6933 | 0.3340 | 0.5903207094237154 | 0.7367 | 0.0083 | 0.7463 | 0.9616 |
| global_temporal_plus_physics | random_forest | 0.75 | 0.6429 | 0.4640 | 0.7239492152977047 | 0.5336 | 0.0022 | 0.7463 | 0.9616 |
| global_temporal_plus_physics | random_forest | 0.90 | 0.3873 | 0.3697 | 0.47696090191673 | 0.2562 | 0.0004 | 0.7463 | 0.9616 |
| global_temporal_plus_physics | extra_trees | 0.25 | 0.6254 | 0.2381 | 0.4585818725876459 | 0.8574 | 0.0215 | 0.7819 | 0.9626 |
| global_temporal_plus_physics | extra_trees | 0.50 | 0.7317 | 0.4445 | 0.7123306025939047 | 0.7345 | 0.0056 | 0.7819 | 0.9626 |
| global_temporal_plus_physics | extra_trees | 0.75 | 0.6189 | 0.5034 | 0.7192156992527355 | 0.4930 | 0.0016 | 0.7819 | 0.9626 |
| global_temporal_plus_physics | extra_trees | 0.90 | 0.4108 | 0.4501 | 0.5462896290510473 | 0.2810 | 0.0001 | 0.7819 | 0.9626 |
| global_temporal_plus_physics | hist_gradient_boosting | 0.25 | 0.5112 | 0.1140 | 0.2801959335619754 | 0.8523 | 0.0479 | 0.7745 | 0.9549 |
| global_temporal_plus_physics | hist_gradient_boosting | 0.50 | 0.6112 | 0.2033 | 0.4229509340676138 | 0.8119 | 0.0251 | 0.7745 | 0.9549 |
| global_temporal_plus_physics | hist_gradient_boosting | 0.75 | 0.6856 | 0.3060 | 0.54436067809944 | 0.7622 | 0.0110 | 0.7745 | 0.9549 |
| global_temporal_plus_physics | hist_gradient_boosting | 0.90 | 0.7288 | 0.3075 | 0.6624369004970991 | 0.6972 | 0.0044 | 0.7745 | 0.9549 |

## Protocol boundaries

- Four complete target captures train; the fifth is held out in each fold.
- Imputation and ANOVA feature selection are fitted only on outer-training captures.
- The test capture is used for prediction and final scoring only.
- The experiment is supervised and within one HIL-based testbed; it is not cross-plant validation.
- The published 2026 PID-feature paper reports PA-F1 on a different protocol. Its PA-F1 must not be compared numerically with the Point-F1/Event-F1/eTaPR metrics here.
