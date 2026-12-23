# وضعیت انتشار رسمی و حفاظت شاخه GitHub

**مخزن:** `HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit`  
**تاریخ ممیزی:** ۲۳ دسامبر ۲۰۲۶

## وضعیت مشاهده‌شده

- بسته v1.6 در `docs/releases/v1.6/files/` در main Commit شده است: ۵۹ PDF، ۳۸ DOCX، ۲۱ PPTX و سه ZIP.
- Build و Validate نسخه ۱٫۶ در Runهای #51295923520 و #51295923439 موفق بوده‌اند.
- فهرست GitHub Releases خالی بود و Ref تگ `v1.6` وجود نداشت؛ بنابراین انتشار رسمی هنوز انجام نشده است.
- API شاخه `main` مقدار `protected=false` و Required Status Checks خاموش را نشان داد.
- Python CI و Clean OS باید برای همه Push/PRهای main اجرا شوند؛ Path Filter نباید اجازه Skip شدن Required Checkها در PR مستنداتی را بدهد.

## پیش‌نیاز Dependency Review و Dependabot

Workflow فایل `.github/workflows/dependency-review.yml` با Action ثابت‌شده `actions/dependency-review-action@a1d282b36b6f3519aa1f3fc636f609c47dddb294` برای Pull Requestهای مقصد `main` اجرا می‌شود و آسیب‌پذیری‌های Dependencyهای Runtime با شدت Moderate یا بالاتر را مسدود می‌کند. این کنترل به فعال‌بودن **Dependency Graph** در تنظیمات مخزن نیاز دارد.

اجرای تشخیصی `51371699445` با پیام `Dependency review is not supported on this repository. Please ensure that Dependency graph is enabled` شکست خورد؛ پس هنوز نمی‌توان این گیت را PASS دانست. مدیر مخزن باید در Settings بخش Security/Code security، قابلیت Dependency Graph را فعال کند؛ سپس Dependabot alerts و Dependabot security updates را نیز فعال کرده و یک Pull Request آزمایشی برای تأیید موفقیت Job با نام `dependency-review` باز کند.

اسکریپت حفاظت شاخه اکنون `dependency-review` را نیز Required Check می‌کند. **تا قبل از فعال‌سازی Dependency Graph و اجرای موفق این Check، اسکریپت حفاظت شاخه را با `-Apply` اجرا نکنید**؛ در غیر این صورت PRها به‌درستی به علت Check ناموفق مسدود خواهند شد.

## ۱. فعال‌کردن Branch Protection

فایل `scripts/configure_main_branch_protection.ps1` تنظیمات زیر را اعمال می‌کند:

- Required status checks با Strict mode برای ماتریس Python و Integrationهای Redis/PostgreSQL/TimescaleDB/API/MQTT؛
- چهار Runner Windows/Ubuntu × Python 3.11/3.12؛
- اسکن کامل تاریخچه Gitleaks؛
- گیت `dependency-review` برای Pull Requestها (پس از فعال‌سازی Dependency Graph)؛
- الزام Pull Request بدون تحمیل حداقل یک Approval؛
- بستن Force Push و حذف شاخه؛
- فعال‌کردن Conversation Resolution و Enforce برای Adminها.

**نیاز دسترسی:** GitHub CLI با حساب دارای مجوز Administration روی Repository. اتصال GitHub این گفتگو اجازه تغییر تنظیمات Branch Protection را نداشت.

```powershell
gh auth login
gh repo clone HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit
cd IoT-sensor-integrity-mentor-kit
pwsh -File scripts/configure_main_branch_protection.ps1
pwsh -File scripts/configure_main_branch_protection.ps1 -Apply
```

اجرای بدون `-Apply` فقط Dry Run است. اجرای `-Apply` تنظیمات را اعمال و سپس `protected=true` و Required Checks را دوباره Verify می‌کند. حساب فاقد Admin با خطای GitHub متوقف می‌شود.

## ۲. ساخت GitHub Release رسمی v1.6

### روش مستقیم از GitHub Actions (بدون نصب GitHub CLI روی رایانه)

