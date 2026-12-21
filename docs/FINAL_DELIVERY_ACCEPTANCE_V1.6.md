<div dir="rtl" align="right">

# معیار پذیرش نهایی و وضعیت شواهد — نسخه ۱٫۶
**پروژه:** IoT Sensor Integrity Mentor Kit  
**تاریخ ثبت:** ۲۱ دسامبر ۲۰۲۶

وضعیت تفصیلی الزامات در [ماتریس پوشش ۱۷۱ الزام](MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md) نگهداری می‌شود. وجود سند یا تست به‌تنهایی معادل تکمیل قابلیت Production نیست.

## ۱. معیار آموزشی

| شناسه | معیار | وضعیت | شاهد یا مانع |
|---|---|---|---|
| EDU-01 | پوشش ۱۹ ماژول | Partial | ۱۹ جزوه و Deck مستقل موجود؛ عمق برخی بخش‌ها نیاز به بازبینی دارد |
| EDU-02 | شش راهنمای حمله | Partial | شش راهنما وجود دارند؛ تکمیل تمام کد/آزمایش/محدودیت هر حمله باز است |
| EDU-03 | متن تدریس منتور | Partial | Notes و Speaker Script موجود؛ متن گفتاری هر زیربخش کامل تأیید نشده |
| EDU-04 | تمرین و پاسخ‌نامه | Partial | نمونه‌ها موجود؛ پوشش تمام جلسات باید ردیابی شود |
| EDU-05 | منابع معتبر | Partial | فایل Bib و راهنما موجود؛ تطبیق DOI/مجوز/نسخه تمام منابع لازم است |
| EDU-06 | کیفیت PDF و راست‌چین | PASS در QA خودکار نسخه ۱٫۶ | ۵۹ PDF/۴۶۹ صفحه، ۳۸ DOCX، ۲۱ PPTX؛ Noto Sans Arabic؛ RTL پاراگراف/Run/جدول Word و PPTX برابر ۱۰۰٪؛ صفر صفحه خالی؛ ۳۷ Preview Sheet |
| EDU-07 | نام تهیه‌کننده | Partial | در اسناد اصلی درج شده؛ تمام فایل‌های جداگانه باید کنترل شوند |

## ۲. معیار نرم‌افزاری

| شناسه | معیار | وضعیت | شاهد یا مانع |
|---|---|---|---|
| SW-01 | ساختار ماژولار و قابل نصب | Implemented baseline | pyproject.toml و src/ |
| SW-02 | شش شبیه‌ساز آفلاین | Implemented baseline | attacks/scenarios.py و آزمون‌ها |
| SW-03 | Partial / synthetic benchmark complete | شش Detector؛ ۳ Seed × ۳ Level × ۶ روش، ۵۴ اجرا و ۱۸ تجمیع؛ Point/Event metrics و Hash دیتاست ثبت شده | Macro-F1 Baselineها پایین است؛ calibration، threshold analysis، ML/DL چنددیتاستی و داده میدانی باز است |
| SW-04 | پروژه انتها‌به‌انتها | Implemented baseline / CI pass | reference-project CLI؛ آزمون Generator→Detector→Metrics→SQLite |
| SW-05 | Automated CI PASS / manual acceptance partial | Python CI پنج‌Job، API، Redis/PostgreSQL واقعی و ماتریس Windows/Ubuntu × Python 3.11/3.12 موفق؛ پذیرش دستی روی میزکار و HIL جداست |
| SW-06 | XAI/Uncertainty/Monitoring | Partial | اجزای پایه موجود؛ آزمون چنددامنه‌ای و عملیات تولیدی باز است |
| SW-07 | چرخش و ابطال کلید دستگاه | Partial / audited OIDC admin route implemented and CI-tested | `DeviceKeyStore.reload_from_environment()`؛ `POST /api/v1/admin/device-keys/reload` با Role مدیریتی، Scope `device-keys:rotate`، Audit intent/result و ده تست API؛ API suite در CI: ۵۱ passed؛ PostgreSQL credential audit نیز تست شده | fan-out هماهنگ همه Workerها/Hostها، watcher/orchestrator، KMS/Vault/HSM و سخت‌سازی Production باقی است |

## ۳. معیار دیتاست

| شناسه | معیار | وضعیت | شاهد یا مانع |
|---|---|---|---|
| DATA-01 | داده سالم و شش حمله | Implemented synthetic | Dataset Builder و Metadata |
| DATA-02 | برچسب نقطه‌ای و رخدادی | Implemented synthetic | label، attack_type و attack_event_id |
| DATA-03 | Seed و Metadata/Hash | Partial | Metadata و SHA در پروژه مرجع؛ Registry نسخه immutable سراسری لازم است |
| DATA-04 | داده واقعی مجاز | Blocked تا بررسی مجوز | هر Dataset عمومی باید از نظر دسترسی/License/Label بررسی شود |
| DATA-05 | کیفیت و تعمیم داده | Partial | سه Level مصنوعی؛ کالیبراسیون Plant و Cross-Domain واقعی موجود نیست |

