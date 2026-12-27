<div dir="rtl" align="right">

> **وضعیت جاری در ۲۴ دسامبر ۲۰۲۶ — مرجع وضعیت بر یادداشت‌های تاریخی این سند مقدم است**
> - شاخه `main` در Commit `b0f8238292506c4ac5ec42af1d46702c8c0fc25c7ca08eec4130a5374e22be23` قرار دارد؛ PRهای #16 و #18 ادغام شده‌اند. PR #19 برای تفکیک وابستگی‌های ساخت اسناد از Runtime و به‌روزرسانی ممیزی زنجیره تأمین باز است.
> - Branch Protection شاخه `main` در ممیزی زندهٔ ۲۴ دسامبر ۲۰۲۶ مقدار `protected=true`، هر ۱۳ Required Check و enforcement برابر `everyone` دارد. الزام یک Approval از Reviewer دارای Write نیز با اسکریپت مرجع PR #19 (`required_approving_review_count = 1`) هم‌راستاست؛ ادغام PR به بازبین مستقل نیاز دارد.
> - Dependency Review روی PRهای اخیر موفق است. Pillow 13.0.0 همچنان یک آسیب‌پذیری Moderate در Scope توسعه دارد؛ Job جداگانه آن را به‌شکل هشدار نمایش می‌دهد و این به‌معنی وصله‌شدن Pillow نیست.
> - Dependabot pip monitoring برای ریشه و manifestهای ساخت نسخه‌های ۱٫۳ تا ۱٫۶ در PR #19 گسترش یافته؛ روشن بودن Dependabot alerts/security updates هنوز باید از Settings مالک تأیید شود.
> - GitHub Release/Tag رسمی `v1.6` هنوز وجود ندارد. ثبت حقوق/Attribution در `docs/releases/v1.6/ASSET_RIGHTS_REGISTER_FA.md` ایجاد شده، اما تأیید حقوق محتوای ثالث و تأیید صاحب پروژه همچنان پیش‌شرط انتشار عمومی است.
> - داده واقعی دارای مجوز، Ground Truth مستقل، اجرای واقعی دوره، پذیرش Office، زیرساخت Production و آزمون سخت‌افزار/GPU به شواهد بیرونی نیاز دارند و با CI به‌تنهایی بسته نمی‌شوند.


# معیار پذیرش نهایی و وضعیت شواهد — نسخه ۱٫۶
**پروژه:** IoT Sensor Integrity Mentor Kit  
**تاریخ ثبت:** ۲۳ دسامبر ۲۰۲۶

وضعیت تفصیلی الزامات در [ماتریس پوشش ۱۷۱ الزام](MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md) نگهداری می‌شود. وجود سند یا تست به‌تنهایی معادل تکمیل قابلیت Production نیست. برنامه کار، مالک لازم، وابستگی و مدرک بستن موارد باز نیز در [برنامه بستن نهایی پروژه](PROJECT_CLOSEOUT_PLAN_V1.6.md) ثبت شده است.

## ۱. معیار آموزشی

| شناسه | معیار | وضعیت | شاهد یا مانع |
|---|---|---|---|
| EDU-01 | پوشش ۱۹ ماژول | Partial | ۱۹ جزوه و Deck مستقل موجود؛ عمق برخی بخش‌ها نیاز به بازبینی دارد |
| EDU-02 | شش راهنمای حمله | Partial | شش راهنما وجود دارند؛ تکمیل تمام کد/آزمایش/محدودیت هر حمله باز است |
| EDU-03 | متن تدریس منتور | Partial | Notes و Speaker Script موجود؛ متن گفتاری هر زیربخش کامل تأیید نشده |
| EDU-04 | تمرین و پاسخ‌نامه | Partial / بانک ۸۴ پرسشی و Rubric پاسخ افزوده شده | `MENTOR_QUESTION_BANK_FA.md` شامل ۸۴ پرسش/مسئله با پاسخ تشریحی، پوشش ۱۹ ماژول، شش سناریوی موردی، سه تمرین محاسباتی و Rubric ۰–۴؛ Curriculum و Mentor Checklist به آن متصل شده‌اند | اجرای آزمون واقعی در تمام جلسات، بانک چهارگزینه‌ای/آنلاین، تمرین‌های عملی داده‌دار با خروجی مرجع برای تمام جلسات و تأیید نهایی مدرس هنوز لازم است |
| EDU-05 | منابع معتبر | Partial | فایل Bib و راهنما موجود؛ تطبیق DOI/مجوز/نسخه تمام منابع لازم است |
| EDU-06 | کیفیت PDF و راست‌چین | PASS در QA خودکار نسخه ۱٫۶ | ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX؛ Noto Sans Arabic؛ RTL پاراگراف/Run/جدول Word و PPTX برابر ۱۰۰٪؛ صفر صفحه خالی؛ ۳۷ Preview Sheet |
| EDU-07 | نام تهیه‌کننده | Partial | در اسناد اصلی درج شده؛ تمام فایل‌های جداگانه باید کنترل شوند |

## ۲. معیار نرم‌افزاری

| شناسه | معیار | وضعیت | شاهد یا مانع |
|---|---|---|---|
| SW-01 | ساختار ماژولار و قابل نصب | Implemented baseline | pyproject.toml و src/ |
| SW-02 | شش شبیه‌ساز آفلاین | Implemented baseline | attacks/scenarios.py و آزمون‌ها |
| SW-03 | Benchmark مصنوعی چندSeedی و Robustness | PASS برای اجرای بازتولیدپذیر مصنوعی | ۱۰ Seed × ۳ Level × ۶ Detector = ۱۸۰ اجرای پایه؛ ۱٬۲۶۰ اجرای Robustness، ۱۸/۴۲ تجمیع و ۶۰ مقایسه زوجی؛ Artifactها در Run #50840195755 | Cross-Dataset، Cross-Device، calibration و داده میدانی دارای مجوز باز است؛ این نتایج ادعای عملکرد صنعتی نیستند |
| SW-04 | پروژه انتها‌به‌انتها | Implemented baseline / CI pass | reference-project CLI؛ آزمون Generator→Detector→Metrics→SQLite |
| SW-08 | گزارش آزمایش و صحت Artifact | Implemented / CI PASS for reference, benchmark, robustness, cross-domain, point-evaluate and dataset/generate CLI outputs | پروژه مرجع، Synthetic Benchmark، Robustness، `cross-domain-evaluate`, `piade-evaluate`, `evaluate`, `generate` و `dataset` خروجی‌های JSON/CSV + Metadata/Markdown + Manifest متناسب با مسیر می‌سازند؛ SHA-256 و byte-size Artifactها با تست و Benchmark workflow اعتبارسنجی می‌شوند؛ Python CI #51156269243 ۷/۷ Job و Clean OS #51156269121 چهار Runner موفق روی SHA `de8c5c2`؛ Benchmark #51152954789 روی SHA `a05e827` Validator و Artifact Upload موفق | گزارش تمام مسیرهای آموزشی/تیمی هنوز یکپارچه نیست؛ کالیبراسیون مستقل `--reference-csv` با `detect_reference_zscore`، کنترل جدا بودن فایل، انتخاب حسگر Reference و ثبت SHA-256/size آن در Report/Manifest به `evaluate` اضافه شد؛ تست مثبت/منفی در `tests/test_point_evaluation_cli.py`؛ Event-Level در `evaluate` تک‌حسگر با گزینه صریح `--event-level` اضافه شد؛ ورودی `event_time`/`attack_event_id` و شناسه برای همه نقاط مثبت اعتبارسنجی می‌شود؛ Event Precision/Recall/F1، Detection Delay و False Alarms per Sensor-Hour به JSON/Markdown/Manifest افزوده می‌شوند؛ تست مثبت/منفی در `tests/test_point_evaluation_cli.py` روی SHA `cf6ca8979759f4a460d4669648f0037a2c69fbe5b8eab9da8758441b475c1e08` و Python CI #51418904166 موفق است؛ ۷۰۰ passed و ۱۸ skipped در Python 3.11/3.12؛ Reference فقط از نظر schema و جدابودن مسیر بررسی می‌شود؛ داده PIADE/Cross-Domain واقعی مجاز، Holdout مستقل و پذیرش میدانی باز است |
| SW-05 | پذیرش CI و سیستم‌عامل | PASS برای Runnerهای میزبانی‌شده؛ Desktop/HIL باز | Python CI #50840195750 هفت Job موفق؛ Windows/Ubuntu × Python 3.11/3.12 در #50840195794 چهار Runner موفق؛ MQTT/Redis/PostgreSQL/Timescale integration نیز سبز | پذیرش دستی روی Desktop، Broker/IdP واقعی، Gateway/HIL و بار Production جداگانه لازم است |
| SW-06 | XAI/Uncertainty/Monitoring | Partial / software implementation and CI PASS; verified model-to-snapshot lineage implemented | Permutation Importance، Local Feature Ablation و Interventional Monte Carlo Shapley؛ ModelMonitor در SQLite/PostgreSQL؛ CLI/Daemon با `--model-registry-dir` برای Verify نسخه مدل پیش از هر Window؛ `model_artifact_sha256` در Report و Snapshot و Dashboard history؛ Migration افزایشی `0006_model_artifact_digest`؛ تست tampered/unregistered fail-closed، SQLite legacy preservation، Postgres latest/history و migration upgrade/downgrade؛ Python CI #51165866693 روی SHA `570ff1b`: ۷/۷ Job، Python 3.11/3.12 هرکدام 586 passed/18 skipped؛ API 62، PostgreSQL 26، Redis 12، MQTT 23، TimescaleDB 15؛ Clean OS #51165866928 چهار Runner و Gitleaks #51165867034 موفق | Conditional SHAP/TreeSHAP، counterfactual مقید، fidelity/stability، trust calibration و Holdout واقعی، Scheduler مرکزی چندمیزبانه، Dashboard چندکاربره/RBAC، Alert routing مرکزی، پایش چندWorker، امضای Artifact، KMS/Vault/HSM و استقرار Production باقی‌اند |
| SW-07 | چرخش و ابطال کلید دستگاه | Partial / audited OIDC admin route implemented and CI-tested | `DeviceKeyStore.reload_from_environment()`؛ `POST /api/v1/admin/device-keys/reload` با Role مدیریتی، Scope `device-keys:rotate`، Audit intent/result و ده تست API؛ API suite در CI: ۵۱ passed؛ PostgreSQL credential audit نیز تست شده | fan-out هماهنگ همه Workerها/Hostها، watcher/orchestrator، KMS/Vault/HSM و سخت‌سازی Production باقی است |

## ۳. معیار دیتاست

| شناسه | معیار | وضعیت | شاهد یا مانع |
|---|---|---|---|
| DATA-01 | داده سالم و شش حمله | Implemented synthetic | Dataset Builder و Metadata |
| DATA-02 | برچسب نقطه‌ای و رخدادی | Implemented synthetic | label، attack_type و attack_event_id |
| DATA-03 | Seed و Metadata/Hash | Partial / immutable registry + quality profile + manifests for library and CLI generators — CI PASS | `DatasetArtifactRegistry`؛ CSV profiler streaming؛ `write_dataset()` CSV/Metadata/Manifest با SHA-256/size؛ `dataset` CLI مسیر هر سه خروجی را چاپ می‌کند؛ `generate` CLI نیز CSV/Metadata/Manifest می‌سازد، attack event id قطعی دارد و `--sensor-id` را برای حمله اجباری می‌کند؛ تست‌های `test_dataset_writer_manifest.py` و `test_generate_cli_manifest.py` Hash و reproducibility را Verify می‌کنند؛ Python CI #51156269243 روی SHA `de8c5c2` ۷/۷ Job، Unit هر Python 575 passed/18 skipped؛ Clean OS #51156269121 چهار Runner؛ Gitleaks #51156269146 موفق | Registry محلی/single-filesystem است؛ امضای دیجیتال Manifest، backup/encryption/retention، registry توزیع‌شده، Data Card واقعی تأییدشده و تأیید حقوق/منبع واقعی بازند |
| DATA-04 | داده واقعی مجاز | Blocked تا بررسی مجوز | هر Dataset عمومی باید از نظر دسترسی/License/Label بررسی شود |
| DATA-05 | کیفیت و تعمیم داده | Partial / structural CSV profiling implemented and CI-gated | CSV quality profiler با Hash، expected schema/row count، missing/malformed/duplicate، numeric/timestamp validation و Thresholdهای قابل پیکربندی؛ quality report به کارت همان Artifact با SHA identity متصل می‌شود؛ Coverage شاخه‌ای ماژول Profiler در CI برابر 90% است؛ کل چهار ماژول Dataset Coverage برابر 88.78% | کیفیت‌سنجی ساختاری جایگزین واحد فیزیکی/semantic label review یا ارزیابی علمی نیست؛ سه Level مصنوعی باقی‌اند؛ کالیبراسیون Plant، Cross-Domain و داده واقعی مجاز باز است |

## ۴. معیار پایگاه داده

