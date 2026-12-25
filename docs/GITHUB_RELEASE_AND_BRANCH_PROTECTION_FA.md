# وضعیت انتشار رسمی و حفاظت شاخه GitHub

**مخزن:** `HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit`  
**تاریخ ممیزی:** ۲۴ دسامبر ۲۰۲۶

> **روش بدون ترمینال:** برای فعال‌کردن Dependency Graph، Dependabot، حفاظت شاخه `main` و اجرای انتشار رسمی، راهنمای مرحله‌به‌مرحله [تکمیل نهایی فقط با رابط وب GitHub](GITHUB_ONLY_FINALIZATION_GUIDE_FA.md) را دنبال کنید. این راهنما به Git، GitHub CLI یا PowerShell روی رایانه نیاز ندارد.

## وضعیت زنده و اولویت اجرا

- PR #16 و PR #18 ادغام شده‌اند؛ PR #19 برای تغییرات Scope وابستگی‌های ساخت اسناد و به‌روزرسانی ممیزی زنجیره تأمین باز است.
- Branch Protection روی `main` **فعال و کامل** است؛ API زنده در ۲۴ دسامبر ۲۰۲۶ مقدار `protected=true`، ۱۳/۱۳ Required Check و enforcement برابر `everyone` را گزارش می‌کند. یک Approval از Reviewer دارای Write نیز لازم است و در اسکریپت مرجع PR #19 با `required_approving_review_count = 1` تثبیت شده است.
- مورد جاافتاده `windows-latest / Python 3.11` است. مالک باید این Check را اضافه و **Do not allow bypassing the above settings** را فعال کند.
- GitHub برای Merge یک Approving review از بازبین دارای Write access لازم می‌داند؛ نویسنده نمی‌تواند PR خودش را Approve کند. اسکریپت حفاظت شاخه نیز این الزام را با `required_approving_review_count = 1` نگه می‌دارد.
- Dependency Review روی PR #16 و PR #18 موفق بوده است. در PR #19 کنترل Runtime و هشدار Development جدا شده‌اند؛ هشدار Pillow 13.0.0 در Development هنوز Moderate و وصله‌نشده است.
- وضعیت Dependabot alerts/security updates باید توسط مالک در Settings تأیید شود.
- انتشار رسمی `v1.6` هنوز ایجاد نشده و تا تأیید حقوق و Attribution در [ثبت حقوق دارایی‌ها](releases/v1.6/ASSET_RIGHTS_REGISTER_FA.md) نباید اجرا شود.
- اجرای تمام مراحل مالک فقط از مرورگر در [راهنمای GitHub Web UI](GITHUB_ONLY_FINALIZATION_GUIDE_FA.md) مستند شده است؛ فرمان‌های PowerShell پایین‌تر، روش قدیمی/اختیاری‌اند و برای مسیر مرورگر لازم نیستند.

## وضعیت مشاهده‌شده

- بسته v1.6 در `docs/releases/v1.6/files/` در main Commit شده است: ۵۹ PDF، ۳۸ DOCX، ۲۱ PPTX و سه ZIP.
- Build و Validate نسخه ۱٫۶ در Runهای #51295923520 و #51295923439 موفق بوده‌اند.
- فهرست GitHub Releases خالی بود و Ref تگ `v1.6` وجود نداشت؛ بنابراین انتشار رسمی هنوز انجام نشده است.
- **یادداشت تاریخی:** API شاخه `main` پیش از فعال‌شدن حفاظت در ۲۴ دسامبر ۲۰۲۶ مقدار `protected=false` و Required Status Checks خاموش را نشان می‌داد؛ وضعیت جاری در بخش «وضعیت زنده و اولویت اجرا» ثبت شده است.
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
4. در ورودی‌های `confirm_release` و `rights_approval` فقط پس از تکمیل رکورد حقوق، مقدار `yes` را انتخاب کنید.
5. حساب Dispatch‌کننده باید با `approved_by.github_username` در `RIGHTS_APPROVAL_FA_v1.6.json` یکسان باشد.
6. Job باید در Environment `v1.6-public-release` منتظر تأیید بازبین مستقل بماند؛ گزینه Prevent self-review باید در Settings فعال باشد.

Workflow فقط روی `main` و پس از تأییدهای بالا اجرا می‌شود. پیش از ایجاد Tag/Release، Validator بسته، رکورد حقوق، هشت حوزه تأیید و تطبیق SHA-256 با ZIP و سه Manifest را بررسی می‌کند؛ سپس سه آرشیو و فایل‌های QA/Manifest/Checksum را در GitHub Release بارگذاری می‌کند. برای این روش Secret جداگانه لازم نیست؛ از `GITHUB_TOKEN` موقت با مجوز `contents: write` استفاده می‌شود.


پیش‌نیاز: GitHub CLI با حساب دارای مجوز Push/Release و Clone به‌روز از main.

```powershell
gh auth login
gh repo clone HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit
cd IoT-sensor-integrity-mentor-kit
git pull --ff-only origin main
# اسکریپت PowerShell قدیمی عمداً غیرفعال است؛ انتشار فقط از Environment محافظت‌شده GitHub Actions مجاز است.
```

اسکریپت PowerShell محلی دیگر Release نمی‌سازد تا نتواند Required reviewer و Prevent self-review در GitHub Environment را دور بزند. برای انتشار عمومی فقط روش GitHub Actions بالا را استفاده کنید؛ Validator حقوق و Hash روی همان Workflow اجرا می‌شوند.

هیچ Token یا Secret داخل مخزن ذخیره نمی‌شود.

## ۳. موارد خارج از اختیار اسکریپت‌ها

این دو اسکریپت فقط مدیریت انتشار و شاخه را تکمیل می‌کنند. تصمیم حقوقی مالک درباره License/Attribution دارایی‌های ثالث، دیتاست واقعی مجاز و Ground Truth مستقل، Gateway/HIL و GPU/CUDA واقعی، IdP/MFA، Broker PKI/ACL، KMS/Vault/HSM، SIEM، Redis/PostgreSQL HA و DR همچنان به مالک، مجوز و محیط بیرونی نیاز دارند. این موارد تا دریافت شواهد واقعی Partial یا Blocked می‌مانند.

## Validator مشترک و شواهد آزمون

منطق کنترل انتشار در `scripts/validate_v1_6_release.py` متمرکز شده است. این ابزار از کتابخانه استاندارد Python استفاده می‌کند و در Python CI، Workflow دستی انتشار و اسکریپت PowerShell محلی فراخوانی می‌شود. تست‌های منفی و مثبت در `tests/test_release_validator.py` قرار دارند.

آخرین اجرای تأییدشده کد روی SHA `cf6ca8979759f4a460d4669648f0037a2c69fbe5b8eab9da8758441b475c1e08`: Python CI #51418904166 (۷/۷ Job؛ ۷۰۰ passed و ۱۸ skipped در هر Python)، Clean OS #51418904344 (۴/۴ Runner)، Gitleaks #51418904214، SBOM/`pip-audit` #51418904267 و Synthetic Detector Benchmark #51418904283. Benchmark Artifact #17699891280 را آپلود کرد. لینک‌ها: [Python CI](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51418904166)، [Clean OS](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51418904344)، [Gitleaks](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51418904214)، [SBOM](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51418904267)، [Benchmark](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51418904283).

