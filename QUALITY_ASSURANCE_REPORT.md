# گزارش تضمین کیفیت و وضعیت شواهد

**Repository:** HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit  
**شاخه:** main  
**وضعیت نهایی ثبت‌شده:** ۲۰ دسامبر ۲۰۲۶

این گزارش وضعیت کد، آزمون‌ها و بسته انتشار را از هم جدا می‌کند. PASS فقط برای کنترل‌هایی ثبت شده که GitHub Actions یا Artifact قابل بازبینی آن را تأیید کرده‌اند. این گزارش پذیرش میدانی/HIL یا تأیید Production را ادعا نمی‌کند.

## ۱. آخرین آزمون‌های خودکار

| اجرا | Commit | کنترل | نتیجه |
|---|---|---|---|
| [Python CI #50681472165](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50681472165) | 0d77f43 | Python 3.11، Python 3.12، API، Redis، PostgreSQL؛ شامل آزمون ده پروژه کوچک | **۵ از ۵ موفق** |
| [Python CI #50681399180](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50681399180) | eafc744 | آزمون‌های کامل پروژه مرجع، نمونه‌های کوچک، API و سرویس‌های DB/Redis | **۵ از ۵ موفق** |
| [Build v1.6 #50681240101](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50681240101) | fbfeaea | بازتولید PDF/DOCX/PPTX، ZIP، Manifest و Push فایل‌های انتشار | **موفق** |
| [Validate v1.6 #50681240145](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50681240145) | fbfeaea | کنترل ساختار، تعداد فایل‌ها، فونت، RTL، ZIP و checksumها | **موفق** |

**Commit انتشار باینری:** `83baab257a13`  
**آخرین Commit آزمون کد:** `0d77f438e140`

## ۲. کنترل کیفیت بسته فارسی نسخه ۱٫۶

گزارش QA تولیدشده توسط Workflow اعتبارسنجی، این نتایج را ثبت کرده است:

| کنترل | نتیجه |
|---|---:|
| PDF | ۵۹ فایل |
| تعداد صفحات PDF | ۴۶۹ صفحه |
| DOCX قابل ویرایش | ۳۸ فایل |
| PPTX قابل ویرایش | ۲۱ فایل |
| ارائه مستقل ماژول‌ها | ۱۹ PPTX و ۱۹ PDF |
| جزوه‌های ۱۹ ماژول | ۱۹ DOCX |
| راهنمای مستقل حمله | ۶ DOCX |
| RTL پاراگراف‌های فارسی Word | ۱۰۰٪ |
| RTL متن فارسی Runها در Word | ۱۰۰٪ |
| RTL جدول‌های Word | ۱۰۰٪ |
| RTL پاراگراف‌های فارسی PowerPoint | ۱۰۰٪ |
| فونت فارسی خروجی | Noto Sans Arabic |
| تخلف فونت در PPTX | صفر |
| صفحات خالی/خطای صفحات PDF | صفر |
| پرتره یا تصویر شخصی | صفر |
| دارایی تصویری بسته | ۲۶ |
| Preview Sheetهای QA | ۳۷ |

کنترل QA تمام صفحات را برای صفحه خالی، نویسه جایگزین و بیرون‌زدگی متن بررسی کرده است؛ فهرست خطاهای صفحات خالی صفر است. نمونه‌های Contact Sheet کتابچه و ارائه اصلی نیز به‌صورت دیداری بررسی شده‌اند.

فایل‌های انتشار شامل ZIP، `RELEASE_MANIFEST_FA_v1.6.json`، `SHA256SUMS.txt` و `ZIP_SHA256.txt` هستند. Workflow اعتبارسنجی، تطبیق SHA-256 فایل‌های Manifest و CRC بسته ZIP را با موفقیت انجام داده است.

- [بسته ZIP نسخه ۱٫۶](docs/releases/v1.6/files/IoT_Sensor_Integrity_Deliverables_FA_v1.6.zip)
- [گزارش QA تولیدشده](docs/releases/v1.6/files/QA_REPORT_FA_v1.6.json)
- [Manifest فایل‌ها](docs/releases/v1.6/files/RELEASE_MANIFEST_FA_v1.6.json)
- [فهرست SHA-256](docs/releases/v1.6/files/SHA256SUMS.txt)

## ۳. قابلیت‌های دارای شاهد کد/آزمون

- تولید داده مصنوعی چندحسگری و Metadata مبتنی بر Seed.
- شش سناریوی آفلاین FDI، Replay، Freezing، Drift، Spike و Cross-Sensor Inconsistency.
- Baselineهای آماری و ارزیابی Point/Event.
- مسیر `reference-project` از Generator تا Calibration/Detection/Metrics و SQLite؛ تست انتها‌به‌انتها سبز.
- ده پروژه کوچک قابل اجرا در `examples/small_projects/` با آزمون یکپارچه؛ هر ده مسیر در Python CI اجرا می‌شوند.
- ذخیره‌سازی SQLite و PostgreSQL؛ Integration واقعی PostgreSQL 16 در CI.
- HMAC/Nonce برای دریافت دستگاه و آزمون Redis واقعی.
- OIDC/JWT Resource Server برای خواندن Model Registry همراه با Role، Scope برابر `models:read` و Authorization Audit پایدار در `system_logs`.
- Model Artifact Registry، Model Monitoring، Explainability و Conformal Uncertainty در سطح و دامنه‌ای که در مستندات هر مؤلفه شرح داده شده است.

## ۴. موارد باقی‌مانده و مرز پذیرش

| مورد | وضعیت | شاهد/اقدام لازم |
|---|---|---|
| پذیرش مستقل Windows | Pending | نصب روی محیط تمیز و ذخیره Log |
| پذیرش مستقل Ubuntu | Pending | نصب روی محیط تمیز و ذخیره Log |
| MQTT/mTLS | Pending | پیاده‌سازی و Integration Test |
| MFA، مدیریت حساب و صدور/تمدید Token | External | تنظیم Identity Provider |
| TLS، Rate Limit، KMS/Vault/HSM | Deployment dependent | سخت‌سازی محیط Production |
| SIEM مرکزی و نگهداری Audit | Pending | انتقال امن، retention، tamper-evidence و alert routing |
| Benchmark چندSeed و Cross-Domain | Partial | آزمایش مجاز و گزارش پراکندگی |
| دیتاست واقعی | Blocked تا بررسی مجوز | تأیید License، دسترسی، نسخه و Label |
| Classifier عملیاتی نوع حمله/حسگر/زمان | Partial | جداسازی Ground Truth و آزمون بدون Leakage |
| Backup/Restore و Load Test عملیاتی | Partial | سناریوی بازیابی و benchmark ثبت‌شده |
| پذیرش سخت‌افزاری/HIL | Pending | Gateway و حسگر واقعی در محیط مجاز |

## ۵. سیاست وضعیت

- **PASS:** آزمون/Workflow موفق و قابل ارجاع.
- **PARTIAL:** پیاده‌سازی یا پوشش ناقص.
- **PENDING:** آزمون یا شاهد هنوز تولید نشده است.
- **BLOCKED:** وابسته به مجوز داده، سرویس بیرونی یا تصمیم مالک.
- **EXTERNAL:** مسئولیت Identity Provider یا محیط استقرار است، نه این مخزن.

ماتریس تفصیلی ۱۷۱ الزام در `docs/MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md` نگهداری می‌شود. هیچ عدد عملکردی یا ادعای میدانی بدون Artifact، Seed، Split و پروتکل آزمون گزارش نمی‌شود.
