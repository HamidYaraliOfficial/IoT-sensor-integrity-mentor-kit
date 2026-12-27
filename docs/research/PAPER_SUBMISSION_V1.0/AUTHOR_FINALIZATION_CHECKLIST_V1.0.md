# Author-side finalization checklist

This research and typesetting package is prepared as a venue-neutral two-author manuscript for **Hamid Yarali** and **Hamed Yarali**. The following declarations require confirmation by both authors or a target journal and must not be inferred by an automated process.

## Authorship confirmation

- [ ] Confirm that Hamed Yarali agrees to be listed as a co-author and meets the target journal's authorship criteria through a substantive contribution to the work.
- [ ] Confirm the author order and exact published spellings: Hamid Yarali (first author) and Hamed Yarali (second author).
- [ ] Confirm whether the authors share one affiliation or have separate affiliations; provide each institution, department, city and country accurately.
- [ ] Agree and verify the individual CRediT contribution roles. Do not assign roles based solely on author order or relationship.
- [ ] Obtain both authors' approval of the complete manuscript, supplementary information, author order and final submission.

## Required before journal submission

- [ ] Replace the institutional affiliation placeholders with the current, accurate affiliation(s) for both authors. Do not imply an institutional appointment based solely on a degree.
- [ ] Add and verify Hamid Yarali's corresponding-author e-mail address, or explicitly designate another corresponding author with that person's consent.
- [ ] Complete the CRediT contribution statement based on each author's actual work.
- [ ] Confirm funding status and provide grant numbers if applicable.
- [ ] Confirm competing-interest and acknowledgement declarations.
- [ ] Select a journal and apply its article structure, reference style, word/figure limits, graphical-abstract requirements, and submission declarations.
- [ ] Check the target journal's current policies on public benchmark data, AI-assisted writing disclosure, code/data availability, and preprints.
- [ ] Resolve HAI licence metadata conflict with the maintainers before redistributing any HAI-derived material subject to redistribution terms. The repository does not include raw HAI data.
- [ ] Before redistributing PIADE source files, confirm that the published CC BY 4.0 terms cover the intended files and check for any third-party/file-specific restrictions. The current Zenodo Rights section lists CC BY 4.0; the repository does not include raw PIADE data.
- [ ] Confirm the BATADAL dataset-file terms before redistribution. The repository does not include raw BATADAL data.
- [ ] Confirm that every author approves the final submitted version.

## Scientific checks already incorporated

- [x] Separate random within-capture, chronological within-capture, and leave-one-complete-capture-out HAI protocols.
- [x] Separate supervised HAI, normal-only HAI/BATADAL, and PIADE operational-impairment evidence.
- [x] Preserve unadjusted predictions and disclose event-metric/eventization definitions.
- [x] Report point, event, eTaPR, false-alarm burden, and detection delay where available.
- [x] Report paired capture-level tests with small-sample limitations; avoid population-level confidence claims.
- [x] Disclose that all five HAI captures originate from one HIL-based testbed.
- [x] Disclose that BATADAL is simulated and PIADE labels are not cyberattack ground truth.
- [x] Attribute the reused 34-feature HAI control-loop template to Chahine and Noura (2026); distinguish the present supervised LOCO analysis from their Isolation-Forest/MaxZ point-adjusted study.
- [x] Add and verify the 2026 problem-oriented metric taxonomy as reference [16].
- [x] Pin datasets and retain output manifests and checksum-verified artifacts.
- [x] Validate manuscript sections, BibTeX uniqueness, DOI coverage, figures, PDF text extraction, and DOCX/PDF page layouts.

## Recommended additional research (not represented as completed)

- Independent physical-site or independently collected testbed validation.
- Additional labelled ICS dataset with compatible process-level semantics and a predeclared transfer protocol.
- Repeated stochastic training seeds at model level (the capture-level paired comparisons are not multi-seed model uncertainty estimates).
- A predeclared, operator-defined alert workload policy and sensitivity to eventization settings.
- Hardware-specific latency, throughput, memory, failover and operator-workload tests before any deployment claim.
