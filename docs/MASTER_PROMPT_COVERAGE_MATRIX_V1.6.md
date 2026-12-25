<div dir="rtl" align="right">

> **وضعیت جاری در ۲۴ دسامبر ۲۰۲۶ — مرجع وضعیت بر یادداشت‌های تاریخی این سند مقدم است**
> - شاخه `main` در Commit `b0f8238292506c4ac5ec42af1d46702c8c0fc25c7ca08eec4130a5374e22be23` قرار دارد؛ PRهای #16 و #18 ادغام شده‌اند. PR #19 برای تفکیک وابستگی‌های ساخت اسناد از Runtime و به‌روزرسانی ممیزی زنجیره تأمین باز است.
> - Branch Protection شاخه `main` در ممیزی زندهٔ ۲۴ دسامبر ۲۰۲۶ `protected=true`، ۱۳/۱۳ Required Check و enforcement برابر `everyone` دارد؛ ادغام PRها به یک Approval از Reviewer مستقل دارای Write نیاز دارد.
> - Dependency Review روی PRهای اخیر موفق است. Pillow 13.0.0 همچنان یک آسیب‌پذیری Moderate در Scope توسعه دارد؛ Job جداگانه آن را به‌شکل هشدار نمایش می‌دهد و این به‌معنی وصله‌شدن Pillow نیست.
> - Dependabot pip monitoring برای ریشه و manifestهای ساخت نسخه‌های ۱٫۳ تا ۱٫۶ در PR #19 گسترش یافته؛ روشن بودن Dependabot alerts/security updates هنوز باید از Settings مالک تأیید شود.
> - GitHub Release/Tag رسمی `v1.6` هنوز وجود ندارد. ثبت حقوق/Attribution در `docs/releases/v1.6/ASSET_RIGHTS_REGISTER_FA.md` ایجاد شده، اما تأیید حقوق محتوای ثالث و تأیید صاحب پروژه همچنان پیش‌شرط انتشار عمومی است.
> - داده واقعی دارای مجوز، Ground Truth مستقل، اجرای واقعی دوره، پذیرش Office، زیرساخت Production و آزمون سخت‌افزار/GPU به شواهد بیرونی نیاز دارند و با CI به‌تنهایی بسته نمی‌شوند.


# ماتریس پوشش کامل پرامپت مادر — نسخه ممیزی ۱٫۶ | ۱۷۱ الزام، ۴۳ فصل

**مرجع:** فایل «MASTER PROMPT – نسخه نهایی جامع و توسعه‌یافته» بازیابی‌شده از متن اولیه گفتگو (۴۲۶۲ خط).  
**مخزن:** `HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit`  
**تاریخ ممیزی:** ۲۰ دسامبر ۲۰۲۶  
**نسخه ممیزی:** ۱٫۶ (بر اساس شاخه `main`)

> این ماتریس دقیقاً شماره‌گذاری الزامات ۱ تا ۱۷۱ پرامپت مادر را حفظ می‌کند. «سند تولید شده» به معنای «قابلیت اجرایی کامل» نیست. وضعیت فقط وقتی Done است که شاهد مشخص و آزمون پذیرش وجود داشته باشد.

## ۱. معیار وضعیت

- **Done:** خروجی مشخص تولید شده و کنترل پذیرش مناسب آن موفق است.
- **Partial:** بخشی از خروجی یا سند وجود دارد، اما محتوا/آزمون/یکپارچه‌سازی کامل نیست.
- **Pending:** هنوز خروجی اجرایی یا آزمون کافی وجود ندارد.
- **Blocked:** وابسته به دسترسی، مجوز داده، سرویس بیرونی یا تصمیم مالک مخزن است.

## ۲. ماتریس ۱۷۱ الزام