| شناسه | معیار | وضعیت | شاهد یا مانع |
|---|---|---|---|
| DB-01 | SQLite | Implemented baseline | Store، Schema و تست ذخیره‌سازی |
| DB-02 | PostgreSQL | Implemented baseline | PostgresStore و Integration در CI با PostgreSQL 16 |
| DB-03 | Schema و Referential Integrity | Partial / مهاجرت پایه آزموده‌شده | SQLite/PostgreSQL schemas، Alembic baseline `0001` و revision `0002`؛ آزمون PostgreSQL 16 در CI | Revisionهای دامنه‌ای آینده، backfill و rollout امن روی Production حجیم نیازمند طراحی و آزمون‌اند |
| DB-04 | Backup/Verify/Restore | PASS برای آزمون نرم‌افزاری PostgreSQL | Backup، Manifest/SHA-256، جلوگیری از overwrite، Restore امن به دیتابیس خالی و تطبیق رکوردها با PostgreSQL 16.16 در CI | رمزنگاری، Off-site، retention، PITR/WAL، RPO/RTO و DR drill عملیاتی بازند |
| DB-05 | امنیت دیتابیس | Partial / hardening و Role separation آزموده‌شده | Query پارامتری، Audit، Owner/Runtime role separation، عدم اجرای DDL توسط API، FileLock>=4.7.0 و ممیزی وابستگی CI | Secret Manager سازمانی، backup encryption، SIEM مرکزی، DR و least privilege نهایی Production بازند |

## ۵. معیار پژوهشی و ارزیابی

| شناسه | معیار | وضعیت | شاهد یا مانع |
|---|---|---|---|
| RES-01 | روش‌ها توجیه علمی دارند | Partial | اسناد روش‌شناسی موجود؛ مرور نظام‌مند تمام روش‌ها لازم است |
| RES-02 | Baseline وجود دارد | Implemented baseline | Robust Z-score و روش‌های آماری |
| RES-03 | جلوگیری از Leakage | Partial | Split و Reference Calibration موجود؛ آزمون‌های چندسناریویی بیشتر لازم است |
| RES-04 | Benchmark و Point/Event metrics | PASS برای اجرای مصنوعی ده‌Seedی | ۱۸۰ اجرای پایه، ۱٬۲۶۰ اجرای Robustness؛ Point/Event، Bootstrap CI و ۶۰ مقایسه زوجی؛ Run #50840195755 | نتیجه‌ها مصنوعی‌اند؛ bootstrap خوشه‌ای، اصلاح آزمون‌های متعدد، Cross-Domain و داده واقعی لازم است |
| RES-05 | تفکیک نتایج واقعی و فرضی | Partial | خروجی Synthetic صریحاً برچسب خورده؛ نتایج میدانی وجود ندارد |
| RES-06 | محدودیت‌ها مستندند | Partial | در راهنماها و پروژه مرجع؛ گزارش چندSeed لازم است |

## ۶. معیار GitHub و عرضه

| شناسه | معیار | وضعیت | شاهد یا مانع |
|---|---|---|---|
| GH-01 | README و نصب | Partial / بهبود‌یافته | README و Quickstart موجود؛ راهنمای نصب کامل افزوده شده |
| GH-02 | اسکن Secret در تاریخچه | PASS برای آخرین Commit c376f492 | Gitleaks Run #50904973078؛ ۶۶۶ Commit و حدود ۱۰٫۸۵ MB بدون Secret یافته‌شده | اسکن باید در Push/PRهای آینده نیز ادامه یابد؛ این کنترل جایگزین مدیریت Secret نیست |
| GH-03 | License | Partial | GPL-3 در ریشه؛ حقوق مستندات و داده ثالث نیازمند بررسی است |
| GH-04 | CI، OS و Integration Workflows | PASS روی کد/تست SHA `b0933c64ab52937ce29eda1d413e1eab4758fdcdeeeaa9074582da9c34882b27` | Python CI #51122715043: 7/7 Job؛ Python 3.11/3.12 هرکدام 566 passed/18 skipped؛ API 62، PostgreSQL 26، TimescaleDB 15، MQTT 23، Redis 12؛ Ruff موفق؛ Gate 79 تست چهار ماژول Dataset؛ Branch coverage 88.80%؛ Mypy بدون خطا در 4 فایل؛ Bandit روی کل `src/iot_sensor_integrity` بدون یافته Medium/High؛ Clean OS #51122714929 چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق؛ Gitleaks #51122714967 موفق؛ SBOM/Supply-chain #51122714893 موفق | 18 Skip در هر Job عمومی به‌دلیل Extras اختیاری است؛ Jobهای اختصاصی Integration وابستگی‌های مربوط را نصب کرده و آزموده‌اند. Desktop/GPU واقعی/HIL/داده مجاز/Production جداگانه پذیرش می‌خواهند |
| GH-05 | Commit و نسخه | Implemented baseline | تاریخچه Commit قابل بررسی |
| GH-06 | پذیرش محیط تمیز Windows/Ubuntu | PASS برای Runnerهای GitHub-hosted | Run #50904973099: Windows و Ubuntu × Python 3.11/3.12؛ نصب تمیز، تست‌ها و Ruff در چهار Runner موفق | اجرای مستقل روی Desktop کاربر و Gateway/HIL هنوز انجام نشده است |
| GH-07 | SBOM و ممیزی آسیب‌پذیری وابستگی‌ها | PASS برای Workflow #51122714893 روی `b0933c64` | CycloneDX 1.6 با 72 مؤلفه؛ pip-audit یک یافته خام در یک Package را گزارش کرد؛ یک مورد با VEX محدود ارزیابی و تعداد یافته‌های تأییدنشده صفر شد؛ Artifact ID `17575496331` با Digest `ab1c14aa1574942fd282e68fddcfda7ccde3ca76f3c19779f58b683a59f79e60` Upload شد | ارزیابی VEX معادل وصله‌کردن Package نیست؛ SBOM کامل OS/Container، signing/provenance/attestation و بازبینی مجدد vulnerability پس از تغییر وابستگی لازم است |
| GH-08 | PASS — چرخه نخست Dependabot بازبینی شد | چهار PR ایجاد شد؛ checkout v7.0.1، setup-python v7 و Redis 8.2.1 پس از CI موفق پذیرفته شدند؛ بازه pandas به کمتر از ۳ بازگردانده شد چون pandas 3.x آزمایش نشد؛ PR باز باقی نماند | فعال‌بودن Dependabot alerts/security updates جداگانه تأیید نشده است |
| GH-09 | Branch protection و Required status checks | PASS / API verified | API شاخه `main` در ۲۴ دسامبر ۲۰۲۶ مقدار `protected=true`، هر ۱۳ Required Context و enforcement برابر `everyone` را نشان می‌دهد؛ `windows-latest / Python 3.11` نیز ثبت شده است | اجرای موفق Python CI، Clean OS، Gitleaks و Dependency Review روی PRهای اخیر؛ سیاست تعداد Approval در GH-28 جداگانه پیگیری می‌شود |
| GH-10 | PASS — رفع رقابت انتشار نسخه‌های قدیمی | Workflowهای v1.3/v1.4/v1.5 اکنون workflow_dispatch و fetch/rebase/push retry دارند؛ هر سه Run #50724047456، #50724047492 و #50724047511 با موفقیت منتشر شدند؛ هر سه setup-python را با SHA ثابت اجرا کردند | ZIPهای v1.4 و v1.5 به‌ترتیب ۷۲٫۳۱ و ۵۶٫۸۵ MB هستند؛ GitHub هشدار توصیه ۵۰ MB داد ولی Push پذیرفته شد |
| GH-11 | PASS — آزمون مسیر طبقه‌بندی ML | Run #50723187264 تست‌های Group Split، طبقه‌بندی حمله، شبیه‌ساز و اجرای Synthetic v0.4 را موفق اجرا کرد؛ خروجی تغییری نداشت و Push جدیدی لازم نشد | مرحله Push این Workflow در این اجرا به‌علت نبود تغییر Artifact فعال نشد؛ retry loop در فایل Workflow ثبت شده است |
| GH-12 | PASS — Pin کردن Actionهای ثالث | ۲۷ ارجاع Action در ۱۳ Workflow با SHA ثابت ۴۰ کاراکتری Pin شده‌اند؛ اسکن مخزن هیچ Tag متغیری نیافت و سه Workflow انتشار قدیمی نیز با setup-python v7.1.0 ثابت موفق شدند | ارتقای آینده Actionها باید با PR و CI انجام شود |
| GH-28 | تأیید مستقل Pull Request | PENDING REVIEW | Branch Protection و اسکریپت مرجع PR #19 هر دو یک Approval از Reviewer دارای Write را لازم می‌دانند | یک همکار مستقل با دسترسی Write باید PRهای مالک را بررسی و تأیید کند؛ نویسنده نمی‌تواند PR خودش را Approve کند |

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


## الحاقیه وضعیت آخرین پذیرش — ۲۱ دسامبر ۲۰۲۶

- آخرین Commit بررسی‌شده: `9c44ffba6dd910c366dfc4b6d6a38e4fc2e5d38ce42a0a40c360a2db8737e5f1`.
- Python CI هفت Job و پذیرش Windows/Ubuntu چهار Runner موفق است.
- پل MQTT 5 در CI با Broker موقت Mosquitto، mTLS سمت پل و ACL نمونه آزموده شده؛ این شاهد، راه‌اندازی Broker Production یا پذیرش Gateway واقعی نیست.
- Benchmark ده‌Seedی شامل ۱۸۰ اجرای پایه و ۱٬۲۶۰ اجرای Robustness است؛ فقط داده مصنوعی را پوشش می‌دهد.
- **یادداشت تاریخی ۲۱ دسامبر ۲۰۲۶:** هنگام ثبت این الحاقیه، Branch Protection هنوز فعال نبود. وضعیت جاری در سربرگ ممیزی ۲۴ دسامبر ۲۰۲۶ ثبت شده است: `protected=true`، ۱۳/۱۳ Required Checks و enforcement=`everyone`؛ یک Approval از Reviewer مستقل برای Merge لازم است.

## الحاقیه پذیرش Commit کد 066a55d6 — ۲۱ دسامبر ۲۰۲۶

- Python CI #50897740780: هفت از هفت Job موفق؛ Unit در Python 3.11/3.12 هرکدام ۲۹۸ passed و ۱۷ skipped؛ Ruff موفق. API: ۵۳ passed؛ PostgreSQL: ۲۰؛ TimescaleDB: ۱۵؛ MQTT: ۲۳؛ Redis: ۲ تست موفق.
- Clean OS acceptance #50897740768: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Synthetic/Robustness benchmark #50897740799: ۱۸۰ اجرای پایه، ۱۲۶۰ اجرای Robustness، ۱۸ و ۴۲ aggregate و ۶۰ مقایسه زوجی؛ اعتبارسنجی پوشش، Reproducibility Metadata و Leakage Policy موفق؛ Artifact آپلود شد.
- Scikit-learn validation #50897740855 موفق.
- SBOM #50897740831: ۷۲ مؤلفه CycloneDX، ۷۱ وابستگی بررسی‌شده و صفر CVE شناخته‌شده در خروجی ممیزی.
- Gitleaks #50897740771: تاریخچه ۶۵۷ Commit و حدود ۱۰٫۷۷ MB بدون Secret یافته‌شده.
- توسعه Event Metrics شامل گزارش طبقه‌بندی مشروط روی رخدادهای تطبیق‌یافته و خطای مرز شروع/پایان در Commit `066a55d6` ثبت شده است.

**محدوده پذیرش:** نتایج داده‌ای مصنوعی‌اند. Cross-Domain و داده واقعی مجاز، مدل عملیاتی کالیبره‌شده، Production Security/IdP/Broker/SIEM، Branch Protection، Office/Desktop acceptance و HIL/Gateway واقعی هنوز PASS نشده‌اند.


| GH-13 | پشتیبانی نرم‌افزاری CPU/CUDA برای Deep Learning | Partial / CPU PASS | Run #50901498554: PyTorch 2.16.0، ۹ تست موفق؛ انتخاب `auto`، اجرای CPU، training/inference و خطای CUDA در نبود GPU تأیید شد | یک تست CUDA به‌دلیل نبود GPU Skip شد؛ پذیرش CUDA واقعی، Driver/Wheel compatibility و Edge profiling نیازمند سخت‌افزار CUDA است |

## الحاقیه پذیرش Commit کد 66158e2f — ۲۱ دسامبر ۲۰۲۶

- Python CI #50901498685: هفت از هفت Job موفق؛ Unit Python 3.11/3.12 هرکدام ۲۹۸ passed و ۱۷ skipped؛ Ruff موفق. API: ۵۳ passed؛ PostgreSQL: ۲۰؛ TimescaleDB: ۱۵؛ MQTT: ۲۳؛ Redis: دو تست.
- Clean OS acceptance #50901498792: چهار از چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- Deep Learning CPU validation #50901498554: ۹ passed، یک skipped؛ PyTorch CPU مسیرهای train/inference و انتخاب خودکار Device را اجرا کرد. تست واقعی CUDA به‌دلیل نبود GPU روی Runner Skip شد.
- SBOM #50901498611 و Gitleaks #50901498591 موفق شدند.
- Benchmark کامل #50900435715 آخرین بار روی Commit `9050bbd3` اجرا شد؛ به‌دلیل تغییرناکردن کد Detector/Generator/Evaluation، Path Filter باعث شد روی `66158e2f` تکرار نشود.

**محدوده پذیرش:** CUDA/GPU واقعی، Cross-Domain و داده واقعی مجاز، Production Security، HIL، Desktop/Office، Branch Protection و تصمیم مجوز مالک هنوز بازند.


| GH-14 | Online Monitor State persistence | PASS / SQLite + PostgreSQL shared CAS and integrity checks | Migration 0003؛ save/load_online_monitor_state، SHA-256، revision CAS؛ PostgreSQL runtime grants؛ concurrent CAS tests | Event ordering and multi-worker processing are covered separately under GH-20; backup/DR/production hardening remain open |

## الحاقیه پذیرش Commit کد c376f492 — ۲۱ دسامبر ۲۰۲۶

