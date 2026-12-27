from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "docs" / "research"
DRAFT = RESEARCH / "MANUSCRIPT_DRAFT.md"
EVIDENCE = RESEARCH / "MANUSCRIPT_EVIDENCE_AND_POSITIONING.md"
BIB = RESEARCH / "references.bib"
README = ROOT / "README.md"


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> int:
    for path in (DRAFT, EVIDENCE, BIB, README):
        if not path.is_file():
            fail(f"required manuscript file missing: {path.relative_to(ROOT)}")

    draft = DRAFT.read_text(encoding="utf-8")
    evidence = EVIDENCE.read_text(encoding="utf-8")
    bib = BIB.read_text(encoding="utf-8")
    readme = README.read_text(encoding="utf-8")

    required_draft_sections = (
        "## Proposed title",
        "## Abstract",
        "## 1. Introduction",
        "## 2. Related Work",
        "## 3. Datasets and Label Provenance",
        "## 4. Methods and Experimental Protocols",
        "## 5. Results",
        "## 6. Discussion",
        "## 7. Threats to Validity",
        "## 8. Reproducibility and Availability",
        "## 9. Conclusion",
        "## References",
    )
    for heading in required_draft_sections:
        if heading not in draft:
            fail(f"required section missing from manuscript draft: {heading}")

    required_evidence_sections = (
        "## Evidence map",
        "## HAI 21.03 evidence",
        "## BATADAL measured evidence",
        "## PIADE evidence and boundary",
        "## Related-work references",
        "## Statistical and reporting requirements",
    )
    for heading in required_evidence_sections:
        if heading not in evidence:
            fail(f"required section missing from evidence note: {heading}")

    for rel in (
        "docs/research/MANUSCRIPT_DRAFT.md",
        "docs/research/MANUSCRIPT_EVIDENCE_AND_POSITIONING.md",
        "docs/research/references.bib",
    ):
        if rel not in readme or not (ROOT / rel).is_file():
            fail(f"README link missing or broken: {rel}")

    cite_keys = re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", bib)
    if len(cite_keys) < 13:
        fail(f"expected at least thirteen BibTeX entries, found {len(cite_keys)}")
    if len(cite_keys) != len(set(cite_keys)):
        fail("duplicate BibTeX citation keys")
    dois = re.findall(r"\bdoi\s*=\s*\{([^}]+)\}", bib, flags=re.IGNORECASE)
    if len(dois) < 11:
        fail(f"expected at least eleven DOI records, found {len(dois)}")

    for required in ("HAI", "BATADAL", "Always-Attack", "Always normal", "PIADE",
                     "TimeSeriesBench", "ICS-ADD", "cross-domain representation",
                     "Problem-Oriented Taxonomy", "Alarm-Budgeted Event-Level Evaluation", "production readiness", "independent physical"):
        if required.casefold() not in draft.casefold():
            fail(f"manuscript draft must disclose: {required}")
    for required in ("target FPR", "FP observations / 1,000 normal hours", "cross-plant",
                     "confidence interval"):
        if required.casefold() not in evidence.casefold():
            fail(f"evidence note must disclose: {required}")

    if "51846912538" in draft or "17872541446" in draft:
        fail("manuscript contains superseded BATADAL run/artifact identifiers")
    if "51849763923" not in draft:
        fail("manuscript must cite the final BATADAL positive-control run")

    print("Manuscript file validation passed")
    print(f"BibTeX entries: {len(cite_keys)}")
    print(f"DOI records: {len(dois)}")
    print(f"Draft characters: {len(draft)}")
    print(f"Evidence-note characters: {len(evidence)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
