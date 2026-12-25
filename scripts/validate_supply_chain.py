"""Validate the generated SBOM and narrowly-scoped VEX exceptions."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts" / "supply-chain"
SBOM_PATH = ARTIFACTS / "iot-sensor-integrity.cdx.json"
AUDIT_PATH = ARTIFACTS / "pip-audit.json"
REQUIREMENTS_PATH = ARTIFACTS / "runtime-requirements.txt"
VEX_PATH = ROOT / "docs" / "security" / "vex_allowlist.json"
LICENSE_OVERRIDES_PATH = ROOT / "docs" / "security" / "sbom_license_overrides.json"


def validate_license_metadata(components: list[dict[str, Any]]) -> dict[str, Any]:
    """Resolve missing SBOM license fields only with exact, version-scoped evidence."""
    overrides_doc = read_json(LICENSE_OVERRIDES_PATH)
    if overrides_doc.get("schema_version") != 1:
        raise SystemExit("Unsupported SBOM license override schema version")
    raw_overrides = overrides_doc.get("overrides")
    if not isinstance(raw_overrides, list):
        raise SystemExit("SBOM license overrides must be an array")

    overrides: dict[str, dict[str, Any]] = {}
    for entry in raw_overrides:
        if not isinstance(entry, dict):
            raise SystemExit("Every SBOM license override must be an object")
        purl = str(entry.get("purl", "")).strip()
        name = str(entry.get("name", "")).strip().casefold()
        version = str(entry.get("version", "")).strip()
        license_id = str(entry.get("spdx_license_id", "")).strip()
        source_url = str(entry.get("source_url", "")).strip()
        artifact = entry.get("upstream_reference_artifact")
        if not all((purl, name, version, license_id, source_url)):
            raise SystemExit(f"Incomplete SBOM license override: {purl}")
        if purl in overrides:
            raise SystemExit(f"Duplicate SBOM license override: {purl}")
        if not re.fullmatch(r"[A-Za-z0-9.-]+", license_id):
            raise SystemExit(f"Invalid SPDX license identifier in override: {license_id}")
        if not source_url.startswith("https://pypi.org/project/"):
            raise SystemExit(f"License override must cite official PyPI metadata: {purl}")
        if not isinstance(artifact, dict):
            raise SystemExit(f"License override lacks upstream artifact evidence: {purl}")
        checksum = str(artifact.get("sha256", "")).strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", checksum):
            raise SystemExit(f"Invalid upstream reference SHA-256 for {purl}")
        if entry.get("provenance_available") is not False:
            raise SystemExit(f"Provenance status must remain explicit for {purl}")
        if not isinstance(entry.get("rationale"), str) or len(entry["rationale"].strip()) < 80:
            raise SystemExit(f"License override lacks a detailed rationale: {purl}")
        overrides[purl] = entry

    resolved: list[dict[str, str]] = []
    unresolved: list[dict[str, str]] = []
    used: set[str] = set()
    for component in components:
        licenses = component.get("licenses")
        if isinstance(licenses, list) and licenses:
            continue
        purl = str(component.get("purl", "")).strip()
        entry = overrides.get(purl)
        if entry is None:
            unresolved.append(
                {
                    "name": str(component.get("name", "")),
                    "version": str(component.get("version", "")),
                    "purl": purl,
                }
            )
            continue
        actual_name = str(component.get("name", "")).strip().casefold()
        actual_version = str(component.get("version", "")).strip()
        if actual_name != entry["name"] or actual_version != entry["version"]:
            raise SystemExit(
                f"SBOM license override identity mismatch for {purl}: "
                f"{actual_name}@{actual_version}"
            )
        used.add(purl)
        artifact = entry["upstream_reference_artifact"]
        resolved.append(
            {
                "name": actual_name,
                "version": actual_version,
                "purl": purl,
                "spdx_license_id": entry["spdx_license_id"],
                "source_url": entry["source_url"],
                "upstream_reference_filename": str(artifact.get("filename", "")),
                "upstream_reference_sha256": str(artifact["sha256"]).lower(),
                "provenance_available": "false",
            }
        )

    stale = sorted(set(overrides) - used)
    if stale:
        raise SystemExit(f"Unused or stale SBOM license overrides: {stale}")
    if unresolved:
        raise SystemExit(f"SBOM components missing license evidence: {unresolved}")

    return {
        "status": "passed_with_explicit_upstream_overrides" if resolved else "passed",
        "sbom_components": len(components),
        "components_with_license_metadata": len(components) - len(resolved),
        "components_resolved_by_version_scoped_override": resolved,
        "unresolved_missing_license_metadata": unresolved,
        "unused_overrides": stale,
    }


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Unable to read valid JSON from {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise SystemExit(f"Expected a JSON object in {path}")
    return value


def validate() -> dict[str, Any]:
    sbom = read_json(SBOM_PATH)
    audit = read_json(AUDIT_PATH)
    vex = read_json(VEX_PATH)
    requirements = [
        line.strip()
        for line in REQUIREMENTS_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]

    if sbom.get("bomFormat") != "CycloneDX" or sbom.get("specVersion") != "1.6":
        raise SystemExit("Expected a CycloneDX 1.6 SBOM")
    components = sbom.get("components")
    if not isinstance(components, list) or not components:
        raise SystemExit("SBOM contains no dependency components")

    license_report = validate_license_metadata(components)

    dependencies = audit.get("dependencies")
    if not isinstance(dependencies, list):
        raise SystemExit("pip-audit JSON must contain a dependencies array")
    if not requirements or any("==" not in item for item in requirements):
        raise SystemExit("All audited dependencies must be exact version pins")
    if len(dependencies) != len(requirements):
        raise SystemExit(
            "The number of audited distributions does not match the pinned dependency set"
        )

    entries = vex.get("exceptions")
    if not isinstance(entries, list):
        raise SystemExit("VEX exceptions must be an array")
    allowlist: dict[tuple[str, str, str], dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise SystemExit("Every VEX exception must be an object")
        key = (
            str(entry.get("package", "")).strip().casefold(),
            str(entry.get("version", "")).strip(),
            str(entry.get("id", "")).strip(),
        )
        if not all(key):
            raise SystemExit(f"Invalid VEX exception key: {key}")
        if key in allowlist:
            raise SystemExit(f"Duplicate VEX exception: {key}")
        if entry.get("status") != "not_affected":
            raise SystemExit(f"Unsupported VEX status for {key}")
        if entry.get("justification") != "vulnerable_code_not_in_execute_path":
            raise SystemExit(f"Unsupported VEX justification for {key}")
        if not isinstance(entry.get("rationale"), str) or len(entry["rationale"].strip()) < 80:
            raise SystemExit(f"VEX exception lacks a detailed rationale: {key}")
        if not isinstance(entry.get("references"), list) or not entry["references"]:
            raise SystemExit(f"VEX exception lacks references: {key}")
        try:
            expiry = date.fromisoformat(str(entry.get("expires_on", "")))
        except ValueError as exc:
            raise SystemExit(f"Invalid VEX expiry date for {key}") from exc
        if date.today() > expiry:
            raise SystemExit(f"Expired VEX exception: {key}")
        allowlist[key] = entry

    accepted: list[dict[str, Any]] = []
    unapproved: list[dict[str, str]] = []
    raw_vulnerability_count = 0
    for dependency in dependencies:
        package = str(dependency.get("name", "")).strip().casefold()
        version = str(dependency.get("version", "")).strip()
        for vulnerability in dependency.get("vulns", []):
            raw_vulnerability_count += 1
            vuln_id = str(vulnerability.get("id", "")).strip()
            key = (package, version, vuln_id)
            exception = allowlist.get(key)
            if exception is None:
                unapproved.append(
                    {"package": package, "version": version, "id": vuln_id}
                )
                continue
            accepted.append(
                {
                    "package": package,
                    "version": version,
                    "id": vuln_id,
                    "status": exception["status"],
                    "justification": exception["justification"],
                    "expires_on": exception["expires_on"],
                }
            )

    if unapproved:
        raise SystemExit(f"Unapproved dependency vulnerabilities: {unapproved}")

    # The VEX assessment is conditional on repository-managed execution paths
    # not using Pillow's vulnerable ImageMath operations. Include release builders,
    # which use Pillow to render QA contact sheets during document packaging.
    source_files = list((ROOT / "src").rglob("*.py"))
    source_files += list((ROOT / "dashboard").rglob("*.py"))
    source_files += list((ROOT / "docs" / "releases").rglob("*.py"))
    source_text = "\n".join(path.read_text(encoding="utf-8") for path in source_files)
    image_math_patterns = (
        r"from\s+PIL\s+import\s+[^#\n]*\bImageMath\b",
        r"import\s+PIL\.ImageMath",
        r"PIL\s*\.\s*ImageMath",
        r"\bImageMath\s*\.\s*(?:eval|unsafe_eval|lambda_eval)",
    )
    if any(re.search(pattern, source_text) for pattern in image_math_patterns):
        raise SystemExit(
            "Pillow VEX scope changed: repository-managed code now references ImageMath"
        )

    report = {
        "status": "passed_with_vex_assessments" if accepted else "passed",
        "sbom_spec_version": "1.6",
        "sbom_components": len(components),
        "audited_packages": len(dependencies),
        "raw_vulnerability_records": raw_vulnerability_count,
        "accepted_vex_assessments": accepted,
        "unapproved_findings": unapproved,
        "source_scope_checked": ["src/", "dashboard/", "docs/releases/**/"],
        "image_math_references_found": False,
    }
    report["license_metadata"] = license_report
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    (ARTIFACTS / "license-audit.json").write_text(
        json.dumps(license_report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (ARTIFACTS / "vex-assessment.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return report


if __name__ == "__main__":
    result = validate()
    print(f"SBOM components: {result['sbom_components']}")
    print(f"Third-party packages audited: {result['audited_packages']}")
    print(f"Raw vulnerability records: {result['raw_vulnerability_records']}")
    print(f"VEX-assessed findings: {len(result['accepted_vex_assessments'])}")
    print(f"Unapproved findings: {len(result['unapproved_findings'])}")