- Python CI #50904973134: هفت از هفت Job موفق؛ Unit در Python 3.11 و 3.12 هرکدام ۳۱۲ passed و ۱۷ skipped؛ Ruff سبز.
- API Integration: ۵۳ passed؛ PostgreSQL: ۲۰ passed؛ TimescaleDB: ۱۵ passed؛ MQTT Bridge: ۲۳ passed؛ Redis: ۲ passed.
- Clean OS acceptance #50904973099: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #50904973078: اسکن ۶۶۶ Commit و حدود ۱۰٫۸۵ MB تاریخچه، بدون Secret یافته‌شده.
- Online state persistence: Snapshot JSON-safe، Restore سخت‌گیرانه، ذخیره فایل محلی اتمیک و بازیابی پس از Restart؛ تست‌های unit در هر دو Python موفق‌اند.
- Benchmark #50902561473 در `fb610c85` آخرین اجرای کامل است و ۱۸۰/۱۲۶۰ اجرای پایه/Robustness و Validatorها را با موفقیت گذرانده است.

**محدوده پذیرش:** Store توزیع‌شده چندWorker، CUDA واقعی، Cross-Domain و داده واقعی مجاز، Production Security، HIL، Desktop/Office، Branch Protection و تصمیم مجوز مالک هنوز بازند.


| GH-15 | PostgreSQL runtime privilege boundary برای CAS | PASS / column-scoped CAS grant | `postgresql_roles.sql`؛ SELECT/INSERT روی `online_monitor_states` و UPDATE فقط روی `schema_version`، `revision`، `state_json`، `state_sha256` و `updated_at`؛ `monitor_id` غیرقابل‌تغییر؛ Runtime Role integration در Python CI #50911040835 | پس از Migration، Role bootstrap باید مجدداً اجرا شود تا grantهای جدول جدید اعمال شوند؛ حساب Production و چرخش Credential واقعی هنوز خارج از CI است |

## الحاقیه پذیرش Commit کد 24885e8d — ۲۱ دسامبر ۲۰۲۶

- Python CI #50911040835: هفت از هفت Job موفق؛ Unit Python 3.11/3.12 هرکدام ۳۲۰ passed و ۱۷ skipped؛ Ruff موفق.
- API ۵۳ passed، PostgreSQL ۲۱ passed، TimescaleDB ۱۵ passed، MQTT ۲۳ passed و Redis دو تست.
- PostgreSQL Migration `0003_online_monitor_state` روی SQLite و PostgreSQL آزموده شد؛ تست incremental upgrade/downgrade/re-upgrade موفق.
- Runtime least-privilege role، SELECT/INSERT و UPDATE محدود به ستون‌های State/Revision؛ `monitor_id` اجازهٔ UPDATE ندارد؛ ذخیره/بازیابی واقعی با runtime account موفق.
- Clean OS #50911040750 چهار Runner موفق؛ Gitleaks #50911040891 موفق.

**محدوده پذیرش:** CAS ذخیره مشترک نسخه را تأمین می‌کند، نه ادغام State/Event چند Worker؛ Cross-Domain، داده واقعی مجاز، Production services، Backup/DR، HIL، Desktop/Office، Branch Protection و مجوز دارایی‌ها هنوز بازند.


| GH-16 | Concurrent writer CAS acceptance | PASS / SQLite + PostgreSQL | Commit `aaffe337`؛ دو Thread/اتصال مستقل با Revision یکسان رقابت می‌کنند؛ دقیقاً یک Save موفق و یک `OnlineMonitorStateConflictError`، Python CI #50913089133 سبز | ترتیب Stream، ادغام Eventها، replay/idempotency و Recovery بین Workerها هنوز لایهٔ جدا لازم دارند |

## الحاقیه پذیرش Commit کد aaffe337 — ۲۱ دسامبر ۲۰۲۶

- Python CI #50913089133: هفت از هفت Job؛ Python 3.11/3.12 هرکدام ۳۲۱ passed و ۱۷ skipped؛ Ruff موفق.
- PostgreSQL integration: ۲۲ passed؛ Migration 0003، runtime role، DB CAS و دو نویسندهٔ هم‌زمان.
- SQLite concurrency: دو Thread با Revision یکسان؛ یک Save و یک Conflict.
- Clean OS #50913089210: چهار از چهار Runner موفق؛ Gitleaks #50913089344 موفق.

**مرز پذیرش:** CAS هم‌زمانی نوشتن State را کنترل می‌کند، نه ترتیب Eventها، Reconciliation چندWorker، Consumer، Backpressure، Production، HIL یا داده واقعی.


| GH-17 | Cross-Domain online evaluation harness | Partial / leakage-aware harness + CLI PASS; empirical run pending | Commit `a04313fc`؛ سه ورودی جدا (source healthy / target measurements / target ground truth)، mapping حسگر اجباری، hash/metric manifest و فرمان `iot-integrity cross-domain-evaluate`؛ Python CI #50917473961 با ۸ تست مربوط موفق | هیچ دیتاست مستقل خارجی هنوز اجرا نشده؛ مجوز/DOI، Hash، Data Card، واحدها و نگاشت معنایی، چند Dataset/Device و نتایج واقعی لازم است؛ ID 124 ماتریس Pending می‌ماند |

## الحاقیه پذیرش Cross-Domain harness — Commit a04313fc

- Python CI #50917473961: هفت Job موفق؛ Unit در Python 3.11/3.12 هرکدام ۳۳۰ passed و ۱۷ skipped؛ PostgreSQL ۲۲، API ۵۳، Timescale ۱۵، MQTT ۲۳ و Redis دو تست موفق.
- Clean OS #50917473932 چهار از چهار؛ Gitleaks #50917473933 موفق.
- Cross-Domain harness دارای API برنامه‌نویسی و CLI است؛ Ground Truth مقصد بعد از Prediction متصل می‌شود و به Fit/Predict نمی‌رود. تغییر Label مقصد نباید Prediction SHA را تغییر دهد.
- Fixture CI مصنوعی است؛ اجرای Dataset واقعی، مجوز، DOIs/Hashes، Cross-Device و Cross-Domain واقعی هنوز تأیید نشده‌اند.


| GH-18 | Direct PIADE Cross-Device evaluation | PASS / checksum-verified public-data download and empirical 20-pair cross-device run | DOI `10.5281/zenodo.7071747`; published raw CSV MD5 verified and local SHA-256 recorded; 429,394 interval rows, five machines, 20 directed transfers, three numeric channels, five predeclared detector/control methods (100 pair-method and 300 channel evaluations); original retained run #51817697066 / artifact 17863907316; current-head rerun #52014422362 attempt 2 is still running at this snapshot; Zenodo Rights section lists CC BY 4.0 | Labels encode downtime/performance-loss, not cyberattack or sensor-forgery ground truth; this benchmark supports operational-integrity transfer only, not cybersecurity attack detection, independent-plant generalization, or production acceptance; preserve attribution and check file-specific/third-party restrictions before redistribution |
| GH-19 | Ensemble operating-point constraints | PASS / validation-only calibration CI-tested | Commit 1730c1a؛ Youden J per-detector threshold search؛ constrained ensemble threshold با max_false_positive_rate و min_recall؛ fail-closed در constraints infeasible؛ Calibration metrics و tests | کالیبراسیون واقعی مجاز، بهبود Macro-F1/FPR روی independent holdout، ablation و model registry integration هنوز اثبات نشده‌اند |
| GH-20 | پردازش جریانی پایدار، Outbox تراکنشی و تحویل مجدد | Partial / streaming software + status CLI + Prometheus exporter — CI PASS | Measurement + Security Audit + Outbox اتمیک؛ PostgreSQL `FOR UPDATE SKIP LOCKED` و SQLite exclusive lease؛ Redis Consumer Group/XAUTOCLAIM/DLQ؛ `iot-integrity-online-status` و Prometheus Exporter برای Outbox/Redis/Model snapshots؛ Python CI #51122715043 هفت Job موفق، Unit 566/18 در هر نسخه، API 62، PostgreSQL 26، TimescaleDB 15، MQTT 23، Redis 12؛ Clean OS #51122714929 چهار Runner؛ Gitleaks/SBOM PASS | Redis at-least-once است؛ امکان Duplicate در پنجره XADD/Mark Published وجود دارد؛ HA/ACL/TLS، Backup/DR، retention، Prometheus deployment/Alertmanager/SIEM، stress/load/p50/p95، failover چندمیزبانه و Gateway/HIL باز است |
| GH-21 | Sensor Trust Score calibration and operating-point selection | Partial / group-disjoint software calibration pipeline + CI PASS; real-data calibration pending | Four disjoint group splits: Weight-Fit Youden-J weights; Calibration-only monotone Platt fit; Operating-only threshold with max false-accept/min trusted-recall constraints; Holdout-only Brier/Log-loss/ECE/MCE, reliability bins and decision metrics; authentication failure remains hard veto; no-label prediction API; calibration-prevalence Brier baseline; Policy records group counts/operating metrics; test changes Holdout labels and proves weights/Platt/threshold invariant. Python CI #51176400710 on SHA `e14d6d8`: 7/7 Job; Python 3.11/3.12 each 597 passed/18 skipped; API 62, PostgreSQL 26, Redis 12, MQTT 23, TimescaleDB 15; gates 79/24; coverage 88.80%/90.41%; Mypy/Ruff pass; Clean OS #51176400416 four runners; Gitleaks #51176400652 pass | The operational label contract must have independent evidence; licensed real sensor/process data, Cross-Device/Cross-Time Holdout, confidence intervals, calibration drift monitoring and production approval remain open; probability is relative to the supplied label only and does not prove physical correctness |
| GH-22 | Immutable Sensor Trust Policy Registry and Online Runtime | PASS / software + CI; signed provenance and field rollout pending | `register_sensor_trust_policy` stores a strict JSON policy Envelope as immutable `model_name@version`; requires SHA-256 `dataset_fingerprint` for the canonical four-split bundle and `label_policy_fingerprint` for the independently reviewed label rubric; both are bound inside payload and Registry metadata; loader validates exact artifact type/schema, path containment, byte limit, size and re-hashes the exact bytes before JSON parse; rejects duplicate keys, NaN/Infinity, malformed/unknown schema, generic model files and provenance mismatch; `OnlineSensorIntegrityMonitor.load_trust_policy` re-verifies after process restart and `predict_trust` returns model/version/SHA/dataset/label identity without labels; ModelMonitor stores the same policy SHA in monitoring snapshots. Tests in `tests/test_trust_policy_registry.py` cover schema round-trip, tampered same-length bytes, changed registry provenance, malformed/duplicate JSON, wrong artifact type, immutable registration, online inference, restart reload and monitoring persistence. Python CI #51183254190 on SHA `c36be120`: 7/7 Job PASS, 3.11/3.12 each 618 passed/18 skipped, API 62, PostgreSQL 26, Redis 12, MQTT 23, TimescaleDB 15, Dataset/PIADE gates 79/24, Coverage 88.80%/90.41%, Mypy/Ruff PASS; Clean OS #51183254247 4/4; Gitleaks #51183254159 PASS | Hash is not a digital signature: registry host/index administrator can still replace both artifact and metadata; independent signer, KMS/HSM, central object store, policy approval/promotion/rollback, calibration drift monitoring, trusted real dataset and HIL/production deployment remain open |
| GH-23 | Trust Calibration Drift Monitoring, persisted history, CLI and Dashboard | PASS / software + full CI; real-data calibration/alert validation pending | `TrustCalibrationDriftMonitor.from_registry` re-verifies immutable policy; labelled evaluation is separated from online inference; validates authentication Hard Veto, class/sample support and timezone-aware windows; computes Brier, Log-Loss, ECE/MCE, False-Accept and Trusted Recall against registered Holdout baseline; returns `ok/alert/insufficient_samples`; persists policy SHA, Dataset/Label Fingerprints, metrics/deltas/status/alerts in append-only `trust_calibration_monitoring_snapshots`; SQLite/PostgreSQL idempotent store/count/history; Alembic `0007_trust_cal_drift`; Runtime SELECT/INSERT only, no UPDATE/DELETE; Streamlit read-only history page; CLI `iot-integrity-trust-monitor` validates per-row Policy SHA/Version/Fingerprints and stores post-inference windows. Python CI #51261199717 on SHA `6adcedd5`: 7/7 jobs; Python 3.11/3.12 each 655 passed/18 skipped; API 62, PostgreSQL 27, Redis 12, MQTT 23, TimescaleDB 15; Dataset/PIADE gates 79/24, coverage 88.80%/90.41%, Mypy/Ruff pass; Clean OS #51261199812 four runners. | Licensed real sensor data, independent adjudicated labels, Cross-Device/Cross-Time/Plant holdout, statistical confidence intervals, field alert thresholds and calibration stability; scheduler, retention/DR, signed provenance/KMS and Production/HIL acceptance remain open. A drift alert is not proof of attack. |
| GH-24 | Prometheus metrics for Trust Calibration Drift | PASS / bounded-cardinality exposition + CI | Exporter reads only the latest persisted trust-calibration window via PostgresStore; emits present/status(one-hot ok/alert/insufficient_samples)/sample counts/timestamp-age/Brier/Log-Loss/ECE/MCE/False-Accept/Trusted-Recall/availability/alert-count and fixed alert categories; unavailable metrics use `*_available=0` instead of fabricated zero values; no model/version, sensor, Feature, Policy SHA, Dataset/Label Fingerprint, Window ID or raw Alert text is exported as a Prometheus label; empty history has explicit present=0 and status gauges=0. Tests cover alert/insufficient/no-window exposition, bounded labels, collector contract and connection lifecycle. Python CI #51256972140 on SHA `6b740bcf`: 7/7 Job PASS, Python 3.11/3.12 each 647 passed/18 skipped, API 62, PostgreSQL 27, Redis 12, MQTT 23, TimescaleDB 15; Dataset/PIADE gates 79/24, coverage 88.80%/90.41%, Mypy/Ruff pass; Clean OS #51256972133 4/4. | Exporter exposes only the latest persisted window and is not a Scheduler/Calibrator; production SLOs, Alertmanager, Notification delivery, OTel/SIEM, TLS/network/Secret management and real-data threshold validation remain operational tasks. Status/Alert metrics do not prove an attack. |
| GH-25 | Prometheus Recording/Alert Rule syntax, lint and semantic behavior | PASS / official promtool validation and rule tests | Canonical rules live only in `prometheus/trust_calibration_rules.yml`; duplicate alternate rule/test files removed. Recording rules cover bounded one-hot status, freshness and fixed alert categories; alert rules separate missing/stale/insufficient windows, overall drift, Brier/Log-Loss/ECE, False-Accept, Trusted-Recall and exporter refresh failure. Fixed/low-cardinality labels only; no model/policy/window/sensor/fingerprint IDs. `prometheus/trust_calibration_rules.test.yml` contains five semantic scenarios (missing, stale, insufficient, drift/Brier, exporter failure). Workflow `.github/workflows/prometheus-rules.yml` pins `prom/prometheus:v3.17.0` and runs both `promtool check rules --lint=all --lint-fatal` and `promtool test rules`. Workflow #51261007844 completed SUCCESS on SHA `166f937c7afd3c9d3b8b5d45635293eea0d6acc9e8f989de06987591fa4eb620`; 21 rules were found and semantic rule tests returned SUCCESS. Structural/cardinality tests run in Python CI #51259037980 on SHA `c4da0eec`: 7/7 jobs; 651 passed/18 skipped in each Python; Clean OS 4/4. | These are template/PromQL checks, not live SLO validation or notification delivery; example 15-minute freshness and `for` durations must be reviewed against the approved evaluation cadence; Alertmanager/receiver routing is a separate gate; no alert alone proves an attack. |
| GH-26 | Alertmanager secure Trust Calibration routing template and amtool validation | PASS / config-only, no real notification sent | `alertmanager/alertmanager.yml.example` routes only ten explicit `IotTrustCalibration...` warning alerts to the Webhook; unmatched alerts go to an empty `discard-unmatched` receiver; grouping only on `alertname`/`severity`; Webhook URL comes from `url_file=/run/secrets/iot_trust_alert_webhook_url`, never inline; TLS peer verification remains enabled, minimum TLS 1.2, redirects disabled, optional CA/mTLS files are Secret-mounted placeholders; `send_resolved=false`; tests cover allowlist, fallback receiver, grouping, file-secret, TLS and no broad inhibition. Workflow #51261294528 on SHA `f6fa9eeb7e5396576734c2643df26662fb1e5089a60378e4d6fb89e59506f886` used pinned Alertmanager `v0.35.1`, temporary `.invalid` Secret file (0400), and `amtool check-config --enable-feature=utf8-strict-mode`; output `Checking ... SUCCESS`. Python CI #51261199717 on SHA `6adcedd5`: 7/7 jobs, 655 passed/18 skipped in Python 3.11/3.12; Clean OS #51261199812 four runners; Gitleaks #51262358018 on docs SHA `ea8612f9` successful. | This does not start Alertmanager or send a real webhook; Secret Manager provisioning, receiver URL/contract, CA/MTLS handshake, firewall, delivery/retry/idempotency, Alertmanager HA, notification/on-call/SIEM, production SLOs and end-to-end acceptance remain external tasks. |
| GH-27 | Integrity and provenance of Trust Calibration backups | PASS / optional Ed25519 provenance and signed scheduler template; operational deployment pending | Existing JSONL Export/Verify/Restore now optionally signs canonical Manifest with Ed25519 sidecar `manifest.signature.json`; private key remains outside the archive, Key ID and public-key fingerprint are recorded, and signed Restore requires an independently supplied Public Key. `--require-signature` rejects unsigned/downgraded bundles; legacy unsigned archives remain compatible unless strict mode is requested. Additions include `archive-signing` optional extra, CLI flags, wrong-key/key-ID/modified-manifest tests, unsigned compatibility test, idempotent restore test, PostgreSQL 16 → JSONL archive → SQLite restore integration preserving `created_at`, Policy SHA and Dataset/Label fingerprints; Linux/systemd service/timer sample plus locked Export→Verify script, with tests for key permissions, symlink rejection and sequential signed verify. | Current Python CI and four-platform installation acceptance are pending; KMS/HSM-backed private-key custody/rotation, Backup encryption, Off-site replication, freshness/anti-replay, retention approval, PITR/RPO/RTO and real DR drill remain external/operational work. |

