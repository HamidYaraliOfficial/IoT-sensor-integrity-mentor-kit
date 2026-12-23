#!/usr/bin/env python3
"""Validate the committed v1.6 release payload before creating a GitHub Release.

This validator uses only the Python standard library so it can run in local
release workflows and GitHub Actions without installing project extras.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any


EXPECTED_COUNTS = {
    "pdf_count": 59,
    "pdf_pages": 500,
    "docx_count": 38,
    "pptx_count": 21,
}
CHECKSUM_FILES = (
    "SHA256SUMS.txt",
    "ROLE_PACKAGE_SHA256.txt",
    "ZIP_SHA256.txt",
)
REQUIRED_ASSETS = (
    "IoT_Sensor_Integrity_Deliverables_FA_v1.6.zip",
    "01_MENTOR_PACKAGE_FA_v1.6.zip",
    "02_PARTICIPANT_PACKAGE_FA_v1.6.zip",
    "QA_REPORT_FA_v1.6.json",
    "RELEASE_MANIFEST_FA_v1.6.json",
    "ROLE_PACKAGE_MANIFEST_FA_v1.6.json",
    "SHA256SUMS.txt",
    "ZIP_SHA256.txt",
    "ROLE_PACKAGE_SHA256.txt",
    "README_FA_v1.6.md",
    "README_MENTOR_PACKAGE_FA_v1.6.md",
)
SHA256_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")


class ReleaseValidationError(ValueError):
    """Raised when a v1.6 release asset fails an integrity check."""


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ReleaseValidationError(f"Unable to read valid JSON: {path.name}") from exc
    if not isinstance(value, dict):
        raise ReleaseValidationError(f"JSON root must be an object: {path.name}")
    return value


def _safe_file(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative.strip():
        raise ReleaseValidationError("Release paths must be non-empty strings")
    posix = PurePosixPath(relative)
    if posix.is_absolute() or ".." in posix.parts or "\\" in relative:
        raise ReleaseValidationError(f"Unsafe release path: {relative}")
    root_resolved = root.resolve()
    target = (root / Path(*posix.parts)).resolve()
    if not target.is_relative_to(root_resolved):
        raise ReleaseValidationError(f"Release path escapes package root: {relative}")
    if not target.is_file():
        raise ReleaseValidationError(f"Release file is missing: {relative}")
    return target


def _digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _verify_checksums(root: Path, checksum_name: str) -> int:
    checksum_path = _safe_file(root, checksum_name)
    verified = 0
    seen: set[str] = set()
    for line_number, line in enumerate(
        checksum_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line.strip():
            continue
        parts = line.split(maxsplit=1)
        if len(parts) != 2 or not SHA256_PATTERN.fullmatch(parts[0]):
            raise ReleaseValidationError(
                f"Malformed checksum entry in {checksum_name}:{line_number}"
            )
        expected, relative = parts[0].lower(), parts[1].lstrip("*").strip()
        if relative in seen:
            raise ReleaseValidationError(
                f"Duplicate checksum entry in {checksum_name}: {relative}"
            )
        seen.add(relative)
        target = _safe_file(root, relative)
        actual = _digest(target)
        if actual != expected:
            raise ReleaseValidationError(
                f"SHA-256 mismatch in {checksum_name}: {relative}"
            )
        verified += 1
    if verified == 0:
        raise ReleaseValidationError(f"Checksum file is empty: {checksum_name}")
    return verified


def _verify_manifest(root: Path, manifest: dict[str, Any]) -> int:
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        raise ReleaseValidationError("Release manifest must list files")
    seen: set[str] = set()
    for item in files:
        if not isinstance(item, dict):
            raise ReleaseValidationError("Manifest file entry must be an object")
        relative = item.get("path")
        expected_bytes = item.get("bytes")
        expected_hash = item.get("sha256")
        if relative in seen:
            raise ReleaseValidationError(f"Duplicate manifest path: {relative}")
        seen.add(relative)
        if isinstance(expected_bytes, bool) or not isinstance(expected_bytes, int):
            raise ReleaseValidationError(f"Invalid byte count in manifest: {relative}")
        if not isinstance(expected_hash, str) or not SHA256_PATTERN.fullmatch(expected_hash):
            raise ReleaseValidationError(f"Invalid SHA-256 in manifest: {relative}")
        target = _safe_file(root, relative)
        if target.stat().st_size != expected_bytes:
            raise ReleaseValidationError(f"Byte-size mismatch: {relative}")
        if _digest(target) != expected_hash.lower():
            raise ReleaseValidationError(f"Manifest SHA-256 mismatch: {relative}")
    return len(files)


def _verify_archives(root: Path, role_manifest: dict[str, Any]) -> int:
    archives = role_manifest.get("archives")
    if not isinstance(archives, dict):
        raise ReleaseValidationError("Role manifest must list package archives")
    expected_names = (
        "IoT_Sensor_Integrity_Deliverables_FA_v1.6.zip",
        "01_MENTOR_PACKAGE_FA_v1.6.zip",
        "02_PARTICIPANT_PACKAGE_FA_v1.6.zip",
    )
    for name in expected_names:
        metadata = archives.get(name)
        if not isinstance(metadata, dict):
            raise ReleaseValidationError(f"Archive metadata is missing: {name}")
        path = _safe_file(root, name)
        expected_size = metadata.get("size_bytes")
        expected_members = metadata.get("member_count")
        expected_hash = metadata.get("sha256")
        if isinstance(expected_size, bool) or not isinstance(expected_size, int):
            raise ReleaseValidationError(f"Invalid archive size: {name}")
        if path.stat().st_size != expected_size:
            raise ReleaseValidationError(f"Archive size mismatch: {name}")
        if not isinstance(expected_hash, str) or _digest(path) != expected_hash.lower():
            raise ReleaseValidationError(f"Archive SHA-256 mismatch: {name}")
        if isinstance(expected_members, bool) or not isinstance(expected_members, int):
            raise ReleaseValidationError(f"Invalid ZIP member count: {name}")
        try:
            with zipfile.ZipFile(path) as archive:
                if len(archive.infolist()) != expected_members:
                    raise ReleaseValidationError(f"ZIP member count mismatch: {name}")
                bad_member = archive.testzip()
                if bad_member is not None:
                    raise ReleaseValidationError(
                        f"ZIP CRC failure in {name}: {bad_member}"
                    )
        except zipfile.BadZipFile as exc:
            raise ReleaseValidationError(f"Invalid ZIP archive: {name}") from exc
    return len(expected_names)


def validate_release(root: Path) -> dict[str, int]:
    """Validate metadata, every manifest/checksum file and each ZIP archive."""
    root = root.resolve()
    qa = _load_json(_safe_file(root, "QA_REPORT_FA_v1.6.json"))
    manifest = _load_json(_safe_file(root, "RELEASE_MANIFEST_FA_v1.6.json"))
    role_manifest = _load_json(_safe_file(root, "ROLE_PACKAGE_MANIFEST_FA_v1.6.json"))

    if qa.get("version") != "1.6" or manifest.get("version") != "1.6":
        raise ReleaseValidationError("Release metadata version mismatch")

    for key, expected in EXPECTED_COUNTS.items():
        if qa.get(key) != expected:
            raise ReleaseValidationError(
                f"Unexpected QA value for {key}: {qa.get(key)!r}"
            )
        if manifest.get("counts", {}).get(key) != expected:
            raise ReleaseValidationError(
                f"Unexpected manifest value for {key}: "
                f"{manifest.get('counts', {}).get(key)!r}"
            )

    checks = qa.get("checks")
    if not isinstance(checks, list) or not checks:
        raise ReleaseValidationError("PDF QA checks are missing")
    for check in checks:
        if not isinstance(check, dict) or check.get("issues"):
            name = check.get("file", "<unknown>") if isinstance(check, dict) else "<unknown>"
            raise ReleaseValidationError(f"PDF QA issue: {name}")

    quality = role_manifest.get("quality", {})
    for key in (
        "all_zip_crc_checks",
        "participant_answer_leak_scan",
        "participant_mentor_path_scan",
    ):
        if quality.get(key) != "PASS":
            raise ReleaseValidationError(f"Role-package QA did not pass: {key}")

    verified_checksums = sum(
        _verify_checksums(root, checksum_name) for checksum_name in CHECKSUM_FILES
    )
    verified_manifest_files = _verify_manifest(root, manifest)
    verified_archives = _verify_archives(root, role_manifest)

    for name in REQUIRED_ASSETS:
        _safe_file(root, name)
    return {
        "manifest_files": verified_manifest_files,
        "checksum_entries": verified_checksums,
        "zip_archives": verified_archives,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate the committed IoT Sensor Integrity v1.6 release bundle."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path("docs/releases/v1.6/files"),
        help="Release files directory (default: docs/releases/v1.6/files)",
    )
    args = parser.parse_args(argv)
    try:
        summary = validate_release(args.root)
    except ReleaseValidationError as exc:
        print(f"Release validation failed: {exc}", file=sys.stderr)
        return 1
    print(
        "PASS: v1.6 release validated "
        f"({summary['manifest_files']} manifest files, "
        f"{summary['checksum_entries']} checksum entries, "
        f"{summary['zip_archives']} ZIP archives)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
