# Direct local publication is intentionally disabled to prevent bypassing the
# protected GitHub Environment and independent deployment reviewer.
$ErrorActionPreference = "Stop"
throw "Direct PowerShell publication is disabled. Use GitHub Actions -> Publish v1.6 GitHub Release; complete RIGHTS_APPROVAL_FA_v1.6.json and approve the v1.6-public-release protected Environment first."
