<div dir="rtl" align="right">

# مجموعه جامع یکپارچگی داده حسگرهای اینترنت اشیا

**Intelligent IoT Sensor Data Integrity, Tampering Detection & Mentor Training Platform**

تهیه‌کننده و مدرس: **حمید یارعلی**

این مخزن یک بسته آموزشی، پژوهشی و نرم‌افزاری برای طراحی، شبیه‌سازی و ارزیابی روش‌های کشف دستکاری و جعل داده‌های حسگرهای IoT است. تمرکز پروژه بر **اصالت، صحت، یکپارچگی و اعتمادپذیری داده حسگر** است؛ نه تشخیص نفوذ شبکه به‌صورت عمومی.

> **وضعیت توسعه و شواهد کد — آخرین پذیرش احراز هویت و ابزار Reload چند Worker:** کد/تست در Commit `224de7deb294e6e3a47254c490ad708a0d4e2bd47d744dc86d7c91af648c0830` در Python CI شماره `51273073116` با ۷/۷ Job موفق شد. Python 3.11 و 3.12 هرکدام ۶۷۸ passed و ۱۸ skipped؛ API/OIDC برابر ۶۲، PostgreSQL برابر ۲۷، Redis برابر ۱۲، MQTT Bridge برابر ۲۳ و TimescaleDB برابر ۱۵ تست موفق داشتند. Redirect در کلاینت Reload دنبال نمی‌شود و تست HTTP واقعی آن در همین CI اجرا شد. Ruff موفق بود. پذیرش تمیز Commit `21f902ecd2fd65f93e30972cbde4da183d8c913ea7950c18815fb09dd180715a` در Workflow شماره `51273312687` هر چهار Runner Windows/Ubuntu × Python 3.11/3.12 را پذیرفت؛ نصب و اجرای `iot-integrity-reload-device-keys --help` نیز در هر چهار محیط موفق شد. Gitleaks شماره `51273312683` روی همان SHA Workflow موفق بود. ۱۸ Skip در Unit suite عمومی ناشی از Extraهای اختیاری نصب‌نشده در همان Job است؛ مسیرهای API/OIDC و سرویس‌های وابسته در Jobهای مستقل اجرا شده‌اند.
>
> Ruleهای Prometheus در یک فایل مرجع نگهداری می‌شوند؛ Workflow #51261007844 با Prometheus 3.17.0 هم promtool check rules --lint=all --lint-fatal و هم پنج سناریوی promtool test rules را موفق اجرا کرد. Template امن Alertmanager فقط ده Alert مشخص Trust را به Webhook می‌فرستد، سایر Alertها را discard می‌کند و URL را از Secret File با TLS validation می‌خواند؛ Workflow #51261294528 با Alertmanager 0.35.1 و amtool check-config --enable-feature=utf8-strict-mode موفق شد. تست‌ها از URL غیرقابل‌مسیریابی .invalid استفاده کردند و هیچ Notification واقعی ارسال نشد. Gitleaks #51262358018 روی SHA مستنداتی ea8612f9 موفق بود.
>
> Secret واقعی، Receiver/CA، SLO، Alertmanager HA، تحویل end-to-end، OTel/SIEM و Retention/DR به محیط مقصد وابسته‌اند. Trust Calibration دارای چهار Split گروه‌محور، Policy immutable نسخه‌دار با دو Fingerprint، Online Prediction بدون Label، Drift Monitor مستقل، Snapshot SQLite/PostgreSQL، Migration 0007_trust_cal_drift، تاریخچهٔ Streamlit و CLI iot-integrity-trust-monitor است. دادهٔ واقعی مجاز، Ground Truth مستقل، Cross-Device/Cross-Time/Plant Holdout، Confidence Interval و اعتبارسنجی HIL/Production هنوز انجام نشده‌اند؛ Alert به‌تنهایی اثبات حمله نیست.

## گزارش فنی و وضعیت پذیرش

- [گزارش فنی و پژوهشی نسخه ۱٫۶](docs/FINAL_PROJECT_REPORT_FA_V1.6.md)
- [گزارش تضمین کیفیت و شواهد CI](QUALITY_ASSURANCE_REPORT.md)
- [ماتریس پوشش ۱۷۱ الزام](docs/MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md)
- [معیارهای پذیرش تحویل نسخه ۱٫۶](docs/FINAL_DELIVERY_ACCEPTANCE_V1.6.md)
- [راهنمای ارزیابی Cross-Domain](docs/CROSS_DOMAIN_EVALUATION_FA.md) — CLI با JSON/Markdown report و Manifest ورودی/خروجی؛ PIADE واقعی هنوز نیازمند دریافت فایل رسمی و بررسی مجوز است

## شروع سریع

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest -q
```

تولید دیتاست مصنوعی با پنج نوع حسگر و شش خانواده حمله:

```bash
iot-integrity dataset --samples-per-sensor 1000 --seed 42 --level 1
```

تولید داده سالم یا یک حمله منفرد:

```bash
iot-integrity generate --samples 1000 --seed 42 --attack none
iot-integrity generate --samples 1000 --seed 42 \
  --attack false_data_injection --sensor-id temperature-01 \
  --start 300 --duration 60 --intensity 5
```

فرمان `generate` نیز سه فایل می‌سازد: CSV، Metadata و Manifest حاوی SHA-256/اندازه بایت؛ حمله بدون `--sensor-id` رد می‌شود و Event ID برای Seed ثابت قطعی است. راهنمای تولید و Verify در [بسته خروجی فرمان generate](docs/GENERATED_STREAM_BUNDLE_FA.md) آمده است.

ارزیابی Baseline آماری:

```bash
iot-integrity evaluate data/generated/sensor_data.csv \
  --sensor-id temperature-01 --threshold 3.5 \
  --output reports/temperature-01-point-report.json
```

این فرمان سه خروجی کنار هم می‌سازد: JSON report، Markdown report و Manifest شامل SHA-256/اندازه بایت CSV ورودی و هر دو گزارش. جزئیات و روش Verify مستقل در [راهنمای گزارش Point-Level](docs/POINT_EVALUATION_REPORT_BUNDLE_FA.md) آمده است. این ارزیابی Point-Level است و معیارهای Event-Level را محاسبه نمی‌کند.

## نقشه مفهومی پروژه

```mermaid
flowchart RL
 A["حسگرها و داده خام"] --> B["دریافت و اعتبارسنجی"]
 B --> C["پیش‌پردازش و استخراج ویژگی"]
 C --> D["تشخیص آماری و یادگیری ماشین"]
 D --> E["طبقه‌بندی نوع حمله"]
 E --> F["تحلیل رخداد و حسگر متأثر"]
 F --> G["پایگاه داده و هشدار"]
 G --> H["ارزیابی و گزارش"]
