from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_DIR = ROOT / ".github" / "workflows"
ONLY_WRITE_WORKFLOW = ".github/workflows/publish-release-v1.6.yml"


def _workflow_files() -> list[Path]:
    return sorted(WORKFLOW_DIR.glob("*.yml"))


def test_workflows_do_not_push_directly_to_protected_branches() -> None:
    offenders: list[str] = []
    for path in _workflow_files():
        content = path.read_text(encoding="utf-8")
        if re.search(r"(?im)^\s*git\s+push\b", content):
            offenders.append(str(path.relative_to(ROOT)))
    assert not offenders, (
        "GitHub Actions workflows must not push commits directly; use pull requests "
        f"or workflow artifacts instead. Offenders: {offenders}"
    )


def test_only_official_release_workflow_has_repository_write_permission() -> None:
    offenders: list[str] = []
    for path in _workflow_files():
        content = path.read_text(encoding="utf-8")
        if re.search(r"(?m)^\s{2}contents:\s*write\s*$", content):
            relative = str(path.relative_to(ROOT))
            if relative != ONLY_WRITE_WORKFLOW:
                offenders.append(relative)
    assert not offenders, (
        "Only the rights-gated official v1.6 release workflow may have "
        f"contents: write permission. Offenders: {offenders}"
    )
