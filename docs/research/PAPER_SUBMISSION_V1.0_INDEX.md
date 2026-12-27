# Paper Submission Package v1.0

A complete, reproducible, venue-neutral manuscript package is generated under `docs/research/PAPER_SUBMISSION_V1.0/` by the companion GitHub Actions workflow.

## Deliverables

- `submission_assets/Paper_Manuscript_V1.0.docx` and `.pdf`: main manuscript.
- `submission_assets/Paper_Supplementary_Information_V1.0.docx` and `.pdf`: supplementary methods, experiment lineage and results.
- `submission_assets/Paper_Submission_Bundle_V1.0.zip`: source, derived data, figures, manifests and documents.
- `MANUSCRIPT_SUBMISSION_V1.0.md` and `SUPPLEMENTARY_INFORMATION_V1.0.md`: editable Markdown source.
- `figures/`: five publication-resolution PNGs and five SVG source figures.
- `data/`: derived CSV/JSON result tables and analysis-ready summaries.
- `source_artifacts/` and `manifests/`: original GitHub Actions experiment artifacts, manifests and provenance.
- `references.bib`: 15 BibTeX entries; `COVER_LETTER_TEMPLATE_V1.0.md` and `AUTHOR_FINALIZATION_CHECKLIST_V1.0.md`.
- Reproduction/build scripts: `reproduce_results.py`, `build_figures.py`, `build_paper_assets.py`, `validate_submission_package.py`.
- `qa/`: package, reference/license and document build reports.

## Reproduction and quality gates

The workflow downloads the eight pinned research artifacts, verifies archive integrity, reproduces derived tables, regenerates figures and documents, validates output manifests, checks the DOCX structure, validates searchable A4 PDFs, renders every page for visual inspection, hashes final assets and commits the finished package to this branch.

## Scientific boundaries

This is a comparative evaluation of established baselines, not a new detector. HAI target captures originate from one HIL-based testbed and do not establish independent-plant generalization. BATADAL is a simulated C-Town water SCADA benchmark. PIADE labels operational downtime/performance-loss and is not included as cyberattack ground truth. The package does not rehost raw HAI, BATADAL or PIADE files; it preserves dataset version pins, provenance and experiment outputs instead.

## Author actions still required before journal submission

Complete the exact author affiliation, corresponding e-mail, contribution statement, funding declaration and competing-interest declaration. Select a target venue, apply its final template, check reference metadata against the publisher copy, and conduct final author proofreading. Independent-site field validation remains a scientific limitation, not an item that can be inferred from these benchmark results.
