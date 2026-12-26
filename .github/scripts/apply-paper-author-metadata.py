#!/usr/bin/env python3
"""Apply verified two-author metadata to the regenerated submission sources."""
from __future__ import annotations
import argparse
from pathlib import Path

def replace_once(path: Path, old: str, new: str) -> None:
    content = path.read_text(encoding="utf-8")
    if new in content:
        return
    if old not in content:
        raise SystemExit(f"Expected source block not found in {path.name}; refusing an unsafe edit.")
    path.write_text(content.replace(old, new, 1), encoding="utf-8")

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    root = parser.parse_args().root.resolve()

    manuscript = root / "MANUSCRIPT_SUBMISSION_V1.0.md"
    old_metadata = """**Manuscript version:** 1.0 (26 December 2026)  
**Article type:** Original research / reproducible empirical evaluation  
**Author:** Hamid Yarali  
**Affiliation:** [Insert current institutional affiliation before submission]  
**Corresponding author:** [Insert corresponding e-mail before submission]  
**Target journal:** To be selected; this is a venue-neutral manuscript draft."""
    new_metadata = """**Manuscript version:** 1.0 (26 December 2026)  
**Article type:** Original research / reproducible empirical evaluation  
**Authors:** Hamid Yarali¹; Hamed Yarali²  
**Affiliations:** ¹ [Verify Hamid Yarali's current institutional affiliation]; ² [Verify Hamed Yarali's current institutional affiliation]. If both authors share one affiliation, use a single shared affiliation.  
**Corresponding author:** Hamid Yarali — [Insert and verify corresponding e-mail before submission]  
**Target journal:** To be selected; this is a venue-neutral manuscript draft."""
    replace_once(manuscript, old_metadata, new_metadata)

    old_declarations = """**Author contributions:** [Confirm author contributions and any additional contributors before submission.]  
**Funding:** [Confirm funding status before submission.]  
**Institutional review:** Not applicable to the public, de-identified benchmark data used here; confirm journal requirements.  
**Data availability:** Public source datasets and pinned experiment outputs are identified in Section 8; raw datasets are not rehosted.  
**Code availability:** Experiment scripts, result tables, manifests, figures and paper-generation sources are included in the repository branch accompanying this manuscript.  
**Competing interests:** [Author to confirm before submission.]  
**Acknowledgements:** [Add only if appropriate and with permission.]"""
    new_declarations = """**Author contributions (CRediT):** [Hamid Yarali and Hamed Yarali must jointly confirm each author's substantive contributions and allocate only the CRediT roles actually performed; no role allocation is inferred in this draft.]  
**Funding:** [Both authors must confirm funding status; list funders and grant numbers if applicable, or state that no external funding was received only after confirmation.]  
**Institutional review:** Not applicable to this study of existing public benchmark datasets; confirm the target journal's required wording.  
**Data availability:** Public source datasets and pinned experiment outputs are identified in Section 8; raw datasets are not rehosted.  
**Code availability:** Experiment scripts, result tables, manifests, figures and paper-generation sources are included in the repository branch accompanying this manuscript.  
**Competing interests:** [Each author must disclose relevant interests; state that none exist only after confirmation by both authors.]  
**Acknowledgements:** [Both authors must approve acknowledgements; include only contributors who consent, or state none after confirmation.]  
**Author approval:** Both authors must review and approve the exact final version before submission.  
**AI-assisted tools disclosure:** Check the selected journal's current policy and accurately disclose any applicable use of AI-assisted tools in writing, analysis, coding or figure preparation."""
    replace_once(manuscript, old_declarations, new_declarations)

    supplement = root / "SUPPLEMENTARY_INFORMATION_V1.0.md"
    old_supplement_head = """**For:** Protocol Sensitivity and Event-Level Reliability in Industrial Telemetry Anomaly Detection: A Reproducible Evaluation of HAI 21.03 and BATADAL  
**Version:** 1.0 (26 December 2026)"""
    new_supplement_head = """**For:** Protocol Sensitivity and Event-Level Reliability in Industrial Telemetry Anomaly Detection: A Reproducible Evaluation of HAI 21.03 and BATADAL  
**Authors:** Hamid Yarali; Hamed Yarali  
**Corresponding author:** Hamid Yarali — [Insert and verify corresponding e-mail before submission]  
**Version:** 1.0 (26 December 2026)"""
    replace_once(supplement, old_supplement_head, new_supplement_head)

    # The current public Zenodo record explicitly lists CC BY 4.0 in its Rights
    # section. Keep the archived paper source, supplement, checklist and audit
    # aligned with the live primary record; do not rely on an older page scrape
    # or a secondary catalogue.
    old_piadeline = "The Zenodo record does not expose a populated Rights field; a secondary data catalogue reports CC BY 4.0, so the exact redistribution terms should be confirmed with the dataset authors."
    new_piadeline = "The Zenodo record's Rights section lists Creative Commons Attribution 4.0 International (CC BY 4.0) for this record (verified against the public record on 26 December 2026). This manuscript does not redistribute raw PIADE files; any later redistribution must comply with the published license and account for any separate third-party or file-specific restrictions."
    replace_once(manuscript, old_piadeline, new_piadeline)

    old_piadeline2 = "The PIADE Zenodo record's Rights field is not populated, although a secondary catalogue reports CC BY 4.0 [11]; obtain confirmation from the authors before redistribution."
    new_piadeline2 = "The PIADE Zenodo record's Rights section lists CC BY 4.0 [11]. Attribute the dataset and check for any separate third-party or file-specific restrictions before redistribution. This repository does not rehost raw PIADE files."
    replace_once(manuscript, old_piadeline2, new_piadeline2)

    old_supp_row = "| PIADE 1.0 | Zenodo DOI `10.5281/zenodo.7071747`; published MD5 and SHA-256 verified | Zenodo Rights field is unpopulated; secondary catalogue reports CC BY 4.0. Confirm with authors before redistribution; operational impairment labels only. |"
    new_supp_row = "| PIADE 1.0 | Zenodo DOI `10.5281/zenodo.7071747`; published MD5 and SHA-256 verified | The Zenodo Rights section lists CC BY 4.0. Attribute the record and check any file-specific or third-party restrictions before redistribution; operational-impairment labels only. |"
    replace_once(supplement, old_supp_row, new_supp_row)

    old_supp_note = "The GitHub Actions workflows download the public inputs, verify file sizes, Git blob IDs or official checksums, and validate gzip integrity where applicable. Licence provenance is kept distinct from technical accessibility: the HAI repository contains conflicting licence statements, and the PIADE Zenodo record does not populate its Rights field; no raw dataset is redistributed in this package."
    new_supp_note = "The GitHub Actions workflows download the public inputs, verify file sizes, Git blob IDs or official checksums, and validate gzip integrity where applicable. Licence provenance is kept distinct from technical accessibility: the HAI repository contains conflicting licence statements, while the PIADE Zenodo record's Rights section lists CC BY 4.0; no raw dataset is redistributed in this package."
    replace_once(supplement, old_supp_note, new_supp_note)

    checklist = root / "AUTHOR_FINALIZATION_CHECKLIST_V1.0.md"
    old_checklist_rights = "- [ ] Confirm PIADE redistribution terms with the dataset authors before redistributing source data. The Zenodo Rights field is not populated. The repository does not include raw PIADE data."
    new_checklist_rights = "- [ ] Before redistributing PIADE source files, confirm that the published CC BY 4.0 terms cover the intended files and check for any third-party/file-specific restrictions. The current Zenodo Rights section lists CC BY 4.0; the repository does not include raw PIADE data."
    replace_once(checklist, old_checklist_rights, new_checklist_rights)

    audit = root / "qa" / "REFERENCE_AND_LICENCE_AUDIT.md"
    old_audit_fact = "- PIADE [11] was checked against Zenodo record 10.5281/zenodo.7071747. Its record documents five packaging machines and the two public CSV files; its Rights field is unpopulated."
    new_audit_fact = "- PIADE [11] was checked against the live Zenodo record 10.5281/zenodo.7071747. The record documents five packaging machines and two public CSV files; its Rights section explicitly lists Creative Commons Attribution 4.0 International (CC BY 4.0) (verified 26 December 2026)."
    replace_once(audit, old_audit_fact, new_audit_fact)
    old_audit_decision = "2. **PIADE 1.0:** the Zenodo Rights field is unpopulated. A secondary dataset catalogue reports CC BY 4.0, but that is not treated as authoritative licensing evidence. Confirm with the dataset authors before redistribution."
    new_audit_decision = "2. **PIADE 1.0:** the primary Zenodo Rights section lists CC BY 4.0. The package does not rehost raw PIADE files; any redistribution must preserve attribution and check for file-specific or third-party restrictions."
    replace_once(audit, old_audit_decision, new_audit_decision)


    checklist = root / "AUTHOR_FINALIZATION_CHECKLIST_V1.0.md"
    old_checklist_top = """# Author-side finalization checklist

This research and typesetting package is complete as a venue-neutral manuscript. The following items require author confirmation or a target journal and must not be inferred by an automated process.

## Required before journal submission

- [ ] Replace the institutional affiliation placeholder with the author's current, accurate affiliation. Do not imply an institutional appointment based solely on a degree.
- [ ] Add and verify the corresponding-author e-mail address.
- [ ] Confirm the author list and CRediT contribution statement. The present draft intentionally leaves this declaration for author confirmation."""
    new_checklist_top = """# Author-side finalization checklist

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
- [ ] Complete the CRediT contribution statement based on each author's actual work."""
    replace_once(checklist, old_checklist_top, new_checklist_top)

    cover = root / "COVER_LETTER_TEMPLATE_V1.0.md"
    old_cover_sentence = """Please consider our manuscript, **“Protocol Sensitivity and Event-Level Reliability in Industrial Telemetry Anomaly Detection: A Reproducible Evaluation of HAI 21.03 and BATADAL,”** for publication as an Original Research Article in [Journal name]."""
    new_cover_sentence = """Please consider our manuscript, **“Protocol Sensitivity and Event-Level Reliability in Industrial Telemetry Anomaly Detection: A Reproducible Evaluation of HAI 21.03 and BATADAL,”** by **Hamid Yarali and Hamed Yarali**, for publication as an Original Research Article in [Journal name]."""
    replace_once(cover, old_cover_sentence, new_cover_sentence)
    replace_once(cover, "[Corresponding author name]\n[Institutional affiliation]\n[Corresponding e-mail]", "Hamid Yarali (Corresponding Author)\n[Verified institutional affiliation]\n[Verified corresponding e-mail]")

    bt = chr(96)
    index = root / "PAPER_SUBMISSION_V1.0_INDEX.md"
    old_index_intro = "The full, reproducible submission package is stored at " + bt + "docs/research/PAPER_SUBMISSION_V1.0/" + bt + " in this repository branch."
    new_index_intro = "The full, reproducible submission package for **Hamid Yarali and Hamed Yarali** is stored at " + bt + "docs/research/PAPER_SUBMISSION_V1.0/" + bt + " in this repository branch. Author affiliations, CRediT roles, funding/conflict declarations and journal-specific requirements remain subject to confirmation by both authors."
    replace_once(index, old_index_intro, new_index_intro)
    replace_once(index, "Before submission, the author must complete the affiliation, corresponding e-mail, author-contribution, funding and competing-interest declarations and select a journal-specific template.", "Before submission, both authors must confirm authorship/order, accurate affiliation(s), CRediT roles, corresponding e-mail, funding and competing-interest declarations, author approval and the journal-specific template.")

    readme = root / "README_SUBMISSION.md"
    old_readme_intro = "This package is published in the repository at " + bt + "docs/research/PAPER_SUBMISSION_V1.0/" + bt + " and contains a venue-neutral research manuscript and supplementary information for the HAI 21.03 / BATADAL evaluation study."
    new_readme_intro = "This package is published in the repository at " + bt + "docs/research/PAPER_SUBMISSION_V1.0/" + bt + " and contains a venue-neutral two-author research manuscript by **Hamid Yarali and Hamed Yarali**, plus supplementary information for the HAI 21.03 / BATADAL evaluation study. Author-specific declarations remain subject to confirmation by both authors."
    replace_once(readme, old_readme_intro, new_readme_intro)
    replace_once(readme, "Before a journal submission, complete the author affiliation, corresponding e-mail, funding, conflict-of-interest and contribution declarations; select a target venue and apply its template; confirm that all co-authors approve the manuscript; and arrange independent-site or additional public dataset validation if making cross-plant generalization claims.", "Before a journal submission, both authors must confirm the author order, substantive contributions/CRediT roles, accurate affiliation(s), corresponding e-mail, funding and conflict-of-interest declarations, and approve the exact submitted version. Select a target venue and apply its template. Arrange independent-site or additional public-dataset validation before making cross-plant generalization claims.")

    builder = root / "build_paper_assets.py"
    builder_text = builder.read_text(encoding="utf-8")
    old_meta_predicate = 'stripped.startswith("**Article type:**") or stripped.startswith("**Author:**") or stripped.startswith("**Affiliation:**")'
    new_meta_predicate = 'stripped.startswith("**Article type:**") or stripped.startswith("**Author:**") or stripped.startswith("**Authors:**") or stripped.startswith("**Affiliation:**") or stripped.startswith("**Affiliations:**")'
    if new_meta_predicate not in builder_text:
        if old_meta_predicate not in builder_text:
            raise SystemExit("Author metadata formatting rule not found in build_paper_assets.py")
        builder.write_text(builder_text.replace(old_meta_predicate, new_meta_predicate, 1), encoding="utf-8")

    for path in (manuscript, supplement, checklist, cover, index, readme):
        content = path.read_text(encoding="utf-8")
        if "Hamid Yarali" not in content or "Hamed Yarali" not in content:
            raise SystemExit(f"Both authors must appear in {path.name}")

    first_20 = "\n".join(manuscript.read_text(encoding="utf-8").splitlines()[:20])
    if "**Author:** Hamid Yarali" in first_20:
        raise SystemExit("Stale single-author title-page metadata remains")

    audit_text = audit.read_text(encoding="utf-8")
    stale_rights_phrases = (
        "Rights field is unpopulated",
        "does not expose a populated Rights field",
        "does not populate its Rights field",
    )
    for path in (manuscript, supplement, checklist, audit):
        content = path.read_text(encoding="utf-8")
        if any(phrase in content for phrase in stale_rights_phrases):
            raise SystemExit(f"Stale PIADE rights wording remains in {path.name}")
    print("Two-author metadata and verified PIADE CC BY 4.0 record metadata applied; author declarations remain explicit.")

if __name__ == "__main__":
    main()