```

## شش خانواده دستکاری

| حمله | مفهوم | جزوه مستقل |
|---|---|---|
| False Data Injection | تزریق مقدار جعلی، ثابت یا مقیاس‌شده | [۱۰-A](docs/attacks/10A_false_data_injection_fa.md) |
| Replay Attack | بازفرستادن نمونه معتبر قدیمی | [۱۰-B](docs/attacks/10B_replay_attack_fa.md) |
| Sensor Freezing / Stuck-at | ثابت‌ماندن غیرعادی خروجی حسگر | [۱۰-C](docs/attacks/10C_sensor_freezing_fa.md) |
| Gradual Drift | انحراف تدریجی از رفتار مورد انتظار | [۱۰-D](docs/attacks/10D_gradual_drift_fa.md) |
| Spike Injection | جهش کوتاه یا پایدار غیرعادی | [۱۰-E](docs/attacks/10E_spike_injection_fa.md) |
| Cross-Sensor Inconsistency | ناسازگاری میان حسگرهای مرتبط | [۱۰-F](docs/attacks/10F_cross_sensor_inconsistency_fa.md) |

تمام شبیه‌سازی‌ها فقط روی داده مصنوعی و محیط آفلاین انجام می‌شوند.

## معماری و مستندات

- [راهنمای نصب کامل و پیکربندی](INSTALLATION_AND_SETUP_FA.md)
- [دفترچه اجرای آزمایشگاه (۱۴ آزمایش)](FULL_LAB_WORKBOOK_FA.md)
- [پروژه مرجع سرتاسری](docs/REFERENCE_PROJECT_GUIDE_FA.md) — اجرای CLI با گزارش JSON/Markdown و Manifest هش‌محور برای بررسی سلامت Artifactها
- [واژه‌نامه تخصصی دوزبانه](docs/technical_glossary_fa_en.md)
- [بانک پرسش‌های منتور](docs/MENTOR_QUESTION_BANK_FA.md)
- [نقشه ارتباط مفاهیم نسخه ۱٫۶](docs/CONCEPT_RELATIONSHIP_MAP_V1.6.md)
- [ماتریس پوشش ۱۷۱ الزام](docs/MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md)
- [معیار پذیرش نهایی](docs/FINAL_DELIVERY_ACCEPTANCE_V1.6.md)
- [گزارش تضمین کیفیت](QUALITY_ASSURANCE_REPORT.md)
- [تصمیم مجوز](LICENSE_DECISION.md)
- [کاتالوگ ۱۰ پروژه کوچک](docs/releases/v1.6/files/templates/10_small_projects_catalog_FA_v1.6.md)
- [اطلاعات استناد نرم‌افزار](CITATION.cff)
- [بسته ده پروژه کوچک اجرایی و آزمون‌ها](examples/small_projects/README_FA.md)

- [ماتریس رسمی الزامات استخراج‌شده از پروپوزال](docs/competition_requirements_analysis.md)
- [برنامه آموزشی ۱۹ ماژولی](docs/curriculum_fa.md)
- [راهنمای معماری سامانه](docs/architecture_fa.md)
- [احراز هویت، اعتبارنامه‌ها و توکن‌ها](docs/SECURITY_AUTHENTICATION_FA.md)
- [راهنمای کدبه‌کد احراز هویت و گردش درخواست](docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md)
- [موجودی جامع Credentialها، Tokenها و مرزهای اعتماد](docs/AUTHENTICATION_CREDENTIALS_MATRIX.md)
- [English: Authentication Architecture and Request Lifecycle](docs/AUTHENTICATION_ARCHITECTURE.md)
- [نمودار توالی جامع احراز هویت](docs/diagrams/authentication_flow.mmd)
- [Runbook چرخش و ابطال کلید دستگاه](docs/DEVICE_KEY_ROTATION_RUNBOOK_FA.md)
- [واژه‌نامه و فرهنگ داده](docs/data_dictionary_fa.md)
- [پروفایل دیتاست‌ها و کنترل Hash/Manifest](docs/datasets/dataset_profiles_fa.md)
- [راهنمای SQLite/PostgreSQL](docs/database_schema_fa.md)
- [راهنمای PostgreSQL Least Privilege و جداسازی Roleها](docs/POSTGRESQL_LEAST_PRIVILEGE_FA.md)
- [راهنمای TimescaleDB Hypertable](docs/TIMESCALEDB_HYPERTABLE_FA.md)
- [راهنمای آزمون استحکام Detectorها](docs/ROBUSTNESS_TESTING_FA.md)
- [راهنمای تخمین عدم‌قطعیت و Abstention](docs/UNCERTAINTY_ESTIMATION_FA.md)
- [راهنمای Online Detection چندحسگری](docs/ONLINE_DETECTION_FA.md)
- [راهنمای پردازشگر Redis Streams و Worker مشترک](docs/DISTRIBUTED_ONLINE_WORKER_FA.md)
- [پایش عملیاتی Outbox، Redis Pending و DLQ](docs/DISTRIBUTED_ONLINE_WORKER_FA.md#۹-پایش-عملیاتی-صف-و-outbox)
- [Prometheus Exporter برای پایش برخط](docs/DISTRIBUTED_ONLINE_WORKER_FA.md#۱۰-اتصال-به-prometheus)
- [ارزیابی VEX آسیب‌پذیری Pillow](docs/security/VEX_ASSESSMENT_FA.md)
- [راهنمای Ensemble/Hybrid کالیبره‌شده](docs/ENSEMBLE_HYBRID_FA.md)
- [راهنمای تشخیص مبتنی بر قیود فیزیکی و گراف حسگرها](docs/PHYSICS_INFORMED_DETECTION_FA.md)
- [راهنمای تحلیل آماری، Bootstrap CI و مقایسه زوجی](docs/STATISTICAL_ANALYSIS_FA.md)
- [پروتکل طراحی و ارزیابی آزمایش](docs/evaluation_protocol_fa.md)
- [راهنمای گزارش Point-Level و Manifest فرمان evaluate](docs/POINT_EVALUATION_REPORT_BUNDLE_FA.md)
- [پروفایل دیتاست‌های عمومی](docs/datasets/dataset_profiles_fa.md)
- [رجیستری Immutable دیتاست](docs/datasets/dataset_profiles_fa.md#۶-ثبت-نسخه-immutable-و-کنترل-یکپارچگی): ثبت نسخه با SHA-256، Metadata منشأ/License، فرمان‌های register/list/show/verify و تولید Dataset Card پیش‌نویس با چک‌لیست بازبینی انسانی.

- پس از ثبت Dataset، `iot-integrity-datasets profile` گزارش ساختاری CSV را با Hash، Schema، Missing/Malformed/Duplicate و Threshold تولید می‌کند. نرخ خطای عددی/Timestamp بر اساس بدترین ستون محاسبه می‌شود، سلول خالی با Token سفارشی هم Missing می‌ماند و CSV بدون ردیف داده هرگز Pass نمی‌شود. با `--max-rows` سقف پردازش مشخص کنید؛ `--check-duplicates` بدون این سقف مجاز نیست.
- برای ضمیمه کردن گزارش به Dataset Card از `iot-integrity-datasets card --quality-report ./quality/report.json` استفاده کنید. CLI تطبیق Dataset ID، Version و SHA-256 رجیستری/فایل را الزامی می‌کند و SHA گزارش را در کارت ثبت می‌کند. این Hash امضای دیجیتال یا تأیید License نیست؛ کارت Draft باقی می‌ماند و بازبینی انسانی لازم است.
- دانلودر PIADE فقط HTTPS روی `zenodo.org`/زیردامنه‌ها را می‌پذیرد، Redirect به Host خارج از Allowlist را رد می‌کند، و فایل را فقط پس از تطبیق MD5 رسمی منتشر می‌کند؛ CI دانلود واقعی را شبیه‌سازی می‌کند و جای ارزیابی تجربی روی فایل خام را نمی‌گیرد.
- [چک‌لیست منتور و داوری](docs/mentor_delivery_checklist_fa.md)
- [شروع سریع](QUICKSTART_FA.md)
- [نقشه پیشرفت و اقلام باقی‌مانده](PROGRESS.md)
- [گزارش کنترل کیفیت راست‌چین نسخه ۱٫۰](docs/RTL_QA_REPORT_FA.md)
- [فهرست خروجی‌های نسخه ۱٫۰](docs/deliverables/DELIVERABLES_V1.0_FA.md)

## احراز هویت و مدیریت کلید

این مخزن چهار مرز نرم‌افزاری احراز هویت را از یکدیگر جدا می‌کند: HMAC دستگاه برای HTTP ingestion، OIDC/JWT برای کاربر انسانی، mTLS برای اتصال MQTT Bridge به Broker، و Bearer مستقل برای Prometheus Exporter در Bind غیرمحلی. mTLS سمت Bridge به معنی فعال‌بودن خودکار mTLS/ACL برای تمام Publisherهای دستگاه نیست؛ این سیاست‌ها باید در Broker عملیاتی اعمال شوند. جدول کامل Credentialها، منبع، مصرف‌کننده، کنترل و مسئولیت چرخش در [ماتریس جامع احراز هویت](docs/AUTHENTICATION_CREDENTIALS_MATRIX.md) ثبت شده است.

در مسیر داده دستگاه، الگوی امضای درخواست **HMAC-SHA256** با شناسه دستگاه/کلید، Timestamp، Nonce و SHA-256 بدنه پیاده‌سازی شده است. API اختیاری HTTP در مسیر `POST /api/v1/measurements` امضای بایت‌های خام را پیش از JSON parsing بررسی می‌کند، Nonce را Claim می‌کند، شناسه دستگاه را از Header می‌گیرد و سپس رکوردها را Validate و ذخیره می‌کند. برای چند Worker، Redis مبتنی بر `SET NX EX` برای Replay و Lua اتمیک پنجره لغزان برای Rate Limit استفاده می‌شود؛ سهمیه پیش‌فرض ۱۲۰ درخواست در ۶۰ ثانیه برای هر Device است و پس از HMAC معتبر اعمال می‌شود. `MemoryReplayGuard` و `MemorySlidingWindowRateLimiter` فقط برای توسعه محلی هستند.

این امضا یک **Bearer Token** یا JWT نیست. API، توکن کاربر صادر نمی‌کند و Password Login، Password Reset یا Refresh Token ندارد؛ اما اعتبارسنجی Access Token مبتنی بر OIDC/JWT از Identity Provider خارجی برای `GET /api/v1/admin/models` و `POST /api/v1/admin/device-keys/reload` پیاده‌سازی شده است. نقش‌های مجاز مشاهده رجیستری به‌صورت پیش‌فرض administrator، mentor و researcher هستند و Scope برابر `models:read` نیز اجباری است. مدیریت کلید فقط با Role پیش‌فرض `administrator` (قابل تنظیم با `IOT_OIDC_KEY_ROTATION_ROLES`) و Scope اختصاصی `device-keys:rotate` مجاز است. این Endpoint پیش از Reload رویداد intent ثبت می‌کند و فقط Key Store همان پردازه را تازه می‌کند. برای چند پردازه، فرمان `iot-integrity-reload-device-keys` فهرست صریح URLهای مستقیم Workerها را از `IOT_DEVICE_KEY_RELOAD_WORKER_URLS_JSON` می‌گیرد، درخواست‌ها را ترتیبی اجرا می‌کند و پاسخ `scope=this_api_process` هر پردازه را جداگانه بررسی می‌کند؛ URL مربوط به Load Balancer برای تأیید همه Workerها کافی نیست. با `--dry-run` می‌توان مقصدها را بدون ارسال درخواست اعتبارسنجی کرد. این ابزار Service Discovery یا کنترل‌کننده مرکزی عضویت ناوگان نیست و در صورت شکست جزئی، Workerهایی که قبلاً Reload شده‌اند rollback خودکار نمی‌شوند. تصمیم‌های authorization، credential management و رخدادهای رد/خطای ingestion در `system_logs` ثبت می‌شوند؛ Device ID تنها پس از HMAC معتبر به Audit افزوده می‌شود و Batch موفق به‌صورت اتمیک همراه Audit ذخیره می‌شود. در محیط Production، Redis و PostgreSQL الزامی‌اند و برنامه به حافظه/SQLite fallback نمی‌کند. برای کلیدهای فایل‌محور، `DeviceKeyStore.reload_from_environment()` چرخش/ابطال کنترل‌شده را با اعتبارسنجی کامل و تعویض اتمیک فراهم می‌کند؛ فرمان `iot-integrity-reload-device-keys` نیز URLهای مستقیم و صریح چند Worker را به‌ترتیب فراخوانی می‌کند و پاسخ هر پردازه را تأیید می‌کند. این CLI Service Discovery، کنترل‌کننده مرکزی، rollback توزیع‌شده یا KMS/Vault/HSM نیست؛ فهرست Workerها و عملیات استقرار همچنان مسئولیت orchestrator است. TLS termination، KMS/Vault/HSM و سخت‌سازی عملیاتی همچنان به استقرار جداگانه نیاز دارند. همچنین HMAC معتبر، درستی فیزیکی اندازه‌گیری حسگر را اثبات نمی‌کند. راهنماها: [HMAC دستگاه](docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md)، [API دریافت احرازشده](docs/AUTHENTICATED_INGESTION_API_FA.md)، [پل MQTT 5 امن](docs/MQTT_BRIDGE_FA.md)، [راهنمای Rate Limit دستگاه](docs/AUTHENTICATED_INGESTION_API_FA.md) و [OIDC/RBAC انسانی](docs/OIDC_RBAC_FA.md). شرح جامع انگلیسی اجزا، جریان درخواست، نحوه مدیریت Credential/Token و مرزهای عملیاتی در [Authentication Architecture](docs/AUTHENTICATION_ARCHITECTURE.md) موجود است.

## پایش پردازش برخط

برای مشاهده وضعیت Outbox و Redis Streams از فرمان `iot-integrity-online-status` استفاده کنید. این فرمان Snapshot خواندنی و JSON از backlog، Consumer Group و Dead-Letter تولید می‌کند و با گزینه‌های `--max-outbox-pending`، `--max-outbox-leased`، `--max-outbox-oldest-age-seconds`، `--max-outbox-expired-leases`، `--max-redis-pending` و `--max-dead-letter` می‌تواند آستانه‌های عملیاتی را کنترل کند. سن قدیمی‌ترین Outbox معطل و تعداد Leaseهای منقضی نیز در Snapshot گزارش می‌شوند. در صورت عبور از حد یا نبود Consumer Group، کد خروج ۲ برمی‌گرداند تا در Cron/Monitoring قابل استفاده باشد. آستانه‌ها باید متناسب با SLO و ظرفیت استقرار تعیین شوند. جزئیات در [راهنمای Worker توزیع‌شده](docs/DISTRIBUTED_ONLINE_WORKER_FA.md) آمده است.

## اصول داده و ارزیابی

- زمان‌ها در UTC و با منطقه زمانی صریح ذخیره می‌شوند.
- برچسب نمونه (Point-Level) از رخداد (Event-Level) جداست.
- نسخه سالم داده در آزمایش حفظ می‌شود؛ دستکاری روی کپی انجام می‌شود.
- ستون‌های Ground Truth مانند `original_value` نباید Feature مدل باشند.
- Split باید زمانی/دستگاهی/سناریویی/رخدادی باشد تا نشت داده رخ ندهد.
- هیچ نتیجه نمونه یا فرضی به‌عنوان نتیجه آزمایش واقعی گزارش نمی‌شود.

## دیتاست‌ها

SWaT، WADI، BATADAL، HAI، TON_IoT، Edge-IIoTset و Tennessee Eastman بررسی اولیه شده‌اند. دیتاست‌های امنیت شبکه به‌جای شواهد جعل مقدار حسگر استفاده نمی‌شوند؛ جزئیات تناسب و محدودیت هرکدام در [راهنمای دیتاست](docs/datasets/dataset_profiles_fa.md) آمده است.

## معیارهای رسمی ارزیابی

بارم‌بندی درج‌شده در دستور مادر شامل ۱۰۰ امتیاز پایه و ۴۰ امتیاز تشویقی است. جزئیات و وضعیت تطبیق با فایل Word پروپوزال در سند تحلیل الزامات ثبت شده است. پیش از نهایی‌سازی رسمی، باید متن Word خط‌به‌خط بازبینی شود.

## مشارکت و گزارش خطا

برای پیشنهاد، خطا یا ابهام در دیتاست، الگوریتم، آموزش و آزمایش، یک Issue با شرح بازتولیدپذیر ایجاد کنید. قبل از انتشار هر تغییر، تست‌ها را اجرا کنید. فایل‌های حجیم یا داده‌های عمومی دارای مجوز نامشخص را در مخزن قرار ندهید.

</div>


## خروجی‌های آموزشی نسخه ۱٫۰

- [فهرست و موجودی فایل‌های PDF/Word/PowerPoint](docs/deliverables/DELIVERABLES_V1.0_FA.md)
- [گزارش QA راست‌چین](docs/RTL_QA_REPORT_FA.md)
- [گزارش پیشرفت و وضعیت انتشار](PROGRESS.md)

بسته نسخه ۱٫۰ شامل ۲۸ PDF، ۲۶ DOCX و ۲ PPTX است. تولید و بررسی محلی انجام شده، اما فایل‌های باینری تا زمان ثبت واقعی در شاخه `main` به‌عنوان فایل‌های GitHub معرفی نمی‌شوند؛ وضعیت آن‌ها در `PROGRESS.md` پیگیری می‌شود.


## بسته حرفه‌ای خروجی نسخه ۱٫۲

- [فهرست رسمی بسته تحویل نسخه ۱٫۲](docs/deliverables/DELIVERABLES_V1.2_FA.md)
- [متن کامل سخنرانی ۱۶ اسلایدی منتور](docs/deliverables/SPEAKER_SCRIPT_FA_v1.2.md)
- [گزارش QA نسخه ۱٫۲](docs/deliverables/RTL_QA_REPORT_FA_v1.2.md)
- [Manifest فایل‌ها و کنترل‌های RTL](docs/deliverables/ARTIFACT_MANIFEST_FA_v1.2.json)

بسته تحویل محلی شامل ۲۹ PDF، ۲۷ DOCX، دو PPTX، چهار پیش‌نمایش و سه فایل Markdown (در مجموع ۶۵ عضو) است. فایل‌های اصلی این نسخه شامل کتابچه ۱۵ صفحه‌ای، ارائه ۱۶ اسلایدی، متن سخنرانی ۷ صفحه‌ای و ارائه ۲۰ اسلایدی ۱۹ ماژول است.

**وضعیت انتشار نسخه ۱٫۳:** باینری‌های PDF/DOCX/PPTX نسخه ۱٫۳ در مسیر docs/releases/v1.3/files/ به‌صورت مستقل در شاخه main commit شده‌اند. وضعیت نسخه ۱٫۴ در بخش زیر و PROGRESS.md ثبت می‌شود.

---

## انتشار نسخه ۱٫۴ — بازطراحی و توسعهٔ جامع

نسخه ۱٫۴ بر پایهٔ پرامپت مادر اولیه (۱۷۱ الزام در ۴۳ فصل) آماده شده است. ارائهٔ اصلی از عنوان «راهنمای منتور» پاک‌سازی شده و به ارائهٔ معرفی فنی مسابقه تغییر کرده است. طراحی بصری با جلد صنعتی جدید، معماری مرجع، نمودار شش خانوادهٔ حمله، ارزیابی نقطه‌ای/رخدادی و نمودار تقسیم داده توسعه یافته است.

**محتوای باینری نسخهٔ ۱٫۴ پس از اجرای موفق Workflow در مسیر docs/releases/v1.4/files/ قرار می‌گیرد:** ۵۹ PDF، ۳۸ DOCX و ۲۱ PPTX؛ شامل کتابچه، کتاب جامع ۱۹ فصل، راهنمای آزمایشگاه، کدنویسی، دیتاست، پایگاه داده، ارزیابی، گزارش و ارائهٔ مسابقه، ۱۹ جزوه و ۱۹ ارائهٔ مستقل ماژول، و شش راهنمای حمله.

### مستندات مهندسی و کنترل پوشش
- ماتریس پوشش ۱۷۱ الزام (نسخه ممیزی ۱٫۶): [docs/MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md](docs/MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md)
- ممیزی اختصاصی احراز هویت و اعتبارنامه‌ها: [docs/FINAL_SECURITY_AUTHENTICATION_AUDIT_V1.6.md](docs/FINAL_SECURITY_AUTHENTICATION_AUDIT_V1.6.md)
- بازبینی کیفیت آموزشی: docs/FINAL_EDUCATIONAL_QUALITY_REVIEW_V1.4.md
- ممیزی مهندسی نرم‌افزار: docs/FINAL_SOFTWARE_ENGINEERING_AUDIT_V1.4.md
- ممیزی AI و دیتاست: docs/FINAL_AI_DATASET_RESEARCH_AUDIT_V1.4.md
- ممیزی پایگاه داده: docs/FINAL_DATABASE_ENGINEERING_AUDIT_V1.4.md
- ممیزی مخزن: docs/FINAL_GITHUB_REPOSITORY_AUDIT_V1.4.md
- راهنمای پژوهش و انتخاب دیتاست: docs/research/RESEARCH_AND_DATASET_GUIDE_FA_v1.4.md
- واژه‌نامه تخصصی دوزبانه: docs/GLOSSARY_FA_EN_V1.4.md
- نقشه ارتباط مفاهیم: docs/CONCEPT_RELATIONSHIP_MAP_V1.4.md
- کاتالوگ ده پروژه عملی: docs/SMALL_PROJECTS_CATALOG_FA_v1.4.md
- آزمون پذیرش کاربر جدید: docs/NEW_USER_ACCEPTANCE_TEST_V1.4.md
- برنامه اجرایی نسخهٔ نهایی: docs/PROJECT_PLAN_V1.4.md

### وضعیت علمی و فنی
شبیه‌ساز پنج نوع حسگر مصنوعی و شش خانواده دستکاری را پوشش می‌دهد. SQLite و PostgreSQL 16 در CI آزمایش می‌شوند؛ Alembic Baseline و Revision افزایشی `0002_audit_event_time_idx` نیز Upgrade/Downgrade/Re-upgrade آزموده شده‌اند. Revisionهای دامنه‌ای بعدی، فعال‌سازی اختیاری TimescaleDB Hypertable با Image 2.32.1/PG16.16 در CI آزموده شده است؛ اجرای DBA روی Production، Compression/Retention/Continuous Aggregate، Backup encryption/Off-site/DR و Load Test عملیاتی باز هستند. داشبورد Streamlit آفلاین و ماژول‌های ML/DL موجودند؛ HMAC ingestion، OIDC/JWT Resource Server، Human RBAC، Device Audit، OIDC Audit و Secret-file support پیاده شده‌اند. پذیرش تمیز GitHub-hosted روی Windows/Ubuntu و Python 3.11/3.12 موفق است؛ آداپتور MQTT 5 با mTLS سمت پل، QoS 1، انتقال به API احرازشده و سیاست ACK کنترل‌شده پیاده شده و در CI آزمون می‌شود. اتصال به Broker واقعی، mTLS/ACL دستگاه‌ها، failover و آزمون بار MQTT هنوز بازند؛ مدیریت حساب/MFA/Token در IdP، SIEM مرکزی، HIL و اجرای دستی روی Desktop کاربر نیز تکمیل نشده‌اند. Benchmark مصنوعی فعلی F1 ضعیفی برای Baselineها نشان می‌دهد و نباید به‌عنوان عملکرد صنعتی معرفی شود.

**وضعیت باینری‌ها:** تنها پس از موفقیت اجرای Workflow انتشار نسخهٔ ۱٫۴ و مشاهدهٔ فایل‌ها در مسیر بالا، نسخهٔ ۱٫۴ منتشرشده تلقی می‌شود.


## Baselineهای آماری و مدل‌های Deep Learning نسخه ۱٫۴

- Baselineهای آماری تکمیلی: EWMA، CUSUM دوطرفه، IQR با reference مستقل، تشخیص Stuck-at و رأی‌گیری چندDetector.
- شاخص Sensor Trust Score: مؤلفه‌های اصالت، تازگی، کیفیت سیگنال، سازگاری فیزیکی و سابقه؛ یک شاخص heuristic است نه احتمال کالیبره‌شده.
- مدل‌های اختیاری PyTorch: MLP، CNN1D، LSTM، GRU و Sequence Autoencoder.
- نصب اختیاری مدل‌های عمیق: pip install .[deep-learning]
- آزمون محلی این افزوده‌ها با PyTorch CPU: ۲۴ تست موفق در محیط توسعه.
- این نتیجه آزمون واحد است؛ تا زمان benchmark روی دیتاست مجاز و split مستقل، هیچ ادعای Accuracy/F1 یا برتری علمی منتشر نمی‌شود.


## ارزیابی رخداد در نسخه ۱٫۴

ماژول event_metrics.py هشدارهای نقطه‌ای را به Episode تبدیل و با رخدادهای برچسب‌خورده به‌صورت one-to-one تطبیق می‌دهد. Event Precision/Recall/F1، تعداد هشدار کاذب رخدادی، Detection Delay و False Alarms per Hour را محاسبه می‌کند. دقت تشخیص نوع حمله و حسگر تنها وقتی گزارش می‌شود که آرایه‌های پیش‌بینی مستقل مدل به تابع داده شوند؛ Metadata شبیه‌ساز به‌عنوان پیش‌بینی مدل استفاده نمی‌شود.


## طبقه‌بندی چندکلاسه نوع حمله و تقسیم گروهی

در مسیر ML اختیاری، Random Forest چندکلاسه برای برچسب‌های `normal` و شش نوع حمله اضافه شده است. `grouped_train_validation_test_indices` سناریوها را به‌صورت کامل میان Train/Validation/Test جدا می‌کند. در مولد v0.2، محل زمانی حمله و حسگر هدف از Seed تصادفی می‌شود تا نوع حمله به یک حسگر یا Sequence Position ثابت گره نخورد.

اجرای آزمایش مصنوعی:
```bash
pip install -e ".[ml]"
python experiments/scripts/run_synthetic_attack_classification.py --seeds 42 43 44 45 46 47 48 49 50 51
```

خروجی‌های ماشین‌خوان در `experiments/results/` ذخیره می‌شوند. هر نتیجه صراحتاً synthetic است و معیار صنعتی یا عملکرد روی داده واقعی محسوب نمی‌شود.


## بهبودهای نسخهٔ آزمایش ۰٫۳

- ویژگی‌های گذشته‌نگر (Past Median/MAD/Robust Z)، تغییرات مرتبه دوم، Sequence Gap، Receive/Event Lag و Source Duplicate افزوده شده‌اند.
- residualهای هم‌زمان بین حسگرها فقط به‌عنوان زمینه آماری استفاده می‌شوند، نه قانون فیزیکی/علیت.
- پس‌پردازش رخداد با حداقل طول Run از فهرست ثابت، فقط روی Validation انتخاب می‌شود؛ Test با همین مقدار freeze شده ارزیابی می‌شود.
- نتایج v0.2 به‌عنوان baseline نگهداری می‌شوند؛ نتایج v0.3 فایل‌های جداگانه دارند.


## نسخهٔ آزمایش v0.4 — ترتیب دریافت پیام و Replay

در نسخهٔ v0.4، سری زمانی در صورت وجود `received_at` بر اساس زمان دریافت مرتب می‌شود، نه event_time داخل پیام. این تغییر برای Replay لازم است: پیام قدیمی در زمان جدید دریافت می‌شود. ویژگی‌های sequence gap، source record duplicate، device timestamp age و receive/event lag به مدل داده می‌شوند. ارزیابی رخداد نیز بر اساس زمان دریافت انجام می‌شود و زمان رخداد داخل دستگاه جداگانه حفظ می‌گردد.

خروجی آزمایش:
- `experiments/results/synthetic_attack_type_experiment_v0.4.json`
- `experiments/results/synthetic_attack_type_predictions_v0.4.csv`

این همچنان benchmark مصنوعی آموزشی است؛ برای ادعای عملکرد واقعی به دیتاست مجاز، مدل فرایندی، آزمون بین‌دستگاهی و ارزیابی میدانی نیاز است.


## Replay timeline integrity — دریافت در Gateway

در نسخهٔ جاری، sample_index ترتیب ثابت نمونه‌های اولیه را نگه می‌دارد. انتخاب پنجرهٔ حمله و بلوک منبع Replay بر مبنای همین index انجام می‌شود، نه ترتیب تصادفی پس از تغییر timestamp. خروجی شبیه‌ساز و پردازش مدل بر اساس received_at مرتب می‌شود؛ زمان داخل payload (event_time و sequence_number) در Replay قدیمی می‌ماند تا شواهد Replay از بین نرود.

Event-Level به‌صورت پیش‌فرض received_at را ساعت رخداد می‌گیرد و event_time دستگاه را نیز در نتیجه نگه می‌دارد. برای مقایسهٔ صریح، می‌توان timeline_column="event_time" تعیین کرد. این تفکیک برای گزارش Detection Delay و False Alarms per Hour ضروری است.


## کنترل نشت ویژگی‌های ردیابی و ارزیابی بازپخش
sample_index صرفاً شناسهٔ ترتیب داخلی مولد و اعمال حمله است و از ماتریس Feature مدل حذف شده است. sequence_number و شناسهٔ منشأ پیام، به‌عنوان داده‌های واقعی در لایهٔ ورودی باقی می‌مانند تا Replay قابل شناسایی باشد. نتایج v0.4 پس از اصلاح receive-clock دوباره تولید می‌شوند و فایل‌های قبلی نباید با گزارش جدید مخلوط شوند.


### واحد نرخ هشدار کاذب
نرخ Event-Level در خروجی‌های جدید به‌صورت `false_alarms_per_sensor_hour` هم گزارش می‌شود. مخرج، مجموع span مشاهدهٔ عادی streamهای حسگر/سناریو است؛ بنابراین این واحد sensor-hour است، نه ساعت دیواری. فیلدهای قدیمی `false_alarms_per_hour` صرفاً برای سازگاری حفظ شده‌اند.


## داشبورد آفلاین Streamlit

برای نصب و اجرا:

```bash
pip install -e ".[dashboard]"
streamlit run dashboard/app.py
```

داشبورد امکان بارگذاری CSV یا تولید داده نمونه، انتخاب حسگر، نمایش سری زمانی و اجرای Robust Z-score، EWMA، CUSUM، IQR و Stuck-at را فراهم می‌کند. خروجی هشدارها قابل دریافت است. داشبورد آفلاین و آموزشی است و به تجهیزات واقعی متصل نمی‌شود.


**اصلاح مهم v0.4:** در گزارش رخداد، زمان دستگاه (`event_time`) بدون تغییر حفظ می‌شود و evaluator به‌طور مستقل از `received_at` به‌عنوان ساعت عملیاتی استفاده می‌کند. فایل prediction نیز هر دو زمان را جداگانه ذخیره می‌کند؛ بنابراین Replay با تأخیر دریافت در گزارش به‌اشتباه به‌عنوان زمان عادی نمایش داده نمی‌شود.


## نسخهٔ فارسی ۱٫۵ — بازطراحی RTL و کنترل کیفیت تصویری

نسخهٔ جدید به‌صورت مستقل در `docs/releases/v1.5/` ساخته می‌شود و نسخهٔ ۱٫۴ برای ممیزی حفظ شده است.

- فونت فارسی Noto Sans Arabic و تنظیم راست‌به‌چپ در پاراگراف، Run، جدول و PowerPoint.
- جلد صنعتیِ تصویرسازی‌شده و بدون عکس شخصی/پرتره.
- نمودارهای اختصاصی درباره اعتماد، Replay، مدل داده، خانواده روش‌ها، ارزیابی و بارم‌بندی.
- رندر تمام صفحات PDF و پیش‌نمایش کتابچه، ارائه و ۱۹ ارائه ماژولی.
- QA شامل نسبت RTL، font slot، تعداد اسناد، بررسی صفحه، Manifest و SHA-256.

مسیر خروجی پس از موفقیت انتشار خودکار:
`docs/releases/v1.5/files/`

جزئیات معیارهای پذیرش در `docs/releases/v1.5/QUALITY_STANDARD_FA.md` و تغییرات در `docs/releases/v1.5/RELEASE_NOTES_FA.md` ثبت شده‌اند.


## انتشار نهایی فارسی نسخه ۱٫۵

نسخهٔ ۱٫۵ به‌صورت کامل در مخزن منتشر شد. [فهرست فارسی و لینک تمام خروجی‌ها](docs/releases/v1.5/INDEX_FA.md) را ببینید.

- [بسته کامل PDF/Word/PowerPoint و منابع تصویری](docs/releases/v1.5/files/IoT_Sensor_Integrity_Deliverables_FA_v1.5.zip)
- [کتابچه منتور PDF](docs/releases/v1.5/files/IoT_Sensor_Integrity_Mentor_Handbook_FA_v1.5.pdf) و [Word قابل ویرایش](docs/releases/v1.5/files/IoT_Sensor_Integrity_Mentor_Handbook_FA_v1.5.docx)
- [ارائه ۱۸ اسلایدی PDF](docs/releases/v1.5/files/IoT_Sensor_Integrity_Mentor_Deck_FA_v1.5.pdf) و [PowerPoint قابل ویرایش](docs/releases/v1.5/files/IoT_Sensor_Integrity_Mentor_Deck_FA_v1.5.pptx)
- [متن سخنرانی PDF](docs/releases/v1.5/files/IoT_Sensor_Integrity_Mentor_Speaker_Script_FA_v1.5.pdf) و [Word قابل ویرایش](docs/releases/v1.5/files/IoT_Sensor_Integrity_Mentor_Speaker_Script_FA_v1.5.docx)
- [گزارش QA](docs/releases/v1.5/files/QA_REPORT_FA_v1.5.json) و [خلاصه نهایی QA](docs/releases/v1.5/FINAL_QA_SUMMARY_FA.md)

**نتیجه تاریخی QA نسخه ۱٫۵:** ۵۹ PDF با ۷۴۱ صفحه و ۴۶ پیش‌نمایش QA. این شمار صفحه/پیش‌نمایش مربوط به نسخه قبلی است؛ نتیجه نهایی نسخه ۱٫۶ در بخش انتشار پایین‌تر و در گزارش QA برابر ۴۶۹ صفحه و ۳۷ Preview Sheet ثبت شده است.


---

## توسعه نسخه ۱٫۶ — سخت‌سازی احراز هویت و کنترل کیفیت اسناد

- [راهنمای کدبه‌کد احراز هویت](docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md)
- [سند امنیت، اعتبارنامه‌ها و توکن‌ها](docs/SECURITY_AUTHENTICATION_FA.md)
- [شاخه توسعه نسخه ۱٫۶](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/tree/feat/auth-hardening-docs-v1.6)
- [منبع سازنده اسناد نسخه ۱٫۶](docs/releases/v1.6/source/build_release.py)

نسخه ۱٫۶ با فونت Noto Sans Arabic برای متن فارسی، صفحه‌بندی کنترل‌شده و بررسی مستقل صفحات خالی تولید شده است. فایل‌های PDF/DOCX/PPTX نسخه ۱٫۶ پس از موفقیت Workflow و ثبت باینری‌ها در مخزن منتشر شدند: ۵۹ PDF و ۴۶۹ صفحه، ۳۸ DOCX و ۲۱ PPTX. اعتبارسنجی JWT/OIDC و کنترل نقش برای Endpoint مشاهده رجیستری پیاده‌سازی شده‌اند؛ صدور توکن، صفحه ورود و مدیریت حساب به Identity Provider خارجی واگذار شده‌اند. آزمون‌های Redis و PostgreSQL واقعی نیز در CI اجرا می‌شوند.


### مستندات امنیتی و ماتریس v1.6
- [Benchmark تکرارپذیر چندSeed و چندLevel](docs/SYNTHETIC_BENCHMARK_GUIDE_FA.md) — شش Detector، Point/Event metrics، Bootstrap CI، Markdown report و Manifest هش‌محور؛ [راهنمای Robustness](docs/ROBUSTNESS_TESTING_FA.md) نیز گزارش و Manifest مستقل برای سناریوهای اختلال دارد.
- [Workflow اجرای کامل Benchmark مصنوعی](.github/workflows/synthetic-benchmark.yml) — ۳ Seed × ۳ Level × ۶ روش.
- [ممیزی زنجیره تأمین، SBOM و آسیب‌پذیری وابستگی‌ها](docs/SOFTWARE_SUPPLY_CHAIN_AUDIT_FA.md)
- [سیاست به‌روزرسانی وابستگی‌ها با Dependabot](docs/DEPENDENCY_UPDATE_POLICY_FA.md) — به‌روزرسانی هفتگی Python و GitHub Actions؛ ادغام خودکار غیرفعال است.
- [اسکن خودکار Secretها با Gitleaks](.github/workflows/secret-scan.yml) — اجرا در Push، Pull Request و برنامه هفتگی؛ بدون نوشتن Comment روی PR.
- [ماتریس به‌روزشده ۱۷۱ الزام](docs/MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md)
- [ممیزی احراز هویت و Credential](docs/FINAL_SECURITY_AUTHENTICATION_AUDIT_V1.6.md)
- [Workflow ساخت و انتشار فایل‌های v1.6](.github/workflows/build-release-v1-6.yml)
- [Workflow اعتبارسنجی فایل‌های v1.6](.github/workflows/validate-release-v1-6.yml)


---

## اعتبارسنجی و انتشار نسخه ۱٫۶

- [Pull Request شاخه v1.6](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/1)
- [Python CI — Python 3.11/3.12 و Redis Integration](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50660058256)
- [اعتبارسنجی بسته فارسی v1.6](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50660058255)
- ماتریس ۱۷۱ الزام/۴۳ فصل: [MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md](docs/MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md)
- ممیزی امنیت و احراز هویت: [FINAL_SECURITY_AUTHENTICATION_AUDIT_V1.6.md](docs/FINAL_SECURITY_AUTHENTICATION_AUDIT_V1.6.md)
- راهنمای کدبه‌کد احراز هویت: [AUTHENTICATION_CODE_WALKTHROUGH_FA.md](docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md)

**خروجی نهایی QA:** ۵۹ PDF (۴۶۹ صفحه)، ۳۸ DOCX و ۲۱ PPTX؛ نسبت RTL پاراگراف‌ها/Runهای فارسی/جدول‌های DOCX و پاراگراف‌های فارسی PPTX برابر ۱۰۰٪؛ فونت خروجی Noto Sans Arabic؛ تصویر شخصی صفر و ۳۷ Preview Sheet. باینری‌ها، Manifest و Checksum در `docs/releases/v1.6/files/` ثبت شده‌اند.

**مرز فنی:** HMAC-SHA256، Redis Replay Guard، HTTP ingestion، اعتبارسنجی OIDC/JWT Access Token، Role-based model read و پل MQTT 5 به مسیر HTTP پیاده‌سازی شده‌اند. Rate Limit توزیع‌شده دستگاه با Redis Lua پیاده و در CI چندClient آزموده شده است؛ TLS/mTLS و ACL واقعی Broker، تنظیم بار/سیاست Rate Limit برای ترافیک میدانی، صدور توکن و مدیریت حساب در IdP، TLS termination عمومی، KMS/Vault/HSM و سخت‌سازی باقی Production همچنان به سرویس‌ها و استقرار خارجی نیاز دارند.


### PostgreSQL اختیاری

برای نصب مسیر PostgreSQL: `pip install -e ".[database]"`. در Production، Alembic را با `IOT_POSTGRES_MIGRATION_URL` و نقش `iot_integrity_owner` اجرا کنید؛ API فقط با `IOT_POSTGRES_URL` و نقش محدود `iot_integrity_app` اجرا می‌شود و DDL خودکار انجام نمی‌دهد. اسکریپت `src/iot_sensor_integrity/database/postgresql_roles.sql` مجوزهای owner/runtime را ایجاد می‌کند؛ آزمون CI، درج Measurement/Prediction/Audit با runtime role را بررسی می‌کند و UPDATE/DDL را رد می‌کند. ابزار `iot-integrity-db` برای Backup custom-format، Manifest/SHA-256، Verify و Restore ایمن فقط در دیتابیس خالی نیز موجود است. `pg_dump` و `pg_restore` هم‌نسخه PostgreSQL باید روی میزبان نصب باشند. راهنماها: [پایگاه داده](docs/database_schema_fa.md) و [جداسازی Roleها](docs/POSTGRESQL_LEAST_PRIVILEGE_FA.md). CI، PostgreSQL 16 را با Migration، Role security و Backup/Restore واقعی بررسی می‌کند؛ TimescaleDB Hypertable نیز در Job مستقل با ۱۵ تست روی نسخه 2.32.1 آزموده شده است. راهنمای فعال‌سازی در [TimescaleDB Hypertable](docs/TIMESCALEDB_HYPERTABLE_FA.md) قرار دارد؛ اجرای Production، Compression/Retention، Backup encryption/Off-site و DR عملیاتی همچنان جداگانه لازم‌اند.


---


## تکمیل مسیر مشارکت و دریافت داده

- [راهنمای API دریافت داده دستگاه با HMAC](docs/AUTHENTICATED_INGESTION_API_FA.md)
- [رجیستری نسخه و یکپارچگی Artifact مدل](docs/MODEL_REGISTRY_FA.md)
- [پایش Drift و کیفیت عملیاتی مدل](docs/MODEL_MONITORING_FA.md)
- [کالیبراسیون گروه‌محور Sensor Trust Score](docs/SENSOR_TRUST_CALIBRATION_FA.md) — چهار Split مستقل، Hard Veto احراز اصالت، Platt Scaling، قیود False-Accept/Recall و گزارش Reliability روی Holdout
- [ثبت نسخه‌دار Policy کالیبره‌شده و اجرای Online](docs/MODEL_REGISTRY_FA.md) — دو Fingerprint اجباری، Envelope JSON نسخه‌دار، SHA-256، تشخیص Tamper/Provenance و بارگذاری مجدد پس از Restart
- [پایش افت Calibration و تاریخچه Trust](docs/MODEL_MONITORING_FA.md) — Brier/Log-Loss/ECE، False-Accept/Recall، Snapshot مستقل SQLite/PostgreSQL و صفحهٔ فقط‌خواندنی Streamlit
- [متریک‌های Prometheus برای Trust Calibration](docs/DISTRIBUTED_ONLINE_WORKER_FA.md) — آخرین Window ذخیره‌شده، وضعیت One-hot، کیفیت Calibration و دسته‌های ثابت Alert بدون شناسه‌های پرکاردینالیتی
- آرشیو امن تاریخچه Trust: `iot-integrity-trust-archive export|verify|restore --help` — JSONL با Manifest/SHA-256، Restore افزایشی و idempotent؛ هیچ سابقه‌ای را حذف نمی‌کند. امضای اختیاری Ed25519 برای Manifest و الزام Public Key مستقل هنگام Restore آرشیو امضاشده نیز اضافه شده است؛ نصب با `pip install -e ".[archive-signing]"`. نمونهٔ Linux/systemd برای Export زمان‌بندی‌شده و Verify کلیددار در `scripts/archive_trust_calibration.sh` و `deploy/systemd/` موجود است؛ فعال‌سازی روی محیط واقعی نیازمند تأیید اپراتور است.
- Templateهای Prometheus Rule: `prometheus/trust_calibration_rules.yml`؛ با `promtool check rules prometheus/trust_calibration_rules.yml` اعتبارسنجی کنید و Threshold/Duration نمونه را پیش از Production با SLO مصوب تنظیم کنید.
- [Alertmanager امن برای Trust Calibration](docs/ALERTMANAGER_TRUST_ROUTING_FA.md) — Route محدود به Alertهای Trust، Receiver خنثی برای بقیه، URL از Secret File و TLS با اعتبارسنجی Certificate
- Template: `alertmanager/alertmanager.yml.example`؛ اعتبارسنجی با `amtool check-config` در Workflow مستقل Alertmanager انجام می‌شود.
- فرمان ارزیابی پنجره پس از Inference: `iot-integrity-trust-monitor --help`؛ CSV باید SHA/Version/Fingerprint همان Policy ثبت‌شده را داشته باشد و با `--fail-on-non-ok` هشدار/پنجره ناکافی پس از ذخیره با Exit Code 2 قابل‌استفاده در Scheduler است.
- صفحهٔ تاریخچهٔ Snapshotها در داشبورد Streamlit: `streamlit run dashboard/app.py`؛ برای SQLite متغیر `IOT_SQLITE_PATH` و برای PostgreSQL متغیر `IOT_POSTGRES_URL` را تنظیم کنید. صفحه فقط‌خواندنی است و راه‌اندازی جزئیات در [راهنمای Model Monitoring](docs/MODEL_MONITORING_FA.md) آمده است.
- فرمان یک‌باراجرای پایش: `iot-integrity-model-monitor --model-name sensor-detector --model-version 1.0.0 --reference-csv ./reference.csv --window-csv ./window.csv --sqlite-path ./data/monitoring.sqlite3`؛ فایل Reference فقط ویژگی‌های سالم دارد و فایل Window شامل همان ویژگی‌ها به‌علاوهٔ `prediction`، `inference_latency_ms` و `true_label` اختیاری است. می‌توان از `--postgres` با `IOT_POSTGRES_URL` یا `--fail-on-alert` استفاده کرد. این ابزار یک پنجره را پردازش می‌کند و Scheduler دائمی نیست. جزئیات و CSV schema در راهنمای بالا آمده است.
- اجرای دوره‌ای و Inbox: `iot-integrity-model-monitor-daemon` فایل‌های CSV کامل را با Hash، staging، قفل تک‌میزبان و Manifest پردازش می‌کند؛ `--once` برای Cron/Windows Task Scheduler و اجرای بدون آن برای Polling دائمی است. فایل نامعتبر در Inbox باقی می‌ماند و فایل موفق آرشیو می‌شود. مرز crash at-least-once و نمونه اجرا در [راهنمای Model Monitoring](docs/MODEL_MONITORING_FA.md#۱۰-اجرای-daemon-و-inbox-برای-پایش-دوره‌ای) آمده است.
- [سناریوهای محیطی و خرابی حسگر](docs/ENVIRONMENTAL_SCENARIOS_FA.md)
- [پیاده‌سازی API](src/iot_sensor_integrity/api/app.py)
- [تست‌های API و Redis/PostgreSQL واقعی](tests/integration/test_ingestion_api.py)
- قالب‌های مشارکت: [Bug](.github/ISSUE_TEMPLATE/bug_report.yml)، [Dataset](.github/ISSUE_TEMPLATE/dataset_request.yml)، [Experiment](.github/ISSUE_TEMPLATE/experiment_proposal.yml)، [Documentation](.github/ISSUE_TEMPLATE/documentation.yml).


## توضیح‌پذیری مدل

- [راهنمای فارسی توضیح‌پذیری مدل](docs/EXPLAINABILITY_FA.md): Permutation Feature Importance، Feature Ablation محلی، Interventional Monte Carlo Shapley و Benchmark حذف‌ویژگی در برابر ترتیب تصادفی؛ این روش‌ها Conditional/causal نیستند و برای ویژگی‌های هم‌بسته ممکن است ترکیب off-manifold بسازند.
- [پیاده‌سازی و آزمون‌ها](src/iot_sensor_integrity/explainability/)


## عدم‌قطعیت پیش‌بینی

- [Split Conformal Classification — راهنمای فارسی](docs/CONFORMAL_UNCERTAINTY_FA.md)
- [پیاده‌سازی و آزمون‌ها](src/iot_sensor_integrity/evaluation/conformal.py)


### API و انتشار v1.6
- [راهنمای API دستگاه با HMAC](docs/AUTHENTICATED_INGESTION_API_FA.md)
- [گزارش پیشرفت و اقلام باز](PROGRESS.md)
- [بسته منتشرشده v1.6](docs/releases/v1.6/files/)
- [Python CI پنج‌Job](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50668026688)
- [Workflow انتشار v1.6](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50666795316)


---

## بسته نهایی تفکیک‌شده نسخه ۱٫۶

پس از ساخت موفق Workflow، سه فایل انتشار در مسیر [فایل‌های نسخه ۱٫۶](docs/releases/v1.6/files/) در دسترس‌اند:

- [بسته جامع همه اقلام](docs/releases/v1.6/files/IoT_Sensor_Integrity_Deliverables_FA_v1.6.zip)
- [بسته اختصاصی منتور — شامل یادداشت مدرس، پاسخ‌ها و داوری](docs/releases/v1.6/files/01_MENTOR_PACKAGE_FA_v1.6.zip)
- [بسته شرکت‌کنندگان — بدون پاسخ‌نامه و اقلام داخلی منتور](docs/releases/v1.6/files/02_PARTICIPANT_PACKAGE_FA_v1.6.zip)
- [Manifest و SHA-256 سه بسته](docs/releases/v1.6/files/ROLE_PACKAGE_MANIFEST_FA_v1.6.json) · [فایل Checksum](docs/releases/v1.6/files/ROLE_PACKAGE_SHA256.txt)
- [گزارش نهایی انتشار و مرز پذیرش](docs/releases/v1.6/FINAL_RELEASE_STATUS_FA.md)

بسته شرکت‌کنندگان از نسخه‌های پاک‌سازی‌شده DOCX/PPTX ساخته و PDFهای مربوط دوباره تولید می‌شوند؛ کنترل خودکار، وجود ۱۹ جزوه و ۱۹ ارائه و نبود پاسخ‌های تشریحی و مسیرهای مختص منتور را بررسی می‌کند.


## ارزیابی امنیت زنجیره تأمین

- [ارزیابی VEX آسیب‌پذیری Pillow](docs/security/VEX_ASSESSMENT_FA.md) — استثنای محدود، تاریخ‌دار و قابل انقضا برای مسیر کدی که از ImageMath استفاده نمی‌کند.