| ID | الزام پرامپت مادر | وضعیت فعلی | شاهد/مسیر | اقدام لازم |
|---:|---|---|---|---|
| ۱ | نقش و مسئولیت‌های تخصصی (امنیت، IoT، AI، پژوهش، آموزش، QA و GitHub) | Partial | README و نقشه پروژه | نگاشت مسئولیت به تحویل‌دادنی و تست هر فاز |
| ۲ | تعریف دقیق خروجی نهایی در آموزش، مستندات قابل ویرایش، نرم‌افزار، داده و ابزار منتور | Partial | ساختار `docs/` و `docs/releases/` | بستن کامل خروجی‌های نرم‌افزار/آزمایش و پذیرش کاربر |
| ۳ | مطالعه منبع رسمی پروپوزال | Partial | `docs/competition_requirements_analysis.md` | تطبیق صفحه/بند دقیق Word و ثبت trace هر معیار |
| ۴ | حفظ ماهیت اصلی مسابقه و مرز آن با IDS عمومی | Done | README، کتابچه و ارائه v1.4 | حفظ این مرز در تمام گزارش‌ها و داده‌ها |
| ۵ | تعریف شش خانواده دستکاری | Partial | `attack_guides/`، simulator، six-attack chart | پوشش کد/تست/پارامتر و evidence مستقل هر حمله |
| ۶ | بارم‌بندی رسمی ۱۰۰ پایه + ۴۰ تشویقی | Done | کتابچه، داوری، CSV امتیازدهی | هیچ تغییری بدون سند رسمی منبع اعمال نشود |
| ۷ | طراحی نقشه جامع آموزشی | Partial | `docs/curriculum_fa.md` و ۱۹ جزوه | نگاشت تمام زیرموضوع‌ها به درس، آزمایش، کد و آزمون |
| ۸ | استاندارد ساختار محتوای هر جلسه | Partial | ۱۹ جزوه و ۱۹ deck شش‌اسلایدی | افزودن منابع دقیق، کد قابل اجرا، داده و rubric عددی |
| ۹ | ماژول صفر: معرفی مسابقه و مسیر پروژه | Partial | Module_00 | افزودن سخنرانی کامل، تمرین، داده و پاسخ‌نامه جامع |
| ۱۰ | ماژول یک: مبانی IoT | Partial | Module_01 | تکمیل پروتکل‌ها، sensor data contract و کارگاه عملی |
| ۱۱ | ماژول دو: امنیت IoT و یکپارچگی داده | Partial / بهبود‌یافته در v1.6 | Module_02، HMAC/HTTP ingestion، `RedisReplayGuard`، `RedisSlidingWindowRateLimiter` با Lua اتمیک، OIDC/RBAC، Reload اتمیک فایل Secret، CLI اپراتوری `iot-integrity-reload-device-keys` برای URL مستقیم Workerها و پل MQTT 5 به HTTP با mTLS سمت پل و QoS 1 | تست واقعی Redis 7، Broker موقت Mosquitto با mTLS/ACL و CLI در Python 3.11/3.12 و Windows/Ubuntu موفق؛ Broker Production، KMS/Vault، Service Discovery/هماهنگی خودکار و rollback چند Worker، IdP/MFA و عملیات باقی‌اند |
| ۱۲ | ماژول سه: مدل تهدید و طبقه‌بندی حملات | Partial | Module_03، attack matrix | توسعه threat scenario و ارزیابی پوشش تهدید |
| ۱۳ | ماژول چهار: Time-Series Analysis | Partial | Module_04، نمودارها | آزمایش seasonality، lag، missingness و drift طبیعی |
| ۱۴ | ماژول پنج: پردازش و آماده‌سازی داده | Partial | Module_05، data dictionary | Pipeline اجرایی با testهای schema/units/time |
| ۱۵ | ماژول شش: روش‌های آماری | Partial | `detection/statistical.py` | پیاده‌سازی EWMA/CUSUM/IQR/SPC و benchmark |
| ۱۶ | ماژول هفت: مبانی AI/ML | Partial | Module_07 | تمرین supervised/unsupervised و انتخاب مدل با شواهد |
| ۱۷ | ماژول هشت: الگوریتم‌های ML | Partial | `detection/classical_ml.py` | تکمیل SVM/LOF/Boosting و train/validation/test pipeline |
| ۱۸ | ماژول نه: Deep Learning | Partial / پیاده‌سازی و CPU smoke test | detection/deep_learning.py؛ MLP/CNN1D/LSTM/GRU/Autoencoder و tests/test_deep_learning_models.py؛ PyTorch اختیاری | benchmark چند Seed/دیتاست، calibration، مقایسه آماری و ارزیابی GPU هنوز باز است |
| ۱۹ | ماژول ده: آموزش مستقل شش حمله | Partial | شش attack guide | کد، dataset، notebook و خروجی مرجع مستقل برای هر حمله |
| ۲۰ | ماژول یازده: Sensor Fusion | Partial | Module_11 و نمودار correlation | افزودن dependency graph و قیود فیزیکی تأییدشده |
| ۲۱ | ماژول دوازده: Dataset/Data Engineering | Partial | Dataset Engineering Guide | کارت داده و پروفایل اجرایی برای هر دیتاست |
| ۲۲ | ماژول سیزده: Database Engineering | Partial / بهبود‌یافته در v1.6 | SQLite/PostgresStore؛ Alembic 0001–0005؛ Owner/Runtime separation؛ Outbox تراکنشی برای Measurement/Audit/Outbox؛ Backup/Verify/Restore و TimescaleDB Hypertable با PostgreSQL 16 در CI | Compression/Retention/Continuous Aggregate، backup encryption/Off-site، PITR/DR، benchmark میدانی و پذیرش Production باقی است |
| ۲۳ | ماژول چهارده: معماری سامانه تشخیص | Partial | Module_14 و reference pipeline | نمودار sequence/deployment و قرارداد APIهای هر بلوک |
| ۲۴ | ماژول پانزده: آزمایش و ارزیابی مدل | Partial | Lab Manual و Evaluation Split | اجرای آزمایش واقعی با چند Seed و گزارش uncertainty |
| ۲۵ | ماژول شانزده: توسعه پروژه نهایی | Implemented baseline / CI pass | reference-project CLI؛ Generator → Calibration → Detection → Point/Event Metrics → SQLite؛ JSON و Markdown report؛ SHA-256 run manifest برای CSV/Metadata/Predictions/Reports/SQLite؛ آزمون Verify تمام Artifactها در `tests/test_reference_project.py` | Classifier نوع/حسگر/زمان، چندSeed، داده واقعی مستقل و پذیرش میدانی باقی است |
| ۲۶ | ماژول هفده: گزارش و ارائه | Partial | Speaker Script و Competition Deck | توسعه نمونه گزارش نهایی مستند به نتایج واقعی |
| ۲۷ | ماژول هجده: نوآوری و روش‌های پیشرفته | Partial | Module_18 | پیاده‌سازی پژوهشی و ablation برای یک نوآوری مشخص |
| ۲۸ | آموزش عمیق، نه جزوه خلاصه | Partial | Complete Course Book v1.4 | گسترش فصل‌ها به درس عمیق، منابع و مثال‌های محاسباتی |
| ۲۹ | متن تدریس واقعی منتور | Partial / بهبود‌یافته | instructor_notes، Speaker Script و docs/MENTOR_QUESTION_BANK_FA.md با ۴۵ پرسش/پاسخ | تکمیل پاسخ/رفع اشکال مجزا برای تمام زیرموضوع‌های ۱۹ ماژول |
| ۳۰ | آموزش تصویری | Partial | ۱۹ Deck ماژولی، نمودارهای مرجع، شش حمله و QA Preview Sheets؛ تصویر شخصی وجود ندارد | افزودن نمودار مستقل برای تمام الگوریتم‌ها و بازبینی دیداری تک‌تک صفحات/اسلایدها |
| ۳۱ | معماری نرم‌افزار | Partial | `src/iot_sensor_integrity/` | تکمیل dependency boundaries و component contracts |
| ۳۲ | ساختار کدنویسی | Partial | `src/`, `tests/`, `pyproject.toml` | پوشش معماری، config، logging و error model |
| ۳۳ | کدهای الزامی تولید/حمله/پردازش/تشخیص/ارزیابی/DB | Partial | ماژول‌های موجود | تکمیل روش‌های مفقود و acceptance tests سرتاسری |
| ۳۴ | استاندارد کدها | Partial | Ruff و CI | افزودن type checking، security lint و coverage gate |
| ۳۵ | مدل رفتاری پنج حسگر | Partial | `sensor_simulator.py` | کالیبراسیون/مدل فیزیکی و operating modes واقع‌گرایانه‌تر |
| ۳۶ | سناریوهای محیطی | Implemented / synthetic only | `simulation/environment.py`, `EnvironmentalProfile`, `test_environment_profiles.py` | plant calibration، چندخرابی هم‌زمان و validation روی داده واقعی باقی است |
| ۳۷ | قابلیت تنظیم simulator | Partial | seed/level و پارامترهای حمله | پیکربندی یکپارچه، validation و tests برای مرزهای پارامتر |
| ۳۸ | اصول Attack Simulation و حفظ baseline | Partial | attacks + dataset builder | آزمون مرزی/ترکیبی و audit تغییرات برای همه سناریوها |
| ۳۹ | FDI | Partial | Attack_01 و simulator | سناریوهای ثابت/مقیاس‌دار/وابسته به فرایند و تست |
| ۴۰ | Replay | Partial / بهبود‌یافته در v1.6 | `MemoryReplayGuard` محدود، `RedisReplayGuard` با `SET NX EX`، تست Fake Redis و TTL policy | تست Integration با Redis 7 واقعی و ۱۶ تلاش هم‌زمان از دو Client مستقل در CI موفق است؛ Failover، ACL/TLS، persistence و retry/idempotency عملیاتی باقی‌اند |
| ۴۱ | Sensor Freezing | Partial | Attack_03 | تشخیص زمینه‌مند و آزمون حالت پایدار واقعی |
| ۴۲ | Gradual Drift | Partial | Attack_04 | Drift طبیعی در برابر حمله و CUSUM/EWMA |
| ۴۳ | Spike | Partial | Attack_05 | single/multi-point burst و ارزیابی تأخیر |
| ۴۴ | Cross-Sensor Inconsistency | Partial | Attack_06 | قیود فیزیکی معتبر و graph relationships |
| ۴۵ | فرمت استاندارد داده | Partial | Data Dictionary | JSON Schema/Parquet contracts و validator مستقل |
| ۴۶ | بررسی دیتاست‌های عمومی | Partial | Research and Dataset Guide | بازبینی مجوز، نسخه، labels و دسترسی هنگام دانلود |
| ۴۷ | Dataset Profile | Partial / profile template + immutable registry + quality profiler + draft card export — CI PASS | `DatasetArtifactRegistry`؛ Metadata منشأ/License/DOI/Citation/columns/row_count؛ CLI `register/list/show/verify/profile/card`؛ گزارش CSV شامل per-column Missing/invalid numeric/invalid timestamp، Schema/Malformed/Duplicate، Thresholdهای بدترین ستون و رد CSV بدون data rows؛ Markdown Draft با SHA-256 و human-review checklist؛ Python CI #51122715043: هر Python 3.11/3.12 برابر 566 passed/18 skipped، هفت Job موفق؛ Branch coverage Dataset 88.80%؛ Clean OS #51122714929 چهار Runner | تکمیل و بازبینی واقعی Metadata/Data Card برای هر نسخهٔ واقعی؛ تطبیق schema/units/labels و اعتبارسنجی حقوقی/منبع بیرونی دستی |
| ۴۸ | تولید دیتاست مصنوعی | Partial | `dataset_builder.py` | آزمون کیفیت، coverage و benchmark سه سطح |
| ۴۹ | مدیریت نسخه دیتاست | Partial / local immutable registry + CLI + quality report + draft card — CI PASS | `DatasetArtifactRegistry` با SHA-256 content-addressed، Index JSON اتمیک، FileLock بین‌پردازه‌ای، idempotent re-register، رد تغییر bytes/Metadata، tamper/orphan detection و هم‌زیستی با `ModelArtifactRegistry`؛ CLI `register/list/show/verify/profile/card`؛ گزارش Hash-bound کیفیت و کارت همان نسخه؛ Python CI #51122715043 هر نسخه 566 passed/18 skipped؛ Gate 79 تست و پوشش شاخه‌ای 88.80%؛ Clean OS #51122714929 چهار Runner | Registry فعلی محلی/single-filesystem است؛ Object Storage، multi-host locking، Manifest signing، encryption/backup/retention، validate داده/License/DOI و Data Card واقعی تأییدشده باز است |
| ۵۰ | هدف آموزش پایگاه داده | Partial | Database Guide | آموزش transaction، index، isolation و backup عملی |
| ۵۱ | مقایسه پایگاه‌داده‌ها | Partial | docs database | benchmark واقعی SQLite/PostgreSQL/Timescale |
| ۵۲ | آموزش SQL | Partial | Schema و SQL در Module_13 | DDL/DML/joins/index/transaction lab کامل |
| ۵۳ | Schema شامل ۱۶ موجودیت | Partial / افزوده‌شده با Migrationهای نسخه‌دار | SQLite/PostgreSQL schemas؛ Alembic 0001–0005 شامل online stream state/event و online_event_outbox؛ Migration/upgrade/downgrade/re-upgrade در CI | تکمیل پوشش تمام CRUDهای دامنه‌ای، data backfill، migration حجیم و rollout چندمرحله‌ای Production باقی است |
| ۵۴ | اتصال Python به DB | Partial / SQLite و PostgreSQL با Storeهای پایدار CI-tested | SQLiteStore/PostgresStore؛ PostgreSQL 16؛ Alembic 0001–0005؛ Measurement+Audit+Outbox اتمیک؛ Claim/Lease/Retry/Published؛ Runtime Store بدون DDL؛ PostgreSQL role و concurrency tests | Load/Scale، secret rotation عملیاتی، backup encryption/Off-site، DR و performance benchmark میدانی |
| ۵۵ | فایل‌های موردنیاز Database | Partial / schema، migration، store و maintenance commands | SQLite/PG schema، Alembic 0001–0005، Storeها، iot-integrity-db برای Backup/Verify/Restore، Outbox prune Owner-only با Retention اجباری | Revisionهای دامنه‌ای آینده، seed نسخه‌بندی‌شده، backup encryption، Off-site retention، DR drill و زمان‌بندی نگهداری هنوز باز است |
| ۵۶ | امنیت Database | Partial / hardening و Role separation آزموده‌شده | Query پارامتری، Audit، Owner/Runtime role separation، عدم اجرای DDL توسط API، UPDATE محدود Lease/Status و عدم DELETE یا Update Payload برای Outbox Runtime؛ تست واقعی PostgreSQL 16 | Secret Manager سازمانی، backup encryption، امضای Manifest، Off-site retention، SIEM مرکزی و DR |
| ۵۷ | نام‌گذاری پروژه یکپارچه | Done | README و CLI package | تثبیت نام و نسخه‌بندی |
| ۵۸ | معماری پروژه یکپارچه | Partial | architecture docs | deployment و sequence diagrams |
| ۵۹ | ۲۰ قابلیت پروژه | Partial / reference-report generation improved | CLI و simulator؛ پروژه مرجع اکنون JSON/Markdown report و Manifest هش‌محور خروجی‌ها را تولید می‌کند | ادغام classifier/event/time localization، چندSeed و reporting کامل برای تمام مسیرهای Benchmark/Cross-Domain باقی است |
| ۶۰ | معماری نرم‌افزار تفصیلی | Partial | package structure | component API و end-to-end contracts |
| ۶۱ | داشبورد اختیاری | Partial / offline lab + read-only Model Monitoring history | `dashboard/app.py` دو بخش آزمایشگاه آفلاین و تاریخچه پایش مدل دارد؛ `dashboard/monitoring.py` SQLite موجود یا PostgreSQL را با Runtime URL و بدون DDL می‌خواند؛ فیلتر model/version، جدول، میانگین missing، max PSI، تعداد Alert و نمودار anomaly/latency؛ تست Helperها و Streamlit smoke موفق روی Commit `4bf66b6f` | اتصال داده زنده از API، احراز هویت/نقش‌های کاربری، Dashboard مرکزی/چندکاربره، Alert routing و آزمون بار/Deployment Production باز است؛ نسخه فعلی فقط برای اجرای محلی است و برای انتشار شبکه‌ای نیازمند Proxy/TLS و کنترل دسترسی است |
| ۶۲ | طراحی آزمایش | Partial | Evaluation Protocol | ثبت preregistered hypotheses و execution artifacts |
| ۶۳ | جلوگیری از Leakage | Partial | feature validation و guides | group split و tests برای overlap/ground truth |
| ۶۴ | معیارهای ارزیابی | Partial | evaluation modules و guides | تأیید implementation تمام معیارها و tests |
| ۶۵ | Point/Event evaluation | Partial | event metrics و handbook | آزمون تطبیق رخداد، tolerance و matching rule |
| ۶۶ | مقایسه روش‌ها | Partial / synthetic baseline + robustness measured and reportable | شش Detector با Calibration ثابت؛ ۱۰ Seed × ۳ Level؛ Point/Event؛ Bootstrap CI و ۶۰ مقایسه زوجی؛ هفت سناریوی Robustness با ۱۰ Seed × ۳ Level؛ Hash دیتاست/اغتشاش، گزارش Markdown و Manifest هش‌محور برای هر دو Benchmark و CI validator مستقل | Synthetic-only؛ F1 پایه و هشدار کاذب، حساسیت آستانه، ablation، uncertainty، ML/DL و داده واقعی مستقل برای ادعای علمی/میدانی لازم‌اند |
| ۶۷ | گزارش نهایی آزمایش | Partial / automated JSON + Markdown + manifest for reference, synthetic benchmark, robustness, Cross-Domain, single-sensor and generation CLI — CI PASS | Reference، Synthetic/Robustness Benchmark، Cross-Domain/PIADE، Point `evaluate` و `generate` CLI دارای JSON/Markdown/Manifest و SHA-256/size هستند؛ `dataset` CLI مسیر manifest را چاپ می‌کند؛ تست‌های fixture hash/size ورودی/خروجی را Verify می‌کنند؛ Python CI #51156269243 روی SHA `de8c5c2` با ۷/۷ Job موفق، 3.11/3.12 هرکدام 575 passed/18 skipped، API 62، PostgreSQL 26، Redis 12، MQTT 23، TimescaleDB 15؛ Clean OS #51156269121 چهار Runner؛ Gitleaks #51156269146 موفق؛ Benchmark #51152954789 روی SHA `a05e827` با 180 پایه، 1260 Robustness، 18/42 aggregate، 60 pairwise و 210 perturbation hash موفق؛ Artifact #17588000842 آپلود شد | گزارش تمام مسیرهای آموزشی/تیمی و تحلیل تجمیعی کامل هنوز نیازمند اتصال‌اند؛ فرمان تک‌حسگر با گزینه `--reference-csv` امکان کالیبراسیون مستقل `detect_reference_zscore` را با Hash/size و شناسه حسگر در Report/Manifest ثبت می‌کند؛ بدون Reference، Baseline جهانی از خود فایل ارزیابی ساخته می‌شود؛ فرمان با گزینه صریح `--event-level` Event-Level matching، Delay و False Alarms per Sensor-Hour را محاسبه می‌کند؛ ستون‌های `event_time` و `attack_event_id` و شناسه کامل برای همه نقاط مثبت الزامی است؛ تست مثبت/منفی Event-Level و کالیبراسیون مستقل Reference در `tests/test_point_evaluation_cli.py` روی SHA `cf6ca8979759f4a460d4669648f0037a2c69fbe5b8eab9da8758441b475c1e08` در Python CI #51418904166 موفق شد؛ Python 3.11/3.12 هرکدام ۷۰۰ passed و ۱۸ skipped؛ Reference فقط از نظر schema/path کنترل می‌شود و سالم‌بودن/عدم هم‌پوشانی آن اثبات نمی‌شود؛ Clean OS #51418904344 (۴/۴)، Gitleaks #51418904214، SBOM #51418904267 و Synthetic Benchmark #51418904283 نیز PASS شد و Benchmark Artifact #17699891280 را آپلود کرد؛ داده واقعی مجاز و تحلیل مستقل باقی است |
| ۶۸ | جست‌وجوی منابع معتبر | Partial | منابع و Research Guide | مرور نظام‌مند با تاریخ/DOI/کیفیت منبع |
| ۶۹ | اطلاعات کامل هر مقاله | Partial | Bib و references | DOI، venue، سال، dataset و limitation برای هر مقاله |
| ۷۰ | مدیریت منابع | Partial | bib files | تکمیل citation keys و cross-reference با متن |
| ۷۱ | تمرین Beginner/Intermediate/Advanced | Partial | `exercises/` | داده ورودی و پاسخ مرجع برای هر تمرین |
| ۷۲ | ده پروژه کوچک عملی | Partial | `templates/10_small_projects_catalog_FA_v1.4.md` | هر پروژه پوشه مستقل، کد، داده، تست و rubric داشته باشد |
| ۷۳ | آزمون‌ها | Partial / بانک ۸۴ پرسشی با پاسخ تشریحی و Rubric افزوده شد | `docs/MENTOR_QUESTION_BANK_FA.md`: Q1–Q45 بانک پایه؛ Q46–Q75 پرسش‌های پیشرفته امنیت/داده/DB/کالیبراسیون؛ Q76–Q81 سناریوهای تلفیقی؛ Q82–Q84 تمرین محاسباتی Confusion Matrix، Event Matching و Threshold؛ نقشه پوشش تمام ۱۹ ماژول، Rubric داخلی ۰–۴ و ارتباط به بارم‌بندی رسمی؛ `docs/mentor_delivery_checklist_fa.md` و `docs/curriculum_fa.md` به بانک متصل شدند | اجرای آزمون واقعی برای تمام جلسات، بانک تست‌های چندگزینه‌ای/آنلاین، تکمیل پوشش عمیق همه زیربخش‌ها و بازبینی مدرس/مالک هنوز لازم است |
| ۷۴ | Mentor Handbook | Partial | کتابچه ۱٫۴ | توسعه نسخه نهایی همراه تمام پیوست‌ها و troubleshooting |
| ۷۵ | محتوای الزامی Mentor Handbook | Partial / بانک پرسش و Rubric به Handbook متصل شد | `MENTOR_QUESTION_BANK_FA.md` با ۸۴ پرسش/مسئله، نقشه ۱۹ ماژول، Rubric پاسخ؛ `mentor_delivery_checklist_fa.md` فرآیند انتخاب و تصحیح پرسش را مشخص می‌کند | توسعه فصل‌به‌فصل Handbook، پیوند هر خروجی با تمرین و Lab و تأیید کامل همه پیوست‌ها باقی است |
| ۷۶ | Troubleshooting | Partial | Troubleshooting Handbook | گسترش بر اساس خطاهای واقعی و پاسخ‌های آزموده‌شده |
| ۷۷ | Evaluation Framework | Partial | Judging Handbook | rubric رسمی قابل‌پرکردن و شواهد هر معیار |
| ۷۸ | بررسی راهکار پیشنهادی | Partial | scoring/checklists | نمونه‌های داوری و معیار کیفیت فنی |
| ۷۹ | تشخیص ادعاهای غیرمعتبر | Partial | research/QA guides | review workflow و claim-evidence matrix |
| ۸۰ | قالب‌های ارزیابی | Partial | score sheet CSV و coverage CSV | فرم قابل‌پرکردن و گزارش خودکار امتیاز |
| ۸۱ | ده سند کامل آموزشی و فنی | Partial | Handbook/Coursebook/Lab/Code/Data/DB/... | Competition Final Report/Presentation Guide تکمیل شود |
| ۸۲ | طراحی بصری PDF | Partial | cover, charts, new deck | بازبینی بصری تمام صفحات در ۱۰۰٪ و print-size |
| ۸۳ | زبان و نگارش | Partial | متن فارسی و واژه‌نامه اولیه | ویرایش علمی/نگارشی تخصصی تمام فایل‌ها |
| ۸۴ | DOCX قابل ویرایش | Partial | ۳۵ Word v1.4 | کنترل RTL، فهرست، تصاویر و سازگاری Word ویندوز |
| ۸۵ | کنترل کیفیت PDF | Partial | QA_REPORT v1.4 | rendering regression، فونت، فهرست و لینک‌ها |
| ۸۶ | اسلایدهای آموزش | Partial | ۱۹ deck مستقل و deck اصلی | تعمیق به تعداد اسلاید لازم برای هر فصل |
| ۸۷ | ساختار اسلایدها | Partial | ۶ اسلاید ماژولی | speaker notes و نمودار تخصصی هر جلسه |
| ۸۸ | ارائه مسابقه | Partial | ۱۸-slide competition deck | حذف کامل branding آموزشی و بازبینی روایت دفاع |
| ۸۹ | اطلاعات مخزن GitHub | Done | repo metadata و README | نگهداری اطلاعات و maintainers |
| ۹۰ | ساختار نهایی مخزن | Partial | docs/src/tests/releases | بازبینی نهایی root و artifact tree |
| ۹۱ | README اصلی | Partial | README.md | لینک نسخه ۱٫۴ و Quick Start کامل |
| ۹۲ | مدیریت License | Blocked | نیاز به انتخاب مالک | تعیین License کد، مستندات، داده و تصاویر |
| ۹۳ | مدیریت نسخه | Partial | release folders و commits | semantic versioning، tags و changelog |
| ۹۴ | بررسی اتصال GitHub | Done | GitHub connected app and Actions | حفظ دسترسی محدود و بررسی permission |
| ۹۵ | ایجاد/مدیریت مخزن | Done | مخزن موجود | branch policy و ownership |
| ۹۶ | انتشار فایل‌ها | Partial | v1.3 binaries committed؛ v1.4 workflow | بررسی commit نهایی و شمار فایل‌های v1.4 |
| ۹۷ | تست کد | Partial | pytest/ruff CI | پوشش کامل و branch coverage |
| ۹۸ | تست یکپارچه | Partial / CI integration expanded | Python CI #51063594834؛ Redis 7، PostgreSQL 16، TimescaleDB و MQTT Bridge؛ Outbox end-to-end واقعی SQLite→Redis→Detection؛ رقابت Lease و runtime role PostgreSQL؛ Clean OS #51063594931 چهار Runner | Broker/IdP واقعی، HIL، داده واقعی دارای مجوز، Production HA/ACL/TLS و آزمون Load/Scale میدانی باز است |
| ۹۹ | تست عملکرد | Partial / synthetic runtime measured | Benchmark ده‌Seedی و Robustness CI #51061240652؛ runtime/metric/perturbation hash و Artifact ثبت‌شده | throughput، memory، concurrency، load، scale و latency زیر بار Production/Gateway اندازه‌گیری نشده‌اند |
| ۱۰۰ | تست مستندات | Partial | PDF QA scripts | text, links, fonts, RTL, visual regression |
| ۱۰۱ | گزارش QA | Partial | QA_REPORT v1.4 | تجمیع Software/Educational/Research/DB/Repo QA |
| ۱۰۲ | اجرای مرحله‌ای پروژه | Partial | phases in PROGRESS.md | هر مرحله با deliverable و acceptance test بسته شود |
| ۱۰۳ | ادامه تا اجرای عملی، نه فقط برنامه‌ریزی | Partial | release build workflow و CI | بستن همه pending software/research items |
| ۱۰۴ | گزارش تحویل فازها | Partial | PROGRESS.md و release notes | ثبت گزارش هر فاز با commit and evidence |
| ۱۰۵ | مستندات آموزشی | Partial | ۱۹ جزوه و Coursebook | تکمیل عمق تدریس و منابع |
| ۱۰۶ | اسناد قابل ویرایش | Partial | Word/PPTX sources | تأیید Word/PowerPoint rendering |
| ۱۰۷ | کدهای عملی | Partial | Python modules and CLI | DL, Postgres, API, integration |
| ۱۰۸ | دیتاست | Partial / immutable registry + structural quality profile + manifests for library and CLI generators — CI PASS | `simulation/dataset_builder.py`؛ DatasetArtifactRegistry و CLI register/list/show/verify/profile/card؛ CSV profiler streaming با Schema/Missing/Malformed/Duplicate و invalid numeric/timestamp per-column؛ `write_dataset()` CSV/Metadata/Manifest با SHA-256 و size می‌نویسد؛ `dataset` CLI هر سه مسیر CSV/Metadata/Manifest را برمی‌گرداند؛ `generate` CLI با Writer مشترک CSV/Metadata/Manifest می‌سازد، attack event id را از seed/type قطعی می‌کند و بدون `--sensor-id` حمله را رد می‌کند؛ `tests/test_dataset_writer_manifest.py` و `tests/test_generate_cli_manifest.py` hash/reproducibility/CLI paths را می‌سنجند؛ Python CI #51156269243 روی SHA `de8c5c2` هفت Job موفق، Unit 575/18 در هر Python؛ Clean OS #51156269121 چهار Runner؛ Gitleaks #51156269146 موفق | Data Quality Profile ساختاری و Manifest فایل‌محور پیاده‌سازی شده؛ تأیید انسانی schema/units/labels/semantics، License/DOI/Terms، Cross-Domain empirical، Registry توزیع‌شده/Off-site، امضای Manifest و اعتبارسنجی حقوقی/علمی داده باقی‌اند |
| ۱۰۹ | پایگاه داده | Partial / SQLite و PostgreSQL با Migration 0001–0007؛ Trust Calibration archive signing، restore provenance و systemd template در CI موفق | Outbox اتمیک و Lease/Reclaim؛ Runtime SELECT/INSERT و محدودیت UPDATE/DELETE؛ Backup/Verify/Restore؛ Trust Calibration append-only history؛ JSONL + Manifest/SHA-256؛ امضای Ed25519 Manifest با Sidecar، Key ID و Public-key fingerprint؛ Verify/Restore آرشیو امضاشده فقط با Public Key مستقل و `--require-signature`؛ سازگاری آرشیوهای قدیمی بدون امضا؛ Integration PostgreSQL 16 → Archive → SQLite؛ اسکریپت Linux/systemd برای Export زمان‌بندی‌شده، قفل هم‌زمانی و Verify کلیددار. Python CI #51281817526 روی SHA `89812f24`: 7/7 Job؛ Python 3.11/3.12 هرکدام 685 passed و 18 skipped؛ PostgreSQL 28 passed؛ Clean OS #51281817463 چهار Runner؛ Gitleaks #51282185920 روی SHA مستنداتی `68c5d0c0` موفق | Encryption در حالت سکون، Off-site replication، PITR/DR، HA/Failover، مدیریت کلید مستقل/KMS/HSM، امضای خودکار/rotation، تصویب retention، Compression/Continuous Aggregate، benchmark میدانی و DR Production باز هستند؛ حذف خودکار تاریخچه تا تصویب سیاست مالک فعال نمی‌شود |
| ۱۱۰ | آزمایش و ارزیابی | Partial | metrics, protocol, figures | واقعی‌سازی نتایج و اجرای benchmark |
| ۱۱۱ | ابزار منتور | Partial | handbook, notes, exercises, score sheet | question bank and grading pack |
| ۱۱۲ | مخزن GitHub شامل همه خروجی‌ها | Partial | v1.3 binaries confirmed | v1.4 tree verification after push |
| ۱۱۳ | Explainable AI | Partial / global + local perturbation + interventional Monte Carlo Shapley — implementation and CI PASS | `permutation.py` برای PFI سراسری/within-sensor؛ `local.py` برای Feature Ablation؛ `shapley.py` برای تقریب مدل‌مستقل Shapley با Reference سالم، permutationهای seedدار، جمع‌پذیری، MC error و سقف workload؛ API عمومی export شده؛ Python CI #51122715043 هر دو Python 3.11/3.12: 566 passed/18 skipped، Ruff موفق؛ Clean OS #51122714929 چهار Runner | Conditional Shapley/TreeSHAP، Counterfactual فیزیکی، fidelity/stability benchmark، کالیبراسیون دامنه‌ای و ارزیابی چندمدلی باز هستند؛ روش فعلی interventional است، conditional یا causal نیست و ترکیب off-manifold برای ویژگی‌های هم‌بسته ممکن است |
| ۱۱۴ | Concept Drift/Model Drift | Partial / بهبود‌یافته در فاز جریانی | detection/drift.py، PageHinkleyDriftDetector و MultiSensorDriftMonitor؛ آزمون تغییر مثبت/منفی، Stream پایدار، داده مفقود، baseline ثابت و جداسازی حسگر | پایش Level/Mean Shift عملیاتی با baseline سالم ثابت؛ تغییر واریانس/هم‌بستگی و Concept Drift شرطی، کالیبراسیون Validation و Benchmark میدانی باز است |
| ۱۱۵ | Ensemble/Hybrid | Implemented / partial CI-tested | Weighted Score Fusion؛ Youden J با جست‌وجوی آستانه فقط روی Calibration؛ قید اختیاری Max FPR و Min Recall؛ گزارش Precision/Recall/F1/FPR و threshold policy؛ تست infeasible constraints و leakage | Score normalization آموزش‌دیده، مدل‌های متنوع واقعی، Holdout Cross-Device/Cross-Time، ablation/effect size و اتصال به inference/Registry باز است؛ بهبود تجربی روی دیتاست واقعی اثبات نشده است |
| ۱۱۶ | Uncertainty Estimation | Implemented / partial CI-tested | `evaluation/conformal.py`؛ Split Conformal finite-sample، Prediction Sets، Singleton/Abstain decisions، Selective Coverage/Accuracy/Risk و تست‌های مرزی | Calibration مستقل روی دادهٔ واقعی، Conditional Coverage، پایش drift کالیبراسیون و اتصال به inference/registry تولیدی باز است |
| ۱۱۷ | Online Detection و Edge AI | Partial / streaming + read-only status + Prometheus exporter — software CI PASS | Migration 0004/0005؛ Outbox اتمیک، DB Lease، Redis Consumer Group/XAUTOCLAIM/DLQ؛ `iot-integrity-online-status` و `iot-integrity-online-exporter`؛ Scrape استاندارد، cache refresh، `/healthz` و Bearer برای Bind غیرمحلی با Bind پیش‌فرض Loopback؛ متریک‌های Outbox/Redis/Model snapshots؛ Python CI #51122715043: هفت Job موفق، Unit 566/18 در هر نسخه، API 62، PostgreSQL 26، TimescaleDB 15، MQTT 23، Redis 12 و Ruff؛ Bandit full-source PASS؛ Clean OS #51122714929 چهار Runner؛ Gitleaks و SBOM نیز PASS | تحویل at-least-once است؛ Reorder Buffer چند Host، Redis/Broker Production PKI/ACL/HA، retention/partition Ledger/DLQ، Prometheus واقعی/Alertmanager/SIEM/Alert routing، load/latency، failover عملیاتی، Gateway/HIL و GPU سخت‌افزاری باز است |
| ۱۱۸ | Physics-Informed Detection | Implemented / partial CI-tested | `detection/physical_constraints.py`؛ قیود خطی صریح با coefficientهای normalized، Calibration مقاوم، residual baseline، threshold sigma، Missing→Unscored و تست ناسازگاری | تأیید ضرایب/قوانین توسط مهندس فرایند، Operating Modeهای متعدد، Delay/Nonlinearity و داده واقعی مجاز باز است |
| ۱۱۹ | Sensor Trust Scoring | Partial / group-disjoint calibration + immutable Registry policy + label-aware drift monitor + bounded Prometheus recording/alert rules; full software CI PASS, field calibration pending | Heuristic پایه غیر احتمالاتی باقی می‌ماند؛ چهار Split مستقل و Group-disjoint؛ وزن Youden-J فقط Weight-Fit، Platt فقط Calibration، constrained threshold فقط Operating، Holdout فقط Reliability/Decision Metrics؛ Authentication failure Hard Veto؛ Policy schema v1 با دو Fingerprint مستقل و SHA-verified immutable Registry؛ online label-free inference؛ `TrustCalibrationDriftMonitor` احتمال‌های Window را فقط بعد از پیش‌بینی همراه Label مستقل می‌سنجد و Brier/Log-Loss/ECE/MCE/False-Accept/Recall را با Holdout baseline مقایسه می‌کند؛ `ok/alert/insufficient_samples` در Snapshot Append-only SQLite/PostgreSQL ذخیره و در Streamlit نمایش داده می‌شود؛ Prometheus Recording/Alert Rules برای status، کمبود نمونه، نبود/کهنه‌شدن Window، Drift کلی، Brier/Log-Loss/ECE، False-Accept، Recall و Exporter unhealthy؛ Labelهای Rule محدود به severity و بدون شناسه‌های Policy/Window/حسگر/Feature؛ تست‌های YAML/cardinality و Runtime no-UPDATE/no-DELETE موفق؛ Python CI #51259037980 روی SHA `c4da0eec`: ۷/۷ Job، 3.11/3.12 هرکدام 651 passed/18 skipped، API 62، PostgreSQL 27، Redis 12، MQTT 23، TimescaleDB 15؛ Gateهای 79/24 با Coverage 88.80%/90.41%، Mypy/Ruff pass؛ Clean OS #51259037977 چهار Runner، Gitleaks #51259038095 موفق | Dataset واقعی دارای مجوز، پروتکل Ground Truth مستقل، Cross-Device/Cross-Time/Plant Holdout، confidence intervals، Calibration stability/drift واقعی، Alertmanager/OTel/SIEM، Scheduler، signature/KMS trust chain، approval/promotion/rollback و Production/HIL باز هستند؛ احتمال فقط برای Label عملیاتی معنا دارد نه حقیقت فیزیکی |
| ۱۲۰ | Graph-Based Sensor Relationships | Implemented / partial CI-tested | گراف وابستگی جهت‌دار Sensor→Target، DAG validation، رد چرخه‌ها، graph_edges و تست مستقل‌بودن قیدها | یادگیری/اعتبارسنجی روابط چندحسگری روی داده واقعی، توپولوژی پویای فرایند و GNN هنوز باز است |
| ۱۲۱ | Baseline و Ablation | Partial | protocol template | اجرای baseline/ablation واقعی |
| ۱۲۲ | تحلیل آماری نتایج | Implemented / synthetic CI pass | Bootstrap CI میانگین، paired Bootstrap، Cohen’s dz و sign/tie rate؛ ۱۰ Seed، ۱۸۰ اجرای پایه و ۶۰ مقایسه زوجی | اصلاح آزمون‌های متعدد، bootstrap خوشه‌ای Dataset/Device، Cross-Domain و داده واقعی مستقل باز است |
| ۱۲۳ | Robustness Testing | Implemented / synthetic CI pass | هفت Scenario؛ ۱۰ Seed × ۳ Level × ۷ Scenario × ۶ Detector = ۱٬۲۶۰ اجرا؛ ۴۲ تجمیع و ۲۱۰ Perturbation SHA-256 | کالیبراسیون Field Logs، اغتشاش‌های ترکیبی، adversarial variants و validation واقعی باز است |
| ۱۲۴ | Cross-Domain Evaluation | Partial / PIADE adapter + checksum-verified downloader + report bundle CLI tested; raw empirical evaluation pending | Adapter و فرمان `iot-integrity piade-evaluate` و `cross-domain-evaluate` با ورودی‌های جدا و label policy بدون Leakage؛ خروجی JSON + Markdown + Manifest با Hash/size ورودی‌ها و هر دو Report؛ Prediction SHA-256، derived input hashes، Point/Event metrics و sensor mapping؛ `download_piade_dataset` فایل‌های Zenodo را با MD5 رسمی و SHA-256 محلی و محدودیت HTTPS/redirect امن دریافت می‌کند؛ CI fixture tests، ساختار report bundle را Verify می‌کنند | فایل خام PIADE هنوز برای اجرای تجربی در محیط مجاز دریافت و بررسی نشده؛ هیچ Metric واقعی Cross-Device گزارش نشده؛ برچسب PIADE اختلال عملیاتی است نه حمله سایبری؛ DOI/License/Data Card/units/mapping و نتایج empirical روی فایل خام باید بررسی شوند |
| ۱۲۵ | Benchmarking | Partial / reproducible synthetic benchmarks PASS | Benchmark #51061240652: ۱۰ Seed، سه Level، شش Detector، ۱۸۰ اجرای پایه و سناریوهای Robustness؛ Artifact بارگذاری‌شده | Synthetic-only؛ Cross-Dataset، Cross-Device، Plant واقعی و عملکرد صنعتی باز است |
| ۱۲۶ | Model Registry | Implemented / local multi-process serialized | `registry/ModelArtifactRegistry`، `filelock`، تست شش Process هم‌زمان | قفل توزیع‌شده چندمیزبانه، signature/SBOM و deployment promotion باقی است |
| ۱۲۷ | Model Versioning | Partial / verified artifact lineage now connected to monitoring | `model_name@version`؛ immutable local Artifact Registry با SHA-256؛ `ModelMonitor` پیش از هر evaluate در صورت اتصال Registry، نسخه و بایت فایل را Verify می‌کند؛ مقدار `model_artifact_sha256` در Report و Snapshot ثبت می‌شود؛ CLI/Daemon با `--model-registry-dir` از نسخه ثبت‌نشده یا دستکاری‌شده Fail-Closed می‌شوند؛ Migration افزایشی `0006_model_artifact_digest` برای SQLite/PostgreSQL؛ تست old-DB preservation، upgrade/downgrade، CLI و Daemon | Registry همچنان local/single-filesystem است؛ امضای دیجیتال، KMS/Vault/HSM، remote object storage، rollback/promotion workflow و multi-host coordination باقی‌اند |
| ۱۲۸ | Model Monitoring | Partial / model monitoring + Trust Calibration Drift persistence/dashboard + bounded Prometheus exporter, promtool semantic rules and secure Alertmanager template; software/config CI PASS | ModelMonitor/CLI/Daemon/Prometheus برای PSI، Missing، anomaly rate و latency؛ TrustCalibrationDriftMonitor.from_registry برای Policy نسخه‌دار؛ Window ID idempotent؛ Holdout baseline؛ Label فقط در ارزیابی post-inference؛ trust_calibration_monitoring_snapshots با SHA Policy و دو Fingerprint؛ 0007_trust_cal_drift و runtime SELECT/INSERT-only، تست صریح نبود UPDATE/DELETE؛ صفحه Streamlit برای تاریخچه Calibration؛ Exporter فقط آخرین Snapshot Persisted را می‌خواند و Window/Label تولید نمی‌کند؛ status One-hot، counts، age، Brier/Log-Loss/ECE/MCE/False-Accept/Recall و دسته‌های ثابت؛ Rule reference یگانه prometheus/trust_calibration_rules.yml با ۲۱ Rule و ۵ semantic test؛ Workflow #51261007844 با Prometheus 3.17.0 check rules --lint=all --lint-fatal و test rules هر دو PASS؛ Alertmanager secure route در alertmanager/alertmanager.yml.example فقط ده Trust alert را به URL-file Secret/TLS receiver می‌فرستد، unmatched به discard-unmatched و grouping فقط alertname/severity؛ send_resolved=false و no redirect؛ amtool v0.35.1 check-config --enable-feature=utf8-strict-mode Workflow #51261294528 PASS روی SHA f6fa9eeb. Python CI #51261199717 روی SHA 6adcedd5 ۷/۷ Job موفق، 3.11/3.12 هرکدام 655 passed/18 skipped، API62/PG27/Redis12/MQTT23/Timescale15؛ Gate79/24؛ Coverage88.80%/90.41%； Mypy/Ruff PASS؛ Clean OS #51261199812 چهار Runner | Scheduler مرکزی برای ساخت Windowهای Labelدار، Webhook واقعی/Secret rotation/CA-mTLS، Alertmanager HA/Retry/Idempotency/On-call/SIEM، Prometheus live SLO tuning، داده واقعی/label adjudication، multi-worker coordination، multi-host HA، Retention/DR و UI/RBAC چندکاربره باقی‌اند؛ CI فقط config را بررسی می‌کند و Alert به معنی حمله نیست |
| ۱۲۹ | Model Card | Partial | `templates/model_card_template_FA_v1.4.md` | model-specific card with measured results |
| ۱۳۰ | Dataset Datasheet | Partial / versioned metadata + hash-bound quality-profile draft card — CI PASS | Dataset Card v1.6؛ `iot-integrity-datasets profile` با Missing/Malformed/Duplicate، worst-column numeric/timestamp invalid rates و non-empty dataset gate؛ `card --quality-report` فقط گزارش دارای dataset_id/version و `registry_sha256`/`source_sha256` همان Artifact را می‌پذیرد؛ Hash گزارش ثبت می‌شود؛ Status/rows/metrics/thresholds/violations درج می‌شوند؛ Python CI #51122715043 هر نسخه 566 passed/18 skipped، 79 تست Gate، branch coverage 88.80% | Hash گزارش امضای دیجیتال یا اثبات منشأ مستقل نیست؛ تکمیل و بازبینی Data Card برای هر نسخه واقعی، تأیید منبع/DOI/License/Terms، واحد فیزیکی، label policy، privacy/retention و حقوق بازتوزیع انسانی لازم است |
| ۱۳۱ | Data Privacy | Partial | security docs and checklist | privacy threat model, retention, access controls |
| ۱۳۲ | Secure Software Development | Partial / automated security controls PASS | HMAC، validation، Redis replay، Audit، Gitleaks، SBOM/CVE و CI/OS acceptance موفق؛ Reload اتمیک فایل Secret برای چرخش/ابطال پایه اضافه و تست شد | SAST عمیق، KMS lifecycle، هماهنگی چند Worker و Production hardening باز است |
| ۱۳۳ | Software Supply Chain | Partial / SBOM + third-party audit + scoped VEX PASS | CycloneDX 1.6؛ یافته خام Pillow 13.0.0/CVE-2026-137940؛ VEX محدود به مسیرهای فعلی `src/`، `dashboard/` و سازنده‌های `docs/releases/*/source/` که ImageMath را فراخوانی نمی‌کنند؛ اسکن ایستای همه این مسیرها در هر اجرای supply-chain؛ یافته همچنان upstream-affected و در Scope توسعه قابل مشاهده است | provenance، SLSA attestation، SBOM signing، base-image inventory، حذف/ارتقای Pillow پس از نسخه اصلاحی و بازبینی VEX تا ۵ ژانویه ۲۰۲۷ باقی است |
| ۱۳۴ | Access Control | Implemented baseline / Device HMAC + Human OIDC RBAC + operator-side multi-worker reload + MQTT Bridge mTLS + Prometheus Bearer | Device HMAC برای ingestion؛ OIDC JWT/JWKS برای Model Registry با Role و `models:read`؛ `POST /api/v1/admin/device-keys/reload` با Role مدیریتی، Scope `device-keys:rotate` و Audit؛ CLI `iot-integrity-reload-device-keys` با فهرست صریح URLهای مستقیم، اجرای ترتیبی، رد Redirect و کنترل Scope پاسخ؛ MQTT Bridge mTLS؛ Prometheus Bearer مستقل | IdP/Login/MFA و Token lifecycle در IdP، Service Discovery و هماهنگی خودکار/rollback چند Worker، KMS/Vault، SIEM مرکزی، TLS termination، PKI و ACL واقعی Broker برای Publisherها، Redis HA/failover، rate policy tuning میدانی و authorization per-model باقی است |
| ۱۳۵ | Font/RTL Standard | Partial | current document style and QA | test real Word/PowerPoint fonts across OS |
| ۱۳۶ | Equation Standard | Partial | equations in source docs | consistent LaTeX fonts and PDF rendering QA |
| ۱۳۷ | Code in PDF Standard | Partial | monospace blocks in docs | verify wrap, syntax, copyability and code tests |
| ۱۳۸ | Image Standard | Partial | generated cover/charts | per-module assets, attribution and 300-dpi print check |
| ۱۳۹ | Table of Contents Standard | Partial | section headings | dynamic TOC fields and page numbering in Word/PDF |
| ۱۴۰ | Project Management Files | Partial / dependency-driven closeout plan published | `docs/PROJECT_CLOSEOUT_PLAN_V1.6.md`؛ بسته‌های کاری، مالک لازم، وابستگی، معیار پذیرش و وضعیت PASS/PARTIAL/BLOCKED | تاریخ/تعهد اجرایی، Gantt/MPP واقعی و تخصیص منابع پس از تأیید مالک و ذی‌نفعان بیرونی |
| ۱۴۱ | Task Management | Partial / task register and acceptance evidence prepared | Closeout Plan برای هر Task شناسه، نقش مالک لازم، dependency، evidence و وضعیت دارد | تعیین افراد/تاریخ تعهد و بستن موارد نیازمند مالک بیرونی یا تصمیم حقوقی هنوز لازم است |
| ۱۴۲ | Status Definition | Done | Done/Partial/Pending/Blocked documented | apply consistently to all artifacts |
| ۱۴۳ | Dependencies | Partial / dependency graph documented | Mermaid dependency graph در `docs/PROJECT_CLOSEOUT_PLAN_V1.6.md` برای Branch/Release، License/Data/Research، Production و HIL | Critical path زمان‌دار و تخصیص ظرفیت پس از توافق مالک/تیم عملیاتی لازم است |
| ۱۴۴ | Automated Quality Control | Partial / Python + 4-module branch coverage + targeted Mypy + full-source Bandit + OS/secret/supply-chain gates PASS | Python CI #51122715043 روی SHA `b0933c64`: 7/7 Job؛ Python 3.11/3.12 هرکدام 566 passed/18 skipped؛ API 62، PostgreSQL 26، TimescaleDB 15، MQTT 23، Redis 12 و Ruff؛ Branch coverage چهار ماژول Dataset: registry 85%, quality 90%, card 90%, CLI 89%, مجموع 88.80% و 79 تست اختصاصی در هر Python؛ Mypy بدون خطا در 4 فایل؛ Bandit کل `src/iot_sensor_integrity` بدون یافته Medium/High؛ Clean OS #51122714929 چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق؛ Gitleaks #51122714967 و Supply-chain #51122714893 روی همین SHA موفق | coverage جامع کل مخزن، Mypy خارج از چهار ماژول، SAST عمیق‌تر، Branch Protection/Required checks، alert routing مرکزی و HIL باز است |
| ۱۴۵ | Branch Strategy | PASS / API verified | API شاخه `main` مقدار `protected=true`، هر ۱۳ Required Check، Strict status checks و enforcement=`everyone` را گزارش می‌کند؛ اسکریپت `scripts/configure_main_branch_protection.ps1` همین policy و یک Approval را تعریف می‌کند | هر PR نیازمند یک Approval از Reviewer مستقل دارای Write است؛ پذیرش CI و Branch Protection به‌معنی تکمیل Release یا پذیرش Production نیست |
| ۱۴۶ | Issue Templates | Done | .github/ISSUE_TEMPLATE/؛ فرم‌های Bug، Dataset، Experiment، Documentation و تنظیم منع Issue خالی | بازبینی تجربه مشارکت‌کننده در آینده |
| ۱۴۷ | Release Management | Partial / package validated; fail-closed rights approval workflow prepared | سه ZIP و ۵۹ PDF/۵۰۰ صفحه/۳۸ DOCX/۲۱ PPTX؛ Manifest/Checksum/QA؛ Workflow `.github/workflows/publish-release-v1.6.yml` با دو ورودی تأیید، رکورد `RIGHTS_APPROVAL_FA_v1.6.json`، Validator Hash و Environment محافظت‌شده `v1.6-public-release`؛ تست‌های `scripts/validate_release_rights.py` | GitHub Tag/Release رسمی هنوز وجود ندارند؛ رکورد حقوق pending است و Required reviewer/Prevent self-review در Environment باید توسط مالک تنظیم شود؛ فقط پس از تأیید واقعی صاحب حق و بازبین مستقل اجرا شود |
| ۱۴۸ | GitHub Security | Partial / latest Gitleaks + SBOM/VEX workflows PASS | روی SHA `8b4e748f`: Gitleaks #51106888532 اسکن کامل History موفق؛ Supply-chain #51106888483: CycloneDX 1.6 با ۷۲ مؤلفه، یک یافتهٔ خام آسیب‌پذیری برای Pillow 13.0.0، یک VEX محدود و صفر یافتهٔ تأییدنشده؛ Actions با permissions محدود و SHA pin شده | VEX به مسیر استفادهٔ فعلی محدود است و به‌معنی وصله‌شدن Pillow نیست؛ Dependabot/Secret Protection settings، branch protection و dependency review مدیریتی هنوز نیاز به تأیید دارند |
| ۱۴۹ | No fabricated results | Done | clear synthetic/actual separation in docs | enforce for every new chart/result |
| ۱۵۰ | CPU/GPU variants | Partial / CPU CI PASS؛ CUDA hardware pending | PyTorch CPU validation #51061240753: ۹ passed، ۱ CUDA skipped به‌علت نبود GPU؛ انتخاب cpu/auto/cuda و خطای صریح CUDA unavailable | GPU runner واقعی، Driver/Wheel compatibility و profiling latency/throughput/RAM/VRAM/Power روی Gateway هدف |
| ۱۵۱ | Staged code execution | Partial | Quickstart/CLI and workflows | new-user execution log with every step |
| ۱۵۲ | Real error handling | Partial | Troubleshooting Handbook | implement/test every failure path |
| ۱۵۳ | Execution sequence | Partial | Quickstart and lab manual | full mission run with logs and artifacts |
| ۱۵۴ | Do not stop at planning | Partial | v1.4 local build and GitHub workflow | finish pending implementation/research work and release |
| ۱۵۵ | Final project report | Partial / technical evidence report published | `docs/FINAL_PROJECT_REPORT_FA_V1.6.md`؛ گزارش مبتنی بر کد، DB، CI، Benchmark ده‌Seedی، Robustness، طبقه‌بندی چندکلاسه و محدودیت‌ها؛ Commit مبنا `066a55d6` | جایگزینی شواهد Synthetic-only با داده واقعی مجاز، Cross-Domain و نتایج مستقل؛ گزارش برای ادعای صنعتی کامل نیست |
| ۱۵۶ | Final quality standard | Partial | acceptance standard in coverage docs | close all critical failures and release audit |
| ۱۵۷ | Educational Quality Review | Partial | audit doc | final review after complete module set |
| ۱۵۸ | Educational Coverage Matrix | Partial / بهبود‌یافته | ماتریس ۱۷۱ الزام، نقشه مفهومی ۱٫۶، واژه‌نامه و دفترچه آزمایشگاه | تکمیل همه زیرموضوع‌ها یا ثبت Blocked/Out-of-Scope همراه مالک و شواهد |
| ۱۵۹ | Software Quality Audit | Partial / evidence-driven QA PASS | Commit `a04313fc`: Python CI #50917473961 (۷/۷، ۳۳۰ تست در هر Python)، Windows/Ubuntu #50917473932 (۴/۴)، Gitleaks #50917473933 موفق؛ Cross-Domain CLI و leakage tests سبز | coverage gate، type checking، SAST کامل، HIL، Production و ارزیابی میدانی باقی‌اند |
| ۱۶۰ | AI/Dataset Quality Audit | Partial / synthetic ten-seed baseline measured | Benchmark #50902561473 روی `fb610c85`: ۱۰ Seed، سه Level، ۱۸۰ اجرای پایه و ۱۲۶۰ Robustness؛ ۱۸/۴۲ aggregate، ۶۰ pairwise، همه Validatorها و Artifact upload موفق؛ ضعف Macro-F1/FPR و نقاط ضعف FDI/Gradual Drift مستند | Cross-Domain، داده واقعی دارای مجوز، Calibration، بهبود مدل و ارزیابی مستقل باز است |
| ۱۶۱ | Database Quality Audit | Partial / SQLite + PostgreSQL query and transaction tests PASS | Outbox atomicity، PostgreSQL Lease exclusivity/fencing، oldest age و expired leases؛ latest-window و history query با filter/JSON decoding؛ Python CI #51122715043: PostgreSQL 26 passed و TimescaleDB 15 passed؛ Unit 566/18 در هر دو Python؛ Ruff، Mypy، Bandit سبز | Load/Scale، Backup encryption/DR، PITR/WAL، Compression/Retention/Continuous Aggregate، retention/partition دفتر Replay/DLQ، alert routing مرکزی و پذیرش Production باز است |
| ۱۶۲ | Repository Quality Audit | Partial / بهبود‌یافته | QUALITY_ASSURANCE_REPORT.md، LICENSE_DECISION.md و CITATION.cff | secret/dependency scanning خودکار و ممیزی حقوق تمام دارایی‌های ثالث |
| ۱۶۳ | Whole-project consistency | Partial | architecture and coverage | cross-check data fields, module names, paths, diagrams and docs |
| ۱۶۴ | PASS / hosted clean-runner acceptance | `.github/workflows/platform-acceptance.yml`؛ چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12؛ Run #50917473932 روی Commit `a04313fc` موفق | اجرای دستی روی Desktop کاربر، سرویس‌های واقعی و HIL هنوز جداست |
| ۱۶۵ | PASS / hosted installation acceptance | QUICKSTART_FA.md و INSTALLATION_AND_SETUP_FA.md؛ نصب تمیز در venv مستقل روی Windows/Ubuntu × Python 3.11/3.12، pip check و CLI موفق | اجرای مستقل روی Desktop کاربر و Gateway واقعی هنوز ثبت نشده است |
| ۱۶۶ | Full laboratory execution guide | Implemented baseline | FULL_LAB_WORKBOOK_FA.md شامل ۱۴ آزمایش، فرمان، کنترل، شواهد و محدودیت‌ها | اجرای مستقل همه آزمایش‌ها و ثبت artifactهای هر اجرا |
| ۱۶۷ | Complete demonstration project | Implemented baseline / CI pass | src/iot_sensor_integrity/reference_project.py، tests/test_reference_project.py و docs/REFERENCE_PROJECT_GUIDE_FA.md؛ ده پروژه کوچک اجرایی در examples/small_projects/ و tests/test_small_projects.py | Baselineها تک‌متغیره/آموزشی و داده مصنوعی‌اند؛ classifier عملیاتی و پذیرش میدانی باز است |
| ۱۶۸ | Mentor question bank | Implemented baseline | docs/MENTOR_QUESTION_BANK_FA.md با ۴۵ پرسش/پاسخ مقدماتی، متوسط و پیشرفته | توسعه پاسخ‌های اختصاصی برای تمام زیربخش‌های ۱۹ ماژول |
| ۱۶۹ | Bilingual technical glossary | Implemented baseline | docs/technical_glossary_fa_en.md | گسترش اصطلاحات با بازبینی منتور و کنترل یکسانی واژگان |
| ۱۷۰ | Concept relationship map | Implemented baseline / جزئی | docs/CONCEPT_RELATIONSHIP_MAP_V1.6.md و Mermaid prerequisite map | افزودن نگاشت تصویری کامل‌تر و کنترل پیش‌نیاز همه زیربخش‌ها |
| ۱۷۱ | Final Acceptance Criteria | Partial / Trust archive signed provenance and systemd scheduler software gates PASS; production/field acceptance pending | Python CI #51281817526 روی SHA `89812f24`: 7/7 Job؛ 3.11/3.12 هرکدام 685 passed/18 skipped؛ API/OIDC 62، PostgreSQL 28، Redis 12، MQTT 23، TimescaleDB 15؛ Ruff pass؛ Clean OS #51281817463 چهار Runner؛ Gitleaks #51282185920 روی docs SHA `68c5d0c0` موفق؛ Trust Archive Ed25519 signed Manifest, strict trusted-key restore, old unsigned compatibility, PostgreSQL→SQLite provenance restore, Linux/systemd scheduled-export template and shell safety tests PASS | Licensed real sensor data، independent Ground Truth، Cross-Domain/Plant holdout، field calibration، Alertmanager delivery/SLO، Backup encryption/Off-site، PITR/DR، KMS/HSM/key lifecycle، retention approval، HA/failover، GPU/HIL/Gateway، Desktop/Office، Branch Protection، RBAC Dashboard و مجوز ثالث همچنان باز هستند |

