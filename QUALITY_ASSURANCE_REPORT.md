# گزارش تضمین کیفیت و وضعیت شواهد

**Repository:** HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit  
**تاریخ ثبت:** ۲۰ دسامبر ۲۰۲۶  
**شاخه:** main

این گزارش تنها نتایج دارای شاهد را PASS اعلام می‌کند. سبز بودن Python CI به معنی تأیید انتشار PDF، پذیرش مستقل ویندوز/لینوکس یا اعتبارسنجی میدانی نیست.

## ۱. آخرین آزمون‌های خودکار

| اجرا | Commit | کنترل | نتیجه ثبت‌شده |
|---|---|---|---|
| [Python CI #50678044226](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50678044226) | 67742eb | Python 3.11، Python 3.12، API، Redis، PostgreSQL | ۵ از ۵ موفق |
| [Python CI #50677957638](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50677957638) | eb65562 | Python unit/integration suite برای پروژه مرجع و مستندات نصب | موفق |
| [Build v1.6 #50680244854](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50680244854) | 0f3e6e7 | بازتولید PDF/DOCX/PPTX و بسته انتشار | در زمان ثبت این سند در حال اجرا |
| [Validate v1.6 #50680245038](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50680245038) | 0f3e6e7 | کنترل کیفیت بصری/ساختاری خروجی انتشار | در زمان ثبت این سند در حال اجرا |
| [Python CI #50680244895](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50680244895) | 0f3e6e7 | پنج Job آزمون کد | دو نسخه Python موفق؛ سه Integration در حال اجرا |

## ۲. قابلیت‌های دارای شاهد کد/آزمون

- تولید داده مصنوعی چندحسگری و Metadata مبتنی بر Seed.
- شش تبدیل آفلاین FDI، Replay، Freezing، Drift، Spike و Cross-Sensor Inconsistency.
- Baselineهای آماری و ارزیابی Point/Event.
- مسیر نمونه reference-project از Generator تا Calibration/Detection/Metrics و SQLite؛ تست انتها‌به‌انتها در CI.
- ذخیره‌سازی SQLite و PostgreSQL؛ PostgreSQL 16 در Integration CI آزمون می‌شود.
- HMAC/Nonce برای دریافت دستگاه و آزمون Redis واقعی.
- OIDC/JWT Resource Server برای خواندن Model Registry همراه با Role، Scope برابر models:read و Authorization Audit پایدار در system_logs.
- Model Artifact Registry، Model Monitoring، Explainability و Conformal Uncertainty در سطح و دامنه‌ای که در مستندات هر مؤلفه شرح داده شده است.

## ۳. کیفیت اسناد فارسی و انتشار

منبع ساخت نسخه ۱٫۶ به فونت خواناتر Noto Sans Arabic تغییر کرده است. QA قبلیِ همین منبع، دو صفحه سفید انتهایی را در Module 04 و Handbook شناسایی کرده بود؛ بازتولید مجدد و اصلاح پاراگراف‌های انتهایی در Commit 0f3e6e7 انجام شده و نتیجه نهایی باید از Workflowهای جاری تأیید شود.

مواردی که تنها پس از موفقیت Workflow قابل PASS شدن هستند:
- شمارش و کامل‌بودن ۵۹ PDF، ۳۸ DOCX و ۲۱ PPTX.
- نبود صفحه خالی در تمام PDFها.
- حفظ RTL پاراگراف‌های فارسی، جدول‌ها و متن اسلایدها.
- تطبیق فونت فارسی در خروجی‌های Word/PowerPoint.
- نبود پرتره/تصویر شخصی در مجموعه خروجی.
- تولید Preview Sheetها و Manifest/SHA256 نهایی.

## ۴. موارد باقی‌مانده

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

- PASS: آزمون/Workflow موفق و قابل ارجاع.
- PARTIAL: پیاده‌سازی یا پوشش ناقص.
- PENDING: آزمون یا شاهد هنوز تولید نشده است.
- BLOCKED: وابسته به مجوز داده، سرویس بیرونی یا تصمیم مالک.
- EXTERNAL: مسئولیت Identity Provider یا محیط استقرار است، نه این مخزن.

ماتریس تفصیلی ۱۷۱ الزام در docs/MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md نگهداری می‌شود. هیچ عدد عملکردی یا ادعای میدانی بدون Artifact، Seed، Split و پروتکل آزمون گزارش نمی‌شود.
