from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from scripts.validate_release_rights import (
    PACKAGE_NAME,
    RELEASE_ARCHIVES,
    REQUIRED_REVIEW_AREAS,
    RightsApprovalError,
    validate_rights_approval,
)


ACTOR = "HamidYaraliOfficial"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


@pytest.fixture
def release_fixture(tmp_path: Path, monkeypatch):
    monkeypatch.setattr("scripts.validate_release_rights.ROOT", tmp_path)
    evidence_root = tmp_path / "docs" / "rights-evidence"
    evidence_root.mkdir(parents=True)
    for area in REQUIRED_REVIEW_AREAS:
        (evidence_root / f"{area}.md").write_text(
            f"Rights-holder evidence for {area}\\n", encoding="utf-8"
        )
    root = tmp_path / "files"
    root.mkdir()
    approval_path = tmp_path / "RIGHTS_APPROVAL_FA_v1.6.json"

    package_hashes: dict[str, str] = {}
    manifest_archives: dict[str, dict] = {}
    checksum_lines: list[str] = []
    zip_checksum_line = ""

    for filename in RELEASE_ARCHIVES:
        archive = root / filename
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("payload/readme.txt", f"v1.6 release {filename}")
        digest = _sha(archive)
        package_hashes[filename] = digest
        manifest_archives[filename] = {
            "sha256": digest,
            "size_bytes": archive.stat().st_size,
            "member_count": 1,
        }
        checksum_lines.append(f"{digest}  {filename}")
        if filename == PACKAGE_NAME:
            zip_checksum_line = f"{digest}  {filename}"

    (root / "ZIP_SHA256.txt").write_text(zip_checksum_line + "\n", encoding="utf-8")
    (root / "ROLE_PACKAGE_SHA256.txt").write_text(
        "\n".join(checksum_lines) + "\n", encoding="utf-8"
    )
    _write_json(
        root / "ROLE_PACKAGE_MANIFEST_FA_v1.6.json",
        {"version": "1.6", "archives": manifest_archives},
    )

    review_scope = {
        area: {
            "confirmed": True,
            "evidence": [f"docs/rights-evidence/{area}.md"],
        }
        for area in REQUIRED_REVIEW_AREAS
    }
    approval = {
        "schema_version": 1,
        "release_version": "1.6",
        "status": "approved",
        "packages": [
            {"filename": filename, "sha256": package_hashes[filename]}
            for filename in RELEASE_ARCHIVES
        ],
        "approved_by": {
            "name": "Rights Holder",
            "role": "Project Rights Holder",
            "github_username": ACTOR,
        },
        "approved_at": "2026-12-24T18:00:00+01:00",
        "approval_statement": (
            "I confirm that I reviewed all three exact v1.6 archives identified by "
            "their recorded SHA-256 values and verified the rights and evidence for "
            "every listed scope."
        ),
        "review_scope": review_scope,
    }
    _write_json(approval_path, approval)
    return root, approval_path, approval, package_hashes


def test_rights_gate_accepts_exact_signoff_for_all_three_archives(release_fixture) -> None:
    root, approval_path, _, package_hashes = release_fixture
    result = validate_rights_approval(root, approval_path, ACTOR)

    assert result["status"] == "approved"
    assert result["package_count"] == 3
    assert {item["filename"]: item["sha256"] for item in result["packages"]} == package_hashes
    assert result["approved_by_github"] == ACTOR
    assert result["reviewed_scope_items"] == len(REQUIRED_REVIEW_AREAS)


def test_rights_gate_rejects_pending_template(release_fixture) -> None:
    root, approval_path, approval, _ = release_fixture
    approval["status"] = "pending"
    _write_json(approval_path, approval)

    with pytest.raises(RightsApprovalError, match="status must be 'approved'"):
        validate_rights_approval(root, approval_path, ACTOR)