## ۳. جمع‌بندی نسخه ۱٫۴

**در نسخه ۱٫۴ توسعه‌یافته:** کتابچه و کتاب درس، ۱۹ جزوه، ۱۹ ارائه مستقل، یادداشت مدرس و تمرین، راهنمای آزمایشگاه، داوری، Python، دیتاست، پایگاه داده، رفع اشکال، پژوهش و انتخاب داده، score sheet و قالب‌های گزارش ایجاد شده‌اند. ارائه اصلی دیگر با عنوان «راهنمای منتور» برچسب‌گذاری نمی‌شود.

**باقی‌مانده‌های اصلی:** benchmark Cross-Domain و چنددیتاستی برای ML/DL، بهبود علمی Baselineهای آماری، Classifier عملیاتی نوع/حسگر/زمان و داده واقعی دارای مجوز، Revisionهای دامنه‌ای بعدی، Timescale Compression/Retention/Continuous Aggregate و benchmark، Backup encryption/Off-site/PITR/DR، secret rotation عملیاتی، Broker و PKI/ACL Production، MFA و چرخه حساب/Token در IdP، KMS/Vault/HSM، SIEM مرکزی/retention، بار Production، پذیرش Desktop و HIL/Gateway واقعی. Benchmark مصنوعی چندSeed و ممیزی SBOM/CVE در مخزن اجرا می‌شوند، اما جایگزین داده میدانی یا تأیید Production نیستند.

