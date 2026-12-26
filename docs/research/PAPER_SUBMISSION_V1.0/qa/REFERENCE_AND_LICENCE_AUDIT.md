# Reference and dataset-rights audit

**Audit date:** 26 December 2026

## Bibliography

- The manuscript contains 15 numbered references and the BibTeX file contains 15 unique entries.
- 12 entries contain DOI metadata.
- HAI 21.03 citation [1] was checked against the CSET 2021 paper record: CSET '21, 9 August 2021, pages 36–40, DOI 10.1145/3474718.3474719.
- The 2026 physics-informed reference [10] was checked against the current MDPI version of record: *Future Internet*, 18(6), 308, published 6 June 2026, DOI 10.3390/fi18060308.
- The alarm-budgeted evaluation [12] was checked against its 2026 IEEE Access bibliographic record: volume 14, pages 17585–17609, DOI 10.1109/ACCESS.2026.3659034.
- The 2026 metric taxonomy [7] was checked against *Neurocomputing*, volume 701, article 134547, 7 November 2026, DOI 10.1016/j.neucom.2026.134547.
- BATADAL dataset [2,15] citations were checked against the official data page, which describes the one-year normal Training Dataset 1 and the unlabeled three-month Test Dataset.
- PIADE [11] was checked against Zenodo record 10.5281/zenodo.7071747 (five machines, 429,394 production intervals).

## Licence and redistribution findings

1. **HAI 21.03:** the official GitHub README's License section states CC BY-SA 4.0, while the repository's embedded Dataset Metadata block lists CC BY 4.0. The manuscript discloses this conflict and does not assume which notice governs the dataset files. Confirm with HAI maintainers before redistribution.
2. **PIADE 1.0:** the Zenodo record has an unpopulated Rights field. A secondary dataset catalogue reports CC BY 4.0. The manuscript records this discrepancy and recommends confirmation from the authors before redistribution.
3. **BATADAL:** the official competition page publishes the data links and states CC BY 4.0 site terms; those site terms should not be assumed to override any separate file-specific terms. The manuscript links to the official source and does not redistribute the source data.

The repository package contains code, derived result tables, plots, experiment result artifacts, manifests and manuscript assets. It does not rehost the original HAI, BATADAL or PIADE raw datasets.
