<div dir="rtl" align="right">

> **وضعیت جاری — ۲۵ دسامبر ۲۰۲۶ | SHA آخرین کد/Workflow/تست پذیرفته‌شده برای PR #19: `66ec02d5ffe30dc057a32043d4c18d31f7ad05453e19506837b0a6aee25b7f82`**
> - PR #19 باز و Mergeable است؛ هنوز هیچ Review یا Approval مستقلی ثبت نشده است. نویسندهٔ PR نمی‌تواند خودش را Approve کند و Branch Protection دور زده نشده است.
> - هر هفت Workflow مربوط به همین SHA موفق‌اند: Python CI ۷/۷ Job، Clean OS چهار از چهار Runner، Dependency Review دو از دو Job، Gitleaks، SBOM/Supply-chain سیزده از سیزده Step، اعتبارسنجی بستهٔ فارسی یازده از یازده Step و Synthetic Benchmark دوازده از دوازده Step.
> - Branch `main` در API شاخه `protected=true` گزارش می‌شود؛ جزئیات کامل Rule از اتصال فعلی قابل‌خواندن نیست. ممیزی قبلی ثبت‌شده در راهنما ۱۳ Required Check و enforcement برابر everyone را نشان می‌دهد.
> - Unit suiteهای Python 3.11 و 3.12 هرکدام ۷۲۲ تست موفق و ۱۸ تست Skip اختیاری داشته‌اند؛ Integrationهای API/OIDC، Redis، PostgreSQL، TimescaleDB و MQTT نیز موفق‌اند.
> - بستهٔ v1.6: ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX و ۲۱ PPTX؛ ۶۰ پاراگراف کد LTR. QA گزارش می‌کند هر ۵۹ PDF بدون Issue، RTL پاراگراف/Run/جدول و PPTX برابر ۱٫۰، صفر تخلف فونت/Branding و بدون عکس شخصی.
> - SBOM CycloneDX 1.6 شامل ۷۱ مؤلفه و ۷۰ بسته ثالث است؛ یک یافتهٔ Pillow تحت VEX محدود و صفر یافتهٔ تأییدنشده وجود دارد. Pillow 13.0.0 هنوز upstream-unpatched است؛ VEX فقط مسیرهای بررسی‌شده را پوشش می‌دهد و در ۵ ژانویهٔ ۲۰۲۷ منقضی می‌شود.
> - Artifact QA: `17837292559`؛ SBOM: `17837931950`؛ Synthetic benchmark: `17838480105`. Release/Tag رسمی v1.6 وجود ندارد.
> - Repo Admin باید اطمینان حاصل کند Secret `V1_6_PROMOTION_TOKEN` با Fine-grained scope محدود به همین مخزن در دسترس است؛ این Secret فقط وقتی لازم می‌شود که Artifact تولیدشده با فایل‌های انتشار موجود در `main` تفاوت داشته باشد. Environment `v1.6-public-release` نیز به Required Reviewer مستقل، Prevent self-review و منع Admin Bypass نیاز دارد.
> - رکورد حقوق `RIGHTS_APPROVAL_FA_v1.6.json` عمداً `pending` است؛ هر هشت حوزه و Hash هر سه ZIP باید با مدرک واقعی توسط صاحب حق تأیید شوند. Dependabot alerts/security updates نیز باید در Settings توسط مالک تأیید شوند.
> - Dataset واقعی دارای مجوز، Ground Truth مستقل، اجرای واقعی دوره و پذیرش Office/چاپ، IdP/MFA، KMS/Vault/HSM، Broker PKI/ACL، HA/TLS، SIEM/WORM، DR، HIL و GPU/CUDA به شواهد بیرونی نیاز دارند و با CI به‌تنهایی بسته نمی‌شوند.

# گزارش پیشرفت پروژه

**به‌روزرسانی:** ۲۳ دسامبر ۲۰۲۶ — سخت‌سازی Transport احراز هویت Production و یکپارچه‌سازی Runbook  
**مسئول مجموعه:** حمید یارعلی

این سند تنها مرجع وضعیت تحویل است. «طراحی‌شده» به معنی «پیاده‌سازی‌شده» نیست و «پیاده‌سازی‌شده» نیز تا پیش از اجرای آزمون موفق، «آزمایش‌شده» محسوب نمی‌شود.

## وضعیت پژوهش HAI/BATADAL و آماده‌سازی مقاله — ۲۵ دسامبر ۲۰۲۶

این بخش وضعیت آزمایش‌های عمومی و قابل‌بازتولید را ثبت می‌کند. این نتایج با گزارش‌های امنیت/انتشار نرم‌افزار مخلوط نشده‌اند.

### بنچمارک‌های انجام‌شده

- **HAI 21.03 scalar/multi-capture:** اجرای پنج Capture از یک HIL testbed؛ نتایج در [run #51826653382](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51826653382) و Artifact #17865250380.
- **HAI normal-only multivariate ablation:** [run #51843837035](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51843837035)، Artifact #17871830509؛ پنج Capture، ۹۵ ردیف روش/Capture، ۳۸۰ ردیف فرایندی، ۷۲ رکورد کالیبراسیون و Manifest معتبر. بهترین Point-F1 برابر ۰٫۱۳۳۵ برای Mahalanobis با K=4 و کالیبراسیون اسمی ۰٫۵٪ است؛ Event-F1 فقط ۰٫۰۲۸۷ و eTaPR برابر ۰٫۰۶۰۰ است. PCA با K=4 در همان بودجه Event-F1=۰٫۰۴۱۲ و eTaPR=۰٫۰۹۲۳ دارد. این نتایج قوی یا آمادهٔ تولید نیستند.
- **HAI supervised leave-one-capture-out (fixed thresholds):** اجرای اصلاح‌شده [#51846644495](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51846644495)، Artifact #17873060660؛ پنج Fold، ۵۰ ردیف Capture/روش، ۲۰۰ ردیف فرایندی و ۷ فایل Manifest تأییدشده. ابعاد واقعی ویژگی‌ها P1=8، P2=8، P3=7، P4=8. بهترین نقطهٔ ثابت RF با آستانه ۰٫۷۵، Precision=۰٫۷۱۶۰ دارد اما Recall=۰٫۰۷۹۶ و Event-F1=۰٫۲۵۶۲ است؛ این مدل فقط حدود ۳۱٪ رخدادها را می‌یابد.
- **BATADAL normal-only five-budget benchmark:** اجرای نهایی با کنترل Always-Normal و Always-Attack در [run #51849763923](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51849763923)، Artifact #17872783137؛ ۱۷ ردیف روش/کنترل، ۱۱۹ رکورد زمان‌کشف، ۱۵ رکورد کالیبراسیون و ۷ فایل Manifest معتبر. PCA با بودجهٔ نرمال ۰٫۲۵٪، Precision=۰٫۸۶۷۶، Point-F1=۰٫۴۳۴۶، Event-F1=۰٫۳۱۸۲ و FPR=۰٫۰۱۰۷ دارد و هر ۷ رخداد منتشرشده را کشف می‌کند (۳۰ رخداد هشدار کاذب). Mahalanobis بالاترین امتیاز رسمی یادگرفته‌شده S=۰٫۸۶۲ دارد، اما FPR=۰٫۲۹۶۷ و ۱۷۶ رخداد هشدار کاذب تولید می‌کند.
- **ممیزی امتیاز رسمی BATADAL:** کنترل Always-Attack در ۲٬۰۸۹ ساعت آزمون، ۱٬۶۸۲ ساعت عادی را اشتباه مثبت می‌زند، FPR=1، Event-F1=۰٫۲۵ و eTaPR=0 دارد؛ بااین‌حال امتیاز رسمی آن S=۰٫۷۵ است. یک هشدار پیوسته ممکن است در تطبیق یک‌به‌یک فقط یک رخدادِ منطبق و صفر رخداد هشدار کاذب محسوب شود؛ بنابراین شمار رخداد هشدار کاذب به‌تنهایی کافی نیست و بار ساعت‌های مثبت کاذب/eTaPR نیز باید گزارش شود.
- **PIADE:** این دیتاست اختلال عملیاتی (downtime/performance loss) را برچسب می‌زند، نه حملهٔ سایبری؛ نتایج آن نباید در جدول حملات سایبری ادغام شوند.

### محدودیت‌های اعتبار بیرونی

- پنج Capture دادهٔ HAI متعلق به یک HIL testbed هستند، نه پنج کارخانهٔ مستقل. test1–test3 از نظر زمانی قبل از train1 قرار دارند و فقط test4/test5 بعد از آن هستند.
- BATADAL یک شبکهٔ آب شبیه‌سازی‌شدهٔ C-Town است. برچسب‌های نقطه‌ای از هفت پنجرهٔ رسمی حمله بازسازی و بعد از freeze شدن پیش‌بینی‌ها با نسخهٔ عمومی پین‌شده کنترل شده‌اند؛ فایل آزمون اصلی هنگام انتشار برچسب نقطه‌ای native نداشت.
- برای هیچ‌یک از این بنچمارک‌ها ادعای cross-plant generalization، استقرار میدانی یا Production-readiness مطرح نمی‌شود.
- میانگین/SD روی Captureها توصیفی است و فاصلهٔ اطمینان مستقل محسوب نمی‌شود.

### آزمایش تکمیلی در حال اجرا

- **Nested OOF normal-score calibration برای HAI supervised LOCO:** [Actions run #51854841728](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51854841728). روش، بودجه‌های inner-normal FPR معادل ۰٫۵٪، ۱٪ و ۲٪ را با چهار inner leave-one-training-capture-out در هر outer fold می‌سازد. برچسب‌های Normal برای فیلترکردن pool کالیبراسیون استفاده می‌شوند؛ برچسب‌های Attack در Inner Validation برای انتخاب threshold به‌کار نمی‌روند و برچسب Outer Test صرفاً برای scoring است. چون مدل‌های inner روی سه Capture و مدل نهایی روی چهار Capture fit می‌شوند، انتقال score-scale باید روی Outer Test سنجیده شود؛ FPR هدف تضمین‌شده نیست. اجرای اصلی هنوز در حال fit است و تا عبور Manifest هیچ نتیجهٔ جدیدی نهایی نیست.
- خروجی مورد انتظار: ۹۵ ردیف Capture/روش، ۳۸۰ ردیف فرایندی، ۱۸۰ رکورد کالیبراسیون و ۸ فایل Manifest.
- تست‌های synthetic جداسازی داده، Ruff، compile و provenance رسمی پیش از اجرای اصلی موفق شده‌اند.

### وضعیت مقاله و بستهٔ نتایج

- پیش‌نویس مقاله: [PR #29](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/29)، فایل‌های `docs/research/MANUSCRIPT_DRAFT.md`, `docs/research/MANUSCRIPT_EVIDENCE_AND_POSITIONING.md` و `docs/research/references.bib`.
- عنوان کاری: *Calibration Transfer and Event-Level Reliability in Industrial Telemetry Anomaly Detection: A Reproducible Evaluation Across HAI and BATADAL*.
- CI اعتبارسنجی مقاله و کتابنامه: [run #51856282762](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51856282762) موفق؛ ساختار مقاله، حداقل ۱۲ ورودی BibTeX، DOIها، لینک‌های README و افشای محدودیت‌ها کنترل شدند.
- بستهٔ محلی نتایج: `iot-sensor-integrity-final-research-bundle-2026-12-25.zip`؛ شامل خروجی خام، گزارش‌ها، نمودارها و Manifestهای HAI/PIADE/BATADAL است. Artifact nested OOF در زمان ساخت این snapshot هنوز کامل نشده و عمداً در آن جعل نشده است.
- **وضعیت ادغام:** PRهای زنجیرهٔ پژوهش باز و از نظر شاخه mergeable هستند؛ اما هیچ Review تأییدشدهٔ مستقل برای PRهای #23–#27 و #29 ثبت نشده است. Branch protection یک تأییدکنندهٔ دارای Write access می‌خواهد؛ بدون آن ادغام در `main` ممکن نیست و نباید دور زده شود.

## وضعیت احراز هویت و اعتبارنامه‌ها — ۲۳ دسامبر ۲۰۲۶

- اجزای نرم‌افزاری Device HMAC، Replay Guard، Redis Rate Limiting، OIDC/JWT، Role/Scope، Device Key Reload، MQTT Bridge mTLS، Prometheus Bearer و Audit پیش از این در مخزن موجود و دارای تست بودند؛ این اجزا دوباره‌نویسی نشده‌اند.
- سخت‌سازی جدید در `src/iot_sensor_integrity/api/app.py`: در `IOT_ENV=production`، Redis با Scheme غیر از `rediss://` رد می‌شود و PostgreSQL باید از `postgresql+psycopg://` با `sslmode=verify-full` استفاده کند.
- تست‌های رگرسیون این سیاست در `tests/integration/test_ingestion_api.py` اضافه شده‌اند؛ شامل رد اتصال بدون TLS و پذیرش URL امن.
- نمونه‌های ناامن Production در راهنمای API و نمونه‌های URL پایگاه داده در راهنماهای PostgreSQL، Worker، TimescaleDB، Schema، Model Monitoring، Trust Archive و `.env.example` اصلاح شده‌اند.
- Runbook جدید `docs/AUTHENTICATION_PRODUCTION_READINESS_FA.md` مرز کنترل‌های Startup و اقدام‌های نیازمند زیرساخت را ثبت می‌کند. README، معماری، ماتریس Credential و گزارش ممیزی به آن ارجاع می‌دهند.
- **SHA کد تغییرکرده:** `ee5104374ffb24c9cf81bde06e25aa78507a8000cc56116f7fa54d4663aee906`. **SHA تست‌های افزوده‌شده:** `798f6d2184510de7fc48f4bbb991a4493231415a29c52cc7db2fc06092f6ff67`.
- Clean OS acceptance روی SHA تست‌ها: **۴ از ۴ Runner موفق** (Windows/Ubuntu × Python 3.11/3.12). Python CI run `51334849827` برای همان SHA هنگام ثبت این گزارش هنوز `pending` است؛ تا پایان موفق آن، تست‌های Python این تغییر Done اعلام نمی‌شوند.
- موارد خارج از مخزن و همچنان باز: TLS termination و گواهی API، provision و آزمون واقعی Redis HA/ACL/Failover، PostgreSQL/CA، IdP/MFA، Broker PKI/ACL، KMS/Vault/HSM، SIEM/WORM، ناوگان Worker و آزمون Gateway/بار Production. موفقیت CI جایگزین پذیرش این موارد نیست.

## وضعیت فازها

| فاز | شرح | وضعیت |
|---|---|---|
| ۱ | تحلیل نیازمندی‌ها | متن Word استخراج و ماتریس ردیابی رسمی بازنویسی شده؛ کنترل نهایی همه اسناد آموزشی ادامه دارد |
| ۲ | معماری آموزشی | نقشه ۱۹ ماژولی موجود است؛ ۱۹ جزوه سه‌صفحه‌ای آغازین با هدف، مفاهیم، راهنمای تدریس، آزمایش، آزمون و پاسخ‌نامه و یک ارائه ۲۰ صفحه‌ای ساخته شده؛ توسعه کد آزمایش و متن تدریس عمیق‌تر ادامه دارد |
| ۳ | مستندات پایه | معماری، امنیت، داده، ارزیابی و شش جزوه حمله نسخه اولیه دارند |
| ۴ | پژوهش دیتاست | پروفایل اولیه SWaT/WADI/BATADAL/HAI/TON_IoT/Edge-IIoTset/TEP ثبت شده |
| ۵ | شبیه‌ساز | پنج حسگر مصنوعی و شش تبدیل آفلاین پیاده‌سازی شده‌اند |
| ۶ | تشخیص | Robust Z-score، EWMA/CUSUM/IQR، ML/DL baselines، Robustness، Conformal، Online و Weighted Ensemble دارای CI هستند؛ کالیبراسیون Ensemble اکنون Max FPR/Min Recall دارد؛ ارزیابی عملی روی داده واقعی هنوز باز است |
| ۷ | پایگاه داده | SQLite/PostgreSQL، Alembic 0001–0004، Runtime least privilege، CAS State و Event Ledger، Backup/Restore و TimescaleDB Hypertable اختیاری در CI آزموده شده‌اند؛ Retention/WAL/PITR/DR Production باز است |
| ۸ | پروژه مرجع | CLI و داشبورد آفلاین، HMAC HTTP، OIDC/RBAC، MQTT 5 Bridge با mTLS سمت Bridge و QoS1، Prometheus Exporter با Bearer مستقل، Online Stream Consumer محدودظرفیت و retry-safe sequence/replay semantics پیاده‌سازی و CI-tested؛ Broker Production/PKI/ACL دستگاه‌ها، Gateway واقعی و TLS/شبکه عملیاتی باز است |
| ۹ | طراحی آزمایش | Point-Level و Event-Level، Delay و Split ضدنشت مستند شده‌اند |
| ۱۰ | PDF/DOCX/اسلاید | نسخه ۱٫۲ شامل کتابچه ۱۵ صفحه‌ای، ارائه ۱۶ اسلایدی، متن سخنرانی ۷ صفحه‌ای و ارائه ۲۰ اسلایدی ۱۹ ماژول تولید و QA شده؛ جزوه‌های مستقل ماژول/حمله نسخه ۱٫۰ هستند |
| ۱۱ | تضمین کیفیت | Commit کد `05b322bedecbfed726dab524eee397aec15d862e40042d1d6562f5e9ea629dab`: Python CI #51126502932 با 7/7 Job؛ Python 3.11/3.12 هرکدام 567 passed و 18 skipped؛ API 62، PostgreSQL 26، Redis 12، MQTT 23، TimescaleDB 15؛ Ruff، Clean OS چهار Runner و Gitleaks موفق |
| ۱۲ | انتشار GitHub | بسته v1.6 در main commit شده: ۵۹ PDF، ۳۸ DOCX، ۲۱ PPTX، Manifest/Checksum و دارایی‌های فنی؛ Workflow انتشار موفق است |
| ۱۳ | تحویل نهایی | تکمیل نشده |

## خروجی‌های ایجادشده

- [x] README فارسی و راست‌چین
- [x] راهنمای شروع سریع و CLI
- [x] ماتریس ردیابی الزامات اولیه و بارم‌بندی ۱۰۰+۴۰
- [x] نقشه آموزشی ۱۹ ماژولی
- [x] سند معماری و نمودار Mermaid
- [x] سند امنیت و احراز هویت HMAC-SHA256
- [x] مولد داده پنج نوع حسگر
- [x] شش شبیه‌ساز حمله آفلاین
- [x] ساخت دیتاست با Level/Seed و Metadata
- [x] اعتبارسنجی غیرمخرب داده
- [x] ویژگی‌های زمانی و جلوگیری از نشت Ground Truth
- [x] Baseline آماری و معیارهای Point/Event-Level
- [x] SQLite Schema، Store، Backup و مسیر ثبت داده
- [x] PostgreSQL Schema اولیه
- [x] پروفایل مقدماتی دیتاست‌ها و فایل Bib
- [x] چک‌لیست منتور
- [x] GitHub Actions برای Python 3.11 و 3.12 و Ruff
- [x] تولید ۱۹ جزوه مستقل اولیه با Instructor Notes، تمرین، آزمون و پاسخ‌نامه
- [x] تولید ارائه ۲۰ صفحه‌ای آموزشی برای ۱۹ ماژول
- [ ] تکمیل کد آزمایش، داده تمرینی، روبریک و اسلایدهای عمیق هر جلسه
- [ ] تکمیل ML/DL و مقایسه منصفانه مدل‌ها
- [x] Migration پایه، اتصال و تست PostgreSQL/TimescaleDB در CI (Alembic 0001/0002، PostgreSQL 16 و TimescaleDB Hypertable اختیاری)؛ Rollout/DBA و قابلیت‌های Production هنوز بازند.
- [x] API دریافت احرازشده و داشبورد Streamlit آفلاین پیاده‌سازی و smoke/integration-tested شده‌اند؛ اتصال زنده داشبورد، استقرار عملیاتی و پذیرش کاربر همچنان بازند.
- [x] تولید کتابچه منتور PDF/DOCX، شش جزوه حمله PDF/DOCX و ارائه PPTX/PDF نسخه ۱٫۰ با اصلاح RTL
- [x] کنترل ساختاری RTL در پاراگراف‌ها و جدول‌ها و بررسی تعداد صفحات/استخراج متن PDF
- [x] ثبت گزارش QA راست‌چین در `docs/RTL_QA_REPORT_FA.md`
- [ ] بازطراحی همه نمودارهای تصویری PDF/اسلاید با برچسب‌های فارسی و بازبینی بصری تک‌تک صفحات در اندازه چاپ
- [x] بازنویسی نمودار توالی احراز هویت در منبع Mermaid با مشارکت‌کننده‌ها و برچسب‌های فارسی
- [x] تولید PDF/DOCX برای ۱۹ جزوه ماژول و ارائه ۲۰ صفحه‌ای ماژول‌ها
- [ ] تکمیل اسلایدهای عمیق، داده تمرینی و کد آزمایش اختصاصی هر جلسه
- [x] استخراج متن فایل Word پروپوزال و بازنویسی ماتریس الزامات با ارجاع به بخش‌های منبع
- [ ] کنترل نهایی انطباق تمام ۱۹ ماژول، جزوه‌ها و ارائه‌ها با ماتریس استخراج‌شده
- [ ] اجرای آزمایش‌های کامل و تولید نتایج کمی واقعی
- [ ] گزارش نهایی QA و تحویل

توضیح وضعیت چک‌لیست: علامت `[x]` در دو مورد پایگاه داده و API به معنی وجود پیاده‌سازی پایه و شواهد CI است، نه پذیرش عملیاتی Production. موارد بازِ مرتبط در ماتریس ۱۷۱ الزام و بخش Snapshot انتهای همین سند ثبت شده‌اند.

## وضعیت نسخه‌بندی خروجی‌های بصری

- نسخه ۰٫۱: پیش‌نویس اولیه؛ برای انتشار نهایی توصیه نمی‌شود.
- نسخه ۱٫۰: اصلاح RTL پاراگراف‌ها و جدول‌ها، بازتولید PDFها و کنترل ساختاری؛ فایل‌های باینری در بسته تحویل گفتگو ارائه شده‌اند و نسخه‌های منبع/گزارش QA در مخزن ثبت شده‌اند.
- نمودارهای دارای برچسب انگلیسی و تطبیق رسمی با Word پروپوزال هنوز نیازمند تکمیل هستند.

## وضعیت آزمون

GitHub Actions:
- Workflow: Python CI
- ماتریس: Python 3.11 و Python 3.12
- مراحل: Checkout با فرمت SHA-256، نصب بسته، pytest و Ruff
- آخرین Run بررسی‌شده: 50602962412
- وضعیت: موفق (هر دو ماتریس و تمام مراحل سبز)

## وضعیت منبع رسمی پروپوزال

فایل Word رسمی در ریشه مخزن به‌صورت مستقیم از GitHub بازیابی و متن آن استخراج شد. محتوای سند شامل بخش‌های معرفی/رویکرد کلی، سناریوی ایده، چارچوب طراحی و ارزیابی، جامعه مخاطبان، خروجی‌های مورد انتظار و جداول بارم‌بندی است. ماتریس `docs/competition_requirements_analysis.md` بر همین مبنا بازنویسی شده است. شماره صفحه درج نشده، زیرا از استخراج متنی نمی‌توان صفحه‌بندی Word را با اطمینان تعیین کرد. کنترل نهایی تمام محصولات آموزشی نسبت به این ماتریس همچنان باز است.

## قواعد وضعیت

- **Done:** فایل/قابلیت ساخته و آزمون مشخص آن موفق شده است.
- **Partial:** بخشی از قابلیت موجود است یا مستندات طراحی شده‌اند.
- **Blocked:** به منبع، دسترسی، وابستگی یا تصمیم بیرونی نیاز دارد.
- **Planned:** هنوز پیاده‌سازی نشده است.

</div>


## ثبت بسته خروجی نسخه ۱٫۰ در ۱۴۰۵/۰۹/۲۹

موجودی بسته تولیدشده و کنترل‌شده:
- ۲۸ فایل PDF با مجموع ۱۲۶ صفحه
- ۲۶ فایل DOCX قابل ویرایش
- ۲ فایل PPTX قابل ویرایش
- ۲ تصویر پیش‌نمایش
- ۲ فایل Markdown داخل آرشیو
- آرشیو ZIP شامل ۶۰ عضو؛ آزمون CRC بدون خطا

SHA-256 آرشیو:
`60a04d132933b98e3d170dc1f0df116b3dd36234b00c5786cb0d1b9f72835954`

**وضعیت مهم انتشار:** تولید محلی، کنترل ساختاری و بسته‌بندی نسخه ۱٫۰ انجام شده است؛ اما فایل‌های باینری PDF/DOCX/PPTX هنوز در شاخه `main` قابل مشاهده نیستند و این گزارش آن‌ها را بارگذاری‌شده تلقی نمی‌کند. فهرست و مشخصات آرشیو در [فهرست خروجی‌ها](docs/deliverables/DELIVERABLES_V1.0_FA.md) ثبت شده است. این مورد تا commit شدن واقعی فایل‌های باینری باز می‌ماند.

## وضعیت آخرین CI بررسی‌شده

- Run: [50602962412](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50602962412)
- نتیجه کلی: `success`
- Python 3.11: `success`
- Python 3.12: `success`
- مراحل pytest و Ruff در هر دو ماتریس موفق بوده‌اند.


## ثبت تطبیق با فایل Word پروپوزال — ۱۴۰۵/۰۹/۲۹

- متن فایل Word ریشه مخزن استخراج شد؛ ۷۹ پاراگراف محتوایی شناسایی شد.
- تفکیک ۱۰۰ امتیاز پایه و ۴۰ امتیاز تشویقی به‌صورت صریح در ماتریس ثبت شد.
- الزامات اجباری گزارش، ارائه، مرور ادبیات، تحلیل پوشش و طراحی محیط آزمایش از پیاده‌سازی اختیاری تفکیک شدند.
- بررسی کد نشان می‌دهد شبیه‌ساز، شش حمله آفلاین، Baseline آماری، ML/DL اختیاری، داشبورد Streamlit آفلاین، HTTP API با HMAC، SQLite و PostgresStore پایه موجودند؛ Benchmark علمی، MQTT، ورود انسانی، TimescaleDB و استقرار Production هنوز باز هستند.
- تولید Metadata سناریو شامل نوع حمله/حسگر/زمان است؛ این موضوع نباید با تشخیص مستقل این فیلدها توسط مدل اشتباه شود.


## کنترل محتوایی پس از استخراج پروپوزال

چک‌لیست منتور اکنون امتیاز پایه و تشویقی را جدا می‌کند تا پیاده‌سازی عملی به‌اشتباه به‌عنوان الزام امتیاز پایه آموزش داده نشود. نمودار منبع جریان احراز هویت نیز با برچسب‌های فارسی بازنویسی شده است؛ نام الگوریتم، API و شناسه‌های فنی به شکل لاتین باقی می‌مانند.


## ثبت بسته حرفه‌ای نسخه ۱٫۲ — ۱۴۰۵/۰۹/۲۹

**خروجی‌های جدید و کنترل‌شده:**
- کتابچه منتور PDF/DOCX نسخه ۱٫۲، ۱۵ صفحه.
- ارائه اصلی منتور PDF/PPTX نسخه ۱٫۲، ۱۶ اسلاید عریض ۱۶:۹.
- متن کامل سخنرانی PDF/DOCX نسخه ۱٫۲، ۷ صفحه، هم‌ردیف با ۱۶ اسلاید و زمان پیشنهادی ۱۷ تا ۱۹ دقیقه.
- ارائه آموزشی ۱۹ ماژولی PDF/PPTX نسخه ۱٫۲، ۲۰ اسلاید.
- بسته کل: ۲۹ PDF، ۲۷ DOCX، دو PPTX، چهار PNG و سه MD؛ ۶۵ عضو و ۱۳۸ صفحه PDF.

**کنترل RTL:** ۲۷ فایل DOCX دارای ۱٬۳۸۸ پاراگراف RTL از مجموع ۱٬۳۸۸ پاراگراف محتوایی و ۶۹ جدول RTL از مجموع ۶۹ جدول‌اند. هر دو ارائه نیز از نظر جهت پاراگراف فارسی بررسی شده‌اند. تمام ۲۹ PDF باز و از نظر صفحه خالی، نویسه جایگزین و بیرون‌زدگی بلوک متن کنترل شده‌اند. ZIP از آزمون CRC عبور کرده است.

**Manifest بسته:** حجم ZIP برابر ۷٬۲۴۵٬۹۵۸ بایت و SHA-256 برابر 06be407b25b0001198b1d929d16543c4ddef93ea567e1940cc606c5c8e596f50 است.

**وضعیت GitHub:** فایل‌های متنی شامل فهرست، متن سخنرانی Markdown، گزارش QA و Manifest در شاخه main ثبت می‌شوند. باینری PDF/DOCX/PPTX هنوز در شاخه main تأیید نشده‌اند؛ ابزار GitHub متصل در این نشست عملیات بارگذاری باینری/Release Asset ارائه نمی‌کند و این آیتم همچنان باز است.

**کارهای باز نسخه نهایی:** توسعه عمیق جزوه‌های ۱۹ ماژول با اسکریپت تدریس و کد آزمایش اختصاصی؛ اجرای آزمایش‌های جامع و گزارش نتایج واقعی؛ تکمیل تشخیص نوع حمله/حسگر/زمان؛ PostgreSQL عملیاتی، Migration، API و داشبورد؛ و انتقال باینری‌ها به GitHub.


## مسیر انتقال باینری‌ها به مخزن

در این نشست، API اتصال GitHub امکان بارگذاری مستقیم باینری یا Release Asset را ارائه نکرد. برای جلوگیری از ادعای نادرست، PDF/DOCX/PPTX نسخه ۱٫۲ هنوز بارگذاری‌شده تلقی نمی‌شوند. اسکریپت و راهنمای انتقال در docs/deliverables/UPLOAD_TO_GITHUB_v1.2.ps1 و docs/deliverables/BINARY_UPLOAD_GUIDE_FA_v1.2.md ثبت شده‌اند. اجرای اسکریپت روی رایانه دارای GitHub CLI و دسترسی Push، ۲۹ PDF، ۲۷ DOCX، دو PPTX و ZIP کامل را در docs/releases/v1.2/ استخراج، commit و push می‌کند.


---

## به‌روزرسانی اجرایی ۲۰ دسامبر ۲۰۲۶ — نسخه ۱٫۴

### مستندات و فایل‌های تولیدشده
- پرامپت مادر ۱۷۱ الزام/۴۳ فصل به ماتریس پوشش تبدیل شده است؛ وضعیت هر بخش باید با شاهد فایل/آزمون تعیین شود.
- کتابچهٔ منتور، کتاب جامع ۱۹ فصل، آزمایشگاه، راهنمای کد، دیتاست، پژوهش، پایگاه داده، ارزیابی تجربی، گزارش نهایی، ارائه و رفع اشکال ایجاد شده‌اند.
- برای هر ۱۹ ماژول جزوهٔ مستقل، یادداشت مدرس و ارائهٔ شش‌اسلایدی تولید شده است.
- شش راهنمای تخصصی حمله، ۱۰ پروژهٔ کوچک، قالب‌های score sheet، dataset/model/experiment card و matrix پوشش حملات در بسته قرار دارند.
- خروجی محلی کنترل‌شده: ۵۹ PDF، ۳۸ DOCX، ۲۱ PPTX و ۳۸۶ صفحه PDF؛ کنترل QA ساختاری بدون issue گزارش شده است. این خروجی‌ها تا commit موفق Workflow در GitHub بارگذاری‌شده محسوب نمی‌شوند.

### اصلاح سازندهٔ انتشار
- کپی source_assets به قبل از ساخت Manifest و SHA256SUMS منتقل شده تا تمام PNG/SVG/JPGها نیز در checksum باشند.
- Workflow انتشار با Git object format از نوع SHA-256 تعریف شده است.
- پذیرش انتشار: تعداد دقیق PDF/DOCX/PPTX، ۱۹ ارائهٔ شش‌اسلایدی، نبود عبارت‌های branding ناخواسته در اسلایدها، کامل بودن Manifest، checksum و ZIP CRC.

### موارد باز
- اجرای مستقل خروجی‌های DL و benchmark چنددیتاستی.
- تکمیل Alembic Migration، TimescaleDB/Hypertable، backup/restore عملیاتی و benchmark پایگاه داده.
- اتصال event correlation و تشخیص نوع حمله/حسگر/زمان بر پایهٔ prediction مدل، نه صرفاً metadata شبیه‌ساز.
- MQTT امن، OIDC/JWT انسانی و RBAC، XAI، uncertainty calibration، model registry/monitoring، drift پیشرفته و اتصال زنده داشبورد.
- تکمیل کد، داده، آزمون و پاسخ‌نامهٔ اجرایی مجزا برای تمام پروژه‌های کوچک.
- آزمون پذیرش مستقل روی Windows و Ubuntu و ممیزی نهایی License/SBOM/Security.

**قاعدهٔ وضعیت:** فایل تولیدشده، قابلیت نرم‌افزاری یا نتیجهٔ مدل فقط در صورت حضور artifact و شاهد آزمون مشخص، Completed اعلام می‌شود.


### افزوده‌های اجرایی کد نسخه ۱٫۴
- advanced_detectors.py: EWMA، CUSUM دوطرفه، IQR با reference data، Stuck-at و fusion رأی.
- trust_score.py: شاخص heuristic شفاف برای authenticity/freshness/signal quality/physical consistency/history؛ hard veto در شکست احراز اصالت.
- deep_learning.py: MLP، CNN1D، LSTM، GRU و Sequence Autoencoder؛ early stopping و training فقط با Train/Validation.
- آزمون محلی PyTorch CPU: ۲۴ تست موفق؛ این تست‌ها صحت API/معماری/رفتار پایه را نشان می‌دهند و benchmark عملکرد واقعی نیستند.
- محدودیت‌های باز: calibration، class weighting، XAI/uncertainty، event pipeline integration، benchmark چنددیتاستی و performance profiling.


### تکمیل ارزیابی رخداد
- event_metrics.py از تطبیق ساده «وجود یک هشدار در بازه» به ساخت alarm episode و one-to-one interval matching توسعه یافته است.
- معیارهای Event Precision/Recall/F1، Missed Events، False Alarm Events، Delay و False Alarms per Hour اضافه شده‌اند.
- Attack-Type Accuracy و Sensor-ID Accuracy فقط با آرایه‌های خروجی مستقل مدل قابل محاسبه‌اند؛ برچسب Ground Truth جای prediction را نمی‌گیرد.
- آزمون‌های tolerance، ادغام Episode، هشدار کاذب و تطبیق یک‌به‌یک اضافه شده‌اند.


### طبقه‌بندی چندکلاسه و آزمایش گروه‌محور
- مولد Dataset v0.2 برای هر Seed یک scenario_id مستقل ثبت می‌کند؛ تخصیص حسگر و slot زمانی حملات تصادفی و قابل‌بازتولید است.
- Feature extraction در صورت وجود scenario_id، rolling state را بین سناریوها reset می‌کند.
- RandomForest چندکلاسه برای Normal و شش نوع حمله اضافه شده است؛ encoder فقط روی Train fit می‌شود.
- GroupShuffleSplit، Train/Validation/Test را بر مبنای scenario_id جدا می‌کند؛ overlap گروه‌ها ممنوع است.
- اسکریپت آزمایش ۱۰ Seed مستقل، Macro-F1، confusion matrix و Event-Level metrics را تولید می‌کند. نتایج فقط برای داده مصنوعی‌اند.
- Workflow اختیاری ML باید آزمایش را اجرا کند و JSON/CSV نتایج مصنوعی را پس از موفقیت commit نماید.


### آزمایش و ویژگی‌سازی نسخه ۰٫۳
- ویژگی‌های causal past-window، median/MAD/robust-z، second difference، sequence gap، receive/event lag، duplicate source و peer residual هم‌زمان اضافه شده‌اند.
- post-processing حداقل طول run به‌صورت مستقل و فقط روی Validation انتخاب می‌شود.
- آزمایش جدید در فایل‌های v0.3 ثبت می‌شود؛ گزارش v0.2 حذف یا بازنویسی نمی‌شود تا امکان مقایسه/ممیزی باقی بماند.


### نسخهٔ آزمایش v0.4 — زمان دریافت و Replay
- ترتیب پنجره‌های زمانی به received_at تغییر یافت؛ event_time قدیمی داخل پیام به‌عنوان ویژگی/شاهد حفظ می‌شود.
- ویژگی‌های sequence_non_increasing، source_record_duplicate (فقط تکرارهای پس از اولین دریافت)، received_event_lag و device_timestamp_age اضافه شدند.
- Event-Level delay بر اساس زمان دریافت محاسبه می‌شود؛ زمان مبدأ دستگاه در device_event_time حفظ می‌شود.
- نتیجهٔ v0.3 و نسخه‌های قبل حذف نمی‌شوند؛ خروجی v0.4 در JSON/CSV مستقل commit می‌شود.


### اصلاح بنیادی Replay و خط زمانی دریافت
- sample_index پایدار به هر نمونهٔ حسگر افزوده شد؛ انتخاب پنجرهٔ حمله و بلوک اصلی Replay مستقل از مرتب‌سازی timestamp است.
- داده در خروجی attack transformation با received_at مرتب می‌شود؛ event_time/sequence_number/source_record_id قدیمی در payload بازپخش‌شده حفظ می‌گردند.
- ویژگی‌سازی و تشخیص sequence rollback بر مبنای ترتیب دریافت انجام می‌شود.
- event_metrics در صورت وجود received_at آن را به‌عنوان event clock پیش‌فرض برمی‌گزیند؛ زمان دستگاه جداگانه در event_matches ذخیره می‌شود.
- تست‌های اختصاصی ترتیب Replay، حملهٔ متوالی بعد از Replay، duplicate source و Detection Delay بر مبنای receive time افزوده شده‌اند.


### تکمیل کنترل نشت و ارزیابی مجدد v0.4
- sample_index صرفاً برای ترتیب ثابت سناریو/حمله استفاده می‌شود و وارد Feature Matrix مدل نمی‌شود.
- Workflow اختیاری ML اکنون تست‌های Replay receive-order و event clock را هم اجرا می‌کند.
- خروجی v0.4 باید با Event-Level evaluator مبتنی بر received_at بازتولید و سپس commit شود.

- نرخ هشدار کاذب با واحد صریح sensor-hour گزارش می‌شود؛ فیلدهای legacy برای سازگاری حفظ شده‌اند.
- warningهای ساخت Timedelta در simulator و evaluator به API صریح unit="s" منتقل شده‌اند.


### داشبورد آفلاین
- `dashboard/app.py` برای نمایش داده CSV/مصنوعی و اجرای detectorهای Robust Z-score، EWMA، CUSUM، IQR و Stuck-at افزوده شد.
- وابستگی Streamlit در extra اختیاری `dashboard` قرار گرفت.
- Workflow smoke test فایل را compile و Ruff را اجرا می‌کند؛ آزمون UI تعاملی مرورگر هنوز انجام نشده است.

- خطای گزارش دستگاه/درگاه در اسکریپت v0.4 اصلاح شد: event_time در دادهٔ گزارش overwrite نمی‌شود؛ evaluator ساعت received_at را مستقل انتخاب می‌کند و زمان قدیمی دستگاه را نگه می‌دارد.


## بازطراحی انتشار فارسی v1.5 — ۲۰ دسامبر ۲۰۲۶

- منبع مستقل v1.5 و Workflow ساخت/انتشار در commit `0adb9b7` ثبت شدند.
- CI Python در ۳٫۱۱ و ۳٫۱۲ موفق شد.
- نخستین Build اسناد تا QA اجرا شد، اما در اسکن PPTX به‌دلیل مقداردهی دیرهنگام `persian_re` متوقف شد؛ هیچ باینری از آن اجرا commit نشد.
- اصلاح QA: تعریف regex قبل از اسکن PPTX و اعلام nonlocal برای شمارنده‌های Run در تابع بررسی Word.
- ارقام فارسی نسخهٔ ۱٫۴ در چند عنوان/پاورقی تولیدی به ۱٫۵ اصلاح شدند.
- استاندارد کیفیت و یادداشت انتشار v1.5 اضافه شدند.
- انتشار باینری فقط پس از عبور دوباره از QA و مشاهده commit خودکار فایل‌ها در main تأیید می‌شود.


### اصلاح QA جدول‌های جلد نسخه ۱٫۵
- اجرای دوم تا کنترل ساختار Word/PPTX و PDF رسید؛ نسبت جدول‌های RTL برابر ۹۰٫۴٪ گزارش شد.
- ریشه‌یابی نشان داد جدول رنگی جلد اسناد از تابع مستقل `cover()` ساخته شده و از کنترل عمومی جدول عبور نمی‌کند.
- `set_table_direction()` به همان جدول اضافه شد تا تمام جدول‌های محتوا و جلد در QA با `w:bidiVisual=1` کنترل شوند.
- آستانهٔ ۹۸٪ کاهش داده نمی‌شود؛ خروجی باینری تا موفقیت اجرای مجدد منتشر نشده است.


### اصلاح جهت نوشتار و تراز مستقل در PowerPoint — نسخه ۱٫۵
- QA نشان داد ۸۸٫۷۱٪ پاراگراف‌های فارسی PPTX صفت rtl=1 داشتند.
- علت این بود که تابع کمکی، متن چپ‌چین را LTR علامت می‌زد؛ در حالی‌که تراز چپ و جهت نوشتار دو ویژگی مستقل‌اند.
- اکنون جهت بر اساس وجود نویسه فارسی تعیین می‌شود و تراز دیداری (چپ/وسط/راست) مستقل باقی می‌ماند؛ متن لاتین خالص LTR است.
- آستانه ۹۵٪ QA حفظ می‌شود و انتشار هنوز انجام نشده است.


### اصلاح دو Run فارسی با فونت لاتین در اسلاید لایه‌های اعتماد — v1.5
- QA اجرای چهارم: دو Run فارسی از اسلاید اصلی به‌اشتباه فونت DejaVu Sans داشتند؛ هر دو متعلق به توضیح لایه‌های «هویت دستگاه» و «صحت فیزیکی» بودند.
- override فونت لاتین از متن مشترک این کارت‌ها حذف شد تا Noto Sans Arabic برای فارسی اعمال شود؛ متن‌های انگلیسی Hash/HMAC و Timestamp/Nonce نیز به‌دلیل لاتین بودن همچنان قابل رندر می‌مانند.
- آستانهٔ font QA حفظ شده است؛ انتشار هنوز انجام نشده است.


## ممیزی نهایی تطبیق ادعاهای قابلیت — v1.5
- متن وضعیت در کتابچه، ارائه اصلی، متن سخنرانی و راهنمای کد بازنگری شد تا با کد مخزن یکسان باشد.
- فهرست Baselineهای آماری شامل Robust Z-score، Rate of Change، EWMA، CUSUM، IQR و Stuck-at است.
- ماژول‌های اختیاری scikit-learn شامل Isolation Forest، Random Forest و Attack-type classifier هستند.
- ماژول اختیاری PyTorch شامل MLP، CNN1D، LSTM، GRU و Autoencoder است؛ وجود ماژول و CPU validation به‌معنای Benchmark جامع یا عملکرد صنعتی نیست.
- داشبورد آفلاین Streamlit برای CSV/داده نمونه موجود است؛ API امن، MQTT زنده و اتصال تجهیزات تکمیل نشده‌اند.
- SQLite اجرایی است؛ PostgreSQL/TimescaleDB صرفاً در سطح Schema قرار دارد.
- عنوان commit خودکار انتشار نیز از «۱٫۴» به «۱٫۵» اصلاح شد تا متادیتای Git با مسیر و محتوای نسخه هم‌خوان باشد.


## انتشار نهایی نسخهٔ فارسی ۱٫۵ — ۲۰ دسامبر ۲۰۲۶

- Workflow نهایی #50642497247 با نتیجه `success` خاتمه یافت.
- فایل‌های خروجی در commit `7d907f7df25c1e9247459be63bc5e9a952cfae5632af5155f7de1ca4723de46f` روی شاخه `main` push شدند.
- مسیر انتشار: `docs/releases/v1.5/files/`؛ شامل ۵۹ PDF، ۳۸ DOCX، ۲۱ PPTX، بسته ZIP، Manifest، SHA-256، منابع تصویری و QA previews.
- مجموع صفحات PDF: ۷۴۱؛ ۱۹ ارائه مستقل ماژولی × ۶ اسلاید؛ ۶ راهنمای حمله.
- RTL پاراگراف‌های Word: ۱۰۰٪؛ RTL Runهای فارسی Word: ۱۰۰٪؛ جدول‌های RTL: ۳۹۶/۳۹۶؛ پاراگراف‌های فارسی PPTX با RTL: ۱٬۳۴۶/۱٬۳۴۶.
- خطای فونت فارسی در PPTX: صفر؛ عکس شخصی/پرتره: صفر؛ منبع تصویر PNG/SVG: ۲۶؛ پیش‌نمایش QA: ۴۶.
- هر ۷۴۱ صفحه PDF رندر شده و فایل‌های PDF بدون issue ثبت‌شده‌اند؛ ZIP CRC موفق است.
- SHA-256 بسته: `6968aa4effb911de3a122cf63edcceafe66e21e6d2f02fffad54ca38cec26b06`.
- متن کتابچه، ارائه، سخنرانی و راهنمای کد با قابلیت‌های واقعی کد همسان شده است. داشبورد Streamlit آفلاین، REST API دستگاه با HMAC، SQLite و PostgresStore پایه موجودند؛ MQTT، OIDC انسانی، Migration و اجزای عملیاتی Production هنوز باز هستند.
- نتیجه آزمایش مصنوعی v0.4 همچنان baseline ضعیف است؛ Macro-F1 خام حدود ۰٫۵۱۸ و Event-F1 خام حدود ۰٫۵۶۰. در مستندات ادعای عملکرد صنعتی یا benchmark جامع مطرح نشده است.
- فهرست فارسی و لینک مستقیم همه خروجی‌ها: `docs/releases/v1.5/INDEX_FA.md`.


## برنامه نسخه ۱٫۶ — امنیت درخواست و بازبینی انتشار

**شاخه توسعه:** `feat/auth-hardening-docs-v1.6`

| مورد | وضعیت در شاخه | شواهد / محدودیت |
|---|---|---|
| سخت‌سازی سیاست Timestamp/Nonce | Implemented | TTL باید کل پنجره ±Clock Skew را پوشش دهد |
| محدودسازی Replay Guard حافظه‌ای | Implemented | ظرفیت محدود؛ برای تک‌پردازه و آموزش |
| Redis Replay Guard | Implemented | آداپتور SET NX EX؛ Fake Redis tests و Integration Test با Redis 7، دو Client مستقل — CI موفق |
| مستند کدبه‌کد احراز هویت | Implemented | `docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md` |
| جداسازی Device Auth از User Auth | Documented | JWT/OIDC و ورود کاربر هنوز پیاده‌سازی نشده‌اند |
| مسیر تولید نسخه ۱٫۶ | Draft | `docs/releases/v1.6/source/` و Workflow؛ انتشار فایل‌های باینری پس از اجرای CI/Workflow |
| اصلاح خروجی بصری | Draft | فونت Noto Naskh Arabic، حذف page break اجباری، کنترل صفحه خالی در بدنه |
| حذف تصویر شخصی | Verified for v1.5 package | گزارش QA نسخه ۱٫۵ مقدار `personal_photo_files=[]` دارد؛ هیچ پرتره‌ای در پیش‌نمایش‌های بازبینی‌شده مشاهده نشد |

در اجرای GitHub Actions شماره `50660058256`، Jobهای Python 3.11، Python 3.12 و Redis Integration همگی موفق شدند. Workflow اعتبارسنجی انتشار نسخه ۱٫۶ شماره `50660058255` نیز با موفقیت کامل شد؛ ۴۲۹ صفحه PDF رندر و بدون Issue ثبت‌شده گزارش شدند. تست Redis اکنون علاوه بر دو درخواست ترتیبی، ۱۶ تلاش هم‌زمان از دو Client مستقل را برای یک Nonce می‌آزماید. Failover/ACL/TLS/persistence و آزمون بار Production، ورود انسانی OIDC، API عملیاتی، PostgreSQL عملیاتی و بازبینی چشمی تک‌تک صفحات در اندازه چاپ همچنان باز هستند.


---

## نتیجه اعتبارسنجی v1.6 — ۲۰ دسامبر ۲۰۲۶

**شاخه:** `feat/auth-hardening-docs-v1.6`  
**Pull Request:** [#1 — harden device authentication and prepare Persian release v1.6](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/1)

### نتایج آزمون و ساخت
- Python CI شماره `50660058256`: هر سه Job (Python 3.11، Python 3.12 و Redis Integration) موفق.
- تست Redis 7: دو Client مستقل؛ یک Nonce مشترک؛ ۱۶ Claim هم‌زمان؛ انتظار دقیقاً یک Claim موفق.
- Workflow اعتبارسنجی اسناد شماره `50660058255`: موفق.
- خروجی ساخت: ۵۹ PDF، ۴۲۹ صفحه رندرشده، ۳۸ DOCX و ۲۱ PPTX.
- راست‌چین بودن پاراگراف‌های DOCX: ۳۶۳۸/۳۶۳۸ (۱۰۰٪).
- راست‌چین بودن Runهای فارسی DOCX: ۳۷۸۵/۳۷۸۵ (۱۰۰٪).
- راست‌چین بودن جدول‌های DOCX: ۳۹۷/۳۹۷ (۱۰۰٪).
- راست‌چین بودن پاراگراف‌های فارسی PPTX: ۱۰۰٪؛ تخلف فونت و Branding: صفر.
- فایل/اسلاید دارای عکس شخصی: صفر؛ ۲۶ دارایی تصویری فنی/نموداری؛ ۳۵ Contact Sheet کنترل QA.
- کتابچه منتور و متن سخنرانی به‌ترتیب ۲۷ و ۱۱ صفحه‌اند؛ صفحه خالی انتهایی متن سخنرانی رفع شده است.
- نام فونت فارسی خروجی: `Noto Naskh Arabic`.

### وضعیت انتشار باینری
بسته کامل در اجرای اعتبارسنجی ساخته و QA شده و Artifact پیش‌نمایش/گزارش در GitHub Actions موجود است. Workflow انتشار نهایی، پس از ادغام PR به `main` و اجرای موفق، فایل‌های باینری را در `docs/releases/v1.6/files/` commit و push می‌کند. تا پیش از آن، باینری‌های v1.6 را نباید در `main` منتشرشده تلقی کرد.

### موارد باز فنی
- TLS termination، Rate Limiting توزیع‌شده، KMS/Vault/HSM، چرخش و ابطال کلید و آماده‌سازی Production برای API.
- اتصال Production به KMS/Vault/HSM و Runbook چرخش/ابطال کلید.
- User Authentication مبتنی بر OIDC/JWT و RBAC انسانی.
- TimescaleDB/Hypertable، Alembic Migration، backup/restore عملیاتی و benchmark/load برای PostgreSQL.
- Failover، ACL/TLS، persistence و observability برای Redis.
- Benchmark چنددیتاستی و ablation معتبر برای مقایسه ML/DL.
- بازبینی نهایی متن علمی و رندر Word/PowerPoint روی Microsoft Office ویندوز.


---

## فاز اجرایی بعد از ادغام v1.6 — Streaming Drift Monitor

**شاخه:** feat/streaming-drift-monitor

- [x] اضافه شدن PageHinkleyDriftDetector برای پایش جریانی تغییر پایدار سطح سیگنال.
- [x] اضافه شدن MultiSensorDriftMonitor با baseline مستقل برای هر حسگر.
- [x] کالیبراسیون robust با Median/MAD و fallback مقاوم برای مقیاس.
- [x] ثابت ماندن baseline در زمان Stream؛ بازکالیبراسیون فقط با فراخوانی صریح fit.
- [x] مدیریت داده مفقود None/NaN و نگهداری شمارنده مشاهده/نمونه معتبر.
- [x] راهنمای فارسی پارامترها، مرز علمی و روش اجرا در docs/DRIFT_MONITORING_FA.md.
- [x] تست‌های مثبت/منفی، stable stream، missing data، reset، immutable baseline و multi-sensor در tests/test_drift.py.
- [ ] اجرای CI روی Python 3.11/3.12 و تأیید نهایی پس از Push.
- [ ] کالیبراسیون آستانه روی داده Validation مجاز و Benchmark چندحسگری.
- [ ] گسترش به drift واریانس، هم‌بستگی و conditional/concept drift.

**مرز علمی:** نسخه فعلی یک detector برای persistent level/mean shift است؛ هشدار آن به معنی حمله نیست و baseline به‌صورت خودکار با stream جدید تطبیق داده نمی‌شود.


---

## فاز اتصال سرتاسری نرم‌افزار — End-to-End Acceptance

**شاخه:** feat/end-to-end-pipeline

- [x] اتصال Dataset Builder به Ingestion Validator.
- [x] اجرای baseline مستقل IQR برای هر حسگر با پنجره کالیبراسیون ۱۰۰ نمونه سالم.
- [x] محاسبه معیارهای Point-Level و Event-Level بدون استفاده از Ground Truth در تولید پیش‌بینی.
- [x] افزودن SQLiteStore.store_predictions برای ثبت Model Output در detection_results.
- [x] اعتبارسنجی طول آرایه، binary predictions، finite/non-negative scores و FK حسگر.
- [x] تست سرتاسری generator → detect → evaluate → DB در tests/integration/test_pipeline_end_to_end.py.
- [x] مستند فارسی اجرای مسیر در docs/END_TO_END_PIPELINE_FA.md.
- [ ] اجرای CI روی Python 3.11/3.12 و تأیید پس از Push.
- [x] REST API دستگاه با HMAC، محدودیت بدنه/Batch، Validation و اتصال پایه به Store پیاده‌سازی و تست شده است.
- [x] تست Integration HTTP→Redis 7→PostgreSQL 16 به CI اضافه شده است؛ نتیجه اجرای نهایی آخرین Commit باید کنترل شود.
- [ ] MQTT، OIDC/JWT و RBAC انسانی، TLS termination، KMS/Vault/HSM، Rate Limiting توزیع‌شده، Timescale، Migration و آزمون بار Production باز هستند.

**مرز علمی:** IQR فقط baseline پذیرش نرم‌افزار است. عددهای Point/Event در این تست نباید به‌عنوان benchmark مدل، کیفیت میدانی یا ادعای مسابقه نقل شوند.


---

## فاز برابری Backendهای پایگاه داده — PostgreSQL Prediction Persistence

**شاخه:** feat/postgres-prediction-store

- [x] افزودن PostgresStore.store_predictions برای ثبت Model Output در detection_results.
- [x] افزودن detection_count با فیلتر اختیاری sensor_id.
- [x] اعتبارسنجی آرایه دودویی، هم‌ترازی طول، score متناهی و نامنفی و وجود حسگر.
- [x] عدم کپی Ground Truth به predicted_attack_type یا attack_event_id.
- [x] تست PostgreSQL 16 برای ثبت Prediction، تطبیق شمارش و عدم نشت برچسب واقعی.
- [x] مستند فارسی Database Guide برای قرارداد مشترک SQLite/PostgreSQL.
- [ ] اجرای CI روی PostgreSQL 16 و Python 3.11/3.12 و تأیید merge.
- [ ] TimescaleDB، Migration، backup/restore عملیاتی و benchmark همچنان باز هستند.


---

## فاز API دریافت داده دستگاه با HMAC — ۲۰ دسامبر ۲۰۲۶

### پیاده‌سازی
- [x] اضافه شدن `src/iot_sensor_integrity/api/app.py` و factory با `create_app`.
- [x] مسیر `POST /api/v1/measurements` و `GET /healthz`.
- [x] احراز هویت روی بایت‌های خام درخواست، قبل از JSON parsing، با HMAC-SHA256.
- [x] کنترل Timestamp/Clock Skew، Key ID، Device ID و Claim اتمیک Nonce.
- [x] استفاده از RedisReplayGuard برای چند Worker؛ MemoryReplayGuard در حالت Production رد می‌شود.
- [x] در Production نبود `IOT_REDIS_URL` یا `IOT_POSTGRES_URL` باعث شکست Startup می‌شود؛ fallback ناامن به Memory/SQLite انجام نمی‌شود.
- [x] محدودیت Stream بدنه ۱ MB و حداکثر ۵۰۰۰ رکورد.
- [x] رد Label/Ground Truth و فیلدهای مدل از Payload دستگاه.
- [x] تولید `received_at` و `device_id` در سمت سرور؛ Device ID بدنه در صورت ارائه باید با Header برابر باشد.
- [x] اتصال Sensor ID به Device ID، sensor_type و unit ثبت‌شده در SQLite و PostgreSQL؛ تغییر مالکیت/Metadata رد می‌شود.
- [x] افزودن Extra اختیاری `api` و Job مستقل `api-integration` در GitHub Actions.
- [x] تست‌های API برای درخواست معتبر، Replay، tampering، Device ID spoofing، Ground Truth، Timestamp، JSON، Query String، Content-Type، Body limit و سیاست Production.
- [x] افزودن E2E Test برای مسیر FastAPI → Redis 7 → PostgreSQL 16.

### شواهد و وضعیت CI
- CI روی Python 3.11 و 3.12 به‌علاوه Jobهای Redis 7، PostgreSQL 16 و API اجرا می‌شود.
- اجرای پایه API در Workflow شماره `50664112544` و `50664218511` موفق بود؛ E2E واقعی Redis/PostgreSQL در Commit جدید به Job API اضافه شده است.
- Workflow شماره `50664764842` با پنج Job موفق تمام شد: Python 3.11، Python 3.12، Redis 7، PostgreSQL 16 و API Integration. Job API شامل ۱۱ تست (از جمله E2E واقعی FastAPI→Redis→PostgreSQL)، Job PostgreSQL شامل ۸ تست و Job Redis شامل آزمون Claim رقابتی است.

### نصب و اجرا
```bash
pip install -e ".[api,database,auth-distributed]"
uvicorn iot_sensor_integrity.api:create_app --factory --host 127.0.0.1 --port 8000
```

متغیرهای لازم Production: `IOT_ENV=production`، `IOT_DEVICE_KEYS_JSON`، `IOT_REDIS_URL` و `IOT_POSTGRES_URL`. راهنمای کامل در `docs/AUTHENTICATED_INGESTION_API_FA.md` آمده است.

### مرزهای باز
- TLS termination و certificate lifecycle.
- Rate Limiting توزیع‌شده و Gateway/WAF.
- KMS/Vault/HSM، چرخش و ابطال کلید، Secret Provider عملیاتی.
- MQTT/MQTTS، QoS و Device mutual TLS.
- OIDC/JWT، Session و RBAC کاربران انسانی.
- Redis Failover، ACL/TLS، persistence و observability.
- PostgreSQL migration/least privilege/backup/restore/load؛ TimescaleDB/Hypertable.
- آزمون Gateway سخت‌افزاری و پذیرش میدانی.

**مرز علمی/امنیتی:** HMAC اثبات می‌کند درخواست از دارنده کلید آمده و بدنه در مسیر تغییر نکرده است؛ درست‌بودن فیزیکی مقدار سنسور را تضمین نمی‌کند. داده با امضای معتبر همچنان نیازمند Validation زمانی/فیزیکی و Detectorهای مستقل است.


### شواهد قطعی CI برای API — Workflow 50664764842
- پنج Job سبز: Python 3.11، Python 3.12، Redis 7، PostgreSQL 16 و API Integration.
- API/E2E: ۱۱ تست موفق؛ پاسخ اول ۲۰۱ و درخواست دوم با همان Nonce پاسخ ۴۰۱؛ فقط یک Measurement ذخیره شد.
- PostgreSQL: ۸ تست موفق شامل transaction rollback، ownership و immutable sensor metadata.
- Redis: تست واقعی Claim رقابتی چند Worker موفق.
- Ruff در Jobهای مربوطه سبز است.
- Link: https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50664764842


---

## فاز نخست Explainable AI — Permutation Feature Importance

**شاخه:** feat/permutation-explainability

- [x] افزودن explainability/permutation.py با API مستقل از نوع مدل.
- [x] محاسبه score baseline و افت امتیاز ناشی از permutation برای هر ویژگی.
- [x] گزارش mean، standard deviation و empirical quantiles بین تکرارها.
- [x] پشتیبانی از permutation سراسری و درون گروه (برای مثال sensor_id).
- [x] کنترل هم‌ترازی داده، نام تکراری ویژگی، خروجی predictor و امتیاز غیرمتناهی.
- [x] تست feature informative در برابر noise، grouped permutation، deterministic seed و عدم تغییر ورودی.
- [x] راهنمای فارسی پروتکل Holdout و محدودیت‌های علمی در docs/EXPLAINABILITY_FA.md.
- [ ] اجرای CI روی Python 3.11/3.12 و تأیید نهایی.
- [ ] SHAP/local explanation، counterfactual و benchmark وفاداری توضیح همچنان باز هستند.

**قید علمی:** permutation importance رابطه پیش‌بینی مدل با ویژگی را نشان می‌دهد، نه علیت یا توضیح محلی هر نمونه؛ ویژگی‌های هم‌بسته ممکن است اهمیت هم را پنهان کنند.


---

## فاز نخست Uncertainty Estimation — Split Conformal Classification

**شاخه:** feat/split-conformal-uncertainty

- [x] افزودن SplitConformalThreshold و fit_split_conformal_classifier.
- [x] محاسبه nonconformity برابر 1 - p(class واقعی) و انتخاب finite-sample order statistic.
- [x] تولید prediction sets چندکلاسه با predict_conformal_sets.
- [x] گزارش empirical coverage، average set size، singleton rate و empty-set rate.
- [x] کنترل احتمال‌های متناهی/نرمال‌شده، برچسب کلاس، alpha و هم‌ترازی داده.
- [x] تست شبیه‌سازی exchangeable، alpha monotonicity، finite-sample fallback و خطاهای ورودی.
- [x] راهنمای فارسی فرض‌ها و مرزهای علمی.
- [ ] اجرای CI روی Python 3.11/3.12 و تأیید نهایی.
- [ ] regression/class-conditional conformal و evaluation تحت drift/shift همچنان باز هستند.

**قید علمی:** تضمین split conformal حاشیه‌ای و مشروط به exchangeability است؛ تحت distribution shift یا برای هر کلاس به‌صورت جداگانه ادعای پوشش تضمین‌شده وجود ندارد.


---

## وضعیت واقعی شاخه اصلی و انتشار — ۲۰ دسامبر ۲۰۲۶

**Branch:** `main`  
**آخرین Commit بررسی‌شده:** `f88363f76d82b331b78d47b47b95bf9f9451eb8c263e952943829eb1afa70999`  
**آخرین Python CI:** [50668026688](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50668026688) — موفق  
**انتشار v1.6:** [Build and publish](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50666795316) — موفق؛ فایل‌ها در مسیر `docs/releases/v1.6/files/` در main قرار دارند.

### موجودی باینری نسخه ۱٫۶
- PDF: ۵۹ فایل
- DOCX: ۳۸ فایل
- PPTX: ۲۱ فایل
- اقلام تکمیلی: Manifest/Checksum، فایل‌های راهنما، داده‌ها، تصاویر فنی، نمودارها و بسته ZIP.
- فونت فارسی خروجی Noto Naskh Arabic است؛ کنترل‌های RTL و حذف تصویر شخصی در Workflow انتشار اجرا شده‌اند.

### مسیر احراز هویت و ذخیره‌سازی
- HMAC-SHA256 روی Method/Path/Device/Key/Timestamp/Nonce/Body Digest.
- Redis Replay Guard با SET NX EX و آزمون رقابتی ۱۶ تلاش هم‌زمان.
- FastAPI: `POST /api/v1/measurements`؛ بررسی امضا روی بایت‌های خام قبل از JSON parsing.
- رد فیلدهای Ground Truth از payload دستگاه، محدودیت اندازه بدنه و تعداد رکورد، و اخذ Device ID از Header امضاشده.
- SQLite/PostgreSQL: Sensor ID به Device ID و نوع/واحد ثابت حسگر مقید است.
- PostgreSQL 16 و Redis 7 در Integration CI واقعی اجرا می‌شوند؛ E2E API→Redis→PostgreSQL نیز افزوده شده است.
- آخرین Python CI پنج Job روی Python 3.11/3.12، Redis، PostgreSQL و API را با موفقیت گذرانده است.

### اقلام باز پس از تکمیل فازهای بعدی
1. چرخه عمر حساب انسانی، Login/MFA، صدور و Refresh Token در IdP خارجی؛ اعتبارسنجی OIDC/JWT و RBAC خواندن رجیستری در مخزن پیاده‌سازی شده است.
2. MQTT امن، mutual TLS دستگاه و سیاست QoS.
3. TLS termination، Rate Limiting توزیع‌شده، KMS/Vault/HSM و Rotation/Revocation کلید.
4. Alembic baseline و آزمون PostgreSQL پیاده‌سازی شده‌اند؛ Migrationهای افزایشی آینده، Least Privilege عملیاتی، Backup/Restore/DR، TimescaleDB/Hypertable و Benchmark باقی‌اند.
5. Scheduler/Alert Routing پایش مدل، Artifact Signing/SBOM، کالیبراسیون و آزمون Robust روی داده مجاز واقعی.
6. پذیرش مستقل روی Windows/Linux و آزمون Gateway سخت‌افزاری.

**محدودیت ادعا:** سبز بودن CI به معنی آماده بودن سرویس برای اینترنت عمومی یا اثبات عملکرد صنعتی/میدانی نیست. `MemoryReplayGuard` فقط برای توسعه محلی است؛ در Production باید Redis، PostgreSQL، TLS و مدیریت Secret عملیاتی به‌درستی پیکربندی شوند.


---

## فاز سناریوهای محیطی و خرابی حسگر — ۲۰ دسامبر ۲۰۲۶

- [x] افزودن `EnvironmentalProfile` با offset دما و رطوبت محیط.
- [x] مقیاس بار فرایند، شدت نویز، تغییر رژیم عملیاتی و Operating Mode مجزا.
- [x] افزودن Sensor Faultهای dropout، stuck-at، bias و drift در پنجره زمانی.
- [x] حفظ Ground Truth: تغییرات محیطی و خرابی عملیاتی به‌تنهایی Attack Label تولید نمی‌کنند.
- [x] ثبت کامل پروفایل در Metadata دیتاست برای بازتولید Seed/Scenario.
- [x] اعتبارسنجی ورودی‌های نامعتبر و محدوده پنجره Fault.
- [x] تست‌های deterministic، offset، regime shift، noise، fault window و label separation.
- [ ] کالیبراسیون پارامترها روی داده مجاز از Plant واقعی و بررسی چندخرابی هم‌زمان.

**مرز علمی:** مولد همچنان شبیه‌ساز آموزشی و تقریبی است؛ این Profileها شواهد عملکرد صنعتی یا مدل فیزیکی کالیبره‌شده نیستند.

## فاز Model Artifact Registry — ۲۰ دسامبر ۲۰۲۶

- [x] افزودن `ModelArtifactRegistry` برای فایل‌های مدل با مسیر محتوایی مبتنی بر SHA-256.
- [x] ثبت Framework، Algorithm، Metrics، Parameters، Dataset Fingerprint و Tags.
- [x] immutable بودن `model_name@version` و جلوگیری از جایگزینی فایل یا Metadata متفاوت.
- [x] verify اندازه فایل، SHA-256 و containment مسیر؛ کنترل فایل یتیم/خراب قبل از ثبت.
- [x] نوشتن اتمیک `registry.json` و idempotency برای ثبت مجدد همان artifact.
- [x] رد شناسه نامعتبر، fingerprint نامعتبر و Metric غیرمتناهی/غیرعددی.
- [x] تست‌های امنیت مسیر، tamper، metadata immutability، checksum و schema.
- [ ] Multi-writer locking، امضای Artifact، SBOM/Provenance و storage راه‌دور.
- [ ] Promotion/rollback و اتصال رجیستری به سرویس inference/deployment.

**مرز اجرایی:** رجیستری فعلی محلی و single-writer است و فایل مدل را Deserialize یا Execute نمی‌کند. ثبت Artifact به‌معنی اثبات کیفیت یا اعتبار تجربی مدل نیست.



## فاز Model Monitoring — ۲۰ دسامبر ۲۰۲۶

- [x] افزودن `ModelMonitor` برای هر زوج `model_name@model_version`.
- [x] ساخت Reference Profile ثابت با Quantile Bins و محاسبه PSI برای هر Feature.
- [x] محاسبه Missing Rate، Anomaly/Positive Rate و p50/p95 inference latency برای هر Batch.
- [x] محاسبه Precision/Recall/F1 فقط در صورت ارائه Ground Truth مستقل و هم‌تراز.
- [x] اتصال اختیاری به ModelArtifactRegistry و Verify مجدد SHA-256 قبل از هر پنجره پایش.
- [x] تست Stable Window، Feature Shift، Constant Feature، Missingness، Latency، Label Alignment و Artifact Tamper.
- [x] ذخیره Window Report در SQLite و PostgreSQL با اعتبارسنجی Timestamp، metrics و JSON؛ جدول `model_monitoring_snapshots` و شمارش تاریخچه به تفکیک نسخه مدل.
- [x] تست SQLite و Integration Test واقعی PostgreSQL 16 برای درج، بازیابی PSI/Missing/Alerts و رد گزارش نامعتبر.
- [ ] Scheduler/Daemon، Alert Routing و اتصال Prometheus/OpenTelemetry.
- [ ] کالیبراسیون آستانه PSI/Missing/Latency بر مبنای Validation و SLO محیط واقعی.

**مرز علمی:** PSI به معنی حمله یا افت کیفیت مدل نیست؛ برای اثبات افت کیفیت، برچسب مستقل و ارزیابی خارج از نمونه لازم است. Thresholdهای پیش‌فرض آموزشی‌اند و استاندارد صنعتی نیستند.



## تکمیل تاریخچه پایش مدل در SQLite/PostgreSQL — ۲۰ دسامبر ۲۰۲۶

- [x] افزودن جدول `model_monitoring_snapshots` به Schemaهای SQLite و PostgreSQL.
- [x] افزودن اعتبارسنجی مشترک گزارش، Timestamp آگاه از منطقه زمانی، نرخ‌ها، latency و ساختار JSON.
- [x] افزودن `store_monitoring_report` و `monitoring_count` به هر دو Store با Query پارامتری و تراکنش.
- [x] تست SQLite برای ذخیره Snapshot و بازیابی JSON فیلدهای PSI، Missing Rate و Alerts.
- [x] Integration Test واقعی PostgreSQL 16 برای Snapshot پایش و رد گزارش نامعتبر.
- [x] کنترل اینکه فایل‌های SQL Schema در Wheel توزیع Python بسته‌بندی شوند.
- [ ] Retention/archival، partitioning، زمان‌بندی پایش، alert routing و داشبورد تاریخی باقی‌اند.

**شاهد CI:** اجرای [Python CI شماره 50673124655](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50673124655) با پنج Job موفق شد: Python 3.11، Python 3.12، Redis 7، PostgreSQL 16 و HTTP API. در Job PostgreSQL، آزمون Schema/Wheel، Integration Test و Ruff همگی موفق بودند.

**مرز فنی:** Snapshotهای پایش اکنون در DB ذخیره می‌شوند؛ این قابلیت به معنای وجود Scheduler دائمی، داشبورد Monitoring، Alert Routing یا observability production نیست.


## فاز Migration نسخه‌بندی‌شده DB — ۲۰ دسامبر ۲۰۲۶

- [x] افزودن Alembic به extra اختیاری `database`.
- [x] افزودن `alembic.ini` و محیط Migration قابل استفاده با connection تزریق‌شده در تست.
- [x] افزودن Revision پایه `0001_schema_baseline` برای SQLite و PostgreSQL.
- [x] اجرای idempotent با `CREATE TABLE/INDEX IF NOT EXISTS`؛ حفظ داده‌های دیتابیس موجود.
- [x] تست SQLite: اجرای upgrade دو بار، حضور جداول، ثبت Revision و حفظ جدول/داده قبلی.
- [x] تست PostgreSQL 16: اجرای upgrade دو بار در Schema ایزوله و بررسی model_monitoring_snapshots.
- [x] افزودن دستورهای راه‌اندازی به Database Guide و Python/CI workflow.
- [ ] Revisionهای افزایشی برای تغییرات آینده و سیاست migration data.
- [ ] downgrade کنترل‌شده فقط برای Revisionهای افزایشی؛ Baseline اولیه عمداً مخرب نیست.
- [ ] backup/restore، role security و rollout چندمرحله‌ای Production.

**مرز عملیاتی:** این Baseline، مسیر versioned upgrade را شروع می‌کند؛ جایگزین review و طراحی Migration اختصاصی برای تغییرات داده‌دار آینده نیست.


## تکمیل هم‌زمانی رجیستری مدل — ۲۰ دسامبر ۲۰۲۶

- [x] افزودن FileLock cross-platform به وابستگی‌های اصلی.
- [x] Lock مشترک روی فایل `.registry.lock` هنگام initialization و ثبت.
- [x] timeout قابل تنظیم قفل و خطای صریح هنگام انتظار بیش از حد.
- [x] جلوگیری از Lost Update در به‌روزرسانی اتمیک `registry.json`.
- [x] تست شش Process مستقل برای ثبت شش Artifact متفاوت در یک Registry؛ هر شش رکورد باید باقی بمانند و checksum آن‌ها تأیید شود.
- [ ] قفل توزیع‌شده چندمیزبانه، Object Storage تراکنشی و Artifact Signing/SBOM همچنان باز هستند.

**مرز فنی:** FileLock هم‌زمانی Thread/Process روی فایل‌سیستم محلی یک میزبان را serialize می‌کند؛ برای نوشتن توزیع‌شده در چند میزبان، این سازوکار به‌تنهایی کافی نیست.


---

## تکمیل ممیزی دسترسی انسانی و ثبت پایدار رویداد امنیتی — ۲۰ دسامبر ۲۰۲۶

این بخش وضعیت جاری `main` را ثبت می‌کند و موارد قدیمی‌تر همین فایل را در موضوع OIDC/RBAC و Audit اصلاح می‌کند.

- [x] افزودن `SecurityAuditEvent` تغییرناپذیر با شناسه درخواست، زمان آگاه از منطقه زمانی، نتیجه، دلیل، شناسه کاربر/ناشر تأییدشده، Role، Scope و تعداد مدل‌های بازگشتی.
- [x] استفاده مجدد از جدول موجود `system_logs`؛ بدون ساخت جدول تکراری یا Migration غیرضروری.
- [x] افزودن `record_security_event` به SQLiteStore و PostgresStore با Query پارامتری و ذخیره زمان UTC.
- [x] ثبت تصمیم‌های مجاز/ردشده/خطا در `GET /api/v1/admin/models`؛ شامل نبود Token، OIDC/Registry غیرفعال، Token نامعتبر، Role/Scope غیرمجاز، خطای Registry و موفقیت.
- [x] الزام Scope مستقل `models:read` علاوه بر Role allowlist.
- [x] عدم ذخیره JWT/Access Token/Refresh Token/Authorization Header/Secret و متن خام استثنا در پیام Audit.
- [x] Fail-Closed: در صورت نبود یا خرابی Audit Store، Endpoint پاسخ 503 می‌دهد و دسترسی را موفق اعلام نمی‌کند.
- [x] آزمون واحد ساختار Audit و SQLite؛ آزمون یکپارچه ذخیره در PostgreSQL 16؛ آزمون API برای Scope، Role، خطای Registry و خرابی Audit Store.
- [x] مستندسازی کنترل‌ها در OIDC/RBAC و ممیزی امنیتی.

**مرز فعلی:** Audit محلی و پایدار برای Endpoint خواندن Model Registry پیاده‌سازی شده است؛ این مورد را نباید به‌عنوان SIEM مرکزی، Audit سراسری همه Endpointها، WORM/tamper-evident storage یا alert routing معرفی کرد. TLS termination، rate limiting، KMS/Vault/HSM، چرخش/ابطال کلید دستگاه، مدیریت چرخه عمر حساب/توکن توسط IdP، MQTT/mTLS و آزمون Gateway واقعی هنوز بسته نشده‌اند.

**شاهد نهایی این فاز:** Python CI #50678044226 پنج از پنج Job را با موفقیت اجرا کرد؛ نسخه جاری نیز در Python CI #50681472165 شامل Python 3.11، Python 3.12، API، Redis و PostgreSQL سبز است.


---

## تکمیل پروژه مرجع و اقلام مستندات مستقل — ۲۰ دسامبر ۲۰۲۶

- [x] افزودن Detector مرجع detect_reference_zscore با Calibration مستقل و کنترل ورودی‌های خالی/غیرمتناهی.
- [x] افزودن فرمان CLI reference-project برای اجرای Generator → Calibration → Detection → Point/Event Evaluation → SQLite.
- [x] تولید CSV دیتاست، JSON Metadata، CSV پیش‌بینی، JSON گزارش، و فایل SQLite همراه SHA-256 دیتاست.
- [x] جلوگیری از ورود Label/Attack Type به ورودی Detector؛ Label فقط برای ارزیابی و ذخیره‌سازی استفاده می‌شود.
- [x] آزمون واحد و انتها‌به‌انتها برای مسیر پروژه مرجع؛ Python CI مربوط به Commit c2e55a5 موفق شد.
- [x] افزودن راهنمای نصب کامل، دفترچه ۱۴ آزمایش و راهنمای پروژه مرجع.
- [x] افزودن واژه‌نامه دوزبانه و بانک ۴۵ پرسش/پاسخ منتور.
- [x] افزودن معیار پذیرش نهایی و نگاشت مفاهیم نسخه ۱٫۶.
- [x] افزودن گزارش QA، تصمیم مجوز و فایل Citation CFF.
- [x] به‌روزرسانی README و Quickstart برای پیوند به خروجی‌های تازه.
- [x] تکمیل Workflow بازتولید PDF/DOCX/PPTX با Noto Sans Arabic؛ Build #50681240101 و Validate #50681240145 موفق شدند.
- [x] بررسی Preview Sheetها و ثبت Manifest/SHA-256؛ QA شامل ۵۹ PDF، ۴۶۹ صفحه، ۳۸ DOCX، ۲۱ PPTX، ۳۷ Preview Sheet، RTL برابر ۱۰۰٪ و صفر صفحه خالی است.
- [x] افزودن ده پروژه کوچک اجرایی در `examples/small_projects/` و آزمون یکپارچه همه آن‌ها؛ Python CI #50681472165 پنج از پنج Job را سبز کرد.
- [x] پذیرش خودکار روی Runnerهای تمیز Windows و Ubuntu با Python 3.11 و 3.12: چهار از چهار PASS (نصب در venv، pip check، CLI فارسی، تست‌های پروژه و Ruff).
- [ ] پذیرش دستی روی Desktop کاربر، آزمون HIL/Gateway واقعی و Benchmark میدانی همچنان باز است.

**مرز فنی پروژه مرجع:** این مسیر یک Baseline آماری تک‌متغیره روی داده مصنوعی است؛ Classifier نوع حمله، تشخیص قطعی حسگر/زمان متأثر یا اثبات عملکرد Plant واقعی نیست.  
**شاهد CI امنیت/هویت:** Python CI #50678044226 پنج Job Python 3.11، Python 3.12، API، Redis و PostgreSQL را با موفقیت اجرا کرده است.


---

## تکمیل بسته ده پروژه کوچک و تأیید نهایی انتشار — ۲۰ دسامبر ۲۰۲۶

- [x] افزودن ده پروژه کوچک قابل اجرا در `examples/small_projects/` با Runner مشترک.
- [x] پروژه ۰۱: اعتبارسنجی Schema و آزمون منفی واقعی برای فیلد اجباری.
- [x] پروژه ۰۲: نمایش آموزشی HMAC-SHA256، دستکاری بدنه و Nonce تکراری؛ کلید و Nonce Store نمونه صریحاً غیرProduction هستند.
- [x] پروژه ۰۳: Robust Z-score با پنجره Calibration مستقل.
- [x] پروژه ۰۴: تحلیل Replay با Source Record ID و تفکیک Event/Received Time.
- [x] پروژه ۰۵: تشخیص Freeze با ویژگی پنجره‌ای و هم‌ترازی پیش‌بینی به ترتیب دریافت.
- [x] پروژه ۰۶: CUSUM یک‌طرفه آموزشی برای Drift مثبت.
- [x] پروژه ۰۷: Peer Residual؛ Ground Truth فقط پس از Feature Extraction برای گزارش به خروجی متصل می‌شود.
- [x] پروژه ۰۸: Dataset Card، Seed و SHA-256.
- [x] پروژه ۰۹: ارزیابی Point/Event با پیش‌بینی مستقل.
- [x] پروژه ۱۰: ذخیره Measurement/Prediction در SQLite، ثبت Experiment معتبر و آزمون Backup/Restore شامل Experiment.
- [x] افزودن آزمون یکپارچه `tests/test_small_projects.py` برای اجرای هر ده پروژه و کنترل artifactها.
- [x] افزودن مستندات اجرای بسته و پیوند آن در README و کاتالوگ تولیدشده نسخه ۱٫۶.
- [x] عبور همه پنج Job Python CI روی Commit `0d77f438e140`: Python 3.11، Python 3.12، API، Redis و PostgreSQL.
- [x] انتشار دوباره خروجی‌های نسخه ۱٫۶ و ثبت Manifest/SHA-256 در Commit `83baab257a13`.
- [x] عبور QA نهایی انتشار: ۵۹ PDF، ۴۶۹ صفحه، ۳۸ DOCX، ۲۱ PPTX؛ RTL تمام شاخص‌ها ۱۰۰٪، فونت Noto Sans Arabic، صفر صفحه خالی، صفر پرتره و ۳۷ Preview Sheet.

**شاهدهای قطعی:** [Python CI #50681472165](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50681472165)، [Build #50681240101](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50681240101)، [Validate #50681240145](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50681240145).

**مرز فنی:** نمونه‌ها و Detector مرجع بر داده مصنوعی و Baselineهای آموزشی متکی‌اند. این موفقیت‌ها به معنای پذیرش مستقل سیستم‌عامل تمیز، عملکرد میدانی، HIL یا Production readiness نیستند.


## ثبت Audit سراسری مسیر دستگاه — ۲۰ دسامبر ۲۰۲۶

- [x] نتیجه تمام درخواست‌های `POST /api/v1/measurements` با Request ID مستقل ممیزی می‌شود.
- [x] Device ID در Audit تنها پس از HMAC و Replay Guard معتبر درج می‌شود؛ Header جعلیِ درخواست ردشده ثبت نمی‌شود.
- [x] Batch موفق و رویداد `security.ingestion` در یک تراکنش SQLite/PostgreSQL ثبت می‌شوند.
- [x] شکست درج Audit در مسیر موفق باعث Rollback Measurement و جلوگیری از پاسخ 201 می‌شود.
- [x] خطاهای 4xx/5xx به‌صورت رخدادهای رد/خطا ثبت می‌شوند؛ Body، Signature، Secret و Nonce وارد Audit نمی‌شوند.
- [x] پاسخ API شامل `X-Request-ID` و در موفقیت، فیلد `request_id` است.
- [x] تست‌های SQLite rollback، PostgreSQL atomic commit و API برای هویت تأییدشده/تأییدنشده اضافه شدند.

**موارد خارج از محدوده تکمیل‌شده:** SIEM مرکزی، WORM/tamper evidence، retention/archival، Alert Routing، Failover و آزمون بار در Production.


## خودکارسازی اسکن Secret و به‌روزرسانی GitHub Actions — ۲۰ دسامبر ۲۰۲۶

- [x] Workflow مستقل Gitleaks برای Push، Pull Request، اجرای دستی و اسکن دوره‌ای Git history.
- [x] Token حداقلی `contents: read`؛ Comment و Artifact جانبی Gitleaks غیرفعال برای جلوگیری از مجوز نوشتن غیرضروری.
- [x] Pin کردن Actionها به Commit SHA ثابت به‌جای Tag متغیر.
- [x] ارتقای checkout، setup-python و upload-artifact به نسخه‌های سازگار با Node 24.
- [x] اصلاح بررسی فونت Workflow اعتبارسنجی به Noto Sans Arabic.
- [x] Gitleaks full-history PASS: ۳۹۱ Commit و حدود ۹٫۶۱ MB اسکن؛ هیچ Secret دیگری یافت نشد. تنها fingerprint دقیق یک کلید ساختگی تاریخی در تست OIDC مستثنا شد؛ Rule و فایل به‌صورت عمومی exclude نشده‌اند.


## نتیجه نهایی پذیرش محیط تمیز و اسکن تاریخچه — ۲۰ دسامبر ۲۰۲۶

- [x] [Clean OS acceptance #50685899291](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50685899291): Ubuntu Python 3.11، Ubuntu Python 3.12، Windows Python 3.11 و Windows Python 3.12 — هر چهار Job موفق.
- [x] [Python CI #50685899229](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50685899229): پنج از پنج Job موفق؛ Python 3.11/3.12، API، Redis و PostgreSQL.
- [x] [Gitleaks #50685899140](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50685899140): اسکن کامل ۳۹۱ Commit و حدود ۹٫۶۱ MB؛ بدون Secret تازه پس از استثنای دقیق false positive آزمایشی.
- [x] CLI فارسی روی Windows با UTF-8 اجرا می‌شود؛ آزمون رگرسیون برای Windows و عدم تغییر رفتار Linux اضافه شد.
- [x] محیط مجازی مستقل در هر Runner مانع تداخل پکیج‌های میزبان (از جمله pipx) با وابستگی‌های پروژه می‌شود.

**مرز پذیرش:** این نتایج، Runnerهای تمیز GitHub-hosted را پوشش می‌دهند؛ اجرای دستی روی کامپیوتر کاربر، Gateway واقعی/HIL، شبکه و سرویس‌های Production یا benchmark میدانی را جایگزین نمی‌کنند.


## رفع آسیب‌پذیری وابستگی FileLock — ۲۰ دسامبر ۲۰۲۶

- [x] ممیزی واقعی وابستگی‌ها، نسخه `filelock 3.32.7` را دارای ۴۰ رکورد شناخته‌شده آسیب‌پذیری در یک بسته شناسایی کرد؛ جزئیات در Artifact اجرای supply-chain ثبت شدند.
- [x] حداقل نسخه مستقیم `filelock` در `pyproject.toml` به `4.7.0` ارتقا یافت؛ این نسخه پس از نسخه‌های اصلاحی CVEهای ثبت‌شده منتشر شده است.
- [x] بازاجرای Python CI، پذیرش Windows/Ubuntu و pip-audit پس از ارتقا؛ Python 3.11/3.12، API، Redis و PostgreSQL موفق شدند و ممیزی ۷۱ وابستگی ثالث صفر CVE شناخته‌شده ثبت کرد (Run #50721683781).
- [x] SBOM و گزارش QA با نتیجه ممیزی جدید به‌روزرسانی شدند؛ ۷۲ مؤلفه CycloneDX، ۷۱ وابستگی ثالث و صفر رکورد آسیب‌پذیری شناخته‌شده ثبت شد.

**مرز فنی:** استفاده پروژه از API پایه `FileLock` است و آزمون‌های Model Registry رقابت چندفرایندی را بررسی می‌کنند؛ با وجود این، وابستگی آسیب‌پذیر ارتقا داده شد و استثنای CVE ثبت/نادیده گرفته نشده است.


## تجمیع شواهد نهایی کد، سیستم‌عامل، امنیت و Benchmark — ۲۰ دسامبر ۲۰۲۶

**Commit آزموده‌شده:** `1da632ca872474d79d540b221f34c0c42754d7a9926e9d51639b0999b99e586e`

- [x] [Python CI #50690503816](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50690503816): Python 3.11/3.12، API، Redis و PostgreSQL — پنج از پنج Job موفق.
- [x] [Clean OS acceptance #50690503770](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50690503770): Windows و Ubuntu × Python 3.11/3.12 — چهار از چهار Runner موفق؛ نصب venv، `pip check`، CLI فارسی، Benchmark smoke، تست‌ها و Ruff.
- [x] [Gitleaks #50690503733](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50690503733): ۴۰۵ Commit و حدود ۹٫۶۵ MB تاریخچه؛ بدون Secret تازه.
- [x] [SBOM + pip-audit #50690503754](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50690503754): CycloneDX 1.6، ۷۲ Component، ممیزی ۷۱ dependency ثالث و صفر CVE شناخته‌شده؛ FileLock به 4.7.0 ارتقا یافت.
- [x] [Synthetic benchmark #50690503686](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50690503686): ۹ سناریو، ۵۴ اجرای Detector و ۱۸ aggregation؛ ضعف Baselineها در گزارش QA و راهنمای Benchmark ثبت شد.
- [x] CLI فارسی Windows، Device Audit، Rollback اتمیک Measurement/Audit و تست چندفرایندی Registry پس از ارتقای FileLock اجرا شدند.

**مرز باز:** Desktop شخصی کاربر، Gateway/HIL و داده فیزیکی واقعی به این Runnerها متصل نشده‌اند. IdP/MFA/Token lifecycle، MQTT/mTLS، TLS/KMS/Vault/HSM، SIEM/WORM، DR/Load و Cross-Domain واقعی همچنان خارج از پذیرش انجام‌شده‌اند.


---

## تثبیت وابستگی‌ها، انتشارهای قابل‌بازتولید و شواهد نهایی — ۲۱ دسامبر ۲۰۲۶

### چرخه Dependabot و زنجیره تأمین

- [x] تنظیم Dependabot هفتگی برای pip و GitHub Actions و مستندسازی سیاست بازبینی PR.
- [x] نخستین چرخه چهار PR تولید کرد؛ checkout به v7.0.1، setup-python به v7 و Redis تا محدوده کمتر از ۹ ارتقا یافتند.
- [x] Redis 8.2.1 در محیط SBOM واقعاً نصب شد؛ Redis/API integration، Python 3.11/3.12، پذیرش Windows/Ubuntu و pip-audit موفق بودند.
- [x] پیشنهاد افزایش سقف pandas به کمتر از ۴ بازگردانده شد؛ چون آزمون‌ها فقط pandas 2.3.3 را نصب کردند و سازگاری pandas 3.x هنوز اثبات نشده است.
- [x] هیچ PR وابستگی به‌صورت خودکار Merge نشد و پس از چرخه، PR باز باقی نماند.

### اصلاح انتشار موازی نسخه‌های قدیمی

- [x] Workflowهای انتشار v1.3، v1.4 و v1.5 دارای اجرای دستی و چرخه fetch/rebase/push با سه تلاش مجدد شدند.
- [x] انتشار v1.3 بازساخته شد: ۲۹ PDF، ۲۷ DOCX و ۲ PPTX؛ خروجی در Commit `490d0ac`.
- [x] انتشار v1.4 بازساخته شد: ۵۹ PDF، ۳۸ DOCX و ۲۱ PPTX؛ خروجی در Commit `e1d24d1`.
- [x] انتشار v1.5 بازساخته شد: ۵۹ PDF، ۳۸ DOCX و ۲۱ PPTX؛ خروجی در Commit `5f30390`.
- [x] هر سه انتشار در Runهای #50721395251، #50721395266 و #50721395249 موفق شدند؛ v1.4 و v1.5 پس از rebase روی main جاری Push شدند.
- [ ] ZIP نسخه‌های v1.4 و v1.5 به‌ترتیب ۷۲٫۳۱ و ۵۶٫۸۵ MB هستند؛ GitHub هشدار عبور از حد توصیه‌شده ۵۰ MB داد. مهاجرت به Git LFS یا تغییر نحوه توزیع، نیازمند تصمیم جداگانه است.

### شواهد آزمون روی Commit کد 31c12fb

- [x] Python CI #50721683933: پنج از پنج Job؛ Python 3.11/3.12، API، Redis و PostgreSQL.
- [x] Clean OS acceptance #50721683935: چهار از چهار Runner؛ Windows و Ubuntu روی Python 3.11/3.12.
- [x] Gitleaks #50721683965: اسکن کامل ۴۱۷ Commit و حدود ۹٫۶۸ MB؛ بدون Secret تازه.
- [x] SBOM + pip-audit #50721683781: ۷۲ مؤلفه، ۷۱ وابستگی ثالث، صفر آسیب‌پذیری شناخته‌شده؛ شامل Redis 8.2.1، pandas 2.3.3 و FileLock 4.7.0.
- [x] Benchmark #50721683736: ۵۴ اجرای Detector و ۱۸ تجمیع؛ محدودیت F1 پایین Baselineها همچنان برقرار است.
- [x] Dashboard smoke #50721683859 و Deep Learning CPU #50721683957 موفق شدند.
- [x] Workflowهای Python CI، OS، Gitleaks، SBOM و Benchmark پس از به‌روزرسانی اسناد نیز روی Commit مستنداتی #4ad8fb6 اجرا شدند؛ اجرای جدید Gitleaks موفق بود.

### مرزهای باز و تصمیم‌های مالک مخزن

- [ ] Branch protection و Required status checks هنوز فعال نیستند؛ API وضعیت main را با protected=false گزارش کرده است و اعمال آن به دسترسی مدیریتی GitHub نیاز دارد.
- [ ] فعال‌بودن Dependabot alerts و Dependabot security updates از تنظیمات مخزن تأیید نشده است.
- [ ] MQTT/mTLS، TLS termination و KMS/Vault/HSM، SIEM/WORM، چرخه عمر MFA/Token در IdP و پذیرش سخت‌افزاری Gateway/HIL به محیط و سرویس بیرونی نیاز دارند.
- [ ] داده واقعی دارای مجوز، ارزیابی Cross-Domain و Benchmark میدانی هنوز موجود نیست.
- [ ] Baselineهای Benchmark مصنوعی F1 ضعیفی دارند؛ threshold analysis مستقل، مدل process-aware و ارزیابی روی Dataset واقعیِ مجاز لازم است.
- [ ] Backup/Restore عملیاتی، Load/DR، Desktop acceptance و آزمون بار در محیط واقعی همچنان بازند.

**نتیجه:** چرخه CI، ممیزی وابستگی و انتشار باینری‌های v1.3 تا v1.6 شواهد قابل‌بازتولید دارند؛ این نتیجه معادل پذیرش میدانی یا Production readiness نیست.


---

## تثبیت Workflow نتایج آزمایش ML — ۲۱ دسامبر ۲۰۲۶

- [x] Workflow طبقه‌بندی Scikit-learn به مسیر fetch/rebase/push با سه تلاش مجدد مجهز شد تا هنگام حرکت هم‌زمان main از non-fast-forward جلوگیری کند.
- [x] اجرای واقعی [ML attack validation #50723187264](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50723187264) موفق بود: تست‌های Group Split، طبقه‌بندی نوع حمله، شبیه‌ساز و اجرای آزمایش Synthetic v0.4 سبز شدند.
- [x] در این اجرا خروجی آزمایش با فایل موجود یکسان بود و پیام «No experiment result changes to commit» ثبت شد؛ بنابراین Commit تولیدی جدیدی لازم نشد و مرحله rebase/push عملاً فعال نشد.
- [x] روی Commit a180e68، Python CI پنج‌ازپنج، پذیرش Windows/Ubuntu چهارازچهار، Benchmark، Gitleaks و SBOM همگی موفق شدند؛ Gitleaks تاریخچه ۴۲۳ Commit/۹٫۹۳ MB را بدون Secret کشف‌شده اسکن کرد.
- [x] ممیزی همان Commit ۷۲ مؤلفه SBOM، ۷۱ وابستگی ثالث و صفر آسیب‌پذیری شناخته‌شده ثبت کرد.

**مرز:** اجرای ML v0.4 همچنان روی داده مصنوعی است؛ بهبود Macro-F1 ضعیف Benchmark، داده واقعی دارای مجوز، ارزیابی Cross-Domain و HIL هنوز انجام نشده‌اند.


---

## تثبیت Pin ثابت Actionها و بازتولید انتشارهای نسخه ۱٫۳ تا ۱٫۵ — ۲۱ دسامبر ۲۰۲۶

- [x] اسکن تمام ۱۳ فایل Workflow، ۲۷ ارجاع به Action را شناسایی کرد؛ سه ارجاع setup-python در Workflowهای قدیمی هنوز Tag متغیر داشتند.
- [x] سه Workflow انتشار به SHA ثابت setup-python v7.1.0 با شناسه `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` تغییر کردند.
- [x] اسکن مجدد ۱۳ Workflow، ۲۷ ارجاع را همگی SHA-pinned یافت؛ صفر Action بدون Pin باقی ماند.
- [x] پس از این اصلاح، Python CI #50724047459 پنج از پنج Job، پذیرش Windows/Ubuntu #50724047472 چهار از چهار Runner، Benchmark #50724047512، Gitleaks #50724047392 و SBOM #50724047503 همگی موفق شدند.
- [x] Gitleaks تاریخچه کامل ۴۲۵ Commit/حدود ۹٫۹۳ MB را اسکن کرد؛ هیچ Secret تازه‌ای پیدا نشد.
- [x] ممیزی زنجیره تأمین ۷۲ مؤلفه SBOM، ۷۱ وابستگی ثالث و صفر آسیب‌پذیری شناخته‌شده ثبت کرد.
- [x] انتشار v1.3 در Run #50724047456 با ۲۹ PDF، ۲۷ DOCX و ۲ PPTX و Commit خروجی `8eccdd9` موفق شد.
- [x] انتشار v1.4 در Run #50724047492 با ۵۹ PDF، ۳۸ DOCX و ۲۱ PPTX و Commit خروجی `fa36070` موفق شد.
- [x] انتشار v1.5 در Run #50724047511 با ۵۹ PDF، ۳۸ DOCX و ۲۱ PPTX و Commit خروجی `956b944` موفق شد.

**مرز باقی‌مانده:** شاخه main همچنان protected=false است؛ Branch protection و Required status checks باید توسط مالک دارای دسترسی مدیریتی فعال شوند. ZIP نسخه‌های v1.4 و v1.5 از حد توصیه‌شده ۵۰ MB بزرگ‌ترند، هرچند GitHub آن‌ها را پذیرفته است.

---

## همگام‌سازی نهایی مستندات احراز هویت با کد — ۲۱ دسامبر ۲۰۲۶

- [x] راهنمای `docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md` با کد فعلی `security/auth.py` و `api/app.py` تطبیق داده شد؛ ورودی Secret از `IOT_DEVICE_KEYS_JSON` یا `IOT_DEVICE_KEYS_JSON_FILE`، رد تنظیم هم‌زمان دو منبع و حداقل طول Secret توضیح داده شد.
- [x] مسیر کاربر انسانی به‌صورت دقیق مستند شد: اعتبارسنجی JWT امضاشده با JWKS، `kid`، الگوریتم نامتقارن مجاز، `issuer`، `audience`، `exp` و `iat`، سپس الزام هم‌زمان Role مجاز و Scope `models:read`.
- [x] پاسخ‌های 401/403/503، محدودیت endpoint فقط‌خواندنی Model Registry، مرز مسئولیت Identity Provider و نبود Login/Password/MFA/Token issuance در این مخزن مشخص شد.
- [x] Audit مسیر دستگاه و انسانی مستند شد: هویت دستگاه تنها پس از HMAC/Nonce معتبر، ذخیره اتمیک Measurement و Audit، شناسه Request، و Fail-Closed در صورت خرابی Audit Store؛ عدم ثبت Secret/Token/Signature/Nonce/بدنه خام نیز تصریح شد.
- [x] نمودار `docs/diagrams/authentication_flow.mmd` برای نمایش دو مسیر مستقل دستگاه و کاربر انسانی، نقش JWKS/IdP، کنترل Role/Scope و ثبت Audit به‌روزرسانی شد.
- [x] README از قبل به راهنمای کدبه‌کد، API احرازشده، OIDC/RBAC و ممیزی امنیت پیوند داشت؛ بنابراین لینک تکراری اضافه نشد.
- [x] تغییرات در Commitهای `a0dcd536`، `8bace558` و `a15f9d8c` روی شاخه `main` ثبت شدند.
- [ ] اجرای CI روی آخرین Commit مستندات در زمان ثبت این یادداشت در حال اجراست؛ نتیجه فقط پس از تکمیل Workflow ثبت خواهد شد.

**محدوده حل‌نشده:** این تغییر مستنداتی، احراز هویت Production را به‌تنهایی فعال نمی‌کند. TLS termination، KMS/Vault/HSM، چرخش/ابطال کلید، Redis Failover و ACL/TLS/Persistence، Rate Limiting توزیع‌شده، SIEM/WORM، چرخه عمر Login/MFA/Token در IdP و پذیرش سخت‌افزاری Gateway همچنان به زیرساخت و تصمیم‌های استقرار نیاز دارند. Branch protection نیز هنوز غیرفعال است و ابزار اتصال فعلی مجوز تنظیم آن را ارائه نمی‌کند.

## نتیجه CI نهایی همگام‌سازی مستندات احراز هویت — ۲۱ دسامبر ۲۰۲۶

**Commit آزموده‌شده:** `25e7f314c0298ef04cdc7dac8ff24d95f6100a9d1d8d5dc7259eb9942a6da6f1`

- [x] Python CI #50738636524: موفق.
- [x] Clean OS acceptance #50738636563: موفق.
- [x] SBOM + vulnerability audit #50738636573: موفق.
- [x] Gitleaks full-history scan #50738636488: موفق.
- [x] Synthetic detector benchmark #50738636454: موفق.

**نتیجه:** هر پنج Workflow روی همان SHA مستنداتی موفق شدند؛ این نتیجه فقط صحت CI/اسناد و Benchmark مصنوعی را تأیید می‌کند و معادل پذیرش Production، داده میدانی یا سخت‌افزار واقعی نیست.

---

## تکمیل سخت‌سازی چرخه کلید دستگاه و ممیزی نهایی Branchها — ۲۱ دسامبر ۲۰۲۶

### پیاده‌سازی و آزمون چرخش/ابطال کلید

- [x] `DeviceKeyStore` برای تعویض Thread-safe و اتمیک Mapping کلیدها با `reload_from_environment()` توسعه یافت.
- [x] پیکربندی جدید پیش از جایگزینی Mapping فعال به‌طور کامل از منبع Environment یا فایل Secret خوانده و اعتبارسنجی می‌شود؛ در صورت خطا، کلیدهای قبلی حفظ می‌شوند.
- [x] تست چرخش دو `key_id`، حذف نسخه قدیمی و رد کلید ابطال‌شده اضافه شد: `test_device_key_store_rotates_and_revokes_keys_after_atomic_reload`.
- [x] تست Failure-safe برای Secret نامعتبر اضافه شد: `test_device_key_store_keeps_active_keys_when_rotation_source_is_invalid`.
- [x] راهنمای کدبه‌کد، سند امنیت، ممیزی امنیت v1.6، API guide، ماتریس پوشش ۱۷۱ الزام و README با قابلیت واقعی همگام شدند.
- [x] Runbook مستقل `docs/DEVICE_KEY_ROTATION_RUNBOOK_FA.md` ایجاد و از README لینک شد؛ مسیر مهاجرت مرحله‌ای، ابطال اضطراری، Refresh همه Workerها، انتشار اتمیک فایل و روش بازیابی را توضیح می‌دهد.
- [x] Commitهای اصلی این فاز: `5ff1dff8` (کد)، `621b5991` (تست‌ها)، `8066cc9b` (راهنمای کد)، `0f6b9501` (سند امنیت)، `5bdaca6c` (ممیزی امنیت)، `b879e4b3` (ماتریس)، `fad8e646` (Runbook) و `b7e2e5f6` (README).

### شواهد CI روی Commit کد و Runbook: `b7e2e5f6cfaa78d46e6e8a42b55a84bfb220429d94050402b3ded436f9989315`

- [x] Python CI #50741637854: هر پنج Job موفق؛ Unit Test و Ruff روی Python 3.11/3.12، Integration واقعی Redis، API و PostgreSQL.
- [x] Clean OS acceptance #50741637843: هر چهار Runner موفق؛ Windows/Ubuntu × Python 3.11/3.12، نصب محیط تمیز، CLI، API/core acceptance، Benchmark smoke و Ruff.
- [x] Gitleaks #50741637844: اسکن کامل تاریخچه موفق.
- [x] Software supply-chain/SBOM #50741637826: تولید SBOM، ممیزی وابستگی و اعتبارسنجی گزارش موفق.
- [x] Synthetic benchmark #50741637868: اجرای ۳ Seed × ۳ Level × ۶ Detector و اعتبارسنجی Metadata موفق.

### ممیزی Branchها و وضعیت GitHub

- [x] ۱۲ Branch غیر اصلی با `main` مقایسه شدند؛ هیچ‌کدام تغییر جدیدِ امن و قابل‌انتقالی را که در `main` غایب باشد نشان ندادند.
- [x] شاخه محیط‌سازی دارای فایل‌های کد/تست عیناً یکسان با `main` بود؛ گزارش‌ها و README آن شاخه قدیمی‌تر بودند.
- [x] شاخه Model Registry نسخه قدیمی‌تر کد و تست را داشت؛ نسخه کامل‌تر فعلی در `main` نگهداری می‌شود و Merge آن شاخه باعث عقب‌گرد می‌شد.
- [x] Branchهای Dependabot بررسی شدند؛ فایل‌های تغییر‌یافته نمونه‌برداری‌شده عیناً با `main` یکسان بودند.
- [x] در زمان ممیزی، PR و Issue باز در مخزن پیدا نشد.
- [ ] Branch protection برای `main` همچنان غیرفعال است؛ دسترسی مدیریتی لازم از اتصال فعلی قابل‌استفاده نیست.

### مرزهای باقی‌مانده

- [x] Endpoint مدیریتی `POST /api/v1/admin/device-keys/reload` با OIDC، Role و Scope اختصاصی و Audit intent/result افزوده شد؛ فقط پردازه دریافت‌کننده را تغییر می‌دهد.
- [ ] watcher خودکار و fan-out هماهنگ چند Worker/Host هنوز وجود ندارد؛ در استقرار چندپردازه باید Endpoint هر Worker جداگانه فراخوانی شود یا Restart چرخشی orchestrator اجرا گردد.
- [ ] KMS/Vault/HSM، TLS termination، Rate Limiting توزیع‌شده، Redis Failover/ACL/TLS/Persistence، SIEM/WORM و عملیات DR/Load هنوز وابسته به استقرار Production هستند.
- [ ] پذیرش دستی Desktop، HIL/Gateway واقعی، داده میدانی مجاز و ارزیابی Cross-Domain همچنان انجام نشده‌اند.
- [ ] کل پروژه آموزشی/پژوهشی طبق ماتریس ۱۷۱ الزام هنوز نهایی نیست؛ بخش‌های Partial/Blocked در ماتریس و سند پذیرش حفظ شده‌اند.

**نتیجه:** کد Reload کلید، دو تست مرتبط، مستندات و Runbook روی `main` ثبت شده‌اند و تمام پنج Workflow اصلی به‌علاوه چهار Runner سیستم‌عامل روی Commit آزموده‌شده موفق شدند. این شواهد، تکمیل موارد داخل این فاز را ثابت می‌کنند؛ به معنی Production readiness یا تکمیل همه ۱۷۱ الزام نیست.

---

## افزودن Endpoint مدیریتی OIDC برای Reload کلید دستگاه — ۲۱ دسامبر ۲۰۲۶

### پیاده‌سازی

- [x] مسیر `POST /api/v1/admin/device-keys/reload` در FastAPI اضافه شد.
- [x] اعتبارسنجی Bearer Access Token با OIDC/JWKS موجود انجام می‌شود؛ صدور Token همچنان در IdP خارجی است.
- [x] Roleهای مجاز از `IOT_OIDC_KEY_ROTATION_ROLES` خوانده می‌شوند؛ مقدار پیش‌فرض فقط `administrator` است.
- [x] Scope مستقل و دقیق `device-keys:rotate` اجباری است؛ `models:read` برای این عملیات کافی نیست.
- [x] رویداد intent پیش از اجرای Reload در `system_logs` نوشته می‌شود؛ شکست Audit مانع شروع عملیات است.
- [x] رویدادهای درخواست، موفقیت و شکست با `event_type=security.credential_management` ثبت می‌شوند؛ Token، Secret و مقدار کلید در پیام Audit قرار نمی‌گیرد.
- [x] در صورت نامعتبر بودن Secret جدید، Reload شکست می‌خورد و Mapping فعال قبلی حفظ می‌شود.
- [x] پاسخ موفق `scope=this_api_process` را اعلام می‌کند؛ این Endpoint فقط پردازه دریافت‌کننده را تغییر می‌دهد و به سایر Workerها/Hostها fan-out نمی‌کند.
- [x] ده تست API مدیریت کلید اکنون شاخه‌های Bearer غایب، Token نامعتبر، OIDC غیرفعال، Role/Scope ناکافی، Role سفارشی، Reload موفق، پیکربندی نامعتبر، خرابی Audit پیش از عملیات و شکست Audit نهایی پس از Reload را پوشش می‌دهند.
- [x] فایل نمونه محیط، Runbook، راهنمای کدبه‌کد، OIDC/RBAC، API guide، Security guide، README، ماتریس پوشش و سند پذیرش با Endpoint جدید همگام شدند.

### Commitهای این فاز

- `2602bc9d` — توسعه مدل Audit برای مدیریت Credential.
- `faa72d54` — دو تست مدل Audit مدیریت Credential.
- `53990904` — پیاده‌سازی Endpoint امن و OIDC-protected.
- `cc0ade3f` — پنج تست یکپارچه Endpoint مدیریت کلید.
- `3c20e995` — مستندسازی متغیر Role مجاز.
- `87da48f4` — Runbook به‌روزشده.
- `82059ff2` — Walkthrough کدبه‌کد به‌روزشده.
- `0aebdb48` — راهنمای OIDC/RBAC به‌روزشده.
- `4bf93547` — راهنمای API به‌روزشده.
- `0e39b8a3` — راهنمای امنیت به‌روزشده.
- `7f18fba9` — README به‌روزشده.
- `45bc6471` — ماتریس ۱۷۱ الزام به‌روزشده.
- `ff2e3f3f` — معیار پذیرش به‌روزشده.
- `d7b859e3` — ممیزی امنیت احراز هویت به‌روزشده.

### محدودیت و وضعیت تست

- [x] Endpoint به‌صورت per-process پیاده‌سازی شده؛ مسیر fan-out چند Worker/Host، watcher، هماهنگی orchestrator و KMS/Vault/HSM همچنان خارج از محدوده کد است.
- [x] CI روی Commit کد `5f6d2f7c` موفق شد؛ پس از افزودن چهار تست منفی OIDC و آزمون PostgreSQL مدیریت کلید، دور نهایی CI روی `37bf9b6c` نیز کامل و موفق شد.
- [ ] تست End-to-End با Identity Provider واقعی و چند Worker واقعی هنوز انجام نشده؛ تست‌های فعلی از Fake OIDC verifier برای API و CI استفاده می‌کنند.

**قید امنیتی:** یک پاسخ موفق از Load Balancer، همه Workerها را Reload نمی‌کند. اپراتور باید هر پردازه را از مسیر مدیریتی داخلی هدف بگیرد یا Restart چرخشی اجرا کند. این Endpoint را بدون TLS و محدودیت شبکه مدیریتی در معرض اینترنت عمومی قرار ندهید.

## نتیجه نهایی آزمون Endpoint مدیریت کلید و سخت‌سازی CI — ۲۱ دسامبر ۲۰۲۶

**Commit کد آزموده‌شده:** `5f6d2f7c8a107b558a02d45bf465a987b5dea15a96fd4935b859d599722972ea`

- [x] Python CI #50743134958: هر پنج Job موفق؛ Unit Test و Ruff روی Python 3.11 و 3.12، API/OIDC Integration، Redis Integration و PostgreSQL Integration.
- [x] آزمون واحد در Python 3.11: ۱۸۰ passed، ۱۲ skipped به‌دلیل وابستگی‌های اختیاری؛ Ruff: All checks passed.
- [x] آزمون واحد در Python 3.12: ۱۸۰ passed، ۱۲ skipped به‌دلیل وابستگی‌های اختیاری؛ Ruff: All checks passed.
- [x] API/OIDC Integration: ۴۷ passed، ۵ warning؛ Ruff: All checks passed. شش تست مدیریت کلید شامل Role/Scope، Reload موفق، پیکربندی نامعتبر، شکست Audit پیش از عملیات و شکست Audit نهایی اجرا شدند.
- [x] Redis Integration واقعی و Lint: موفق.
- [x] PostgreSQL Schema/Integration، بسته‌بندی SQL در Wheel و Lint: موفق.
- [x] Clean OS acceptance #50743134887: چهار از چهار Runner موفق؛ Windows/Ubuntu × Python 3.11/3.12.
- [x] Synthetic benchmark #50743134863: سه Seed × سه Level × شش Detector و اعتبارسنجی Metadata موفق.
- [x] Gitleaks #50743134994: اسکن کامل تاریخچه موفق.
- [x] SBOM/vulnerability audit #50743134993: CycloneDX 1.6 با ۷۲ مؤلفه؛ صفر آسیب‌پذیری شناخته‌شده در مجموعه وابستگی‌های ممیزی‌شده.

### اصلاح خطاهای کشف‌شده در CI

- [x] یک Import بلااستفاده در تست Endpoint حذف شد؛ در غیر این صورت Ruff تمام Jobهای دارای Lint را قرمز می‌کرد.
- [x] Header پاسخ موفق Endpoint با `X-Request-ID` همگام شد؛ JSON از قبل Request ID داشت ولی Header آن اضافه نشده بود.
- [x] تست جداگانه شکست Audit نهایی پس از Reload اضافه شد: عملیات ممکن است انجام شده باشد، اما API با 503 وضعیت را صریحاً نامطمئن اعلام می‌کند و تست فعال‌شدن کلید جدید را تأیید می‌کند.
- [x] Commitهای اصلاح: `8cce834e` و `5f6d2f7c`.

### تغییر مستنداتی پس از اجرای آزمون کد

- [x] نمودار `docs/diagrams/authentication_flow.mmd` با مسیر OIDC-protected key reload، ثبت intent، تعویض اتمیک و دو شاخه موفق/ناموفق همگام شد.
- [x] این تغییر در Commit `b5db19d3` ثبت شد؛ کد اجرایی نسبت به Commit آزموده‌شده `5f6d2f7c` تغییر نکرده است.
- [x] اجرای کامل Workflowها روی Commit مستنداتی `87e63ec190b801ff7cec341b7acac978465668befadebd19f684674eb0b1e2df` نیز موفق شد: Python CI #50744737977، Windows/Ubuntu #50744737864، Gitleaks #50744737849، SBOM #50744737881 و Benchmark #50744737843.

**نتیجه این فاز:** قابلیت OIDC-protected per-process key reload، Audit و آزمون‌های آن روی Commit کد با CI کامل موفق شدند. Branch protection، KMS/Vault/HSM، TLS/Rate Limiting عملیاتی، fan-out چند Worker/Host، SIEM/WORM، IdP واقعی، Gateway/HIL و پذیرش میدانی همچنان خارج از محدوده تکمیل‌شده‌اند.

## نتیجه نهایی آزمون مدیریت کلید، Audit دو پایگاه‌داده و CI — ۲۱ دسامبر ۲۰۲۶

**Commit کد و آزمون‌های آزموده‌شده:** `37bf9b6c7d7197d30e8564b8f443019135822c78f8ec58fb080c481ceccb1174`

- [x] Python CI #50744168296: پنج Job از پنج؛ Python 3.11/3.12، API/OIDC، Redis و PostgreSQL موفق.
- [x] Unit Test در Python 3.11 و 3.12: هرکدام ۱۸۰ passed و ۱۲ skipped به‌دلیل وابستگی‌های اختیاری؛ Ruff در هر دو موفق.
- [x] API/OIDC Integration: ۵۱ passed، ۵ warnings؛ Ruff موفق. ده تست مدیریت کلید شامل مسیرهای Bearer/Token/OIDC، Role/Scope، Reload محلی، پیکربندی نامعتبر، شکست Audit قبل و بعد از Reload را پوشش می‌دهند.
- [x] Redis Integration واقعی: یک تست موفق؛ Lint سبز.
- [x] PostgreSQL Integration: ۱۵ passed، ۴ warnings؛ Lint سبز. آزمون جدید `test_postgres_store_persists_device_key_management_audit` ثبت `security.credential_management`، هویت/Role/Scope و نبود Secret/Token را در PostgreSQL 16 بررسی می‌کند.
- [x] Clean OS acceptance #50744168378: چهار Runner از چهار؛ Windows/Ubuntu × Python 3.11/3.12.
- [x] Gitleaks #50744168301: اسکن کامل تاریخچه و Branchهای دریافت‌شده موفق.
- [x] SBOM/vulnerability audit #50744168291: CycloneDX 1.6، ۷۲ مؤلفه و صفر آسیب‌پذیری شناخته‌شده در مجموعه وابستگی‌های ممیزی‌شده.
- [x] Synthetic benchmark #50744168275: سه Seed × سه Level × شش Detector با اعتبارسنجی Metadata موفق.

**مرز فنی:** Endpoint چرخش کلید فقط پردازه دریافت‌کننده را Reload می‌کند؛ fan-out هماهنگ چند Worker/Host، watcher، KMS/Vault/HSM، TLS/Rate Limiting عملیاتی، SIEM/WORM، IdP واقعی و پذیرش Gateway/HIL همچنان باقی‌اند.

---

## تأیید نهایی Commit مستنداتی و بسته‌شدن دور CI — ۲۱ دسامبر ۲۰۲۶

**Commit:** `d7c4476243b47492e1499fa681c26b80a863c0171ff2ebd6c81521eabdb87ce0`

این Commit فقط وضعیت CI در `PROGRESS.md` را ثبت می‌کند؛ کد اجرایی نسبت به Commit آزموده‌شده `37bf9b6c` تغییر نکرده است. با این وجود همه Workflowهای شاخه روی همین SHA دوباره اجرا و با موفقیت بسته شدند:

- [x] Python CI #50745035380 — پنج Job از پنج؛ API/OIDC: ۵۱ passed، PostgreSQL: ۱۵ passed، Unit Test هر Python: ۱۸۰ passed و ۱۲ skipped، Redis Integration و Ruff سبز.
- [x] Clean OS acceptance #50745035449 — چهار Runner از چهار؛ Windows/Ubuntu × Python 3.11/3.12.
- [x] Gitleaks #50745035415 — اسکن کامل تاریخچه موفق.
- [x] SBOM #50745035354 — CycloneDX 1.6، ۷۲ مؤلفه؛ pip-audit: صفر آسیب‌پذیری شناخته‌شده.
- [x] Synthetic benchmark #50745035391 — سه Seed × سه Level × شش Detector و اعتبارسنجی Metadata موفق.

**وضعیت:** آخرین Commit مستنداتی نیز CI سبز دارد. این نتیجه، وضعیت فنی احراز هویت و اسناد مربوط را تثبیت می‌کند؛ محدودیت‌های صریح Production و موارد Partial/Blocked ماتریس ۱۷۱ الزام همچنان معتبرند.

## تأیید CI برای Commit نهایی گزارش — ۲۱ دسامبر ۲۰۲۶

**Commit:** `4ede509cf48143644adc4b460af104fa3bade96d34824d3d5a24202a0e517a48`

- [x] Python CI #50745400895: پنج Job از پنج موفق.
- [x] Clean OS acceptance #50745400827: چهار Runner از چهار موفق.
- [x] Gitleaks #50745400914: اسکن کامل تاریخچه موفق.
- [x] SBOM #50745400836: تولید و اعتبارسنجی CycloneDX 1.6 و ممیزی وابستگی‌ها موفق.
- [x] Synthetic benchmark #50745401024: اجرای سه Seed × سه Level × شش Detector موفق.

این Commit صرفاً گزارش نهایی پیشرفت بود و کد اجرایی را تغییر نداد؛ نتایج بالا روی همان SHA از GitHub Actions دریافت شدند.

---

## فاز دریافت MQTT 5 امن — ۲۱ دسامبر ۲۰۲۶

- [x] آداپتور مستقل `src/iot_sensor_integrity/ingestion/mqtt_bridge.py` برای MQTT 5 اضافه شد؛ payload خام و پنج HMAC User Property بدون تغییر به `POST /api/v1/measurements` منتقل می‌شوند.
- [x] QoS 1، manual acknowledgement، انتظار برای SUBACK، تطبیق Device ID با Topic، محدودیت اندازه و سیاست ACK برای 2xx/4xx/خطاهای موقت اضافه شد.
- [x] mTLS کلاینت پل با اعتبارسنجی CA و بدون غیرفعال‌کردن hostname verification اجباری شد؛ پیکربندی API فقط HTTPS یا HTTP loopback را قبول می‌کند.
- [x] Broker MQTT 5 واقعی Mosquitto در CI راه‌اندازی می‌شود؛ CA موقت، گواهی جداگانهٔ پل و دستگاه، `require_certificate` و ACL محدود به Topic مشخص دارد.
- [x] تست واقعی انتها‌به‌انتها از Publish دستگاه تا HTTP API، HMAC/Nonce، ذخیره و Audit اضافه شد.
- [x] راهنمای مستقل `docs/MQTT_BRIDGE_FA.md` و تغییرات README، API guide و ماتریس پوشش ثبت شدند.
- [x] تست MQTT/Bridge: ۲۳ passed؛ Ruff: موفق.

**مرز واقعی:** این فاز Broker موقت CI، mTLS سمت پل، گواهی Publisher و ACL نمونه را تست می‌کند؛ راه‌اندازی Broker Production، مدیریت/ابطال گواهی دستگاه‌های واقعی، persistence/failover، ظرفیت بار و پذیرش Gateway/HIL همچنان به محیط استقرار نیاز دارند. mTLS سمت پل به‌تنهایی جایگزین سیاست گواهی و ACL دستگاه‌ها در Broker نیست.

## فاز محدودسازی نرخ توزیع‌شده دستگاه — ۲۱ دسامبر ۲۰۲۶

- [x] `RedisSlidingWindowRateLimiter` با یک Lua Script اتمیک اضافه شد؛ زمان Redis مرجع محاسبه است و کلید از SHA-256 هویت ساخته می‌شود.
- [x] Rate Limit پس از HMAC معتبر و بر اساس Device ID تأییدشده اعمال می‌شود؛ Header جعلی نمی‌تواند سهمیه دستگاه دیگری را مصرف کند.
- [x] مقدار پیش‌فرض ۱۲۰ درخواست در پنجره ۶۰ ثانیه و متغیرهای `IOT_DEVICE_RATE_LIMIT_REQUESTS` و `IOT_DEVICE_RATE_LIMIT_WINDOW_SECONDS` مستند شدند.
- [x] پاسخ 429 با `Retry-After` و `X-RateLimit-Limit/Remaining`، ثبت Audit و Fail-Closed با 503 در خرابی Redis پیاده شد.
- [x] Health Check سلامت Rate Limiter را کنار Storage و Replay بررسی می‌کند؛ Memory limiter در Production رد می‌شود.
- [x] تست واقعی Redis 7 با دو Client و ۱۶ تلاش هم‌زمان اضافه شد؛ فقط ۵ درخواست مجاز از سقف ۵ پذیرفته شدند.
- [x] مسیر E2E HTTP→Redis→PostgreSQL اکنون هر دو کنترل Replay و Rate Limit را با Redis واقعی اجرا می‌کند.
- [x] راهنمای API، سند امنیت، فایل نمونه محیط، README و ماتریس پوشش به‌روزرسانی شدند.

**مرز واقعی:** Redis sliding-window در CI چندClient آزموده شده است؛ عدد پیش‌فرض و پنجره باید با نرخ واقعی دستگاه‌ها تنظیم شوند. محدودسازی IP/Global در API Gateway/WAF، سیاست burst در شبکه و آزمون بار در مقیاس Production همچنان باز هستند.

## CI کامل پل MQTT و Rate Limit — ۲۱ دسامبر ۲۰۲۶

**Commit کد آزموده‌شده:** `003cc756be51474fb0e8a812d333f3e1956e90ea37d52f4117a5a7559f4d8481`

- [x] Python CI #50749564097: هر شش Job موفق؛ Python 3.11 و 3.12، MQTT Broker، Redis، API و PostgreSQL.
- [x] Unit Test Python 3.11: ۲۰۷ passed، ۱۴ skipped؛ Ruff موفق.
- [x] Unit Test Python 3.12: ۲۰۷ passed، ۱۴ skipped؛ Ruff موفق.
- [x] API/OIDC/Redis/PostgreSQL E2E: ۵۳ passed، ۵ warnings؛ Ruff موفق.
- [x] MQTT Bridge: ۲۳ passed؛ Mosquitto mTLS/ACL، انتشار پیام دستگاه، HMAC/HTTP، ذخیره Measurement/Audit و Ruff موفق.
- [x] Redis Integration: ۲ passed؛ Replay claim و sliding-window رقابتی در دو Client مستقل.
- [x] PostgreSQL Integration: ۱۵ passed، ۴ warnings؛ Schema/Wheel/Migration/Store و Ruff موفق.
- [x] Clean OS acceptance #50749564144: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Gitleaks #50749564135: اسکن کامل Secretها موفق.
- [x] SBOM #50749564165: تولید/اعتبارسنجی CycloneDX و ممیزی وابستگی موفق.
- [x] Synthetic benchmark #50749564148: اجرای تکرارپذیر و اعتبارسنجی Metadata موفق.

این CI صحت مسیر نرم‌افزاری و سرویس‌های موقت آزمایش را تأیید می‌کند؛ معادل استقرار Broker یا Redis Production، داده/ترافیک واقعی، HIL و پذیرش میدانی نیست.

## فاز Backup/Verify/Restore PostgreSQL — ۲۱ دسامبر ۲۰۲۶

### پیاده‌سازی
- [x] ماژول src/iot_sensor_integrity/database/maintenance.py و CLI با نام iot-integrity-db اضافه شد.
- [x] Backup از نوع PostgreSQL custom با pg_dump، عدم overwrite و انتشار فایل/Manifest با مجوز owner-only.
- [x] Manifest شامل نام دیتابیس، اندازه، SHA-256 و زمان UTC است؛ Verify علاوه بر اندازه/hash، آرشیو را با pg_restore --list بررسی می‌کند.
- [x] Password از آرگومان فرایند حذف شد؛ در صورت URL دارای Password، PGPASSFILE موقت با mode 0600 برای libpq ساخته و پس از عملیات حذف می‌شود.
- [x] Restore فقط به دیتابیس از پیش ساخته‌شده، خالی و با نام دقیق تأییدشده مجاز است؛ دیتابیس‌های رزروشده و مقصد دارای جدول/Schema کاربر رد می‌شوند.
- [x] گزینه‌های مخرب --clean و --create استفاده نمی‌شوند؛ در صورت شکست میانی Restore، ابزار مقصد را خودکار پاک نمی‌کند و بازسازی آن به اپراتور واگذار می‌شود.
- [x] سازگاری major نسخه‌های pg_dump و pg_restore با Server پیش از Backup/Restore کنترل می‌شود؛ ناسازگاری پیش از تغییر داده رد می‌گردد.
- [x] آزمون واقعی با PostgreSQL 16.16 و Client 16.16 اجرا شد: Backup، Manifest/Hash، جلوگیری از overwrite، رد Restore به مقصد غیرخالی، Restore به دیتابیس خالی و تطبیق دو ردیف بازیابی‌شده.
- [x] راهنمای database_schema_fa.md، ممیزی DB، README و ماتریس پوشش به‌روزرسانی شدند.

### شواهد CI روی Commit کد: 041e6d2d960c5053b0c1777814d4f5bde0fccd9f0bf2663172a52a9898220a4d

- [x] Python CI #50752045829: شش Job موفق.
- [x] PostgreSQL integration: ۱۶ passed، ۴ warnings؛ شامل Migration، Store، Backup/Verify/Restore و Ruff.
- [x] API/OIDC/Redis/PostgreSQL integration: ۵۳ passed، ۵ warnings؛ Ruff موفق.
- [x] MQTT Bridge/Mosquitto mTLS/ACL: ۲۳ passed؛ Ruff موفق.
- [x] Redis Integration: ۲ passed؛ Replay و Rate Limit توزیع‌شده با دو Client.
- [x] Unit Test Python 3.11: ۲۰۷ passed، ۱۵ skipped؛ Ruff موفق.
- [x] Unit Test Python 3.12: ۲۰۷ passed، ۱۵ skipped؛ Ruff موفق.
- [x] Clean OS acceptance #50752045850: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Gitleaks #50752045833: موفق.
- [x] SBOM/vulnerability audit #50752045778: موفق.
- [x] Synthetic benchmark #50752045898: موفق.

**محدودهٔ باز:** Backup encryption، Object Storage/Off-site، retention، امضای کلیددار Manifest، PITR/WAL، Restore drill زمان‌دار، RPO/RTO، DR عملیاتی، PostgreSQL least privilege، TimescaleDB/Hypertable و load/scale benchmark هنوز تکمیل نشده‌اند. این فاز، تست نرم‌افزاری Backup/Restore در CI را تأیید می‌کند، نه استقرار DR در Production.

## فاز تفکیک نقش‌های PostgreSQL و حذف DDL از API Production — ۲۱ دسامبر ۲۰۲۶

### پیاده‌سازی و امنیت دسترسی
- [x] فایل `src/iot_sensor_integrity/database/postgresql_roles.sql` برای ایجاد دو نقش غیرSuperuser و غیرمالک DB اضافه شد: `iot_integrity_owner` برای DDL/Migration و `iot_integrity_app` برای اجرای API.
- [x] نقش runtime فقط USAGE در Schema، INSERT روی جداول موردنیاز، SELECT محدود روی جدول/ستون‌هایی که PostgresStore می‌خواند، SELECT ستون `log_id` برای Audit و دسترسی لازم به Sequenceها دارد؛ UPDATE/DELETE/TRUNCATE/CREATE اعطا نمی‌شود.
- [x] برای `ON CONFLICT DO NOTHING` فقط ستون‌های کلید لازم در devices/scenarios/attack_events/attack_event_sensors قابل SELECT هستند؛ برای جدول‌های جدید، Default Privilege فقط INSERT و Sequence است و SELECT به‌صورت پیش‌فرض داده نمی‌شود.
- [x] Alembic در `migrations/env.py` از `IOT_POSTGRES_MIGRATION_URL` استفاده می‌کند؛ API از `IOT_POSTGRES_URL` runtime استفاده می‌کند.
- [x] در Production، `_create_store()` دیگر `PostgresStore.initialize()` را اجرا نمی‌کند؛ Health Check وجود جدول‌های نسخه‌دار ضروری را بررسی و در صورت نبود Migration، وضعیت را unhealthy اعلام می‌کند. در Development auto-initialize حفظ شده است.
- [x] آزمون واقعی PostgreSQL 16 نقش‌ها، مالکیت جدول‌ها، default privileges، Migration با Owner در دیتابیس مستقل، درج Measurement/Event/Prediction/Audit توسط runtime و رد SELECT/UPDATE/DDL غیرمجاز را کنترل می‌کند.
- [x] دو تست API تضمین می‌کنند که Runtime Production DDL اجرا نمی‌کند و Development همچنان Schema خودکار می‌سازد.
- [x] راهنمای مستقل `docs/POSTGRESQL_LEAST_PRIVILEGE_FA.md`، فایل نمونه محیط، راهنمای DB، README، ممیزی DB و ماتریس پوشش به‌روزرسانی شدند.

### شواهد CI روی Commit کد: `6f9641da964608914da6472ce3ae12376b799210850a70ba93936e9bb00c9602`

- [x] Python CI #50755797333: شش Job از شش موفق.
- [x] PostgreSQL Integration: ۱۸ passed، ۶ warnings؛ شامل Alembic Owner URL، نقش Runtime، Backup/Restore، Store و Ruff.
- [x] API/OIDC/Redis integration: ۵۳ passed، ۵ warnings؛ Ruff موفق.
- [x] MQTT Bridge/Mosquitto mTLS/ACL: ۲۳ passed؛ Ruff موفق.
- [x] Redis Integration: ۲ passed؛ Replay و Rate Limit با دو Client.
- [x] Unit Test Python 3.11: ۲۰۷ passed، ۱۶ skipped؛ Ruff موفق.
- [x] Unit Test Python 3.12: ۲۰۷ passed، ۱۶ skipped؛ Ruff موفق.
- [x] Clean OS acceptance #50755797312: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Gitleaks #50755797308، SBOM #50755797200 و Synthetic benchmark #50755797262 همگی موفق.

**محدودهٔ باز:** Rotation/مدیریت رمزهای DB از طریق Secret Manager، IAM سازمانی، provisioning امن چندمحیطی، نقش‌های مجزای Read-only تحلیلی/مهاجرت‌های افزایشی و downgrade، TimescaleDB/Hypertable، Backup encryption و Off-site retention، PITR/WAL، DR/RPO/RTO و بار Production باقی‌اند. CI نقش‌ها را با PostgreSQL 16 موقت تأیید می‌کند؛ تنظیم DBA/Secret Manager و اعمال اسکریپت در محیط واقعی هنوز باید توسط مالک استقرار انجام شود.


## فاز نخست Migration افزایشی Alembic — ۲۱ دسامبر ۲۰۲۶

- [x] Revision مستقل `0002_audit_event_time_idx` به زنجیره Alembic افزوده شد؛ ایندکس `idx_system_logs_event_time` روی `system_logs(event_type, occurred_at DESC)` قرار می‌گیرد.
- [x] Schemaهای تازه SQLite و PostgreSQL با ایندکس Revision هم‌تراز شدند؛ Upgrade افزایشی روی دیتابیس‌های قبلاً مهاجرت‌داده‌شده نیز با `CREATE INDEX IF NOT EXISTS` idempotent است.
- [x] Downgrade فقط همین ایندکس را حذف می‌کند و Baseline/جداول داده را دست‌نخورده نگه می‌دارد.
- [x] آزمون SQLite و PostgreSQL مسیر `0001 → head → 0001 → head` را اجرا و وجود/حذف/بازگشت ایندکس را بررسی می‌کند.
- [x] تست جداگانه Alembic Owner URL و PostgreSQL Role acceptance با Revision 0002 همگام شدند.
- [x] شناسه Revision از نام بلند به `0002_audit_event_time_idx` کوتاه شد تا محدودیت ۳۲ کاراکتری `alembic_version.version_num` در PostgreSQL رعایت شود.
- [x] راهنمای DB، ممیزی DB و ماتریس پوشش به‌روزرسانی شدند.

### شواهد CI روی Commit کد: `03b61ced9b78bf91330e9f3bf2436838e0b218aa13b676218a62819b22a3eeb4`

- [x] Python CI #50757649614: شش Job از شش موفق.
- [x] PostgreSQL Integration: ۲۰ passed، ۱۴ warnings؛ شامل Baseline، Upgrade/Downgrade/Re-upgrade، Owner/Runtime Role، Backup/Restore، Store و Ruff.
- [x] API/OIDC: ۵۳ passed، ۵ warnings؛ Ruff موفق.
- [x] MQTT Bridge/Mosquitto mTLS/ACL: ۲۳ passed؛ Ruff موفق.
- [x] Redis Integration: ۲ passed؛ Ruff موفق.
- [x] Unit Test Python 3.11: ۲۰۷ passed، ۱۶ skipped؛ Ruff موفق.
- [x] Unit Test Python 3.12: ۲۰۷ passed، ۱۶ skipped؛ Ruff موفق.
- [x] Clean OS acceptance #50757649548، Gitleaks #50757649680، SBOM #50757649665 و Synthetic benchmark #50757649802 همگی موفق.

**محدودهٔ باز:** Revisionهای افزایشی آینده برای تغییرات دامنه‌ای، data backfillهای زمان‌بر، index creation بدون قفل در جدول‌های بزرگ، migrationهای چندمرحله‌ای و downgrade هر تغییر آتی هنوز باید با نیاز واقعی طراحی شوند. این Revision نخست فقط یک ایندکس Audit را اضافه می‌کند و شواهد آن معادل rollout بدون downtime روی Production حجیم نیست.


## فاز TimescaleDB Hypertable اختیاری — ۲۱ دسامبر ۲۰۲۶

### پیاده‌سازی
- [x] ماژول `src/iot_sensor_integrity/database/timescale.py` و فرمان مستقل `iot-integrity-db enable-timescale` اضافه شد.
- [x] فرمان فقط با نقش Migration/Owner اجرا می‌شود؛ وجود Backup معتبر با Manifest/SHA از همان دیتابیس و تطبیق دقیق نام مقصد الزامی است.
- [x] حداقل نسخهٔ TimescaleDB برابر 2.32.1 کنترل می‌شود؛ نسخه 2.32.0 روی PostgreSQL 16.16 پذیرفته نمی‌شود.
- [x] Extension باید قبلاً توسط DBA نصب/Preload/فعال شده باشد؛ CLI خودکار Extension یا تغییر پیکربندی سرور را انجام نمی‌دهد.
- [x] قبل از تبدیل، Foreign Keyهای ورودی به `sensor_measurements` بررسی و در صورت وجود فرمان متوقف می‌شود.
- [x] Primary Key از `(measurement_id)` به `(measurement_id, event_time)` تبدیل می‌شود تا ستون Partition در کلید یکتا حضور داشته باشد؛ Sequence `BIGSERIAL` باقی می‌ماند.
- [x] تبدیل با `migrate_data => TRUE` در یک تراکنش انجام می‌شود؛ نام جدول و قرارداد PostgresStore حفظ می‌شوند.
- [x] اجرای دوباره فرمان idempotent است و `already_enabled` برمی‌گرداند.
- [x] تست واقعی دادهٔ قبلی، Backup، تبدیل، تعداد Chunkها و درج Batch تازه با PostgresStore را کنترل می‌کند؛ تست دوم وجود FK ورودی را رد و حفظ PK را بررسی می‌کند.
- [x] README، Database Guide، Coverage Matrix و راهنمای مستقل `docs/TIMESCALEDB_HYPERTABLE_FA.md` به‌روزرسانی شدند.

### شواهد CI روی Commit کد: `8b5e4ca480c9f193b3cba1ff2c878898415137dbb8765ca093aa5a07c7b9ac6f`

- [x] Python CI #50777292178: هفت Job از هفت موفق.
- [x] Timescale Integration: ۱۵ passed روی `timescale/timescaledb:2.32.1-pg16` و PostgreSQL 16.16؛ Ruff موفق.
- [x] PostgreSQL Integration: ۲۰ passed، ۱۴ warnings؛ Ruff موفق.
- [x] API Integration: ۵۳ passed، ۵ warnings؛ Ruff موفق.
- [x] MQTT Bridge: ۲۳ passed؛ Ruff موفق.
- [x] Redis Integration: ۲ passed؛ Ruff موفق.
- [x] Unit Test Python 3.11: ۲۲۰ passed، ۱۷ skipped؛ Ruff موفق.
- [x] Unit Test Python 3.12: ۲۲۰ passed، ۱۷ skipped؛ Ruff موفق.
- [x] Clean OS acceptance #50777292218، Gitleaks #50777292271، SBOM #50777292259 و Synthetic benchmark #50777292252 همگی موفق.

**محدودهٔ باز:** اجرای DBA روی دیتابیس Production، maintenance window و انتقال دیتای حجیم، Compression/Columnstore، Retention Policy، Continuous Aggregate، chunk interval tuning و performance benchmark واقعی، PITR/DR و Backup encryption/Off-site هنوز انجام نشده‌اند. این CI تبدیل را روی سرویس موقت ثابت می‌کند، نه استقرار واقعی و پذیرش بار میدانی.

## فاز Robustness Testing و Benchmark استحکام Detectorها — ۲۱ دسامبر ۲۰۲۶

### پیاده‌سازی
- [x] تابع `predict_detectors_without_ground_truth` از Synthetic Benchmark صادر شد تا Robustness و مقایسه پایه از یک قرارداد Detector مشترک استفاده کنند.
- [x] ماژول `src/iot_sensor_integrity/evaluation/robustness_benchmark.py` با هفت سناریو اضافه شد: Clean، Noise 0.25σ/0.50σ، Missingness 1%/5%، Gradual Drift 0.50σ و Random Spike 1‰.
- [x] Perturbation فقط سه ستون `sensor_id/sample_index/value` دریافت می‌کند؛ Ground Truth، Label، Attack Type و Event ID به آن داده نمی‌شود.
- [x] Missingness با Forward-Fill، Noise با RNG seedدار، Drift فقط در بخش بعد از کالیبراسیون و Spike در محدوده ارزیابی اعمال می‌شوند.
- [x] Detectorها فقط مقادیر اغتشاش‌یافته و Prefix کالیبراسیون را می‌بینند؛ Label اصلی بعد از Prediction فقط برای Point/Event Metrics استفاده می‌شود.
- [x] SHA-256 دیتاست و بردار اغتشاش، متادیتا، تعداد نمونه‌های تغییرکرده/Imputed و CSVهای Run/Aggregate تولید می‌شوند.
- [x] فرمان CLI `iot-integrity robustness-benchmark` اضافه شد؛ Workflow هفت سناریو را روی ۳ Seed × ۳ Level اجرا، leakage policy و Hashها را اعتبارسنجی و Artifact را Upload می‌کند.
- [x] تست‌های واحد شامل Determinism، عدم تغییر ورودی، عدم وابستگی به Label، Missingness/Forward-Fill، Clean و پیکربندی نامعتبر اضافه شدند.
- [x] راهنمای `docs/ROBUSTNESS_TESTING_FA.md`، README و ماتریس پوشش به‌روزرسانی شدند.

### شواهد CI روی Commit کد: `29b5ce3df6a5c49a80405fc341405c63377403651da8c8e865f344e0efee838e`

- [x] Synthetic/Robustness Benchmark #50780341341: موفق؛ ۵۴ Benchmark پایه و ۳۷۸ اجرای Robustness، ۴۲ aggregate و ۶۳ Perturbation SHA-256؛ Artifact آپلود شد.
- [x] Python CI #50780341196: هفت Job موفق.
- [x] Unit Test Python 3.11: ۲۳۸ passed، ۱۷ skipped؛ Ruff موفق.
- [x] Unit Test Python 3.12: ۲۳۸ passed، ۱۷ skipped؛ Ruff موفق.
- [x] PostgreSQL Integration: ۲۰ passed، ۱۴ warnings؛ Ruff موفق.
- [x] Timescale Integration: ۱۵ passed؛ Ruff موفق.
- [x] API Integration: ۵۳ passed، ۵ warnings؛ Ruff موفق.
- [x] MQTT Bridge: ۲۳ passed؛ Ruff موفق.
- [x] Redis Integration: ۲ passed؛ Ruff موفق.
- [x] Clean OS acceptance #50780341290: چهار Runner Windows/Ubuntu × Python 3.11/3.12، هرکدام ۱۰۲ passed، ۵ warnings.
- [x] Gitleaks #50780341266 و SBOM #50780341146 موفق.

**محدودهٔ باز:** کالیبراسیون سناریوها با Datasheet/Field Logs، Missingness مدل‌محور و مقایسه Imputationها، اختلالات هم‌زمان، خطای Sampling Clock/Out-of-order، Adversarial variants، Confidence Interval/Effect Size، Cross-Dataset/Cross-Device و داده واقعی دارای مجوز باقی‌اند. این Benchmark فقط Stress Test مصنوعی است.

## فاز Uncertainty Estimation و Abstention — ۲۱ دسامبر ۲۰۲۶

- [x] Split Conformal classifier با nonconformity برابر `1 - p(true class)` و finite-sample quantile محافظه‌کارانه اضافه شد.
- [x] Prediction Set بر اساس quantile کالیبراسیون تولید می‌شود؛ در Calibration کم‌حجم full-set fallback فعال است.
- [x] تابع `conformal_abstention_decisions` فقط مجموعهٔ تک‌عضوی را به کلاس قطعی تبدیل می‌کند؛ مجموعهٔ چندعضوی/خالی `None` و Abstain می‌شوند.
- [x] `selective_classification_metrics` تعداد پذیرفته/امتناع، Selective Coverage، Abstention Rate، Selective Accuracy و Selective Risk را گزارش می‌کند؛ در نبود تصمیم پذیرفته‌شده Accuracy/Risk برابر null است.
- [x] تست‌های Calibration، پوشش تجربی، Full-Set fallback، Abstention، Selective Risk و ورودی نامعتبر در `tests/test_conformal_uncertainty.py` توسعه یافتند.
- [x] راهنمای `docs/UNCERTAINTY_ESTIMATION_FA.md` و README/coverage matrix به‌روزرسانی شدند.

## فاز Online Detection چندحسگری — ۲۱ دسامبر ۲۰۲۶

- [x] `OnlineSensorIntegrityMonitor` برای پردازش تک‌نمونه‌ای و به‌ترتیب ورود اضافه شد؛ هر حسگر Baseline، EWMA و CUSUM state مستقل دارد.
- [x] سه رأی Robust Z-score، EWMA و CUSUM با `min_votes` قابل تنظیم ترکیب می‌شوند.
- [x] Baselineهای Median/MAD با fallback به IQR/Standard Deviation پس از Fit ثابت می‌مانند؛ به‌روزرسانی خودکار پس از Alarm ندارد.
- [x] Unknown sensor auto-enroll نمی‌شود؛ تعداد حسگرهای ثبت‌شده با `max_sensors` محدود است.
- [x] None/NaN/Inf به‌عنوان Missing و Unscored ثبت می‌شوند؛ ورودی نامعتبر قبل از mutate کردن state رد می‌شود.
- [x] Reset، شمارنده Seen/Scored، خروجی رأی‌ها و جهت Drift گزارش می‌شوند؛ تست‌ها ایزولاسیون حسگرها و ثابت‌ماندن Baseline را بررسی می‌کنند.
- [x] راهنمای `docs/ONLINE_DETECTION_FA.md`، README و coverage matrix به‌روزرسانی شدند.

### شواهد CI روی Commit کد: `74e5978157f6631cf74ddf9107ff185aa5dabe7bbb963e2975b55d0da63dc63e`

- [x] Python CI #50782905180: هفت Job از هفت موفق.
- [x] Unit Test Python 3.11: ۲۶۱ passed، ۱۷ skipped؛ Ruff موفق.
- [x] Unit Test Python 3.12: ۲۶۱ passed، ۱۷ skipped؛ Ruff موفق.
- [x] PostgreSQL Integration: ۲۰ passed، ۱۴ warnings؛ Ruff موفق.
- [x] Timescale Integration: ۱۵ passed؛ Ruff موفق.
- [x] API Integration: ۵۳ passed، ۵ warnings؛ Ruff موفق.
- [x] MQTT Bridge: ۲۳ passed؛ Ruff موفق.
- [x] Redis Integration: ۲ passed؛ Ruff موفق.
- [x] Benchmark پایه/Robustness #50782905245: موفق؛ CI اجرای ۳۷۸ سناریوی Robustness را نیز اعتبارسنجی می‌کند.
- [x] Clean OS acceptance #50782905179: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Gitleaks #50782905252 و SBOM #50782905196 موفق.

**محدودهٔ باز:** Split Conformal هنوز به مدل inference/Registry تولیدی متصل نشده و فرض Exchangeability/Conditional Coverage روی داده واقعی بررسی نشده است. Online monitor نیز فعلاً State محلی Process دارد؛ Consumer MQTT/HTTP، persistence یا affinity توزیع‌شده، restart recovery، ordering/replay integration، و latency/throughput/RAM/Power روی Gateway واقعی باز هستند. این دو فاز پیاده‌سازی نرم‌افزاری را می‌بندند، نه استقرار Edge/Production.

## فاز Ensemble/Hybrid کالیبره‌شده — ۲۱ دسامبر ۲۰۲۶

### پیاده‌سازی
- [x] ماژول `src/iot_sensor_integrity/detection/ensemble.py` اضافه شد.
- [x] قرارداد ورودی Scoreهای متناهی در `[0,1]` و نام/ترتیب ثابت Detectorها اعتبارسنجی می‌شود.
- [x] وزن‌های غیرمنفی از Youden J هر Detector در نقطهٔ پایهٔ 0.5 محاسبه و نرمال می‌شوند.
- [x] اگر همهٔ Detectorها utility غیرمثبت داشته باشند، Uniform Fallback به‌صورت صریح علامت‌گذاری می‌شود.
- [x] آستانهٔ Ensemble با Balanced Accuracy فقط روی Calibration Split انتخاب می‌شود؛ Prediction API هیچ Label دریافت نمی‌کند.
- [x] نام Detectorها، وزن، Youden J، آستانه، تعداد نمونه Calibration و نتیجه fallback در State تغییرناپذیر ذخیره می‌شوند.
- [x] تست‌ها وزن‌دهی Detector قوی‌تر، Prediction با State ثابت، fallback، ورودی نامعتبر و تغییر Detector set را بررسی می‌کنند.
- [x] راهنمای `docs/ENSEMBLE_HYBRID_FA.md`، README و Coverage Matrix به‌روزرسانی شدند.

### شواهد CI روی Commit کد: `d4207974db6c802d29361662cf4875218c9d098c10cc735f663d2cd52b282451`

- [x] Python CI #50784262233: هفت Job از هفت موفق.
- [x] Unit Test Python 3.11: ۲۶۶ passed، ۱۷ skipped؛ Ruff موفق.
- [x] Unit Test Python 3.12: ۲۶۶ passed، ۱۷ skipped؛ Ruff موفق.
- [x] PostgreSQL Integration: ۲۰ passed، ۱۴ warnings؛ Ruff موفق.
- [x] Timescale Integration: ۱۵ passed؛ Ruff موفق.
- [x] API Integration: ۵۳ passed، ۵ warnings؛ Ruff موفق.
- [x] MQTT Bridge: ۲۳ passed؛ Ruff موفق.
- [x] Redis Integration: ۲ passed؛ Ruff موفق.
- [x] Synthetic/Robustness Benchmark #50784261868، Clean OS acceptance #50784261997، Gitleaks #50784262060 و SBOM #50784262113 موفق.

**محدودهٔ باز:** نرمال‌سازی Score خام باید روی Train/Calibration جدا ساخته و Fit/Transform آن ثبت شود؛ مقایسه با Majority Vote/Stacking واقعی، Cross-Validation، sensitivity to class imbalance/operating point، ablation، CI/effect size و ارزیابی Holdout چنددیتاستی باقی است. این ماژول فقط الگوریتم پایهٔ Weighted Fusion را پیاده می‌کند و هنوز به Model Registry، API یا Online Monitor وصل نشده است.

## فاز Physics-Informed Residual و Sensor Dependency Graph — ۲۱ دسامبر ۲۰۲۶

### پیاده‌سازی
- [x] ماژول `src/iot_sensor_integrity/detection/physical_constraints.py` اضافه شد.
- [x] قیود خطی صریح با Target، Source Coefficients، Intercept و آستانه تعریف می‌شوند؛ ضرایب/آستانه در زمان ساخت کپی و immutable می‌شوند.
- [x] تمام حسگرهای موردنیاز با Median/MAD و fallback به IQR/Standard Deviation در فضای استانداردشدهٔ مقاوم Calibration می‌شوند.
- [x] Residual هر قید نسبت به Baseline مقاوم خودش امتیازدهی و با Threshold Sigma به Alarm تبدیل می‌شود.
- [x] گراف جهت‌دار Source→Target ساخته و چرخه‌ها قبل از Fit رد می‌شوند.
- [x] ورودی Missing در قید مربوطه به Unscored/None تبدیل می‌شود و قیدهای مستقل می‌توانند ادامه دهند.
- [x] score_one و score_frame برای امتیازدهی تک‌نمونه‌ای و جدولی افزوده شدند.
- [x] تست‌های گراف، Residual، Missing، Cycle، Calibration کم‌نمونه، ورودی نامعتبر و immutable config اضافه شدند.
- [x] راهنمای `docs/PHYSICS_INFORMED_DETECTION_FA.md`، README و Coverage Matrix به‌روزرسانی شدند.

### شواهد CI روی Commit کد: `a5261f7765f7974a37e2594097f5742d0da4a78a94efb173c5637d229df045df`

- [x] Python CI #50832467378: هفت Job از هفت موفق.
- [x] Unit Test Python 3.11: ۲۸۱ passed، ۱۷ skipped، ۲ warnings؛ Ruff موفق.
- [x] Unit Test Python 3.12: ۲۸۱ passed، ۱۷ skipped، ۲ warnings؛ Ruff موفق.
- [x] PostgreSQL Integration: ۲۰ passed، ۱۴ warnings؛ Ruff موفق.
- [x] Timescale Integration: ۱۵ passed؛ Ruff موفق.
- [x] API Integration: ۵۳ passed، ۵ warnings؛ Ruff موفق.
- [x] MQTT Bridge: ۲۳ passed؛ Ruff موفق.
- [x] Redis Integration: ۲ passed؛ Ruff موفق.
- [x] Synthetic/Robustness Benchmark #50832467364، Clean OS acceptance #50832467624، Gitleaks #50832467545 و SBOM #50832467485 موفق.

**محدودهٔ باز:** ضرایب/قوانین هنوز روی Plant واقعی تأیید نشده‌اند؛ سناریوهای Operating Mode، مدل‌های غیرخطی/دینامیک/Delay، Timestamp Alignment، Sensor freshness، توپولوژی پویا و GNN انجام نشده‌اند. این ماژول فقط قیود خطی صریح و residual-based را اجرا می‌کند و Digital Twin یا کشف خودکار قانون فیزیکی نیست.



## فاز تحلیل آماری و Benchmark ده‌Seedی — ۲۱ دسامبر ۲۰۲۶

### پیاده‌سازی
- [x] ماژول `evaluation/statistical_analysis.py` برای Percentile Bootstrap CI میانگین و مقایسه زوجی افزوده شد.
- [x] اختلاف‌ها به‌صورت Candidate−Reference محاسبه می‌شوند؛ Cohen’s dz در انحراف معیار مؤثر صفر برابر null است.
- [x] `positive_difference_rate` جهت‌خنثی است؛ جهت مطلوب هر معیار در گزارش Benchmark جداگانه ثبت می‌شود.
- [x] برای هر Level/Detector، Mean، Standard Deviation و CI ۹۵٪ Bootstrap ثبت می‌شود.
- [x] پنج Detector در برابر Majority Vote برای چهار معیار F1، Event-F1، False Alarm Rate و Detection Delay مقایسه زوجی می‌شوند.
- [x] Workflow Benchmark از ۳ به ۱۰ Seed مستقل افزایش یافت.
- [x] Validator برای تعداد Seed، اجرای پایه/Robustness، تعداد aggregateها، ۶۰ مقایسه زوجی و `n_pairs=10` کنترل دارد.
- [x] Artifact شامل Run CSV، Aggregate CSV، Pairwise CSV، Summary JSON و دو خروجی Robustness تولید و Upload می‌شود.
- [x] راهنمای `docs/STATISTICAL_ANALYSIS_FA.md` و README/coverage matrix به‌روزرسانی شدند.

### شواهد CI روی Commit کد: `d32be4206bcaf7f9b315113b9e829bcbad1bc41af7a283a774459cac8a3719aa`

- [x] Python CI #50838821210: هفت Job از هفت موفق.
- [x] Unit Test Python 3.11: ۲۹۶ passed، ۱۷ skipped؛ Ruff موفق.
- [x] Unit Test Python 3.12: ۲۹۶ passed، ۱۷ skipped؛ Ruff موفق.
- [x] PostgreSQL Integration: ۲۰ passed، ۱۴ warnings؛ Ruff موفق.
- [x] Timescale Integration: ۱۵ passed؛ Ruff موفق.
- [x] API Integration: ۵۳ passed، ۵ warnings؛ Ruff موفق.
- [x] MQTT Bridge: ۲۳ passed؛ Ruff موفق.
- [x] Redis Integration: ۲ passed؛ Ruff موفق.
- [x] Synthetic/Robustness Benchmark #50838821197: موفق؛ ۱۸۰ اجرا پایه، ۱٬۲۶۰ اجرا Robustness، ۱۸ و ۴۲ aggregate و ۶۰ مقایسه زوجی؛ همه Validatorها موفق و Artifact آپلود شد.
- [x] Clean OS acceptance #50838821082: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Gitleaks #50838821374 و SBOM #50838821124 موفق.

**محدودهٔ باز:** ده Seed فقط تنوع مصنوعی Generator را افزایش می‌دهد؛ Bootstrap خوشه‌ای روی Dataset/Device/Plant، Cross-Domain/Cross-Device، اصلاح آزمون‌های متعدد، Holdout واقعی، Effect Size میدانی و داده دارای مجوز هنوز لازم‌اند. این گزارش توصیفی است و ادعای تعمیم صنعتی ندارد.


## Snapshot پذیرش روی آخرین Commit شاخه main — ۲۱ دسامبر ۲۰۲۶

**Commit بررسی‌شده:** `9c44ffba6dd910c366dfc4b6d6a38e4fc2e5d38ce42a0a40c360a2db8737e5f1`.

### شواهد CI روی همین Commit
- [x] Python CI #50840195750: هفت از هفت Job موفق؛ API، Redis، MQTT Bridge، PostgreSQL، TimescaleDB و Python 3.11/3.12.
- [x] پذیرش تمیز Windows/Ubuntu #50840195794: چهار از چهار Runner موفق.
- [x] Benchmark #50840195755: ۱۸۰ اجرای پایه، ۱٬۲۶۰ اجرای Robustness، ۱۸ و ۴۲ تجمیع و ۶۰ مقایسه زوجی؛ Artifactها اعتبارسنجی شدند.
- [x] SBOM #50840195757 و Gitleaks #50840195731 موفق.
- [x] پل MQTT 5 با Broker موقت Mosquitto، mTLS سمت پل و ACL نمونه در CI آزموده شد؛ این نتیجه جایگزین Broker Production یا HIL نیست.

### اصلاح وضعیت مستندات
- [x] وضعیت MQTT از «پیاده‌سازی‌نشده» به «پیاده‌سازی و CI-tested؛ Production pending» اصلاح شد.
- [x] Benchmarkهای قدیمی سه‌Seedی در اسناد پذیرش جاری با نتایج ده‌Seedی جایگزین شدند؛ گزارش‌های تاریخی به‌عنوان تاریخچه نگه داشته شدند.
- [x] شواهد آخرین Python CI، پذیرش سیستم‌عامل، SBOM و Gitleaks در QA و Final Acceptance ثبت شدند.
- [x] README با آخرین Commit و مرزهای Production همگام شد.

### مواردی که هنوز مانع اعلام تکمیل نهایی‌اند
- [ ] تکمیل عمق علمی/آزمایشگاهی همه زیربخش‌های ۱۹ ماژول، تمرین‌ها، پاسخ‌نامه‌ها و متن تدریس منتور.
- [ ] بازبینی نهایی تمام صفحات/اسلایدها و سازگاری Word/PowerPoint روی Microsoft Office ویندوز.
- [ ] بهبود و کالیبراسیون Detectorها؛ نتایج فعلی Benchmark مصنوعی‌اند و F1/تعمیم میدانی برای ادعای صنعتی کافی نیست.
- [ ] Cross-Dataset/Cross-Device، دیتاست واقعی دارای مجوز و Ground Truth مستقل.
- [ ] اتصال Online/Ensemble/Conformal به Inference/Registry و تکمیل SHAP/local explanation، scheduler و alert routing.
- [ ] تکمیل Broker/IdP واقعی، MFA/Token lifecycle، TLS termination و KMS/Vault/HSM؛ ابزار اپراتوری Reload ترتیبی برای فهرست صریح Workerها اکنون پیاده‌سازی و CI-tested است، اما Service Discovery، هماهنگی خودکار عضویت ناوگان و rollback/ابطال توزیع‌شده چند Worker همچنان باقی‌اند.
- [ ] SIEM/WORM، Backup encryption/Off-site، PITR/WAL، DR/RPO/RTO و Load/Scale عملیاتی.
- [ ] پذیرش دستی Desktop و HIL/Gateway واقعی.
- [ ] Branch protection و Required Status Checks برای `main`؛ وضعیت فعلی `protected=false` است و اقدام مدیریتی لازم دارد.
- [ ] تعیین حقوق انتشار اسناد/تصاویر/فونت‌ها/داده‌های ثالث و تصمیم مالک درباره مجوز نهایی.

این Snapshot جایگزین تاریخچه فازها نیست؛ وضعیت تفصیلی همچنان در ماتریس ۱۷۱ الزام و سند پذیرش نگهداری می‌شود.

## Snapshot تکمیل ارزیابی و گزارش فنی — ۲۱ دسامبر ۲۰۲۶

**Commit کد آزموده‌شده:** `066a55d6f1e48fd22b5c111dbd0671b8197598d48d6ba63e002a47cc99f88502`.  
**Commit ثبت Artifact طبقه‌بندی v0.4:** `1fed405cd15aab4ed3cfe852637d3712074d616033f609832c401672287a4fb3`.  
**گزارش فنی:** `docs/FINAL_PROJECT_REPORT_FA_V1.6.md`.

### تغییرات و شواهد
- [x] Event Metrics توسعه یافت: گزارش کلاس‌به‌کلاس Attack Type و Sensor ID در صورت پیش‌بینی مستقل، Confusion Matrix، Macro/Weighted-F1 و خطای علامت‌دار/قدر مطلق مرز شروع و پایان Episode.
- [x] تست‌های طبقه‌بندی و خطای مرز رخداد افزوده و در Python CI اجرا شدند؛ پروتکل ارزیابی و ماتریس پوشش همگام شدند.
- [x] Python CI #50897740780: هفت Job موفق؛ Unit در Python 3.11 و 3.12 هرکدام ۲۹۸ passed و ۱۷ skipped؛ Ruff موفق. API: ۵۳ passed؛ PostgreSQL: ۲۰؛ Timescale: ۱۵؛ MQTT: ۲۳؛ Redis: ۲ تست موفق.
- [x] Clean OS acceptance #50897740768: چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Benchmark #50897740799: ۱۸۰ اجرای پایه، ۱۲۶۰ اجرای Robustness، ۱۸ و ۴۲ تجمیع، ۶۰ مقایسه زوجی؛ همه Validatorها و Upload Artifact موفق.
- [x] Scikit-learn validation #50897740855 موفق.
- [x] SBOM/pip-audit #50897740831: ۷۲ مؤلفه CycloneDX، ۷۱ وابستگی ممیزی‌شده و صفر آسیب‌پذیری شناخته‌شده در Snapshot.
- [x] Gitleaks #50897740771: ۶۵۷ Commit و حدود ۱۰٫۷۷ MB تاریخچه بدون Secret یافته‌شده.

### یافته‌های علمی مهم
- Benchmark ده‌Seedی نشان می‌دهد Point F1 برخی Baselineها پایین است؛ CUSUM در این تنظیم Point FPR حدود ۰٫۹۶۳ و EWMA حدود ۱۲٫۵۴ هشدار کاذب رخدادی در هر حسگر-ساعت دارد.
- آزمایش جداگانه Random Forest چندکلاسه v0.4 روی Test، Macro-F1 برابر ۰٫۵۱۸ دارد؛ F1 کلاس‌های FDI و Gradual Drift صفر است.
- پس‌پردازش `min_run=8` هشدار کاذب رخدادی را صفر می‌کند اما Recall رخداد را از ۰٫۵۸۳ به ۰٫۳۳۳ کاهش می‌دهد؛ این Trade-off ثبت شده و به‌عنوان بهبود مطلق معرفی نشده است.

### مواردی که همچنان مانع تکمیل نهایی‌اند
- [ ] داده واقعی یا عمومی دارای مجوز، Ground Truth معتبر و Cross-Dataset/Cross-Device/Cross-Domain.
- [ ] بهبود F1/FPR و Event Recall با Calibration فقط روی Validation و ارزیابی Holdout مستقل.
- [ ] اتصال Online/Ensemble/Conformal به Inference/Registry، Scheduler و Alert Routing چند Worker.
- [ ] SHAP و توضیح محلی؛ ماژول فعلی Permutation Feature Importance است.
- [ ] IdP واقعی، MFA و Token lifecycle، TLS، KMS/Vault/HSM، Broker Production، PKI/ACL دستگاه و SIEM/WORM.
- [ ] Backup encryption/off-site، PITR/WAL، DR/RPO/RTO، آزمون بار و تکمیل Timescale Compression/Retention/Aggregates.
- [ ] Branch protection/Required Checks در تنظیمات GitHub؛ main در آخرین بررسی پیش از این گزارش `protected=false` بود.
- [ ] تصمیم مجوز برای اسناد/تصاویر/فونت‌ها/داده‌های ثالث.
- [ ] بازبینی تمام ۱۹ ماژول، پاسخ‌نامه/Script مدرس، Microsoft Office واقعی روی Windows، Desktop acceptance و HIL/Gateway.
- [ ] پذیرش CPU/GPU و latency/throughput/RAM/Power روی Gateway واقعی.

این Snapshot شواهد Commit کد را تثبیت می‌کند؛ Commitهای مستنداتی و بسته تحویل باید CI مخصوص خود را جداگانه بگذرانند.


## تکمیل مسیر نرم‌افزاری CPU/GPU برای Deep Learning — ۲۱ دسامبر ۲۰۲۶

- [x] آرگومان `device` در مسیرهای آموزش/پیش‌بینی CPU، auto و CUDA را پشتیبانی می‌کند؛ رفتار `auto` و خطای درخواست CUDA در نبود GPU تست‌پذیر شد.
- [x] تست CUDA به‌صورت شرطی اضافه شد؛ در صورت وجود GPU در Runner اجرا می‌شود و در Runner فاقد GPU صریحاً Skip خواهد شد.
- [x] راهنمای `docs/DEEP_LEARNING_BASELINES_V1.4.md` نصب CPU و Wheel سازگار GPU، کنترل `torch.cuda.is_available()` و مرز پذیرش را توضیح می‌دهد.
- [x] Workflow موجود `deep-learning-validation.yml` با تغییر فایل تست PyTorch فعال می‌شود و مسیر CPU را روی GitHub-hosted Ubuntu اجرا می‌کند.
- [ ] GPU واقعی، CUDA Driver/Wheel compatibility و latency/throughput/RAM/VRAM/Power روی Gateway هدف هنوز سخت‌افزاری تأیید نشده است.


## Snapshot پذیرش Commit کد و CI تفکیک‌شده — ۲۱ دسامبر ۲۰۲۶

**Commit بررسی‌شده:** `66158e2f464f6f2c6495433b381d28f9b08f5a0bccdb39f13510c07f2ee45b41`.

- [x] Python CI #50901498685: هفت از هفت Job موفق؛ Unit در Python 3.11 و 3.12 هرکدام ۲۹۸ passed و ۱۷ skipped؛ Ruff موفق. API: ۵۳ passed؛ PostgreSQL: ۲۰؛ TimescaleDB: ۱۵؛ MQTT: ۲۳؛ Redis: ۲ تست موفق.
- [x] Clean OS acceptance #50901498792: چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Deep Learning CPU validation #50901498554: ۹ passed و ۱ skipped؛ Auto Device، CUDA-unavailable guard، آموزش و inference روی CPU با PyTorch موفق‌اند. تست CUDA واقعی به‌دلیل نبود GPU در Runner Skip شد.
- [x] SBOM #50901498611 و Gitleaks #50901498591 موفق؛ Snapshot ممیزی وابستگی‌ها بدون آسیب‌پذیری شناخته‌شده بود و اسکن تاریخچه Secret موفق شد.
- [x] Triggerهای Python CI، پذیرش OS و SBOM بر اساس مسیر تغییرات محدود شدند؛ Benchmark فقط با تغییر Detector/Generator/Evaluation/Benchmark یا تست‌های مرتبط اجرا می‌شود. اسکن Gitleaks روی تمام Pushها فعال مانده است.
- [x] Benchmark ده‌Seedی #50900435715 روی Commit `9050bbd3` پس از تکمیل اجرای پایه و Robustness، اعتبارسنجی Metadata/Leakage و Upload Artifact موفق شد. این Benchmark در Commit `66158e2f` دوباره اجرا نشد، چون Detector، Generator یا کد ارزیابی آن تغییر نکرده بود.

### موانع باقی‌مانده
- [ ] Cross-Dataset/Cross-Device/Cross-Domain با داده واقعی یا عمومی دارای مجوز و Ground Truth مستقل.
- [ ] بهبود FPR، Macro-F1 و Event Recall؛ نتایج مصنوعی فعلی برای ادعای عملکرد صنعتی کافی نیستند.
- [ ] استقرار IdP/MFA/Token lifecycle، TLS/KMS/Vault/HSM، Broker/PKI/ACL، SIEM/WORM و پایش چندWorker در محیط Stage/Production.
- [ ] Backup encryption/off-site، PITR/WAL، DR/RPO/RTO، Load/Scale، Timescale Compression/Retention/Continuous Aggregate.
- [ ] GPU واقعی و پروفایلینگ Gateway؛ CPU نرم‌افزاری CI شده، اما CUDA سخت‌افزاری تأیید نشده است.
- [ ] پذیرش دستی Desktop، بازبینی Word/PowerPoint با Microsoft Office، HIL/Gateway واقعی و تکمیل آموزشی ۱۹ ماژول.
- [ ] فعال‌سازی Branch Protection/Required Checks توسط مدیر مخزن؛ وضعیت API همچنان `protected=false` است.
- [ ] تصمیم مالک درباره مجوز اسناد، تصاویر، فونت‌ها، داده‌ها و Binaryهای ثالث.


## فاز Snapshot/Restore برای Online Detection — ۲۱ دسامبر ۲۰۲۶

- [x] `OnlineSensorIntegrityMonitor.state_dict()` یک Snapshot نسخه‌دار و JSON-safe از Baseline، EWMA، CUSUM و شمارنده‌های هر حسگر صادر می‌کند.
- [x] `load_state_dict()` نسخه و پیکربندی را تطبیق می‌دهد؛ مقادیر متناهی، Scale، CUSUM، شمارنده‌ها و سقف حسگر را اعتبارسنجی می‌کند.
- [x] Restore ابتدا در ساختار موقت اعتبارسنجی می‌شود و فقط پس از موفقیت همهٔ حسگرها State زنده جایگزین می‌شود؛ تست Round-trip و رد Snapshot معیوب/ناسازگار اضافه شد.
- [ ] ذخیره Snapshot در SQLite/Redis/PostgreSQL، قفل و نسخه‌گذاری مشترک Workerها، fan-out، امضای Snapshot و بازیابی توزیع‌شده هنوز پیاده‌سازی نشده است.
- [ ] Consumer واقعی MQTT/HTTP و آزمون بار/Latency/حافظه/توان روی Gateway واقعی باقی است.


## ذخیره فایل محلی و بازیابی اتمیک Online Monitor — ۲۱ دسامبر ۲۰۲۶

- [x] `save_state(path)` Snapshot JSON-safe را در فایل موقت همان پوشه می‌نویسد، flush/fsync می‌کند و با `os.replace` به‌صورت اتمیک منتشر می‌کند.
- [x] قفل فایل هم‌مسیر، عملیات خواندن/نوشتن همان فایل را سریالی می‌کند؛ فایل موقت با مجوز محدود ایجاد می‌شود.
- [x] `load_state(path)` JSON را می‌خواند و از مسیر اعتبارسنجی `load_state_dict` عبور می‌دهد؛ JSON خراب نباید State زنده را تغییر دهد.
- [x] تست‌های ذخیره/بازیابی، تداوم خروجی بعد از Restore، JSON نامعتبر و Timeout نامعتبر افزوده شدند.
- [ ] Snapshot محلی، جایگزین Store مشترک چندWorker، امضای رمزنگاری‌شده، Version/CAS یا Merge State نیست؛ این موارد و آزمون بار/Edge باقی‌اند.


## Snapshot آخرین پذیرش کد و بازیابی Online Monitor — ۲۱ دسامبر ۲۰۲۶

**Commit کد آزموده‌شده:** `c376f49273949267ab585cdf5a5b9115149bffe06c3c579668ec76fae0fe2d2d`.

- [x] Python CI #50904973134: هفت از هفت Job موفق؛ Unit در Python 3.11 و 3.12 هرکدام ۳۱۲ passed و ۱۷ skipped؛ Ruff موفق.
- [x] API Integration: ۵۳ passed؛ PostgreSQL: ۲۰ passed؛ TimescaleDB: ۱۵ passed؛ MQTT Bridge: ۲۳ passed؛ Redis Integration: ۲ passed.
- [x] Clean OS acceptance #50904973099: چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Gitleaks #50904973078: تاریخچه ۶۶۶ Commit و حدود ۱۰٫۸۵ MB اسکن شد؛ بدون Secret یافته‌شده.
- [x] Online Monitor: `state_dict`/`load_state_dict` نسخه‌دار و `save_state`/`load_state` فایل JSON محلی با قفل فایل، فایل موقت، fsync و جایگزینی اتمیک افزوده شد؛ اعتبارسنجی Snapshot قبل از تغییر State زنده انجام می‌شود.
- [x] تست‌های Restore: Round-trip، تداوم Prediction پس از Restore، پیکربندی ناسازگار، State نامعتبر، JSON خراب و Timeout نامعتبر بررسی شدند؛ تمام تست‌ها در دو نسخه Python سبز هستند.
- [x] Benchmark #50902561473 روی Commit `fb610c85`: ۱۸۰ اجرای پایه، ۱۲۶۰ اجرای Robustness، ۱۸ و ۴۲ تجمیع، ۶۰ مقایسه زوجی؛ Validatorهای پوشش/بازآزمایی/عدم‌نشت و Artifact upload موفق.

### محدوده‌ای که هنوز کامل نیست
- [x] State/Checkpoint جریانی در SQLite/PostgreSQL با Migration 0004، CAS و Event Ledger اتمیک پیاده‌سازی و در CI آزموده شد.
- [x] OnlineStreamProcessor و BoundedOnlineStreamConsumer؛ sequence ordering، Replay/Idempotency، restart، CAS conflict retry و Backpressure در تست‌ها پوشش داده شدند.
- [x] اتصال اختیاری به HMAC HTTP API؛ 425/429 retry، 409 replay، HMAC Nonce release برای خطاهای موقت و MQTT QoS1 redelivery در تست API پوشش داده شدند.
- [ ] Broker/Queue توزیع‌شده مرکزی، Reorder Buffer چند Host، fan-out، retention/partition، throughput/latency واقعی و recovery عملیاتی هنوز باز است.
- [ ] Cross-Dataset/Cross-Device/Cross-Domain و داده واقعی مجاز/Ground Truth مستقل.
- [ ] بهبود FPR، Macro-F1 و Event Recall؛ نتایج مصنوعی فعلی برای ادعای عملکرد صنعتی کافی نیستند.
- [ ] IdP/MFA/Token lifecycle، TLS/KMS/Vault/HSM، Broker Production/PKI/ACL، SIEM/WORM.
- [ ] Backup encryption/off-site، PITR/WAL، DR/RPO/RTO، Load/Scale، Timescale Compression/Retention/Continuous Aggregate.
- [ ] CUDA واقعی و پروفایلینگ Gateway؛ CPU نرم‌افزاری CI شده، اما GPU سخت‌افزاری هنوز تأیید نشده است.
- [ ] پذیرش دستی Desktop، بازبینی Word/PowerPoint با Microsoft Office، HIL/Gateway واقعی و تکمیل آموزشی ۱۹ ماژول.
- [ ] Branch protection/Required Checks در تنظیمات GitHub؛ main همچنان `protected=false` است.
- [ ] تصمیم مالک درباره مجوز اسناد، تصاویر، فونت‌ها، داده‌ها و Binaryهای ثالث.


## Snapshot پذیرش Online Monitor در SQLite/PostgreSQL — ۲۱ دسامبر ۲۰۲۶

**آخرین Commit آزموده‌شده:** `24885e8da28348c84e07112495127bdfcedec74920fdebf5a0844222b974e0d3`.

- [x] جدول `online_monitor_states` به SQLite/PostgreSQL و Migration افزایشی `0003_online_monitor_state` اضافه شد.
- [x] `SQLiteStore` و `PostgresStore` API یکسان `save_online_monitor_state` و `load_online_monitor_state` دارند.
- [x] Revision/CAS: Revision صفر فقط Create است؛ Update باید دقیقاً Revision خوانده‌شده را ارائه کند. نویسندهٔ قدیمی با `OnlineMonitorStateConflictError` رد می‌شود.
- [x] SHA-256 payload هنگام Load بررسی می‌شود؛ JSON خراب، Schema Version ناسازگار، ID نامعتبر و مقدار غیرمتناهی پذیرفته نمی‌شود.
- [x] Migration `0003` برای PostgreSQL و SQLite؛ تست Upgrade/Downgrade/Re-upgrade و حفظ داده‌های قبلی.
- [x] نقش `iot_integrity_app` فقط SELECT/INSERT و UPDATE محدود به `schema_version`، `revision`، `state_json`، `state_sha256` و `updated_at` دارد؛ `monitor_id` قابل تغییر نیست. برای اعمال این grant، `postgresql_roles.sql` باید پس از Migration اجرا شود.
- [x] Python CI #50911040835: هفت از هفت Job موفق؛ Unit در Python 3.11/3.12 هرکدام ۳۲۰ passed و ۱۷ skipped؛ API ۵۳، PostgreSQL ۲۱، TimescaleDB ۱۵، MQTT ۲۳ و Redis دو تست موفق؛ Ruff سبز.
- [x] Clean OS #50911040750: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Gitleaks #50911040891 موفق.
- [x] Benchmark #50902561473 آخرین اجرای کامل ده‌Seedی است: ۱۸۰ اجرای پایه و ۱۲۶۰ Robustness؛ روی Commit `fb610c85` اجرا شد.

### مرزهای باقی‌مانده این قابلیت
- [ ] CAS از بازنویسی State نسخهٔ قدیمی جلوگیری می‌کند؛ Eventهای دو Worker را Merge نمی‌کند. Worker بازنده باید Snapshot تازه بخواند و منطق Reconciliation/Replay را در لایهٔ Stream اجرا کند.
- [ ] تشخیص Sequence gap، replay/out-of-order، Consumer واقعی MQTT/HTTP، Backpressure و Recovery توزیع‌شده هنوز بسته نشده است.
- [ ] Backup encryption/off-site، PITR/WAL، DR/RPO/RTO، Load/Scale و عملیات نگهداری PostgreSQL/Timescale در Production نیازمند آزمون است.


## Snapshot پذیرش CAS هم‌زمان در SQLite/PostgreSQL — ۲۱ دسامبر ۲۰۲۶

**Commit آزموده‌شده:** `aaffe337b85e184baa9b7caeda0ceeb14970559bdcd3993a6881a52f573e22c2`.

- [x] تست CAS هم‌زمان SQLite: دو Thread با Revision=1 به‌صورت هم‌زمان می‌نویسند؛ دقیقاً یک Save موفق و یک `OnlineMonitorStateConflictError` رخ می‌دهد.
- [x] تست CAS هم‌زمان PostgreSQL: دو اتصال مستقل با Revision=1 رقابت می‌کنند؛ دقیقاً یک Save موفق و یک Conflict ثبت می‌شود.
- [x] Python CI #50913089133: هفت از هفت Job موفق؛ Unit در Python 3.11 و 3.12 هرکدام ۳۲۱ passed و ۱۷ skipped؛ Ruff موفق.
- [x] PostgreSQL integration: ۲۲ passed؛ شامل Migration 0003، role runtime، ذخیره State، CAS متوالی و رقابت هم‌زمان.
- [x] API: ۵۳ passed؛ TimescaleDB: ۱۵ passed؛ MQTT Bridge: ۲۳ passed؛ Redis: ۲ passed.
- [x] Clean OS acceptance #50913089210: چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Gitleaks #50913089344 موفق.

### محدودیت CAS
CAS فقط جلوی overwrite یک Revision قدیمی را می‌گیرد. Eventهای دو Worker را با ترتیب زمانی Merge نمی‌کند؛ بعد از Conflict باید Snapshot جدید خوانده و Eventها طبق سیاست ترتیب/Replay در لایه Stream دوباره اعمال شوند. این Reconciliation هنوز پیاده‌سازی نشده است.


## Cross-Domain evaluation harness و CLI — ۲۱ دسامبر ۲۰۲۶

**Commit کد آزموده‌شده:** `a04313fc0bc3bc361a9cf07f85264cec9c9c0f004c42cd6f3038a5f4e2e20716`.

- [x] `run_cross_domain_online_evaluation` مرجع سالم مبدأ را به‌عنوان تنها ورودی Fit می‌گیرد؛ Measurement مقصد و Ground Truth مقصد فایل/جدول جدا دارند.
- [x] نگاشت کامل و صریح حسگر مقصد به حسگر مرجع مبدأ اجباری است؛ IDها و Domainهای Dataset باید متفاوت باشند.
- [x] Measurement مقصد نباید Label/Attack Event/Original Value داشته باشد؛ تابع این فیلدهای Ground Truth را در مسیر Prediction رد می‌کند.
- [x] Predictionها قبل از Join کردن Ground Truth ساخته می‌شوند؛ تغییر Label مقصد نباید Prediction SHA-256 را تغییر دهد.
- [x] Point و Event metrics، تعداد Scored/Unscored، نگاشت Sensor، SHA-256 داده/Prediction ثبت می‌شوند.
- [x] CLI `iot-integrity cross-domain-evaluate` سه CSV جدا و Mapping JSON را می‌گیرد و گزارش JSON با Hash فایل‌های خام می‌سازد.
- [x] هشت تست Cross-Domain، شامل CLI end-to-end و leakage checks، در Python CI سبز شدند.
- [x] Python CI #50917473961: هفت از هفت Job موفق؛ Python 3.11/3.12 هرکدام ۳۳۰ passed و ۱۷ skipped؛ API ۵۳، PostgreSQL ۲۲، TimescaleDB ۱۵، MQTT ۲۳، Redis ۲ تست؛ Ruff موفق.
- [x] Clean OS #50917473932: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Gitleaks #50917473933 موفق.
- [ ] هنوز Dataset مستقل خارجی با مجوز/استناد/Hash دریافت و اجرا نشده است. Fixture تست مصنوعی است و نتیجهٔ پژوهشی Cross-Domain محسوب نمی‌شود.

### نیازهای لازم برای بستن واقعی Cross-Domain
- [ ] دریافت فایل‌های نسخه‌دار از منبع رسمی، کنترل شرایط مجوز، ثبت DOI/License/Hash و تهیه Data Card.
- [ ] تبدیل داده به قرارداد سه‌فایلی source healthy reference، target measurements و target ground truth بدون leakage.
- [ ] تعریف و تأیید نگاشت معنایی حسگر و واحدها؛ مستندسازی preprocessing فقط روی مبدأ/Train.
- [ ] اجرای حداقل source→target و target→source، گزارش Macro-F1، FPR، Event F1، false alarms/sensor-hour و detection delay؛ نگهداری artifact و خطاهای هر کلاس/حسگر.
- [ ] اجرای چند dataset/device و CI مستقل یا Artifact خارج از مخزن؛ تا آن زمان ID 124 ماتریس Pending می‌ماند.


## Snapshot پذیرش سه محور پژوهشی/جریانی — Commit 6e7c4dc — ۲۱ دسامبر ۲۰۲۶

### محور ۱ — داده واقعی و Cross-Domain
- [x] DOI اشتباه PIADE به 10.5281/zenodo.7071747 اصلاح شد.
- [x] Adapter Cross-Device و فرمان مستقیم iot-integrity piade-evaluate اضافه شد؛ خروجی شامل سه ورودی مجزا، policy برچسب عملیاتی، Hash و Point/Event metrics است.
- [x] تست CLI روی Fixture مصنوعی سبز است و Ground Truth از مسیر Fit/Prediction جدا می‌ماند.
- [ ] فایل خام رسمی PIADE در این محیط دریافت و اجرا نشده است؛ هیچ معیار تجربی واقعی گزارش نشده. PIADE، برچسب حمله سایبری ندارد و برای اختلال عملیاتی است.
- [ ] برای بستن محور: اجرای داده خام مجاز، بررسی واحد/نگاشت کانال‌ها و ثبت گزارش واقعی، سپس چند جفت ماشین و Dataset مستقل.

### محور ۲ — کیفیت مدل
- [x] Ensemble وزن‌دار، جست‌وجوی آستانه Youden-J فقط روی Calibration، Max FPR/Min Recall، fail-closed در قیود غیرقابل‌تحقق و گزارش معیارهای Calibration اضافه شد.
- [x] آزمون‌های محدودیت FPR/Recall، داده نامعتبر، مدل‌های فاقد utility و عدم نشت برچسب از Prediction سبز هستند.
- [ ] مدل‌ها روی داده واقعی/مستقل دوباره آموزش و تنظیم نشده‌اند؛ Score normalization، calibration cross-device/time، ablation، SHAP و اثبات کاهش FPR/افزایش Macro-F1 روی Holdout واقعی باز است.

### محور ۳ — Streaming و چندWorker
- [x] Migration 0004 و جدول‌های stream state/event روی SQLite/PostgreSQL.
- [x] State+Ledger در یک Transaction با CAS؛ Device sequence، idempotent replay، gap detection، restart و concurrent exact delivery.
- [x] صف bounded، backpressure و اتصال HMAC HTTP؛ MQTT bridge از همان مسیر HTTP استفاده می‌کند.
- [x] HMAC nonce release برای 425/429/503 پیش از ذخیره Measurement؛ retry همان پیام با همان Nonce پس از رفع Gap در تست API سبز است.
- [x] PostgreSQL runtime grants/Migration؛ CI کامل Python 3.11/3.12، API، PostgreSQL، Timescale، MQTT، Redis، Windows/Ubuntu و Gitleaks موفق.
- [x] Queue مرکزی Redis Streams و Transactional Outbox با API/Dispatcher/Detection Worker، بازیابی Pending و آزمون E2E واقعی SQLite→Redis→Detector، رقابت Lease PostgreSQL و Runtime least-privilege روی CI پیاده‌سازی و آزموده شده است؛ [ ] Reorder Buffer اختصاصی چند Host، Redis/Broker Production با PKI/ACL/HA، retention/partition Ledger/DLQ، stress/load، p50/p95 latency و HIL/Gateway profiling هنوز باز هستند.

### آخرین شواهد
- Python CI #51008674128: ۷/۷؛ هر دو Python 3.11 و 3.12 هرکدام 353 passed و 17 skipped؛ API 56، PostgreSQL 22، Timescale 15، MQTT 23، Redis 3؛ Ruff موفق.
- Clean OS #51008674178: چهار Runner Windows/Ubuntu × Python 3.11/3.12.
- Gitleaks #51008674118 موفق.
- **نتیجه:** کد قابل‌آزمون و CI سبز است؛ محورهای ۱ و ۲ از نظر empirical، و محور ۳ از نظر Production/Distributed deployment هنوز تکمیل نهایی ندارند.


## Snapshot اجرای پروژه و پردازشگر Redis Streams — ۲۲ دسامبر ۲۰۲۶

### تغییرات نرم‌افزاری Commit و Push شده روی main

- [x] صف مشترک Redis Streams در `src/iot_sensor_integrity/ingestion/redis_stream.py` با ظرفیت محدود، Consumer Group، XREADGROUP، XAUTOCLAIM، ACK/XDEL و Dead-Letter Stream.
- [x] پردازشگر Worker مستقل با نگهداری Pendingها، Retry پس از خطاهای موقت و بازیابی پس از توقف پردازه.
- [x] اصلاح ترتیب Dead-Letter: ابتدا انتشار در DLQ و سپس ACK پیام اصلی؛ آزمون شکست نوشتن DLQ کنترل می‌کند که پیام اصلی Pending باقی بماند.
- [x] API دریافت احرازشده از طریق `online_queue` یا `IOT_ONLINE_QUEUE_ENABLED=true` به صف مشترک متصل شد؛ در صورت پرشدن صف یا خطای موقت، پاسخ 429/503 و Retry-safe nonce اعمال می‌شود.
- [x] فرمان `iot-integrity-online-register` برای ثبت Calibration سالم هر دستگاه و فرمان `iot-integrity-online-worker` برای اجرای Worker مستقل افزوده شدند.
- [x] تنظیم Detector از طریق `IOT_ONLINE_DETECTOR_CONFIG_JSON` به‌صورت سخت‌گیرانه اعتبارسنجی می‌شود؛ فایل Calibration نیز از نظر تعداد نمونه، نوع عددی، مقدار متناهی و SHA-256 بررسی می‌شود.
- [x] تست‌های API/Redis برای انتشار موفق، nonce retry، ظرفیت صف، DLQ، شکست DLQ، Replay پس از Commit پیش از ACK، Sequence Gap و بازیابی پیام افزوده شدند.
- [x] راهنمای عملیاتی در `docs/DISTRIBUTED_ONLINE_WORKER_FA.md` و لینک‌های README ثبت شد.

### شواهد CI

- **کد آزموده‌شده:** Commit `02ec90ec200951c61774f0134067f9e077a7be55aeff0fee101d26bafffb8963`.
- Python CI #51040555011: هفت Job موفق؛ Python 3.11 و 3.12 هرکدام ۳۶۱ passed و ۱۸ skipped؛ API ۶۰ passed؛ PostgreSQL ۲۲ passed؛ TimescaleDB ۱۵ passed؛ MQTT ۲۳ passed؛ Redis ۹ passed؛ Ruff در همه Jobها موفق.
- Clean OS acceptance #51040555368: چهار از چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51040851288 روی Commit مستندات `8dde136b4baadce1a39052ab9ccf09d4fb024611d592cb8daa361d79ae450252` موفق.
- Supply-chain audit #51040554866: CycloneDX 1.6 با ۷۲ مؤلفه، ۷۱ وابستگی ثالث و یک یافته خام؛ یک VEX محدود برای Pillow 13.0.0/CVE-2026-137940 پذیرفته شد و یافته تأییدنشده صفر ماند.

### مرزهای علمی و عملیاتی باقی‌مانده

- [ ] Redis/Broker Production با ACL/TLS، persistence، replication/failover و HA واقعی.
- [ ] Reorder Buffer و ترتیب تضمین‌شده بین چند میزبان مستقل؛ رفتار Sequence Gap در این نسخه با Pending و Retry/AUTOCLAIM مدیریت می‌شود، نه با Buffer توزیع‌شده اختصاصی.
- [x] Transactional Outbox برای ثبت اتمیک Measurement/Audit/پیام قابل انتشار در PostgreSQL با Migration 0005، Dispatcher Lease-based، Retry و آزمون PostgreSQL/Redis پیاده‌سازی شد؛ انتشار Redis همچنان at-least-once است و Crash پس از XADD پیش از Mark Published می‌تواند پیام تکراری بسازد، درحالی‌که Replay Ledger از تغییر دوباره State Detector جلوگیری می‌کند.
- [x] فرمان Owner-only با Retention اجباری برای پاک‌سازی صرفاً Outboxهای published قدیمی اضافه و تست شد؛ [ ] Retention/partition/archive دفتر Replay و Dead-Letter، زمان‌بندی عملیاتی Job، پایش رشد و سیاست نگهداری تأییدشده هنوز باز هستند.
- [ ] آزمون بار و مقیاس چندWorker؛ throughput، latency p50/p95، concurrency، failover و recovery در Stage واقعی.
- [ ] پروفایل CPU/RAM/Power و HIL روی Gateway واقعی.
- [ ] دریافت و اجرای دیتاست مستقل دارای مجوز و Ground Truth مرتبط با دستکاری حسگر؛ اجرای واقعی PIADE یا داده میدانی هنوز انجام نشده است.
- [ ] بهبود مدل، calibration و گزارش Macro-F1/FPR/Event Recall روی Holdout مستقل و چنددستگاهی.
- [ ] IdP/MFA/Token lifecycle، KMS/Vault/HSM، SIEM/WORM و تصمیم مجوز مالک برای دارایی‌های ثالث همچنان نیازمند محیط و تصمیم بیرونی‌اند.

### وضعیت VEX و وابستگی Pillow

یک یافته خام برای Pillow 13.0.0/CVE-2026-137940 باقی است؛ خود وابستگی وصله نشده است. VEX فقط مسیرهای اجرایی فعلی مخزن را پوشش می‌دهد: برنامه در `src/` و `dashboard/` از ImageMath استفاده نمی‌کند و سازنده‌های بسته در `docs/releases/*/source/` فقط از Image/ImageDraw/ImageFont برای QA contact sheet استفاده می‌کنند. Workflow زنجیره تأمین اکنون همه Python sourceهای این سه مسیر را برای واردسازی یا فراخوانی ImageMath اسکن می‌کند و با تغییر دامنه، ممیزی را Fail می‌کند. یافته هنوز در SBOM/هشدار توسعه قابل مشاهده است؛ VEX مجوز استفاده عمومی از Pillow یا TIFF/ImageMath نیست و در ۵ ژانویه ۲۰۲۷ منقضی می‌شود.


## Snapshot نهایی مسیر Streaming با Transactional Outbox — Commit 43aa49a5 — ۲۲ دسامبر ۲۰۲۶

### موارد پیاده‌سازی و پوش‌شده

- [x] Migration 0005_online_event_outbox برای SQLite و PostgreSQL؛ Outbox با وضعیت‌های pending/leased/published، زمان Lease، مالک Lease، شمار تلاش، زمان انتشار و آخرین خطا.
- [x] SQLiteStore و PostgresStore: ذخیره Measurement + Security Audit + Outbox Envelope در یک تراکنش؛ Claim امن و انقضای Lease؛ Mark Published؛ Release برای Retry؛ شمارش وضعیت‌ها و حذف فقط ردیف‌های published قدیمی.
- [x] Runtime role مجوز SELECT/INSERT و UPDATE محدود به ستون‌های وضعیت Outbox دارد؛ UPDATE payload و identity قابل انجام نیست و DELETE مجاز نیست.
- [x] API در حالت IOT_ONLINE_QUEUE_ENABLED=true فقط به PostgreSQL Outbox می‌نویسد؛ Redis از Process API جدا شده است. پاسخ outbox_committed به معنی ثبت پایدار در DB است، نه تشخیص/انتشار نهایی.
- [x] Worker مستقل ابتدا Outbox را Lease، سپس با XADD منتشر، و بعد DB row را published می‌کند؛ در شکست Redis Lease آزاد می‌شود و در Crash پنجره XADD/Mark احتمال Duplicate at-least-once باقی می‌ماند.
- [x] Detection Consumer با Redis Streams Consumer Group، Pending Entries، XAUTOCLAIM، Sequence Gap Retry، Dead-Letter و ACK پس از State+Replay commit کار می‌کند.
- [x] Nonce همان پیام پس از شکست موقت تراکنش DB آزاد می‌شود تا دستگاه/MQTT بتواند با همان امضا/Nonce Retry کند.
- [x] فرمان iot-integrity-online-outbox-prune --retention-days N فقط Outboxهای published قدیمی را با IOT_POSTGRES_MIGRATION_URL پاک می‌کند؛ Runtime Role مجوز حذف ندارد و Pending/Leased هرگز prune نمی‌شوند.
- [x] راهنمای docs/DISTRIBUTED_ONLINE_WORKER_FA.md و README/Acceptance/Report همگام شدند.

### شواهد CI روی Commit 43aa49a5

- Python CI #51061240782: هفت Job اصلی موفق؛ Unit در Python 3.11 و 3.12 هرکدام ۳۷۰ passed و ۱۸ skipped؛ API ۶۲ passed؛ PostgreSQL ۲۳؛ TimescaleDB ۱۵؛ MQTT ۲۳؛ Redis ۹؛ Ruff در همه Jobها موفق.
- Clean OS #51061240799: چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51061240660 موفق.
- Supply-chain #51061240690: CycloneDX 1.6 با ۷۲ مؤلفه؛ ۷۱ وابستگی ثالث؛ یک یافته خام Pillow 13.0.0/CVE-2026-137940 با VEX محدود به مسیر فعلی، صفر یافته تأییدنشده.
- Dashboard smoke #51061240749: هفت تست موفق.

### عملیات لازم پیش از Production

- [ ] IOT_POSTGRES_MIGRATION_URL برای Migration و Job پاک‌سازی؛ IOT_POSTGRES_URL برای API/Worker Runtime؛ جداسازی Secretها و Rotation سازمانی.
- [ ] زمان‌بندی تأییدشده برای iot-integrity-online-outbox-prune؛ انتخاب retention بر اساس Audit policy؛ پایش سن Outboxهای pending/leased و alert روی backlog.
- [ ] Redis ACL/TLS، persistence، replication/failover، HA، Backup/DR، restore drill و retention واقعی DLQ/Replay Ledger.
- [ ] آزمون بار چندWorker و اندازه‌گیری throughput/latency p50/p95، contention Lease، Crash/failover و recovery روی Stage.
- [ ] PIADE خام با مجوز و Dataset مستقل Cross-Domain؛ Fixture آزمون فعلی را نمی‌توان نتیجه تجربی دانست.
- [ ] Holdout مستقل برای کالیبراسیون و ارزیابی مدل؛ Macro-F1/FPR/Event Recall، latency و drift در چند Device/Plant.
- [ ] HIL/Gateway واقعی، CPU/RAM/Power، GPU واقعی و پذیرش دستی Office/Desktop.
- [ ] تصمیم مجوز مالک برای دارایی‌های ثالث، Branch Protection/Required Checks، KMS/Vault/HSM، SIEM/WORM و سیاست DR/retention سازمانی.

### مرز تضمین

Transactional Outbox تضمین می‌کند که اگر PostgreSQL تراکنش Measurement/Audit را Commit کرد، پیام قابل انتشار نیز در DB وجود دارد. Redis delivery همچنان at-least-once است؛ در صورت توقف پس از XADD و پیش از Mark Published، پیام ممکن است دوباره منتشر شود. Replay Ledger از اجرای دوباره تغییر State Detector جلوگیری می‌کند؛ ادعای exactly-once شبکه‌ای یا حذف کامل رکورد خام تکراری مطرح نیست.


## تکمیل آزمون‌های انتهابه‌انتها و تطبیق ماتریس — Commit 7fe13b8d — ۲۲ دسامبر ۲۰۲۶

- [x] آزمون واقعی Redis + SQLite Outbox + Detection Worker: ثبت Measurement/Outbox، انتشار به Redis، جلوگیری از انتشار دوباره پس از published، پردازش Event، ثبت Replay Ledger و ACK؛ پس از پردازش صف و Pending هر دو خالی‌اند.
- [x] آزمون PostgreSQL برای دو Dispatcher هم‌زمان: دقیقاً یک Worker Lease را می‌گیرد؛ پس از انقضا Worker دوم Reclaim می‌کند؛ Worker قدیمی نمی‌تواند Outbox را published علامت بزند.
- [x] آزمون Runtime Role روی PostgreSQL: Runtime می‌تواند Outbox را درج/Claim/Published کند؛ UPDATE payload و DELETE مجاز نیست.
- [x] Python CI #51063594834: هر Python 3.11/3.12 برابر ۳۷۰ passed و ۱۸ skipped؛ API ۶۲، PostgreSQL ۲۴، TimescaleDB ۱۵، MQTT ۲۳، Redis ۱۰؛ Ruff موفق.
- [x] Clean OS #51063594931: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Gitleaks #51063594859 موفق.
- [ ] پذیرش Production هنوز شامل Redis HA/PKI/ACL/TLS، Backup/DR، مانیتورینگ backlog، retention عملیاتی، load/latency/failover و HIL/Gateway است.


## فاز پایش عملیاتی Outbox و Redis Streams — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی و Commit/Push روی main

- [x] فرمان read-only با نام `iot-integrity-online-status` برای Snapshot JSON از Outbox، Redis Stream، Consumer Group، Pending entries، pending consumers، group lag و Dead-Letter.
- [x] آستانه‌های اختیاری برای Outbox pending/leased، سن قدیمی‌ترین Pending، تعداد Leaseهای منقضی، Redis Pending و DLQ؛ Exit Code برابر ۲ در حالت degraded.
- [x] وضعیت Stream یا Consumer Group ناموجود بدون ساخت Consumer Group، مصرف پیام، ACK یا حذف داده گزارش می‌شود.
- [x] SQLiteStore و PostgresStore اکنون سن قدیمی‌ترین Outboxهای Pending/Leased و شمار Leaseهای منقضی را ارائه می‌کنند.
- [x] تست‌های واحد برای thresholdها، Consumer Group ناموجود و سن/Lease؛ تست Integration واقعی Redis برای Pending/DLQ؛ تست Integration PostgreSQL برای سن و Lease منقضی اضافه شده‌اند.
- [x] راهنمای `docs/DISTRIBUTED_ONLINE_WORKER_FA.md` و README به‌روز شده‌اند.

### شواهد نهایی CI

- Commit نهایی کد/تست این فاز: `dfc818fbdab94fc32bb922d6ba27a2d02100fa8aa056893560027027d98ed1f6`.
- Python CI #51096529391: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **۳۹۵ passed و ۱۸ skipped**؛ API **۶۲ passed**؛ PostgreSQL **۲۵ passed**؛ TimescaleDB **۱۵ passed**؛ MQTT **۲۳ passed**؛ Redis **۱۲ passed**؛ Ruff در تمام Jobها موفق.
- Clean OS acceptance #51096529352: **۴/۴ Runner** مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51096529403 و Supply-chain audit #51096529436 موفق.
- SBOM از نوع CycloneDX 1.6 با ۷۲ مؤلفه تولید شد؛ یک یافته خام Pillow 13.0.0/CVE-2026-137940، یک ارزیابی VEX محدود به همان نسخه/مسیر جاری و صفر یافته تأییدنشده. VEX وصله‌کردن Pillow نیست و در ۵ ژانویه ۲۰۲۷ منقضی می‌شود.


### محدودیت‌ها و ادامه کار

- ابزار فعلی Snapshot CLI است؛ Prometheus exporter، push gateway، ارسال اعلان یا SIEM integration پیاده‌سازی نشده است.
- Thresholdها به‌صورت پیش‌فرض تحمیل نمی‌شوند؛ مقدار عملیاتی باید از SLO، نرخ ورود، ظرفیت و RTO استقرار تعیین شود.
- Redis ACL/TLS/HA/Backup/DR، retention دفتر Replay و DLQ، load/failover واقعی، alert routing مرکزی و HIL/Gateway همچنان نیازمند محیط پذیرش هدف‌اند.


## فاز توضیح محلی نمونه برای مدل‌های حسگر — ۲۲ دسامبر ۲۰۲۶

- [x] تابع `local_feature_ablation` به `iot_sensor_integrity.explainability` اضافه شد؛ هر ویژگی به‌صورت مستقل با میانه داده سالم Reference جایگزین و اختلاف Score مدل برای یک نمونه ثبت می‌شود.
- [x] خروجی شامل مقدار مشاهده‌شده، میانه مرجع، Score اصلی، Score پس از Ablation، تغییر علامت‌دار و قدرمطلق تغییر است؛ ورودی‌ها بدون تغییر می‌مانند.
- [x] مدل‌agnostic است؛ برای classifier باید تابع امتیاز عددی مانند احتمال کلاس هدف از `predict_proba` داده شود.
- [x] ۹ حالت آزمون واحد برای جهت تغییر Score، رتبه‌بندی، تکرارپذیری، ورودی/Prediction نامعتبر و عدم تغییر Reference/Instance اضافه شد.
- [x] راهنمای Explainability، README و ردیف SW-06/الزام ۱۱۳ به‌روز شدند.
- [x] Python CI #51096529391 روی Commit کد/تست `dfc818f` سبز است؛ ۹ تست مربوط به توضیح محلی در مجموعه Unit هر دو Python 3.11/3.12 اجرا و پذیرفته شده‌اند (۳۹۵ passed/۱۸ skipped برای کل مجموعه).
- [ ] SHAP/Shapley، Counterfactual معتبر با قیود فیزیکی، تعامل ویژگی‌ها و Benchmark وفاداری/پایداری توضیح همچنان باز هستند؛ Feature Ablation ادعای معادل‌بودن با آن‌ها ندارد.


## Snapshot نهایی فاز پایش عملیاتی و توضیح محلی — ۲۲ دسامبر ۲۰۲۶

### شواهد کد و CI

- کد آزموده‌شده: `dfc818fbdab94fc32bb922d6ba27a2d02100fa8aa056893560027027d98ed1f6`.
- Commit مستندات پذیرش: `03dd5df835105c5e9a80a186bcd163ef0edf7d5b1926fb67c113ca527e3ed408`. تغییرات این Commit فقط مستندات پذیرش است؛ شواهد CI روی SHA کد جداگانه ثبت شده است.
- Python CI #51096529391: هفت از هفت Job موفق. Unit در Python 3.11 و 3.12 هرکدام ۳۹۵ passed و ۱۸ skipped؛ API ۶۲؛ PostgreSQL ۲۵؛ TimescaleDB ۱۵؛ MQTT ۲۳؛ Redis ۱۲؛ Ruff موفق.
- Clean OS #51096529352 چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51096529403 موفق؛ Software supply-chain #51096529436 موفق.

### مرزهای باز و کارهای خارج از CI

- فرمان وضعیت فعلی Snapshot CLI است؛ Prometheus exporter، push gateway، ارسال اعلان، OpenTelemetry/SIEM و Alert Routing پیاده‌سازی نشده‌اند.
- Redis ACL/TLS، persistence/replication/HA، Backup/DR، retention/partition دفتر Replay و DLQ، Job زمان‌بندی‌شده prune و آزمون بار/latency/failover چندمیزبانه هنوز به محیط Stage/Production نیاز دارند.
- توضیح محلی Feature Ablation یک perturbation تک‌ویژگی نسبت به میانه Reference سالم است؛ SHAP/Shapley، Counterfactual با قید فیزیکی، fidelity/stability benchmark و تحلیل interaction همچنان بازند.
- داده واقعی مستقل دارای مجوز، ارزیابی Cross-Domain/PIADE خام، calibration و Holdout چنددستگاهی، Gateway/HIL و GPU واقعی همچنان نیازمند داده و سخت‌افزار بیرونی‌اند.
- Branch protection/Required checks، KMS/Vault/HSM، IdP/MFA، SIEM/WORM، تصمیم مجوز مالک برای دارایی‌های ثالث و عملیات DR/retention سازمانی همچنان نیازمند دسترسی یا تصمیم مالک مخزن/محیط عملیاتی هستند.

**نتیجه:** پایش read-only و توضیح محلی به کد مخزن افزوده شده و CI/OS/Secret/SBOM روی SHA کد مشخص موفق است؛ این وضعیت معادل تکمیل کل ۱۷۱ الزام یا پذیرش Production/پژوهشی نیست.

## فاز رجیستری Immutable دیتاست، Metadata و CLI — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی و Commit/Push روی main

- [x] `DatasetArtifactRegistry` در `src/iot_sensor_integrity/registry/dataset_registry.py` اضافه شد؛ فایل Dataset در مسیر content-addressed مبتنی بر SHA-256 ذخیره می‌شود و Index JSON با نوشتن اتمیک و FileLock بین‌پردازه‌ای مدیریت می‌شود.
- [x] نسخه‌های Dataset immutable هستند: ثبت دوبارهٔ همان ID/Version با Bytes و Metadata یکسان idempotent است؛ تغییر محتوا یا Metadata همان نسخه رد می‌شود.
- [x] Verify مسیر، اندازه و SHA-256؛ تشخیص فایل دست‌کاری‌شده و orphan خراب؛ اعتبارسنجی data_origin، License، rights flag، DOI/Citation، row_count و columns اضافه شد.
- [x] رجیستری Dataset در Index، Lock و Artifact path از `ModelArtifactRegistry` جدا شده است؛ آزمون اشتراک یک root بین دو رجیستری و Verify مستقل هر دو سبز است.
- [x] CLI `iot-integrity-datasets` با فرمان‌های `register`، `list`، `show` و `verify` اضافه شد؛ JSON output و Exit Code غیرصفر برای خطا/خرابی دارد.
- [x] Metadata Template، راهنمای Dataset Profile، README، ماتریس ۱۷۱ الزام و Final Acceptance به‌روز شدند.
- [x] تست‌های رجیستری برای idempotency، immutability، hash/tamper/orphan، metadata invalid، process concurrency، model-registry co-location و چهار عملیات CLI اضافه شدند.

### شواهد نهایی CI

- **Commit کد/تست آزموده‌شده:** `d45e789f936de6115ef470330ade92da4558cf58cfa3123e37831637d174db0e`.
- Python CI #51099173036: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **۴۱۷ passed و ۱۸ skipped**؛ API **۶۲ passed**؛ PostgreSQL **۲۵ passed**؛ TimescaleDB **۱۵ passed**؛ MQTT **۲۳ passed**؛ Redis **۱۲ passed**؛ Ruff در همه Jobها موفق.
- Clean OS acceptance #51099173147: **۴/۴ Runner** مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51099173198 موفق.
- Supply-chain audit #51098984872 روی Commit اجرایی `6ec424ec`، شامل کد رجیستری/CLI پیش از اصلاح صرفاً تستی `d45e789`: CycloneDX 1.6 با ۷۲ مؤلفه؛ یک یافته خام Pillow 13.0.0/CVE-2026-137940؛ یک ارزیابی VEX محدود و صفر یافته تأییدنشده.
- Commitهای مستندات پذیرش پس از CI: `705c50535f2880054f42f73c3ddb476fe20e256af33a2cde7007ef7c5cc65a2b` و `85045363f5ce5b6b1080afd77f7dfc36bc20b8d70834713f1b5064d43423ddcc`؛ این دو Commit فقط اسناد پذیرش را تغییر می‌دهند و SHA اجرای CI کد را عوض نمی‌کنند.

### محدودیت‌ها و کارهای باز

- رجیستری فعلی محلی است و FileLock آن فقط پردازه‌های همکار روی همان فایل‌سیستم را هماهنگ می‌کند؛ سرویس مرکزی چندمیزبانه، Object Storage، قفل توزیع‌شده، backup/encryption/retention و امضای Manifest هنوز پیاده‌سازی نشده‌اند.
- `usage_rights_verified` فقط Metadata اظهارشده توسط ثبت‌کننده است؛ ابزار License، Terms، DOI، Citation یا حقوق بازتوزیع را مستقلاً تأیید نمی‌کند.
- هیچ Dataset خارجی تازه‌ای در این فاز دانلود/ثبت یا از نظر مجوز بازبینی نشده است؛ DATA-04 تا بررسی منبع و License واقعی Blocked می‌ماند.
- Dataset Card کامل، schema/units/labels validation و Data Quality Report برای هر Dataset Version هنوز تکمیل نشده‌اند؛ ردیف‌های ۴۷، ۴۹، ۱۰۸ و ۱۳۰ ماتریس همچنان Partial هستند.
- VEX مربوط به Pillow 13.0.0 وصله‌شدن خود وابستگی نیست و طبق سیاست فعلی در ۵ ژانویه ۲۰۲۷ منقضی می‌شود.

**نتیجه:** نسخه‌بندی محلی، integrity verification و CLI رجیستری Dataset کدنویسی و روی Windows/Ubuntu و Python 3.11/3.12 آزموده شده‌اند؛ این فاز پذیرش کامل داده‌های واقعی/مجاز یا رجیستری توزیع‌شده را ادعا نمی‌کند.


## فاز Prometheus Exporter برای پایش برخط — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی Commit/Push شده

- [x] ماژول `iot_sensor_integrity.ingestion.prometheus_exporter` و فرمان `iot-integrity-online-exporter` اضافه شد؛ برای جمع‌آوری Outbox/Redis از PostgreSQL Runtime و Redis استفاده می‌کند.
- [x] خروجی Prometheus text exposition نسخه 0.0.4؛ HELP/TYPE یکتا برای هر Metric؛ سن Outbox، Pending/Leased/Published، Lease منقضی، Stream length، Redis Pending/lag، Consumer count و DLQ.
- [x] Refresh مستقل از HTTP Scrape با Cache thread-safe؛ خطای Poll آخر را به `iot_online_exporter_scrape_success=0` و `/healthz=503` تبدیل می‌کند و خطای اتصال/Secret را در Metric/HTTP body افشا نمی‌کند.
- [x] Endpointهای `/metrics` و `/healthz`؛ مسیرهای دیگر 404؛ Bearer با مقایسه constant-time؛ Bind پیش‌فرض 127.0.0.1؛ Bind غیرمحلی نیازمند Token حداقل ۳۲ نویسه؛ پشتیبانی از IPv6 loopback.
- [x] هیچ device_id، sensor_id، URL پایگاه داده یا credential در Labels/Metric/HTTP خروجی قرار نمی‌گیرد.
- [x] تست‌های exposition، cache failure، Redis/PostgreSQL collection با Fakeها، HTTP auth/status/health و policy مربوط به Bind اضافه شده‌اند.
- [x] README، ماتریس ۱۷۱ الزام و راهنمای Worker برای استقرار و نمونه Prometheus scrape config به‌روز شدند.

### شواهد در انتظار

- کد Exporter و تست‌ها در Commitهای `1563881d`، `67d717a4`، `c7ab1881`، `0b0115dd` و `03e4a401` قرار دارند.
- Workflowهای Python CI، Clean OS و Gitleaks پس از این تغییرات هنوز باید روی SHA نهایی اجرا و تأیید شوند؛ تا آن زمان این فاز را PASS نهایی تلقی نمی‌کنیم.

### مرزها

- Exporter فقط زیرساخت Outbox/Redis را مانیتور می‌کند؛ Metricهای مدل، PSI/Drift، performance مدل یا snapshot history را جمع‌آوری نمی‌کند.
- Exporter خودش Prometheus/Alertmanager/Grafana/SIEM را نصب نمی‌کند و Alert rule تعریف‌شدهٔ سازمان را جایگزین نمی‌کند.
- Token از محیط خوانده می‌شود؛ برای Bind غیرمحلی TLS از طریق Reverse Proxy یا شبکه خصوصی و Firewall الزامی است. Bearer روی HTTP رمزنگاری مسیر را تأمین نمی‌کند.
- Redis ACL/TLS/HA/Backup/DR، load/failover چندمیزبانه، Gateway/HIL، داده Cross-Domain واقعی و مدل Holdout مستقل همچنان به زیرساخت/داده بیرونی وابسته‌اند.


## فاز اتصال Model Monitoring به Prometheus — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی Commit/Push شده

- [x] تابع `decode_monitoring_snapshot` برای تبدیل Snapshot ذخیره‌شده به JSON-safe mapping؛ Timestampها UTC و JSON fieldها به object تبدیل می‌شوند.
- [x] `SQLiteStore.latest_monitoring_reports(limit)` و `PostgresStore.latest_monitoring_reports(limit)` با Window Function و tie-break بر اساس monitoring_id؛ فقط آخرین رکورد هر زوج model/version بازمی‌گردد؛ Limit در بازه ۱ تا ۱۰۰۰ کنترل می‌شود.
- [x] Exporter اکنون حداکثر ۱۰۰ Snapshot آخرِ هر مدل/نسخه را از PostgreSQL Runtime Role می‌خواند و شاخص‌های Sample Count، Anomaly Rate، p50/p95، Snapshot Age، Mean Missing Rate، Max PSI، Alert Count و Alert Count به تفکیک دسته را منتشر می‌کند.
- [x] Metricهای labelled فقط از whitelist شامل Precision/Recall/F1/Accuracy و چند معیار معتبر دیگر منتشر می‌شوند؛ Feature Name، Device/Sensor ID و متن Alert خام در Labels نیستند.
- [x] تست‌های SQLite برای آخرین Snapshot هر نسخه، ترتیب و Limit؛ تست PostgreSQL واقعی برای Query/JSON Decode و تست Prometheus برای escaping label و دسته‌بندی Alert اضافه شده‌اند.
- [x] راهنمای Model Monitoring، راهنمای Worker، ماتریس پوشش و مستندات Progress همگام شدند.

### شواهد در انتظار

- کد/تست جدید در Commitهای `0e0c9a29`، `c0eaa21b`، `35207f1a`، `9b31f812`، `6fa2443f`، `61913158`، `3f342ba9`، `4f4a0c82` و `915f8414` ثبت شده است.
- CI نهایی روی آخرین SHA کد باید تمام ۷ Job، PostgreSQL، Redis، Python 3.11/3.12 و Ruff را سبز کند؛ تا آن زمان این فاز PASS نهایی تلقی نمی‌شود.

### محدودیت‌ها

- Exporter Snapshot ذخیره‌شده را می‌خواند؛ Scheduler/Daemon تولیدکننده پنجره جدید ModelMonitor را اجرا نمی‌کند. اگر Snapshot جدید ثبت نشود، فقط Age افزایش می‌یابد.
- Exporter فقط آخرین Snapshot هر زوج model/version را منتشر می‌کند؛ نگهداری تاریخچه همچنان در جدول DB است و داشبورد تاریخچه هنوز اضافه نشده.
- Alertmanager/SIEM/OpenTelemetry/notification routing و هماهنگی چند Worker باقی است.
- Metricهای تجمیعی جایگزین ارزیابی Holdout، کالیبراسیون واقعی یا اثبات افت/بهبود کیفیت مدل نیستند.


## فاز اجرای یک‌پنجره‌ای Model Monitoring از CSV — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی Commit/Push شده

- [x] فرمان `iot-integrity-model-monitor` در `src/iot_sensor_integrity/monitoring/cli.py` ثبت شد.
- [x] دریافت دو CSV جدا: Reference سالم و Window جاری؛ Reference اجازهٔ `prediction`، `inference_latency_ms` یا `true_label` ندارد.
- [x] Window باید دقیقاً Featureهای مرجع، Prediction دودویی و Latency میلی‌ثانیه را داشته باشد؛ `true_label` فقط اختیاری و جدا از مسیر Prediction است.
- [x] ردکردن Header تکراری/خالی، ستون اضافی/مفقود، Policy JSON با فیلد ناشناخته و ورودی بیش از سقف تعداد ردیف.
- [x] ذخیره گزارش در SQLite یا PostgreSQL با Runtime URL و جدول از پیش Migration‌شده؛ CLI هیچ DDL اجرا نمی‌کند.
- [x] خروجی JSON با شناسه Snapshot و معیارها؛ `--fail-on-alert` پس از ذخیره گزارش Exit Code برابر ۲ می‌دهد؛ خطای اجرایی فقط نوع Exception را گزارش می‌کند و DSN/Secret را افشا نمی‌کند.
- [x] تست‌های مربوط به persistence، Ground Truth separation، Window بدون Label، Alert exit code، ورودی نامعتبر، policy سخت‌گیرانه، SQLite و PostgreSQL fake اضافه شدند.
- [x] راهنمای `docs/MODEL_MONITORING_FA.md`، README و ردیف ۱۲۸ ماتریس پوشش به‌روزرسانی شدند.

### Commitهای این فاز

- CLI: `c5222ff1196d34b44b1988567d3bc61c51efd9bf82889704a46c2ecbc16ff83b`
- Console script: `4b02b66b497f1efb73199323b522ec539fb909ad9b94bd39363dbedd24414cd1`
- تست‌ها و سخت‌سازی ورودی: `6d1ddc0ae17be281469e2437e7bc3fe616fa0bd3b902d9d93ef67415c78a4dc4` و `6b21a333567bf03c9c9e22301d34632fe7b1efcef05b5a15f9e10c637334ca24`
- مستندات CLI: `0863d88439a6aba70b26dd2a3cf4d6673a0945766b04e32f459c5aefb20878c3`، `60ad6858d8a27763660022672982d02fc2df031af0782d9ea0ea6fa2959c3201` و `aac35fdd53e35f9606fe438367472f37b244c448bc1ff4d3621b1ed3d230893c`.

### شواهد در انتظار

- Python CI run #51102525864 روی Commit کد/تست `6b21a333567bf03c9c9e22301d34632fe7b1efcef05b5a15f9e10c637334ca24` آغاز شده؛ نتیجه نهایی PASS تا تکمیل Run ثبت نمی‌شود.
- Clean OS acceptance #51102526188 و Gitleaks #51102526792 روی همان SHA نیز در صف هستند.

### مرزها

- این فرمان هر بار فقط یک Window را ارزیابی می‌کند؛ Cron/Windows Task Scheduler می‌تواند آن را اجرا کند، اما Scheduler دائمی داخل پروژه در این فاز پیاده نشده است.
- اعتبار Ground Truth و نماینده‌بودن Reference بر عهدهٔ تهیه‌کننده داده است؛ CLI مجوز Dataset یا صحت برچسب را مستقلاً تأیید نمی‌کند.
- Holdout مستقل، داده Cross-Domain/میدانی، Calibration چنددستگاهی، model drift scheduler، dashboard history، Alert Routing و پذیرش Production همچنان بازند.

## Snapshot وضعیت پذیرش پس از افزودن Dataset Card، Prometheus و Model Monitoring CLI — ۲۲ دسامبر ۲۰۲۶

- آخرین HEAD مستندات این Snapshot: `7c17ed376a5f9f5ba5fb1e9732f79b772e9ef4bd8980ce3c409a8d73681d36df`.
- آخرین Commit کد/تست این بسته: `6b21a333567bf03c9c9e22301d34632fe7b1efcef05b5a15f9e10c637334ca24`; پس از آن Commitهای مستندات README/Matrix/Progress آمده‌اند.
- Python CI #51102525864 روی SHA کد/تست در زمان ثبت هنوز queued است؛ نتیجهٔ Unit، API، PostgreSQL، TimescaleDB، Redis، MQTT و Ruff تا تکمیل Run اعلام نمی‌شود.
- Clean OS #51102526188 روی همان SHA: چهار از چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51102743824 روی HEAD مستندات `7c17ed3`: موفق.
- Supply-chain audit #51102129772، Optional Deep Learning CPU #51102129776، Synthetic Benchmark #51102129755 و Dashboard smoke #51102129313 روی ancestor کد `4b02b66` موفق؛ این نتایج به SHAهای بعدی به‌عنوان Workflow همان Commit نسبت داده نمی‌شوند.
- CI پایهٔ رجیستری Dataset پیش از تولید Dataset Card در Python CI #51099173036 و Clean OS #51099173147 موفق بود؛ تست‌های جدید Card/CLI همراه Model Monitoring CLI در Run #51102525864 منتظر شروع/پایان هستند.

### تحویل‌های نرم‌افزاری تازه در این بسته

- [x] Dataset Card پیش‌نویس از Registry metadata تولید می‌شود؛ Hash Artifact، provenance، license caveat، ساختار، label policy، limitations و چک‌لیست human review دارد؛ HTML/Markdown داخل Metadata escape می‌شود و فایل موجود overwrite نمی‌شود.
- [x] `iot-integrity-model-monitor` یک Reference CSV سالم و یک Window CSV را جدا دریافت می‌کند؛ Ground Truth اختیاری فقط برای labelled metrics است؛ ذخیره Snapshot در SQLite/PostgreSQL، اعتبارسنجی CSV/Policy/Row Limit و fail-on-alert دارد.
- [x] Prometheus Exporter شاخص‌های Outbox/Redis و latest Model Monitoring snapshot را صادر می‌کند؛ نام Feature و متن Alert خام در Labels نیستند؛ `/metrics` و `/healthz` و Bearer برای Bind غیرمحلی فراهم‌اند.
- [x] `latest_monitoring_reports(limit)` در SQLite/PostgreSQL آخرین Snapshot هر مدل/نسخه را از تاریخچه انتخاب می‌کند؛ Exporter خودش ModelMonitor را زمان‌بندی یا اجرا نمی‌کند.

### محدودیت‌ها

- Dataset Card همچنان Draft است؛ هیچ License/DOI/Source یا حقوق بازتوزیع را مستقلاً تأیید نمی‌کند. DATA-04 برای Dataset واقعی دارای مجوز همچنان Blocked است تا منبع/Terms/Label واقعی بررسی شوند.
- Model Monitoring CLI اجرای یک Window است؛ Scheduler/Daemon دائمی، Dashboard history، Alertmanager/SIEM، OpenTelemetry و routing مرکزی پیاده نشده‌اند.
- Prometheus exporter در مخزن موجود است، اما Deploy/Prometheus server/Scrape عملیاتی/Alertmanager/Grafana production از این CI اثبات نمی‌شود.
- Redis HA/ACL/TLS، Backup/DR، load/latency/failover واقعی، HIL/Gateway، داده Cross-Domain واقعی، calibration/Holdout چنددستگاهی، KMS/Vault/HSM، IdP/MFA، SIEM/WORM و Branch Protection همچنان باز یا نیازمند محیط/تصمیم بیرونی‌اند.

**نتیجهٔ موقت:** Clean OS و Secret Scan موفق‌اند؛ Python CI برای آخرین مجموعه هنوز queued است. تا پایان آن Run، این سه تحویل از نظر ساختار در مخزن موجودند، اما PASS نهایی Unit/Integration ادعا نمی‌شود.


## فاز تاریخچهٔ Snapshotهای Model Monitoring در داشبورد — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی Commit/Push شده

- [x] متد `monitoring_history(limit, model_name, model_version)` به SQLiteStore و PostgresStore اضافه شد؛ Query پارامتری، مرتب‌سازی زمانی و فیلتر اتمی زوج Model/Version؛ Limit در بازه ۱ تا ۱۰۰۰ و رد Filter ناقص.
- [x] تست SQLite برای ترتیب، فیلتر، Limit و تست PostgreSQL واقعی برای History ordering و فیلتر زوج مدل/نسخه افزوده شد.
- [x] `dashboard/monitoring.py` مسیر خواندن فقط‌خواندنی از فایل SQLite موجود یا PostgreSQL با Runtime URL را فراهم می‌کند؛ فایل/Schema جدید ایجاد نمی‌شود.
- [x] `monitoring_history_frame` نرخ خروجی مثبت، p50/p95، Mean Missing Rate، Max PSI، تعداد Alert و Timestamp را به جدول داشبورد تبدیل می‌کند؛ Feature Nameهای داخلی در جدول تجمیعی نمایش داده نمی‌شوند.
- [x] `dashboard/app.py` صفحهٔ «تاریخچه پایش مدل» با فیلتر مدل/نسخه، محدودیت تعداد Snapshot، جدول، روند anomaly/latency و جزئیات Snapshot اضافه کرد؛ صفحهٔ قبلی آزمایشگاه آفلاین حفظ شده است.
- [x] UI راست‌چین در هر دو صفحه اعمال شد.
- [x] تست‌های dashboard برای SQLite history، فیلتر، دادهٔ خالی، تجمیع KPI و انتخاب Backend افزوده شد.
- [x] راهنمای Model Monitoring، README و ردیف‌های ۶۱ و ۱۲۸ ماتریس به‌روز شدند.

### Commitهای این فاز

- SQLite history: `5987ff9299db06f198a1ff76b9181b59872b139e29f15e801e1ed33b667a45b0`
- PostgreSQL history: `f40dce216f10ffb1ccedaf58e646f3a8b8e1d80e32172eeea5f753712bbed66f`
- SQLite/PostgreSQL tests: `b8fbd87d4271e2a518fa1ef8a69e7579a1dedeee4e69e579e4c99aed7615bd72`، `bb471a27d5a6ac3a88e6993982bc15155f05a356c3fd3f07c420003b9ca4b630` و `478ffd7b894b23e7b01feec1aaaff11448b5eb721e239b74a87da1b7a50f0998`
- Dashboard helpers/tests/page: `36dc44625873abc19ded84cf6d44a22adf66507f9b798af83a1da127930e5995`، `afaf8267a3673b0db4c50bce11630ed3bacbf2320ade7c1a71654ffafc87828d`، `d47178ac15bfda1374d1a392cf2342979dc400b9f9d9ea3ebb0b88b86a462e72`، `fd88267e6cefc8b3e90c78fb0c0415d6ff4bc677744dc601dac3ec000124a932` و `4bf66b6f7523e6c6ccc313de83dc7f7f9d9a5c3bf5e4d837f283eaccdff4f9a8`
- Docs/matrix: `368efdedafd35650bc381bdb096ad75a2798da0ea663ae6df0f78e9d960b2f1d`، `b1316897a99a9103fe17d38c0da2e204ed854275449d509b776ce33b5ea6b309` و `a1c59fb38118c872e51a9a4e6bc0f8b4b21a1896dc3873d5b1f88354da55e5d2`

### شواهد CI در انتظار

- Python CI روی کد و تست‌های جدید تاریخچه باید SQLite/PostgreSQL/Dashboard و Ruff را سبز کند؛ Workflowهای قدیمی‌تر که پیش از Commitهای آخر اجرا شده‌اند، پذیرش این فاز محسوب نمی‌شوند.
- Dashboard smoke و Gitleaks برای Commitهای نهایی نیز باید با نتیجهٔ موفق تأیید شوند.

### مرزها

- Dashboard فقط تاریخچهٔ ذخیره‌شده را می‌خواند؛ ارزیابی، تولید Snapshot، Migration یا نوشتن داده انجام نمی‌دهد.
- SQLite فقط از فایل موجود استفاده می‌کند؛ مسیر از طریق `IOT_SQLITE_PATH` یا ورودی UI تعیین می‌شود. PostgreSQL از `IOT_POSTGRES_URL` و Runtime Role استفاده می‌کند.
- این UI برای استفادهٔ محلی است؛ احراز هویت چندکاربره، کنترل Role، TLS/Reverse Proxy، Dashboard مرکزی، Alert routing و deployment امن شبکه‌ای پیاده نشده‌اند.
- Scheduler خودکار برای تولید پنجره‌های جدید ModelMonitor، HIL، داده مستقل مجاز، کالیبراسیون Cross-Device و ارزیابی Holdout واقعی همچنان بازند.


## فاز Dashboard تاریخچهٔ پایش مدل و Query آرشیو Snapshot — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی Commit/Push شده

- [x] SQLiteStore و PostgresStore متد `monitoring_history(limit, model_name, model_version)` را برای خواندن تاریخچهٔ Snapshot اضافه کردند؛ مرتب‌سازی زمانی نزولی، Query پارامتری، فیلتر هم‌زمان مدل/نسخه و کنترل سقف ۱۰۰۰ رکورد.
- [x] Dashboard helper جدید `dashboard/monitoring.py` با مسیر SQLite موجود و PostgreSQL Runtime URL، بدون ایجاد Schema یا نوشتن داده.
- [x] DataFrame تاریخچه شامل زمان UTC، نام مدل/نسخه، شمار نمونه، anomaly rate، p50/p95، میانگین missing، بیشینه PSI و تعداد Alert است.
- [x] صفحهٔ Streamlit «تاریخچه پایش مدل» در کنار آزمایشگاه آفلاین اضافه شد؛ جدول، فیلتر model/version، نمودار trend، جزئیات Snapshot و Warning محدودیت علمی.
- [x] RTL در هر دو صفحه و اتصال PostgreSQL بدون نمایش/چاپ DSN.
- [x] تست‌های SQLite/PostgreSQL برای ترتیب، فیلتر و Limit؛ Dashboard helper برای بارگذاری read-only، aggregation، Empty History، و backend validation؛ Streamlit smoke نیز موفق بوده است.
- [x] راهنمای Model Monitoring، README، ماتریس پوشش ردیف‌های ۶۱، ۱۲۸ و ۱۶۱ به‌روز شدند.

### شواهد

- Dashboard smoke #51103829378 روی Commit `4bf66b6f7523e6c6ccc313de83dc7f7f9d9a5c3bf5e4d837f283eaccdff4f9a8` موفق شد.
- Python CI #51103943038 برای Commit کد `478ffd7b894b23e7b01feec1aaaff11448b5eb721e239b74a87da1b7a50f0998` در زمان ثبت این Snapshot هنوز queued است؛ نتیجه PASS تا اتمام تست‌های PostgreSQL/Unit ادعا نمی‌شود.
- Gitleaks برای Commitهای مستنداتی قبلی موفق بوده است؛ اجرای روی آخرین HEAD باید جداگانه بررسی شود.

### محدودیت‌ها

- داشبورد تاریخچه فقط Snapshotهای ذخیره‌شده را می‌خواند؛ Scheduler/Daemon تولید پنجره جدید، API زنده، کنترل نقش چندکاربره و Alert Routing مرکزی ندارد.
- PostgreSQL از Runtime Role استفاده می‌کند و انتظار دارد Migration قبلاً توسط Owner اجرا شده باشد.
- داشبورد محلی است؛ انتشار عمومی بدون Reverse Proxy/TLS، احراز هویت و کنترل دسترسی مجاز نیست.
- Snapshotهای ثبت‌شده، صحت Ground Truth، کالیبراسیون واقعی یا عملکرد صنعتی را ثابت نمی‌کنند.


## فاز Interventional Monte Carlo Shapley برای توضیح‌پذیری — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی Commit/Push شده

- [x] تابع مدل‌مستقل `shapley_feature_attribution` در `explainability/shapley.py` اضافه شد؛ از Reference سالم، یک مشاهده، تابع Score عددی و ترتیب‌های تصادفی ویژگی‌ها استفاده می‌کند.
- [x] Baseline از میانگین Score روی Background سالم به‌دست می‌آید؛ سهم هر ویژگی میانگین تغییر Score هنگام جایگزینی ترتیبی مقدار ویژگی با مقدار مشاهده است.
- [x] خروجی شامل Shapley Value، Mean Absolute Attribution، پراکندگی/SE/Quantileهای Monte Carlo، Baseline، Prediction و Efficiency Residual است.
- [x] Seed قابل‌تکرار، کنترل نام/ترتیب ویژگی‌ها، مقادیر عددی finite، شکل Prediction و محدودیت تعداد permutation/background/workload اضافه شد.
- [x] API عمومی در `iot_sensor_integrity.explainability` export شد.
- [x] تست‌ها: مدل additive و جمع‌پذیری، مدل دارای interaction، بازتولیدپذیری، عدم Mutation، یک ویژگی/یک permutation، داده نامعتبر، Predictor shape، non-finite score، پارامترهای Sampling و سقف هزینهٔ محاسباتی.
- [x] راهنمای فارسی Explainability و ماتریس ردیف ۱۱۳ به‌روز شدند.

### Commitها

- پیاده‌سازی: `2239fbef4248f7c3badcf187f96f27b569f25f5ac7b4d5432bf633065bcec12a`
- Export عمومی: `f2710753cb4a5a5f0de84a6b9e61c205477f806dcaeca2d90d4f537fe7b25143`
- تست‌ها: `5b1be33dbb0b288e568b8664be9ac01c9f8e81f80f5b5df5d54e2d7d1141c283`
- راهنمای فارسی: `82453b0e7de5f13dbab2576c390278323cc6bd4e1ba4143147a28a01e04d95ae`
- ماتریس پوشش: `9627d4391db228ee628b3a5d5ec3fc65114d96c2888c6b9dd7784ff5beb97644`

### شواهد در انتظار

- Python CI #51104906346 روی Commit تست `5b1be33d` در زمان ثبت این Snapshot هنوز queued بود؛ CI نهایی روی آخرین SHA باید بررسی شود.
- Clean OS acceptance #51104905971 نیز روی همان SHA در صف قرار دارد.
- Gitleaks برای Commit پیشین Shapley #51104597637 موفق شد؛ اسکن HEAD جدید بعد از docs/matrix نیز باید بررسی شود.

### مرز علمی

- روش پیاده‌شده interventional Monte Carlo Shapley است؛ Conditional Shapley، TreeSHAP یا یک کتابخانه رسمی SHAP در این فاز ادعا نمی‌شود.
- جایگزینی مستقل ویژگی‌های هم‌بسته ممکن است off-manifold یا ناسازگار با قیود فیزیکی باشد؛ خروجی علّی نیست.
- SE/Quantiles، تغییرپذیری Monte Carlo بین مسیرهای تصادفی را گزارش می‌کنند، نه confidence interval جمعیتی.
- Counterfactual دارای قیود فیزیکی، fidelity/stability benchmark، Conditional explanation، تحلیل مستقل چندمدلی و اعتبارسنجی دامنه‌ای هنوز باز هستند.


## پذیرش نهایی Shapley، Dataset Card و CI کامل روی main — ۲۲ دسامبر ۲۰۲۶

### Commit کد آزموده‌شده

`8b4e748f004f6306e81e4b77124bf6c2e76b67f4cfa7fa1b40df9cf8cd2532ce`

### تغییرات نهایی و رفع Regression

- [x] Interventional Monte Carlo Shapley در API عمومی؛ آزمون جمع‌پذیری additive، تعامل ویژگی، reproducibility، عدم تغییر ورودی، اعتبارسنجی، finite score و workload cap.
- [x] پیش‌فرض Background به `min(32, reference_rows)` تطبیق داده شد؛ مقدار صریح خارج از دامنه یا بیش از ردیف‌های Reference رد می‌شود.
- [x] Dataset Card Renderer: متغیرهای عنوان تعریف شدند، escaping متن Markdown/HTML ایمن شد، Labelهای Artifact identity و `License status` با قرارداد متنی تست یکسان شدند.
- [x] چهار شکست اولیهٔ Dataset Card و Shapley با اصلاح Renderer/Fixtureها برطرف شدند؛ اجرای نهایی روی SHA فوق PASS است.

### شواهد قطعی GitHub Actions روی همان Commit

- **Python CI #51106888606:** هفت از هفت Job موفق.
  - Python 3.11: **۴۸۲ passed، ۱۸ skipped**؛ Ruff موفق.
  - Python 3.12: **۴۸۲ passed، ۱۸ skipped**؛ Ruff موفق.
  - API/OIDC/HTTP + Redis/PostgreSQL E2E: **۶۲ passed**.
  - PostgreSQL 16 integration: **۲۶ passed**.
  - TimescaleDB integration: **۱۵ passed**.
  - MQTT bridge integration: **۲۳ passed**.
  - Redis integration: **۱۲ passed**.
- **Clean OS #51106888575:** چهار از چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12 موفق؛ نصب تمیز، CLI، تست‌های پذیرش و Ruff.
- **Gitleaks #51106888532:** اسکن کامل تاریخچهٔ Commitها/Branchها/Tagها موفق.
- **Supply-chain #51106888483:** CycloneDX 1.6 با ۷۲ مؤلفه؛ یک یافتهٔ خام Pillow 13.0.0، یک VEX محدود برای مسیر فعلی، صفر یافتهٔ تأییدنشده؛ SBOM و گزارش ممیزی Upload شد.
- در Logهای PostgreSQL بعضی خطاهای عمدی تست‌های منفی (Constraint/Permission denied) دیده می‌شوند؛ خود Job با ۲۶ تست و Ruff موفق پایان یافت. این موارد شکست CI نیستند.

### محدودیت باقی‌ماندهٔ Supply-chain

یافتهٔ خام Pillow 13.0.0 در SBOM وجود دارد؛ VEX فقط کاربرد فعلیِ غیرمرتبط با مسیر آسیب‌پذیر را توصیف می‌کند و آسیب‌پذیری در خود وابستگی را وصله نمی‌کند. VEX باید در تاریخ انقضای ثبت‌شده بازبینی شود و پس از انتشار نسخهٔ اصلاحی، وابستگی ارتقا یابد.

### مرز پذیرش پروژه

- Shapley فعلی interventional است، conditional/causal یا TreeSHAP نیست؛ ترکیب خارج از توزیع برای ویژگی‌های هم‌بسته ممکن است.
- Conditional explanation، counterfactual با قیود فیزیکی، fidelity/stability benchmark، مدل Holdout و دادهٔ واقعی مستقل باز هستند.
- Scheduler دائمی ModelMonitor، Dashboard چندکاربره/RBAC، Alertmanager/SIEM/OpenTelemetry و استقرار Production هنوز اجرا نشده‌اند.
- Branch protection/Required status checks همچنان به مجوز مدیریتی Repository نیاز دارد.
- PIADE خام با مجوز و Cross-Domain واقعی، GPU/HIL/Gateway، Redis HA/ACL/TLS، Backup/DR، KMS/Vault/HSM و پذیرش Desktop/Office باید در محیط هدف انجام شوند.

## Snapshot پذیرش Shapley، Dataset Card و CI یکپارچه — ۲۲ دسامبر ۲۰۲۶

### کد و تست آزموده‌شده

- **Commit کد/تست:** `8b4e748f004f6306e81e4b77124bf6c2e76b67f4cfa7fa1b40df9cf8cd2532ce`.
- Python CI #51106888606: **۷/۷ Job موفق**؛ Python 3.11 و Python 3.12 هرکدام **۴۸۲ passed و ۱۸ skipped**؛ API **۶۲ passed**؛ PostgreSQL **۲۶ passed**؛ TimescaleDB **۱۵ passed**؛ MQTT **۲۳ passed**؛ Redis **۱۲ passed**؛ Ruff در همه Jobها موفق.
- Clean OS acceptance #51106888575: **۴/۴ Runner** مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51106888532 موفق.
- Software supply-chain audit #51106888483 موفق: CycloneDX 1.6 با ۷۲ مؤلفه؛ یک یافته خام برای Pillow 13.0.0؛ یک ارزیابی VEX محدود برای مسیر فعلی؛ صفر یافته تأییدنشده؛ Artifact #17566173706 Upload شد. VEX وصله‌کردن Pillow نیست و برای بازبینی در ۵ ژانویه ۲۰۲۷ منقضی می‌شود.
- **Commitهای مستندات پس از CI:** ماتریس `1c87e7e9ec0f0a75d4bb04707e21cb685fbccb95d1caa6d5fa01aea68674f114` و سند پذیرش `7e3bcff801cdd745f60fd76211661b28502f57b7e9de1d619151df00135875e5`؛ این تغییرها مستنداتی‌اند و SHA آزموده‌شده کد/تست را عوض نمی‌کنند.

### قابلیت‌های تثبیت‌شده در این Snapshot

- [x] Interventional Monte Carlo Shapley با Reference سالم، permutationهای seedدار، جمع‌پذیری، SE/quantile، محدودیت workload و تست‌های مدل additive/interaction، ورودی نامعتبر و عدم تغییر داده.
- [x] Dataset Card پیش‌نویس از Dataset Registry با Hash Artifact و Hash خروجی Markdown، provenance/license، چک‌لیست Human Review؛ فایل موجود overwrite نمی‌شود، Metadata نامطمئن HTML/Markdown escape می‌شود و Export پس از Verify Hash انجام می‌شود.
- [x] Model Monitoring یک‌پنجره‌ای از CSV با Reference و Window جدا، Ground Truth اختیاری، ذخیره SQLite/PostgreSQL، latest/history queries، Prometheus exporter و صفحه Dashboard تاریخچهٔ read-only.
- [x] Streaming Outbox/Redis status CLI و Prometheus metrics در Python CI یکپارچه آزموده شده‌اند.

### مرزهای باز؛ پروژه هنوز پذیرش کامل ۱۷۱ الزام را ندارد

- دادهٔ واقعی مستقل دارای مجوز، DOI/Terms و Label semantics تأییدشده؛ Dataset Card بازبینی‌شده برای هر نسخه؛ DATA-04 همچنان Blocked است تا مجوز/حقوق/منبع واقعی بررسی شوند.
- ارزیابی Cross-Domain/Holdout و calibration چنددستگاهی، benchmark واقعی، uncertainty و داده میدانی.
- Conditional SHAP/TreeSHAP، counterfactual با قید فیزیکی، fidelity/stability و interaction-aware explanation؛ Shapley فعلی interventional است، conditional یا causal نیست.
- Scheduler/Daemon دائمی برای Model Monitoring، Dashboard چندکاربره و RBAC، Prometheus/Alertmanager/Grafana و SIEM/OpenTelemetry مستقر و routing مرکزی.
- Redis/Broker Production HA، PKI/ACL/TLS، persistence/replication، Backup/DR، retention/partition دفتر Replay و DLQ، load/throughput/p50/p95/failover چندمیزبانه.
- HIL/Gateway واقعی، CPU/RAM/Power، GPU واقعی، Office/Desktop acceptance.
- KMS/Vault/HSM، IdP/MFA/token lifecycle، SIEM/WORM، تصمیم حقوقی مالک برای دارایی‌های ثالث، DR/retention سازمانی و Branch Protection/Required Checks.

**نتیجه:** کد/تست این Snapshot روی دو نسخه Python و چهار Runner سیستم‌عامل موفق است؛ این پذیرش CI و نرم‌افزاری است، نه پذیرش کل Production/داده میدانی/موارد پژوهشی یا تکمیل همه ۱۷۱ الزام.


## فاز Daemon پایش دوره‌ای مدل با Inbox و Archive — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی Commit/Push شده

- [x] فرمان `iot-integrity-model-monitor-daemon` اضافه شد؛ در هر چرخه Inbox را محدود و مرتب اسکن می‌کند و هر Window را با CLI پایش مدل و همان Runtime Backend ذخیره می‌کند.
- [x] حالت `--once` برای Cron/Windows Task Scheduler و حالت Polling دائمی با SIGINT/SIGTERM اضافه شد.
- [x] فایل ورودی پیش از پردازش به staging کپی می‌شود؛ SHA-256، حداکثر حجم ۱۰۰ MiB پیش‌فرض، سقف ردیف، سقف فایل در چرخه و تغییر فایل در طول پردازش بررسی می‌شود.
- [x] پس از ذخیره موفق Snapshot، Manifest JSON به‌صورت اتمیک ثبت و فایل به Archive منتقل می‌شود؛ محتوای تکراری با همان SHA دوباره در DB ذخیره نمی‌شود.
- [x] فایل نامعتبر/ناموفق در Inbox باقی می‌ماند تا پس از بررسی Retry شود؛ ورودی حذف خودکار نمی‌شود.
- [x] قفل FileLock از اجرای هم‌زمان چند Daemon برای یک Inbox روی یک فایل‌سیستم محلی جلوگیری می‌کند.
- [x] انتقال به Archive دوباره Hash را بررسی می‌کند؛ اگر bytes عوض شده باشند فایل به Inbox بازگردانده می‌شود و موفق محسوب نمی‌شود.
- [x] تست‌های daemon برای persist/archive، duplicate content، retry فایل نامعتبر، خارج بودن Reference از Inbox، file size limit، once mode، lock contention، corrupt manifest و archive hash mismatch اضافه شدند.
- [x] README، راهنمای Model Monitoring و ماتریس ۱۷۱ الزام به‌روز شدند.

### شواهد در انتظار

- Commitهای کد/تست این فاز: `51fa7d4f`، `0d4c1988`، `ca0220f9`، `804beac5`، `ef52857d`، `0892b45c` و `ba6d36ab`.
- Python CI و Clean OS برای آخرین SHA بعد از ثبت تغییرات مستندات باید بررسی شوند؛ تا آن زمان این قابلیت PASS نهایی تلقی نمی‌شود.

### محدودیت‌ها

- FileLock فقط روی یک میزبان/فایل‌سیستم با semantics قفل سازگار است؛ این Daemon برای چند Host/NFS قفل توزیع‌شده ارائه نمی‌کند.
- اگر فرایند بعد از Commit Snapshot در DB و پیش از ثبت Hash در Manifest متوقف شود، Window می‌تواند دوباره ذخیره شود؛ تحویل در این مرز at-least-once است.
- Manifest و Archive محلی‌اند؛ امضای رمزنگاری‌شده، backup/retention خودکار، off-site storage و central scheduler سازمانی هنوز وجود ندارند.
- Producer باید Window کامل را بیرون Inbox بسازد و با Rename اتمیک منتشر کند؛ کپی مستقیم یک فایل در حال نوشتن به Inbox می‌تواند Retry ایجاد کند.
- این Daemon فقط Windowهای آمادهٔ شامل Prediction/Latency را ارزیابی می‌کند؛ اجرای خودکار inference از روی raw sensor data و تولید Prediction در این فاز انجام نمی‌شود.

## فاز اتصال Data Quality Report به Dataset Card — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی Commit/Push شده

- [x] دستور `iot-integrity-datasets card` گزینهٔ اختیاری `--quality-report` دارد و فایل JSON گزارش کیفیت را فقط با UTF-8/JSON object می‌پذیرد.
- [x] اتصال گزارش به کارت مستلزم تطبیق دقیق `dataset_id`، `version`، `registry_sha256` و `source_sha256` با همان Artifact ثبت‌شده است؛ گزارش ناقص یا متعلق به نسخه/فایل دیگر رد می‌شود.
- [x] SHA-256 بایت‌های JSON گزارش در کارت و خروجی CLI ثبت می‌شود؛ کارت Status، Scan completeness، rows scanned، metrics، thresholds و violations را در بخش Automated structural quality profile نشان می‌دهد.
- [x] وضعیت‌های ناسازگار رد می‌شوند: Pass با اسکن ناقص/بدون Threshold/دارای violation؛ Partial با اسکن کامل یا violation؛ Fail بدون violation؛ Review-required با Threshold.
- [x] تست‌های مستقیم Renderer برای تطبیق هویت/SHA، نوع داده، مقادیر NaN، گزارش ناقص و Status متناقض افزوده شدند.
- [x] تست‌های CLI برای مسیر موفق profile→card، گزارش متعلق به دیتاست دیگر و JSON نامعتبر افزوده شدند.
- [x] راهنمای Dataset Profile و README گردش کار `profile` سپس `card --quality-report` را توضیح می‌دهند.
- [x] ماتریس ۱۷۱ الزام، ردیف‌های دیتاست و Dataset Datasheet را به‌روز کرد.

### شواهد در انتظار

- Commitهای اصلی این فاز: Renderer `e9e2f0da` و hardening `22add317`؛ CLI `751f84af`؛ تست Renderer `36f625ea` و `c25793e2`؛ تست یکپارچه CLI `b20a68f0`؛ راهنما `e8571b31`؛ README `29228f66` و ماتریس `497581df`.
- Python CI، Clean OS و Gitleaks برای آخرین SHA پس از تکمیل تغییرات باید بررسی شوند؛ تا آن زمان این فاز PASS نهایی تلقی نمی‌شود.

### محدودیت‌ها

- Hash گزارش، بایت‌های دقیق JSON ضمیمه‌شده را مشخص می‌کند، اما امضای دیجیتال یا اثبات منشأ مستقل گزارش نیست؛ برای زنجیرهٔ ممیزی سازمانی به امضای کلید مورد اعتماد و کنترل دسترسی نیاز است.
- CSV profiler فقط ساختار و کیفیت مقادیر تعریف‌شده را می‌سنجد؛ واحد فیزیکی، معناشناسی حسگر، صحت Label، حقوق انتشار، privacy یا کفایت علمی را تأیید نمی‌کند.
- Dataset Card همچنان Draft است و `usage_rights_verified` فقط Metadata اظهارشده توسط ثبت‌کننده باقی می‌ماند؛ تأیید License/DOI/Terms و Data Card نهایی برای داده واقعی همچنان نیازمند بازبینی انسانی است.

## فاز Quality Gate پوشش شاخه‌ای و Type Checking هدفمند Dataset — ۲۲ دسامبر ۲۰۲۶

- [x] `pytest-cov>=5,<8` به Extra توسعه اضافه شد.
- [x] Python CI پس از اجرای Unit Tests، تست‌های اختصاصی `tests/test_dataset_registry.py`، `tests/test_dataset_quality.py`، `tests/test_dataset_card.py` و `tests/test_dataset_registry_cli.py` را با Branch Coverage اجرا می‌کند.
- [x] Gate چهار ماژول `dataset_registry.py`، `dataset_quality.py`، `dataset_card.py` و `dataset_cli.py` را می‌سنجد؛ حداقل Coverage برابر ۷۵٪ تنظیم شده است.
- [x] Mypy با گزینهٔ --check-untyped-defs برای چهار ماژول Registry/Quality/Card/CLI به Python CI اضافه شد.
- [x] ماتریس ۱۷۱ الزام، ردیف Automated Quality Control را به‌روز کرد.

### شواهد پذیرش نهایی این Gate

- Python CI #51118422459 روی کد/Workflow SHA `e15fb88adad54c291afffa6c18565f54899d759977e084be9e9b597fc4318b8e`: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **۵۵۱ passed و ۱۸ skipped**؛ API **۶۲**، PostgreSQL **۲۶**، TimescaleDB **۱۵**، MQTT **۲۳**، Redis **۱۲**؛ Ruff سبز.
- Branch Coverage در هر دو نسخه: `dataset_registry.py` **۸۵٪**، `dataset_quality.py` **۹۰٪**، `dataset_card.py` **۹۰٪**، `dataset_cli.py` **۸۹٪**؛ مجموع **۸۸٫۷۸٪** در برابر حد ۷۵٪؛ تست‌های Gate **۷۷ passed** در هر نسخه.
- Mypy در Python 3.11 و 3.12: **Success: no issues found in 4 source files**؛ گزینهٔ `--check-untyped-defs` فعال است.
- Clean OS #51118394434 روی SHA `12343f903a212c8eee11c74317d161a8e98a82d204b2095caf45b6e557b85821`: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51118422501 روی کد/Workflow SHA `e15fb88a` موفق است.
- Supply-chain/SBOM #51118394285، Dashboard smoke #51118394322 و Deep Learning CPU #51118394364 روی SHA `12343f90` موفق‌اند؛ این نتایج به SHAهای خودشان نسبت داده می‌شوند، نه SHAهای بعدی.
- Synthetic Benchmark #51118394328 روی SHA `12343f90` هنگام ثبت این Snapshot هنوز در حال اجرا بود؛ PASS تا پایان Run اعلام نمی‌شود.

### مرزها

- این Gate چهار ماژول Dataset Registry/Quality/Card/CLI را هدف می‌گیرد و به معنی coverage threshold جامع برای همهٔ ۱۷۱ الزام یا کل مخزن نیست.
- Type checking هدفمند فقط چهار ماژول Dataset را پوشش می‌دهد؛ تعمیم آن به کل مخزن و SAST عمیق/گسترده هنوز باز است.

## فاز سخت‌سازی دانلودر PIADE و اسکن امنیتی کل Source — ۲۲ دسامبر ۲۰۲۶

### اصلاحات کد و Commit/Push

- [x] دانلودر PIADE از `urlopen` عمومی خارج شد؛ درخواست‌ها با `build_opener` و Redirect Handler اختصاصی ارسال می‌شوند.
- [x] URL اولیه و تمام مقصدهای Redirect باید HTTPS، میزبان `zenodo.org` یا زیردامنهٔ آن، پورت پیش‌فرض/۴۴۳، بدون userinfo و بدون fragment باشند؛ Redirect به HTTP، file، FTP، دامنهٔ مشابه مهاجم یا میزبان غیرمجاز رد می‌شود.
- [x] فایل دانلود ابتدا در فایل موقت نوشته می‌شود؛ MD5 رسمی Zenodo قبل از جایگزینی فایل مقصد بررسی می‌شود؛ SHA-256 محلی در Manifest ثبت می‌شود.
- [x] تست‌های رد Scheme غیرمجاز، credential، host spoofing، پورت غیر ۴۴۳ و Redirect غیرمجاز اضافه/به‌روز شدند.
- [x] تست Fixture دانلودر PIADE بدون نیاز به شبکه، صحت checksum، SHA-256، رفتار فایل موجود و رد Redirect خارجی را پوشش می‌دهد.
- [x] Bandit از پوشهٔ Registry به کل `src/iot_sensor_integrity` گسترش یافت؛ حداقل Severity و Confidence هر دو Medium هستند و suppress/baseline برای دورزدن Gate استفاده نشده است.

### شواهد CI روی آخرین SHA کد

- آخرین SHA کد در این Snapshot: `b0933c64ab52937ce29eda1d413e1eab4758fdcdeeeaa9074582da9c34882b27`.
- Python CI #51122715043: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **۵۶۶ passed و ۱۸ skipped**؛ API **۶۲**، PostgreSQL **۲۶**، TimescaleDB **۱۵**، MQTT **۲۳**، Redis **۱۲**؛ Ruff موفق.
- Branch coverage Gate در هر دو Python: Registry **۸۵٪**، Quality Profiler **۹۰٪**، Dataset Card **۹۰٪**، Dataset CLI **۸۹٪**؛ مجموع **۸۸٫۸۰٪**؛ **۷۹ تست اختصاصی** در هر نسخه موفق.
- Mypy با `--check-untyped-defs` در Python 3.11 و 3.12: **Success: no issues found in 4 source files**.
- Bandit روی کل `src/iot_sensor_integrity` در هر دو Python: **All checks passed**؛ هیچ یافتهٔ Medium/High گزارش نشد.
- Clean OS #51122714929: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51122714967 و Software supply-chain/SBOM #51122714893 روی همین SHA موفق.
- Synthetic Benchmark #51118394328 روی SHA `12343f903a212c8eee11c74317d161a8e98a82d204b2095caf45b6e557b85821` نیز موفق است؛ این Run به SHA خودش نسبت داده می‌شود.

### محدودیت‌ها و ادامه کار

- تست دانلودر روی Fixture و CI بدون تماس با Zenodo انجام شده است؛ فایل خام رسمی PIADE هنوز برای اجرای تجربی Cross-Device دریافت و از نظر schema/units/labels/terms بازبینی نشده است.
- Adapter/CLI ارزیابی PIADE وجود دارد، اما تا دریافت Dataset خام، نگاشت معنایی مستقل و اجرای Holdout واقعی، هیچ Metric Cross-Domain تجربی گزارش نمی‌شود.
- Bandit کل بستهٔ اصلی Python را پوشش می‌دهد، اما SAST جامع همهٔ Workflowها، Docker/base imageها، IaC و کل زنجیرهٔ Supply Chain نیست.
- Mypy هنوز فقط چهار ماژول Dataset Registry/Quality/Card/CLI را بررسی می‌کند؛ تعمیم Type Checking به کل مخزن باز است.

---

## ممیزی نهایی دامنه احراز هویت و Credential — ۲۲ دسامبر ۲۰۲۶

این Snapshot ادامه کارهای موجود است و جایگزین تاریخچه Commitها/فازهای قبلی نیست. هدف، پوشش‌دادن تمام مسیرهای احراز هویت موجود در مخزن در یک معماری و ماتریس ردیابی واحد است.

### تکمیل مستندات و Commit/Push

- [x] سند انگلیسی `docs/AUTHENTICATION_ARCHITECTURE.md` برای Prometheus Bearer و MQTT Bridge mTLS تکمیل شد؛ جدول Credentialها، مسئولیت‌های استقرار، مرز Broker و مسیرهای CI نیز اضافه شدند.
- [x] سند جدید `docs/AUTHENTICATION_CREDENTIALS_MATRIX.md` ساخته شد و تمام Device HMAC، OIDC Access Token، MQTT certificates، Prometheus Bearer و PostgreSQL/Redis runtime credentials را با منبع، مصرف‌کننده، کنترل، Rotation و Owner فهرست می‌کند.
- [x] نمودار `docs/diagrams/authentication_flow.mmd` با چهار مرز Device HTTP، MQTT، Human OIDC و Prometheus بازنویسی شد.
- [x] راهنمای فارسی `AUTHENTICATION_CODE_WALKTHROUGH_FA.md` مسیرهای MQTT mTLS و Prometheus Bearer را به‌صورت کدبه‌کد شرح می‌دهد.
- [x] `SECURITY_AUTHENTICATION_FA.md` مرزبندی Credentialها، Broker mTLS و Token Exporter را پوشش می‌دهد.
- [x] `OIDC_RBAC_FA.md` محدوده خود را به هویت انسانی محدود می‌کند و به مرجع همه Credentialها لینک می‌دهد.
- [x] `MQTT_BRIDGE_FA.md` و `DISTRIBUTED_ONLINE_WORKER_FA.md` به ماتریس و معماری مرکزی ارجاع می‌دهند.
- [x] `FINAL_SECURITY_AUTHENTICATION_AUDIT_V1.6.md` و ماتریس ۱۷۱ الزام، وضعیت MQTT و Prometheus و مرزهای Production را ثبت می‌کنند.
- [x] README با آخرین SHA کد آزموده‌شده و لینک مستندات یکپارچه به‌روزرسانی شد.
- [x] هر فایل در Commit مستقل به شاخه `main` Push شد؛ هیچ تغییر اجرایی Python در این فاز انجام نشد.

### شواهد کد و CI

- SHA آخرین کد آزموده‌شده: `05b322bedecbfed726dab524eee397aec15d862e40042d1d6562f5e9ea629dab`.
- Python CI #51126502932: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **567 passed و 18 skipped**؛ 18 مورد به‌دلیل نصب‌نشدن Extraهای اختیاری در Job عمومی Skip شده‌اند.
- API/OIDC: **62 passed**؛ PostgreSQL 16: **26 passed**؛ Redis: **12 passed**؛ MQTT Bridge: **23 passed**؛ TimescaleDB: **15 passed**.
- Ruff موفق؛ Clean OS #51126502959 چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق؛ Gitleaks #51126503066 موفق.
- این شمارش‌ها مربوط به SHA کد بالا هستند. Commitهای مستنداتی این Snapshot به‌عنوان Commit کد آزموده‌شده معرفی نمی‌شوند.

### وضعیت نهایی دامنه احراز هویت

| مرز | وضعیت نرم‌افزار | مورد Production باز |
|---|---|---|
| Device HTTP HMAC | Implemented / CI | KMS/Vault/HSM، چرخش چند Worker/Host، TLS termination و Gateway واقعی |
| Human OIDC/JWT + RBAC | Implemented / CI | IdP عملیاتی، MFA، Login/Account lifecycle و Token issuance/refresh/revocation |
| MQTT Bridge mTLS | Implemented / CI | PKI/Broker واقعی، mTLS مجزای Publisherها، ACL واقعی، rotation/revocation و HIL |
| Prometheus Bearer | Implemented / CI | TLS/private networking برای Scrape غیرمحلی و Token rotation عملیاتی |
| Redis Replay/Rate Limit | Implemented / CI | HA/failover، ACL/TLS، persistence، capacity و monitoring |
| Audit | Local durable audit implemented | SIEM/WORM مرکزی، retention، tamper-evidence و alert routing |

**نتیجه:** دامنه نرم‌افزاری احراز هویت درخواستی مستند و قابل ردیابی شده است؛ این موضوع به معنی تکمیل تحویل نهایی کل پروژه یا پذیرش استقرار Production نیست. فازهای Partial/Blocked دیگر پروژه در ماتریس ۱۷۱ الزام و چک‌لیست تحویل حفظ می‌شوند.

---

## فاز گزارش بازتولیدپذیر پروژه مرجع و یکپارچگی Artifact — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی و Commit/Push

- [x] اجرای `iot-integrity reference-project` علاوه بر خروجی‌های قبلی، گزارش انسانی `evaluation_report.md` را با تنظیمات، معیارهای Point/Event، Health دیتابیس و محدودیت Detector تولید می‌کند.
- [x] `run_manifest.json` شامل پارامترهای اجرا، نسخه Python/NumPy/Pandas/Platform و SHA-256/size برای Dataset CSV، Metadata JSON، Prediction CSV، JSON report، Markdown report و SQLite DB ساخته می‌شود.
- [x] خود Manifest عمداً hash نمی‌شود تا ارجاع دوری ایجاد نشود؛ این مرز در فایل Manifest ثبت شده است.
- [x] گزارش Markdown Synthetic-only بودن داده را برجسته می‌کند و صریحاً هشدار می‌دهد که خروجی، اندازه‌گیری Plant واقعی یا اثبات عملکرد صنعتی نیست.
- [x] آزمون `tests/test_reference_project.py` اجرای سرتاسری، حضور Artifactها، پیکربندی ثبت‌شده و تطبیق SHA-256/size هر Artifact را از روی بایت‌های واقعی بررسی می‌کند.
- [x] راهنمای پروژه مرجع، Full Lab Workbook، README، ماتریس ۱۷۱ الزام و معیار پذیرش نهایی با خروجی‌های تازه هماهنگ شدند.
- [x] هر تغییر Source، Test و Documentation جداگانه Commit و Push شد.

### Commitهای این فاز

- `a60162a5` — تولید Markdown report و run manifest.
- `c8696e0e` — آزمون گزارش و صحت Hashها.
- `e48467e2` — اصلاح import لازم برای Verify فایل‌ها در تست.
- `89fad7c7` — اصلاح Markdown delimiters.
- `274bf598` — به‌روزرسانی راهنمای پروژه مرجع.
- `6a692b61` — ماتریس پوشش.
- `c4fe5ebf` — معیار پذیرش.
- `1e0f8f81` — Full Lab Workbook.
- `bf8e4e5f` — README.
 
### وضعیت CI

اجرای Python CI، Clean OS، Gitleaks و Supply-chain پس از تغییر Source/Test روی HEAD نهایی باید تا پایان بررسی شوند. SHA دقیق کد/تست و Run ID فقط پس از تکمیل Workflow ثبت می‌شوند؛ نتایج Commitهای میانی به SHA نهایی تعمیم داده نمی‌شوند.

### محدوده باقی‌مانده

- [x] تولید گزارش JSON/Markdown و Manifest هش‌محور در پروژه مرجع.
- [ ] اتصال قرارداد گزارش و Manifest مشترک به Synthetic Benchmark، Robustness Benchmark و Cross-Domain/PIADE.
- [ ] گزارش تجمیعی چندSeed شامل Bootstrap confidence interval، Effect Size، محدودیت Dataset و مقایسه زوجی.
- [ ] اجرای تجربی Cross-Domain با Dataset واقعی دارای مجوز، DOI/Hash و بازبینی مستقل schema/units/labels.
- [ ] تعمیم گزارش واقعی نوع حمله/حسگر/زمان با Prediction مستقل و Split بدون Leakage.

**مرز علمی:** این تغییر بهبود قابلیت بازتولید و بررسی صحت فایل‌های خروجی است؛ بهبود F1 یا تعمیم مدل را نشان نمی‌دهد و هیچ ادعای میدانی جدیدی ایجاد نمی‌کند.

---

## فاز گزارش تجمیعی Benchmark و Robustness با Manifest مستقل — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی و Commit/Push

- [x] ماژول مشترک `src/iot_sensor_integrity/evaluation/artifacts.py` برای تولید گزارش Markdown و Manifest هش‌محور ایجاد شد.
- [x] Synthetic Benchmark اکنون در کنار CSVها و `benchmark_summary.json`، فایل‌های `benchmark_report.md` و `benchmark_manifest.json` تولید می‌کند.
- [x] Manifest مربوط به Benchmark، SHA-256 و اندازه بایت Run CSV، Aggregate CSV، Pairwise Comparison CSV، Summary JSON و Markdown Report را ثبت می‌کند؛ Hash دیتاست‌ها و Detector configuration نیز در run metadata حفظ می‌شوند.
- [x] Robustness Benchmark اکنون `robustness_report.md` و `robustness_manifest.json` تولید می‌کند؛ Hash دیتاست‌ها و Fingerprint اغتشاش‌ها در Summary و Manifest ثبت می‌شوند.
- [x] Markdown report هر دو مسیر، سیاست جداسازی Ground Truth، جدول Aggregated Metrics، تنظیمات Seed/Level/Scenario، Fingerprintها و محدودیت Synthetic-only را نمایش می‌دهد.
- [x] تست‌های `tests/test_synthetic_benchmark.py` و `tests/test_robustness_benchmark.py` تمام خروجی‌های مورد انتظار، وجود فایل، byte size و SHA-256 را از روی بایت‌های واقعی Verify می‌کنند.
- [x] Workflow `.github/workflows/synthetic-benchmark.yml` برای هر دو Manifest فایل/Hash/size را دوباره بررسی می‌کند؛ مسیر تغییر ماژول مشترک به Triggerهای Push/PR اضافه شد.
- [x] راهنمای Synthetic Benchmark، Robustness Testing، README، QA Report، معیار پذیرش و ماتریس ۱۷۱ الزام به‌روزرسانی شدند.
- [x] تمام تغییرات Source، Test، Workflow و Documentation جداگانه Commit و Push شدند.

### Commitهای این فاز

- `3cbeb918` — ماژول مشترک Report/Manifest.
- `f4f9a568` — اتصال Synthetic Benchmark به گزارش و Manifest.
- `0634065a` — اتصال Robustness Benchmark به گزارش و Manifest.
- `512ee0ef` — تست صحت Artifactهای Synthetic Benchmark.
- `35ca29f9` — تست صحت Artifactهای Robustness.
- `bdec28ed`, `d78624b9` — حذف JSON importهای بلااستفاده.
- `2edaab33` — ثبت Detector/Scenario configuration در Report/Manifest.
- `8a325b2d`, `e4c90219` — تکمیل تست‌های configuration و Manifest.
- `79e3722a` — اعتبارسنجی مستقل Manifest در Workflow Benchmark.
- `5f48c7a7` — ماتریس پوشش.
- `c0d304d4` — معیار پذیرش.
- `db68d651`, `348902e0` — راهنماهای Benchmark و Robustness.
- `13896221` — README.
- `8f19d02f` — Quality Assurance Report.

### CI و پذیرش

- [ ] Python CI روی زنجیره نهایی Source/Test باید کامل شود؛ تا قبل از پایان Run، PASS اعلام نمی‌شود.
- [ ] Synthetic/Robustness Benchmark روی ده Seed × سه Level و تمام Scenarioها باید با Validator جدید تکمیل شود.
- [ ] Clean OS، Gitleaks و Supply-chain audit روی آخرین SHA مرتبط باید بررسی شوند.
- [ ] Runهای مربوط به Commitهای میانی که به‌دلیل Push بعدی Cancel شده‌اند، شاهد پذیرش نهایی محسوب نمی‌شوند.

### محدوده باقی‌مانده

- [x] گزارش JSON/Markdown و Manifest برای Reference Project، Synthetic Benchmark و Robustness Benchmark.
- [ ] تعمیم همین قرارداد به Cross-Domain/PIADE و گزارش‌های ارزیابی خارج از این سه مسیر.
- [ ] اجرای تجربی Cross-Domain روی فایل خام دارای مجوز، DOI/Terms و schema/units/labels تأییدشده؛ هیچ نتیجه واقعی تا این زمان ثبت نشده است.
- [ ] ارزیابی Cross-Device/Cross-Plant، Holdout مستقل، کالیبراسیون روی داده واقعی و پذیرش Gateway/HIL.
- [ ] بهبود علمی Baselineها، تحلیل خطا، ablation، اصلاح آزمون‌های آماری متعدد و مقایسه روی داده مستقل.

**مرز علمی:** Report و Manifest یکپارچگی و قابلیت ردیابی Artifactها را بررسی می‌کنند؛ بهبود Accuracy/F1 یا تعمیم مدل را نشان نمی‌دهند. تمام Benchmarkهای این فاز مصنوعی و آموزشی‌اند.

---

## فاز گزارش JSON/Markdown و Manifest برای Cross-Domain و PIADE CLI — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی و Commit/Push

- [x] ماژول مشترک `write_cross_domain_report_bundle()` در `evaluation/artifacts.py` اضافه شد.
- [x] `iot-integrity cross-domain-evaluate` علاوه بر JSON report، Markdown report و Manifest تولید می‌کند.
- [x] `iot-integrity piade-evaluate` نیز همان قرارداد خروجی را دارد؛ ورودی raw CSV، اندازه بایت و SHA-256 ثبت می‌شود.
- [x] Manifest ورودی‌ها، provenance مبدأ/مقصد، sensor mapping، time basis، prediction hash، derived input hashes و SHA-256/size دو گزارش خروجی را ثبت می‌کند؛ خودش را Hash نمی‌کند.
- [x] Markdown report شامل داده مبدأ/مقصد، Domain/Device/License/Citation، Point/Event metrics، mapping حسگرها، پوشش Scored/Unscored، input hashes و محدودیت‌ها است.
- [x] برای PIADE، label policy صریحاً «operational impairment, not cybersecurity attack» را حفظ می‌کند.
- [x] تست‌های `tests/test_cross_domain_evaluation.py` و `tests/test_piade_adapter.py` با Fixture مصنوعی وجود سه فایل و تطبیق SHA-256/byte size ورودی‌ها و خروجی‌ها را Verify می‌کنند.
- [x] راهنمای Cross-Domain، README، QA Report، معیار تحویل و ماتریس پوشش به‌روز شدند.

### Commitهای این فاز

- `8baca80e` — writer گزارش و Manifest برای Cross-Domain.
- `802ff849` — اتصال CLI به report bundle برای Cross-Domain و PIADE.
- `5bed5c99` — تست بسته گزارش Cross-Domain.
- `a677a6f4` — حفظ Dataset metadata در Manifest.
- `34f12d95` — import لازم برای Verify مسیرهای Artifact در تست.
- `3bb37ea2` — تست provenance فایل خام PIADE در Manifest.
- `9fe8cc2b` — مستندات Cross-Domain.
- `104c2179` — ماتریس ۱۷۱ الزام.
- `92caa422` — README.
- `046ab432` — معیار پذیرش.
- `d17c8868` — گزارش QA.

### شواهد و مرزهای باز

- [ ] Python CI روی زنجیره نهایی CLI/Test و Synthetic/Robustness Benchmark باید کامل شود؛ PASS تا پایان Run اعلام نمی‌شود.
- [x] Fixtureهای نرم‌افزاری مسیرهای Cross-Domain/PIADE، ساخت Report/Manifest و Hashهای ورودی/خروجی را کنترل می‌کنند.
- [ ] فایل خام رسمی PIADE دریافت و از نظر مجوز، DOI/Terms، Schema، واحد، label semantics و نگاشت حسگرها بازبینی نشده است.
- [ ] هیچ Metric تجربی Cross-Device/Cross-Plant در این فاز تولید نشده؛ نتایج Fixture مصنوعی‌اند.
- [ ] اجرای PIADE واقعی و Holdout مستقل با داده دارای مجوز، کالیبراسیون، تحلیل خطا و پذیرش میدانی باز است.

**مرز علمی:** Report/Manifest تمامیت فایل و provenance را مستند می‌کنند؛ به‌خودی‌خود صحت برچسب، سازگاری فیزیکی حسگرها یا عملکرد واقعی مدل را اثبات نمی‌کنند.

---

## فاز Manifest یکپارچگی برای دیتاست مصنوعی — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی و Commit/Push

- [x] تابع `write_dataset()` در `simulation/dataset_builder.py` بدون تغییر امضای قبلی و دو مقدار بازگشتی، پس از نوشتن CSV و Metadata فایل `*.manifest.json` می‌سازد.
- [x] Manifest نوع `iot-sensor-integrity-synthetic-dataset`، شناسه دیتاست، مبدأ Synthetic، Seed، Level، تعداد نمونه، نسخه Generator و استاندارد Timestamp را ثبت می‌کند.
- [x] برای CSV داده و Metadata JSON، مسیر نسبی، SHA-256 و اندازه دقیق بایت با Hash کردن Streaming ثبت می‌شود.
- [x] Manifest عمداً خودش را Hash نمی‌کند و این مرز در فایل نوشته می‌شود.
- [x] تست جدید `tests/test_dataset_writer_manifest.py` وجود هر سه فایل، سازگاری Metadata، اندازه و Hash واقعی بایت‌ها، تعداد ردیف‌های CSV و تکرارپذیری Hashهای CSV/Metadata با Seed و Level یکسان را کنترل می‌کند.
- [x] راهنمای پروفایل دیتاست‌ها، README، ماتریس ۱۷۱ الزام و معیار پذیرش نهایی هماهنگ شدند.

### Commitهای این فاز

- `a2f03f91` — نوشتن Manifest برای Dataset Builder.
- `84b63af9` — تست Hash و reproducibility دیتاست.
- `d53c44ee` — راهنمای پروفایل دیتاست.
- `60c7792a` — لینک README.
- `4496084e` — ماتریس ۱۷۱ الزام.
- `09ea5261` — معیار پذیرش.

### شواهد CI

- Python CI #51151561830 روی SHA کد/تست `84b63af9e149e8c252c68b67beae4ee32acb2b4e6d0348d9949939c0d6bbb348`: **۷/۷ Job موفق**.
- Python 3.11 و 3.12 هرکدام **۵۶۹ passed و ۱۸ skipped**؛ دو Gate اختصاصی Dataset/PIADE به‌ترتیب **۷۹** و **۲۴ تست موفق**؛ پوشش گزارش‌شده **۸۸٫۸۰٪** و **۹۰٫۴۱٪**؛ Mypy در پنج فایل بدون خطا؛ Ruff موفق.
- Integrationهای مستقل: API/OIDC **۶۲ passed**؛ PostgreSQL 16 **۲۶ passed**؛ Redis **۱۲ passed**؛ MQTT Bridge **۲۳ passed**؛ TimescaleDB **۱۵ passed**.
- Clean OS #51151562406 روی همین SHA: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51151914128 روی Snapshot مستنداتی `1213963480355641857a4a261401b62fccf2e23cc4976440ebd1494f67f1791b` موفق شد؛ پس از Commitهای نهایی QA/README/MATRIX، اسکن نهایی HEAD جدید باید جداگانه بررسی شود.
- Synthetic multi-seed Benchmark #51151524462 و سایر Workflowهای وابسته به SHAهای خودشان جداگانه ردیابی می‌شوند؛ نتایج هیچ‌گاه به SHA دیگر تعمیم داده نمی‌شوند.

### محدوده باقی‌مانده

- [x] Manifest خام CSV و Metadata در دیتاست مصنوعی.
- [ ] امضای دیجیتال Manifest یا attestation منشأ مستقل.
- [ ] انتقال کلید/Artifact به Object Storage امن، Backup/Retention و registry توزیع‌شده.
- [ ] تأیید انسانی Schema، Units، Sensor Mapping و Label Semantics برای هر Dataset خارجی.
- [ ] تأیید License/DOI/Terms و اجرای Cross-Domain تجربی روی داده دارای مجوز.
- [ ] تأیید روی Plant/Gateway واقعی و HIL.

**مرز علمی و امنیتی:** Hash فقط تغییر بایت فایل پس از تولید را آشکار می‌کند؛ صحت معنایی، Label، واحد فیزیکی، مجوز استفاده یا اصالت ناشر را به‌تنهایی اثبات نمی‌کند. داده‌های این Builder همچنان Synthetic هستند.

---

## فاز گزارش سه‌گانه برای فرمان Point-Level evaluate — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی و Commit/Push

- [x] تابع مشترک `write_point_evaluation_bundle()` در `evaluation/artifacts.py` اضافه شد.
- [x] CLI `iot-integrity evaluate` پیش از خواندن/ارزیابی، وجود CSV و ستون‌های `sensor_id`, `value`, `label` را کنترل می‌کند؛ فایل ناقص یا Sensor ID ناموجود رد می‌شود.
- [x] منطق Baseline `robust_zscore` و `point_metrics()` تغییر نکرده است.
- [x] اجرای موفق، JSON report، Markdown report و Manifest تولید می‌کند. Manifest SHA-256 و byte size ورودی CSV و دو Report را ذخیره می‌کند؛ خود Manifest را Hash نمی‌کند.
- [x] Report تنظیمات حسگر/Threshold، کل ردیف‌ها و ردیف‌های حسگر انتخاب‌شده، Point metrics و محدودیت‌ها را ثبت می‌کند. صریحاً اعلام می‌کند provenance/units/label semantics استنتاج نشده‌اند و Event metrics محاسبه نمی‌شوند.
- [x] تست جدید `tests/test_point_evaluation_cli.py` سه فایل، تطبیق Hash/size و رد CSV بدون ستون Label را کنترل می‌کند.
- [x] تست مسیر Manifest برای Windows/Linux با `pathlib.Path` مستقل از جداکننده فایل اصلاح شد.
- [x] راهنمای مستقل `docs/POINT_EVALUATION_REPORT_BUNDLE_FA.md` ایجاد و README، QA Report، ماتریس و معیار پذیرش به‌روز شدند.

### Commitهای این فاز

- `66788165` — Writer گزارش Point-Level و Manifest.
- `da9ce2da` — اتصال CLI evaluate به بسته گزارش.
- `b67ac226` — تست سه خروجی و Hash.
- `f0ed1990` — اصلاح مسیر Artifact برای Windows/Linux.
- `a05e8278` — حذف f-string اضافی گزارش که Ruff آن را رد کرده بود.
- `2915323e` — راهنمای Point-Level.
- `029f1574` — README.
- `cfec7002` — ماتریس ۱۷۱ الزام.
- `437919af` — معیار پذیرش.
- `ab209b6e` — QA Report.
- `3196eace` — به‌روزرسانی SHA/شواهد در README.

### شواهد قطعی CI روی SHA کد/تست

- Python CI #51152953959 روی SHA `a05e82785abf2e75fabc566c54a4ede3302e76876688b6e2a1f38c08f0e6ffaf`: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **571 passed و 18 skipped**؛ ۱۸ Skip به‌دلیل Extraهای اختیاری نصب‌نشده در Job عمومی است.
- Integrationهای مستقل: API/OIDC **62**، PostgreSQL **26**، Redis **12**، MQTT **23**، TimescaleDB **15** تست موفق.
- دو Gate اختصاصی Dataset/PIADE: **79** و **24** تست موفق؛ پوشش گزارش‌شده **88.80%** و **90.41%**؛ Mypy در پنج فایل بدون خطا؛ Ruff موفق.
- Clean OS #51152954810: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51152954807 و SBOM #51152954812 روی همین SHA موفق.
- Synthetic multi-seed Benchmark #51152954789 روی همان SHA موفق شد: ۱۸۰ اجرای پایه، ۱٬۲۶۰ اجرای Robustness، ۱۸ و ۴۲ Aggregate، ۶۰ مقایسه زوجی و ۲۱۰ Perturbation SHA-256 fingerprint؛ Validatorها و Upload Artifact موفق، شناسه Artifact برابر 17588000842.

### محدوده باقی‌مانده

- [x] گزارش JSON/Markdown/Manifest برای Reference Project، Synthetic Benchmark، Robustness، Cross-Domain/PIADE CLI و Point-Level single-sensor CLI.
- [ ] اتصال قرارداد گزارش و Manifest به باقی CLIهای داده/پیش‌پردازش و همه مسیرهای آموزشی که هنوز فقط خروجی ساده دارند.
- [x] Benchmark کامل #51152954789؛ validator گزارش/Manifest و Artifact upload موفق شدند.
- [ ] Event-Level metrics و Detection Delay در فرمان تک‌حسگر `evaluate`؛ این فرمان عمداً Point-only است.
- [ ] PIADE رسمی، مجوز/DOI/Terms، تأیید Schema/Units/Labels و اجرای تجربی Cross-Device/Cross-Plant.
- [ ] HIL/Gateway واقعی، کالیبراسیون/Validation روی Plant، Holdout مستقل و پذیرش Production.

**مرز علمی:** Report و Manifest سلامت بایت Artifact را می‌سنجند؛ اعتبار Label، منشأ Dataset، واحد فیزیکی، مجوز، صحت فرایند یا عملکرد میدانی را اثبات نمی‌کنند. فرمان evaluate یک Baseline آماری تک‌حسگر و Point-Level است.

---

## فاز تکمیل بسته خروجی CLIهای generate و dataset — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی و Commit/Push

- [x] Writer مشترک `write_generated_dataset_bundle()` در `evaluation/artifacts.py` اضافه شد.
- [x] فرمان `iot-integrity generate` خروجی CSV، Metadata و Manifest ایجاد می‌کند؛ Manifest SHA-256 و byte size دو Artifact اصلی را ثبت می‌کند.
- [x] Metadata شامل Dataset ID مبتنی بر SHA-256، Synthetic data origin، Generator version، run configuration، تعداد ردیف/حسگر، توزیع Label و Attack Records است.
- [x] اگر `--attack` غیر از `none` باشد، `--sensor-id` اجباری است؛ نبود آن قبل از تولید داده رد می‌شود.
- [x] `event_id` حمله از نوع حمله و Seed ساخته می‌شود؛ اجرای یکسان با Seed/پارامتر ثابت، CSV و Hash تکرارپذیر تولید می‌کند.
- [x] فرمان `iot-integrity dataset` اکنون مسیر Manifest را در JSON خروجی نشان می‌دهد، علاوه بر مسیر CSV و Metadata.
- [x] تست‌های `tests/test_generate_cli_manifest.py` و `tests/test_dataset_writer_manifest.py` Hash/size، Metadata، خروجی CLI، deterministic output و الزام Sensor ID را Verify می‌کنند.
- [x] راهنمای مستقل `docs/GENERATED_STREAM_BUNDLE_FA.md` به‌روزرسانی شد؛ README، QA Report، ماتریس ۱۷۱ الزام و معیار تحویل نیز همگام شدند.

### Commitهای این فاز

- `ac8d6cb` — اتصال Generate CLI به Metadata/Manifest و Event ID قطعی.
- `77c49e21` — تست Generate CLI برای Manifest، Attack و Reproducibility.
- `d10af8b` — راهنمای Generated Stream Bundle.
- `e4135ff` — نمایش Manifest path در Dataset CLI و تست.
- `de8c5c2` — اصلاح Dataset CLI test برای حداقل معتبر ۱۰۰۰ نمونه در Level 2 و نهایی‌سازی این زنجیره.

### شواهد قطعی CI

- Python CI #51156269243 روی SHA `de8c5c21f060b125d604daab8e804e8a3276d13c8c168882bf3b1977f2443c85`: **۷/۷ Job موفق**.
- Python 3.11 و 3.12 هرکدام **575 passed و 18 skipped**.
- API/OIDC **62**، PostgreSQL **26**، Redis **12**، MQTT Bridge **23**، TimescaleDB **15** تست موفق.
- دو Gate اختصاصی Dataset/PIADE: **79** و **24** تست موفق؛ Coverage برابر **88.80%** و **90.41%**؛ Mypy در پنج فایل بدون خطا؛ Ruff موفق.
- Clean OS #51156269121: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51156269146 روی همین SHA موفق.

Synthetic multi-seed Benchmark #51152954789 روی SHA قبلی `a05e827` موفق شد: ۱۸۰ اجرای پایه، ۱٬۲۶۰ اجرای Robustness، ۱۸/۴۲ تجمیع، ۶۰ مقایسه زوجی، ۲۱۰ Fingerprint و Artifact upload موفق. نتیجه به SHA خودش نسبت دارد.

### مواردی که همچنان باز می‌مانند

- [x] CSV/Metadata/Manifest برای Generate و Dataset CLI.
- [ ] امضای دیجیتال یا attestation منشأ Manifestها؛ Hash تنها کنترل تغییر بایت است.
- [ ] تأیید انسانی License/DOI/Terms، schema، واحد، sensor mapping و label semantics دیتاست‌های خارجی.
- [ ] اجرای تجربی PIADE/Cross-Domain روی فایل رسمی مجاز و Holdout واقعی مستقل.
- [ ] Event-Level metrics در فرمان تک‌حسگر `evaluate`؛ آن فرمان عمداً Point-Level است.
- [ ] HIL/Gateway واقعی، کالیبراسیون Plant و پذیرش زیرساخت Production.

---

## فاز اتصال ModelArtifactRegistry به چرخهٔ پایش و ثبت lineage در Snapshot — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی انجام‌شده

- [x] `ModelMonitoringReport` فیلد nullable `model_artifact_sha256` دارد.
- [x] در صورت اتصال `ModelArtifactRegistry`، `ModelMonitor.evaluate()` پیش از محاسبه/ثبت هر Window نسخهٔ مدل را از Registry دریافت و Artifact را Verify می‌کند؛ Digest ثبت‌شده فقط پس از Verify در Report قرار می‌گیرد.
- [x] CLI پایش تک‌پنجره‌ای و Daemon با گزینهٔ `--model-registry-dir` به Registry وصل شده‌اند.
- [x] مدل ثبت‌نشده یا Artifact دستکاری‌شده Fail-Closed است؛ CLI پیش از ایجاد Snapshot خاتمه می‌یابد و Daemon فایل CSV ناموفق را در Inbox باقی می‌گذارد.
- [x] Manifest پردازش Daemon، SHA مدل را در هر Window موفق ثبت می‌کند.
- [x] اعتبارسنجی مرکزی Report فقط SHA-256 lowercase شصت‌وچهار کاراکتری یا None را می‌پذیرد.
- [x] SQLite و PostgreSQL در جدول `model_monitoring_snapshots` ستون nullable `model_artifact_sha256` را ذخیره می‌کنند؛ Insert، latest query و monitoring history این مقدار را حفظ و بازیابی می‌کنند.
- [x] SQLite قدیمی در `SQLiteStore.initialize()` با `ALTER TABLE ... ADD COLUMN` به‌صورت additive به‌روز می‌شود؛ ردیف‌های قدیمی مقدار NULL می‌گیرند.
- [x] Migration افزایشی Alembic با شناسه `0006_model_artifact_digest` بعد از `0005_online_event_outbox` به زنجیره اضافه شد؛ در صورت وجود ستون، Migration آن را دوباره ایجاد نمی‌کند و Downgrade فقط همین ستون را حذف می‌کند.
- [x] PostgreSQL Schema، Health Check و migration owner path با ستون جدید همگام شدند.
- [x] Dashboard read-only مقدار Model Artifact Digest را در تاریخچه نشان می‌دهد.
- [x] مستندات Model Monitoring، Database Schema، Distributed Worker، گزارش نهایی، README، QA Report، ماتریس ۱۷۱ الزام و معیار تحویل به‌روز شدند.

### تست‌های افزوده/تکمیل‌شده

- [x] ModelMonitor: Digest مدل Verifyشده در report و `to_dict()` ظاهر می‌شود؛ فایل tampered رد می‌شود.
- [x] CLI: نسخه ثبت‌شده موفق؛ SHA خروجی و SQLite برابر Registry؛ نسخه ثبت‌نشده و فایل tampered پیش از DB write رد می‌شوند.
- [x] Daemon: SHA ثبت‌شده در SQLite و processed-manifest یکسان؛ مدل ناموجود باعث Retry در Inbox و عدم ذخیره Snapshot می‌شود.
- [x] SQLite: Digest معتبر در latest/history بازیابی می‌شود؛ Digest نامعتبر رد می‌شود؛ DB قدیمی بدون ستون با حفظ ردیف‌های قبلی مهاجرت می‌کند.
- [x] Alembic/SQLite: دیتابیس Legacy حاوی جدول قدیمی پایش حفظ می‌شود؛ Upgrade به 0006، Downgrade به 0005 و Upgrade مجدد آزموده می‌شود.
- [x] PostgreSQL: Digest در Snapshot و latest/history بازیابی می‌شود؛ Migration chain به 0006 می‌رسد؛ Runtime Role migration revision را درست گزارش می‌کند.
- [x] Dashboard: Digest هر Snapshot در ستون تاریخچه نمایش داده می‌شود و برای Snapshot قدیمی مقدار NULL را نگه می‌دارد.

### Commitهای مهم این فاز

- `27afd809` — اتصال ModelMonitor به Registry و بازگرداندن Digest تأییدشده.
- `f0cc98a2` — اعتبارسنجی و normalize کردن SHA در Snapshot.
- `19de83b4`, `484f8017` — ستون Digest در SQLite/PostgreSQL Schema.
- `09fbce85` — Migration افزایشی 0006.
- `e2db7b35`, `7a581e4b` — ذخیره/Query Digest در SQLite و PostgreSQL.
- `c42105ff`, `f8a0d317` — اتصال CLI و Daemon به Registry.
- `369a07a2`, `81340a4f`, `0488b4bb` — تست ModelMonitor، CLI و Daemon.
- `7ae5b7f4`, `cef97fc8`, `faa2f8c2`, `253ffea0` — تست Migration، persistence و PostgreSQL.
- `21e8b05d`, `0ddcacfc`, `848bb2ff` — نمایش Digest در Dashboard و تست.
- `e66ee4c0`, `9add9583` — سازگاری SQLite قدیمی و Health Check PostgreSQL.
- `c1847d6d`, `eadda565`, `570ff1ba` — رفع قطعه تکراری Schema PostgreSQL، تکمیل Schema، و اصلاح انتظار Revision در تست Runtime Role.
- `5d768388`, `620a2a9c`, `fd84d71f`, `bf7cda7c` — راهنماهای Monitoring، Database، Distributed Worker و گزارش نهایی.
- `c0227e17`, `33d9ce34`, `7696b96f`, `ee94c46b` — Matrix، Acceptance، README و QA Report.
 
### شواهد نهایی CI روی SHA کد/تست

- SHA کد/تست پذیرفته‌شده: `570ff1ba6cf8e474a4f6d383ed073f41ba658b1abf74ec3a08bdca5f37b4d413`.
- Python CI #51165866693: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **586 passed و 18 skipped**؛ ۱۸ Skip به‌دلیل Extraهای اختیاری نصب‌نشده در Job عمومی است.
- Integrationهای مستقل: API/OIDC **62**، PostgreSQL **26**، Redis **12**، MQTT Bridge **23**، TimescaleDB **15** تست موفق.
- دو Gate اختصاصی Dataset/PIADE: **79** و **24** تست موفق؛ Coverage برابر **88.80%** و **90.41%**؛ Mypy پنج فایل بدون خطا؛ Ruff موفق.
- Clean OS #51165866928: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51165867034 روی همان SHA موفق.
- SBOM #51165146235 روی SHA کد نزدیک قبلی `eadda565` موفق؛ تغییر بعدی فقط تست Revision و اسناد بود و وابستگی Runtime تغییر نکرد.

### وضعیت باقیماندهٔ Model Lifecycle / Monitoring

- [x] Registry verification به CLI و Daemon متصل شد.
- [x] SHA مدل در Report، SQLite/PostgreSQL Snapshot، latest/history، Dashboard و Manifest Daemon ثبت می‌شود.
- [x] Migration افزایشی 0006 و حفظ Snapshotهای قدیمی آزموده شد.
- [ ] امضای دیجیتال Artifact/Manifest و verification زنجیره اعتماد.
- [ ] Registry/object storage امن و توزیع‌شده، KMS/Vault/HSM و هماهنگی چندمیزبانه.
- [ ] rollback/promotion workflow و policy رسمی approval برای مدل جدید.
- [ ] Scheduler مرکزی چندWorker، Exactly-once در Crash بین DB Commit و Archive Manifest، retention/rotation و Backup/DR.
- [ ] Alert routing مرکزی، OpenTelemetry/SIEM و Dashboard چندکاربره/RBAC.
- [ ] Calibration و Holdout مستقل با داده واقعی مجاز.

**مرز امنیتی:** SHA، اتصال بایت‌های یک فایل به یک Window پایش را فراهم می‌کند؛ امضای ناشر، provenance مستقل، سلامت runtime process، کیفیت پیش‌بینی یا صحت اندازه‌گیری حسگر را اثبات نمی‌کند. Registry فعلی محلی و single-filesystem است.

---

### نقطهٔ ادامه بعدی پروژه

پس از تکمیل Model Registry → Monitoring lineage، گلوگاه نرم‌افزاری بعدی در ماتریس، **Sensor Trust Scoring** است. پیاده‌سازی کنونی در `detection/trust_score.py` یک heuristic وزن‌دار با hard veto احراز اصالت است و خودش تصریح می‌کند احتمال کالیبره‌شده نیست. کار بعدی باید یک روش reproducible برای انتخاب operating point/وزن/آستانه روی Validation labels مستقل، گزارش Reliability/Calibration metrics و کنترل عدم‌نشت بسازد؛ تا قبل از اجرای داده مجاز واقعی، نتیجه فقط Validation/CI-tested باقی می‌ماند و نباید Calibration میدانی معرفی شود.

---

## فاز کالیبراسیون گروه‌محور Sensor Trust Score و کنترل نشت Holdout — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی انجام‌شده

- [x] شاخص پایه `detection/trust_score.py` بدون تغییر معنایی باقی ماند: خروجی آن همچنان heuristic و غیر احتمالاتی است.
- [x] ماژول مستقل `detection/trust_calibration.py` با NumPy هسته‌ای اضافه شد؛ وابستگی Runtime جدیدی ندارد.
- [x] چهار Split اجباری و مستقل هستند: Weight-Fit، Calibration، Operating و Holdout.
- [x] Group ID برای هر ردیف اجباری است و هر شناسهٔ حسگر/دستگاه/Session باید بین هر چهار Split disjoint باشد؛ هم‌پوشانی با خطای Leakage متوقف می‌شود.
- [x] وزن‌های چهار Feature غیر از Authentication، فقط روی Weight-Fit و با Youden J انتخاب می‌شوند؛ وزن‌ها نرمال و در صورت نبود Utility مثبت، Uniform Fallback با پرچم آشکار فعال می‌شود.
- [x] سهم Authentication ثابت است؛ `message_authentic=False` همواره Hard Veto است، باید Label صفر داشته باشد، امتیاز/احتمال صفر می‌گیرد و توسط هیچ Threshold پذیرفته نمی‌شود.
- [x] نگاشت احتمالاتی Platt فقط با Calibration Split برازش می‌شود؛ شیب غیرمنفی مقید است.
- [x] آستانه فقط با Operating Split انتخاب می‌شود؛ قید `max_false_accept_rate` و `min_trusted_recall` اعمال می‌شوند؛ حالت غیرقابل‌تحقق Fail-Closed است.
- [x] Holdout در هیچ مرحلهٔ وزن‌دهی/Platt/Threshold استفاده نمی‌شود؛ Brier، Log Loss، ECE، MCE، Reliability Bins و Decision Metrics فقط پس از Fit روی Holdout محاسبه می‌شوند.
- [x] Baseline سادهٔ Brier از شیوع کلاس در Calibration محاسبه و روی Holdout ارزیابی می‌شود؛ Labelهای Holdout برای تنظیم Baseline به کار نمی‌روند.
- [x] Policy در `to_dict()` وزن‌ها، Platt، Threshold، تعداد نمونه و Groupهای مستقل، نرخ‌های Operating، Calibration Prevalence و Metricهای Holdout را ثبت می‌کند.
- [x] Prediction API هیچ آرگومان Label ندارد و فقط State ثابت Policy را اجرا می‌کند.
- [x] APIهای `CalibratedSensorTrustPolicy`، `fit_calibrated_sensor_trust_policy` و `predict_sensor_trust_policy` از `iot_sensor_integrity.detection` Export شده‌اند.
- [x] README، راهنمای Trust، راهنمای مستقل `docs/SENSOR_TRUST_CALIBRATION_FA.md`، ماتریس ۱۷۱ الزام، معیار پذیرش و QA Report به‌روز شدند.

### تست‌های افزوده

- [x] وزن‌های غیرمنفی با مجموع یک و Hard Veto احراز اصالت.
- [x] Group Leakage بین هر دو Split.
- [x] عدم تطابق Label با Authentication failure.
- [x] Platt غیرنزولی و API پیش‌بینی بدون Label.
- [x] انتخاب آستانهٔ شدنی با False-Accept/Recall constraints و رد Fail-Closed در حالت غیرقابل‌تحقق.
- [x] Brier، Log Loss، ECE، MCE، Reliability Bin count و Calibration-prevalence Brier baseline.
- [x] تست ضدنشت: تغییر Labelهای Holdout وزن‌ها، Platt و Threshold را تغییر نمی‌دهد و فقط Metricهای Holdout را تغییر می‌دهد.
- [x] رد Featureهای NaN/Inf/out-of-range و Feature schema نامعتبر.

### Commitهای مهم این فاز

- `942682f4` — پیاده‌سازی group-disjoint trust calibration.
- `e15434d4` — حداقل Support کلاس‌ها در Splitها و تعداد گروه‌ها.
- `0c093d3c`, `67b95953` — تست‌های اولیه و اصلاح Helper تست.
- `480d5ded` — Export عمومی API از detection package.
- `306f0795`, `f3333a4b` — راهنمای کالیبراسیون و تکمیل سند Trust Score.
- `085add32` — لینک README.
- `e2ebdc67`, `c77e4414` — اصلاح و ثبت وضعیت ردیف ۱۱۹ ماتریس.
- `a012e0f3`, `17be5e06` — Brier baseline فقط با شیوع Calibration Split.
- `9c1eb27f` — مستندسازی Baseline ضدنشت.
- `72088ad3` — ذخیره Operating Metrics، Group Counts و Calibration Prevalence در Policy.
- `e14d6d8f` — تست ثابت‌بودن Fit در برابر تغییر Labelهای Holdout.
- `b2080735`, `9319db19` — معیار تحویل و QA Report.

### شواهد نهایی CI

- SHA کد/تست: `e14d6d8f4ba268033ead067b3bbc8b44620cae472ea37537396d7c20422b9825`.
- Python CI #51176400710: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **597 passed و 18 skipped**؛ ۱۸ Skip مربوط به Extraهای اختیاری نصب‌نشده در Job عمومی است.
- Integrationها: API/OIDC **62**، PostgreSQL **26**، Redis **12**، MQTT Bridge **23**، TimescaleDB **15** تست موفق.
- Dataset/PIADE Gateها: **79** و **24** تست موفق؛ Coverage به‌ترتیب **88.80%** و **90.41%**؛ Mypy پنج فایل بدون خطا؛ Ruff موفق.
- Clean OS #51176400416: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51176400652 روی همان SHA موفق.
- SBOM #51176369064 روی SHA `72088ad30f35f8e7f35703519964c093b484c5db4a4e1d4c09ef3941ea2a2535` موفق؛ بعد از آن وابستگی Runtime جدیدی اضافه نشد.

### مرز علمی/عملیاتی و موارد باز

- [x] پیاده‌سازی نرم‌افزاری انتخاب وزن، Platt و Operating Point با چهار Split ضدنشت.
- [x] گزارش Reliability/Calibration و Decision Metrics روی Holdout مستقل در قرارداد نرم‌افزاری.
- [ ] دریافت و بررسی مجوز Dataset واقعی، DOI/Terms و پروتکل مستقل Ground Truth.
- [ ] Cross-Device/Cross-Time واقعی، Split بر اساس دستگاه/سایت/دوره و Holdout بیرون از دستگاه/سایت.
- [ ] Confidence Interval، اثر اندازه، Calibration Stability بین دستگاه‌ها و تغییر Operating Mode.
- [ ] Calibration Drift در Model Monitoring و مسیر Alert/Review.
- [ ] ذخیره/بازیابی نسخه‌بندی‌شدهٔ Policy کالیبره‌شده در Model Registry، با Hash و Approval/Priority.
- [ ] تأیید فیزیکی قیدها/Signal Quality و case study با متخصص فرایند.

**مرز:** خروجی `calibrated_trust_probability` احتمال Label عملیاتی تعریف‌شده توسط مالک داده است، نه اثبات صحت فیزیکی اندازه‌گیری. تست‌های CI، الگوریتم و جلوگیری از Leakage را می‌سنجند؛ Calibration میدانی را اثبات نمی‌کنند.

---

### نقطهٔ ادامه بعدی پروژه

گام نرم‌افزاری بعدی **ذخیره، بازیابی و اجرای نسخه‌بندی‌شدهٔ Policy کالیبره‌شده در ModelArtifactRegistry** است: تعریف Schema Version برای Policy، serialization/deserialization سخت‌گیرانه، Hash verification، تست Tamper/rollback، و وصل‌کردن نسخهٔ Policy به Online Trust Prediction و Model Monitoring. دادهٔ واقعی/مجوزدار و کالیبراسیون میدانی همچنان به‌عنوان کار وابسته به منبع خارجی باز خواهند ماند.

---

## فاز ثبت Immutable Policy در Model Registry و اجرای Online/Monitoring — ۲۲ دسامبر ۲۰۲۶

### تکمیل‌های تأییدشده

- [x] `CalibratedSensorTrustPolicy.from_dict()` با Schema Version 1 و اعتبارسنجی سخت‌گیرانهٔ تمام Fieldها، وزن‌ها، پارامتر Platt، Threshold، شمار نمونه/گروه، Operating Metrics، Holdout Metrics و Reliability Bins.
- [x] ثبت Policy با `register_sensor_trust_policy` به‌صورت JSON Envelope و بدون Deserialize یا اجرای فایل مدل.
- [x] الزام SHA-256 برای Bundle دادهٔ چهار Split و پروتکل مستقل Label؛ مقادیر `dataset_fingerprint` و `label_policy_fingerprint` در payload و Registry Metadata نگهداری می‌شوند.
- [x] Version immutable `model_name@version`؛ تغییر وزن/Platt/Threshold/Metadata نیازمند نسخهٔ تازه است.
- [x] Loader `load_registered_sensor_trust_policy` نوع Artifact، الگوریتم، Framework، Tag، Schema، Path containment، اندازه حداکثر 1 MiB، byte size و SHA-256 بایت‌های دقیق خوانده‌شده را پیش از JSON Parse بررسی می‌کند.
- [x] JSON دارای Duplicate Key، NaN/Infinity، Schema ناشناخته، فیلد ناقص/اضافی، Fingerprint نامعتبر یا mismatch میان Envelope و Registry Index رد می‌شود.
- [x] `OnlineSensorIntegrityMonitor.load_trust_policy()` Policy نسخه‌دار را Verify می‌کند؛ `predict_trust()` بدون Label کار می‌کند و SHA/Version/Dataset Fingerprint/Label Policy Fingerprint را همراه نتیجه برمی‌گرداند.
- [x] Snapshot جریان EWMA/CUSUM بایت Policy را در خود کپی نمی‌کند؛ بعد از Restart باید Version دقیق دوباره از Registry Verify و بارگذاری شود.
- [x] `ModelMonitor` با همان Model Name/Version، Artifact Policy را Verify می‌کند؛ SHA در `ModelMonitoringReport` و Monitoring Snapshot ذخیره می‌شود.
- [x] APIهای `RegisteredSensorTrustPolicy`، `register_sensor_trust_policy`، `load_registered_sensor_trust_policy` و `load_sensor_trust_policy` از Registry Export شده‌اند.
- [x] README، راهنمای Model Registry، راهنمای Sensor Trust، ماتریس، معیار تحویل و QA Report به‌روز شدند.

### تست‌های این فاز

- [x] Schema round-trip و اعتبارسنجی Payload دستکاری‌شده.
- [x] عدم ثبت Policy بدون هر دو Fingerprint.
- [x] ثبت immutable/idempotent و بازیابی byte-identical.
- [x] تغییر محتوای فایل بدون تغییر اندازه و رد SHA-256.
- [x] تغییر Label Policy Fingerprint در Index و کشف mismatch با Envelope.
- [x] رد Model Artifact عمومی، Tag نادرست و Envelope JSON با Duplicate Key/NaN/Schema ناشناخته.
- [x] Prediction آنلاین با نسخهٔ Verifyشده و Hard Veto احراز اصالت.
- [x] الزام بارگذاری مجدد Policy بعد از Restart.
- [x] ثبت SHA Policy در Model Monitoring Snapshot SQLite.
- [x] رد Version ثبت‌نشده.

### Commitهای کلیدی این فاز

- `2a3182e5` — اتصال Registry Policy به Online Sensor Monitor.
- `becfe748` — تست Online inference و الزام Reload پس از Restart.
- `5175ccf9`, `5910d2e3` — مستندات Registry و Trust Runtime.
- `627b379f`, `7855620d` — اعتبارسنجی سخت‌گیرانه Schema و محدودکردن خواندن Artifact.
- `fe9868e5` — جلوگیری از Import چرخه‌ای Detection از Registry.
- `dcae232e` — تست Identity در Online و Monitoring Persistence.
- `fc4e23b4`, `a551f0cf`, `25737ebd` — الزام و Binding دو Fingerprint مستقل.
- `64d407cf` — تست mismatch میان provenance Metadata و Artifact.
- `f9b815f9`, `7bb93281` — مستندات Dataset/Label Fingerprint و قرارداد Registry.
- `14dbe8d7`, `7cd8a72b` — برگرداندن و Export کردن Registered Policy identity.
- `ce49e493`, `6ab9c6bb` — استفاده از Identity برگشتی Verified Loader و تست provenance آنلاین.
- `fe4af81a` — خواندن و Verify روی یک رکورد Immutable Metadata برای جلوگیری از TOCTOU index reread.
- `934b8844` — اصلاح پیام خطای Fail-Closed.
- `c36be120` — تست تشخیص Tamper بایت‌های هم‌اندازه.

### شواهد نهایی CI

- SHA کد/تست: `c36be1203ffda982b15001c38899d041e25043e92f99d2f727b1df7dfbc23586`.
- Python CI #51183254190: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **618 passed و 18 skipped**؛ ۱۸ Skip مربوط به Extras اختیاری نصب‌نشده در Job عمومی است.
- Integrationها: API/OIDC **62**، PostgreSQL **26**، Redis **12**، MQTT Bridge **23**، TimescaleDB **15** تست موفق.
- Dataset/PIADE Gateها: **79** و **24** تست موفق؛ Coverage به‌ترتیب **88.80%** و **90.41%**؛ Mypy پنج فایل بدون خطا؛ Ruff موفق.
- Clean OS #51183254247: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51183254159 روی همین SHA موفق.
- SBOM #51182556775 روی SHA `934b88443086921f9f30ffb9be61ea510ac19045a229ae92ed49e47531ae5eae` موفق؛ تغییرات بعدی هیچ وابستگی Runtime جدیدی اضافه نکردند.

### موارد باز بعد از فاز

- [ ] امضای دیجیتال/attestation با کلید مستقل و Trust Root؛ Hash فعلی در برابر تغییر هم‌زمان Index و Artifact توسط میزبان متخاصم مصون نیست.
- [ ] KMS/Vault/HSM، Remote Object Storage، ACL و Rotation برای Registry مرکزی.
- [ ] Approval، promotion/rollback و policy release gate برای نسخهٔ جدید.
- [ ] Calibration drift monitoring روی Probability/Label Window و Alert routing با آستانه‌های تأییدشده.
- [ ] داده واقعی دارای مجوز، پروتکل Ground Truth مستقل، Cross-Device/Cross-Time Holdout و Confidence Interval.
- [ ] HIL/Plant validation و پذیرش Production.

**مرز:** ثبت Version و SHA هویت بایت Policy را نسبت به Metadata محلی تثبیت می‌کند؛ امضای ناشر یا اصالت مستقل Metadata را ثابت نمی‌کند. احتمال خروجی نیز نسبت به Label عملیاتی مالک داده است، نه حقیقت فیزیکی حسگر.

---

### نقطهٔ ادامه بعدی پروژه

گام نرم‌افزاری بعدی: **Trust Calibration Drift Monitoring**. لازم است Probabilityهای خروجی Policy نسخه‌دار و Labelهای Window فقط در زمان ارزیابی، وارد یک پایشگر مستقل شوند؛ Brier/Log-Loss/ECE و False-Accept/Trusted-Recall در پنجره‌های زمان‌دار محاسبه و با baseline ثبت‌شدهٔ Holdout مقایسه شوند. هر هشدار باید فقط به معنی افت Calibration/Operating Metrics باشد، نه اثبات حمله. مسیر online inference نباید برای پیش‌بینی به Label دسترسی داشته باشد. داده واقعی، آستانه‌های عملیاتی و تأیید کارشناس همچنان وابستگی بیرونی خواهند بود.

---

## فاز Trust Calibration Drift Monitoring، CLI پس از Inference، تاریخچه Append-only و Dashboard — ۲۳ دسامبر ۲۰۲۶

### پیاده‌سازی انجام‌شده

- [x] `TrustCalibrationDriftMonitor.from_registry()` نسخهٔ دقیق Policy را از ModelArtifactRegistry بارگذاری و SHA-256، Dataset Fingerprint و Label Policy Fingerprint را Verify می‌کند.
- [x] مسیر ارزیابی Drift از مسیر Online Prediction جدا است؛ Predictor هیچ Labelی دریافت نمی‌کند. Label فقط در مرحلهٔ post-inference و پس از دریافت Ground Truth مستقل وارد Evaluator می‌شود.
- [x] `message_authentic=False` باید هم Label صفر و هم Probability صفر داشته باشد؛ ناسازگاری Fail-Closed است.
- [x] Window دارای Support کافی، Brier Score، Log Loss، ECE، MCE، False-Accept Rate و Trusted Recall را محاسبه و با Holdout baseline و قیدهای ثبت‌شدهٔ Policy مقایسه می‌کند.
- [x] وضعیت‌های `ok`، `alert` و `insufficient_samples` مستقل‌اند؛ Window ناکافی هرگز به‌عنوان سالم ثبت نمی‌شود.
- [x] CLI یک‌باراجرای `iot-integrity-trust-monitor` اضافه/تکمیل شد؛ CSV پس از Inference را با هشت ستون اجباری، Header یکتا، سقف 64 MiB/حداکثر ردیف، تطبیق Policy SHA/Version/Fingerprint و اعتبارسنجی Label/Probability می‌خواند.
- [x] گزینهٔ `--fail-on-non-ok` بعد از Persist گزارش برای `alert` یا `insufficient_samples` کد خروج ۲ می‌دهد؛ خطای Parse/Identity/Storage کد ۱ می‌دهد و DSN/Credential در Error output افشا نمی‌شود.
- [x] SQLite و PostgreSQL گزارش‌ها را در جدول مجزای `trust_calibration_monitoring_snapshots` ذخیره می‌کنند؛ SHA Policy، دو Fingerprint، Window ID، شمار Labelها، وضعیت، Metrics، Deltaها و Alerts محفوظ‌اند.
- [x] `window_id` برای هر `model_name@version` یکتا است؛ Retry با JSON یکسان idempotent است و استفاده مجدد از همان ID با محتوای متفاوت رد می‌شود.
- [x] Migration افزایشی Alembic با شناسه `0007_trust_cal_drift` از `0006_model_artifact_digest` منشعب شد؛ جدول و Index تاریخچه را می‌سازد و مسیر Upgrade/Downgrade/Re-upgrade آزموده شده است.
- [x] Runtime Role در PostgreSQL فقط SELECT/INSERT دارد؛ UPDATE/DELETE روی جدول Drift اعطا نمی‌شود.
- [x] Dashboard Streamlit صفحهٔ Read-only مستقل برای Trust Calibration History دارد؛ Metricهای PSI/Latency با Calibration Drift مخلوط نشده‌اند.
- [x] تست‌های Monitor، CLI، tampered policy، policy mismatch، insufficient window، SQLite idempotency/conflict، PostgreSQL persistence، migration lifecycle، Runtime permissions و Dashboard helper/page وجود دارند.
- [x] README، Model Monitoring Guide، Trust Calibration Guide، ماتریس ۱۷۱ الزام، Final Delivery Acceptance و QA Report به‌روز شدند.

### Commitهای مهم این فاز

- `0cc998d8` — تفکیک `storage_status` از status ارزیابی در خروجی CLI.
- `e1ac5324` و `e63bbe56` — مستندات CSV پس از Inference و فرمان پایش Drift.
- `dbb1a7a9` — تست‌های CLI برای Policy identity، Label/Probability و خطاهای CSV.
- `ec67b9bf` — ثبت فرمان پایش Drift در README.
- `d92147cb` — حذف Import بلااستفاده pytest برای رفع Ruff در Clean OS.
- `89b87111` — به‌روزرسانی شواهد و لینک‌های README.
- `64b163dc` — Matrix پذیرش GH-23.
- `25e58162` — Final Delivery Acceptance.
- `fcba4ed0` — QA Report.
 
### شواهد قطعی CI روی SHA کد/تست

- SHA کد/تست پذیرفته‌شده: `d92147cb6ff71c7738345aa244a90d851ec104dc199a5bf977543ba70d4102d4`.
- Python CI #51255364976: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **644 passed و 18 skipped**؛ ۱۸ Skip به دلیل Extraهای اختیاری نصب‌نشده در Job عمومی است.
- Integrationهای مستقل: API/OIDC **62**، PostgreSQL **27**، Redis **12**، MQTT Bridge **23**، TimescaleDB **15** تست موفق.
- Dataset/PIADE Gateها: **79** و **24** تست موفق؛ Coverage به‌ترتیب **88.80%** و **90.41%**؛ Mypy پنج فایل بدون خطا؛ Ruff موفق.
- Clean OS #51255364809: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51255364865 روی همین SHA موفق.
- SBOM #51254967573 روی SHA پایهٔ کد `0cc998d` موفق؛ Commitهای بعدی شامل مستندات و تست CLI بودند و هیچ Dependency Runtime تازه‌ای اضافه نشد.

### مرز علمی/امنیتی و موارد باز

- [x] اعتبارسنجی Identity Policy و تفکیک Label از Online Prediction.
- [x] Brier/Log-Loss/ECE/MCE/False-Accept/Trusted Recall و Window status.
- [x] SQLite/PostgreSQL Append-only history، Idempotency و منع UPDATE/DELETE برای Runtime Role.
- [x] Migration 0007، تست PostgreSQL واقعی، Runtime permission و Dashboard.
- [ ] Label adjudication واقعی توسط مرجع مستقل و دارای صلاحیت؛ CSV به‌تنهایی استقلال Label را اثبات نمی‌کند.
- [ ] دادهٔ واقعی دارای مجوز، Cross-Device/Cross-Time/Plant holdout، Confidence Interval و اعتبارسنجی Thresholdهای هشدار.
- [ ] Alert Routing مرکزی، Outbox/Retry، OpenTelemetry/SIEM و تأیید انسانی.
- [ ] Scheduler چندمیزبانه، هماهنگی چندWorker، Retention/Partition، Backup/DR و PITR.
- [ ] امضای دیجیتال Policy/Manifest، KMS/Vault/HSM، Trust Root مستقل، Remote Object Storage و Approval/Promotion/Rollback.
- [ ] HIL/Plant/Gateway واقعی، Load/Failover، Production rollout و پذیرش امنیتی نهایی.

**مرز:** CI صحت نرم‌افزار، ذخیره تاریخچه، idempotency، Migration و حداقل دسترسی Runtime را تأیید می‌کند؛ Calibration صنعتی یا حمله/خرابی فیزیکی را اثبات نمی‌کند. Alert فقط افت معیارها نسبت به Holdout baseline و Label عملیاتی را نشان می‌دهد.

---

### نقطهٔ ادامه بعدی پروژه

گام نرم‌افزاری بعدی **Prometheus Alert/Recording Rule templates و اعتبارسنجی promtool** است: Ruleهای مستقل برای نبود Snapshot، Window ناکافی، Brier/Log-Loss/ECE degradation، False-Accept increase و Trusted-Recall drop بساز؛ labelها باید ثابت و کم‌کاردینالیتی باشند و هیچ Policy/Window/Sensor ID در label قرار نگیرد. Ruleها تا زمان تصویب SLO فقط Template هستند و نباید Production threshold تلقی شوند. اتصال Alertmanager، Notification، OTel/SIEM و تأیید انسانی در گام بعد باقی می‌ماند.

---

## فاز Export متریک‌های Prometheus برای Trust Calibration Drift — ۲۳ دسامبر ۲۰۲۶

### تکمیل

- [x] جمع‌آوری متریک آخرین Window ذخیره‌شده را با trust_calibration_history(limit=1) دریافت می‌کند.
- [x] Metricهای sample/trusted/untrusted count، status، timestamp/age، Brier، Log-Loss، ECE/MCE، False-Accept و Trusted Recall اضافه شدند.
- [x] وضعیت‌های ok، alert و insufficient_samples با Gaugeهای One-hot و Labelهای ثابت صادر می‌شوند.
- [x] *_available برای Metricهای محاسبه‌نشده اضافه شد؛ در Window ناکافی مقدار جعلی صفر به‌عنوان Brier/ECE یا نرخ واقعی صادر نمی‌شود.
- [x] دسته‌های Alert محدود و ثابت‌اند؛ متن Alert خام و شناسه حسگر، مدل/نسخه، Policy SHA، Fingerprintها و Window ID به Label تبدیل نمی‌شوند.
- [x] در نبود Snapshot، latest_window_present=0 و status/alert gauges صفر صادر می‌شوند.
- [x] Scrape فقط آخرین Window Persisted را می‌خواند؛ هیچ Label یا Prediction تازه‌ای تولید نمی‌کند.
- [x] README، راهنمای Distributed Worker/Prometheus و Model Monitoring به‌روز شدند.

### تست‌ها

- [x] Metric exposition برای Alert Window و مقادیر Calibration/Operating.
- [x] عدم انتشار Labelهای حساس و پرکاردینالیتی.
- [x] تفکیک insufficient_samples و عدم انتشار Metric ساختگی.
- [x] نبود Snapshot و وضعیت Present/Status/Alert.
- [x] Fake Store/Collector و بستن اتصال‌ها.

### Commitهای این فاز

- ad383db6 — Exporter آخرین Trust Calibration Window و Gaugeهای ثابت.
- 888a1775 — تست Exposition/Cardinality و وضعیت ناکافی.
- 6031fb3e — راهنمای متریک‌های ثابت در Distributed Online Worker.
- eb69b80d — اتصال مستندات Model Monitoring به Prometheus.
- 9712dc2c — README و لینک متریک‌های Trust.
- 6b740bcf — کنترل تکمیلی Runtime PostgreSQL برای رد DELETE روی تاریخچه Calibration.

### شواهد نهایی CI

- SHA کد/تست: 6b740bcf889b398f17c272f0480e96482af0104940dde6f5de4613b060fae989.
- Python CI #51256972140: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام 647 passed و 18 skipped.
- Integrationها: API/OIDC 62، PostgreSQL 27، Redis 12، MQTT 23، TimescaleDB 15.
- Dataset/PIADE Gateها 79 و 24؛ Coverage 88.80% و 90.41%؛ Mypy پنج فایل بدون خطا؛ Ruff موفق.
- Clean OS #51256972133: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12.
- Gitleaks #51256972139 روی همان SHA موفق.
- SBOM #51256739802 روی SHA ad383db6 موفق؛ تغییرات بعدی هیچ وابستگی Runtime جدیدی اضافه نکردند.

### موارد باز پس از تکمیل Exporter

- [ ] Prometheus alert rules/recording rules با SLOهای مورد تأیید مالک سامانه.
- [ ] راه‌اندازی Alertmanager، مسیر Notification و اتصال OTel/SIEM.
- [ ] Scheduler/Worker پایدار برای ساخت Windowهای Labelدار؛ Exporter فقط آخرین داده ذخیره‌شده را می‌خواند.
- [ ] Retention، Backup/DR، HA/Failover و هماهنگی چندمیزبانه.
- [ ] امضای Policy/Artifact، KMS/Vault/HSM، Trust Root مستقل و Approval/Promotion/Rollback.
- [ ] داده واقعی دارای مجوز، Ground Truth مستقل، Cross-Device/Cross-Time/Plant Holdout، Confidence Interval و اعتبارسنجی HIL/Production.

**مرز:** متریک‌های Prometheus پایش‌پذیری Snapshot ذخیره‌شده را می‌افزایند؛ محاسبهٔ Calibration، تولید Label، تشخیص حمله یا اقدام عملیاتی را انجام نمی‌دهند.

---

### نقطهٔ ادامه بعدی پروژه

گام نرم‌افزاری بعدی نمونه Alert/Recording Rules و اعتبارسنجی پیکربندی Prometheus است. Ruleها در `prometheus/trust_calibration_rules.yml` پیاده‌سازی شدند؛ یک فایل مرجع واحد، Recording/Alert Ruleهای کم‌کاردینالیتی و پنج سناریوی semantic test دارند. Workflow مستقل Prometheus 3.17.0 هر دو فرمان `promtool check rules --lint=all --lint-fatal` و `promtool test rules` را اجرا کرده و موفق شده است. Threshold/Durationها همچنان نمونه‌اند و تا تصویب SLO نباید Production-ready تلقی شوند.


---

## فاز Prometheus Recording/Alert Rules برای Trust Calibration Drift — ۲۳ دسامبر ۲۰۲۶

### پیاده‌سازی انجام‌شده

- [x] یک منبع واحد برای Ruleها در `prometheus/trust_calibration_rules.yml` نگه‌داری شد؛ فایل/تست تکراری `deploy/prometheus/trust_calibration_alerts.yml` حذف شد.
- [x] Group اول Recording Ruleهای وضعیت One-hot، Window age و Categoryهای محدود را می‌سازد.
- [x] Group دوم Alertهای Snapshot missing/stale، insufficient samples، Drift کلی، Brier/Log-Loss/ECE degradation، False-Accept/Trusted Recall و Exporter unhealthy را تعریف می‌کند.
- [x] Category `insufficient_samples_or_class_support` نیز به Recording Rules اضافه شد تا تمام Alert Categoryهای ثابت Exporter پوشش داده شوند.
- [x] Labelهای Rule محدود به مقادیر ثابت و Severity هستند؛ شناسهٔ Policy/Window/حسگر/Feature/Dataset/Fingerprint به Label تبدیل نمی‌شود.
- [x] Ruleها فقط آخرین Snapshot Persisted را رصد می‌کنند؛ Window یا Label تولید نمی‌کنند و اقدام خودکار روی Policy/حسگر انجام نمی‌دهند.
- [x] آستانه ۹۰۰ ثانیه و Durationهای ۵/۱۵ دقیقه در فایل به‌عنوان نمونه معرفی شده‌اند و نیازمند تطبیق با Cadence/SLO محیط مقصد هستند.
- [x] تست `tests/test_prometheus_rules.py` ساختار YAML، یکتایی Group/Rule Name، ثابت‌بودن Labelها، عدم استفاده از شناسه‌های پرکاردینالیتی، Categoryهای لازم و جداسازی missing/stale/insufficient/degradation را بررسی می‌کند؛ اگر `promtool` در محیط نصب باشد، `promtool check rules` نیز اجرا می‌شود.
- [x] README، Distributed Online Worker Guide، ماتریس ۱۷۱ الزام، Final Delivery Acceptance و QA Report به‌روز شدند.

### Commitهای مهم این فاز

- `7a50d8d8` — ثبت Category کمبود نمونه در Prometheus Recording Rules.
- `d7bbdb2e` — افزودن لینک Template Ruleها به README.
- `69c99f9d` و `c4da0eec` — حذف Template و تست تکراری برای حفظ یک منبع واحد.
- `c5d7c6a0` و `a4f5939a` — به‌روزرسانی شواهد و لینک‌های README.
- `3dd2b290` — به‌روزرسانی Matrix.
- `03d94d37` — به‌روزرسانی Final Delivery Acceptance.
- `0a2056d6` — به‌روزرسانی QA Report.

### شواهد قطعی CI روی SHA کد/تست

- SHA: `c4da0eec2ce61b0fc15ff10f10427ea2be585729c5f6934faffb1ccb07661354`.
- Python CI #51259037980: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **651 passed و 18 skipped**؛ ۱۸ Skip به‌دلیل Extraهای اختیاری نصب‌نشده در Job عمومی است.
- Integrationها: API/OIDC **62**، PostgreSQL **27**، Redis **12**، MQTT Bridge **23**، TimescaleDB **15** تست موفق.
- Dataset/PIADE Gateها: **79** و **24** تست موفق؛ Coverage برابر **88.80%** و **90.41%**؛ Mypy پنج فایل بدون خطا؛ Ruff موفق.
- Clean OS #51259037977: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51259038095 روی همان SHA موفق.
- SBOM #51256739802 روی SHA پایهٔ Runtime `ad383db6` موفق؛ تغییرات بعدی Runtime Dependency جدیدی اضافه نکردند.

### محدودیت‌ها و موارد باز

- [x] Recording/Alert Ruleهای نمونه و آزمون ساختار/Label/cardinality.
- [ ] اجرای `promtool` در CI اجباری یا اضافه‌کردن ابزار pinned به Job مستقل؛ در CI فعلی تست promtool فقط در صورت نصب ابزار اجرا می‌شود.
- [ ] Alertmanager Receiver، Secret File/Secret Store، TLS، Grouping، Inhibition، Retry/Repeat و routing به Webhook/Email/On-call/SIEM.
- [ ] SLO و Thresholdهای عملیاتی مصوب؛ ۹۰۰ ثانیه و ۵/۱۵ دقیقه صرفاً مقادیر نمونه‌اند.
- [ ] Retention/Partition، Backup/DR/PITR و بازیابی تاریخچهٔ Calibration.
- [ ] Label adjudication واقعی، دادهٔ مجاز Cross-Device/Cross-Time/Plant، Confidence Interval و اعتبارسنجی HIL/Production.

**مرز:** Rule Templateها وضعیت ثبت‌شده را به Signal عملیاتی تبدیل می‌کنند؛ گیرنده/ارسال اعلان یا اقدام خودکار روی حسگر را فعال نمی‌کنند. Alert اثبات حمله یا خرابی فیزیکی نیست.

---

### نقطهٔ ادامه بعدی پروژه

گام بعدی **Retention، Backup و Disaster Recovery تاریخچهٔ Trust Calibration** است: طراحی retention policy و پاک‌سازی idempotent بر اساس زمان نگه‌داری مصوب، export/backup شامل Report JSON و هویت Policy/Fingerprintها، manifest با SHA-256، Restore آزمایشی به دیتابیس خالی، و تست سازگاری Migration 0007 و Runtime Role. قبل از تعیین مدت نگه‌داری یا حذف خودکار، باید سیاست حفظ شواهد و الزامات حقوقی مالک سامانه مشخص شود. Webhook واقعی، Secret Manager/PKI، Alertmanager HA، On-call و OTel/SIEM همچنان به محیط مقصد وابسته‌اند.

---

## فاز Alertmanager امن برای Trust Calibration و اعتبارسنجی amtool — ۲۳ دسامبر ۲۰۲۶

### پیاده‌سازی انجام‌شده

- [x] Template مرجع در `alertmanager/alertmanager.yml.example` ثبت شد؛ هیچ سرویس Alertmanager یا Receiver واقعی در CI راه‌اندازی نمی‌شود.
- [x] Root Route از Receiver خنثی `discard-unmatched` استفاده می‌کند و تنها allowlist ده Alert مشخص `IotTrustCalibration...` با Severity برابر warning به Webhook Trust می‌روند.
- [x] Grouping فقط `alertname` و `severity` است؛ Policy/Window/Sensor ID و Fingerprint به Group Key اضافه نمی‌شوند.
- [x] URL Webhook از Secret File با `url_file` خوانده می‌شود؛ URL/Token واقعی در YAML یا Git ثبت نشده است.
- [x] TLS peer verification روشن است، حداقل TLS 1.2 است و Redirect غیرفعال است؛ مسیر CA و Client Certificate/Key به‌صورت Secret-mounted placeholder تعریف شده‌اند.
- [x] `send_resolved=false` با رفتار مستندات و تست‌ها یکسان است.
- [x] تست‌ها allowlist، discard receiver، Grouping محدود، URL file، TLS validation، عدم Redirect، نبود Secret واقعی و نبود Inhibition خاموش‌کنندهٔ Categoryهای مستقل را بررسی می‌کنند.

### Commitهای مهم

- `ddfd4bec` — Template امن Alertmanager با Secret-backed URL/TLS.
- `6adcedd5` — تست Route، allowlist و TLS/Secret settings.
- `f6fa9eeb` — Workflow مستقل amtool check-config.
- `2ec08add` — مستندات اولیهٔ Trust Routing.
- `5142988c`، `68f16804` — README و اصلاح دقیق send_resolved.
- `d1ec04d9` — ممیزی و مستندکردن مسیر Alertmanager.

### شواهد پذیرش

- [x] Workflow #51261294528 روی SHA `f6fa9eeb7e5396576734c2643df26662fb1e5089a60378e4d6fb89e59506f886` با Alertmanager `v0.35.1` و دستور `amtool check-config --enable-feature=utf8-strict-mode` موفق شد.
- [x] خروجی CLI: `Checking '/etc/alertmanager/alertmanager.yml.example' SUCCESS`.
- [x] URL آزمون از دامنه رزروشده `.invalid` و فایل Secret موقت با مجوز محدود استفاده می‌کند؛ هیچ Webhook یا Notification واقعی ارسال نشد.
- [x] Python CI #51261199717 روی SHA `6adcedd56e005ee49f2ce3584cfcb63e0c3d552899778b903787bd8e8847ae3c`: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **655 passed و 18 skipped**.
- [x] API/OIDC 62، PostgreSQL 27، Redis 12، MQTT 23، TimescaleDB 15؛ Dataset/PIADE Gateها 79/24؛ Coverage 88.80%/90.41%؛ Mypy و Ruff موفق.
- [x] Clean OS #51261199812: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Gitleaks #51262358018 روی SHA مستنداتی `ea8612f9` موفق؛ اجرای جدید Gitleaks روی آخرین Commitهای مستنداتی باید در پایان این فاز کنترل شود.

### محدودیت‌ها و موارد باز

- [x] Template امن، allowlist و check-config با amtool اعتبارسنجی شده‌اند.
- [ ] provision کردن Secret واقعی و CA/Client Certificate در Secret Manager محیط مقصد.
- [ ] TLS/mTLS handshake و Webhook delivery واقعی، Retry/Backoff، Deduplication و Receiver API contract.
- [ ] Alertmanager HA/Clustering، Alertmanager Notification routing، On-call و OTel/SIEM.
- [ ] تصویب SLO، Severity/Repeat Interval و سیاست send_resolved با مالک مقصد.
- [ ] آزمون End-to-end از Snapshot persisted تا دریافت Notification در محیط مجاز.

**مرز:** amtool پیکربندی را Parse/Validate می‌کند؛ ارسال اعلان، صحت Secret مقصد، اتصال TLS واقعی یا رفتار Receiver را اثبات نمی‌کند. هیچ Rule یا Route به‌طور خودکار حسگر را خاموش یا Policy را تغییر نمی‌دهد.

---

### نقطهٔ ادامه بعدی پروژه

Retention، Backup و Disaster Recovery تاریخچهٔ Trust Calibration را تکمیل کن؛ شامل retention policy مصوب، export/backup با SHA-256 manifest، Restore آزمایشی، سازگاری SQLite/PostgreSQL، migration 0007، runtime privileges و آزمون حفظ provenance. حذف خودکار سوابق تا زمان تصویب مدت نگه‌داری و سیاست حفظ شواهد مجاز نیست.



---

## تکمیل هماهنگ‌سازی عملیاتی چرخش کلید بین Workerها — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی انجام‌شده در مخزن

- [x] ابزار اپراتوری `iot-integrity-reload-device-keys` به‌عنوان entry point نصب‌شدنی به `pyproject.toml` اضافه شد.
- [x] ماژول `src/iot_sensor_integrity/security/key_reload.py` فهرست صریح JSON از URLهای مستقیم Workerها را می‌خواند؛ حداکثر ۱۲۸ مقصد.
- [x] مقصد غیرمحلی فقط با HTTPS پذیرفته می‌شود؛ HTTP صرفاً برای loopback و آزمون محلی مجاز است. URL دارای user-info، query، fragment، مسیر اشتباه و مقصد تکراری رد می‌شود.
- [x] توکن OIDC اپراتور فقط از `IOT_DEVICE_KEY_RELOAD_BEARER_TOKEN` خوانده می‌شود و در CLI argument، URL، گزارش یا Log قرار نمی‌گیرد.
- [x] اجرای `--dry-run` فقط فهرست مقصدها را اعتبارسنجی می‌کند؛ اجرای اصلی درخواست‌ها را ترتیبی می‌فرستد و پس از شکست یک Worker نیز مقصدهای بعدی را امتحان می‌کند.
- [x] پاسخ فقط وقتی موفق شمرده می‌شود که HTTP 2xx و شامل `status=reloaded`، `scope=this_api_process` و `request_id` معتبر باشد؛ شکست جزئی Exit Code غیرصفر می‌دهد.
- [x] HTTP Redirect دنبال نمی‌شود؛ تست HTTP واقعی 302 اثبات می‌کند که کلاینت مقصد جایگزین را فراخوانی نمی‌کند و Bearer token را به آن منتقل نمی‌کند.
- [x] گزارش و Runbook فارسی، معماری انگلیسی، ماتریس Credential، نمودار توالی، README و ممیزی امنیت احراز هویت با رفتار واقعی ابزار همگام شدند.
- [x] Workflow پذیرش تمیز Windows/Ubuntu توسعه یافت تا هر دو Console Entry Point نصب و اجرا شوند؛ `iot-integrity-reload-device-keys --help` در هر چهار Runner موفق شد.
- [x] اشکال مستقل آرشیو Trust Calibration در serialization زمان `observed_at` به ISO-8601 اصلاح و تست‌های tampering/manifest با قرارداد schema هماهنگ شدند؛ این اصلاح برای سبزشدن کامل CI لازم بود.

### شواهد آزمون نهایی

- SHA کد و تست آزموده‌شده: `224de7deb294e6e3a47254c490ad708a0d4e2bd47d744dc86d7c91af648c0830`.
- Python CI #51273073116: **۷ از ۷ Job موفق**.
- Python 3.11: **678 passed، 18 skipped**؛ Python 3.12: **678 passed، 18 skipped**.
- API/OIDC: **62 passed**؛ PostgreSQL 16: **27 passed**؛ Redis 7: **12 passed**؛ TimescaleDB: **15 passed**؛ MQTT Bridge: **23 passed**؛ Ruff موفق.
- Clean OS acceptance #51273312687 روی Workflow commit `21f902ecd2fd65f93e30972cbde4da183d8c913ea7950c18815fb09dd180715a`: **۴ از ۴ Runner موفق**؛ هر دو CLI در Windows/Ubuntu و Python 3.11/3.12 اجرا شدند.
- Gitleaks #51273312683 روی همان Workflow SHA: موفق.
- ۱۸ مورد Skip در دو Unit suite عمومی به‌دلیل نصب‌نشدن Extraهای اختیاری در همان Job هستند؛ مسیرهای API/OIDC، Redis، PostgreSQL، TimescaleDB و MQTT در Jobهای مستقل با وابستگی‌ها و سرویس‌های خود اجرا شدند.

### مرزهای باقی‌مانده و مسئولیت استقرار

- [x] اجرای ترتیبی Reload برای فهرست صریح Workerها در کد مخزن پیاده‌سازی و آزموده شده است.
- [ ] Service Discovery و نگهداری خودکار فهرست کامل Workerهای زنده هنوز وجود ندارد؛ اپراتور باید Inventory معتبر را از orchestrator تأمین کند.
- [ ] Rollback توزیع‌شده و تضمین اتمیک چرخش در کل ناوگان وجود ندارد؛ در شکست جزئی باید نتیجه هر پردازه بررسی و وضعیت کلیدها reconcile شود.
- [ ] KMS/Vault/HSM و Secret delivery متمرکز، TLS termination و چرخه Certificateها به زیرساخت واقعی نیاز دارند.
- [ ] IdP عملیاتی، MFA، Login/Account lifecycle و صدور/تمدید/ابطال Token خارج از مسئولیت Resource Server این مخزن هستند.
- [ ] Redis HA/Failover و سخت‌سازی ACL/TLS/Persistence، PKI و ACL واقعی Broker، SIEM/WORM، Gateway/HIL و Load Test Production هنوز انجام نشده‌اند.

**نتیجه این فاز:** ابزار هماهنگ‌سازی اپراتوری برای URLهای مستقیم Workerها، تست، Workflow پذیرش cross-platform و مستندات مربوطه تکمیل و روی `main` Push شدند. این موضوع تکمیل نرم‌افزاری دامنه احراز هویت درخواستی را تقویت می‌کند، اما به معنی Production readiness یا پایان همه ۱۷۱ الزام پروژه نیست.


---

## تکمیل نرم‌افزاری Integrity و Provenance آرشیو Trust Calibration — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی انجام‌شده

- [x] قابلیت Export/Verify/Restore افزایشی و idempotent موجود بررسی شد؛ از ایجاد ابزار تکراری جلوگیری شد.
- [x] امضای اختیاری Ed25519 روی JSON Canonical Manifest اضافه شد؛ امضا در Sidecar مستقل `manifest.signature.json` ذخیره می‌شود.
- [x] کلید خصوصی در آرشیو کپی نمی‌شود؛ فایل PEM خصوصی باید خارج از Git/Bundle و با مجوز محدود نگهداری شود.
- [x] Key ID و SHA-256 Fingerprint کلید عمومی در Sidecar ثبت می‌شود؛ Verify/Restore می‌تواند Key ID مورد انتظار را با `--trusted-key-id` کنترل کند.
- [x] Restore آرشیو امضاشده بدون Public Key مستقل رد می‌شود؛ `--require-signature` برای جلوگیری از Downgrade به آرشیو بدون امضا فراهم شد.
- [x] آرشیوهای قدیمی بدون امضا برای سازگاری حفظ شده‌اند؛ در حالت Verify عادی وضعیت `unsigned` و برای Sidecar بدون Public Key وضعیت `present_not_verified` اعلام می‌شود و هیچ‌یک به‌عنوان امضای تأییدشده گزارش نمی‌شوند.
- [x] CLIهای `export`، `verify` و `restore` به گزینه‌های امضای خصوصی، Public Key و Require Signature مجهز شدند.
- [x] Extra اختیاری `archive-signing` با وابستگی `cryptography` اضافه شد؛ Dependency اصلی پروژه سنگین‌تر نشد.
- [x] تست‌های Ed25519 شامل Restore بدون کلید، Wrong Key/Key ID، دستکاری Manifest، سازگاری آرشیو بدون امضا، Restore تکراری و CLI اضافه شدند.
- [x] Integration واقعی PostgreSQL 16 → JSONL Archive → SQLite Restore اضافه شد؛ حفظ `created_at`، Policy SHA، Dataset/Label fingerprints و Window identity بررسی می‌شود.
- [x] CI اصلی Extra امضا را نصب می‌کند؛ پذیرش تمیز Windows/Ubuntu نیز نصب Extra و اجرای CLI را پوشش می‌دهد.

### Commitهای این فاز

- `e82a6a1a` — پیاده‌سازی Ed25519 manifest signature.
- `0da98a01` — اتصال گزینه‌های امضا و Verify به CLI.
- `23ee037d` — اضافه‌کردن Extra اختیاری `archive-signing`.
- `cd7413e2` — نصب Extra در Python CI.
- `aad80432` — تست‌های Ed25519، Tamper و Trust-key.
- `4eca13f7` — اصلاح مدیریت InvalidSignature.
- `9c29cb8b` — تست CLI برای جلوگیری از Restore بدون Public Key معتبر.
- `c07f5224` — اصلاح Import لازم تست CLI.
- `7695e02a` — Integration PostgreSQL → Archive → SQLite.
- `d4779634` و `3550f9b4` — اصلاح newline واقعی Sidecar و Manifest تستی.
- مستندات و ماتریس پذیرش نیز در Commitهای مستقل همگام شدند.

### شواهد آزمون

- [x] Python CI #51281817526 روی SHA آزموده‌شده `89812f24b51078f2e593afc5d81e4a39ca650ad2d93872322d81721e9b719e61`: **۷/۷ Job موفق**.
- [x] Python 3.11 و 3.12 هرکدام **685 passed و 18 skipped**؛ ۱۸ Skip به‌دلیل Extraهای اختیاری نصب‌نشده در Unit Job عمومی است.
- [x] API/OIDC: **62 passed**؛ PostgreSQL 16: **28 passed**؛ Redis: **12 passed**؛ TimescaleDB: **15 passed**؛ MQTT Bridge: **23 passed**؛ Ruff موفق.
- [x] Clean OS acceptance #51281817463: **۴/۴ Runner موفق**؛ Windows/Ubuntu × Python 3.11/3.12؛ Extra امضا نصب شد و هر دو CLI اجرا شدند.
- [x] Gitleaks #51282185920 روی آخرین SHA مستنداتی `68c5d0c0` موفق شد.
- [x] Unit suite شامل signed restore، Wrong Key/Key ID، Tamper Manifest، unsigned compatibility و سه تست systemd scheduler اجرا شد؛ PostgreSQL integration نیز تست جدید Archive → SQLite را در شمار ۲۸ تست موفق پوشش داد.

### مرزهای باقی‌مانده و مسئولیت مالک/استقرار

- [x] Integrity بایتی، Manifest امضاشده و Verify کلیددار برای آرشیو Trust در کد مخزن پیاده‌سازی شده‌اند.
- [ ] نگهداری/Rotation کلید خصوصی در KMS/HSM یا Secret Manager سازمانی و نگهداری Trust Anchor خارج از محیط Backup نیازمند زیرساخت مقصد است.
- [ ] Backup encryption در حالت سکون و انتقال Off-site/Immutable Object Storage هنوز پیکربندی نشده‌اند.
- [ ] تازگی/ضد-Replay آرشیو، Chain of Custody، کنترل Rollback به نسخه قدیمی و امضای زمان/شماره توالی نیازمند سیاست و سرویس مرجع مستقل است.
- [ ] مالک سامانه باید Retention period، مبنای `created_at` یا `observed_at`، incident/legal hold و فرایند حذف را تصویب کند؛ تا آن زمان هیچ Prune/DELETE خودکاری اضافه نمی‌شود.
- [ ] PITR/WAL، RPO/RTO، DR drill، HA/Failover و Restore در Stage/Production واقعی باید اجرا شوند.
- [ ] این قابلیت فقط تاریخچه Trust Calibration را آرشیو می‌کند؛ Backup کامل پایگاه داده و Artifact Registry را جایگزین نمی‌کند.

**نتیجه این فاز:** نرم‌افزار امضای اختیاری Ed25519، CLI و تست‌های SQLite/PostgreSQL برای اصالت و بازیابی تاریخچه Trust اضافه شده‌اند. وضعیت پذیرش نهایی تا سبزشدن CI روی آخرین کد و پذیرش چهار Runner باز می‌ماند؛ KMS/HSM، Encryption/Off-site، Retention مصوب و DR عملیاتی نیز همچنان وابسته به محیط واقعی هستند.


### الحاقیه قالب استقرار زمان‌بندی Backup امضاشده — ۲۲ دسامبر ۲۰۲۶

- [x] اسکریپت `scripts/archive_trust_calibration.sh` برای Export از PostgreSQL با امضای Ed25519 و Verify کلیددار اضافه شد.
- [x] اسکریپت متغیرهای الزامی را Fail-Closed کنترل می‌کند؛ مسیر آرشیو باید Absolute و بدون Symlink باشد، مجوز Root و فایل Private Key را بررسی می‌کند و اجرای هم‌زمان را با `flock` رد می‌کند.
- [x] پس از Export، Verify با Public Key مستقل، Key ID مورد انتظار و `--require-signature` اجرا می‌شود؛ هیچ آرشیوی خودکار حذف نمی‌شود.
- [x] نمونهٔ Systemd service با StateDirectory، User/Group مستقل، EnvironmentFile، UMask محدود، ProtectSystem=strict، ProtectHome و NoNewPrivileges اضافه شد.
- [x] Timer نمونه روزانه 02:15 UTC با RandomizedDelaySec و Persistent است؛ فعال‌سازی روی Production انجام نشده و cadence باید توسط مالک/اپراتور تأیید شود.
- [x] تست‌های `tests/test_trust_archive_scheduler.py` کنترل ترتیب Export/Verify، عدم افشای DSN، مجوز کلید خصوصی و رد Symlink را پوشش می‌دهند.
- [ ] Python CI، Clean OS و Gitleaks باید روی Commit حاوی تست‌های Systemd تازه دوباره اجرا شوند؛ تا آن زمان این الحاقیه به‌عنوان CI-verified علامت نمی‌خورد.

**مرز عملیاتی:** این Timer نمونهٔ Backup تاریخچه Trust است، نه Backup کامل PostgreSQL، PITR/WAL یا Off-site replication. Service Account، DSN، کلید خصوصی/عمومی، مسیر Backup، ظرفیت دیسک، alerting شکست Job، KMS/HSM و Retention مصوب باید در میزبان مقصد تنظیم شوند. `--require-signature` از پذیرش آرشیو بدون امضا جلوگیری می‌کند؛ اما Replay یک آرشیو قدیمی، Encryption، HA/Failover یا DR را حل نمی‌کند.


---

## تکمیل بانک ارزیابی و پاسخ‌نامه منتور — نسخه ۱٫۶، ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی انجام‌شده

- [x] بانک موجود ۴۵ پرسشی بررسی شد؛ فایل موازی و تکراری ساخته نشد.
- [x] بانک `docs/MENTOR_QUESTION_BANK_FA.md` به ۸۴ پرسش/مسئله با پاسخ تشریحی گسترش یافت.
- [x] Q46–Q75 شامل پرسش‌های پیشرفته HMAC/OIDC/RBAC/MQTT mTLS، Replay/Redis، Reload چندWorker، Ed25519 Archive، Database/Outbox، Dataset/Leakage، Calibration/Drift، Prometheus و مرز Production است.
- [x] Q76–Q81 شش سناریوی موردی تلفیقی با پاسخ تحلیلی هستند.
- [x] Q82–Q84 سه تمرین محاسباتی با جواب مرحله‌به‌مرحله برای Confusion Matrix، Event Matching و Threshold هستند؛ اعداد به‌عنوان مثال آموزشی مشخص شده‌اند.
- [x] نقشه پوشش پرسش‌ها به تمام ۱۹ ماژول Curriculum متصل شد.
- [x] Rubric داخلی ۰–۴ با چهار بُعد درستی فنی، استدلال، کاربرد در پروژه و بیان محدودیت/شواهد اضافه شد؛ این Rubric با امتیاز رسمی ۱۰۰ پایه + ۴۰ تشویقی یکی نیست.
- [x] `docs/curriculum_fa.md`، `docs/mentor_delivery_checklist_fa.md`، ماتریس ۱۷۱ الزام، معیار پذیرش نهایی و README با بانک جدید همگام شدند.
- [x] سند تاریخی بازبینی آموزشی v1.4 حفظ و الحاقیه وضعیت v1.6 به آن افزوده شد.
- [x] تست `tests/test_mentor_question_bank.py` شماره‌گذاری ۱–۸۴، پاسخ‌دار بودن هر مورد، پوشش ماژول‌های ۰–۱۸ و وجود Rubric را کنترل می‌کند.

### مرزهای باقی‌مانده

- [ ] اجرای آزمون در تمام جلسات واقعی و ثبت نمونه پاسخ/بازخورد شرکت‌کنندگان.
- [ ] بانک چهارگزینه‌ای/آنلاین با نسخه‌بندی، کلید پاسخ امن و گزارش خودکار نمره.
- [ ] تمرین عملیِ داده‌دار با ورودی، خروجی مرجع، تست و Rubric برای تمام جلسات.
- [ ] توسعه فصل‌به‌فصل Mentor Handbook و Troubleshooting مبتنی بر خطاهای واقعی و آزموده‌شده.
- [ ] بازبینی علمی و تأیید نهایی مدرس روی پوشش سرفصل، منابع، سطح دشواری و تناسب با آیین‌نامه رسمی مسابقه.

**مرز پذیرش:** افزودن ۸۴ پرسش و Rubric، بانک ارزیابی را از نظر ساختاری گسترش می‌دهد؛ اما به‌تنهایی تکمیل همه خروجی‌های آموزشی یا تأیید مدرس را ثابت نمی‌کند. تست خودکار مستندات پس از Commit اجرا می‌شود و وضعیت CI تا دریافت نتیجه باز می‌ماند.

## وضعیت یکپارچه تحویل مخزن — ۲۳ دسامبر ۲۰۲۶

### موارد تأییدشده
- Python CI Run `51334849827` روی SHA `798f6d2184510de7fc48f4bbb991a4493231415a29c52cc7db2fc06092f6ff67`: **۷/۷ Job موفق**.
- Clean OS Run `51334849782` روی همان SHA: **۴/۴ Runner موفق**.
- Gitleaks Run `51335631801` روی HEAD مستندات قبلی: موفق.
- SBOM/Supply-chain Run `51334813120` روی SHA کد `ee5104374ffb24c9cf81bde06e25aa78507a8000cc56116f7fa54d4663aee906`: موفق.
- بسته v1.6 در مخزن موجود است: ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX و سه ZIP کنترل‌شده؛ Build/Validate موفق ثبت شده‌اند.

### اصلاحات جدید
- Python CI و Clean OS از Path Filter خارج شدند تا Required Checkها در PR مستنداتی نیز گزارش شوند.
- یادداشت انتشار فارسی v1.6 و راهنمای GitHub Release/Branch Protection اضافه شده‌اند.
- اسکریپت‌های PowerShell برای Branch Protection و انتشار رسمی Release با کنترل Hash/QA اضافه شده‌اند.
- README، Acceptance و QA Report به بسته و شواهد جدید متصل شدند؛ تعداد صفحات اشتباه ۴۶۹ به ۵۰۰ اصلاح شد.

### آخرین اعتبارسنجی یکپارچهٔ وابستگی‌ها و بسته v1.6 — ۲۴ دسامبر ۲۰۲۶

- Current PR #19 head: `7454940b7f0492c81a1a1fc600dd082843165d897ae3722457c62e9da46ac091`.
- Python CI #51735136053: 7/7 jobs successful.
- Clean OS #51735136058: 4/4 runners successful.
- Gitleaks #51735136157: successful.
- Runtime + development Dependency Review #51735136065: both jobs successful; the development report keeps the Pillow advisory visible as a warning.
- Software supply-chain audit #51735136137: CycloneDX 1.6, 72 components, 71 audited packages, one raw Pillow finding covered by the narrow VEX, zero unapproved findings. Artifact #17827788989.
- v1.6 Build/Validate #51735136059: successful; 59 PDFs / 500 pages, 38 DOCX, 21 PPTX, 37 preview sheets and RTL/visual/checksum validation. QA artifact #17828971006 (SHA-256 `e9156f6f454a3d320adfe7550b1b8cd04f6b328b70769571a41afd7e2835fade`).
- These checks do not constitute owner approval of third-party distribution rights, nor a Pillow security patch.

### مواردی که هنوز Done نیستند
- Branch Protection شاخه `main` در ممیزی زندهٔ ۲۴ دسامبر ۲۰۲۶ مقدار `protected=true`، تمام ۱۳ Required Check و enforcement برابر `everyone` دارد؛ این بخش PASS است. الزام یک Approval از Reviewer دارای Write با اسکریپت مرجع PR #19 (`required_approving_review_count = 1`) هم‌راستاست؛ Merge هر PR از جمله PR #19 به تأیید یک بازبین مستقل دارای Write نیاز دارد.
- GitHub Release رسمی `v1.6` و تگ آن هنوز وجود ندارند؛ رکورد حقوق هنوز `pending` است. فقط Workflow `.github/workflows/publish-release-v1.6.yml` پس از تکمیل رکورد، تأیید Environment مستقل و تطبیق Hash مجاز به انتشار است؛ اسکریپت PowerShell قدیمی غیرفعال شده است.
- تصمیم حقوقی انتشار تمام اسناد/تصاویر/فونت‌ها و داده‌های ثالث در `LICENSE_DECISION.md` باز است.
- داده واقعی دارای مجوز، Ground Truth مستقل، PIADE خام، Cross-Device/Cross-Plant، Gateway/HIL، GPU/CUDA واقعی و سرویس‌های Production نیازمند مالک، زیرساخت و شواهد بیرونی‌اند.

موفقیت CI پذیرش نرم‌افزار را نشان می‌دهد؛ نه مجوز انتشار، Release رسمی، Branch Protection، دقت روی داده واقعی یا آماده‌بودن Production را.

### اعتبارسنجی نهایی پس از یکپارچه‌سازی Release Validator — ۲۳ دسامبر ۲۰۲۶

- آخرین SHA کد، تست و اعتبارسنج مشترک: `a1d1bce1275a679bb7770243ca6e168efd46a76f9289186cd3d7ff9221423590`.
- Python CI [#51368275748](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51368275748): **۷/۷ Job موفق**؛ Python 3.11/3.12، API/OIDC، Redis، PostgreSQL، TimescaleDB و MQTT.
- Clean OS [#51368275907](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51368275907): **۴/۴ Runner موفق**؛ Windows/Ubuntu × Python 3.11/3.12. اجرای Parse دو اسکریپت PowerShell در هر چهار Runner موفق شد.
- Gitleaks [#51368275703](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51368275703): موفق.
- تست‌های `tests/test_release_validator.py` و اجرای واقعی `scripts/validate_v1_6_release.py` در هر دو Python 3.11/3.12 موفق شدند؛ Validator همه ۲۲۹ ورودی Manifest، سه Checksum و سه ZIP را بررسی می‌کند.
- آخرین تغییرات پس از این SHA فقط ثبت همین شواهد در مستندات تحویل هستند؛ Runtime code و بسته باینری تغییر نکرده‌اند.




---

## سخت‌سازی Workflowهای انتشار و تکمیل ممیزی Artifact — ۲۵ دسامبر ۲۰۲۶

### اصلاحات ثبت‌شده
- [x] ۱۷ Workflow موجود در `.github/workflows/` ممیزی شدند؛ Workflowهای Build/ML به `contents: read` و خروجی Artifact-only منتقل شده‌اند و Push مستقیم به `main` ندارند.
- [x] تنها `.github/workflows/publish-release-v1.6.yml` دارای `contents: write` است؛ این Workflow به دو ورودی تأیید انتشار، Branch برابر `main`، Environment محافظت‌شده و Validator حقوقی وابسته است.
- [x] Regression Testهای `tests/test_workflow_safety.py` ممنوعیت Push/API mutation مستقیم، محدودهٔ مجوز Write، Gate حقوقی و غیرفعال‌بودن مسیر PowerShell را کنترل می‌کنند.
- [x] راهنمای GitHub UI، وضعیت Release و Closeout تفاوت دو Artifact را ثبت می‌کنند: `v1.6-visual-qa` فقط پیش‌نمایش QA با ماندگاری ۷ روز است؛ `v1.6-built-release-<sha>` بستهٔ کامل است و فقط از Workflow سازنده روی `main` با ماندگاری ۱۴ روز تولید می‌شود.
- [x] مسیر انتقال Artifact متفاوت با بستهٔ موجود در `main` به‌صورت Branch و PR بازبینی‌شده مستند شد؛ Push مستقیم به `main` ممنوع است.

### اعتبارسنجی نهایی روی HEAD شاخه PR #19
SHA: `5cb6e2e63bfb27f9f414bf3ca047fd2c138072f03dbcffe66b0c5375def86437`.

| کنترل | Run | نتیجه |
|---|---:|---|
| Python CI | [51746058868](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058868) | PASS؛ ۷/۷ Job |
| Clean OS acceptance | [51746058851](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058851) | PASS؛ ۴/۴ Runner |
| Dependency Review | [51746058921](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058921) | PASS؛ Runtime و Development هر دو |
| Gitleaks | [51746058855](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058855) | PASS |
| SBOM / Supply-chain audit | [51746058867](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058867) | PASS |
| Validate Persian v1.6 | [51746058896](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058896) | PASS؛ ۱۱/۱۱ مرحله |

### جزئیات QA و زنجیره تأمین
- Python CI شامل Unit Testهای Python 3.11/3.12 و Integrationهای API/OIDC، Redis، PostgreSQL 16، TimescaleDB و MQTT است؛ تمام ۷ Job موفق شدند.
- اعتبارسنجی بسته: ۵۹ PDF / ۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX، ۱۹ Deck ماژولی و ۶۰ پاراگراف کد LTR؛ کنترل RTL، فونت، Manifest، SHA-256 و CRC موفق.
- SBOM با CycloneDX 1.6: تعداد ۷۲ مؤلفه و ۷۱ بستهٔ ثالث؛ یک یافتهٔ خام Pillow تحت VEX محدود ارزیابی شده و تعداد یافته‌های تأییدنشده صفر است. Pillow 13.0.0 همچنان وصله‌شده اعلام نمی‌شود.
- Artifact پیش‌نمایش QA: [v1.6-visual-qa / #17833158099](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058896/artifacts/17833158099)، مهلت نگهداری تا ۱ ژانویهٔ ۲۰۲۷.
- Artifact ممیزی SBOM: [#17833410396](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058867/artifacts/17833410396)، مهلت نگهداری تا ۲۴ ژانویهٔ ۲۰۲۷.
- Workflow اعتبارسنجی PR Artifact کامل سه ZIP را منتشر نمی‌کند. Workflow `Build and validate Persian IoT Sensor Integrity package v1.6` پس از Merge تغییرات Workflow/Source به `main` به‌طور خودکار اجرا می‌شود و Artifact کامل را می‌سازد؛ این خروجی هنوز روی `main` اجرا نشده است.

### مواردی که همچنان به مالک/بازبین/محیط بیرونی وابسته‌اند
- PR #19 هنوز یک Approval مستقل از Collaborator دارای Write می‌خواهد؛ هیچ Review ثبت نشده و Bypass انجام نشده است.
- Environment `v1.6-public-release`، Required Reviewer مستقل و تنظیم Prevent self-review باید در Settings توسط Repo Admin ایجاد/تأیید شوند.
- رکورد حقوق انتشار هنوز `pending` است و هشت حوزهٔ آن تأیید نشده‌اند؛ Release رسمی و Tag `v1.6` ساخته نشده‌اند.
- Dependabot alerts/security updates باید توسط مالک در Settings تأیید شوند؛ Pillow تا انتشار وصلهٔ رسمی همچنان یافته Moderate دارد.
- Dataset واقعی مجاز، Ground Truth مستقل، پذیرش Office/چاپ/آموزشی، IdP/MFA، KMS/Vault/HSM، Broker PKI/ACL، Redis/PostgreSQL HA/TLS، SIEM/WORM، DR، Gateway/HIL و GPU/CUDA به دسترسی و شواهد واقعی نیاز دارند.

موفقیت این CI پذیرش نرم‌افزار و بسته در Runner را نشان می‌دهد؛ مجوز انتشار، ادغام PR، استقرار Production یا پذیرش میدانی را جایگزین نمی‌کند.


---

## ممیزی نهایی مسیر Artifact Promotion و پذیرش CI — ۲۵ دسامبر ۲۰۲۶

**SHA آزموده‌شده:** `535ccc3321a046605b9e8e39a72d232154316f52c564590a43835165bdad3e26`.

### اصلاح مسیر انتشار
- [x] Workflow انتقال `.github/workflows/promote-v1.6-artifact.yml` فقط رویداد `workflow_run` حاصل از Build کامل نسخهٔ v1.6 روی شاخهٔ `main` را می‌پذیرد؛ Trigger از نوع Push ندارد.
- [x] فقط Build موفق همان Repository و SHA فعلی `main` مجاز است؛ اگر `main` بعد از Build جلو رفته باشد، Artifact قدیمی Fail-Closed رد می‌شود.
- [x] Artifact دقیق `v1.6-built-release-<sha>` دانلود و قبل از Stage شدن با `scripts/validate_v1_6_release.py` دوباره اعتبارسنجی می‌شود.
- [x] فایل‌های تولیدشده فقط در `docs/releases/v1.6/files/` Stage و روی شاخهٔ `automation/v1.6-artifact-<run-id>` Push می‌شوند؛ Workflow سپس PR بازبینی‌پذیر ایجاد می‌کند و Merge خودکار انجام نمی‌دهد.
- [x] `GITHUB_TOKEN` فقط `Actions: read` و `Contents: read` دارد. Secret `V1_6_PROMOTION_TOKEN` پیش از درخواست PR/Push بررسی می‌شود؛ نبود Secret عملیات را متوقف می‌کند.
- [x] بدنهٔ چندخطی PR از طریق Heredoc داخل بلوک YAML `run: |` ساخته و با `--body-file` ارسال می‌شود. تست ایمنی، تورفتگی تمام خطوط Heredoc را کنترل می‌کند تا YAML نامعتبر نشود.
- [x] تست‌های `tests/test_workflow_safety.py` Trigger فقط workflow_run، شرط Build موفق روی main، تطبیق SHA، اعتبارسنجی Artifact، محدودیت مسیرهای Stage شده، ترتیب بررسی Secret، عدم Push به main و ممنوعیت Merge خودکار را پوشش می‌دهند.

### اعتبارسنجی نهایی روی SHA فوق

| کنترل | Run | نتیجه |
|---|---:|---|
| Python CI | [51751947610](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947610) | PASS؛ ۷/۷ Job؛ Python 3.11 و 3.12، API/OIDC، Redis، PostgreSQL، TimescaleDB و MQTT |
| Clean OS acceptance | [51751947584](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947584) | PASS؛ ۴/۴ Runner؛ Ubuntu/Windows × Python 3.11/3.12 |
| Dependency Review | [51751947583](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947583) | PASS؛ Runtime و Development هر دو |
| Gitleaks | [51751947627](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947627) | PASS؛ اسکن کامل تاریخچه |
| SBOM / Supply-chain audit | [51751947657](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947657) | PASS؛ ۱۳/۱۳ Step |
| Validate Persian v1.6 | [51751947595](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947595) | PASS؛ ۱۱/۱۱ Step |

### خروجی بسته و SBOM
- بسته v1.6: **۵۹ PDF / ۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX**؛ ۶۰ پاراگراف کد LTR، کنترل RTL، فونت، PDF QA، Manifest، SHA-256 و ZIP CRC موفق.
- SBOM CycloneDX 1.6: **۷۲ مؤلفه و ۷۱ بسته ثالث**؛ یک یافتهٔ خام Pillow تحت VEX محدود ارزیابی شده و صفر یافتهٔ تأییدنشده وجود دارد. Pillow 13.0.0 همچنان upstream-unpatched است و Patch اعلام نمی‌شود.
- Artifact پیش‌نمایش QA: [#17835227245](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947595/artifacts/17835227245)، Retention تا ۱ ژانویهٔ ۲۰۲۷.
- Artifact ممیزی SBOM: [#17834652929](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947657/artifacts/17834652929)، Retention تا ۲۴ ژانویهٔ ۲۰۲۷.

### موانع باقیماندهٔ مالک/بازبین
- PR #19 هنوز Approval مستقل از Collaborator دارای Write ندارد؛ Reviewها خالی هستند. ادغام بدون این تأیید انجام نمی‌شود.
- Repo Admin باید Secret `V1_6_PROMOTION_TOKEN` را با Fine-grained scope محدود به همین مخزن و فقط `Contents: Read and write` و `Pull requests: Read and write` بسازد.
- Repo Admin باید Environment `v1.6-public-release` را با Required Reviewer مستقل، Prevent self-review و غیرفعال‌بودن Bypass مدیران تنظیم کند.
- رکورد حقوق انتشار هنوز `pending` است و هر ۸ حوزه تأیید نشده‌اند؛ هیچ GitHub Release یا Tag رسمی `v1.6` وجود ندارد.
- وضعیت Dependabot alerts/security updates باید توسط مالک در Settings تأیید شود.
- داده واقعی دارای مجوز، Ground Truth مستقل، بازبینی Office/چاپ، IdP/MFA، KMS/Vault/HSM، MQTT PKI/ACL، HA/TLS، SIEM/WORM، DR، HIL و GPU/CUDA همچنان به شواهد بیرونی نیاز دارند.

موفقیت این CI پذیرش کد و بسته در Runner را نشان می‌دهد؛ مجوز انتشار، ادغام PR یا پذیرش Production/میدانی را جایگزین نمی‌کند.


---

## بازتأیید Pandas 3.1.2، NumPy 2 و اصلاحات سازگاری — ۲۵ دسامبر ۲۰۲۶

**SHA آزموده‌شده:** `d2a025cf15e23b20d8fb66b539eb50976caa35a512cf55848b8dc766310ddb3b`.

### تغییرات
- [x] Runtime dependency در `pyproject.toml` و `requirements.txt` به `pandas>=3.1,<4` و `numpy>=2.0.2,<3` ارتقا یافت.
- [x] `robustness_benchmark.py` مقدار NumPy را با `to_numpy(dtype=float, copy=True)` می‌گیرد تا Pandas 3 آرایهٔ read-only تحویل ندهد.
- [x] Dashboard monitoring مقدار SQL NULL را در `model_artifact_sha256` به‌صورت `None` در ستون object حفظ می‌کند.
- [x] Explanation fidelity مقدار اولیهٔ `feature_removed` را به‌صورت `None` نگه می‌دارد.
- [x] تست‌های موجود هر سه رفتار را کنترل می‌کنند؛ تغییر Runtime تنها پس از موفقیت CI پذیرفته شد.

### اعتبارسنجی
| کنترل | Run | نتیجه |
|---|---:|---|
| Python CI | [51755465706](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465706) | ۷/۷ Job؛ هر نسخه Python برابر ۷۲۲ passed و ۱۸ skipped |
| Clean OS acceptance | [51755465672](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465672) | ۴/۴ Runner؛ Windows/Ubuntu × Python 3.11/3.12 |
| SBOM / pip-audit | [51755465731](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465731) | ۱۳/۱۳ Step؛ ۷۱ مؤلفه، ۷۰ بسته ثالث، یک VEX و صفر یافته تأییدنشده |
| Validate Persian v1.6 | [51755465717](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465717) | ۱۱/۱۱ Step؛ ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX و ۶۰ پاراگراف کد LTR |
| Synthetic robustness benchmark | [51755465648](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465648) | ۱۲/۱۲ Step؛ ۱٬۲۶۰ اجرای Robustness و ۴۲ تجمیع Scenario/Detector |
| Gitleaks | [51755465645](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465645) | اسکن کامل تاریخچه موفق |
| Dependency Review | [51755465709](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465709) | Runtime و Development هر دو موفق |

نسخه‌های نصب‌شده: Python 3.11 با pandas 3.1.2/NumPy 2.4.6 و Python 3.12 با pandas 3.1.2/NumPy 2.5.5. هشدارهای قبلی generic timedelta در لاگ جدید دیده نشدند.

Artifactها: [QA #17837106665](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465717/artifacts/17837106665)، [SBOM #17836054171](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465731/artifacts/17836054171)، [Benchmark #17835289763](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465648/artifacts/17835289763).

Pillow 13.0.0 همچنان upstream-unpatched است؛ حقوق انتشار، Approval مستقل PR، Secret Promotion و پذیرش Production/میدانی به مالک یا محیط بیرونی نیاز دارند.


---

## پذیرش نهایی روی HEAD جاری — ۲۵ دسامبر ۲۰۲۶

**SHA:** `311e374a5afccc4c83938808b0a100e3622084a2fcb39df175c8d387cac6afc8`.

| کنترل | Run | نتیجه |
|---|---:|---|
| Python CI | [#51757943310](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943310) | ۷/۷ Job؛ Python 3.11 و 3.12 هرکدام ۷۲۲ passed و ۱۸ skipped؛ API/OIDC، Redis، PostgreSQL، TimescaleDB و MQTT موفق |
| Clean OS acceptance | [#51757943242](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943242) | ۴/۴ Runner؛ Ubuntu/Windows × Python 3.11/3.12 |
| Dependency Review | [#51757943470](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943470) | ۲/۲ Job؛ Runtime و Development موفق |
| Gitleaks | [#51757943236](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943236) | ۶/۶ Step؛ اسکن تاریخچه موفق |
| SBOM/Supply-chain | [#51757943249](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943249) | ۱۳/۱۳ Step؛ ۷۱ مؤلفه، ۷۰ بسته ثالث، یک VEX و صفر یافته تأییدنشده |
| Validate Persian v1.6 | [#51757943244](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943244) | ۱۱/۱۱ Step؛ ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX و ۶۰ بلوک کد LTR |
| Synthetic detector benchmark | [#51757943241](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943241) | ۱۲/۱۲ Step؛ ۱۰ Seed، ۳۰ مجموعه سناریو، ۱٬۲۶۰ اجرای Robustness و ۴۲ تجمیع |

### Artifactهای همین SHA
- QA: [#17837292559](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943244/artifacts/17837292559)؛ ۴۲ فایل، ۳۷ Preview Sheet؛ تا ۱ ژانویهٔ ۲۰۲۷.
- SBOM: [#17837931950](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943249/artifacts/17837931950)؛ تا ۲۴ ژانویهٔ ۲۰۲۷.
- Synthetic benchmark: [#17838480105](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943241/artifacts/17838480105)؛ تا ۲۵ مارس ۲۰۲۷.

### مانع‌های نهایی
PR #19 هنوز Approval مستقل از Collaborator دارای Write ندارد. Secret Promotion، Environment محافظت‌شده، تأیید حقوق هشت حوزه و فعال‌بودن Dependabot alerts/security updates به مالک/Admin نیاز دارند. GitHub Release/Tag رسمی v1.6 ساخته نشده است. داده واقعی، Ground Truth، Office/چاپ، Production، HIL/GPU و پذیرش میدانی نیز شواهد مستقل بیرونی می‌خواهند. هیچ‌یک به‌صورت صوری Done علامت‌گذاری نمی‌شوند.

 
---

## بازتأیید نهایی Workflow انتقال و CI — ۲۵ دسامبر ۲۰۲۶

**SHA آزموده‌شده:** 66ec02d5ffe30dc057a32043d4c18d31f7ad05453e19506837b0a6aee25b7f82.

| کنترل | Run | نتیجه |
|---|---:|---|
| Python CI | [#51759814737](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814737) | PASS؛ ۷/۷ Job؛ Python 3.11 و 3.12 هرکدام ۷۲۲ passed و ۱۸ skipped؛ API/OIDC، Redis، PostgreSQL، TimescaleDB و MQTT موفق |
| Clean OS acceptance | [#51759814658](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814658) | PASS؛ ۴/۴ Runner؛ Ubuntu/Windows × Python 3.11/3.12 |
| Dependency Review | [#51759814776](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814776) | PASS؛ هر دو Job Runtime و Development |
| Gitleaks | [#51759814683](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814683) | PASS؛ ۶/۶ Step، اسکن تاریخچه |
| SBOM / Supply-chain | [#51759814685](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814685) | PASS؛ ۱۳/۱۳ Step؛ ۷۱ مؤلفه، ۷۰ بسته ثالث، یک VEX و صفر یافته تأییدنشده |
| Validate Persian v1.6 | [#51759814732](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814732) | PASS؛ ۱۱/۱۱ Step؛ ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX و ۶۰ پاراگراف کد LTR |
| Synthetic detector benchmark | [#51759814697](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814697) | PASS؛ ۱۲/۱۲ Step؛ ۱۰ Seed، ۳۰ مجموعه سناریو، ۱٬۲۶۰ اجرای Robustness و ۴۲ تجمیع |

### Artifactهای همین SHA
- QA: [#17839045354](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814732/artifacts/17839045354)؛ ۴۲ فایل، ۳۷ Preview Sheet؛ تا ۱ ژانویهٔ ۲۰۲۷.
- SBOM: [#17838637408](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814685/artifacts/17838637408)؛ تا ۲۴ ژانویهٔ ۲۰۲۷.
- Synthetic benchmark: [#17837564008](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814697/artifacts/17837564008)؛ تا ۲۵ مارس ۲۰۲۷.

### اصلاح منطق Promotion
Workflow ابتدا Artifact را Validate و با فایل‌های انتشار موجود در main مقایسه می‌کند. در حالت بدون تفاوت، پیش از بررسی Token با پیام موفق No-op خارج می‌شود؛ در صورت تفاوت، مسیر فایل‌ها را محدود می‌کند و سپس Token را مطالبه می‌کند. Regression Test همین ترتیب را کنترل می‌کند.

### وضعیت خارج از CI
PR #19 هنوز Approval مستقل از Collaborator دارای Write ندارد. رکورد حقوق انتشار pending است و هر هشت حوزه باید توسط صاحب حق با مدرک واقعی تأیید شوند. Environment محافظت‌شده و وضعیت Dependabot alerts/security updates نیز نیازمند بررسی مالک/Admin است. GitHub Release/Tag رسمی v1.6 وجود ندارد. Pillow 13.0.0 همچنان upstream-unpatched است و VEX در ۵ ژانویهٔ ۲۰۲۷ منقضی می‌شود. Dataset واقعی، Ground Truth، Office/چاپ، Production، HIL/GPU و پذیرش میدانی به شواهد بیرونی نیاز دارند.

## فاز ارزیابی تجربی عمومی HAI پنج-Capture و PIADE Cross-Device — ۲۵ دسامبر ۲۰۲۶

### HAI 21.03 — ارزیابی کامل پنج Capture

- [x] تمام پنج فایل رسمی test1 تا test5 با Commit ثابت دیتاست `2a814cebc9a66b06c9e5cd545e2d72e65d383737`، اندازه مورد انتظار، Git Blob SHA-1 و GZip integrity بررسی شدند.
- [x] Capture نرمال train1 با ۲۱۶٬۰۰۱ Timestamp به‌عنوان منبع ثابت برای هر پنج آزمایش استفاده شد.
- [x] پنج Capture هدف جداگانه ارزیابی شدند: ۴۰۲٬۰۰۵ Timestamp و ۳٬۲۱۶٬۰۴۰ مشاهده Sensor-Stream در هشت Tag منتخب.
- [x] پنج روش Scalar و هفت روش Process-Level (پنج Baseline و دو آستانه Isolation Forest) اجرا شدند؛ ۶۰ ردیف روش/Capture و ۱۲ ردیف خلاصه تجمیعی تولید شد.
- [x] پیش‌بینی‌ها پیش از اتصال Labelهای هدف تولید شدند؛ Always-Normal در هر پنج Capture و هر دو خانواده بدون Alarm مثبت باقی ماند.
- [x] Point metrics، Internal Event metrics و eTaPR رسمی جداگانه گزارش شدند؛ Sensor-Stream و Process-Level به‌دلیل تفاوت واحد ارزیابی با هم ادغام نشدند.
- [x] Manifest خروجی شامل SHA-256 و Byte Size همه نتایج، گزارش‌ها، CSVها و شکل‌هاست؛ Workflow کامل سبز شد.
- [x] گزارش پژوهشی [HAI_21_03_FIVE_CAPTURE_RESULTS.md](docs/research/HAI_21_03_FIVE_CAPTURE_RESULTS.md) و README به‌روز شدند.

**شواهد اجرا:** [GitHub Actions #51826653382](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51826653382)، Artifact ID `17865250380`، اجرای موفق روی SHA `98ebe9610a15f33013ed84bf3824867552d73c8c987856b15d57315d88648c64`، زمان اجرا ۴۷۴٫۳۱ ثانیه.

**یافته علمی:** در خانواده Scalar، CUSUM میانگین Recall برابر ۸۶٫۸۶٪ اما FPR برابر ۷۲٫۲۹٪ و Event-F1 برابر ۰٫۰۵۴۳ دارد. در خانواده Process-Level، بهترین Point-F1 میانگین ۰٫۰۲۹۵ برای Ensemble است، اما FPR آن ۲۴٫۵۰٪ و Event-F1 آن ۰٫۰۰۶۵ است. Isolation Forest به FPR میانگین ۰٫۴۴٪/۰٫۹۲٪ می‌رسد، اما Recall آن فقط ۰٫۵۱٪/۰٫۹۸٪ است. هیچ‌یک از تنظیمات فعلی را نمی‌توان Production-Ready معرفی کرد.

**مرز زمانی:** test1 تا test3 پیش از train1 قرار دارند؛ تنها test4 و test5 از نظر Timestamp بعد از train1 هستند. مجموعه پنج‌فایلی را نباید Forward-Time Holdout کامل نامید. پنج Capture به یک HIL testbed تعلق دارند و پنج سایت/تکرار مستقل محسوب نمی‌شوند؛ SDها صرفاً توصیفی هستند، نه CI.

### PIADE 1.0 — Cross-Device benchmark روی داده عمومی واقعی

- [x] فایل خام رسمی PIADE با ۴۲۹٬۳۹۴ رکورد دریافت شد؛ MD5 رسمی Zenodo تأیید و SHA-256 در Manifest ثبت شد.
- [x] پنج ماشین صنعتی و تمام ۲۰ انتقال جهت‌دار مبدأ→مقصد بدون Self-Pair ارزیابی شدند.
- [x] پنج Detector در ۱۰۰ ارزیابی Pair/Method و سه کانال در ۳۰۰ ارزیابی Channel/Pair/Method سنجیده شدند.
- [x] Ground Truth عملیاتی فقط پس از پیش‌بینی مصرف شد؛ Labelهای مثبت downtime و performance_loss هستند و Label سایبری نیستند.
- [x] گزارش، CSVهای Pairwise/Channel/Device، نمودارها و Manifest با کنترل SHA-256 تولید و Upload شدند.
- [x] گزارش [PIADE_V1_PUBLIC_BENCHMARK_RESULTS.md](docs/research/PIADE_V1_PUBLIC_BENCHMARK_RESULTS.md) و README اضافه شدند.

**شواهد اجرا:** [GitHub Actions #51817697066](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51817697066)، Artifact ID `17863907316`، ۱۰۰ ارزیابی Pair/Method و ۳۰۰ ارزیابی Channel/Pair/Method، زمان اجرا ۳٬۹۹۷٫۲۸ ثانیه.

**یافته علمی:** CUSUM Point-F1 برابر ۰٫۶۵۷ است اما FPR برابر ۰٫۹۹۰ و Event Recall فقط ۰٫۰۰۰۰۳۶ است؛ بنابراین Point-F1 به‌تنهایی شاخص مناسبی برای کاربرد عملیاتی نیست. Robust Z-score و Ensemble نیز FPR حدود ۰٫۵۰ و EWMA با FPR حدود ۰٫۰۲۲، Event Recall کمتر از ۰٫۸٪ دارند. این نتایج، انتقال Cross-Device در یک Dataset صنعتی را نشان می‌دهند، نه تشخیص حمله سایبری یا تعمیم بین کارخانه‌ها.

### موارد پژوهشی باز پس از تکمیل اجرای داده عمومی

- [ ] بازطراحی/انتخاب Detectorهای زمان‌مند با هدف افزایش Event Recall و eTaPR و کاهش FPR؛ نتیجه باید با Baselineهای ثابت و بدون تنظیم روی Test گزارش شود.
- [ ] ممیزی عمیق Event Matching و رفتار Alarm Episodeهای طولانی، به‌ویژه در CUSUM/PIADE، پیش از ادعای کارایی Alarm.
- [ ] افزودن Baselineهای supervised/sequence یا مدل چندمتغیره مناسب با پروتکل Train/Validation/Test بدون Leakage و کنترل عدم‌تعادل برچسب‌ها.
- [ ] ارزیابی روی Dataset مستقلِ دارای Label حمله و ترجیحاً دامنه/تجهیزات مستقل؛ PIADE برای حمله سایبری قابل استفاده نیست.
- [ ] طراحی تحلیل آماری سازگار با وابستگی Captureها/Deviceها؛ میانگین و SD فعلی CI یا آزمون معنی‌داری نیستند.
- [ ] تکمیل Dataset Card، جدول Schema/Units/Label semantics و بازبینی حقوق/مجوز بازتوزیع برای هر Dataset.
- [ ] آزمون HIL/Gateway/PLC و پذیرش میدانی در محیط دارای مجوز؛ این مرحله از GitHub Actions قابل جایگزینی نیست.

**مرز تحویل:** اجرای تجربی دو دیتاست عمومی اکنون انجام شده و Artifactهای قابل بازتولید وجود دارند؛ اما نتایج فعلی محدودیت جدی در Event Detection دارند و به‌تنهایی برای ادعای روش تشخیص قوی یا Production-Ready کافی نیستند. PR شمارهٔ ۲۳ در شاخهٔ تجمیع ادغام شده است. این الحاقیه سابقهٔ آزمایش‌های عمومی اولیه را حفظ می‌کند؛ برای نتایج بازاجرای ۲۶ دسامبر و نسخهٔ جاری مقاله باید به اسناد جدیدترِ ثبت‌شده در MAIN.md مراجعه شود.