## الحاقیه پذیرش Commit 6e7c4dc — ۲۱ دسامبر ۲۰۲۶

- Python CI #51008674128: هفت از هفت Job موفق؛ Python 3.11 و 3.12 هرکدام ۳۵۳ passed و ۱۷ skipped؛ Ruff موفق.
- API integration: ۵۶ passed؛ PostgreSQL integration: ۲۲ passed؛ TimescaleDB: ۱۵ passed؛ MQTT Bridge: ۲۳ passed؛ Redis integration: ۳ passed.
- Clean OS acceptance #51008674178: چهار از چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51008674118 موفق.
- PIADE: DOI در Adapter به 10.5281/zenodo.7071747 اصلاح شد و فرمان مستقیم piade-evaluate اضافه شد؛ تست با Fixture مصنوعی است، نه اجرای فایل خام.
- Online stream: Migration 0004، SQLite/PostgreSQL event ledger، CAS، bounded consumer، HTTP retry و HMAC nonce release در CI آزموده شدند.

**مرز پذیرش:** CI نرم‌افزاری سبز است؛ این شاهد معادل PIADE empirical metrics، Broker Production، throughput/latency میدانی، HIL، GPU یا پذیرش محصول صنعتی نیست.


## الحاقیه پذیرش صف مشترک Redis Streams — ۲۲ دسامبر ۲۰۲۶

- Commitهای صف و اتصال API روی main: `55598c43`، `90979c80`، `06b8b566`، `2a7a5d8a`، `3221d2f0` و `02ec90ec`.
- Python CI #51040555011: هفت Job موفق؛ Unit در Python 3.11 و 3.12 هرکدام ۳۶۱ passed و ۱۸ skipped؛ API ۶۰ passed؛ PostgreSQL ۲۲؛ TimescaleDB ۱۵؛ MQTT ۲۳؛ Redis ۹؛ Ruff موفق.
- Clean OS #51040555368: چهار از چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51040851288 روی Commit مستندات 8dde136b موفق.
- Worker ثبت کالیبراسیون سالم را از PostgreSQL می‌خواند، پیام‌های Redis Streams را با Consumer Group مصرف می‌کند، پس از Commit دفتر ثبت Replay ACK می‌کند، Pendingها را با XAUTOCLAIM بازیابی می‌کند و پیام‌های دائماً نامعتبر را به Dead-Letter می‌فرستد.
- آزمون Redis ثابت می‌کند اگر نوشتن Dead-Letter شکست بخورد، پیام اصلی همچنان Pending باقی می‌ماند و از دست نمی‌رود.
- مرز تراکنش: Measurement/Audit در PostgreSQL ثبت و سپس رویداد به Redis منتشر می‌شود. Outbox تراکنشی و exactly-once برای رکورد خام در این نسخه وجود ندارد؛ در Retry ممکن است داده خام تکراری ثبت شود، در حالی که State Detector با Replay Ledger idempotent می‌ماند.

## الحاقیه ممیزی زنجیره تأمین و VEX — ۲۲ دسامبر ۲۰۲۶

- Workflow #51040554866 روی Commit 02ec90ec موفق شد: SBOM نوع CycloneDX 1.6 با ۷۲ مؤلفه؛ ممیزی ۷۱ وابستگی ثالث نسخه‌دار؛ یک یافته خام در Pillow 13.0.0 با شناسه CVE-2026-137940؛ یک ارزیابی VEX دقیق برای همین بسته/نسخه/شناسه و صفر یافته تأییدنشده.
- VEX در `docs/security/vex_allowlist.json` و شرح فارسی آن در `docs/security/VEX_ASSESSMENT_FA.md` تعریف شده است. این ارزیابی اکنون برنامه (`src/` و `dashboard/`) و سازنده‌های بسته (`docs/releases/*/source/`) را پوشش می‌دهد: برنامه ImageMath را وارد یا اجرا نمی‌کند و سازنده‌های اسناد فقط از `Image`، `ImageDraw` و `ImageFont` برای QA contact sheet صفحات PDF مخزن استفاده می‌کنند. داشبورد فقط CSV می‌پذیرد.
- Workflow زنجیره تأمین فایل‌های Python در `src/`، `dashboard/` و `docs/releases/` را برای واردسازی/فراخوانی ImageMath اسکن می‌کند؛ هر تغییر مسیر باطل‌کنندهٔ VEX باعث شکست می‌شود. Pillow 13.0.0 همچنان upstream-affected و وصله‌نشده است؛ VEX فقط ارزیابی عدم استفاده از مسیر آسیب‌پذیر در این مسیرهای فعلی مخزن است، نه رفع CVE یا ایمنی عمومی بسته. استثنا در ۵ ژانویه ۲۰۲۷ منقضی می‌شود.


## الحاقیه پذیرش Transactional Outbox — Commit 43aa49a5 — ۲۲ دسامبر ۲۰۲۶

- Migration افزایشی 0005_online_event_outbox برای SQLite و PostgreSQL اضافه شد؛ Runtime grants فقط SELECT/INSERT و UPDATE ستون‌های Lease/Status را می‌دهند و حذف Outbox به حساب Owner محدود است.
- store_dataframe در هر دو Store، Measurement، Security Audit و Outbox Envelope را در یک تراکنش ثبت می‌کند. شکست هر Insert باعث Rollback کل Batch می‌شود.
- API در حالت IOT_ONLINE_QUEUE_ENABLED=true دیگر اتصال Redis یا XADD مستقیم ندارد؛ پاسخ 201 با وضعیت outbox_committed یعنی Outbox در PostgreSQL پایدار شده است.
- Worker ابتدا Outbox را Lease می‌کند، در Redis منتشر می‌کند، و سپس published را در DB ثبت می‌کند؛ سپس Consumer Group مرحله تشخیص و Replay Ledger را انجام می‌دهد.
- Retry انتشار Redis، Lease expiry، Duplicate بعد از Crash پنجره XADD/Mark و اجرای idempotent Detector پوشش داده شده‌اند.
- iot-integrity-online-outbox-prune --retention-days N فقط Outboxهای منتشرشده و قدیمی را با IOT_POSTGRES_MIGRATION_URL پاک می‌کند؛ Runtime Role عمداً مجوز DELETE ندارد و Pending/Leased حذف نمی‌شوند.
- خطای موقت تراکنش، Nonce همان تحویل احرازشده را آزاد می‌کند تا Retry با همان امضا/Nonce امکان‌پذیر باشد.

### شواهد CI روی Commit 43aa49a5

- Python CI #51061240782: Python 3.11 و 3.12 هرکدام ۳۷۰ passed و ۱۸ skipped؛ API ۶۲؛ PostgreSQL ۲۳؛ TimescaleDB ۱۵؛ MQTT ۲۳؛ Redis ۹؛ Ruff سبز.
- Clean OS #51061240799: چهار از چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51061240660 موفق.
- Supply-chain audit #51061240690: CycloneDX 1.6 با ۷۲ مؤلفه؛ ۷۱ وابستگی ثالث؛ یک یافته خام Pillow 13.0.0/CVE-2026-137940، یک ارزیابی VEX محدود و صفر یافته تأییدنشده.
- Dashboard smoke #51061240749: هفت تست موفق.

**مرز پذیرش:** تحویل Redis at-least-once است. Outbox اتمیک بودن ثبت Measurement/Audit/پیام قابل انتشار را تضمین می‌کند، نه exactly-once در شبکه. HA/ACL/TLS، Backup/DR، اجرای زمان‌بندی‌شده Retention، backlog alerting، throughput/latency، failover و Gateway/HIL باید در محیط هدف پذیرفته شوند.


## الحاقیه پذیرش آزمون‌های Outbox انتهابه‌انتها — Commit 7fe13b8d — ۲۲ دسامبر ۲۰۲۶

- Redis Integration اکنون یک سناریوی کامل واقعی دارد: Outbox SQLite ثبت می‌شود، Dispatcher آن را در Redis Stream منتشر می‌کند، Outbox به published می‌رود، Detection Worker پیام را پردازش و State+Replay Ledger را Commit می‌کند و سپس Redis ACK می‌شود؛ آزمون خالی‌شدن Stream و Pending و جلوگیری از انتشار مجدد Outbox را هم بررسی می‌کند.
- PostgreSQL integration دو Dispatcher هم‌زمان را با Barrier و اتصال‌های مستقل اجرا می‌کند؛ دقیقاً یک Lease برنده می‌شود، پس از انقضا Worker دوم Reclaim می‌کند و مالک قبلی اجازهٔ Mark Published ندارد.
- PostgreSQL least-privilege test با Runtime Role ثبت/Claim/Published را انجام می‌دهد؛ Runtime Role اجازهٔ DELETE روی online_event_outbox ندارد.
- Python CI #51063594834: Python 3.11/3.12 هرکدام ۳۷۰ passed و ۱۸ skipped؛ API ۶۲، PostgreSQL ۲۴، TimescaleDB ۱۵، MQTT ۲۳ و Redis ۱۰؛ Ruff موفق.
- Clean OS #51063594931 چهار از چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12 موفق؛ Gitleaks #51063594859 موفق.


