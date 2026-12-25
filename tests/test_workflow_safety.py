from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_DIR = ROOT / ".github" / "workflows"
RELEASE_WORKFLOW = ".github/workflows/publish-release-v1.6.yml"
PROMOTION_WORKFLOW = ".github/workflows/promote-v1.6-artifact.yml"
WRITE_WORKFLOWS = {RELEASE_WORKFLOW}


def _workflow_files() -> list[Path]:
    """Include both workflow extensions accepted by GitHub Actions."""
    return sorted({*WORKFLOW_DIR.glob("*.yml"), *WORKFLOW_DIR.glob("*.yaml")})


def test_workflows_do_not_write_directly_to_main_or_use_unapproved_write_apis() -> None:
    api_write_patterns = (
        re.compile(r"gh\s+api\s+--method\s+(?:POST|PUT|PATCH|DELETE)\b", re.IGNORECASE),
        re.compile(r"curl\b[^\n]*(?:-X|--request)\s*(?:POST|PUT|PATCH|DELETE)\b", re.IGNORECASE),
        re.compile(r"createCommitOnBranch|updateRef\(", re.IGNORECASE),
    )
    direct_push = re.compile(r"(?im)^\s*git(?:\s+-C\s+\S+)?\s+push\b")
    push_to_main = re.compile(
        r"(?im)^\s*git(?:\s+-C\s+\S+)?\s+push\b[^\n]*\bmain\b"
    )

    offenders: list[str] = []
    for path in _workflow_files():
        relative = str(path.relative_to(ROOT))
        content = path.read_text(encoding="utf-8")
        if any(pattern.search(content) for pattern in api_write_patterns):
            offenders.append(f"{relative}: direct GitHub API write")
        if direct_push.search(content) and relative != PROMOTION_WORKFLOW:
            offenders.append(f"{relative}: unapproved git push")
        if push_to_main.search(content):
            offenders.append(f"{relative}: direct push to main")

    assert not offenders, (
        "Only the artifact-promotion workflow may push to its dedicated "
        "automation/v1.6-artifact-* branch; no workflow may write directly to main. "
        f"Offenders: {offenders}"
    )


def test_repository_write_permissions_are_limited_to_the_rights_gated_publisher() -> None:
    offenders: list[str] = []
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
        has_pull_requests_write = re.search(
            r"(?im)^\s*pull-requests\s*:\s*write\s*(?:#.*)?$",
            content,
        )
        if has_write_all:
            offenders.append(f"{relative}: write-all")
        if has_contents_write and relative not in WRITE_WORKFLOWS:
            offenders.append(f"{relative}: contents: write")
        if has_pull_requests_write:
            offenders.append(f"{relative}: pull-requests: write")

    assert not offenders, (
        "Only the rights-gated publisher may receive repository write permission "
        "through GITHUB_TOKEN. Artifact promotion must use the separately scoped "
        f"repository secret. Offenders: {offenders}"
    )


def test_write_enabled_release_is_rights_gated_and_uses_protected_environment() -> None:
    release_path = ROOT / RELEASE_WORKFLOW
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
        "The official publisher must require explicit release confirmation, "
        "rights-holder approval, main as its target, a protected Environment, and "
        f"the fail-closed rights validator. Missing: {missing_controls}"
    )

    legacy_script = ROOT / "scripts" / "publish_release_v1_6.ps1"
    assert legacy_script.is_file(), "The legacy publication path must remain visibly disabled."
    legacy_content = legacy_script.read_text(encoding="utf-8")
    assert "Direct PowerShell publication is disabled." in legacy_content


def test_artifact_promotion_uses_read_only_workflow_token_and_scoped_promotion_secret() -> None:
    promotion_path = ROOT / PROMOTION_WORKFLOW
    assert promotion_path.is_file(), "The v1.6 artifact-promotion workflow must exist."
    content = promotion_path.read_text(encoding="utf-8")

    required_controls = (
        "push:",
        "validate_event:",
        "github.run_id",
        "workflow_run:",
        "branches: [main]",
        '"Build and validate Persian IoT Sensor Integrity package v1.6"',
        "github.event_name == 'workflow_run'",
        "github.event.workflow_run.conclusion == 'success'",
        "github.event.workflow_run.head_branch == 'main'",
        "github.event.workflow_run.head_repository.full_name == github.repository",
        "Refuse stale artifacts when main has advanced",
        'if [ "$current_main" != "$SOURCE_SHA" ]; then',
        "git init --object-format=sha256",
        "git fetch --no-tags --depth=1 origin main",
        'CURRENT_MAIN_SHA="$(git rev-parse HEAD)"',
        '[ "$CURRENT_MAIN_SHA" != "$SOURCE_SHA" ]',
        'name "v1.6-built-release-$SOURCE_SHA"',
        'BRANCH="automation/v1.6-artifact-$SOURCE_RUN_ID"',
        'origin "HEAD:refs/heads/$BRANCH"',
        "--base main",
        '--head "$BRANCH"',
        "python3 scripts/validate_v1_6_release.py",
        "git diff --cached --name-only",
        "docs/releases/v1.6/files/*",
        "V1_6_PROMOTION_TOKEN",
        "secrets.V1_6_PROMOTION_TOKEN",
        "PROMOTION_AUTH_HEADER",
        'if [ -z "$PROMOTION_TOKEN" ]',
        "gh pr create",
    )
    missing = [item for item in required_controls if item not in content]
    assert not missing, (
        "Artifact promotion must accept only a successful same-repository main build, "
        "use SHA-256 Git, reject stale source commits, validate the exact artifact, "
        "stage only release files, and use the repository-scoped token for a PR. "
        f"Missing: {missing}"
    )

    assert "actions/checkout@" not in content, (
        "The promotion workflow must preserve the repository's SHA-256 object format."
    )
    push_trigger = re.search(
        r"(?ms)^  push:\s*\n(?P<body>.*?)(?=^  workflow_run:|^permissions:)",
        content,
    )
    assert push_trigger is not None, "A harmless workflow-definition push trigger is required."
    push_body = push_trigger.group("body")
    assert re.search(r"(?m)^\s+paths:\s*$", push_body), (
        "The push trigger must be path-filtered."
    )
    assert '- ".github/workflows/promote-v1.6-artifact.yml"' in push_body, (
        "The push trigger must be limited to this workflow file."
    )
    noop_job = re.search(
        r"(?ms)^  validate_event:\s*\n(?P<body>.*?)(?=^  promote:)",
        content,
    )
    assert noop_job is not None, "Every event must resolve to a harmless guard job."
    noop_body = noop_job.group("body")
    assert "if:" not in noop_body, "The harmless guard job must run for both trigger types."
    assert "Event received; privileged promotion is gated to successful main workflow_run events." in noop_body
    assert "contents: write" not in noop_body and "pull-requests: write" not in noop_body
    assert "contents: write" not in content and "pull-requests: write" not in content, (
        "The promotion workflow's GITHUB_TOKEN must remain read-only."
    )
    assert not re.search(
        r"(?im)^\s*git(?:\s+-C\s+\S+)?\s+push\b[^\n]*\bmain\b",
        content,
    ), "Artifact promotion must never push directly to main."

    assert "--force-with-lease" in content, (
        "Updating an existing automation branch must use a compare-and-swap lease."
    )
    assert "gh pr merge" not in content, "The promotion workflow must never merge automatically."
