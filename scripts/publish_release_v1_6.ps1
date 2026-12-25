# Direct local publication is intentionally disabled.
# The v1.6 release must go through the protected GitHub Actions environment so
# the rights-holder approval record, workflow actor, and independent reviewer
# gate are enforced together.
$ErrorActionPreference = "Stop"
throw @"
Direct PowerShell publication of v1.6 is disabled.
Use GitHub Actions -> Publish v1.6 GitHub Release instead.
The workflow requires:
  - confirm_release = yes
  - rights_approval = yes
  - docs/releases/v1.6/RIGHTS_APPROVAL_FA_v1.6.json with status=approved
  - exact package SHA-256, approver identity and evidence for every rights area
  - approval of the v1.6-public-release protected Environment
"@
