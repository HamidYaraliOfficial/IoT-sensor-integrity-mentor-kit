# Reference and dataset-rights audit

**Audit date:** 26 December 2026

## Bibliography

- The manuscript contains 16 numbered references; the BibTeX file contains 16 unique entries, 13 of which carry DOI metadata.
- Reference [1] was checked against the CSET 2021 record: CSET '21, 9 August 2021, pages 36–40, DOI 10.1145/3474718.3474719.
- Reference [7] is Sørbø and Ruocco's 2024 taxonomy in *Data Mining and Knowledge Discovery*, vol. 38, no. 3, pp. 1027–1068, DOI 10.1007/s10618-023-00988-8. It is not the 2026 Neurocomputing paper.
- Reference [10] was checked against the MDPI version of record: Chahine and Noura, *Future Internet*, 18(6), 308, published 6 June 2026, DOI 10.3390/fi18060308. The manuscript explicitly distinguishes its adapted 34-dimensional control-loop vector from the published vector: this study substitutes a 60-s inflow/outflow correlation for the published pump-power/flow energy-balance deviation.
- Reference [12] was checked against the DOI resolver, which redirects to IEEE Xplore document 11366648, and independent bibliographic records identifying Vahid Heydari and Kofi Nyarko, *IEEE Access*, vol. 14, pp. 17585–17609, 2026, DOI 10.1109/ACCESS.2026.3659034.
- Reference [16] was checked against the publisher/ScienceDirect record: Kaixiang Yang, Jiarong Liu, Yupeng Song, Shuanghua Yang and Yujue Zhou, *Neurocomputing*, vol. 701, article 134547, 7 November 2026, DOI 10.1016/j.neucom.2026.134547.
- Reference [6] was checked against the MDPI and PubMed records: *Sensors*, 23(3), 1310, published 23 January 2023, DOI 10.3390/s23031310.
- Reference [8] was checked against IEEE Xplore and DBLP: ISSRE 2024, pp. 61–72, DOI 10.1109/ISSRE62328.2024.00017.
- BATADAL references [2,15] point to the paper and official data page, which distinguishes the one-year normal Training Dataset 1 from the released test set without native row-wise labels.
- PIADE [11] was checked against the live Zenodo record 10.5281/zenodo.7071747. The record documents five packaging machines and two public CSV files; its Rights section explicitly lists Creative Commons Attribution 4.0 International (CC BY 4.0) (verified 26 December 2026).

## Licence and redistribution findings

1. **HAI 21.03:** the official HAI GitHub README states CC BY-SA 4.0, while the repository's embedded Dataset Metadata block lists CC BY 4.0. The manuscript discloses this conflict and does not assume which notice governs the dataset files. Confirm with maintainers before redistributing source data.
2. **PIADE 1.0:** the primary Zenodo Rights section lists CC BY 4.0. The package does not rehost raw PIADE files; any redistribution must preserve attribution and check for file-specific or third-party restrictions.
3. **BATADAL:** the official competition page publishes the data links and states CC BY 4.0 site terms; those site terms should not be assumed to override any separate file-specific terms. The repository links to the official source and does not redistribute raw data.

The repository package contains code, derived result tables, plots, experiment result artifacts, manifests and manuscript assets. It does not rehost the original HAI, BATADAL or PIADE raw datasets.

## Verification limits

Bibliographic identifiers and publisher metadata were checked online on 26 December 2026. This is not a full systematic literature review, plagiarism check, or independent editorial verification. The corresponding author should recheck citation format against the selected journal's style before submission.
