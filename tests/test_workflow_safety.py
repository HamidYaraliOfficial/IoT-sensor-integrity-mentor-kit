from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_DIR = ROOT / ".github" / "workflows"
ONLY_WRITE_WORKFLOW = ".github/workflows/publish-release-v1.6.yml"


def _workflow_files() -> list[Path]:
    """Include both workflow extensions accepted by GitHub Actions."""
    return sorted({*WORKFLOW_DIR.glob("*.yml"), *WORKFLOW_DIR.glob("*.yaml")})


def test_workflows_do_not_mutate_repository_refs_or_contents_directly() -> None:
    patterns = (
        re.compile(r"(?im)^\s*git(?:\s+-C\s+\S+)?\s+push\b"),
        re.compile(r"gh\s+api\s+--method\s+(?:POST|PUT|PATCH|DELETE)\b", re.IGNORECASE),
        re.compile(r"curl\b[^\n]*(?:-X|--request)\s*(?:POST|PUT|PATCH|DELETE)\b", re.IGNORECASE),
        re.compile(r"createCommitOnBranch|updateRef\(", re.IGNORECASE),
    )
    offenders: list[str] = []
    for path in _workflow_files():
        content = path.read_text(encoding="utf-8")
        if any(pattern.search(content) for pattern in patterns):
            offenders.append(str(path.relative_to(ROOT)))
    assert not offenders, (
        "GitHub Actions workflows must not write directly to repository refs or "
        "contents; use reviewable pull requests or workflow artifacts instead. "
        f"Offenders: {offenders}"
    )


def test_only_official_release_workflow_has_repository_write_permission() -> None:
    offenders: list[str] = []
    release_workflow = ROOT / ONLY_WRITE_WORKFLOW

    for path in _workflow_files():
        content = path.read_text(encoding="utf-8")
        relative = str(path.relative_to(ROOT))
        has_write_all = re.search(
            r"(?im)^\s*permissions\s*:\s*write-all\s*(?:#.*)?$",
            content,
        )
        has_contents_write = re.search(
            r"(?im)^\s*contents\s*:\s*write\s*(?:#.*)?$",
            content,
        )

        if has_write_all or (has_contents_write and relative != ONLY_WRITE_WORKFLOW):
            offenders.append(relative)

    assert not offenders, (
        "Only the rights-gated official v1.6 release workflow may have narrowly "
        f"scoped contents: write permission. Offenders: {offenders}"
    )

    assert release_workflow.is_file(), "The official release workflow must exist."
    release_content = release_workflow.read_text(encoding="utf-8")
    assert re.search(r"(?im)^\s*contents\s*:\s*write\s*(?:#.*)?$", release_content), (
        "The official release workflow needs contents: write to create its tag and release."
    )
    assert not re.search(
        r"(?im)^\s*permissions\s*:\s*write-all\s*(?:#.*)?$",
        release_content,
    ), "The official release workflow must not request write-all permissions."

def test_write_enabled_release_is_rights_gated_and_uses_protected_environment() -> None:
    release_path = ROOT / ONLY_WRITE_WORKFLOW
    release_content = release_path.read_text(encoding="utf-8")

    required_controls = (
        "inputs.confirm_release == 'yes'",
        "inputs.rights_approval == 'yes'",
        "github.ref == 'refs/heads/main'",
        "name: v1.6-public-release",
        'python scripts/validate_release_rights.py --expected-approver "$GITHUB_ACTOR"',
    )
    missing_controls = [control for control in required_controls if control not in release_content]
    assert not missing_controls, (
        "The only write-enabled workflow must require explicit release confirmation, "
        "rights-holder approval, main as its target, a protected Environment, and "
        f"the fail-closed rights validator. Missing: {missing_controls}"
    )

    legacy_script = ROOT / "scripts" / "publish_release_v1_6.ps1"
    assert legacy_script.is_file(), "The legacy publication path must remain visibly disabled."
    legacy_content = legacy_script.read_text(encoding="utf-8")
    assert "Direct PowerShell publication is disabled." in legacy_content
