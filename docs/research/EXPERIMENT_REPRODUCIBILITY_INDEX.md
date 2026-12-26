# Experiment Reproducibility and Provenance Index

**Repository:** `HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit`  
**Paper package:** `docs/research/PAPER_SUBMISSION_V1.0/`  
**Audit snapshot:** 26 December 2026

This register connects each retained result group to its public dataset, source revision, GitHub Actions run/artifact and in-repository manifest. Artifact manifests and listed result files are validated by byte size and SHA-256. Rebuilding derived tables does not retrain models.

| Experiment | Dataset | Source branch / exact head for retained artifact | Actions run | Artifact ID |
|---|---|---|---:|---:|
| HAI supervised complete-capture LOCO | HAI 21.03 | `research/hai-capture-loco-supervised-2026-12-25` / `d0bce555965bc095877c487e98c1fa58056d475b32e4ac218ad9b10c73abf5ab` | 51846644495 | 17873060660 |
| HAI normal-only multivariate calibration | HAI 21.03 | `research/hai-multivariate-ablation-2026-12-25` / `3ed3aa712e72cd8311bab0c75c47c317ea8315fd7e58d41d07b10655c603f9c6` | 51843837035 | 17871830509 |
| HAI temporal-context LOCO | HAI 21.03 | `research/hai-temporal-context-loco-2026-12-26` / `f21caf5123fb36b62b537bd82719abbca6ffbd91a4790e8c3640fb36826211ab` | 51915630566 | 17899877106 |
| HAI PID-inspired LOCO | HAI 21.03 | `research/hai-physics-informed-loco-2026-12-26` / `094c7729e2c9a38127b10e2e2ea77a6ee6c96088e8b008296b7e71f51800dbff` | 51915415790 | 17901280803 |
| HAI chronological within-capture | HAI 21.03 | `research/hai-chronological-forward-2026-12-26` / `7a62944faa52ee4f9c7b90743ab1baca93a4d07086fbeb335d9433054fdc58d0` | 51913664064 | 17898349972 |
| HAI random within-capture diagnostic | HAI 21.03 | `research/hai-random-split-diagnostic-2026-12-26` / `70fd83449ff39c4a023e5e9ca5eeb791bd5a35fcb7dd5e8ad49a62259f72cfdb` | 51910127796 | 17897780938 |
| BATADAL normal-only calibration transfer | BATADAL | `research/batadal-independent-benchmark-2026-12-25` / `cf546fa435b89d9d4ebd5ef4791d282b9bd8da3ca3ffb06ecac515cfb2ec1502` | 51849763923 | 17872783137 |
| PIADE cross-device operational-integrity evaluation | PIADE 1.0 | `research/piade-public-benchmark-2026-12-25` / `fb384c047dd8848bbdb83c4eb1c1f8654218fae6d93ea545109a68474e4659e7` | 51817697066 | 17863907316 |

## Pinned dataset provenance

- **HAI 21.03:** `2a814cebc9a66b06c9e5cd545e2d72e65d383737`. Train1 provides the normal reference; test1–test5 are held out and scored after predictions are frozen. All five target captures derive from one HIL testbed.
- **BATADAL:** public mirror commit `f3cc2dcd519af5015f4e2bf58091bd26cfeddf6f`; the 2,089-hour target has 43 telemetry channels and seven official attack windows. Test labels are reconstructed after predictions are frozen using the official event timetable and checked against the pinned mirror's ATT_FLAG.
- **PIADE 1.0:** DOI [10.5281/zenodo.7071747](https://doi.org/10.5281/zenodo.7071747); 429,394 production-interval records across five packaging machines. Labels are downtime/performance-loss, not malicious cyberattacks.

## Evidence locations

- Original Actions artifacts, local CSV/JSON/Markdown results and per-experiment manifests: `PAPER_SUBMISSION_V1.0/source_artifacts/`.
- Actions artifact metadata: `PAPER_SUBMISSION_V1.0/manifests/`.
- Derived tables: `PAPER_SUBMISSION_V1.0/data/`.
- Figure sources and rendered images: `PAPER_SUBMISSION_V1.0/figures/`.
- Reproduction utility and QA: `PAPER_SUBMISSION_V1.0/reproduce_results.py`, `PAPER_SUBMISSION_V1.0/qa/`.

## Reproduction boundary

`reproduce_results.py` validates original result artifacts against byte-size and SHA-256 manifests, then rebuilds derived summaries. It does not train models or regenerate original predictions. Full retraining requires the pinned public datasets, matching code, dependencies and the experiment runners under `experiments/scripts/`.

## Scientific boundaries

- Random within-capture results are diagnostic, not the primary generalization estimate.
- Chronological within-capture, complete-capture LOCO and normal-only calibration are separate protocols; do not pool their scores.
- The five HAI target captures are not five independent physical sites.
- BATADAL is simulated SCADA.
- PIADE operational labels are not cyberattack ground truth.
- Paired tests over five captures are exploratory, not population-level confirmation.