## ۴. سیاست اعلام نسخه نهایی

تا زمانی که همه ۱۷۱ الزام یا تکمیل نشده‌اند یا با دلیل، شاهد و مالک به‌صورت Blocked/Out-of-Scope ثبت نشده‌اند، نسخه نهایی کامل اعلام نمی‌شود. هیچ Accuracy، F1، throughput یا نتیجه آزمایشی بدون artifact قابل‌بازتولید و پروتکل ثبت‌شده گزارش نخواهد شد.

## به‌روزرسانی وضعیت کد — ۲۰ دسامبر ۲۰۲۶

| شناسه پرامپت | موضوع | وضعیت تازه | شاهد |
|---|---|---|---|
| ۱۵–۱۶ | تشخیص آماری و مدل‌های ML | Partial | advanced_detectors.py و تست‌های EWMA/CUSUM/IQR/Stuck-at؛ اتصال کامل و benchmark باز است |
| ۱۸–۱۹ | یادگیری عمیق | Partial | deep_learning.py شامل MLP/CNN1D/LSTM/GRU/Autoencoder؛ آزمون CPU ۲۴ تست در کل افزوده‌ها، benchmark باز |
| Sensor Trust Scoring | Partial / software calibration, immutable policy registry, label-free inference, persisted post-inference drift monitor, bounded Prometheus exporter and recording/alert templates implemented; full current-code CI PASS | Group-disjoint four-split calibration; strict versioned JSON policy; separate Dataset/Label fingerprints; SHA-256 verified Registry; online label-free prediction with authentication Hard Veto; drift windows bound to policy identity and persisted in SQLite/PostgreSQL; Dashboard page; Prometheus last-persisted-window gauges with fixed labels; rule templates distinguish missing/stale/insufficient/degradation/exporter health; current code/test SHA `c4da0eec`, 7/7 Python jobs and 4/4 OS runners PASS | Empirical/field calibration, independently adjudicated real labels, Cross-Device/Cross-Time/Plant Holdout, confidence intervals, signed trust chain, Alertmanager deployment/SLO approval, centralized alerting and production rollout remain open |
| ۱۲۶–۱۳۰ | Model Lifecycle / Model Card | Partial | قالب Model Card در بسته هست؛ registry و monitoring عملیاتی باز |
| ۱۲۱–۱۲۵ | Benchmark / Ablation / Robustness | Pending | آزمون واحد به معنی benchmark پژوهشی نیست |


