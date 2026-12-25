param([switch]$Apply)
$ErrorActionPreference = "Stop"
$Repo = "HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit"
$Branch = "main"
$RequiredChecks = @(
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
  "dependency-review"
)
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw "GitHub CLI (gh) is required." }
& gh auth status
if ($LASTEXITCODE -ne 0) { throw "Authenticate first: gh auth login" }
$branchJson = & gh api "repos/$Repo/branches/$Branch"
if ($LASTEXITCODE -ne 0) { throw "Unable to read branch metadata." }
$branchInfo = $branchJson | ConvertFrom-Json
$payloadObject = @{
  required_status_checks = @{ strict = $true; contexts = $RequiredChecks }
  enforce_admins = $true
  required_pull_request_reviews = @{
    dismiss_stale_reviews = $true
    require_code_owner_reviews = $false
    required_approving_review_count = 1
    require_last_push_approval = $true
  }
  restrictions = $null
  required_conversation_resolution = $true
  allow_force_pushes = $false
  allow_deletions = $false
  required_linear_history = $false
  lock_branch = $false
}
$payload = $payloadObject | ConvertTo-Json -Depth 12
$tempFile = Join-Path ([System.IO.Path]::GetTempPath()) ("iot-main-protection-" + [guid]::NewGuid().ToString("N") + ".json")
[System.IO.File]::WriteAllText($tempFile, $payload, [System.Text.UTF8Encoding]::new($false))
try {
  Write-Host "Repository: $Repo / $Branch ; currently protected: $($branchInfo.protected)"
  $RequiredChecks | ForEach-Object { Write-Host "Required: $_" }
  if (-not $Apply) { Write-Host "Dry run only. Add -Apply to enforce."; exit 0 }
  & gh api --method PUT "repos/$Repo/branches/$Branch/protection" --input $tempFile
  if ($LASTEXITCODE -ne 0) { throw "Update rejected; Administration permission may be missing." }
  $verifyJson = & gh api "repos/$Repo/branches/$Branch"
  if ($LASTEXITCODE -ne 0) { throw "Could not re-read branch state." }
  $verify = $verifyJson | ConvertFrom-Json
  if (-not $verify.protected) { throw "GitHub did not report protected=true." }
  $actual = @($verify.protection.required_status_checks.contexts)
  $missing = @($RequiredChecks | Where-Object { $_ -notin $actual })
  if ($missing.Count -gt 0) { throw "Required checks missing: $($missing -join ', ')" }

  $reviewPolicy = $verify.protection.required_pull_request_reviews
  if ([int]$reviewPolicy.required_approving_review_count -lt 1) {
    throw "At least one independent approving review is required."
  }
  if (-not $reviewPolicy.require_last_push_approval) {
    throw "Approval from someone other than the latest pusher is required."
  }
  if (-not $verify.protection.enforce_admins.enabled) {
    throw "Branch protection must also be enforced for administrators."
  }
  Write-Host "PASS: main requires all 13 checks, one independent approval, latest-push approval, and administrator enforcement."
}
finally { Remove-Item -LiteralPath $tempFile -Force -ErrorAction SilentlyContinue }