## الحاقیه پذیرش پایش Outbox و توضیح محلی — ۲۲ دسامبر ۲۰۲۶

**Commit کد و تست تأییدشده:** `dfc818fbdab94fc32bb922d6ba27a2d02100fa8aa056893560027027d98ed1f6`.

- فرمان `iot-integrity-online-status` فقط‌خواندنی است؛ وضعیت Outbox، سن Pending/Leased، Lease منقضی، طول Redis Stream، Pending به تفکیک Consumer، group lag و تعداد DLQ را به‌صورت JSON می‌دهد. Threshold اختیاری و Exit Code برابر ۲ در حالت degraded دارد. این فرمان Stream/Consumer Group را ایجاد نمی‌کند، پیام نمی‌خواند و ACK/حذف نمی‌کند.
- SQLiteStore و PostgresStore هر دو سن Outbox و شمار Lease منقضی را با تست پوشش می‌دهند.
- `local_feature_ablation` توضیح محلی یک نمونه را با جایگزینی تک‌ویژگی با میانه Reference سالم می‌دهد؛ ۹ تست محلی در Unit CI موفق‌اند. این روش SHAP/Shapley، اثر علّی یا توضیح جمع‌پذیر نیست.
- Python CI #51096529391: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **۳۹۵ passed و ۱۸ skipped**؛ API **۶۲ passed**؛ PostgreSQL **۲۵ passed**؛ TimescaleDB **۱۵ passed**؛ MQTT **۲۳ passed**؛ Redis **۱۲ passed**؛ Ruff در تمام Jobها موفق.
- Clean OS acceptance #51096529352: **۴/۴ Runner** (Windows/Ubuntu × Python 3.11/3.12) موفق.
- Gitleaks #51096529403 موفق.
- Supply-chain audit #51096529436 موفق: CycloneDX 1.6 با ۷۲ مؤلفه؛ یک یافته خام Pillow 13.0.0/CVE-2026-137940؛ یک VEX محدود به همین نسخه و مسیر فعلی؛ صفر یافته تأییدنشده. VEX وصله‌کردن وابستگی نیست و در ۵ ژانویه ۲۰۲۷ منقضی می‌شود.

**مرز پذیرش:** این CI پذیرش کد و آزمون‌های نرم‌افزاری را ثابت می‌کند، نه Redis HA/PKI/ACL/TLS، throughput/latency/failover در Stage، اتصال Prometheus/Grafana یا SIEM، Gateway/HIL، داده Cross-Domain واقعی، و ارزیابی علمی SHAP/Counterfactual.

## الحاقیه پذیرش رجیستری Immutable دیتاست و CLI — ۲۲ دسامبر ۲۰۲۶

**Commit کد/تست آزموده‌شده:** `d45e789f936de6115ef470330ade92da4558cf58cfa3123e37831637d174db0e`.

- `DatasetArtifactRegistry` فایل Dataset را در مسیر content-addressed مبتنی بر SHA-256 ذخیره می‌کند؛ Index JSON اتمیک و قفل FileLock بین‌پردازه‌ای دارد؛ re-register یکسان idempotent است و جایگزینی bytes یا Metadata همان نسخه رد می‌شود.
- Verification اندازه فایل، containment مسیر و SHA-256 را می‌سنجد؛ دست‌کاری فایل، فایل orphan خراب، Metadata نامعتبر و شناسه ناامن پوشش تست دارند.
- مسیر Dataset، Index و Lock از Model Registry جداست؛ آزمون ثابت می‌کند هر دو رجیستری می‌توانند یک root را بدون تداخل استفاده کنند.
- CLI `iot-integrity-datasets` عملیات `register`، `list`، `show` و `verify` را با JSON خروجی و Exit Code غیرصفر برای خطا/خرابی ارائه می‌کند.
- CI #51099173036: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **۴۱۷ passed و ۱۸ skipped**؛ API **۶۲ passed**؛ PostgreSQL **۲۵ passed**؛ TimescaleDB **۱۵ passed**؛ MQTT **۲۳ passed**؛ Redis **۱۲ passed**؛ Ruff در تمام Jobها موفق.
- Clean OS #51099173147: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق؛ Gitleaks #51099173198 موفق.
- Supply-chain audit #51098984872 روی Commit اجرایی `6ec424ec`: CycloneDX 1.6 با ۷۲ مؤلفه؛ یک یافته خام Pillow 13.0.0/CVE-2026-137940؛ یک VEX محدود و صفر یافته تأییدنشده. VEX وصله‌کردن Pillow نیست و در ۵ ژانویه ۲۰۲۷ منقضی می‌شود.

**مرز پذیرش:** رجیستری روی فایل‌سیستم محلی/مشترک و با قفل چندپردازه‌ای طراحی شده است؛ قفل توزیع‌شده چندمیزبانه، Object Storage، encryption/backup/retention، امضای Manifest و اعتبارسنجی حقوقی/آنلاین License یا DOI پیاده‌سازی نشده‌اند. ثبت `usage_rights_verified` یک اظهار Metadata است، نه تأیید حقوقی مستقل. DATA-04 برای Dataset واقعی مجاز همچنان Blocked است تا مجوز/Terms/Label هر منبع واقعاً بررسی شود.

## Snapshot وضعیت CI برای Dataset Card، Prometheus و Model Monitoring CLI — ۲۲ دسامبر ۲۰۲۶

- کد/تست جدیدترین مجموعه: `6b21a333567bf03c9c9e22301d34632fe7b1efcef05b5a15f9e10c637334ca24`. آخرین HEAD مستندات: `7c17ed376a5f9f5ba5fb1e9732f79b772e9ef4bd8980ce3c409a8d73681d36df`.
- Python CI #51102525864 روی SHA کد/تست در زمان این ثبت هنوز **queued** است؛ هیچ PASS/FAIL برای Unit/API/PostgreSQL/Timescale/Redis/MQTT/Ruff ادعا نمی‌شود.
- Clean OS #51102526188 روی SHA کد/تست: **۴/۴ Runner موفق** (Windows/Ubuntu × Python 3.11/3.12).
- Gitleaks #51102743824 روی HEAD مستندات `7c17ed3`: موفق.
- Supply-chain #51102129772، Optional Deep Learning CPU #51102129776، Synthetic Benchmark #51102129755 و Dashboard smoke #51102129313 روی ancestor کد `4b02b66` موفق؛ این‌ها را به‌عنوان Workflowهای یکسان روی آخرین SHA تست/مستندات معرفی نمی‌کنیم.

**محدوده جدید:** Draft Dataset Card از Metadata رجیستری تولید می‌شود و موارد ناقص/License بررسی‌نشده را علامت می‌زند؛ CLI پایش مدل یک Window از CSV را با Reference جدا ارزیابی و در SQLite/PostgreSQL ذخیره می‌کند؛ Prometheus exporter آخرین Outbox/Redis و snapshot مدل را منتشر می‌کند. این قابلیت‌ها پذیرش داده واقعی دارای مجوز، Scheduler دائمی، Prometheus/Alertmanager مستقر، SHAP یا ارزیابی Holdout واقعی محسوب نمی‌شوند.

## الحاقیه پذیرش Dashboard تاریخچهٔ Model Monitoring — ۲۲ دسامبر ۲۰۲۶

- `dashboard/monitoring.py` خواندن فقط‌خواندنی تاریخچه را از SQLite موجود یا PostgreSQL با Runtime URL انجام می‌دهد؛ Helper جدول، میانگین Missing Rate، بیشینه PSI، latency و تعداد Alert را آماده می‌کند.
- صفحهٔ `تاریخچه پایش مدل` در `dashboard/app.py` فیلتر زوج Model/Version، محدودیت Snapshot، جدول، نمودار anomaly/latency و جزئیات JSON را اضافه می‌کند؛ صفحهٔ قبلی آزمایشگاه آفلاین حفظ شده است.
- تست‌ها مسیر SQLite، فیلتر، مرتب‌سازی، تاریخچه خالی، ورودی ناقص و انتخاب Backend را پوشش می‌دهند؛ PostgreSQL history query نیز تست واقعی Integration دارد.
- Dashboard smoke #51103829378 روی Commit `4bf66b6` موفق است. Python CI #51103943038 روی کد/تست جدیدتر `478ffd7` هنوز queued و Clean OS #51103949507 pending است.

**مرز پذیرش:** این Dashboard صفحه‌ای محلی/Read-only است؛ احراز هویت چندکاربره، RBAC، TLS/Reverse Proxy، Dashboard مرکزی یا deploy عمومی امن در این تغییر پیاده نشده‌اند. برای دسترسی شبکه‌ای نباید آن را بدون لایهٔ احراز هویت/Proxy مورد اعتماد در معرض اینترنت قرار داد.

## Snapshot پذیرش Shapley، Dataset Card و CI یکپارچه — ۲۲ دسامبر ۲۰۲۶

**Commit کد/تست آزموده‌شده:** `8b4e748f004f6306e81e4b77124bf6c2e76b67f4cfa7fa1b40df9cf8cd2532ce`.

- Python CI #51106888606: **۷/۷ Job موفق**؛ Python 3.11 و Python 3.12 هرکدام **۴۸۲ passed و ۱۸ skipped**؛ API **۶۲ passed**؛ PostgreSQL **۲۶ passed**؛ TimescaleDB **۱۵ passed**؛ MQTT **۲۳ passed**؛ Redis **۱۲ passed**؛ Ruff در همه Jobها موفق.
- Clean OS acceptance #51106888575: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51106888532 موفق.
- Software supply-chain audit #51106888483 موفق: CycloneDX 1.6 با ۷۲ مؤلفه؛ یک یافته خام Pillow 13.0.0؛ یک یافته ارزیابی‌شده با VEX محدود؛ صفر یافته تأییدنشده؛ Artifact #17566173706 موفق Upload شد.
- Shapley implementation: Interventional Monte Carlo، Reference سالم، Seed، efficiency residual، Monte Carlo SE و محدودیت workload؛ تست‌های additive, interaction, reproducibility, invalid inputs و no-mutation در دو نسخه Python اجرا شده‌اند.
- Dataset Card: Draft از Metadata رجیستری، Hash Artifact و Hash خروجی کارت، چک‌لیست Human Review؛ فایل موجود overwrite نمی‌شود؛ HTML/Markdown ورودی escape می‌شود؛ دست‌کاری Dataset قبل از export رد می‌شود.
- Model Monitoring: CLI یک‌پنجره‌ای CSV، ذخیره SQLite/PostgreSQL، Prometheus metrics و Dashboard تاریخچهٔ محلیِ فقط‌خواندنی؛ همهٔ موارد نرم‌افزاری فوق در همین Python CI سبز هستند.

**مواردی که همچنان به معنی پایان کل پروژه نیستند:** دادهٔ واقعی مستقل دارای مجوز، Dataset Card تأییدشده برای هر منبع، ارزیابی Cross-Domain/Holdout و calibration میدانی، Conditional SHAP/TreeSHAP، counterfactual با قیود فیزیکی، Scheduler دائمی و Dashboard چندکاربره، Prometheus/Alertmanager/SIEM مستقر، Redis HA/PKI/ACL/TLS، load/failover واقعی، HIL/Gateway، GPU واقعی، KMS/Vault/HSM، IdP/MFA، SIEM/WORM، DR سازمانی و Branch Protection/Required Checks.


## الحاقیه پذیرش گزارش کیفیت متصل به Dataset Card — ۲۲ دسامبر ۲۰۲۶

- CLI رجیستری اکنون گزارش ساختاری `profile` را با Hash Artifact تولید می‌کند و آن را در صورت تطبیق ID/Version/registry SHA/source SHA به Dataset Card پیش‌نویس ضمیمه می‌کند.
- Card مقادیر Profile Status، scan completeness، rows scanned، metrics، thresholds و violations و SHA-256 بایت‌های گزارش را ثبت می‌کند. گزارش ناقص یا متعلق به Artifact دیگر رد می‌شود.
- تست‌ها مسیر موفق profile→card، اختلاف dataset ID، گزارش JSON نامعتبر، گزارش ناقص و Status ناسازگار را پوشش می‌دهند.
- **محدودیت تضمین:** Hash گزارش برای شناسایی بایت‌های دقیق است و به‌تنهایی امضای دیجیتال یا اثبات منشأ مستقل محسوب نمی‌شود؛ خروجی همچنان Draft است و تأیید License/DOI/Units/Label semantics به بازبینی انسانی نیاز دارد.
- Python CI روی SHA کد/تست نهایی `1e88bec2058cddb2017fad01d5da8ba64c3f671d86826c9884080ca470817921` در زمان این الحاقیه queued است؛ PASS/FAIL نهایی این فاز بعد از پایان Workflow ثبت خواهد شد.

## الحاقیه پذیرش گیت پوشش شاخه‌ای Dataset Registry/Card — ۲۲ دسامبر ۲۰۲۶

