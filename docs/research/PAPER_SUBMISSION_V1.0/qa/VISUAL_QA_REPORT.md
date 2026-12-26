# Visual and file-quality review

**Review date:** 26 December 2026  
**Scope:** final manuscript and supplementary information build, version 1.0.

## Document rendering

- Main manuscript: 13 A4 pages in DOCX and PDF.
- Supplementary information: 2 A4 pages in DOCX and PDF.
- Every page was rendered and reviewed from the DOCX and the exported PDF.
- No blank pages, missing page text, broken image links, clipped page margins, or detached table-cell contents were observed.
- Three main-manuscript tables and two supplementary tables render as Word tables with visible grid lines and repeated header rows.
- Five main figures are embedded at publication-resolution PNG (300 dpi); corresponding editable SVG sources are retained.
- Page headers and page-number fields render throughout the documents.

## Reproduction and integrity

- Eight original GitHub Actions artifact archives were extracted and checked for ZIP integrity.
- Eight experiment manifests and 48 manifest-listed output files were independently verified by byte size and SHA-256.
- The reproduction utility rebuilt 16 derived CSV/JSON tables without retraining models or regenerating predictions.
- The submission-package validator passed: 15 unique BibTeX entries, 12 DOI entries, all required manuscript sections, five figures and all 48 verified output files.
- PDF text validation found extractable text on every page; manuscript and supplement PDF page counts were 13 and 2 respectively.

## Known author-side completion items

The manuscript remains venue-neutral. Before submission, the author must insert a verified current affiliation and corresponding e-mail, confirm contributions/funding/conflict declarations, select a target journal and apply its exact style. Dataset rights are not silently inferred: HAI's repository contains conflicting licence statements and PIADE's Zenodo Rights field is unpopulated, so redistribution terms require author/maintainer confirmation.

## Interpretation boundary

The review validates formatting, artifact integrity and reproducibility of reported derived tables. It does not constitute independent scientific peer review, an independent-plant validation, or a production acceptance test.

## Final rebuild verification

- Rebuilt after adding the repository package path to Section 8 and adding the author-side cover-letter/checklist files; manuscript remains 13 pages and supplementary information remains 2 pages.
- Re-rendered both DOCX files to page PNGs and both PDFs independently with PDFium/Poppler after the final text change.
- Rechecked the complete 13-page manuscript contact sheet and all page-level page PNGs for table integrity, figure placement, paragraph flow, footer/page numbering, and clipping. The supplementary document's 2 pages were also reviewed.
- The final Word/PDF builds preserve 3 main manuscript tables, 2 supplementary tables and 5 embedded main-text figures. Five editable SVG figure sources accompany the PNG figures.
