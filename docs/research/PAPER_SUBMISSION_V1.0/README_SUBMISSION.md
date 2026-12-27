# Paper submission package

This package is published in the repository at `docs/research/PAPER_SUBMISSION_V1.0/` and contains a venue-neutral two-author research manuscript by **Hamid Yarali and Hamed Yarali**, plus supplementary information for the HAI 21.03 / BATADAL evaluation study. Author-specific declarations remain subject to confirmation by both authors.

## Files

- `MANUSCRIPT_SUBMISSION_V1.0.md`: full manuscript source (venue-neutral, with author-side fields clearly marked).
- `COVER_LETTER_TEMPLATE_V1.0.md`: cover-letter starting point to complete after journal selection.
- `AUTHOR_FINALIZATION_CHECKLIST_V1.0.md`: author declarations, venue, licensing, and additional-validation items that need confirmation.
- `SUPPLEMENTARY_INFORMATION_V1.0.md`: detailed protocols, paired statistics and supplementary evidence.
- `references.bib`: BibTeX bibliography.
- `data/`: raw experiment result tables and reproducibly derived summary tables.
- `source_artifacts/`: original workflow output CSV/JSON/Markdown files and per-experiment manifests.
- `figures/`: editable SVG sources and 300-dpi PNG figures.
- `reproduce_results.py`: validates stored output files against manifests and regenerates derived CSV/JSON summaries. It does not retrain models.
- `build_paper_assets.py`: creates the journal-style Word document, PDF and reproduction archive from the source manuscript and figures.
- `requirements-paper.txt`: pinned Python dependencies for reproducing the tables, figures and paper assets.

## Reproduction

Run:

```bash
python reproduce_results.py --artifacts-root source_artifacts --output-dir data
python build_paper_assets.py --root .
```

Public raw datasets are intentionally not mirrored. The scripts rely on pinned upstream HAI and BATADAL versions and PIADE's Zenodo DOI, with checksums recorded in the original manifests. Licence note: HAI's README licence section states CC BY-SA 4.0 while its embedded dataset metadata says CC BY 4.0; the PIADE Zenodo record has no populated Rights field although a secondary catalogue reports CC BY 4.0. Confirm terms with dataset maintainers before redistribution; the repository only stores derived research outputs and experiment result artefacts, not the raw source datasets.

## Generated paper assets

`submission_assets/` contains the manuscript and supplementary information as DOCX and PDF, plus `Paper_Submission_Bundle_V1.0.zip`. The package also contains five PNG/SVG figure pairs, derived CSV tables, source experiment artifacts, manifests, and QA reports. The bibliography contains 16 numbered references (13 DOI-bearing entries). The PID/control-loop feature family is explicitly reused from Chahine and Noura (2026) [10], not claimed as novel; the new analysis is its supervised LOCO re-evaluation.

## Scientific limits

The five HAI captures originate from one HIL testbed. BATADAL is simulated. PIADE labels are operational states, not cyberattacks. This paper is an empirical evaluation of established baselines, not a new detector or production validation.

## Submission checklist

Before a journal submission, both authors must confirm the author order, substantive contributions/CRediT roles, accurate affiliation(s), corresponding e-mail, funding and conflict-of-interest declarations, and approve the exact submitted version. Select a target venue and apply its template. Arrange independent-site or additional public-dataset validation before making cross-plant generalization claims.
