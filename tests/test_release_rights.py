from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from scripts.validate_release_rights import (
    PACKAGE_NAME,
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
def release_fixture(tmp_path: Path):
    root = tmp_path / "files"
    root.mkdir()
    approval_path = tmp_path / "RIGHTS_APPROVAL_FA_v1.6.json"

    archive = root / PACKAGE_NAME
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("payload/readme.txt", "v1.6 release")
    digest = _sha(archive)

    (root / "ZIP_SHA256.txt").write_text(f"{digest}  {PACKAGE_NAME}\n", encoding="utf-8")
    (root / "ROLE_PACKAGE_SHA256.txt").write_text(
        f"{digest}  {PACKAGE_NAME}\n", encoding="utf-8"
    )
    _write_json(
        root / "ROLE_PACKAGE_MANIFEST_FA_v1.6.json",
        {
            "version": "1.6",
            "archives": {
                PACKAGE_NAME: {
                    "sha256": digest,
                    "size_bytes": archive.stat().st_size,
                    "member_count": 1,
                }
            },
        },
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
        "package": {"filename": PACKAGE_NAME, "sha256": digest},
        "approved_by": {
            "name": "Rights Holder",
            "role": "Project Rights Holder",
            "github_username": ACTOR,
        },
        "approved_at": "2026-12-24T18:00:00+01:00",
        "approval_statement": (
            "I confirm that I reviewed the exact v1.6 archive identified by the "
            "recorded SHA-256 and verified the rights and evidence for every listed scope."
        ),
        "review_scope": review_scope,
    }
    _write_json(approval_path, approval)
    return root, approval_path, approval, digest


def test_rights_gate_accepts_exact_signed_off_package(release_fixture) -> None:
    root, approval_path, _, digest = release_fixture
    result = validate_rights_approval(root, approval_path, ACTOR)

    assert result["status"] == "approved"
    assert result["sha256"] == digest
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
    approval["package"]["sha256"] = "0" * 64
    _write_json(approval_path, approval)

    with pytest.raises(RightsApprovalError, match="package hash mismatch"):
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


def test_rights_gate_requires_timezone_aware_approval_time(release_fixture) -> None:
    root, approval_path, approval, _ = release_fixture
    approval["approved_at"] = "2026-12-24T18:00:00"
    _write_json(approval_path, approval)

    with pytest.raises(RightsApprovalError, match="must include a timezone"):
        validate_rights_approval(root, approval_path, ACTOR)


def test_rights_gate_rejects_disagreement_between_checksum_sources(release_fixture) -> None:
    root, approval_path, _, _ = release_fixture
    (root / "ROLE_PACKAGE_SHA256.txt").write_text(
        f"{'0' * 64}  {PACKAGE_NAME}\n", encoding="utf-8"
    )

    with pytest.raises(RightsApprovalError, match="package hash mismatch"):
        validate_rights_approval(root, approval_path, ACTOR)


def test_rights_gate_rejects_missing_approval_record(release_fixture) -> None:
    root, approval_path, _, _ = release_fixture
    approval_path.unlink()

    with pytest.raises(RightsApprovalError, match="Unable to read valid approval JSON"):
        validate_rights_approval(root, approval_path, ACTOR)
