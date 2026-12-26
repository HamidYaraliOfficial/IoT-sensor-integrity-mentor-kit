# Visual and file-quality review

**Review date:** 26 December 2026  
**Scope:** manuscript package v1.0 after scientific, reference, accessibility and pagination corrections.

## Document rendering and accessibility

- Main manuscript: 13 A4 pages in editable DOCX and searchable PDF.
- Supplementary information: 2 A4 pages in editable DOCX and searchable PDF.
- Every PDF page was rendered to PNG at 120 dpi. Full-page contact sheets are retained as `main_pdf_contact_sheet.png` and `supplement_pdf_contact_sheet.png`.
- Full-resolution inspection confirmed the result tables and figures are within the page margins; Table S4 remains a single complete table on page 2 of the supplement.
- All five manuscript figures have descriptive Word alternative text. DOCX accessibility audits reported zero high-, medium- or low-severity findings for both documents.
- Markdown page-break directives are converted to Word pagination and are not printed as raw comment text.
- Wide tables use fixed page-width layouts, repeating headers, and non-splitting rows. Page headers and dynamic page numbers render throughout.

## Reproduction and integrity

- Eight original GitHub Actions artifact archives are checked for ZIP integrity.
- Eight experiment manifests and 48 manifest-listed output files are independently verified by byte size and SHA-256.
- The reproduction utility rebuilds 16 derived CSV/JSON summaries from the retained experiment CSV outputs; it does not retrain models or regenerate predictions.
- The validator confirms 16 unique BibTeX entries, 13 DOI entries, all required manuscript sections, five figures and all 48 verified output files.
- Both PDFs have extractable text on every page and pass A4 page-geometry checks.

## Interpretation boundary

The review validates formatting, artifact integrity and reproducibility of reported derived tables. It does not constitute independent scientific peer review, independent-plant validation or a production acceptance test. Dataset rights are not silently inferred: HAI's repository contains conflicting licence statements and PIADE's Zenodo Rights field is unpopulated.

## Final author-side items

Before journal submission, the author must insert a verified current affiliation and corresponding-author e-mail, confirm contributions/funding/conflict declarations, select a target journal and apply its exact style. All authors must approve the final submitted version.