- Extra توسعه شامل `pytest-cov` شد و Python CI یک Gate مستقل برای تست‌های Dataset Card و Dataset CLI اجرا می‌کند.
- پوشش Branch دو ماژول `iot_sensor_integrity.registry.dataset_card` و `iot_sensor_integrity.registry.dataset_cli` سنجیده می‌شود و حد پذیرش ۷۵٪ است.
- این کنترل فقط دو ماژول مذکور را پوشش می‌دهد و ادعای پوشش جامع کل مخزن نیست.
- Commit کد/Workflow: `aa7776ab` و `72052114`. Commit مستندات ماتریس/پیشرفت بعد از آن ثبت شده است.
- Python CI #51116466411 روی SHA کد/Workflow `72052114a7b67ebc80163ce0f009ca82eeb60a4008bd97ff27f615884a645f85`: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **۵۵۱ passed و ۱۸ skipped**؛ API ۶۲، PostgreSQL ۲۶، TimescaleDB ۱۵، MQTT ۲۳، Redis ۱۲؛ Ruff سبز.
- Branch coverage gate در هر دو Python: Dataset Card **۹۰٪**، Dataset CLI **۸۹٪**، مجموع **۸۹٫۴۱٪**؛ حد ۷۵٪ پاس و ۳۸ تست مختص Card/CLI موفق.
- Gitleaks #51116598214 روی آخرین HEAD مستندات `0406931e9b3a6475a522b96792f6cc8858e9c99f0569c6970908f308e57ff779` موفق است.
- Clean OS #51116445289 روی SHA قبلی کد/وابستگی `aa7776ab8cdbdc118f694ea68e158eb84aeeaeecc28ca99e27b929ed1b790498` جداگانه اجرا شده؛ یک Runner Ubuntu/Python 3.11 موفق و سه Runner دیگر هنگام ثبت در حال اجرا بودند. پذیرش OS کامل تا موفقیت چهار Runner اعلام نمی‌شود.

## الحاقیه پذیرش گیت پوشش چهار ماژول Dataset و CI نهایی — ۲۲ دسامبر ۲۰۲۶

- Python CI #51117581956 روی SHA `13c6b7a2afe1e76c9ba2e841a22a91cfa8a7c467cb166d8913f45bb197dbe715`: ۷/۷ Job موفق؛ Python 3.11 و 3.12 هرکدام ۵۵۱ passed و ۱۸ skipped؛ API ۶۲، PostgreSQL ۲۶، TimescaleDB ۱۵، MQTT ۲۳ و Redis ۱۲؛ Ruff سبز.
- Branch Coverage در هر دو نسخه برای چهار ماژول: `dataset_registry.py` ۸۵٪، `dataset_quality.py` ۹۰٪، `dataset_card.py` ۹۰٪ و `dataset_cli.py` ۸۹٪؛ مجموع ۸۸٫۷۸٪ در برابر حد ۷۵٪؛ ۷۷ تست اختصاصی در هر نسخه موفق.
- Clean OS #51116445289 روی SHA `aa7776ab8cdbdc118f694ea68e158eb84aeeaeecc28ca99e27b929ed1b790498`: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51117581556 روی SHA کد `13c6b7a2` موفق.
- Supply-chain/SBOM #51116445359، Dashboard smoke #51116445399، Deep Learning CPU #51116445226 و Synthetic Benchmark #51116445186 روی SHA `aa7776ab` موفق‌اند. این شواهد به همان SHAهای گزارش‌شده تعلق دارند؛ ادعای اجرای همه این Workflowها روی SHA `13c6b7a2` مطرح نیست.
- تغییرات مستندات پس از آزمون‌ها در Commitهای جداگانه انجام می‌شوند؛ نتایج CI به SHA کد/Workflow دقیق بالا متصل‌اند، نه به Commit مستندات.

**مرز پذیرش:** چهار ماژول Dataset تحت Branch Coverage قرار گرفته‌اند، اما پوشش کل مخزن، Type Checking و SAST کامل هنوز جزو کارهای باز هستند. پذیرش تولید/مجوز واقعی Dataset، Cross-Domain/PIADE، HIL و Production نیز مستقل از PASS نرم‌افزاری باقی می‌ماند.

## الحاقیه پذیرش Type Checking هدفمند Dataset و CI نهایی — ۲۲ دسامبر ۲۰۲۶

- `mypy>=1.13,<2` به Extra توسعه اضافه شد؛ Python CI اکنون با `--check-untyped-defs` چهار ماژول Registry، CSV Quality، Dataset Card و Dataset CLI را بررسی می‌کند.
- Python CI #51118422459 روی SHA `e15fb88adad54c291afffa6c18565f54899d759977e084be9e9b597fc4318b8e`: ۷/۷ Job موفق؛ Unit در هر Python ۵۵۱ passed و ۱۸ skipped؛ API ۶۲؛ PostgreSQL ۲۶؛ TimescaleDB ۱۵؛ MQTT ۲۳؛ Redis ۱۲؛ Ruff و Mypy موفق.
- Branch coverage برای چهار ماژول Dataset در Python 3.11 و 3.12: Registry ۸۵٪، Quality Profiler ۹۰٪، Card ۹۰٪، CLI ۸۹٪؛ مجموع ۸۸٫۷۸٪ و ۷۷ تست Gate موفق در هر نسخه.
- Mypy در Python 3.11 و 3.12: `Success: no issues found in 4 source files`.
- Clean OS #51118394434 روی SHA `12343f903a212c8eee11c74317d161a8e98a82d204b2095caf45b6e557b85821`: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51118422501 روی SHA کد/Workflow `e15fb88a` موفق است؛ Supply-chain #51118394285، Dashboard smoke #51118394322 و Deep Learning CPU #51118394364 روی SHA `12343f90` موفق‌اند.
- Synthetic Benchmark #51118394328 روی SHA `12343f90` هنگام ثبت این الحاقیه هنوز در حال اجرا بوده است؛ نتیجه تا پایان Run اعلام نمی‌شود.

**محدودیت:** Mypy و Branch Coverage فقط چهار ماژول Dataset را هدف می‌گیرند؛ این گیت‌ها پوشش/نوع‌سنجی سراسری کل مخزن یا SAST کامل نیستند.

## الحاقیه پذیرش سخت‌سازی PIADE و اسکن Bandit کل Source — ۲۲ دسامبر ۲۰۲۶

- دانلودر PIADE URL و Redirect را به HTTPS روی `zenodo.org`/زیردامنه‌ها محدود می‌کند؛ port غیر ۴۴۳، userinfo و Schemeهای غیر HTTP(S) رد می‌شوند. فایل ابتدا در temporary path نوشته می‌شود، MD5 رسمی Zenodo بررسی می‌شود و SHA-256 در Manifest ثبت می‌گردد.
- تست‌های Unit برای scheme، host، credential، port و Redirect غیرمجاز اضافه شده‌اند؛ تست‌ها از پاسخ Mock استفاده می‌کنند و ادعای دریافت Dataset واقعی نیستند.
- Python CI #51122715043 روی SHA `b0933c64ab52937ce29eda1d413e1eab4758fdcdeeeaa9074582da9c34882b27`: ۷/۷ Job موفق؛ Python 3.11/3.12 هرکدام ۵۶۶ passed و ۱۸ skipped؛ API ۶۲، PostgreSQL ۲۶، TimescaleDB ۱۵، MQTT ۲۳، Redis ۱۲؛ Ruff موفق.
- Branch coverage چهار ماژول Dataset در هر دو Python: Registry ۸۵٪، Quality ۹۰٪، Card ۹۰٪، CLI ۸۹٪؛ مجموع ۸۸٫۸۰٪؛ ۷۹ تست Gate موفق. Mypy در چهار فایل بدون خطا.
- Bandit در هر دو Python روی کل `src/iot_sensor_integrity` با حد Severity/Confidence = Medium اجرا شد و بدون یافتهٔ Medium/High موفق شد.
- Clean OS #51122714929: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق؛ Gitleaks #51122714967 و Supply-chain #51122714893 روی SHA `b0933c64` موفق.
- Synthetic Benchmark #51118394328 روی SHA `12343f90` موفق؛ این مدرک به همان SHA اجرا مربوط است و نه SHA فعلی `b0933c64`.

**مرز پذیرش تجربی:** دانلودر PIADE از نظر تست نرم‌افزاری/امنیت URL CI-tested است؛ Dataset خام رسمی هنوز در این فاز دانلود/بازبینی و برای Cross-Domain empirical استفاده نشده. DOI/License، ساختار، واحد فیزیکی، label mapping و مناسب‌بودن علمی باید پیش از ارائهٔ Metric واقعی مستقلاً بررسی شوند.

**مرز پذیرش امنیتی:** Bandit کل بستهٔ اصلی Python را اسکن می‌کند، اما SAST جامع Docker/IaC/Workflow/Container و Type Checking کل مخزن هنوز تکمیل نشده‌اند.

## Snapshot پذیرش Dataset Quality و امن‌سازی Downloader در ۲۲ دسامبر ۲۰۲۶

**کد/تست پذیرش‌شده:** `b0933c64ab52937ce29eda1d413e1eab4758fdcdeeeaa9074582da9c34882b27`.

- Python CI #51122715043: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **۵۶۶ passed و ۱۸ skipped**؛ API **۶۲ passed**؛ PostgreSQL **۲۶ passed**؛ TimescaleDB **۱۵ passed**؛ MQTT **۲۳ passed**؛ Redis **۱۲ passed**؛ Ruff موفق.
- Dataset Quality Gate در هر Python: **۷۹ تست موفق**؛ Branch coverage ماژول‌های Registry/Quality/Card/CLI برابر **۸۸٫۸۰٪** در برابر حداقل ۷۵٪؛ Mypy در چهار فایل بدون خطا؛ Bandit روی کل `src/iot_sensor_integrity` بدون یافته Medium/High.
- Clean OS #51122714929: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51122714967 موفق.
- SBOM/Supply-chain #51122714893 موفق؛ CycloneDX 1.6 با **۷۲ مؤلفه**؛ یک یافته خام در یک Package، یک مورد VEX-assessed، صفر یافته تأییدنشده؛ Artifact #17575496331 با Digest `ab1c14aa1574942fd282e68fddcfda7ccde3ca76f3c19779f58b683a59f79e60` Upload شد.
- CSV Quality: نرخ خطای عددی/Timestamp در هر ستون محاسبه و بدترین ستون در Threshold کلی اعمال می‌شود؛ سلول خالی با Token سفارشی همچنان Missing است؛ CSV بدون هیچ ردیف داده، مستقل از Threshold، FAIL می‌شود؛ Timestamp بدون Timezone جدا از Timestamp نامعتبر گزارش می‌شود.
- PIADE Downloader: URL و Redirect به HTTPS روی Zenodo/زیر‌دامنه‌ها با Port 443 و بدون Userinfo/Fragment محدود شده؛ سقف پنج Redirect و سقف فایل 128 MiB؛ انتشار فایل فقط پس از تطبیق MD5 رسمی و ثبت SHA-256. تست‌ها از پاسخ‌های ساختگی/Redirectهای آزمایشی استفاده می‌کنند.

**محدودهٔ باز:** این CI دانلود واقعی PIADE یا تحلیل تجربی آن را اجرا نکرده است. همچنین Data Quality Profile ساختاری، واحدهای فیزیکی/معناشناسی Label/مجوز حقوقی را تأیید نمی‌کند؛ Branch Protection، Object Storage/Backup توزیع‌شده، Production HA/ACL/TLS، SIEM/Alert routing و HIL/Gateway واقعی خارج از این پذیرش باقی‌اند.

## الحاقیه پذیرش گزارش و Manifest پروژه مرجع — ۲۲ دسامبر ۲۰۲۶

فرمان `iot-integrity reference-project` علاوه بر CSV داده، Metadata، Prediction، JSON report و SQLite، اکنون دو خروجی دیگر تولید می‌کند:

- `evaluation_report.md`: گزارش انسانی با تنظیمات اجرا، Point/Event metrics، وضعیت دیتابیس و محدودیت‌های Detector؛ Synthetic-only بودن نتایج صریح است.
- `run_manifest.json`: پیکربندی اجرا و SHA-256/size برای Dataset CSV، Metadata JSON، Prediction CSV، JSON report، Markdown report و SQLite database. Manifest عمداً خودش را Hash نمی‌کند.

تست `tests/test_reference_project.py` اجرای کامل این مسیر را بررسی می‌کند و Hash/size هر Artifact را از روی بایت‌های واقعی مجدداً محاسبه و Verify می‌کند. این افزوده، خروجی قابل‌ردیابی برای نمونه پروژه مرجع می‌سازد؛ نتایج همچنان داده مصنوعی‌اند و به‌عنوان کارایی Plant واقعی، Cross-Domain یا ادعای صنعتی قابل تفسیر نیستند.

Commitهای پیاده‌سازی:
- `a60162a5` — تولید Markdown report و run manifest.
- `c8696e0e` و `e48467e2` — تست Artifactها و اصلاح import آزمون.
- `89fad7c7` — اصلاح Markdown delimiters.

شواهد CI این الحاقیه پس از تکمیل اجرای Python CI روی HEAD نهایی ثبت می‌شوند؛ نتایج Commitهای میانی به SHA نهایی نسبت داده نمی‌شوند.

## الحاقیه پذیرش گزارش تجمیعی Benchmark و Robustness — ۲۲ دسامبر ۲۰۲۶

مسیرهای Synthetic Benchmark و Robustness اکنون از ماژول مشترک `evaluation/artifacts.py` برای تولید سه‌گانهٔ Summary JSON، گزارش Markdown و Manifest استفاده می‌کنند.

| مسیر | گزارش انسانی | Manifest | Artifactهای تحت Hash |
|---|---|---|---|
| Synthetic Benchmark | `benchmark_report.md` | `benchmark_manifest.json` | runs CSV، aggregates CSV، pairwise comparisons CSV، summary JSON و report Markdown |
| Robustness Benchmark | `robustness_report.md` | `robustness_manifest.json` | runs CSV، aggregates CSV، summary JSON و report Markdown |

Manifestها علاوه بر پیکربندی Detector/Scenario، Hash دیتاست مبنا و در مسیر Robustness Hash اغتشاش‌ها را نگه می‌دارند. خود Manifest از Hash list خارج است. تست‌های `tests/test_synthetic_benchmark.py` و `tests/test_robustness_benchmark.py` اندازه بایت و SHA-256 هر خروجی را از روی فایل واقعی Verify می‌کنند.

