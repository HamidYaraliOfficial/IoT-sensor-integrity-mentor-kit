from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from scripts.validate_v1_6_release import (
    ReleaseValidationError,
    validate_release,
)


ARCHIVE_NAMES = (
    "IoT_Sensor_Integrity_Deliverables_FA_v1.6.zip",
    "01_MENTOR_PACKAGE_FA_v1.6.zip",
    "02_PARTICIPANT_PACKAGE_FA_v1.6.zip",
)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


@pytest.fixture
def release_root(tmp_path: Path) -> Path:
    root = tmp_path
    payload = root / "sample_payload.txt"
    payload.write_text("v1.6 release payload\n", encoding="utf-8")

    archives: dict[str, dict[str, str | int]] = {}
    for name in ARCHIVE_NAMES:
        archive_path = root / name
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("package/readme.txt", f"{name}\n")
        with zipfile.ZipFile(archive_path) as archive:
            member_count = len(archive.infolist())
            assert archive.testzip() is None
        archives[name] = {
            "sha256": _sha(archive_path),
            "size_bytes": archive_path.stat().st_size,
            "member_count": member_count,
        }

    qa = {
        "version": "1.6",
        "pdf_count": 59,
        "pdf_pages": 500,
        "docx_count": 38,
        "pptx_count": 21,
        "checks": [{"file": "sample.pdf", "pages": 1, "issues": []}],
    }
    manifest = {
        "version": "1.6",
        "counts": {
            "pdf_count": 59,
            "pdf_pages": 500,
            "docx_count": 38,
            "pptx_count": 21,
        },
        "files": [
            {
                "path": payload.name,
                "bytes": payload.stat().st_size,
                "sha256": _sha(payload),
            }
        ],
    }
    role_manifest = {
        "version": "1.6",
        "archives": archives,
        "quality": {
            "all_zip_crc_checks": "PASS",
            "participant_answer_leak_scan": "PASS",
            "participant_mentor_path_scan": "PASS",
        },
    }
    _write_json(root / "QA_REPORT_FA_v1.6.json", qa)
    _write_json(root / "RELEASE_MANIFEST_FA_v1.6.json", manifest)
    _write_json(root / "ROLE_PACKAGE_MANIFEST_FA_v1.6.json", role_manifest)

    for name in (
        "README_FA_v1.6.md",
        "README_MENTOR_PACKAGE_FA_v1.6.md",
    ):
        (root / name).write_text("v1.6 test fixture\n", encoding="utf-8")

    checksum_lines = [
        f"{_sha(payload)}  {payload.name}",
        *[f"{archives[name]['sha256']}  {name}" for name in ARCHIVE_NAMES],
    ]
    (root / "SHA256SUMS.txt").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    (root / "ROLE_PACKAGE_SHA256.txt").write_text(
        "\n".join(f"{archives[name]['sha256']}  {name}" for name in ARCHIVE_NAMES) + "\n",
        encoding="utf-8",
    )
    (root / "ZIP_SHA256.txt").write_text(
        f"{archives[ARCHIVE_NAMES[0]]['sha256']}  {ARCHIVE_NAMES[0]}\n",
        encoding="utf-8",
    )
    return root


def test_v1_6_release_validator_accepts_complete_fixture(release_root: Path) -> None:
    result = validate_release(release_root)
    assert result == {
        "manifest_files": 1,
        "checksum_entries": 8,
        "zip_archives": 3,
    }


def test_v1_6_release_validator_rejects_manifest_hash_mismatch(release_root: Path) -> None:
    payload = release_root / "sample_payload.txt"
    payload.write_text("tampered payload\n", encoding="utf-8")
    with pytest.raises(ReleaseValidationError, match="SHA-256 mismatch in SHA256SUMS.txt|Byte-size mismatch|Manifest SHA-256 mismatch"):
        validate_release(release_root)


def test_v1_6_release_validator_rejects_unsafe_manifest_path(release_root: Path) -> None:
    manifest_path = release_root / "RELEASE_MANIFEST_FA_v1.6.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"][0]["path"] = "../outside.txt"
    _write_json(manifest_path, manifest)
    with pytest.raises(ReleaseValidationError, match="Unsafe release path"):
        validate_release(release_root)


def test_v1_6_release_validator_rejects_qa_issue(release_root: Path) -> None:
    qa_path = release_root / "QA_REPORT_FA_v1.6.json"
    qa = json.loads(qa_path.read_text(encoding="utf-8"))
    qa["checks"][0]["issues"] = ["font substitution"]
    _write_json(qa_path, qa)
    with pytest.raises(ReleaseValidationError, match="PDF QA issue"):
        validate_release(release_root)


def test_v1_6_release_validator_rejects_archive_crc_failure(release_root: Path) -> None:
    archive_name = ARCHIVE_NAMES[0]
    archive_path = release_root / archive_name
    archive_path.write_bytes(b"not-a-zip")
    role_path = release_root / "ROLE_PACKAGE_MANIFEST_FA_v1.6.json"
    role = json.loads(role_path.read_text(encoding="utf-8"))
    role["archives"][archive_name]["size_bytes"] = archive_path.stat().st_size
    role["archives"][archive_name]["sha256"] = _sha(archive_path)
    _write_json(role_path, role)
    for checksum_name in ("SHA256SUMS.txt", "ROLE_PACKAGE_SHA256.txt", "ZIP_SHA256.txt"):
        checksum_path = release_root / checksum_name
        lines = checksum_path.read_text(encoding="utf-8").splitlines()
        checksum_path.write_text(
            "\n".join(
                f"{_sha(archive_path)}  {line.split(maxsplit=1)[1]}"
                if len(line.split(maxsplit=1)) == 2 and line.split(maxsplit=1)[1].lstrip("*").strip() == archive_name
                else line
                for line in lines
            ) + "\n",
            encoding="utf-8",
        )
    with pytest.raises(ReleaseValidationError, match="Invalid ZIP archive"):
        validate_release(release_root)
