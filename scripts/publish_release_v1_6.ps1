Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$Repo = "HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit"
$Tag = "v1.6"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$FilesRoot = Join-Path $RepoRoot "docs/releases/v1.6/files"
$NotesPath = Join-Path $RepoRoot "docs/releases/v1.6/RELEASE_NOTES_FA_v1.6.md"

& python (Join-Path $RepoRoot "scripts/validate_v1_6_release.py")
if ($LASTEXITCODE -ne 0) { throw "Shared v1.6 release validator failed." }

$GitHubActor = (& gh api user --jq .login 2>$null)
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($GitHubActor)) {
  throw "Could not identify the authenticated GitHub account."
}
& python (Join-Path $RepoRoot "scripts/validate_release_rights.py") --expected-approver $GitHubActor.Trim()
if ($LASTEXITCODE -ne 0) { throw "Rights-holder approval is missing, incomplete, or does not match the authenticated GitHub account." }

function Assert-HashFile {
  param([string]$ChecksumFile,[string]$BaseDirectory)
  foreach ($line in Get-Content -LiteralPath $ChecksumFile -Encoding UTF8) {
    if ([string]::IsNullOrWhiteSpace($line)) { continue }
    if ($line -notmatch '^([0-9a-fA-F]{64})\s+(.+)$') { throw "Malformed checksum line: $line" }
    $expected = $Matches[1].ToLowerInvariant()
    $relative = $Matches[2].Trim()
    $target = Join-Path $BaseDirectory $relative
    if (-not (Test-Path -LiteralPath $target -PathType Leaf)) { throw "Checksum target missing: $relative" }
    $actual = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $expected) { throw "SHA-256 mismatch: $relative" }
  }
}
function Assert-ZipReadable {
  param([string]$Path)
  $archive = [System.IO.Compression.ZipFile]::OpenRead($Path)
  try {
    foreach ($entry in $archive.Entries) {
      $stream = $entry.Open()
      try { $stream.CopyTo([System.IO.Stream]::Null) }
      finally { $stream.Dispose() }
    }
  } finally { $archive.Dispose() }
}
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw "GitHub CLI (gh) is required." }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw "Git is required." }
& gh auth status
if ($LASTEXITCODE -ne 0) { throw "Authenticate first: gh auth login" }
if (-not (Test-Path -LiteralPath $FilesRoot -PathType Container)) { throw "Release files directory missing." }
if (-not (Test-Path -LiteralPath $NotesPath -PathType Leaf)) { throw "Release notes missing." }
$branch = (& git -C $RepoRoot branch --show-current).Trim()
if ($branch -ne "main") { throw "Switch to main before publishing." }
$status = & git -C $RepoRoot status --porcelain
if ($status) { throw "Working tree must be clean." }
& git -C $RepoRoot fetch --no-tags origin main
if ($LASTEXITCODE -ne 0) { throw "Could not fetch origin/main." }
$localSha = (& git -C $RepoRoot rev-parse HEAD).Trim()
$remoteSha = (& git -C $RepoRoot rev-parse origin/main).Trim()
if ($localSha -ne $remoteSha) { throw "Local main is not identical to origin/main. Pull latest main." }

$qa = Get-Content -LiteralPath (Join-Path $FilesRoot "QA_REPORT_FA_v1.6.json") -Raw -Encoding UTF8 | ConvertFrom-Json
$manifest = Get-Content -LiteralPath (Join-Path $FilesRoot "RELEASE_MANIFEST_FA_v1.6.json") -Raw -Encoding UTF8 | ConvertFrom-Json
$role = Get-Content -LiteralPath (Join-Path $FilesRoot "ROLE_PACKAGE_MANIFEST_FA_v1.6.json") -Raw -Encoding UTF8 | ConvertFrom-Json
if ($manifest.version -ne "1.6" -or $qa.version -ne "1.6") { throw "Release metadata version mismatch." }
if ($qa.pdf_count -ne 59 -or $qa.pdf_pages -ne 500 -or $qa.docx_count -ne 38 -or $qa.pptx_count -ne 21) { throw "Release counts mismatch." }
if (@($qa.checks | Where-Object { $_.issues.Count -gt 0 }).Count -gt 0) { throw "PDF QA has issues." }
if ($role.quality.all_zip_crc_checks -ne "PASS" -or $role.quality.participant_answer_leak_scan -ne "PASS" -or $role.quality.participant_mentor_path_scan -ne "PASS") { throw "Role-package QA did not pass." }

Assert-HashFile (Join-Path $FilesRoot "SHA256SUMS.txt") $FilesRoot
Assert-HashFile (Join-Path $FilesRoot "ROLE_PACKAGE_SHA256.txt") $FilesRoot
Assert-HashFile (Join-Path $FilesRoot "ZIP_SHA256.txt") $FilesRoot
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zipNames = @("IoT_Sensor_Integrity_Deliverables_FA_v1.6.zip","01_MENTOR_PACKAGE_FA_v1.6.zip","02_PARTICIPANT_PACKAGE_FA_v1.6.zip")
foreach ($name in $zipNames) { Assert-ZipReadable (Join-Path $FilesRoot $name) }

$existing = & gh release view $Tag --repo $Repo 2>$null
if ($LASTEXITCODE -eq 0) { throw "Release $Tag already exists; inspect it instead of duplicating." }
$existingRef = & gh api "repos/$Repo/git/ref/tags/$Tag" 2>$null
if ($LASTEXITCODE -eq 0) { throw "Git tag $Tag already exists; inspect it manually." }

$names = @(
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
 "README_MENTOR_PACKAGE_FA_v1.6.md"
)
$assets = @($names | ForEach-Object { Join-Path $FilesRoot $_ })
foreach ($asset in $assets) { if (-not (Test-Path -LiteralPath $asset -PathType Leaf)) { throw "Release asset missing: $asset" } }
$ghArgs = @("release","create",$Tag) + $assets + @("--repo",$Repo,"--title","IoT Sensor Integrity Mentor Kit v1.6","--notes-file",$NotesPath,"--target",$remoteSha,"--latest")
& gh @ghArgs
if ($LASTEXITCODE -ne 0) { throw "GitHub CLI could not create the release." }
& gh release view $Tag --repo $Repo --json url,tagName,isLatest,assets
if ($LASTEXITCODE -ne 0) { throw "Release creation could not be verified." }