## تکمیل مسیر چندکلاسه حمله و جلوگیری از نشت سناریو

| شناسه الزام | شرح | وضعیت | شاهد | محدودیت |
|---|---|---|---|---|
| استخراج ویژگی سری زمانی | Partial/بهبود‌یافته | features/temporal.py | rolling state اکنون به scenario_id محدود است؛ ویژگی‌های دامنه‌ای هنوز نیاز به توسعه دارند |
| تشخیص نوع حمله | Partial/پیاده‌سازی پایه | detection/classical_ml.py، experiments/scripts/run_synthetic_attack_classification.py | فقط baseline مصنوعی؛ نه benchmark میدانی |
| جلوگیری از Data Leakage | Partial/تقویت‌شده | evaluation/splitting.py | گروه‌بندی سناریویی فعال؛ ارزیابی بین‌دستگاهی/بین‌دامنه‌ای هنوز باز است |
| ۶۴–۶۵ | ارزیابی Point/Event | Partial / diagnostic metrics implemented and CI-tested | `evaluation/metrics.py`، `event_metrics.py`؛ تطبیق یک‌به‌یک رخداد، Event P/R/F1، Detection Delay؛ در صورت ورودی مدل مستقل، گزارش کلاس‌به‌کلاس نوع حمله و Sensor ID با Confusion Matrix و Macro/Weighted-F1؛ خطای علامت‌دار و قدرمطلق مرز شروع/پایان رخداد | اتصال پیش‌بینی‌گر مستقل نوع/حسگر/زمان، ارزیابی Holdout چنددیتاستی و داده واقعی مجاز؛ معیارهای classification شرطی بر رخدادهای تطبیق‌یافته‌اند |


---

## ممیزی افزوده نسخه ۱٫۶ — امنیت درخواست، Nonce و Credential

این به‌روزرسانی، وضعیت واقعی شاخه توسعه را ثبت می‌کند و هیچ قابلیت طراحی‌شده‌ای را به‌عنوان سرویس عملیاتی معرفی نمی‌کند.

| موضوع | وضعیت v1.6 | شاهد | محدودیت/اقدام باز |
|---|---|---|---|
| امضای درخواست دستگاه | Implemented | `sign_request`، `canonical_request`، `verify_request` و `api/app.py` | KMS/Vault/HSM و عملیات Production باقی است |
| اعتبارنامه دستگاه | Implemented / file reload + OIDC admin route + operator coordinator | `DeviceKeyStore.reload_from_environment()`، `POST /api/v1/admin/device-keys/reload` و CLI `iot-integrity-reload-device-keys`؛ Reload اتمیک در هر پردازه، Role `administrator` پیش‌فرض، Scope `device-keys:rotate`، Audit intent/result، اجرای ترتیبی URLهای مستقیم و رد Redirect؛ تست unit/API و Windows/Ubuntu موفق | KMS/HSM/Vault، Service Discovery، watcher، rollback و ابطال متمرکز همه Workerها/Hostها و credential lifecycle مرکزی باقی است |
| HMAC-SHA256 | Implemented | امضای وابسته به method/path/device/key/timestamp/nonce/body digest | HMAC درستی فیزیکی داده را اثبات نمی‌کند |
| بررسی Timestamp | Implemented | پنجره Clock Skew و تبدیل خطا به AuthenticationError | همگام‌سازی NTP و پیکربندی Production نیازمند عملیات است |
| Nonce TTL | Implemented | `AuthSettings` شرط حداقل (2 \times ClockSkew) را اعمال می‌کند | مقدار واقعی باید با latency و NTP محیط تنظیم شود |
| Replay در یک پردازه | Implemented | `MemoryReplayGuard` با ظرفیت محدود | با restart پاک می‌شود و بین Workerها مشترک نیست |
| Replay توزیع‌شده | Adapter Implemented | `RedisReplayGuard` با `SET NX EX` و fail-closed | تست Integration با Redis 7 و دو Client مستقل در CI موفق شد؛ ۱۶ تلاش هم‌زمان برای یک Nonce نیز فقط یک Claim موفق دارند؛ failover/ACL/TLS/persistence باقی است |
| ورود/هویت کاربر انسانی | Partial / Resource Server + admin operations implemented | `OIDCVerifier` با JWKS، issuer/audience/exp/iat؛ Model Registry با `models:read`؛ مدیریت کلید با `device-keys:rotate`؛ CLI اپراتوری برای ارسال ترتیبی Reload به فهرست صریح Workerها | Identity Provider، Login، MFA، Session/Password lifecycle و Token issuance external؛ Service Discovery، کنترل‌کننده خودکار ناوگان و rollback چند Worker باقی است |
| JWT/Access/Refresh Token | Access validation implemented; issuance not implemented | OIDC JWT verifier و آزمون RSA/JWKS | Access/Refresh issuance در IdP خارجی؛ HMAC دستگاه Bearer Token نیست |
| کنترل دسترسی API | Implemented baseline / Role + Scope + Audit | HMAC برای Device Ingestion؛ Model Registry با Role و `models:read`؛ key reload با administrator پیش‌فرض و `device-keys:rotate`؛ CLI برای Reload ترتیبی Workerهای اعلام‌شده؛ Audit در `system_logs` | Audit مرکزی/SIEM، Service Discovery و هماهنگی خودکار/rollback Workerها، per-model policies و hardening عملیاتی باقی است |
| TLS | Deployment Requirement | Production checklist | TLS server/config در این کتابخانه پیاده‌سازی نشده است |

### تست‌های امنیتی v1.6

در Workflow شماره `50664764842` هر پنج Job (Python 3.11، Python 3.12، Redis، PostgreSQL و API) موفق شدند. Job API یازده تست را، PostgreSQL هشت تست را و Redis آزمون Race را اجرا کرد. تست API مسیرهای امضای معتبر، Replay، دستکاری بدنه، جعل Device ID، Ground Truth، Timestamp نامعتبر، Query String، بدنه بزرگ و سیاست Production را پوشش می‌دهد. E2E نیز FastAPI→Redis 7→PostgreSQL 16 را به‌صورت واقعی آزموده است.

**قید علمی:** Redis 7 با Claim رقابتی ۱۶ Worker و PostgreSQL 16 با درج/rollback واقعی در CI آزموده می‌شوند. API E2E مسیر پایه دستگاه تا Database را پوشش می‌دهد و Rate Limiter نیز با ۱۶ تلاش هم‌زمان در دو Client مستقل آزمایش می‌شود؛ Gateway سخت‌افزاری، TLS termination، Redis Failover/persistence/ACL/TLS، تنظیم ظرفیت میدانی، latency و بار Production همچنان باز هستند.



## فاز اجرایی پایش جریانی Drift — ۲۰ دسامبر ۲۰۲۶

- کد: src/iot_sensor_integrity/detection/drift.py.
- API: PageHinkleyDriftDetector برای یک سری و MultiSensorDriftMonitor برای baseline مستقل هر حسگر.
- مبنا: Median/MAD مقاوم، آماره تجمعی دوطرفه، baseline ثابت، مدیریت None/NaN.
- تست‌ها: تغییر مثبت/منفی، نبود هشدار در Stream پایدار، Missing، reset، baseline immutable، جداسازی حسگر و ورودی نامعتبر.
- محدودیت: این خروجی فقط Level/Mean Shift است؛ به‌تنهایی تشخیص حمله یا پوشش کامل Concept Drift محسوب نمی‌شود. آزمون میدانی، threshold calibration و تغییر واریانس/رابطه حسگرها باز است.


## تکمیل فاز اتصال سرتاسری — ۲۰ دسامبر ۲۰۲۶

- SQLite اکنون علاوه بر اندازه‌گیری‌ها، خروجی پیش‌بینی‌های مستقل مدل را در detection_results ذخیره می‌کند.
- متد store_predictions برابری طول، binary labels، finite/non-negative scores، شناسه حسگر و وجود اندازه‌گیری قبلی را کنترل می‌کند.
- تست یکپارچه: generator → ingestion validation → per-sensor IQR baseline → point/event metrics → SQLite measurements + predictions.
- معیارهای این تست فقط شواهد اتصال نرم‌افزار روی داده مصنوعی هستند؛ هیچ claim پژوهشی یا عملکرد صنعتی از آن استخراج نمی‌شود.


## توسعه تکمیلی PostgreSQL — ذخیره خروجی تشخیص

در شاخه feat/postgres-prediction-store متدهای PostgresStore.store_predictions و detection_count اضافه شده‌اند. متد جدید همان کنترل‌های قرارداد SQLite را دارد: هم‌ترازی آرایه، binary label، score متناهی/نامنفی و وجود حسگر ثبت‌شده. Test Integration خروجی Prediction را در PostgreSQL 16 ذخیره و تأیید می‌کند که label/attack_event_id واقعی به فیلد پیش‌بینی کپی نشده‌اند. تا تکمیل CI و ادغام PR، این تغییر را merged محسوب نکنید.