def test_rights_gate_rejects_different_workflow_actor(release_fixture) -> None:
    root, approval_path, _, _ = release_fixture

    with pytest.raises(RightsApprovalError, match="Approval actor mismatch"):
        validate_rights_approval(root, approval_path, "different-reviewer")


def test_rights_gate_rejects_package_hash_mismatch(release_fixture) -> None:
    root, approval_path, approval, _ = release_fixture
    approval["packages"][0]["sha256"] = "0" * 64
    _write_json(approval_path, approval)

    with pytest.raises(RightsApprovalError, match="package hash mismatch"):
        validate_rights_approval(root, approval_path, ACTOR)


def test_rights_gate_requires_exactly_all_three_archives(release_fixture) -> None:
    root, approval_path, approval, _ = release_fixture
    approval["packages"].pop()
    _write_json(approval_path, approval)

    with pytest.raises(RightsApprovalError, match="exactly all three"):
        validate_rights_approval(root, approval_path, ACTOR)


def test_rights_gate_rejects_unconfirmed_scope(release_fixture) -> None:
    root, approval_path, approval, _ = release_fixture
    approval["review_scope"][REQUIRED_REVIEW_AREAS[0]]["confirmed"] = False
    _write_json(approval_path, approval)

    with pytest.raises(RightsApprovalError, match="not confirmed"):
        validate_rights_approval(root, approval_path, ACTOR)


def test_rights_gate_requires_evidence_for_every_scope_area(release_fixture) -> None:
    root, approval_path, approval, _ = release_fixture
    approval["review_scope"][REQUIRED_REVIEW_AREAS[0]]["evidence"] = []
    _write_json(approval_path, approval)

    with pytest.raises(RightsApprovalError, match="evidence references are missing"):
        validate_rights_approval(root, approval_path, ACTOR)


def test_rights_gate_rejects_nonexistent_repository_evidence(release_fixture) -> None:
    root, approval_path, approval, _ = release_fixture
    approval["review_scope"][REQUIRED_REVIEW_AREAS[0]]["evidence"] = [
        "docs/rights-evidence/does-not-exist.md"
    ]
    _write_json(approval_path, approval)

    with pytest.raises(RightsApprovalError, match="Evidence file does not exist"):
        validate_rights_approval(root, approval_path, ACTOR)


def test_rights_gate_rejects_http_evidence_url(release_fixture) -> None:
    root, approval_path, approval, _ = release_fixture
    approval["review_scope"][REQUIRED_REVIEW_AREAS[0]]["evidence"] = [
        "http://example.org/license"
    ]
    _write_json(approval_path, approval)

    with pytest.raises(RightsApprovalError, match="must use HTTPS"):
        validate_rights_approval(root, approval_path, ACTOR)


def test_rights_gate_requires_timezone_aware_approval_time(release_fixture) -> None:
    root, approval_path, approval, _ = release_fixture
    approval["approved_at"] = "2026-12-24T18:00:00"
    _write_json(approval_path, approval)

    with pytest.raises(RightsApprovalError, match="must include a timezone"):
        validate_rights_approval(root, approval_path, ACTOR)


def test_rights_gate_rejects_disagreement_between_checksum_sources(release_fixture) -> None:
    root, approval_path, _, _ = release_fixture
    mentor = RELEASE_ARCHIVES[1]
    lines = (root / "ROLE_PACKAGE_SHA256.txt").read_text(encoding="utf-8").splitlines()
    lines = [f"{'0' * 64}  {mentor}" if line.endswith(mentor) else line for line in lines]
    (root / "ROLE_PACKAGE_SHA256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    with pytest.raises(RightsApprovalError, match="package hash mismatch"):
        validate_rights_approval(root, approval_path, ACTOR)


def test_rights_gate_rejects_missing_approval_record(release_fixture) -> None:
    root, approval_path, _, _ = release_fixture
    approval_path.unlink()

    with pytest.raises(RightsApprovalError, match="Unable to read valid approval JSON"):
        validate_rights_approval(root, approval_path, ACTOR)