Workflow دستی `.github/workflows/publish-release-v1.6.yml` اضافه شده است:

1. مخزن را در GitHub باز کنید و وارد تب **Actions** شوید.
2. Workflow با نام **Publish v1.6 GitHub Release** را انتخاب کنید.
3. **Run workflow** را بزنید؛ Branch را روی `main` بگذارید.
4. در ورودی `confirm_release` مقدار `yes` را انتخاب کنید و اجرا را تأیید کنید.

Workflow فقط روی `main` و پس از تأیید صریح اجرا می‌شود. پیش از ایجاد Tag/Release، Manifest، تعداد ۵۹ PDF/۵۰۰ صفحه/۳۸ DOCX/۲۱ PPTX، QA، Checksum تمام فایل‌ها، CRC هر سه ZIP و نبود Tag/Release تکراری را بررسی می‌کند. سپس سه آرشیو و فایل‌های QA/Manifest/Checksum را در GitHub Release بارگذاری و URL/Assetها را دوباره Verify می‌کند. برای این روش Secret جداگانه لازم نیست؛ از `GITHUB_TOKEN` موقت با مجوز `contents: write` استفاده می‌شود.


پیش‌نیاز: GitHub CLI با حساب دارای مجوز Push/Release و Clone به‌روز از main.

```powershell
gh auth login
gh repo clone HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit
cd IoT-sensor-integrity-mentor-kit
git pull --ff-only origin main
pwsh -File scripts/publish_release_v1_6.ps1
```

اسکریپت پیش از انتشار main/Working Tree، Manifest، تعداد فایل‌ها، SHA-256 فایل‌ها و سه ZIP، CRC ZIP، QA نشت پاسخ و مسیرهای منتور را بررسی می‌کند. سپس در صورت نبود Tag/Release تکراری، سه ZIP اصلی، QA، Manifest و Checksumها را به Release رسمی `v1.6` بارگذاری می‌کند.

هیچ Token یا Secret داخل مخزن ذخیره نمی‌شود.

## ۳. موارد خارج از اختیار اسکریپت‌ها

این دو اسکریپت فقط مدیریت انتشار و شاخه را تکمیل می‌کنند. تصمیم حقوقی مالک درباره License/Attribution دارایی‌های ثالث، دیتاست واقعی مجاز و Ground Truth مستقل، Gateway/HIL و GPU/CUDA واقعی، IdP/MFA، Broker PKI/ACL، KMS/Vault/HSM، SIEM، Redis/PostgreSQL HA و DR همچنان به مالک، مجوز و محیط بیرونی نیاز دارند. این موارد تا دریافت شواهد واقعی Partial یا Blocked می‌مانند.

## Validator مشترک و شواهد آزمون

منطق کنترل انتشار در `scripts/validate_v1_6_release.py` متمرکز شده است. این ابزار از کتابخانه استاندارد Python استفاده می‌کند و در Python CI، Workflow دستی انتشار و اسکریپت PowerShell محلی فراخوانی می‌شود. تست‌های منفی و مثبت در `tests/test_release_validator.py` قرار دارند.

آخرین اجرای تأییدشده کد: Python CI #51414935583 (۷/۷ Job)، Clean OS #51414935684 (۴/۴ Runner)، Gitleaks #51414935501، SBOM/`pip-audit` #51414935509 و Synthetic Detector Benchmark #51414935538 همگی موفق‌اند؛ این اجراها روی SHA کد `05809ffe9f6d509b61437ba92b3a3ebb2e508b95ce266b4520dd8e42cc98554c` انجام شدند. Benchmark Artifact #17698440504 را آپلود کرد. لینک‌ها: [Python CI](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51414935583)، [Clean OS](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51414935684)، [Gitleaks](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51414935501)، [SBOM](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51414935509)، [Benchmark](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51414935538). Commit مستنداتی `738c77aa28228db9eaa7b8a6f488d97d6534b57ff5192fdb8ee50e088455d394` محتوای اجرایی را تغییر نداد.

