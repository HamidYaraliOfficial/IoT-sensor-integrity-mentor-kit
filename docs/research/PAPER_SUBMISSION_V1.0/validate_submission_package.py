#!/usr/bin/env python3
"""Pre-submission structural, citation, figure and artifact validation."""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANUSCRIPT = ROOT / "MANUSCRIPT_SUBMISSION_V1.0.md"
SUPPLEMENT = ROOT / "SUPPLEMENTARY_INFORMATION_V1.0.md"
BIB = ROOT / "references.bib"


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> int:
    for p in (MANUSCRIPT, SUPPLEMENT, BIB, ROOT / "reproduce_results.py", ROOT / "build_figures.py", ROOT / "build_paper_assets.py"):
        if not p.is_file():
            fail(f"required file missing: {p.relative_to(ROOT)}")

    manuscript = MANUSCRIPT.read_text(encoding="utf-8")
    supplement = SUPPLEMENT.read_text(encoding="utf-8")
    bib = BIB.read_text(encoding="utf-8")
    if any(ord(c) < 32 and c not in "\n\r\t" for c in manuscript + supplement + bib):
        fail("control character detected in manuscript, supplementary material or BibTeX")

    headings = [
        "## Abstract", "## 1. Introduction", "## 2. Related work",
        "## 3. Datasets and label provenance", "## 4. Methods", "## 5. Results",
        "## 6. Discussion", "## 7. Threats to validity",
        "## 8. Reproducibility and data availability", "## 9. Conclusions",
        "## Declarations", "## References",
    ]
    for h in headings:
        if h not in manuscript:
            fail(f"required section missing: {h}")

    words = len(re.findall(r"\b[\w.-]+\b", manuscript))
    if words < 6000:
        fail(f"main manuscript unexpectedly short: {words} words")
    if manuscript.count("Complementary work on cross-domain representation learning") != 1:
        fail("duplicate or missing cross-domain related-work positioning")

    bib_keys = re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", bib)
    if len(bib_keys) != 16 or len(set(bib_keys)) != len(bib_keys):
        fail(f"expected 16 unique BibTeX entries, found {len(bib_keys)}")
    doi_count = len(re.findall(r"\bdoi\s*=\s*\{[^}]+\}", bib, flags=re.I))
    if doi_count < 13:
        fail(f"too few DOI records in BibTeX: {doi_count}")
    if "S{\\o}rb{\\o}" not in bib:
        fail("BibTeX name encoding for Sørbø is missing or malformed")

    refs_section = manuscript.split("## References", 1)[1]
    ref_numbers = {int(x) for x in re.findall(r"^\[(\d+)\]", refs_section, flags=re.M)}
    if ref_numbers != set(range(1, 17)):
        fail(f"expected numbered references 1-16, found {sorted(ref_numbers)}")
    used = {int(x) for x in re.findall(r"\[(\d+)(?:[-,]\d+)*\]", manuscript.split("## References", 1)[0])}
    if not used.issubset(ref_numbers):
        fail(f"citation number without bibliography entry: {sorted(used - ref_numbers)}")
    for needed in ("independent-site validation", "not a new detector", "not cyberattack", "always-attack", "point adjustment", "source-normal"):
        if needed.casefold() not in manuscript.casefold():
            fail(f"required scope disclosure missing: {needed}")
    if "A Problem-Oriented Taxonomy of Evaluation Metrics for Time Series Anomaly Detection" not in manuscript:
        fail("2026 metric taxonomy reference [16] is missing from the manuscript")
    if "yang2026problemoriented" not in bib:
        fail("2026 metric taxonomy BibTeX entry is missing")
    if "the third cross-loop feature" not in manuscript or "inflow/outflow" not in manuscript:
        fail("adapted PID feature-vector difference is not disclosed")
    if "P4 identifies an input process grouping" not in manuscript:
        fail("HAI P4 telemetry/label distinction is not disclosed")

    figures = sorted((ROOT / "figures").glob("Figure_*.png"))
    svgs = sorted((ROOT / "figures").glob("Figure_*.svg"))
    if len(figures) != 5 or len(svgs) != 5:
        fail(f"expected five PNG and five SVG figures; found {len(figures)} PNG, {len(svgs)} SVG")
    for f in figures + svgs:
        if f.stat().st_size < 5000:
            fail(f"figure file is suspiciously small: {f.name}")
        if f.suffix == ".png" and f.name not in manuscript:
            fail(f"figure not cited in manuscript: {f.name}")

    result = ROOT / "data" / "REPRODUCED_RESULTS.json"
    if not result.is_file():
        fail("reproduced result summary missing; run reproduce_results.py first")
    data = json.loads(result.read_text(encoding="utf-8"))
    if data.get("validation", {}).get("manifest_files_verified") != 48:
        fail("reproduction manifest validation did not pass")

    # Verify all result and manifest JSON are parseable.
    for p in (ROOT / "source_artifacts").rglob("*.json"):
        json.loads(p.read_text(encoding="utf-8"))

    print("Submission package validation passed")
    print(f"Main manuscript word count: {words}")
    print(f"BibTeX entries / DOI entries: {len(bib_keys)} / {doi_count}")
    print(f"Figures: {len(figures)} PNG + {len(svgs)} SVG")
    print(f"Manifest-listed result files independently verified: {data['validation']['manifest_files_verified']}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