## تکمیل فاز HTTP Ingestion با HMAC — ۲۰ دسامبر ۲۰۲۶

| شناسه/دامنه | وضعیت | شاهد کد و آزمون | اقلام باقی‌مانده |
|---|---|---|---|
| Per-device rate limiting | پیاده‌سازی‌شده و CI-tested | `RedisSlidingWindowRateLimiter` با Lua اتمیک، بودجه مشترک چند Worker، 429/Retry-After؛ ۱۶ تلاش هم‌زمان در دو Client Redis 7 | تنظیم ظرفیت بر اساس ترافیک میدانی و محدودیت IP/global در Gateway |
| Device HTTP API | پیاده‌سازی پایه / Redis Rate Limit افزوده | `POST /api/v1/measurements`؛ HMAC، Replay Guard، پنجره لغزان Redis Lua بر اساس Device ID تأییدشده، 429/Retry-After و Health Check؛ تست دو Client/۱۶ تلاش در Redis 7 | TLS termination، tuning زیر بار واقعی، IP/global limits در Gateway و استقرار Production |
| HMAC قبل از Parse | پیاده‌سازی‌شده | امضای بایت‌های خام قبل از JSON parsing | کلید و کد دستگاه باید در محیط امن نگهداری شوند |
| اندازه/Batch Limit | پیاده‌سازی‌شده | حداکثر ۱ MB و ۵۰۰۰ رکورد؛ کنترل در حین stream | WAF و rate limit در Gateway |
| عدم پذیرش Ground Truth | پیاده‌سازی‌شده | رد label، attack_type، original_value و فیلدهای مدل | Audit مستقل پذیرش/رد برای Production |
| Device-to-Sensor Binding | پیاده‌سازی‌شده | SQLite/PostgresStore؛ Sensor ID به Device ID/type/unit متصل است | بازبینی race در محیط پرترافیک و سیاست تغییر مالکیت |
| HTTP→Redis→PostgreSQL | Integration E2E افزوده | `tests/integration/test_api_postgres_redis_e2e.py` | منتظر اجرای نهایی CI همین commit و افزودن Gateway واقعی |
| MQTT و هویت انسانی | Partial / External | پل MQTT 5 به HTTP با mTLS کلاینت پل، QoS 1، نگاشت User Property به Headerهای HMAC و ACK کنترل‌شده؛ OIDC Resource Server با Role/Scope/Audit نیز پیاده شده | Broker واقعی، mTLS/ACL دستگاه‌ها، QoS/session policy در Broker، MFA/Token در IdP و SIEM عملیاتی باقی است |

**مرز فنی:** API دستگاه را نباید به‌عنوان API ورود کاربر یا Gateway Production کامل معرفی کرد. امضای HMAC اصالت کلید و تمامیت درخواست را کنترل می‌کند، نه صحت فیزیکی مقدار سنسور.


**شاهد پذیرش CI:** [Workflow 50664764842](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50664764842) — پنج Job موفق؛ تست API/E2E برابر ۱۱، تست PostgreSQL برابر ۸ و تست Redis رقابتی موفق. این شاهد، آزمون آزمایشگاهی CI است و به معنی آزمون Gateway سخت‌افزاری یا آماده‌بودن Production نیست.


## ممیزی تکمیلی قابلیت‌های موجود — ۲۰ دسامبر ۲۰۲۶

- Deep Learning در کد اختیاری PyTorch شامل MLP/CNN1D/LSTM/GRU/Autoencoder و CPU smoke tests است؛ benchmark پژوهشی چند Seed و دیتاست هنوز انجام نشده است.
- داشبورد پایه Streamlit و آشکارسازهای Robust Z-score/EWMA/CUSUM/IQR/Stuck-at وجود دارند؛ اتصال زنده و production hardening باز است.
- Sensor Trust Score یک شاخص heuristic توضیح‌پذیر با hard veto احراز اصالت است؛ calibrated probability یا اثبات صحت فیزیکی محسوب نمی‌شود.
- API دریافت دستگاه با HMAC، Redis Replay Guard، Redis sliding-window rate limiter و OIDC/JWT Resource Server برای Model Registry و مدیریت کلید در main پیاده‌سازی شده‌اند. Rate Limit بر Device ID پس از HMAC معتبر اعمال و در خرابی Redis Fail-Closed است. Model Registry به Role و Scope `models:read` و Key Reload به Role مدیریتی و Scope `device-keys:rotate` نیاز دارد. رویدادهای تصمیم‌ها در Audit ثبت می‌شوند. Reload فقط پردازه دریافت‌کننده را تغییر می‌دهد؛ fan-out همه Workerها، IdP/Login/MFA، صدور/تمدید Token، KMS/Vault و SIEM مرکزی باقی‌اند؛ پل MQTT 5 در CI با Mosquitto mTLS/ACL آزمایش شده، اما Broker Production و پذیرش میدانی لازم است.
- قالب‌های Issue برای Bug، Dataset، Experiment و Documentation و سیاست منع Issue خالی فراهم شده‌اند.


## فاز نخست Explainability — ۲۰ دسامبر ۲۰۲۶

- اضافه شدن permutation feature importance برای هر ستون با خروجی mean/std و صدک‌های تجربی تکرارها.
- پشتیبانی از جابه‌جایی سراسری و جابه‌جایی محدود به گروه/حسگر برای جلوگیری از مخلوط‌شدن توزیع پایه حسگرها.
- آزمون رتبه‌بندی ویژگی informative نسبت به noise، reproducibility، عدم mutation ورودی و اعتبارسنجی آرگومان‌ها.
- مرز علمی: این روش وابستگی مدل به ویژگی را اندازه می‌گیرد؛ SHAP، اثر علّی یا local explanation نیست.


## فاز نخست برآورد عدم‌قطعیت — Split Conformal Classification

- آستانه nonconformity از مجموعه Calibration مستقل و با order statistic محافظه‌کارانه محاسبه می‌شود.
- به‌جای برچسب قطعی، مجموعه کلاس‌های سازگار برای هر نمونه بازگردانده می‌شود.
- سنجه‌ها: empirical coverage، average set size، singleton rate و empty-set rate.
- ادعای پوشش فقط تحت فرض exchangeability و به‌صورت marginal است؛ ضمانت class-conditional یا مقاوم به dataset shift ادعا نمی‌شود.


## تکمیل فاز سناریوهای محیطی و رجیستری Artifact — ۲۰ دسامبر ۲۰۲۶

| قابلیت | وضعیت | شاهد | مرز/کار باز |
|---|---|---|---|
| Ambient temperature/humidity offsets | Implemented | `EnvironmentalProfile` | اعتبارسنجی با فرایند فیزیکی واقعی |
| Process load/noise/regime shift | Implemented | `process_load_scale`, `noise_scale`, `regime_change_index` | کالیبراسیون به داده plant |
| Sensor fault injection | Implemented | dropout/stuck/bias/drift در بازه کنترل‌شده | چندخرابی هم‌زمان و مدل خرابی مبتنی بر سخت‌افزار |
| Ground Truth separation | Implemented | خرابی محیطی/عملیاتی به‌صورت label=0 می‌ماند؛ حمله باید جداگانه اعمال شود | سیاست ترکیب چند حمله و چند خرابی |
| Model file registry | Implemented | SHA-256 content-addressed artifacts؛ عدم اجرای/Deserialize فایل | چندنویسنده، Object Storage و Artifact Signing |
| Immutable model version | Implemented | نام/نسخه و checksum؛ metadata نیز immutable | promotion/rollback و اتصال به inference service |
| Integrity verification | Implemented | size/hash verification و کنترل مسیر | امضای کلیددار، SBOM و attestation |
| Model monitoring | Partial | drift detectors موجودند | اتصال ثبت مدل/نسخه به پایش عملکرد و هشدار |



## تکمیل فاز Model Monitoring — ۲۰ دسامبر ۲۰۲۶

| شاخص | وضعیت | شاهد | محدودیت |
|---|---|---|---|
| Frozen reference profile | Implemented | `ModelMonitor.fit_reference` و Quantile bins | Reference باید از داده سالم/نماینده انتخاب شود |
| Feature drift | Implemented | PSI به‌ازای هر ویژگی | PSI هشدار توزیع است، نه تشخیص حمله یا اثبات افت مدل |
| Missingness | Implemented | Missing/non-finite rate | طبقه‌بندی علت افت داده به لایه Gateway نیاز دارد |
| Prediction rate | Implemented | سهم خروجی مثبت در هر Batch | نرخ هشدار مثبت، Precision/Recall نیست |
| Inference latency | Implemented | p50 و p95 milliseconds | instrumentation واقعی باید در لایه inference فراخوانی شود |
| Labelled quality | Optional | Point metrics فقط با y_true مستقل | وابسته به Ground Truth معتبر و بدون leakage |
| Artifact integrity | Optional | Registry checksum در هر evaluate مجدداً verify می‌شود | Artifact signing و trusted storage باقی‌اند |
| Monitoring History | Implemented | `model_monitoring_snapshots` در SQLite/PostgreSQL؛ store_monitoring_report و monitoring_count | daemon/scheduler، Prometheus/OpenTelemetry و routing باقی‌اند |



## تکمیل فاز Migration نسخه‌بندی‌شده — ۲۰ دسامبر ۲۰۲۶

| قابلیت | وضعیت | شاهد | محدودیت |
|---|---|---|---|
| Alembic configuration | Implemented | `alembic.ini`, `migrations/env.py` | کنترل secret/URL در استقرار واقعی بر عهده محیط است |
| Schema baseline | Implemented | `0001_schema_baseline.py` از SQLite/PostgreSQL SQL schema استفاده می‌کند | Baseline فقط سازنده جداول/Indexهای مفقود است |
| Non-destructive adoption | Implemented | `CREATE TABLE/INDEX IF NOT EXISTS`؛ داده موجود حذف نمی‌شود | schema drift پیچیده نیازمند diff و بازبینی دستی است |
| SQLite repeatability | Tested | `tests/test_database_migrations.py` دو اجرای upgrade و حفظ جدول قبلی را می‌آزماید | downgrade اولیه مخرب نیست و پشتیبانی نمی‌شود |
| PostgreSQL 16 repeatability | Tested in CI | `tests/integration/test_postgres_migrations.py` در Schema ایزوله | Revisionهای incremental و multi-schema deployment باقی‌اند |
| Future downgrade | Pending | Baseline اولیه عمداً downgrade را رد می‌کند | برای Revisionهای افزایشی آینده، rollback کنترل‌شده اضافه شود |



### تکمیل هم‌زمانی رجیستری مدل

| کنترل | وضعیت | شاهد | محدودیت |
|---|---|---|---|
| Registry initialization lock | Implemented | قفل مشترک هنگام ایجاد/خواندن اولیه Index | فایل‌سیستم محلی و قابلیت Lock آن فرض شده است |
| Cross-process writer lock | Implemented | `FileLock` روی `.registry.lock` با timeout قابل تنظیم | قفل توزیع‌شده چندمیزبانه ارائه نشده است |
| Lost-update concurrency test | Implemented / CI | شش Process مستقل، شش مدل متفاوت، حفظ هر شش رکورد و verify checksum | تست روی یک میزبان؛ نه Object Storage چند Region |


## تکمیل فاز OIDC JWT و RBAC انسانی — ۲۰ دسامبر ۲۰۲۶

| کنترل | وضعیت | شاهد | محدودیت/مسئولیت خارجی |
|---|---|---|---|
| OIDC Resource Server | Implemented | `security/oidc.py::OIDCVerifier` | Discovery/IdP operation با سرویس خارجی |
| JWKS key resolution | Implemented | `PyJWKClient`, `kid`, signature validation | نگهداری و rotation کلیدها در IdP |
| Issuer/Audience/Time | Implemented | `iss`, `aud`, `exp`, `iat`, optional `nbf`, leeway | هم‌ترازی clock و policy با IdP |
| Algorithm allowlist | Implemented | فقط الگوریتم‌های امضای نامتقارن تأییدشده | انتخاب Key Type/Algorithm در IdP |
| Role extraction | Implemented | Claim مستقیم، groups و Keycloak realm/client roles | Provisioning/role assignment در IdP |
| Model registry access | Implemented | `GET /api/v1/admin/models`، Role allowlist، Scope `models:read` و ثبت مجاز/رد/خطا در `system_logs` | Authorization per-model، SIEM مرکزی و retention عملیاتی باقی است |
| Login/Password/MFA | External | به IdP واگذار شده | در مخزن پیاده‌سازی نمی‌شود |
| Token issuance/refresh/revocation | External | IdP مسئول صدور و چرخه عمر توکن است | API مدیریتی/Revocation introspection در مخزن نیست |


## تکمیل شواهد نهایی و مستندات مستقل — ۲۰ دسامبر ۲۰۲۶

| کنترل | وضعیت | شاهد | محدودیت/کار باقی‌مانده |
|---|---|---|---|
| Reference Project CLI | Implemented baseline / CI pass | src/iot_sensor_integrity/reference_project.py و tests/test_reference_project.py | Baseline تک‌متغیره و داده مصنوعی |
| Full Installation Guide | Implemented | INSTALLATION_AND_SETUP_FA.md | پذیرش مستقل دستگاه تمیز Windows/Ubuntu |
| Full Lab Workbook | Implemented | FULL_LAB_WORKBOOK_FA.md با ۱۴ آزمایش | اجرای مستقل همه آزمایش‌ها و ثبت Result Artifacts |
| Mentor Question Bank | Implemented baseline | docs/MENTOR_QUESTION_BANK_FA.md با ۴۵ پرسش/پاسخ | پاسخ‌های اختصاصی برای همه زیرموضوع‌ها |
| Technical Glossary | Implemented baseline | docs/technical_glossary_fa_en.md | گسترش اصطلاحات تخصصی براساس بازبینی منتور |
| Final Acceptance / QA | Partial / evidence-driven | docs/FINAL_DELIVERY_ACCEPTANCE_V1.6.md و QUALITY_ASSURANCE_REPORT.md | تکمیل QA انتشار جاری و تست‌های OS/HIL |
| License / Citation | Documented | LICENSE_DECISION.md و CITATION.cff | تصمیم مالک درباره مجوز اسناد/دارایی‌های ثالث |
| Visual release v1.6 | PASS / Build + Validate | Build #50681240101 و Validate #50681240145؛ Commit انتشار 83baab257a13 | QA خودکار کامل شد؛ پذیرش OS/HIL/Production از این کنترل جداست |


## تکمیل بسته ده پروژه کوچک و انتشار نهایی — ۲۰ دسامبر ۲۰۲۶

