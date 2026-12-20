[CmdletBinding()]
param([string]$RepoPath = "", [string]$Branch = "main")

$ErrorActionPreference = 'Stop'
$Repo = 'HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit'
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ZipName = 'IoT_Sensor_Integrity_Deliverables_FA_v1.2.zip'
$ZipPath = Join-Path $ScriptDir $ZipName
$ExpectedHash = '06be407b25b0001198b1d929d16543c4ddef93ea567e1940cc606c5c8e596f50'

foreach ($cmd in @('git','gh')) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
        throw "ابزار $cmd نصب نیست."
    }
}
if (-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)) {
    throw "فایل ZIP باید در کنار اسکریپت باشد: $ZipPath"
}
$actualHash = (Get-FileHash -LiteralPath $ZipPath -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actualHash -ne $ExpectedHash) { throw 'SHA-256 آرشیو با نسخه QA شده مطابقت ندارد.' }

gh auth status --hostname github.com
if ($LASTEXITCODE -ne 0) { throw 'ابتدا gh auth login را اجرا کنید.' }
gh auth setup-git
if ($LASTEXITCODE -ne 0) { throw 'تنظیم اعتبارنامه GitHub ناموفق بود.' }

if ([string]::IsNullOrWhiteSpace($RepoPath)) {
    $root = Join-Path $HOME 'source'
    New-Item -ItemType Directory -Force -Path $root | Out-Null
    $RepoPath = Join-Path $root 'IoT-sensor-integrity-mentor-kit'
}
if (-not (Test-Path -LiteralPath (Join-Path $RepoPath '.git'))) {
    if (Test-Path -LiteralPath $RepoPath) { throw 'مسیر مقصد وجود دارد اما Git repository نیست.' }
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $RepoPath) | Out-Null
    gh repo clone $Repo $RepoPath
    if ($LASTEXITCODE -ne 0) { throw 'Clone مخزن ناموفق بود.' }
}

Push-Location $RepoPath
try {
    git config core.longpaths true
    git fetch origin
    if ($LASTEXITCODE -ne 0) { throw 'git fetch ناموفق بود.' }
    git checkout $Branch
    if ($LASTEXITCODE -ne 0) { throw 'Checkout شاخه ناموفق بود.' }
    $dirty = git status --porcelain
    if ($dirty) { throw ("Working tree تمیز نیست. ابتدا تغییرات محلی را ثبت کنید." + [Environment]::NewLine + $dirty) }
    git pull --ff-only origin $Branch
    if ($LASTEXITCODE -ne 0) { throw 'به‌روزرسانی شاخه ناموفق بود.' }

    $stage = Join-Path ([System.IO.Path]::GetTempPath()) ('iot-integrity-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force -Path $stage | Out-Null
    try {
        Expand-Archive -LiteralPath $ZipPath -DestinationPath $stage -Force
        $releaseRoot = Join-Path $RepoPath 'docs/releases/v1.2'
        $filesRoot = Join-Path $releaseRoot 'files'
        New-Item -ItemType Directory -Force -Path $filesRoot | Out-Null
        Copy-Item -Path (Join-Path $stage '*') -Destination $filesRoot -Recurse -Force
        Copy-Item -LiteralPath $ZipPath -Destination (Join-Path $releaseRoot $ZipName) -Force
        Copy-Item -LiteralPath $MyInvocation.MyCommand.Path -Destination (Join-Path $releaseRoot 'UPLOAD_TO_GITHUB_v1.2.ps1') -Force

        $pdf = @(Get-ChildItem -LiteralPath $filesRoot -Recurse -File -Filter '*.pdf').Count
        $docx = @(Get-ChildItem -LiteralPath $filesRoot -Recurse -File -Filter '*.docx').Count
        $pptx = @(Get-ChildItem -LiteralPath $filesRoot -Recurse -File -Filter '*.pptx').Count
        if ($pdf -ne 29 -or $docx -ne 27 -or $pptx -ne 2) {
            throw "شمار فایل‌ها اشتباه است: PDF=$pdf DOCX=$docx PPTX=$pptx"
        }

        $readme = @'
<div dir="rtl" align="right">

# فایل‌های باینری نسخه ۱٫۲

محتوای کامل بسته در پوشه files قرار دارد؛ آرشیو ZIP و اسکریپت انتقال نیز در همین پوشه نگهداری می‌شوند.

- ۲۹ فایل PDF
- ۲۷ فایل DOCX
- ۲ فایل PPTX
- چهار تصویر پیش‌نمایش و فایل‌های راهنمای همراه بسته

</div>
'@
        Set-Content -LiteralPath (Join-Path $releaseRoot 'README_FA.md') -Value $readme -Encoding utf8

        git add -- 'docs/releases/v1.2'
        if ($LASTEXITCODE -ne 0) { throw 'git add ناموفق بود.' }
        $staged = @(git diff --cached --name-only)
        $binaryCount = @($staged | Where-Object { $_ -match '\.(pdf|docx|pptx|zip)$' }).Count
        if ($binaryCount -ne 59) { throw "باید ۵۹ باینری stage شود؛ مقدار فعلی: $binaryCount" }

        git -c user.name='Hamid Yarali' -c user.email='129217479+HamidYaraliOfficial@users.noreply.github.com' commit -m 'افزودن فایل‌های باینری بسته آموزشی نسخه ۱٫۲'
        if ($LASTEXITCODE -ne 0) { throw 'Commit ناموفق بود.' }
        git push origin $Branch
        if ($LASTEXITCODE -ne 0) { throw 'Push ناموفق بود.' }
        if (git status --porcelain) { throw 'Working tree پس از Push تمیز نیست.' }

        Write-Host 'انتقال نسخه ۱٫۲ با موفقیت انجام شد.' -ForegroundColor Green
        Write-Host "https://github.com/$Repo/tree/$Branch/docs/releases/v1.2"
        Write-Host "PDF=$pdf DOCX=$docx PPTX=$pptx Binary incl. ZIP=$binaryCount"
        Write-Host "Commit: $(git rev-parse HEAD)"
    }
    finally {
        if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
    }
}
finally { Pop-Location }