## ۴. معیار پایگاه داده

| شناسه | معیار | وضعیت | شاهد یا مانع |
|---|---|---|---|
| DB-01 | SQLite | Implemented baseline | Store، Schema و تست ذخیره‌سازی |
| DB-02 | PostgreSQL | Implemented baseline | PostgresStore و Integration در CI با PostgreSQL 16 |
| DB-03 | Schema و Referential Integrity | Partial | Schema موجود؛ Migration/CRUD/Benchmark کامل‌تر نیاز است |
| DB-04 | Backup/Restore | Partial / آزمون محلی CI | پروژه کوچک ۱۰ بقای Measurement، Prediction و Experiment را در Backup/Restore SQLite بررسی می‌کند؛ Disaster Recovery عملیاتی همچنان باز است |
| DB-05 | امنیت دیتابیس | Partial / امنیت نرم‌افزاری بهبود‌یافته | Query پارامتری، Audit انسانی/دستگاهی، Transaction اتمیک؛ FileLock>=4.7.0؛ SBOM شامل ۷۲ مؤلفه و pip-audit برای ۷۱ وابستگی ثالث با صفر CVE شناخته‌شده | Role عملیاتی، encryption، SIEM مرکزی و DR همچنان باز است |

## ۵. معیار پژوهشی و ارزیابی

| شناسه | معیار | وضعیت | شاهد یا مانع |
|---|---|---|---|
| RES-01 | روش‌ها توجیه علمی دارند | Partial | اسناد روش‌شناسی موجود؛ مرور نظام‌مند تمام روش‌ها لازم است |
| RES-02 | Baseline وجود دارد | Implemented baseline | Robust Z-score و روش‌های آماری |
| RES-03 | جلوگیری از Leakage | Partial | Split و Reference Calibration موجود؛ آزمون‌های چندسناریویی بیشتر لازم است |
| RES-04 | Implemented / synthetic multi-seed baseline | point_metrics و event_metrics در ۵۴ اجرای Detector؛ CSV/JSON و mean/std برای ۳ Seed × ۳ Level | نتیجه‌ها آموزشی و ضعیف‌اند؛ Cross-Domain و داده واقعی وجود ندارد |
| RES-05 | تفکیک نتایج واقعی و فرضی | Partial | خروجی Synthetic صریحاً برچسب خورده؛ نتایج میدانی وجود ندارد |
| RES-06 | محدودیت‌ها مستندند | Partial | در راهنماها و پروژه مرجع؛ گزارش چندSeed لازم است |

## ۶. معیار GitHub و عرضه

| شناسه | معیار | وضعیت | شاهد یا مانع |
|---|---|---|---|
| GH-01 | README و نصب | Partial / بهبود‌یافته | README و Quickstart موجود؛ راهنمای نصب کامل افزوده شده |
| GH-02 | PASS — full-history secret scan | Gitleaks #50743134994 روی Commit `5f6d2f7c` تاریخچه کامل را با موفقیت اسکن کرد |
| GH-03 | License | Partial | GPL-3 در ریشه؛ حقوق مستندات و داده ثالث نیازمند بررسی است |
| GH-04 | PASS — CI, OS, Security and Benchmark workflows | روی Commit کد `5f6d2f7c`: Python CI #50743134958 پنج Job؛ OS #50743134887 چهار Runner؛ Gitleaks #50743134994؛ SBOM #50743134993؛ Benchmark #50743134863 همگی موفق | پذیرش دستی Desktop، HIL، Gateway واقعی و سرویس‌های Production جداست |
| GH-05 | Commit و نسخه | Implemented baseline | تاریخچه Commit قابل بررسی |
| GH-06 | PASS — hosted clean runners / manual desktop partial | Run #50743134887: Windows و Ubuntu × Python 3.11/3.12؛ نصب محیط تمیز، `pip check`، CLI، API/core acceptance، Benchmark smoke و Ruff در هر چهار Runner موفق | اجرای دستی روی Desktop کاربر و HIL واقعی همچنان جداست |
| GH-07 | PASS — SBOM و ممیزی CVE وابستگی ثالث | Run #50743134993 روی Commit `5f6d2f7c`، CycloneDX 1.6 با ۷۲ مؤلفه و صفر آسیب‌پذیری شناخته‌شده ثبت کرد | SBOM کامل OS/Container، Artifact signing و provenance/attestation هنوز پوشش داده نشده‌اند |
| GH-08 | PASS — چرخه نخست Dependabot بازبینی شد | چهار PR ایجاد شد؛ checkout v7.0.1، setup-python v7 و Redis 8.2.1 پس از CI موفق پذیرفته شدند؛ بازه pandas به کمتر از ۳ بازگردانده شد چون pandas 3.x آزمایش نشد؛ PR باز باقی نماند | فعال‌بودن Dependabot alerts/security updates جداگانه تأیید نشده است |
| GH-09 | BLOCKED — Branch protection | API در آخرین بررسی وضعیت protected=false را برای main گزارش کرد؛ Required checks اجباری نیستند | فعال‌سازی به مجوز مدیریتی تنظیمات GitHub نیاز دارد |
| GH-10 | PASS — رفع رقابت انتشار نسخه‌های قدیمی | Workflowهای v1.3/v1.4/v1.5 اکنون workflow_dispatch و fetch/rebase/push retry دارند؛ هر سه Run #50724047456، #50724047492 و #50724047511 با موفقیت منتشر شدند؛ هر سه setup-python را با SHA ثابت اجرا کردند | ZIPهای v1.4 و v1.5 به‌ترتیب ۷۲٫۳۱ و ۵۶٫۸۵ MB هستند؛ GitHub هشدار توصیه ۵۰ MB داد ولی Push پذیرفته شد |
| GH-11 | PASS — آزمون مسیر طبقه‌بندی ML | Run #50723187264 تست‌های Group Split، طبقه‌بندی حمله، شبیه‌ساز و اجرای Synthetic v0.4 را موفق اجرا کرد؛ خروجی تغییری نداشت و Push جدیدی لازم نشد | مرحله Push این Workflow در این اجرا به‌علت نبود تغییر Artifact فعال نشد؛ retry loop در فایل Workflow ثبت شده است |
| GH-12 | PASS — Pin کردن Actionهای ثالث | ۲۷ ارجاع Action در ۱۳ Workflow با SHA ثابت ۴۰ کاراکتری Pin شده‌اند؛ اسکن مخزن هیچ Tag متغیری نیافت و سه Workflow انتشار قدیمی نیز با setup-python v7.1.0 ثابت موفق شدند | ارتقای آینده Actionها باید با PR و CI انجام شود |

