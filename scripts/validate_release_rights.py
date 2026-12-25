#!/usr/bin/env python3
"""Fail-closed rights approval gate for the v1.6 public GitHub Release."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACKAGE_ROOT = ROOT / "docs" / "releases" / "v1.6" / "files"
DEFAULT_APPROVAL = ROOT / "docs" / "releases" / "v1.6" / "RIGHTS_APPROVAL_FA_v1.6.json"
PACKAGE_NAME = "IoT_Sensor_Integrity_Deliverables_FA_v1.6.zip"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
REQUIRED_REVIEW_AREAS = (
    "project_owned_code_and_generated_assets",
    "third_party_text_quotes_tables_and_standards",
    "official_scoring_and_competition_material",
    "fonts_images_icons_logos_and_trademarks",
    "datasets_sample_data_and_reproducibility_artifacts",
    "font_embedding_subsetting_and_distribution_terms",
    "license_notices_and_attributions",
    "redistributable_contents_of_all_three_archives",
)


class RightsApprovalError(ValueError):
    """Raised when public-release rights evidence is missing or inconsistent."""


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RightsApprovalError(f"Unable to read valid approval JSON: {path}") from exc
    if not isinstance(value, dict):
        raise RightsApprovalError("Rights approval JSON root must be an object")
    return value


def _sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _manifest_hash(path: Path, expected_name: str) -> str:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        raise RightsApprovalError(f"Unable to read checksum file: {path.name}") from exc

    matches: list[str] = []
    for line in lines:
        if not line.strip():
            continue
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            raise RightsApprovalError(f"Malformed checksum entry in {path.name}")
        digest, filename = parts
        filename = filename.lstrip("*").strip()
        if not SHA256_RE.fullmatch(digest.lower()):
            raise RightsApprovalError(f"Invalid SHA-256 entry in {path.name}")
        if filename == expected_name:
            matches.append(digest.lower())

    if len(matches) != 1:
        raise RightsApprovalError(
            f"{path.name} must contain exactly one entry for {expected_name}; "
            f"found {len(matches)}"
        )
    return matches[0]


def validate_rights_approval(
    package_root: Path = DEFAULT_PACKAGE_ROOT,
    approval_path: Path = DEFAULT_APPROVAL,
    expected_approver: str = "",
) -> dict[str, Any]:
    """Validate owner sign-off, scope evidence, actor identity, and exact package hash."""
    expected_approver = expected_approver.strip()
    if not expected_approver:
        raise RightsApprovalError("Expected GitHub workflow actor is required")

    package_root = package_root.resolve()
    approval = _read_json(approval_path)

    if approval.get("schema_version") != 1 or approval.get("release_version") != "1.6":
        raise RightsApprovalError("Unsupported rights approval schema or release version")
    if approval.get("status") != "approved":
        raise RightsApprovalError(
            "Public release is blocked: rights approval status must be 'approved'"
        )

    approver = approval.get("approved_by")
    if not isinstance(approver, dict):
        raise RightsApprovalError("Rights approval must identify the approver")
    name = str(approver.get("name", "")).strip()
    role = str(approver.get("role", "")).strip()
    username = str(approver.get("github_username", "")).strip()
    if not name or not role or not username:
        raise RightsApprovalError("Approver name, role, and GitHub username are required")
    if username.casefold() != expected_approver.casefold():
        raise RightsApprovalError(
            "Approval actor mismatch: the recorded approver must be the account "
            "that dispatched this workflow"
        )

    approved_at = approval.get("approved_at")
    if not isinstance(approved_at, str) or not approved_at.strip():
        raise RightsApprovalError("An ISO-8601 approval timestamp is required")
    try:
        approval_time = datetime.fromisoformat(approved_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise RightsApprovalError("Invalid ISO-8601 approval timestamp") from exc
    if approval_time.tzinfo is None or approval_time.utcoffset() is None:
        raise RightsApprovalError("Approval timestamp must include a timezone offset")

    statement = approval.get("approval_statement")
    if not isinstance(statement, str) or len(statement.strip()) < 80:
        raise RightsApprovalError("A detailed rights-holder approval statement is required")

    scope = approval.get("review_scope")
    if not isinstance(scope, dict):
        raise RightsApprovalError("Rights review scope is missing")
    for area in REQUIRED_REVIEW_AREAS:
        item = scope.get(area)
        if not isinstance(item, dict) or item.get("confirmed") is not True:
            raise RightsApprovalError(f"Rights review is not confirmed: {area}")
        evidence = item.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            raise RightsApprovalError(f"Rights evidence references are missing: {area}")
        for reference in evidence:
            if not isinstance(reference, str) or not reference.strip():
                raise RightsApprovalError(f"Invalid evidence reference for {area}")
            value = reference.strip()
            if value.startswith(("http://", "https://")):
                if not value.startswith("https://"):
                    raise RightsApprovalError(f"Evidence URL must use HTTPS: {area}")
            elif value.startswith(("/", "\\")) or ".." in Path(value).parts:
                raise RightsApprovalError(f"Evidence path must remain repository-relative: {area}")

    recorded_package = approval.get("package")
    if not isinstance(recorded_package, dict):
        raise RightsApprovalError("Approved package identity is missing")
    if recorded_package.get("filename") != PACKAGE_NAME:
        raise RightsApprovalError("Rights approval is for a different release archive")
    recorded_hash = str(recorded_package.get("sha256", "")).strip().lower()
    if not SHA256_RE.fullmatch(recorded_hash):
        raise RightsApprovalError("Approved package SHA-256 is invalid")

    archive_path = package_root / PACKAGE_NAME
    if not archive_path.is_file():
        raise RightsApprovalError(f"Release archive is missing: {PACKAGE_NAME}")

    zip_hash = _manifest_hash(package_root / "ZIP_SHA256.txt", PACKAGE_NAME)
    role_hash = _manifest_hash(package_root / "ROLE_PACKAGE_SHA256.txt", PACKAGE_NAME)
    role_manifest = _read_json(package_root / "ROLE_PACKAGE_MANIFEST_FA_v1.6.json")
    archives = role_manifest.get("archives")
    metadata = archives.get(PACKAGE_NAME) if isinstance(archives, dict) else None
    if not isinstance(metadata, dict):
        raise RightsApprovalError("Role package manifest lacks the main release archive")
    role_manifest_hash = str(metadata.get("sha256", "")).strip().lower()

    actual_hash = _sha256(archive_path)
    expected_hashes = {
        "approval_record": recorded_hash,
        "ZIP_SHA256.txt": zip_hash,
        "ROLE_PACKAGE_SHA256.txt": role_hash,
        "ROLE_PACKAGE_MANIFEST_FA_v1.6.json": role_manifest_hash,
        "actual_archive": actual_hash,
    }
    if any(not SHA256_RE.fullmatch(value) for value in expected_hashes.values()):
        raise RightsApprovalError("A release archive hash source is missing or malformed")
    if len(set(expected_hashes.values())) != 1:
        raise RightsApprovalError(
            "Rights approval package hash mismatch: " + json.dumps(expected_hashes, sort_keys=True)
        )

    return {
        "status": "approved",
        "release_version": "1.6",
        "package": PACKAGE_NAME,
        "sha256": actual_hash,
        "approved_by": name,
        "approved_by_role": role,
        "approved_by_github": username,
        "approved_at": approved_at,
        "reviewed_scope_items": len(REQUIRED_REVIEW_AREAS),
        "evidence_references": sum(
            len(scope[area]["evidence"]) for area in REQUIRED_REVIEW_AREAS
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fail-closed rights-holder approval check for public v1.6 release."
    )
    parser.add_argument("--package-root", type=Path, default=DEFAULT_PACKAGE_ROOT)
    parser.add_argument("--approval-file", type=Path, default=DEFAULT_APPROVAL)
    parser.add_argument("--expected-approver", required=True)
    args = parser.parse_args(argv)
    try:
        result = validate_rights_approval(
            package_root=args.package_root,
            approval_path=args.approval_file,
            expected_approver=args.expected_approver,
        )
    except RightsApprovalError as exc:
        print(f"RIGHTS APPROVAL FAILED: {exc}", file=sys.stderr)
        return 1
    print(
        "RIGHTS APPROVAL PASSED: "
        f"{result['package']} sha256={result['sha256']} "
        f"approved_by={result['approved_by_github']} "
        f"scope_items={result['reviewed_scope_items']} "
        f"evidence_refs={result['evidence_references']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