| کنترل | وضعیت | شاهد | محدودیت/کار باقی‌مانده |
|---|---|---|---|
| Ten runnable mini-projects | Implemented / CI pass | examples/small_projects/ و tests/test_small_projects.py؛ Python CI #50681472165 | همه نمونه‌ها آموزشی‌اند؛ پذیرش مستقل OS/HIL و اعتبارسنجی میدانی جداست |
| Mini-project 01 schema contract | Implemented / CI | آزمون Schema معتبر/نامعتبر و حفظ ورودی | محدوده‌های مهندسی نیازمند Datasheet واقعی |
| Mini-project 02 HMAC/Nonce | Implemented demo | HMAC-SHA256 و رد بدنه/Nonce تکراری | کلید و Nonce Store نمونه برای Production نیست |
| Mini-project 03–09 detection/evaluation | Implemented baseline | Calibration جدا، Replay، Freeze، CUSUM، peer context، Dataset Card و Point/Event report | Classifier/مدل فیزیکی و benchmark میدانی کامل نیست |
| Mini-project 10 SQLite evidence | Implemented / CI | Experiment FK، Prediction rows، Backup/Restore و آزمون بقای شمارش‌ها | encryption، off-host backup، retention و DR عملیاتی باز است |
| Persian release rebuild | PASS | ۵۹ PDF، ۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX | پذیرش مستقل سیستم‌عامل/HIL خارج از این Workflow است |
| Persian release QA | PASS | Noto Sans Arabic، RTL Word/PPTX=100%، صفر صفحه خالی، صفر تصویر شخصی، ۳۷ Preview Sheet | بازبینی محتوایی عمیق همه فصل‌ها و پذیرش کاربر همچنان لازم است |

## الحاقیه فنی Endpoint مدیریت کلید — ۲۱ دسامبر ۲۰۲۶

**Commit کد آزموده‌شده:** `5f6d2f7c8a107b558a02d45bf465a987b5dea15a96fd4935b859d599722972ea`

| کنترل | وضعیت | شاهد اجرا | محدودیت باقیمانده |
|---|---|---|---|
| OIDC admin route برای Reload کلید | Implemented / CI-tested | `POST /api/v1/admin/device-keys/reload`؛ Role پیش‌فرض administrator و Scope `device-keys:rotate` | فقط پردازه دریافت‌کننده؛ بدون fan-out چند Worker/Host |
| Audit قبل از عملیات | Implemented / CI-tested | ثبت `device_key_reload_requested` پیش از اجرای Reload؛ نبود Audit مانع شروع عملیات است | SIEM/WORM و retention مرکزی باقی است |
| Audit نتیجه عملیات | Implemented / CI-tested | `security.credential_management` برای موفقیت و شکست | اگر Audit نهایی بعد از Reload شکست بخورد، وضعیت پردازه باید بررسی شود |
| Failure-safe key reload | Implemented / CI-tested | فایل جدید کامل اعتبارسنجی می‌شود؛ در صورت خطا Mapping قبلی حفظ می‌شود | KMS/Vault/HSM و صفرسازی امن حافظه پیاده‌سازی نشده‌اند |
| API/OIDC tests | PASS | Python CI #50744168296: ۵۱ passed، ۵ warnings؛ ده تست مستقل مدیریت کلید | IdP واقعی و چند Worker واقعی در محیط CI آزمایش نشده‌اند |
| Unit tests / lint | PASS | Python 3.11 و 3.12 هرکدام ۱۸۰ passed، ۱۲ skipped؛ Ruff موفق | تست‌های skip شده وابستگی‌های اختیاری دارند و در Jobهای تخصصی جداگانه بررسی می‌شوند |
| Platform acceptance | PASS | #50744168378: چهار Runner Windows/Ubuntu × Python 3.11/3.12 | Desktop کاربر و HIL/Gateway واقعی خارج از CI هستند |
| Secret scan / SBOM / benchmark | PASS | Gitleaks #50744168301؛ SBOM #50744168291 با ۷۲ مؤلفه و صفر آسیب‌پذیری شناخته‌شده؛ Benchmark #50744168275 | نتایج Synthetic benchmark جایگزین داده میدانی نیستند |

این الحاقیه فقط وضعیت Endpoint مدیریت کلید را می‌بندد؛ معیارهای دیگر ماتریس ۱۷۱ الزام، وضعیت Partial/Blocked قبلی خود را حفظ می‌کنند.

### تکمیل آزمون مدیریت Credential در PostgreSQL

- [x] `test_postgres_store_persists_device_key_management_audit` در PostgreSQL 16 اجرا شد و event type، Request ID، هویت مدیر، Role/Scope و نبود Secret/Token را کنترل کرد.
- [x] PostgreSQL Integration روی Commit `37bf9b6c`: ۱۵ passed، ۴ warnings؛ Ruff موفق.
- [x] API/OIDC Integration: ۵۱ passed؛ ده مسیر کلید مدیریتی شامل Bearer غایب، Token نامعتبر، OIDC غیرفعال، Role/Scope، Role سفارشی و وضعیت Audit قبل/بعد از Reload.

## فاز Backup/Verify/Restore PostgreSQL — پیاده‌سازی پایه و آزمون CI

| کنترل | وضعیت | شاهد | محدودیت/کار باقی‌مانده |
|---|---|---|---|
| PostgreSQL custom backup | Implemented | `backup_postgres_database` با `pg_dump --format=custom`، انتشار بدون overwrite، فایل و Manifest با مجوز owner-only | Backup encryption و ذخیره Off-site |
| Secret handling | Implemented baseline | حذف Password از آرگومان ابزار و استفاده از PGPASSFILE موقت با mode 0600 | اتصال مستقیم KMS/Vault و سخت‌سازی credential lifecycle |
| Artifact integrity | Implemented / CI | Manifest حاوی size، SHA-256، Database Name و UTC؛ Verify با `pg_restore --list` | امضای کلیددار Manifest و attestation |
| Safe restore | Implemented / CI passed | PostgreSQL 16.16؛ مقصد خالی و نام دقیق تأییدشده، رد system DB و مقصد دارای جدول/schema کاربر؛ عدم استفاده از `--clean`/`--create`؛ بازیابی دو ردیف و کنترل محتوا | Restore drill زمان‌دار، بازیابی PITR/WAL و DR |
| Real PostgreSQL acceptance | PASS / CI | PostgreSQL 16.16 + Client 16.16؛ ۲۰ تست PostgreSQL موفق، شامل Alembic upgrade/downgrade/re-upgrade، Role separation و Backup/Verify/Restore؛ Ruff موفق | آزمون زمان‌بندی‌شده Restore، PITR/WAL و RPO/RTO در محیط عملیاتی هنوز لازم است |
| PostgreSQL role separation | Implementation + CI acceptance | `postgresql_roles.sql` دو نقش owner/runtime می‌سازد؛ Alembic از `IOT_POSTGRES_MIGRATION_URL` و API از `IOT_POSTGRES_URL` استفاده می‌کند؛ runtime insert/select موفق و UPDATE/DDL رد می‌شوند | Password rotation/Secret Manager، IAM سازمانی، provisioning چندمحیطی و hardening deployment باقی است |
| Alembic incremental revision | PASS / CI | `0002_audit_event_time_idx`؛ Upgrade از 0001، downgrade فقط ایندکس و re-upgrade روی SQLite/PostgreSQL 16؛ `idx_system_logs_event_time` در Schemaهای تازه نیز موجود است | Revisionهای دامنه‌ای آینده، قرارداد data migration، rollout بدون lock و downgrade هر تغییر آتی باقی است |

## فاز TimescaleDB Hypertable اختیاری — پیاده‌سازی و CI

| کنترل | وضعیت | شاهد | محدودیت/کار باقی‌مانده |
|---|---|---|---|
| Version compatibility | PASS / CI | TimescaleDB 2.32.1 روی PostgreSQL 16.16؛ نسخهٔ پایین‌تر از 2.32.1 در کد رد می‌شود | نصب/Preload/Restart و Extension activation در Production توسط DBA |
| Safe conversion | PASS / CI | Backup با Manifest/SHA، تأیید نام DB، رد رزرو DB، بررسی Foreign Key ورودی و تبدیل اتمیک PK به `(measurement_id, event_time)` | maintenance window و انتقال دیتای حجیم در Production |
| Hypertable behavior | PASS / CI | حفظ ردیف‌های قبلی، ثبت metadata و Chunkها، درج دادهٔ تازه از همان PostgresStore | ارزیابی Chunk Interval بر اساس workload |
| Idempotency | PASS / CI | اجرای دوم فرمان پاسخ `already_enabled` می‌دهد | عملیات rollback به جدول عادی/تغییر کلید، فرمان خودکار ندارد |
| CI | PASS | Python CI #50777292178؛ Timescale Integration برابر ۱۵ passed و Ruff موفق | سرویس CI موقت معادل استقرار واقعی سازمان نیست |

مسیر TimescaleDB اختیاری است؛ Alembic پایه و API به‌صورت خودکار آن را فعال نمی‌کنند. Compression/Columnstore، Retention Policy، Continuous Aggregate و performance benchmark هنوز بازند.

Restore در صورت شکست میانی ممکن است مقصد را جزئاً پر کند؛ ابزار آن را حذف یا پاک‌سازی خودکار نمی‌کند. اپراتور باید مقصد آزمایشی را حذف و از نو بسازد. وجود این CLI به‌معنی رمزنگاری فایل Backup، نگهداری Off-site، PITR یا DR کامل نیست.
## فاز Robustness Testing مصنوعی — پیاده‌سازی و CI

| کنترل | وضعیت | شاهد | محدودیت/کار باقی‌مانده |
|---|---|---|---|
| Leakage prevention | PASS / CI | Perturbation و Detector فقط `sensor_id/sample_index/value` دریافت می‌کنند؛ Label/Event IDs پس از prediction فقط برای metrics خوانده می‌شوند | آزمون مستقل روی Pipelineهای ML دیگر نیز لازم است |
| Noise/Missingness/Drift/Spike | PASS / CI | ۷ سناریو شامل clean، دو سطح Noise، دو سطح Missingness، gradual drift و random spikes | کالیبراسیون روی حسگر/فرایند واقعی و ترکیب اغتشاش‌ها |
| Reproducibility | PASS / CI | ۳ Seed × ۳ Level؛ ۹ Dataset SHA-256 و ۶۳ Perturbation SHA-256 | پایداری توزیع واقعی/field reproducibility باید بررسی شود |
| Detector comparisons | PASS / CI | ۶ Detector × ۷ Scenario × ۹ Dataset = ۳۷۸ اجرا؛ Point/Event، ۴۲ aggregate و CSV/JSON Artifact | Robustness confidence intervals، effect size و ablation |
| CI | PASS | Python CI #50780341196؛ ۲۳۸ Unit passed در هر نسخه؛ Benchmark #50780341341 موفق و Artifact آپلود شد | نتایج synthetic جایگزین Cross-Dataset/Plant واقعی نیستند |

راهنمای کامل: `docs/ROBUSTNESS_TESTING_FA.md`. سناریوها، اختلالات آموزشی و مصنوعی‌اند؛ هیچ ادعای صنعتی یا میدانی از این آزمون‌ها نتیجه نمی‌شود.
## فاز Uncertainty و Abstention با Split Conformal — پیاده‌سازی

| کنترل | وضعیت | شاهد | محدودیت/کار باقی‌مانده |
|---|---|---|---|
| Finite-sample calibration | Implemented / CI tests | Nonconformity برابر `1 - p(true class)`؛ quantile با رتبه `ceil((n+1)(1-alpha))` | فرض Exchangeability و استقلال Calibration/Test باید در داده واقعی اعتبارسنجی شود |
| Prediction Sets | Implemented / CI tests | مجموعه کلاس‌های سازگار با Quantile؛ Full-set fallback در Calibration کم‌حجم | Conditional/group coverage و چندکلاسه واقعی |
| Abstention | Implemented / CI tests | Singleton به کلاس قطعی، Empty/Multi-class به `None` | Policy اجرایی/ارجاع به اپراتور و action routing |
| Selective metrics | Implemented / CI tests | Selective Coverage، Abstention Rate، Selective Accuracy و Selective Risk؛ no-accept به `null` | گزارش subgroup و calibration drift monitoring |

راهنما: `docs/UNCERTAINTY_ESTIMATION_FA.md`. این ماژول به مدل inference تولیدی/Model Registry متصل نشده و Calibration میدانی هنوز انجام نشده است.
## فاز Online Detection چندحسگری — پیاده‌سازی پایه

| کنترل | وضعیت | شاهد | محدودیت/کار باقی‌مانده |
|---|---|---|---|
| Streaming per sample | Implemented / CI tests | `OnlineSensorIntegrityMonitor.update` و `update_many`؛ ترتیب دریافت را حفظ می‌کنند | Consumer/Backpressure واقعی به MQTT/HTTP هنوز متصل نیست |
| Detector voting | Implemented / CI tests | Robust Z-score، EWMA و CUSUM با `min_votes` قابل تنظیم | Calibration آستانه بر اساس Field Logs و Operating Mode |
| Sensor state isolation | Implemented / CI tests | Baseline و EWMA/CUSUM state برای هر sensor جدا؛ unknown sensor auto-enroll نمی‌شود | Persistence/affinity/fanout چندWorker و restart recovery |
| Missing/invalid handling | Implemented / CI tests | None/NaN/Inf به‌صورت unscored؛ ورودی نامعتبر بدون تغییر state رد می‌شود | Sequence/replay/out-of-order در لایه transport |
| Edge resource acceptance | Not tested on hardware | تست‌های نرم‌افزاری Python 3.11/3.12 | latency p50/p95، throughput، RAM/CPU/Power و HIL روی Gateway واقعی |

راهنما: `docs/ONLINE_DETECTION_FA.md`. این فاز Online Detection نرم‌افزاری را پیاده می‌کند، نه Edge AI آموزش‌دیده یا استقرار توزیع‌شده.
## فاز Ensemble/Hybrid کالیبره‌شده — پیاده‌سازی پایه

| کنترل | وضعیت | شاهد | محدودیت/کار باقی‌مانده |
|---|---|---|---|
| Score contract | Implemented / tests | Scoreهای متناهی در `[0,1]`، ترتیب نام Detector ثابت و هم‌تراز | fit/transform نرمال‌سازی raw score باید با Train/Calibration جدا ساخته شود |
| Weight calibration | Implemented / tests | وزن غیرمنفی از Youden J در threshold پایه 0.5؛ مجموع وزن‌ها یک | آستانه حساس به Operating Point و Class Imbalance؛ cross-validation هنوز لازم است |
| Ensemble threshold | Implemented / tests | انتخاب Balanced Accuracy فقط روی Calibration Split؛ tie-break deterministic | گزارش مستقل روی Holdout/Test واقعی لازم است |
| Fallback | Implemented / tests | اگر تمام Youden Jها صفر باشند Uniform fallback با flag صریح | fallback نباید بدون بررسی به Production promote شود |
| Prediction isolation | Implemented / tests | API پیش‌بینی فقط Score و Calibration state می‌گیرد؛ Label Test ندارد | اتصال به Model Registry، API و Online Monitor |

راهنما: `docs/ENSEMBLE_HYBRID_FA.md`. این پیاده‌سازی پایهٔ الگوریتم است و هنوز Benchmark مستقل Cross-Dataset یا ablation علمی Ensemble تولید نکرده است.
## فاز Physics-Informed Residual و Sensor Dependency Graph — پیاده‌سازی پایه