## ۷. قاعده بستن معیار

هر معیار تنها با مسیر فایل، Commit SHA، دستور اجرا، نسخه ابزار، خروجی تست، Dataset ID/Hash در صورت ارتباط، نتیجه و محدودیت به Done تبدیل می‌شود. در غیر این صورت Partial، Pending یا Blocked می‌ماند.

</div>

## الحاقیه پذیرش Endpoint مدیریت کلید — ۲۱ دسامبر ۲۰۲۶

**Commit کد آزموده‌شده:** `37bf9b6c7d7197d30e8564b8f443019135822c78f8ec58fb080c481ceccb1174`

- ده تست در `tests/integration/test_oidc_api.py` مسیرهای Role ناکافی، Scope ناکافی، Reload موفق همان پردازه، پیکربندی نامعتبر و حفظ کلیدهای قبلی، خرابی Audit intent و خرابی Audit نهایی پس از Reload را بررسی می‌کنند.
- API/OIDC integration در Python CI #50744168296: **۵۱ passed، ۵ warnings**؛ Ruff موفق.
- Unit tests در هر دو Python 3.11 و 3.12: **۱۸۰ passed، ۱۲ skipped** (وابستگی‌های اختیاری نصب نشده در Job عمومی)؛ Ruff موفق.
- Redis و PostgreSQL integration در همان Python CI موفق شدند.
- Windows/Ubuntu × Python 3.11/3.12 در #50744168378 چهار از چهار PASS.
- Gitleaks #50744168301، SBOM #50744168291 و Synthetic Benchmark #50744168275 موفق شدند.
- Commit نمودار جریان پس از این آزمون، `b5db19d3` است؛ این تغییر فقط مستنداتی است و کد اجرایی را عوض نکرده. اجرای Workflowهای مستنداتی روی SHA جدید باید جداگانه بررسی شود.

**مرز پذیرش:** Endpoint فقط پردازه دریافت‌کننده را Reload می‌کند. fan-out هماهنگ همه Workerها/Hostها، IdP واقعی، TLS/KMS/Vault/HSM عملیاتی، HIL/Gateway واقعی و پذیرش دستی Desktop هنوز PASS نشده‌اند.

## الحاقیه نهایی PostgreSQL و OIDC key management — ۲۱ دسامبر ۲۰۲۶

- Python CI #50744168296: پنج از پنج Job موفق.
- API/OIDC: ۵۱ passed، ۵ warnings؛ ده تست مدیریت کلید.
- PostgreSQL 16: ۱۵ passed، ۴ warnings؛ شامل ذخیره رخداد `security.credential_management` در `system_logs`.
- Redis Integration: یک تست موفق.
- Python 3.11/3.12 Unit: هرکدام ۱۸۰ passed و ۱۲ skipped؛ Ruff سبز.
- Clean OS #50744168378 چهار Runner PASS؛ Gitleaks #50744168301 PASS؛ SBOM #50744168291 با ۷۲ مؤلفه و صفر آسیب‌پذیری شناخته‌شده؛ Benchmark #50744168275 PASS.

**Commit آزموده‌شده:** `37bf9b6c7d7197d30e8564b8f443019135822c78f8ec58fb080c481ceccb1174`.

