# Experiment Reproducibility and Provenance Index

**Repository:** `HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit`  
**Paper package:** `docs/research/PAPER_SUBMISSION_V1.0/`  
**Audit snapshot:** 26 December 2026

This register connects each retained result group to its public dataset, the exact commit used by the GitHub Actions run that generated the retained artifact, the exact runner-file blob SHA from that commit, and the corresponding Actions run/artifact ID. These values are taken from the eight checked-in `*_github_artifact_metadata.json` files. A later branch head is not substituted for the historical workflow commit. Subsequent independent reruns are recorded separately in [EXPERIMENT_RERUN_VALIDATION_2026-12-26.md](EXPERIMENT_RERUN_VALIDATION_2026-12-26.md); they confirm results without rewriting historical source-artifact provenance.

| Experiment | Dataset | Exact workflow source commit (`workflow_run.head_sha`) | Runner file (source blob SHA) | Actions run | Artifact ID |
|---|---|---|---|---:|---:|
| HAI supervised complete-capture LOCO | HAI 21.03 | `764c2fc959874d8b1bd57dddd2db0506694cc363855428e8b98a269aaecd97ad` | `experiments/scripts/run_hai_capture_loco_supervised.py` · `1057221b77f3e70772270498991b0770f0dafd9a3aa7424596ca3af6e06f77a3` | 51846644495 | 17873060660 |
| HAI normal-only multivariate calibration | HAI 21.03 | `92c2f534bc2515bf2d9bebf9c7d27eabd80f69497086fb8e290ccf86c1b82c33` | `experiments/scripts/run_hai_feature_dimension_ablation.py` · `405d04a2cf09ae991d10be172480384566be61fac41345a3f0c203b47ad4377a` | 51843837035 | 17871830509 |
| HAI temporal-context LOCO | HAI 21.03 | `f21caf5123fb36b62b537bd82719abbca6ffbd91a4790e8c3640fb36826211ab` | `experiments/scripts/run_hai_temporal_context_loco.py` · `78e4791acd08a666be47666b2c5ac94ed871d39b94577aa4bd01c672c3b90316` | 51915630566 | 17899877106 |
| HAI PID-inspired LOCO | HAI 21.03 | `094c7729e2c9a38127b10e2e2ea77a6ee6c96088e8b008296b7e71f51800dbff` | `experiments/scripts/run_hai_physics_loco.py` · `6a5b0f8e0f33b05a4df643ee0909ffea85d86aed062500012476c08aea22111c` | 51915415790 | 17901280803 |
| HAI chronological within-capture | HAI 21.03 | `7a62944faa52ee4f9c7b90743ab1baca93a4d07086fbeb335d9433054fdc58d0` | `experiments/scripts/run_hai_chronological.py` · `9479f650a2f293224f8f1e4ef89a63703aaa3832760e7c7c4fa58328a9fc8889` | 51913664064 | 17898349972 |
| HAI random within-capture diagnostic | HAI 21.03 | `70fd83449ff39c4a023e5e9a5caeb791bd5a35fcb7dd5e8ad49a62259f72cfdb` | `experiments/scripts/run_hai_within_capture_random.py` · `a6cc1841b0f2d60057a60adfbaaf826cf021ca0823e0bb729faa0a6dce8f3263` | 51910127796 | 17897780938 |
| BATADAL normal-only calibration transfer | BATADAL | `f54a2a10178f1c98b372e12bc78d9a08ea40aef0373716eab00d7c1a7aa28362` | `experiments/scripts/run_batadal_benchmark.py` · `e3f6c61da8da996f608cb7ae25c6709609fdd6836771d2ce8a2499ac94142873` | 51849763923 | 17872783137 |
| PIADE cross-device operational-integrity evaluation | PIADE 1.0 | `5a89c822efdb68efcddf8bf40d8941c7f85e1c5ee137dfa7281bba305c65fda8` | `experiments/scripts/run_piade_public_benchmark.py` · `925330e6c23289b1445e39545378002242e59d447609f6cb5856c29ec4a7243d` | 51817697066 | 17863907316 |

## Pinned dataset provenance

- **HAI 21.03:** `2a814cebc9a66b06c9e5cd545e2d72e65d383737`. Train1 provides the normal reference; test1–test5 are held out and scored after predictions are frozen. All five target captures derive from one HIL testbed.
- **BATADAL:** public mirror commit `f3cc2dcd519af5015f4e2bf58091bd26cfeddf6f`; the 2,089-hour target has 43 telemetry channels and seven official attack windows. Test labels are reconstructed after predictions are frozen using the official event timetable and checked against the pinned mirror's ATT_FLAG.
- **PIADE 1.0:** DOI [10.5281/zenodo.7071747](https://doi.org/10.5281/zenodo.7071747); 429,394 production-interval records across five packaging machines. Labels are downtime/performance-loss, not malicious cyberattacks.

## Independent rerun validation

The full 26 December 2026 validation rerun register (run IDs, artifact IDs and SHA-256 digests, PID paired statistics, PIADE cross-device results, byte-for-byte reproducibility comparisons and CI status) is documented in [EXPERIMENT_RERUN_VALIDATION_2026-12-26.md](EXPERIMENT_RERUN_VALIDATION_2026-12-26.md).

## Evidence locations

- Original Actions artifacts, local CSV/JSON/Markdown results and per-experiment manifests: `PAPER_SUBMISSION_V1.0/source_artifacts/`.
- Actions artifact metadata: `PAPER_SUBMISSION_V1.0/manifests/`.
- Derived tables: `PAPER_SUBMISSION_V1.0/data/`.
- Figure sources and rendered images: `PAPER_SUBMISSION_V1.0/figures/`.
- Reproduction utility and QA: `PAPER_SUBMISSION_V1.0/reproduce_results.py`, `PAPER_SUBMISSION_V1.0/qa/`.

## Reproduction boundary

`reproduce_results.py` validates original result artifacts against byte-size and SHA-256 manifests, then rebuilds derived summaries. It does not train models or regenerate original predictions. Full retraining requires the pinned public datasets, the exact runner revisions listed above (available at their immutable commit URLs), dependencies and the public source datasets.

## Scientific boundaries

- Random within-capture results are diagnostic, not the primary generalization estimate.
- Chronological within-capture, complete-capture LOCO and normal-only calibration are separate protocols; do not pool their scores.
- The five HAI target captures are not five independent physical sites.
- BATADAL is simulated SCADA.
- PIADE operational labels are not cyberattack ground truth.
- Paired tests over five captures are exploratory, not population-level confirmation.
