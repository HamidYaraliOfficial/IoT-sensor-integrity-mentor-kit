# گزارش تضمین کیفیت و وضعیت شواهد

**Repository:** HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit  
**شاخه:** main  
**وضعیت نهایی ثبت‌شده:** ۲۱ دسامبر ۲۰۲۶

این گزارش وضعیت کد، آزمون‌ها و بسته انتشار را از هم جدا می‌کند. PASS فقط برای کنترل‌هایی ثبت شده که GitHub Actions یا Artifact قابل بازبینی آن را تأیید کرده‌اند. این گزارش پذیرش میدانی/HIL یا تأیید Production را ادعا نمی‌کند.

## ۱. آخرین آزمون‌های خودکار

| اجرا | Commit | کنترل | نتیجه |
|---|---|---|---|
| [Python CI #50724047459](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50724047459) | 5f62b78 | Python 3.11/3.12، API، Redis 8 و PostgreSQL | **۵ از ۵ موفق** |
| [Clean OS acceptance #50724047472](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50724047472) | 5f62b78 | Windows و Ubuntu × Python 3.11/3.12، CLI فارسی، Benchmark smoke و Ruff | **۴ از ۴ موفق** |
| [Gitleaks #50724047392](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50724047392) | 5f62b78 | اسکن تاریخچه کامل Git، ۴۲۵ Commit/۹٫۹۳ MB | **موفق؛ بدون Secret تازه** |
| [SBOM + pip-audit #50724047503](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50724047503) | 5f62b78 | CycloneDX 1.6؛ ۷۲ مؤلفه؛ ۷۱ وابستگی ثالث؛ Redis 8.2.1 | **موفق؛ صفر CVE شناخته‌شده** |
| [Benchmark #50724047512](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50724047512) | 5f62b78 | ۳ Seed × ۳ Level × ۶ Detector؛ ۵۴ اجرا، ۱۸ تجمیع | **موفق؛ Artifact تولید شد** |
| [Dashboard smoke #50721683859](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50721683859) | 31c12fb | اجرای آفلاین Streamlit | **موفق** |
| [Deep Learning CPU #50721683957](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50721683957) | 31c12fb | آزمون‌های PyTorch CPU | **موفق** |
| [ML attack validation #50723187264](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50723187264) | a180e68 | Group Split، طبقه‌بندی نوع حمله، شبیه‌ساز و آزمایش مصنوعی v0.4 | **موفق؛ خروجی نسبت به فایل موجود تغییر نکرد و Commit جدیدی لازم نشد** |
| [Release v1.3 #50724047456](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50724047456) | 5f62b78 | بازسازی و انتشار: ۲۹ PDF، ۲۷ DOCX، ۲ PPTX؛ خروجی در commit 8eccdd9 با setup-python SHA-pinned | **موفق** |
| [Release v1.4 #50724047492](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50724047492) | 5f62b78 | بازسازی و انتشار: ۵۹ PDF، ۳۸ DOCX، ۲۱ PPTX؛ خروجی در commit fa36070 با setup-python SHA-pinned | **موفق؛ rebase/push موفق** |
| [Release v1.5 #50724047511](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50724047511) | 5f62b78 | بازسازی و انتشار: ۵۹ PDF، ۳۸ DOCX، ۲۱ PPTX؛ خروجی در commit 956b944 با setup-python SHA-pinned | **موفق؛ rebase/push موفق** |
| [Build v1.6 #50681240101](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50681240101) | fbfeaea | بازتولید PDF/DOCX/PPTX، ZIP، Manifest و Push فایل‌های انتشار | **موفق** |
| [Validate v1.6 #50681240145](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50681240145) | fbfeaea | کنترل ساختار، تعداد فایل‌ها، فونت، RTL، ZIP و checksumها | **موفق** |

**Commit انتشار باینری نسخه ۱٫۶:** `83baab257a13`  
**Commit کد/پیکربندی آزموده‌شده:** `5f62b78ccf9cf12c9c6cecb055e05783256f2a8c61a2ff4934a903cd419d515e`  
**Commitهای انتشار ماشینی پس از آزمون کد:** `8eccdd9` (v1.3)، `fa36070` (v1.4) و `956b944` (v1.5)؛ این Commitها فقط باینری‌ها و Manifestهای بسته‌های مربوط را اضافه کردند و سورس/پیکربندی آزموده‌شده را تغییر ندادند.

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
| پذیرش GitHub-hosted Windows/Ubuntu | PASS | چهار Runner مستقل در Python 3.11/3.12 موفق؛ پذیرش دستی روی Desktop کاربر جداست |
| Benchmark چندSeed و چندLevel | PASS برای اجرای مصنوعی | ۵۴ اجرای Detector و ۱۸ تجمیع؛ محدودیت F1 پایین Baselineها در بخش نتایج ثبت شده است |
| MQTT/mTLS | Pending | پیاده‌سازی و Integration Test |
| MFA، مدیریت حساب و صدور/تمدید Token | External | تنظیم Identity Provider |
| TLS، Rate Limit، KMS/Vault/HSM | Deployment dependent | سخت‌سازی محیط Production |
| SIEM مرکزی و نگهداری Audit | Pending | انتقال امن، retention، tamper-evidence و alert routing |
| Cross-Domain و داده واقعی | Pending/Blocked | داده دارای مجوز، Split مستقل و Ground Truth معتبر لازم است |
| SBOM و ممیزی وابستگی‌ها | PASS | ۷۲ مؤلفه CycloneDX، ۷۱ بسته ثالث Pin‌شده، صفر آسیب‌پذیری شناخته‌شده؛ FileLock 4.7.0 |
| سیاست به‌روزرسانی وابستگی‌ها | PASS — first cycle reviewed | چهار PR ساخته شد؛ checkout v7.0.1، setup-python v7 و Redis 8.2.1 پذیرفته شدند؛ pandas کمتر از ۳ تا آزمون واقعی v3 حفظ شد؛ ادغام خودکار غیرفعال است |
| اسکن تاریخچه Secret | PASS | ۴۲۵ Commit و حدود ۹٫۹۳ MB تا Commit آزموده‌شده؛ یک Fingerprint دقیق تست ساختگی تاریخی مستثنا شده است |
| Pin کردن GitHub Actions | PASS | ۲۷ ارجاع Action در ۱۳ Workflow؛ همه با SHA ثابت ۴۰ کاراکتری Pin شده‌اند؛ هیچ Tag متغیر باقی نمانده است |
| دیتاست واقعی | Blocked تا بررسی مجوز | تأیید License، دسترسی، نسخه و Label |
| Classifier عملیاتی نوع حمله/حسگر/زمان | Partial | جداسازی Ground Truth و آزمون بدون Leakage |
| Backup/Restore و Load Test عملیاتی | Partial | سناریوی بازیابی و benchmark ثبت‌شده |
| پذیرش سخت‌افزاری/HIL | Pending | Gateway و حسگر واقعی در محیط مجاز |
| Branch protection و Required status checks | BLOCKED / اقدام مدیریتی GitHub | API در آخرین بررسی main را با protected=false گزارش کرد؛ فعال‌سازی نیازمند مجوز مدیریتی مخزن است |

## ۵. سیاست وضعیت

- **PASS:** آزمون/Workflow موفق و قابل ارجاع.
- **PARTIAL:** پیاده‌سازی یا پوشش ناقص.
- **PENDING:** آزمون یا شاهد هنوز تولید نشده است.
- **BLOCKED:** وابسته به مجوز داده، سرویس بیرونی یا تصمیم مالک.
- **EXTERNAL:** مسئولیت Identity Provider یا محیط استقرار است، نه این مخزن.

ماتریس تفصیلی ۱۷۱ الزام در `docs/MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md` نگهداری می‌شود. هیچ عدد عملکردی یا ادعای میدانی بدون Artifact، Seed، Split و پروتکل آزمون گزارش نمی‌شود.


## وضعیت تجمیعی آخرین Commit آزموده‌شده

- Python CI: ۵ از ۵ Job موفق.
- پذیرش تمیز GitHub-hosted: Windows و Ubuntu روی Python 3.11/3.12، هر چهار Runner موفق.
- Gitleaks: ۴۲۵ Commit و حدود ۹٫۹۳ MB تا Commit آزموده‌شده، بدون Secret تازه.
- SBOM/CVE: ۷۲ component، ۷۱ وابستگی ثالث، صفر آسیب‌پذیری شناخته‌شده؛ Redis 8.2.1 ممیزی شد.
- Release: نسخه‌های ۱٫۳، ۱٫۴ و ۱٫۵ بازساخته و Push شدند؛ ZIP نسخه‌های ۱٫۴ و ۱٫۵ به‌ترتیب ۷۲٫۳۱ و ۵۶٫۸۵ MB هستند و GitHub هشدار توصیه ۵۰ MB صادر کرد، اما فایل‌ها را پذیرفت.
- Benchmark مصنوعی: ۹ سناریو، ۵۴ اجرای Detector، ۱۸ تجمیع؛ Macro-F1 پایین است و این خروجی یک خط مبنای ضعیف آموزشی است، نه ادعای عملکرد صنعتی.
