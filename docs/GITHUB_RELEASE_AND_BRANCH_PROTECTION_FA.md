# وضعیت حفاظت شاخه و انتشار رسمی GitHub — نسخه ۱٫۶

**تاریخ ممیزی:** ۲۴ دسامبر ۲۰۲۶  
**روش اجرای مالک:** فقط از رابط وب GitHub؛ بدون Terminal، Git CLI، PowerShell یا GitHub CLI.

> راهنمای قدم‌به‌قدم و تصویری‌تر: [تکمیل نهایی فقط با رابط وب GitHub](GITHUB_ONLY_FINALIZATION_GUIDE_FA.md).

## ۱. وضعیت زنده مخزن

- شاخه `main` در API GitHub برابر `protected=true` است.
- تعداد Required Status Checkها: **۱۳ از ۱۳**.
- Enforcement: **everyone**؛ مدیران نیز از حفاظت مستثنا نیستند.
- Required Checks: `test (3.11)`, `test (3.12)`, `redis-integration`, `postgres-integration`, `timescale-integration`, `api-integration`, `mqtt-bridge`, چهار Runner ویندوز/اوبونتو، `Scan complete Git history for secrets` و `dependency-review`.
- Merge هر Pull Request حداقل یک **Approving review مستقل از کاربر دارای Write access** می‌خواهد. نویسندهٔ PR نمی‌تواند PR خودش را Approve کند.
- PR #16 و PR #18 ادغام شده‌اند. PR #19 تغییرات تفکیک Scope وابستگی‌های ساخت، SBOM/License Audit و قفل حقوق انتشار را ارائه می‌کند و تا دریافت تأیید مستقل باز می‌ماند.
- Dependency Review روی PRهای واقعی موفق است. Pillow 13.0.0 هنوز یک یافته Moderate در Scope توسعه دارد؛ هشدار آن عمداً قابل مشاهده است و نسخه وصله‌شده محسوب نمی‌شود.
- GitHub Release/Tag رسمی `v1.6` هنوز وجود ندارد.

## ۲. Required Checks شاخه main

وضعیت فعلی از API GitHub تأیید شده است؛ بنابراین Rule جدید نسازید و تنظیمات را بی‌دلیل دوباره تغییر ندهید. اگر در آینده نیاز به بازبینی داشتید:

1. مخزن را باز کنید و به **Settings → Branches** بروید.
2. Rule موجود با الگوی `main` را انتخاب و **Edit** کنید؛ Rule تکراری نسازید.
3. اطمینان حاصل کنید گزینه **Require a pull request before merging** روشن است.
4. حداقل **۱ Approving review** لازم باشد و گزینه **Dismiss stale approvals when new commits are pushed** روشن باشد.
5. گزینه **Require status checks to pass before merging** روشن باشد و ۱۳ نام ثبت‌شده در بخش وضعیت زنده حضور داشته باشند.
6. گزینه **Require branches to be up to date before merging** روشن باشد.
7. گزینه **Require conversation resolution before merging** روشن باشد.
8. گزینه **Do not allow bypassing the above settings** روشن باشد تا مدیران نیز نتوانند حفاظت را دور بزنند.
9. Force Push و Branch Deletion مجاز نباشند.
10. تنظیمات را Save کنید و دوباره API شاخه یا صفحه Branches را بررسی کنید.

Helper اسکریپت `scripts/configure_main_branch_protection.ps1` برای ممیزی/بازسازی سیاست باقی مانده است؛ اجرای محلی آن برای وضعیت فعلی لازم نیست.

## ۳. وضعیت Dependency Graph و Dependabot

- Dependency Graph فعال است؛ شاهد عملی آن اجرای موفق `dependency-review` روی Pull Requestهای واقعی است.
- Dependabot pip monitoring در PR #19 برای مسیر ریشه و `/docs/releases/*/source` گسترش یافته است.
- روشن بودن مستقل **Dependabot alerts** و **Dependabot security updates** هنوز از Settings مالک باید تأیید شود:
  **Settings → Security → Code security and analysis**.
- آسیب‌پذیری Pillow 13.0.0 با GHSA-rr9w-vmjp-9cg9 در Scope توسعه به‌صورت هشدار ثبت می‌شود. هیچ‌یک از Workflowها آن را وصله‌شده اعلام نمی‌کنند.

## ۴. قفل حقوقی قبل از انتشار عمومی v1.6

سه ZIP، Manifest، QA و Checksum در مخزن موجودند، اما وجود فایل‌ها به معنی مجوز بازتوزیع یا ساخته‌شدن Release رسمی نیست.

### رکورد حقوق و مجوز

فایل زیر در PR #19 اضافه شده است:

`docs/releases/v1.6/RIGHTS_APPROVAL_FA_v1.6.json`

وضعیت فعلی آن **pending** است. صاحب حق باید فقط پس از بررسی واقعی:

- `status` را به `approved` تغییر دهد؛
- نام، سمت، GitHub username و زمان ISO-8601 دارای Timezone را تکمیل کند؛
- هشت حوزه `review_scope` را فقط در صورت تأیید واقعی `confirmed=true` کند؛
- برای هر حوزه حداقل یک URL یا مسیر مدرک ثبت کند؛
- بیانیهٔ روشن تأیید حقوق انتشار را تکمیل کند؛
- SHA-256 آرشیو را بدون تغییر باقی بگذارد، مگر آنکه بسته عوض شده باشد و تأیید جدید لازم شود.

