from pathlib import Path
import re


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "configure_main_branch_protection.ps1"


def _script_text() -> str:
    return SCRIPT.read_text(encoding="utf-8")


def test_main_protection_declares_all_thirteen_required_checks() -> None:
    text = _script_text()
    match = re.search(r"\$RequiredChecks\s*=\s*@\((.*?)\n\)", text, re.DOTALL)
    assert match is not None, "Required status-check list is missing"

    checks = re.findall(r'^\s*"([^"]+)"\s*,?\s*$', match.group(1), re.MULTILINE)
    assert checks == [
        "test (3.11)",
        "test (3.12)",
        "redis-integration",
        "postgres-integration",
        "timescale-integration",
        "api-integration",
        "mqtt-bridge",
        "ubuntu-latest / Python 3.11",
        "ubuntu-latest / Python 3.12",
        "windows-latest / Python 3.11",
        "windows-latest / Python 3.12",
        "Scan complete Git history for secrets",
        "dependency-review",
    ]
    assert len(checks) == 13


def test_main_protection_requires_an_independent_approval() -> None:
    text = _script_text()
    assert re.search(r"required_approving_review_count\s*=\s*1\b", text)
    assert re.search(r"require_last_push_approval\s*=\s*\$true\b", text)
    assert re.search(r"enforce_admins\s*=\s*\$true\b", text)


def test_main_protection_verifies_review_and_admin_policy_after_apply() -> None:
    text = _script_text()
    assert "required_pull_request_reviews" in text
    assert "reviewPolicy.require_last_push_approval" in text
    assert "verify.protection.enforce_admins.enabled" in text
    assert "Required checks missing:" in text
