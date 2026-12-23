"""Operational safety tests for the systemd Trust Calibration archive script."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

_SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "archive_trust_calibration.sh"
)


pytestmark = pytest.mark.skipif(
    os.name == "nt"
    or shutil.which("bash") is None
    or shutil.which("flock") is None
    or shutil.which("stat") is None,
    reason="the Trust archive scheduler template requires Linux userland tools",
)


def _scheduler_environment(tmp_path: Path, monkeypatch) -> tuple[dict[str, str], Path]:
    root = tmp_path / "trust-archives"
    root.mkdir(mode=0o700)
    root.chmod(0o700)
    keys = tmp_path / "keys"
    keys.mkdir(mode=0o700)
    private_key = keys / "trust-private.pem"
    public_key = keys / "trust-public.pem"
    private_key.write_bytes(b"test-private-key-placeholder")
    private_key.chmod(0o600)
    public_key.write_bytes(b"test-public-key-placeholder")
    trace = tmp_path / "archive-cli.trace"

    binary_dir = tmp_path / "bin"
    binary_dir.mkdir()
    fake_cli = binary_dir / "iot-integrity-trust-archive"
    fake_cli.write_text(
        """#!/usr/bin/env bash
set -Eeuo pipefail
printf '%s\\n' "$*" >> "$ARCHIVE_CLI_TRACE"
""",
        encoding="utf-8",
    )
    fake_cli.chmod(0o755)

    env = os.environ.copy()
    env.update(
        {
            "PATH": f"{binary_dir}{os.pathsep}{env.get('PATH', '')}",
            "IOT_POSTGRES_URL": "postgresql+psycopg://user:must-not-leak@example.invalid/db",
            "IOT_TRUST_ARCHIVE_ROOT": str(root),
            "IOT_TRUST_ARCHIVE_SIGNING_KEY_FILE": str(private_key),
            "IOT_TRUST_ARCHIVE_VERIFY_PUBLIC_KEY_FILE": str(public_key),
            "IOT_TRUST_ARCHIVE_KEY_ID": "trust-backup-test",
            "ARCHIVE_CLI_TRACE": str(trace),
        }
    )
    return env, trace


def _run_scheduler(env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(_SCRIPT)],
        check=False,
        capture_output=True,
        text=True,
        env=env,
        timeout=15,
    )


def test_scheduler_exports_then_verifies_signed_postgres_archive(tmp_path, monkeypatch) -> None:
    env, trace = _scheduler_environment(tmp_path, monkeypatch)
    result = _run_scheduler(env)

    assert result.returncode == 0, result.stderr
    commands = trace.read_text(encoding="utf-8").splitlines()
    assert len(commands) == 2
    assert commands[0].startswith("export --postgres")
    assert "--signing-private-key" in commands[0]
    assert "--signing-key-id trust-backup-test" in commands[0]
    assert commands[1].startswith("verify")
    assert "--verification-public-key" in commands[1]
    assert "--trusted-key-id trust-backup-test" in commands[1]
    assert "--require-signature" in commands[1]
    assert "must-not-leak" not in trace.read_text(encoding="utf-8")
    assert "must-not-leak" not in result.stdout
    assert "must-not-leak" not in result.stderr


def test_scheduler_refuses_private_key_with_group_or_other_permissions(
    tmp_path, monkeypatch
) -> None:
    env, trace = _scheduler_environment(tmp_path, monkeypatch)
    Path(env["IOT_TRUST_ARCHIVE_SIGNING_KEY_FILE"]).chmod(0o644)

    result = _run_scheduler(env)

    assert result.returncode == 2
    assert "permissions must exclude group and other" in result.stderr
    assert not trace.exists()


def test_scheduler_refuses_symlink_archive_root(tmp_path, monkeypatch) -> None:
    env, trace = _scheduler_environment(tmp_path, monkeypatch)
    real_root = Path(env["IOT_TRUST_ARCHIVE_ROOT"])
    symlink_root = tmp_path / "archive-link"
    symlink_root.symlink_to(real_root, target_is_directory=True)
    env["IOT_TRUST_ARCHIVE_ROOT"] = str(symlink_root)

    result = _run_scheduler(env)

    assert result.returncode == 2
    assert "must be a regular directory, not a symlink" in result.stderr
    assert not trace.exists()