Workflow `.github/workflows/synthetic-benchmark.yml` نیز به‌روزرسانی شد تا وجود دو گزارش و دو Manifest را کنترل و تمام Hashها را در CI مجدداً محاسبه کند. Python CI #51152953959 و Clean OS #51152954810 روی SHA کد `a05e827` موفق شدند؛ Synthetic multi-seed Benchmark #51152954789 نیز validatorهای گزارش/Manifest را گذراند و Artifact #17588000842 آپلود شد. نتایج هر اجرا فقط به همان SHA مربوط‌اند.

**محدوده:** نتایج همچنان کاملاً مصنوعی‌اند. این تغییر صحت و تکرارپذیری فایل‌های گزارش/آزمایش را تقویت می‌کند و هیچ ادعای عملکرد واقعی، Cross-Domain یا صنعتی ایجاد نمی‌کند.

## الحاقیه پذیرش Manifest دیتاست مصنوعی — ۲۲ دسامبر ۲۰۲۶

`write_dataset()` در `simulation/dataset_builder.py` بعد از نوشتن CSV و Metadata، فایل `*.manifest.json` تولید می‌کند. API قبلی آن تغییر نکرده و دو مسیر CSV/Metadata همچنان بازگردانده می‌شوند. Manifest، Seed/Level/تعداد نمونه/نسخه Generator، و SHA-256/byte size فایل CSV و JSON Metadata را ثبت می‌کند. خودش را Hash نمی‌کند.

تست `tests/test_dataset_writer_manifest.py` سه خروجی، سازگاری Dataset ID/Metadata، صحت SHA-256/byte size و یکسان‌بودن Hashهای خروجی با Seed/Level یکسان را بررسی می‌کند. شواهد نهایی Python CI و Clean OS پس از تکمیل اجرای فعلی روی آخرین SHA ثبت می‌شوند؛ تا آن زمان این مورد «پیاده‌سازی شده با CI در حال اجرا» است.

**محدودیت:** این Manifest کنترل یکپارچگی فایل است، نه امضای دیجیتال یا اثبات منشأ مستقل. داده‌های تولیدشده همچنان Synthetic هستند؛ تأیید انسانی License، schema/units/labels و ارزیابی روی داده واقعی به‌صورت جداگانه لازم است.



### شواهد نهایی Manifest دیتاست

- Python CI #51151561830 روی SHA `84b63af9e149e8c252c68b67beae4ee32acb2b4e6d0348d9949939c0d6bbb348`: هفت از هفت Job موفق؛ Python 3.11/3.12 هرکدام ۵۶۹ تست موفق و ۱۸ Skip؛ API ۶۲، PostgreSQL ۲۶، Redis ۱۲، MQTT ۲۳ و TimescaleDB ۱۵ تست موفق؛ Ruff موفق.
- دو Gate اختصاصی: ۷۹ تست و ۲۴ تست موفق؛ پوشش ۸۸٫۸۰٪ و ۹۰٫۴۱٪؛ Mypy بدون خطا در پنج فایل.
- Clean OS #51151562406: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51151914128 روی Snapshot مستنداتی بعدی موفق؛ این Run به SHA مستندات نسبت دارد، نه به SHA کد.


### شواهد نهایی پذیرش Point-Level CLI و گزارش‌ها — ۲۲ دسامبر ۲۰۲۶

- SHA کد/تست: `a05e82785abf2e75fabc566c54a4ede3302e76876688b6e2a1f38c08f0e6ffaf`.
- Python CI #51152953959: ۷/۷ Job موفق؛ Python 3.11 و 3.12 هرکدام ۵۷۱ passed و ۱۸ skipped؛ API ۶۲، PostgreSQL ۲۶، Redis ۱۲، MQTT ۲۳ و TimescaleDB ۱۵ تست موفق؛ Ruff موفق.
- Dataset/PIADE branch-coverage gate: ۷۹ و ۲۴ تست موفق؛ coverage به‌ترتیب ۸۸٫۸۰٪ و ۹۰٫۴۱٪؛ Mypy در پنج فایل بدون خطا.
- Clean OS #51152954810: چهار از چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51152954807 و SBOM #51152954812 روی همان SHA موفق.
- Benchmark #51152954789 در زمان ثبت این Snapshot هنوز در حال اجراست و PASS آن به‌عنوان شاهد ثبت نشده است.

## الحاقیه پذیرش Dataset/Generate CLI Manifest — ۲۲ دسامبر ۲۰۲۶

`iot-integrity generate` اکنون CSV، Metadata و Manifest ایجاد می‌کند. حمله بدون `--sensor-id` رد می‌شود و شناسه رخداد از نوع حمله و Seed ساخته می‌شود تا بازتولیدپذیر باشد. `iot-integrity dataset` نیز مسیر Manifest را در JSON خروجی CLI چاپ می‌کند. تست‌های جدید Hash و byte size ورودی‌ها، تطبیق Metadata و تکرارپذیری Seed ثابت را کنترل می‌کنند.

### شواهد روی SHA کد/تست

- SHA: `de8c5c21f060b125d604daab8e804e8a3276d13c8c168882bf3b1977f2443c85`.
- Python CI #51156269243: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **575 passed و 18 skipped**.
- API/OIDC ۶۲؛ PostgreSQL ۲۶؛ Redis ۱۲؛ MQTT Bridge ۲۳؛ TimescaleDB ۱۵ تست موفق؛ دو Gate اختصاصی ۷۹ و ۲۴ تست موفق؛ Coverage برابر ۸۸٫۸۰٪ و ۹۰٫۴۱٪؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51156269121: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51156269146 روی همین SHA موفق.

نتایج Benchmark کامل #51152954789 روی SHA قبلی `a05e827` جداگانه پذیرفته شده‌اند و به SHA کد فعلی نسبت داده نمی‌شوند. این تغییرات منشأ یا اعتبار علمی داده مصنوعی را اثبات نمی‌کنند.

### الحاقیه پذیرش خروجی CLI تولید داده — ۲۲ دسامبر ۲۰۲۶

روی SHA کد/تست `de8c5c21f060b125d604daab8e804e8a3276d13c8c168882bf3b1977f2443c85`:

- Python CI #51156269243: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **575 passed و 18 skipped**.
- API/OIDC ۶۲، PostgreSQL ۲۶، Redis ۱۲، MQTT Bridge ۲۳ و TimescaleDB ۱۵ تست موفق؛ دو Gate اختصاصی ۷۹ و ۲۴ تست موفق؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51156269121: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51156269146: موفق روی همان SHA.

تست‌های جدید `generate` و `dataset` در این Run پذیرفته شدند: Generate سه فایل CSV/Metadata/Manifest می‌سازد، Event ID را برای Seed ثابت قطعی می‌کند و بدون Sensor ID حمله را رد می‌کند؛ Dataset CLI مسیر Manifest را در JSON خروجی چاپ می‌کند. این پذیرش نرم‌افزاری هیچ ادعای صحت برچسب یا عملکرد میدانی ایجاد نمی‌کند.

## الحاقیه پذیرش Model Registry → Monitoring lineage — ۲۲ دسامبر ۲۰۲۶

### رفتار پذیرفته‌شده

- وقتی `--model-registry-dir` فعال است، CLI و Daemon پیش از هر Window باید `model_name@model_version` را در `ModelArtifactRegistry` پیدا و SHA-256 فایل را Verify کنند.
- اگر نسخه ثبت نشده، فایل حذف یا محتوای فایل عوض شده باشد، پایش Fail-Closed است؛ Snapshot جدید ذخیره نمی‌شود و فایل Window Daemon برای بررسی/Retry در Inbox باقی می‌ماند.
- مقدار `model_artifact_sha256` در `ModelMonitoringReport`، خروجی CLI، رکورد Manifest Daemon و ستون Snapshot در SQLite/PostgreSQL ذخیره و از طریق latest/history و Read-only Dashboard قابل خواندن است.
- بدون اتصال Registry، مقدار ستون nullable برابر NULL باقی می‌ماند؛ این حالت سازگاری برای اجرای آموزشی/قدیمی حفظ شده است.
- Migration افزایشی Alembic با شناسه `0006_model_artifact_digest` ستون را به DBهای قدیمی اضافه می‌کند؛ SQLiteStore.initialize نیز دیتابیس SQLite قدیمی را به‌صورت additive به‌روز می‌کند. Snapshotهای موجود حذف یا بازنویسی نمی‌شوند.

### شواهد CI

- Python CI #51165866693 روی SHA `570ff1ba6cf8e474a4f6d383ed073f41ba658b1abf74ec3a08bdca5f37b4d413`: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **586 passed و 18 skipped**؛ ۱۸ Skip به‌دلیل Extraهای اختیاری نصب‌نشده در Job عمومی است.
- Integration: API/OIDC **62**، PostgreSQL **26**، Redis **12**، MQTT **23**، TimescaleDB **15** تست موفق.
- دو Gate Dataset/PIADE: **79** و **24** تست موفق؛ Coverage برابر **88.80%** و **90.41%**؛ Mypy در پنج فایل بدون خطا؛ Ruff موفق.
- Clean OS #51165866928: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51165867034 روی همان SHA موفق.

**مرز:** این کار lineage و یکپارچگی نسخه فایل مدل را به Snapshot متصل می‌کند؛ اصالت ناشر، امضای دیجیتال، امنیت Registry در برابر مدیر میزبان یا کیفیت/درستی پیش‌بینی را اثبات نمی‌کند. Registry فعلی محلی و single-filesystem است.

## شواهد نهایی پذیرش GH-23 روی آخرین SHA کد/تست — ۲۳ دسامبر ۲۰۲۶

- SHA کد/تست: `d92147cb6ff71c7738345aa244a90d851ec104dc199a5bf977543ba70d4102d4`.
- Python CI #51255364976: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **۶۴۴ passed و ۱۸ skipped**.
- Integrationها: API/OIDC **۶۲**، PostgreSQL **۲۷**، Redis **۱۲**، MQTT Bridge **۲۳** و TimescaleDB **۱۵** تست موفق.
- Dataset/PIADE Gateها: **۷۹** و **۲۴** تست موفق؛ Coverage به‌ترتیب **۸۸٫۸۰٪** و **۹۰٫۴۱٪**؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51255364809: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51255364865 روی همان SHA موفق.
- SBOM #51254967573 روی SHA پایهٔ کد `0cc998d` موفق؛ Commitهای بعدی شامل مستندات و تست CLI بودند و وابستگی Runtime جدیدی اضافه نشده است.

**محدودیت پذیرش:** CI صحت نرم‌افزار، ذخیره/بازیابی تاریخچه، idempotency، Migration و حداقل دسترسی Runtime را تأیید می‌کند. هنوز داده واقعی دارای مجوز، Labelهای مستقل adjudicated، Cross-Device/Cross-Time/Plant holdout و SLOهای هشدار میدانی اجرا نشده‌اند.

## شواهد تکمیلی Prometheus و منع DELETE در GH-23 — ۲۳ دسامبر ۲۰۲۶

- Exporter فقط آخرین Trust Calibration Window ذخیره‌شده را می‌خواند؛ هیچ Window یا Label جدیدی تولید نمی‌کند.
- Gaugeهای One-hot وضعیت `ok/alert/insufficient_samples`، sample/class counts، زمان/سن Snapshot، Brier، Log-Loss، ECE/MCE، False-Accept و Trusted Recall همراه `*_available` اضافه شده‌اند.
- Alertها به Category ثابت و محدود نگاشت می‌شوند؛ Model/Version، Policy SHA، Window ID، Dataset/Label Fingerprint، Sensor ID، Feature Name و متن Alert خام Label متریک نیستند.
- در نبود Window، `latest_window_present=0`؛ در Window ناکافی Metric محاسبه‌نشده با `*_available=0` مشخص می‌شود و صفر جعلی منتشر نمی‌گردد.
- تست‌ها حالت Alert، insufficient samples، نبود Snapshot، عدم انتشار شناسه‌های حساس و cardinality ثابت را پوشش می‌دهند.
- تست Runtime Role در PostgreSQL اکنون هر دو مجوز `UPDATE` و `DELETE` را برای جدول Trust Calibration History صریحاً False می‌سنجد.

### آخرین شواهد کد/تست

- SHA: `6b740bcf889b398f17c272f0480e96482af0104940dde6f5de4613b060fae989`.
- Python CI #51256972140: ۷/۷ Job موفق؛ Python 3.11/3.12 هرکدام ۶۴۷ passed و ۱۸ skipped.
- Integration: API/OIDC ۶۲، PostgreSQL ۲۷، Redis ۱۲، MQTT ۲۳، TimescaleDB ۱۵ تست موفق.
- Dataset/PIADE Gateها: ۷۹ و ۲۴ تست موفق؛ Coverage برابر ۸۸٫۸۰٪ و ۹۰٫۴۱٪؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51256972133: چهار Runner موفق؛ Gitleaks #51256972139 موفق.
- SBOM #51256739802 روی SHA پایه Dependency `ad383db623b99c0e1ca005cb1f6d93e9540e624a337480a86d41d9d7949f5e54` موفق؛ تغییرات بعدی Runtime Dependency تازه‌ای اضافه نکرده‌اند.

## شواهد نهایی Templateهای Prometheus Rule روی SHA کد/تست — ۲۳ دسامبر ۲۰۲۶