| کنترل | وضعیت | شاهد | محدودیت/کار باقی‌مانده |
|---|---|---|---|
| Explicit physical constraints | Implemented / CI tests | `LinearSensorConstraint` با Target، Source Coefficients، Intercept و Threshold؛ تنظیمات immutable | تعریف/تأیید ضرایب باید از مهندس فرایند و Datasheet/Plant Model بیاید |
| Robust calibration | Implemented / CI tests | Median/MAD با fallback به IQR/Standard Deviation؛ فقط پنجره سالم هم‌زمان | تفکیک Operating Mode و تأخیر/غیرخطی‌بودن مدل نشده است |
| Residual scoring | Implemented / CI tests | target z-score در برابر ترکیب خطی z-score منبع؛ residual MAD scale و threshold sigma | آستانه و residual باید روی Validation مستقل ارزیابی شود |
| Sensor dependency graph | Implemented / CI tests | یال جهت‌دار Source→Target، DAG validation و رد Cycle | گراف از داده یاد گرفته نمی‌شود؛ GNN/graph inference وجود ندارد |
| Missing handling | Implemented / CI tests | هر قید با وابستگی Missing به `scored=False`, `alarm=None` می‌رسد؛ سایر قیود مستقل ادامه می‌یابند | Time alignment، freshness، delay و out-of-order در ingestion باید اضافه شوند |
| CI | PASS | Python CI #50832467378؛ ۲۸۱ passed در هر نسخه Python؛ Ruff موفق | ضرایب/روابط روی Plant واقعی تأیید نشده‌اند |

راهنما: `docs/PHYSICS_INFORMED_DETECTION_FA.md`. این ماژول residual monitor با قیود اعلام‌شده است؛ Digital Twin یا استخراج خودکار قوانین فیزیکی محسوب نمی‌شود.

## فاز تحلیل آماری Bootstrap و مقایسه زوجی ده‌Seedی

| کنترل | وضعیت | شاهد | محدودیت/کار باقی‌مانده |
|---|---|---|---|
| Bootstrap CI for means | PASS / CI | ۹۵٪ Percentile Bootstrap برای هر معیار در ۱۸ گروه Level/Detector؛ ۱۰ Seed مستقل | CI بین Seedهای مصنوعی است؛ وابستگی درون‌دیتاست و تعمیم واقعی را حل نمی‌کند |
| Paired detector comparison | PASS / CI | ۶۰ مقایسهٔ Candidate−Majority Vote در سه Level و چهار معیار | اصلاح آزمون‌های متعدد مانند Holm هنوز اضافه نشده |
| Effect size | PASS / CI | Cohen’s dz، میانگین اختلاف، CI، positive-difference rate و tie rate | اندازه اثر روی Holdout واقعی و چنددیتاستی لازم است |
| Repeat count | PASS / CI | ۱۰ Seed؛ هشدار کم‌تکرار بودن خاموش | Seedها مستقل از Generator واقعی یا Plant نیستند |
| Base benchmark | PASS / CI | ۱۰ × ۳ × ۶ = ۱۸۰ اجرا؛ ۳۰ دیتاست SHA-256 و ۱۸ تجمیع | Synthetic-only؛ Cross-Dataset/Cross-Device باز |
| Robustness benchmark | PASS / CI | ۱۰ × ۳ × ۷ × ۶ = ۱٬۲۶۰ اجرا؛ ۴۲ تجمیع و ۲۱۰ Perturbation SHA-256؛ Run #50840195755 موفق | اختلال‌های ترکیبی، کالیبراسیون میدانی و adversarial variants باز |
| Artifact | PASS / CI | Benchmark #50838821197؛ Artifact واحد CSV/JSON با موفقیت Upload شد | نتایج جایگزین دادهٔ دارای مجوز یا پذیرش صنعتی نیستند |

راهنما: `docs/STATISTICAL_ANALYSIS_FA.md`. اجرای تأییدشده روی Commit `d32be4206bcaf7f9b315113b9e829bcbad1bc41af7a283a774459cac8a3719aa` انجام شده است.

## تکمیل ممیزی مرزهای احراز هویت و Credential — ۲۲ دسامبر ۲۰۲۶

### دامنه پوشش احراز هویت

| مرز / الزام | وضعیت مبتنی بر شاهد | اجزا و آزمون | موارد باز دقیق |
|---|---|---|---|
| Device HTTP HMAC | Implemented / CI | `security/auth.py`, `api/app.py`, `tests/test_auth.py`, `tests/integration/test_ingestion_api.py` | KMS/Vault/HSM، automatic worker discovery و rollback/revocation سراسری، TLS termination و Gateway واقعی |
| Distributed Replay / Rate Limit | Implemented / CI | Redis `SET NX EX` برای Nonce و Redis Lua sliding window؛ دو Client مستقل و خطای Fail-Closed | Redis production HA/failover، ACL/TLS، persistence، capacity و monitoring |
| Human OIDC/JWT + RBAC | Implemented / CI | JWKS، الگوریتم نامتقارن، issuer/audience/exp/iat، role allowlist و Scope مجزا؛ API/OIDC integration | IdP عملیاتی، MFA، Login/Account lifecycle، issuance/refresh/revocation، سازمان‌دهی Roleها |
| Device-key management endpoint | Implemented / CI + operator coordinator | `POST /api/v1/admin/device-keys/reload` فقط همان پردازه را Reload می‌کند؛ `iot-integrity-reload-device-keys` فهرست صریح URLهای مستقیم را ترتیبی فراخوانی می‌کند؛ 302 Redirect رد می‌شود | Service Discovery، watcher، rollback و ابطال توزیع‌شده، KMS/Vault/HSM و استقرار Workerهای واقعی |
| MQTT Bridge client mTLS | Implemented / CI | CA، Client Certificate/Key، بررسی گواهی Broker، MQTT 5، User Properties و HMAC forwarding؛ Job آزمایش Broker موقت و ACL | PKI/Broker Production، mTLS اجباری Publisherهای دستگاه، ACL واقعی، certificate rotation/revocation و HIL |
| Prometheus Exporter Bearer | Implemented / CI | Loopback token-optional؛ non-loopback token-required با حداقل ۳۲ نویسه؛ Constant-Time روی `/metrics` و `/healthz`; `tests/test_prometheus_exporter.py` | TLS reverse proxy یا private network، Token rotation/secret-store operational ownership، alert routing |
| Infrastructure credentials | Deployment-owned | `IOT_POSTGRES_URL`, `IOT_REDIS_URL` و تنظیمات Secret محیطی | Secret manager و Rotation عملیاتی، شبکه امن، least privilege و آزمون failover |

### اسناد مرجع و شواهد

- معماری انگلیسی: `docs/AUTHENTICATION_ARCHITECTURE.md`.
- Inventory یکپارچه تمام Credentialها: `docs/AUTHENTICATION_CREDENTIALS_MATRIX.md`.
- Walkthrough فارسی: `docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md`.
- راهنمای امنیت فارسی: `docs/SECURITY_AUTHENTICATION_FA.md`.
- راهنمای OIDC/RBAC: `docs/OIDC_RBAC_FA.md`.
- راهنمای MQTT Bridge و Prometheus Exporter: `docs/MQTT_BRIDGE_FA.md` و `docs/DISTRIBUTED_ONLINE_WORKER_FA.md`.
- نمودار توالی جامع: `docs/diagrams/authentication_flow.mmd`.
- ممیزی نهایی امنیت: `docs/FINAL_SECURITY_AUTHENTICATION_AUDIT_V1.6.md`.

### آخرین شواهد اجرای کد

کد و تست کلاینت Reload چند Worker روی SHA `224de7deb294e6e3a47254c490ad708a0d4e2bd47d744dc86d7c91af648c0830` با Python CI `51273073116` آزموده شدند: ۷/۷ Job موفق؛ Python 3.11 و 3.12 هرکدام 678 passed و 18 skipped؛ API/OIDC 62، PostgreSQL 27، Redis 12، MQTT 23 و TimescaleDB 15 تست موفق؛ Ruff موفق. تست HTTP واقعی، رد Redirect را تأیید کرد. Clean OS `51273312687` روی Workflow commit `21f902e` چهار Runner را پذیرفت و نصب/اجرای `iot-integrity-reload-device-keys --help` در هر چهار محیط موفق شد؛ Gitleaks `51273312683` نیز موفق بود. Commitهای بعدی صرفاً مستنداتی‌اند و SHA کد آزموده‌شده تغییر نکرده است.

**نتیجه ممیزی این دامنه:** پیاده‌سازی نرم‌افزاری Device HMAC، OIDC/RBAC، MQTT Bridge mTLS، Prometheus Bearer و CLI اپراتوری برای Reload ترتیبی فهرست صریح Workerها همراه با تست و پذیرش cross-platform مستند و قابل ردیابی‌اند. Service Discovery، watcher، rollback/ابطال توزیع‌شده، KMS/Vault/HSM، Production/PKI/IdP/SIEM/HA و HIL همچنان باز هستند.

## تکمیل گزارش‌سازی بازتولیدپذیر Benchmark و Robustness — ۲۲ دسامبر ۲۰۲۶

| مسیر | خروجی‌های جدید | کنترل یکپارچگی |
|---|---|---|
| Synthetic multi-seed benchmark | `benchmark_report.md`, `benchmark_manifest.json` در کنار Run/Aggregate/Pairwise CSV و Summary JSON | ثبت SHA-256 و byte size برای Run CSV، Aggregate CSV، Pairwise CSV، Summary JSON و Markdown report؛ شامل hash دیتاست‌ها و Detector configuration |
| Robustness benchmark | `robustness_report.md`, `robustness_manifest.json` در کنار Run/Aggregate CSV و Summary JSON | ثبت SHA-256 و byte size برای Run/Aggregate CSV، Summary JSON و Markdown report؛ شامل hash دیتاست‌ها و Perturbation fingerprintها |
| CI workflow | `.github/workflows/synthetic-benchmark.yml` | کنترل وجود Report/Manifest، برابری سیاست Ground Truth، hashهای ورودی و محاسبه مجدد SHA-256/byte size تمام Artifactها |

تست‌های `tests/test_synthetic_benchmark.py` و `tests/test_robustness_benchmark.py` علاوه بر خروجی‌های قبلی، Report/Manifest و صحت byte-level hashها را بررسی می‌کنند. این قابلیت فقط بازتولیدپذیری و زنجیره نگهداری Artifact را تقویت می‌کند؛ داده و نتایج هنوز مصنوعی‌اند و اثبات عملکرد میدانی نیستند. شواهد نهایی CI مربوط به SHA کد و Workflow پس از تکمیل اجرای فعلی ثبت می‌شود.

## تکمیل گزارش و Manifest مسیر Cross-Domain — ۲۲ دسامبر ۲۰۲۶

فرمان‌های `iot-integrity cross-domain-evaluate` و `iot-integrity piade-evaluate` اکنون یک بسته سه‌فایلی تولید می‌کنند: JSON report، Markdown report و Manifest. Manifest شامل Hash و اندازه بایت ورودی‌ها و هر دو Report است؛ برای PIADE، raw CSV و Hash داده‌های مشتق‌شده نیز در گزارش حفظ می‌شوند. تست‌های CLI با Fixture مصنوعی Hashها را از روی بایت‌های واقعی Verify می‌کنند. این فاز تنها پذیرش نرم‌افزاری بسته گزارش است؛ داده خام PIADE دریافت و اجرای تجربی Cross-Device هنوز انجام نشده و ردیف Cross-Domain همچنان Partial باقی می‌ماند.

## تکمیل Manifest برای Dataset مصنوعی تولیدشده — ۲۲ دسامبر ۲۰۲۶

تابع `write_dataset()` بدون تغییر قرارداد دو مقدار بازگشتی خود، اکنون علاوه بر CSV و Metadata یک `*.manifest.json` ایجاد می‌کند. Manifest پارامترهای Seed/Level/تعداد نمونه/نسخه Generator و SHA-256/byte size فایل CSV و JSON Metadata را ثبت می‌کند. تست مستقل `tests/test_dataset_writer_manifest.py` تطابق Hashها، اندازه فایل، سازگاری Metadata و تکرارپذیری برای Seed/Level یکسان را بررسی می‌کند.

این Manifest یک کنترل یکپارچگی فایل است؛ امضای دیجیتال یا اثبات منشأ مستقل نیست. تأیید License، Schema/Units/Labels و داده‌های خارجی/میدانی همچنان نیازمند بررسی انسانی است.

## تکمیل گزارش Point-Level فرمان evaluate — ۲۲ دسامبر ۲۰۲۶

فرمان `iot-integrity evaluate` اکنون علاوه بر JSON report، یک Markdown report و Manifest مستقل تولید می‌کند. Manifest، مسیر/اندازه/SHA-256 فایل CSV ورودی و هر دو گزارش خروجی را ثبت می‌کند. تست `tests/test_point_evaluation_cli.py` اجرای موفق، وجود سه خروجی، تطبیق Hash/size و رد CSV فاقد ستون `label` را بررسی می‌کند.

این فرمان همچنان فقط Point-Level Robust Z-score baseline است؛ Event metrics، provenance، units، semantics و مجوز Dataset از روی CSV استنتاج نمی‌شوند. راهنما: `docs/POINT_EVALUATION_REPORT_BUNDLE_FA.md`.

## تکمیل Manifest مسیرهای تولید CSV از CLI — ۲۲ دسامبر ۲۰۲۶

- `iot-integrity generate`: CSV + Metadata + Manifest؛ ثبت seed/attack/sensor/window/intensity، Dataset ID مبتنی بر SHA-256، label distribution و attack records؛ Event ID قطعی `evt-{attack}-seed{seed}`؛ الزام `--sensor-id` هنگام حمله؛ تست deterministic-output.
- `iot-integrity dataset`: JSON پاسخ اکنون هر سه مسیر CSV، Metadata و Manifest را برمی‌گرداند؛ تست CLI مسیر Manifest و Seed/Level را Verify می‌کند.
- CI روی SHA `de8c5c21f060b125d604daab8e804e8a3276d13c8c168882bf3b1977f2443c85`: Python CI 7/7، Unit 575 passed/18 skipped در هر Python، API 62، PostgreSQL 26، Redis 12، MQTT 23، TimescaleDB 15؛ Clean OS 4/4؛ Gitleaks موفق.

## الحاقیه مدیریت مخزن و انتشار نسخه ۱٫۶ — ۲۳ دسامبر ۲۰۲۶

- Python CI #51365700148 روی SHA `63e461f3c4cd666ab379864688718ac8be19b51d517d15f3cf6b1f861e1af9a9`: ۷/۷ Job موفق؛ Clean OS #51365699973: ۴/۴ Runner موفق؛ Gitleaks #51365700051: موفق.
- آخرین HEAD گزارش‌شده `e868980afbc5b27ae0ed3a29cc153df6c2fe00fd15d14db800ca71d7620c8416` شامل Workflow انتشار دستی و راهنمای اجرای آن است؛ نتایج CI روی همین HEAD هنگام ثبت گزارش هنوز در حال اجرا هستند.
- Release Package v1.6 شامل ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX و سه ZIP است؛ QA و Checksumها در Manifest فایل‌های انتشار موجودند.
- GH-09 همچنان **BLOCKED** است تا مدیر مخزن اسکریپت Branch Protection را اجرا کند و API وضعیت `protected=true` و Required Checkهای مورد انتظار را تأیید کند.
- REL-01 همچنان **BLOCKED** تا اجرای Workflow دستی، ایجاد Tag/Release رسمی v1.6 و تأیید Assetها.
- داده واقعی دارای مجوز، Ground Truth مستقل، Cross-Plant/HIL/Gateway، GPU/CUDA واقعی، مجوز دارایی‌های ثالث و سرویس‌های Production همچنان نیازمند شواهد و تصمیم بیرونی‌اند.