هشت حوزه شامل مالکیت کد و تصاویر تولیدی، متن و نقل‌قول/استاندارد ثالث، مواد رسمی مسابقه و بارم‌بندی، فونت/تصویر/آیکون/علامت تجاری، Dataset و داده نمونه، شرایط Embed فونت، Notice/Attribution و محتویات قابل بازتوزیع هر سه ZIP هستند.

Validator `scripts/validate_release_rights.py` موارد زیر را کنترل می‌کند:
- وضعیت approved و هویت صاحب حق؛
- یکسان بودن GitHub username ثبت‌شده با حسابی که Workflow را Dispatch می‌کند؛
- وجود شواهد برای هر هشت حوزه؛
- Timezone زمان تأیید؛
- SHA-256 آرشیو در فایل تأیید، `ZIP_SHA256.txt`، `ROLE_PACKAGE_SHA256.txt`، Role Manifest و بایت‌های ZIP واقعی.

### Environment محافظت‌شده

مالک مخزن باید در **Settings → Environments** یک Environment با نام دقیق `v1.6-public-release` بسازد:

1. Deployment branch را به `main` محدود کند.
2. در **Required reviewers** حداقل یک بازبین مستقل تعیین کند.
3. گزینه **Prevent self-review** را روشن کند تا اجراکنندهٔ Workflow نتواند خودش همان Deployment را تأیید کند.
4. در صورت نمایش گزینه منع Bypass مدیران، آن را فعال کند.
5. تغییرات را Save کند و وجود Protection rule را در صفحه Environment بررسی کند.

Required reviewers و Prevent self-review بر اساس قابلیت‌های GitHub Environments هستند؛ در طرح‌های Free/Pro/Team این قابلیت برای Repositoryهای عمومی در دسترس است. <Link url="https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments" title="مستند رسمی GitHub درباره Environments"/>.

## ۵. اجرای انتشار فقط از GitHub Actions

پس از تکمیل رکورد حقوق و پیکربندی Environment:

1. تب **Actions** را باز کنید.
2. Workflow با نام **Publish v1.6 GitHub Release** را انتخاب کنید.
3. **Run workflow** را بزنید و Branch را روی `main` قرار دهید.
4. هر دو ورودی `confirm_release` و `rights_approval` را فقط پس از تأیید واقعی روی `yes` بگذارید.
5. حساب Dispatch‌کننده باید با `approved_by.github_username` ثبت‌شده یکسان باشد.
6. Job به Environment محافظت‌شده می‌رود و تا تأیید بازبین مستقل در حالت Waiting می‌ماند.
7. پس از Approve شدن Environment، Validator نسخه و Validator حقوق اجرا می‌شوند. اگر حتی یک بخش ناقص یا Hash ناسازگار باشد، Release ساخته نمی‌شود.
8. بعد از موفقیت، صفحه Releases را باز کنید و Tag، URL و همه Assets را بررسی کنید.
9. لینک Release و Screenshot صفحه Assets را در Issue شماره ۱۵ ثبت کنید؛ Hash فایل دانلودشده را نیز جداگانه Verify کنید.

**مهم:** ورودی‌های yes به‌تنهایی کافی نیستند. فایل حقوقی pending، حساب تأییدکنندهٔ متفاوت، Environment بدون تأیید یا اختلاف Hash باید مانع انتشار شود.

### مسیرهای انتشار قدیمی

`scripts/publish_release_v1_6.ps1` عمداً غیرفعال است تا نتواند Environment و بازبینی مستقل را دور بزند. انتشار عمومی فقط از Workflow محافظت‌شدهٔ GitHub Actions مجاز است.

## ۶. مواردی که کد/Workflow به‌تنهایی نمی‌تواند تأیید کند

- مجوز بازنشر متن‌های اقتباسی، مواد رسمی مسابقه، Datasetها و علائم تجاری؛
- امضای صاحب حق برای هر هشت حوزه؛
- فعال بودن مستقل Dependabot alerts و security updates در Settings؛
- Dataset واقعی دارای مجوز، Ground Truth مستقل و ارزیابی Cross-Device/Cross-Time/Cross-Plant؛
- پذیرش Desktop/Office/چاپ؛
- IdP/MFA، KMS/Vault/HSM، Broker PKI/mTLS/ACL، SIEM/WORM، HA و Backup/DR واقعی؛
- Gateway/Sensor/HIL و GPU/CUDA روی سخت‌افزار هدف.

تا ثبت مدرک این موارد، نباید وضعیت آنها PASS اعلام شود.

## ۷. شواهد و منابع

- [Issue نهایی‌سازی شماره ۱۵](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/issues/15)
- [PR #19 — قفل مجوز و وابستگی‌ها](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/19)
- [راهنمای مرورگری کامل](GITHUB_ONLY_FINALIZATION_GUIDE_FA.md)
- [ثبت حقوق و Attribution نسخه ۱٫۶](releases/v1.6/ASSET_RIGHTS_REGISTER_FA.md)