- SHA: `c4da0eec2ce61b0fc15ff10f10427ea2be585729c5f6934faffb1ccb07661354`.
- Python CI #51259037980: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **۶۵۱ passed و ۱۸ skipped**.
- Integration: API/OIDC ۶۲، PostgreSQL ۲۷، Redis ۱۲، MQTT ۲۳ و TimescaleDB ۱۵ تست موفق.
- Dataset/PIADE Gateها: ۷۹ و ۲۴ تست موفق؛ Coverage برابر ۸۸٫۸۰٪ و ۹۰٫۴۱٪؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51259037977: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق؛ Gitleaks #51259038095 روی همان SHA موفق.
- YAML rule tests، یکتایی Rule Name، برچسب‌های ثابت، دسته‌بندی همه Alertها، جداسازی missing/stale/insufficient/degradation و تست اختیاری promtool در صورت نصب.
- Ruleها Threshold و Duration نمونه دارند؛ Alertmanager receiver و SLO production به پیکربندی مالک سرویس وابسته‌اند.

## شواهد نهایی Prometheus Recording/Alert Rule Templates — ۲۳ دسامبر ۲۰۲۶

- SHA کد/تست: `c4da0eec2ce61b0fc15ff10f10427ea2be585729c5f6934faffb1ccb07661354`.
- Python CI #51259037980: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **۶۵۱ passed و ۱۸ skipped**.
- Integration: API/OIDC ۶۲، PostgreSQL ۲۷، Redis ۱۲، MQTT ۲۳ و TimescaleDB ۱۵ تست موفق.
- Dataset/PIADE Gateها: ۷۹ و ۲۴ تست موفق؛ Coverage برابر ۸۸٫۸۰٪ و ۹۰٫۴۱٪؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51259037977: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق؛ Gitleaks #51259038095 روی همان SHA موفق.
- `tests/test_prometheus_rules.py` ساختار دو Group، یکتایی Rule Name، برچسب‌های ثابت، Categoryهای محدود، جداسازی missing/stale/insufficient/degradation و optional promtool validation را کنترل می‌کند.
- Ruleها فقط Template هستند؛ ۱۵ دقیقه نبود Window و ۹۰۰ ثانیه staleness نمونه‌اند؛ Alertmanager receiver، Secret routing و SLO نهایی در محیط مقصد تنظیم نشده‌اند.

## شواهد Alertmanager امن و اعتبارسنجی amtool — ۲۳ دسامبر ۲۰۲۶

- Alertmanager configuration: `alertmanager/alertmanager.yml.example`; policy/template-only, no real receiver credentials.
- Template فقط ۱۰ نام مشخص Trust Calibration با Severity ثابت را به Webhook می‌فرستد؛ Root receiver خنثی است و Alertهای غیرمرتبط را دور می‌اندازد.
- Webhook URL با `url_file` از مسیر `/run/secrets/iot_trust_alert_webhook_url` خوانده می‌شود؛ Redirect غیرفعال، TLS verification اجباری و حداقل TLS 1.2 است؛ CA خصوصی و mTLS فقط از طریق Secret mount فعال می‌شوند.
- Workflow #51261294528 روی SHA Config `f6fa9eeb7e5396576734c2643df26662fb1e5089a60378e4d6fb89e59506f886` با Alertmanager `v0.35.1` و `amtool check-config --enable-feature=utf8-strict-mode` موفق شد.
- URL آزمایشی فقط در Secret موقت Runner بود و از دامنه رزروشده `.invalid` استفاده می‌کرد؛ هیچ Webhook واقعی/درخواست Notification اجرا نشد.
- Python CI #51261199717 روی SHA کد/تست `6adcedd56e005ee49f2ce3584cfcb63e0c3d552899778b903787bd8e8847ae3c`: ۷/۷ Job موفق؛ Python 3.11/3.12 هرکدام ۶۵۵ passed/۱۸ skipped؛ API ۶۲، PostgreSQL ۲۷، Redis ۱۲، MQTT ۲۳، TimescaleDB ۱۵؛ Dataset/PIADE Gate ۷۹/۲۴ و Coverage ۸۸٫۸۰٪/۹۰٫۴۱٪؛ Mypy/Ruff pass.
- Clean OS #51261199812: ۴/۴ Runner Windows/Ubuntu × Python 3.11/3.12 موفق؛ Gitleaks #51261462332 روی docs HEAD `d1ec04d` موفق.

## الحاقیه پذیرش یکپارچهٔ مخزن و انتشار نسخه ۱٫۶ — ۲۳ دسامبر ۲۰۲۶

### شواهد تازهٔ CI و امنیت

- Python CI [#51334849827](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51334849827) روی SHA `798f6d2184510de7fc48f4bbb991a4493231415a29c52cc7db2fc06092f6ff67`: **۷/۷ Job موفق** شامل Python 3.11/3.12، API/OIDC، PostgreSQL، Redis، TimescaleDB و MQTT.
- Clean OS [#51334849782](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51334849782) روی همان SHA: **۴/۴ Runner موفق** در Windows/Ubuntu × Python 3.11/3.12.
- Gitleaks [#51335631801](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51335631801) روی HEAD مستندات قبلی موفق است.
- SBOM/Supply-chain [#51334813120](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51334813120) روی SHA کد `ee5104374ffb24c9cf81bde06e25aa78507a8000cc56116f7fa54d4663aee906` موفق است؛ commit بعدی تست/مستندات بود و وابستگی Runtime جدیدی اضافه نشد.
- Build و Validate نسخه ۱٫۶ در Runهای #51295923520 و #51295923439 موفق‌اند.

### صحت بستهٔ ۱٫۶

۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX، ۱۹ جزوه و Deck مستقل شش‌اسلایدی و شش راهنمای حمله در Manifest ثبت شده‌اند. QA برای PDFها issue گزارش نکرده؛ RTL Word/PowerPoint برابر ۱۰۰٪ است و اسکن نشت پاسخ در بسته شرکت‌کنندگان PASS است.

SHA-256 سه ZIP:
- All-in-one: `b77420efe80bb3b3fe02b83e33514ee608cce6742c7ad7b9be15a35696cd2cf5`
- Mentor: `5d68cc511e51882714c560f4e139eb24fe8faa56006f8be25a6f3acc5381514b`
- Participant: `5dfa0864a0f6d6696717a2b27c74f05bd690d8677214fff7d02b7c77027a8f0e`

### موانع تحویل که هنوز بسته نشده‌اند

- **Branch Protection:** PASS برای protected=true، ۱۳/۱۳ Required Checks و enforcement=everyone؛ وضعیت تأیید بازبین برای ادغام Pull Request به‌صورت جداگانه در GH-28 پیگیری می‌شود.
- **REL-01 GitHub Release: BLOCKED تا اجرای مدیر/مالک.** فهرست Releases خالی و تگ `v1.6` ناموجود بود. ZIPها و فایل‌های انتشار در main commit شده‌اند، اما Release رسمی هنوز ایجاد نشده است. اسکریپت `scripts/publish_release_v1_6.ps1` پس از اعتبارسنجی Manifest/Hash/ZIP، Release را با GitHub CLI ایجاد می‌کند.
- **License/Attribution:** GPL-3 در ریشه موجود است، اما حقوق انتشار تمام داده‌ها، تصاویر، فونت‌ها و مستندات ثالث هنوز توسط مالک تأیید نشده است.
- **Release Rights Gate:** PR #19 یک Validator مستقل برای `RIGHTS_APPROVAL_FA_v1.6.json` اضافه می‌کند که status، صاحب حق، GitHub actor، هشت حوزه و شواهد هر حوزه را با SHA-256 آرشیو و سه منبع Checksum تطبیق می‌دهد. رکورد فعلی عمداً `pending` است. Workflow رسمی علاوه بر دو ورودی `confirm_release=yes` و `rights_approval=yes`، به Environment `v1.6-public-release` وابسته است؛ Required reviewer و Prevent self-review باید توسط مالک در Settings فعال شوند. انتشار تا آن زمان Fail-Closed باقی می‌ماند.
- **پذیرش میدانی/Production:** داده واقعی دارای مجوز، Ground Truth مستقل، Cross-Plant، Gateway/HIL، GPU/CUDA واقعی، IdP/MFA، Broker PKI/ACL، KMS/Vault/HSM، SIEM، Redis HA و DR همچنان به محیط و شواهد بیرونی وابسته‌اند.

تا بسته‌شدن این موانع، کل پروژه «کامل و نهایی» اعلام نمی‌شود.

## تأیید نهایی CI برای کد و بسته نسخه ۱٫۶ — ۲۳ دسامبر ۲۰۲۶

- SHA آزموده‌شده: `a1d1bce1275a679bb7770243ca6e168efd46a76f9289186cd3d7ff9221423590`.
- Python CI [#51368275748](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51368275748): ۷/۷ Job PASS.
- Clean OS [#51368275907](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51368275907): ۴/۴ Runner PASS.
- Gitleaks [#51368275703](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51368275703): PASS.
- Release Validator در Python 3.11/3.12 و PowerShell Parser در هر چهار Runner موفق شدند.

این مدرک، پذیرش نرم‌افزار و بسته committed را تأیید می‌کند؛ اما Branch Protection، Release رسمی، مجوز دارایی‌های ثالث، داده واقعی/برچسب مستقل، IdP/MFA، PKI Broker، KMS/Vault، SIEM، HA/DR و Gateway/HIL همچنان طبق موانع ثبت‌شده نیازمند اقدام/مدرک بیرونی‌اند.



## الحاقیه پذیرش شواهد تجربی و مقاله — ۲۶ دسامبر ۲۰۲۶

**شاخه پژوهشی:** `research/manuscript-finalized-2026-12-25`  
**SHA هنگام ثبت این الحاقیه:** `c47590b50fe1687b8ab7053df1105c2c0b2997ad3eb2e1ebab650ea2ffea6a27`  
**PR:** [#29 → main](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/29)

### آزمون‌های نرم‌افزار و امنیت

- Python CI روی Python 3.11 و 3.12: در هر نسخه **755 passed / 16 optional skips**؛ Coverage کلی **88.80%** و حداقل لازم 75%.
- Dataset Registry/Quality و PIADE focused gates: به‌ترتیب 79 و 24 تست موفق؛ Type Check، Security Analysis و Lint موفق.
- Ubuntu/Windows × Python 3.11/3.12: **4/4** Runner موفق.
- API/OIDC، PostgreSQL، TimescaleDB، Redis و MQTT Integration موفق.
- SBOM/CycloneDX، Dependency Review، Gitleaks و اعتبارسنجی ساختار/ارجاعات/دامنهٔ مقاله موفق.

### بازتولیدهای عمومی

- **HAI supervised five-fold LOCO:** run #52014422335 / artifact 17938980310؛ پنج Fold کامل و جداسازی برچسب Capture کنارگذاشته‌شده؛ خروجی‌ها با Artifact مرجع در تلورانس عددی تطبیق دارند.
- **HAI normal-only feature ablation:** run #52014422408؛ 95 ردیف روش/Capture، 380 process-metric، 72 calibration و 19 خلاصهٔ بین-Capture؛ خروجی‌ها با بستهٔ مقاله منطبق‌اند.
- **HAI chronological 80/20:** run #52014422446؛ 90 ردیف؛ Extra Trees global-temporal در آستانه 0.50، Point F1 = 0.4642، Event F1 = 0.3873 و eTaPR F1 = 0.6672.
- **HAI temporal-context LOCO:** run #52014422482؛ پنج Fold، 420 ردیف نتیجه، 84 خلاصه؛ متریک‌های اصلی مقاله بازتولید شدند.
- **HAI random-split diagnostic:** run #52014422361؛ 90 ردیف و 30 خلاصه؛ صرفاً آزمون interpolation درون-Capture است و معیار تعمیم اصلی نیست.
- **HAI scalar/multivariate five-capture benchmark:** run #52014422320؛ پنج Capture، 60 ردیف روش/Capture و 12 خلاصهٔ توصیفی؛ برچسب مقصد برای Fit/Prediction استفاده نشده است.
- **BATADAL:** run #52014422380؛ 8,761 ردیف منبع، 2,089 ردیف هدف، 43 کانال، 407 ساعت مثبت و هفت رخداد؛ PCA با بودجه FPR منبع 0.25%، Point F1 = 0.4346، Event F1 = 0.3182، eTaPR F1 = 0.6547 و FPR مقصد = 0.0107؛ هر هفت پنجره شناسایی شدند.

### موارد در حال اجرا در زمان این Snapshot

- PID-informed HAI five-fold LOCO: run #52014422502؛ دانلود/هش داده، Compile/Lint، اعتبار ویژگی فیزیکی، علیت و ایزوله‌سازی LOCO موفق؛ محاسبهٔ مدل هنوز در حال اجرا بود.
- PIADE all-pairs cross-device: run #52014422362، attempt 2؛ دانلود Dataset و MD5 رسمی، تست Downloader/Adapter و Compile موفق؛ اجرای 20 انتقال دستگاهی هنوز در حال اجرا بود.
- Job مربوط به synthetic robustness در attempt فعلی لغو شده بود و باید جداگانه تکرار شود. نتایج synthetic QA نباید به‌عنوان شواهد Dataset صنعتی گزارش شوند.

### مرزهای پذیرش

PIADE برچسب عملیاتی downtime/performance-loss دارد، نه Ground Truth حمله سایبری. پنج Capture HAI از یک HIL testbed هستند؛ BATADAL شبیه‌سازی است. هیچ‌کدام به‌تنهایی تعمیم به کارخانهٔ مستقل یا آمادگی Production را اثبات نمی‌کنند. Manuscript و بستهٔ Word/PDF از نظر ساخت و QA بصری کنترل شده‌اند، اما تأیید هم‌نویسندگی، ترتیب/نقش‌های CRediT، Affiliationها، ایمیل مکاتبه، Funding/Conflict و تأیید نسخهٔ نهایی باید توسط هر دو نویسنده انجام شود. ادغام PR به `main` همچنان به Review مستقل همکار دارای Write access نیاز دارد.
