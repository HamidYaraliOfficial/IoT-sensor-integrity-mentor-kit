<div dir="rtl" align="right">

# طراحی پایگاه داده و راه‌اندازی SQLite

## ۱. مسیرهای پایگاه داده

**SQLite:** مسیر مقدماتی و قابل حمل برای آموزش و آزمایش محلی. فایل Schema رسمی در `src/iot_sensor_integrity/database/schema.sql` نگهداری می‌شود.

**PostgreSQL:** آداپتور اختیاری `PostgresStore` با SQLAlchemy و psycopg در `src/iot_sensor_integrity/database/postgres_store.py` اضافه شده است. Schema مستقل `schema_postgres.sql` دارد و ثبت دستگاه، حسگر، سناریو، رخداد و اندازه‌گیری را در یک تراکنش انجام می‌دهد. Integration Test با PostgreSQL 16 در CI اجرا می‌شود. تبدیل اختیاری `sensor_measurements` به TimescaleDB Hypertable با فرمان مستقل `iot-integrity-db enable-timescale` پیاده‌سازی و روی TimescaleDB 2.32.1/PostgreSQL 16.16 آزموده شده است؛ این قابلیت به‌صورت پیش‌فرض فعال نیست.

## ۲. جداول اصلی

| جدول | مسئولیت |
|---|---|
| devices | شناسه و مشخصات دستگاه |
| sensors | حسگر و نوع/واحد آن |
| sensor_measurements | رکورد خام اندازه‌گیری |
| scenarios | تنظیمات و Seed شبیه‌سازی |
| datasets / dataset_versions | مشخصات و نسخه داده |
| attack_events | حقیقت مبنای رخدادهای حمله |
| attack_event_sensors | رابطه چندبه‌چند رخداد و حسگر |
| model_registry / model_versions | نسخه‌بندی مدل |
| experiments | پیکربندی اجرای آزمایش |
| detection_results | خروجی نقطه‌ای مدل |
| alerts | هشدارهای تجمیع‌شده |
| system_logs | رویدادهای سیستمی |
| sensor_health | شاخص سلامت حسگر |
| model_monitoring_snapshots | تاریخچه پایش نسخه مدل: PSI، Missing Rate، نرخ خروجی مثبت، latency و هشدارها |
| trust_calibration_monitoring_snapshots | پنجره‌های ارزیابی Calibration/Operating با هویت Policy، Fingerprint داده/Label، Metricها و هشدارهای Trust |

## ۳. قیود طراحی

- کلید خارجی فعال باشد.
- timestamp، received_at و event_time با UTC ذخیره شوند.
- شاخص ترکیبی روی sensor_id و event_time ایجاد شده است.
- Point Label و Event Label از هم جدا باشند.
- داده خام و خروجی تشخیص در جداول جدا ذخیره شوند.
- شناسه رکورد منشأ برای تحلیل Replay حفظ شود.
- در آزمایش Replay، رکورد بازپخش‌شده باید قابل ثبت بماند؛ تکرار source_record_id به‌تنهایی نباید مانع ثبت رخداد بازپخش شود.

## راه‌اندازی PostgreSQL (آداپتور اختیاری)

نصب وابستگی‌ها:

```bash
pip install -e ".[database]"
```

متغیر اتصال را در محیط اجرا تنظیم کنید؛ رمز واقعی را در Git یا فایل نمونه ننویسید.

**Linux/macOS:**
```bash
export IOT_POSTGRES_URL='postgresql+psycopg://iot_app:CHANGE_ME@localhost:5432/iot_integrity?sslmode=verify-full'
```

**Windows PowerShell:**
```powershell
$env:IOT_POSTGRES_URL = "postgresql+psycopg://iot_app:CHANGE_ME@localhost:5432/iot_integrity?sslmode=verify-full"
```

نمونه راه‌اندازی:

```python
from iot_sensor_integrity.database import PostgresStore

store = PostgresStore()
store.initialize()
print(store.health_check())
```

ثبت DataFrame از همان قرارداد اصلی SQLite استفاده می‌کند:

```python
from iot_sensor_integrity.database import PostgresStore
from iot_sensor_integrity.simulation import build_synthetic_dataset

data, metadata = build_synthetic_dataset(seed=42, level=1)
store = PostgresStore()
store.initialize()
stored_rows = store.store_dataframe(data, generator_version="0.1.0", random_seed=42)
print({"stored_rows": stored_rows, "count": store.measurement_count()})
store.close()
```

`PostgresStore.store_dataframe` داده را کپی می‌کند، زمان‌ها را UTC می‌سازد، مقادیر نامعتبر را پیش از نوشتن رد می‌کند و Metadata/Measurementها را در یک تراکنش ذخیره می‌کند. قید تکراری‌بودن Source ID یا Sequence عمداً ایجاد نشده تا شواهد Replay حذف نشوند.

### ذخیره خروجی تشخیص در هر دو Backend

پس از ذخیره اندازه‌گیری‌ها، خروجی مدل را جداگانه ثبت کنید:

```python
predictions = [0, 0, 1, 0]       # خروجی مستقل detector؛ هم‌تراز با ترتیب data
scores = [0.2, 0.1, 4.8, 0.3]   # امتیاز نامنفی و متناهی

store.store_dataframe(data)
store.store_predictions(data, predictions, anomaly_scores=scores)
print(store.detection_count())
```

متد `store_predictions` در SQLite و PostgreSQL طول آرایه، دودویی بودن پیش‌بینی، هم‌ترازی رکوردها، معتبر بودن score و وجود شناسه حسگر در داده ذخیره‌شده را کنترل می‌کند. فیلدهای `predicted_attack_type` و `attack_event_id` عمداً از برچسب‌های واقعی DataFrame پر نمی‌شوند؛ برچسب واقعی فقط برای ارزیابی و ردیابی Ground Truth است، نه خروجی مدل. اگر مدل طبقه‌بندی نوع حمله دارد، باید مسیر ثبت خروجی آن به‌صورت صریح و مستقل طراحی شود.

در CI یک سرویس PostgreSQL 16 برای آزمون Schema، ذخیره ردیف‌ها، حفظ رکوردهای دارای Source/Sequence تکراری، نرمال‌سازی Scenario خالی و Rollback تراکنش در شکست Constraint فراهم شده است.

**محدوده:** PostgreSQL 16، Alembic Baseline و Revision افزایشی 0002، تست Upgrade/Downgrade، تفکیک نقش Migration/Runtime، Backup/Verify/Restore و تبدیل اختیاری TimescaleDB Hypertable در CI پوشش داده شده‌اند. Revisionهای دامنه‌ای آینده، backup encryption/Off-site، PITR/DR، load/throughput benchmark و سیاست‌های Compression/Retention/Continuous Aggregate هنوز تکمیل نشده‌اند.
## ۴. ذخیره تاریخچه پایش مدل

### شناسه Artifact مدل در Snapshot

ستون `model_artifact_sha256` به جدول پایش اضافه شده است. اگر مدل از Registry محلی خوانده شود، پیش از هر اجرای پایش ابتدا metadata نسخه خوانده و سپس فایل مدل Verify می‌شود؛ در صورت موفقیت، همان SHA در گزارش و Snapshot ذخیره می‌شود. اگر نسخه وجود نداشته یا فایل دستکاری شده باشد، پایش Fail-Closed است و هیچ Snapshot جدیدی ثبت نمی‌شود.

~~~sql
SELECT model_name, model_version, model_artifact_sha256, observed_at
FROM model_monitoring_snapshots
ORDER BY observed_at DESC;
~~~

برای دیتابیس‌های Alembic-managed:
`alembic upgrade head` باید با Migration Owner اجرا شود. Revision `0006_model_artifact_digest` مقدار SHA مدل را به Snapshot عمومی پایش اضافه می‌کند و Revision `0007_trust_cal_drift` جدول مستقل Calibration Drift را می‌سازد. تاریخچهٔ قبلی `model_monitoring_snapshots` حفظ می‌شود.


خروجی `ModelMonitor.evaluate` را می‌توان در هر دو Backend ذخیره و برای یک نسخه مدل بازیابی شمارش کرد:

```python
# report از ModelMonitor.evaluate(...) به دست می‌آید.
from iot_sensor_integrity.database import SQLiteStore
# یا: from iot_sensor_integrity.database import PostgresStore

store = SQLiteStore("data/iot_integrity.sqlite3")
store.initialize()
monitoring_id = store.store_monitoring_report(report)
history_count = store.monitoring_count("sensor-detector", "1.0.0")
print({"monitoring_id": monitoring_id, "history_count": history_count})
```

جدول `model_monitoring_snapshots`، نام/نسخه مدل، زمان UTC، sample count، anomaly rate، latency p50/p95، نرخ Missing هر ویژگی، PSI هر ویژگی، alerts و labelled metrics اختیاری را ذخیره می‌کند. JSON و مقادیر عددی پیش از Insert اعتبارسنجی می‌شوند؛ ثبت هر گزارش پارامتری و تراکنشی است. ستون nullable `model_artifact_sha256` نیز SHA-256 فایل مدل Verify‌شده از `ModelArtifactRegistry` را ذخیره می‌کند؛ این مقدار از گزارش `ModelMonitor` می‌آید و در CLI/Daemon با `--model-registry-dir` فعال می‌شود. بدون Registry مقدار آن `NULL` می‌ماند. Migration افزایشی `0006_model_artifact_digest` این ستون را بدون حذف Snapshotهای قبلی به دیتابیس‌های موجود اضافه می‌کند؛ برای SQLite قدیمی، `SQLiteStore.initialize()` نیز آن را به‌صورت additive اعمال می‌کند. این SHA اتصال گزارش به بایت‌های مدل را می‌دهد، نه امضای دیجیتال یا اثبات منشأ مستقل.

**محدوده:** ذخیره Snapshot و شمارش تاریخچه در SQLite و PostgreSQL پیاده شده است؛ Scheduler، retention policy، تجمیع بازه‌ای، Alert Routing و اتصال Prometheus/OpenTelemetry هنوز باقی‌اند.

## ۵. تاریخچهٔ Calibration Drift برای Sensor Trust

ارزیابی افت کالیبراسیون از پایش PSI/Latency جدا نگهداری می‌شود. `TrustCalibrationDriftMonitor` باید با Policy ثبت‌شده در ModelArtifactRegistry ساخته شود؛ در هر Window، احتمال‌های تولیدشده توسط مسیر آنلاین و Labelهای مستقلِ adjudicated را به `evaluate_window` می‌دهید. Label وارد تابع Prediction نمی‌شود و فقط پس از پایان پیش‌بینی برای محاسبه Brier، Log Loss، ECE/MCE، False-Accept Rate و Trusted Recall مصرف می‌شود.

وضعیت Window یکی از این سه مقدار است:
- `ok`: نمونه و پشتیبانی هر دو کلاس کافی است و هیچ آستانهٔ هشدار فعال نشده است.
- `alert`: افت Calibration یا Operating Point نسبت به Holdout baseline / policy constraint دیده شده است؛ این وضعیت اثبات حمله نیست.
- `insufficient_samples`: تعداد نمونه یا تعداد نمونهٔ هر کلاس کافی نیست؛ این وضعیت هرگز Healthy تلقی نمی‌شود و Metric پنجره محاسبه نمی‌شود.

گزارش با SHA نسخه Policy، Dataset Fingerprint، Label Policy Fingerprint، نام/نسخه و شناسه Window در جدول مستقل `trust_calibration_monitoring_snapshots` ذخیره می‌شود. Unique Key روی `model_name/model_version/window_id` تکرار همان Window را idempotent می‌کند و محتوای متفاوت با همان شناسه را رد می‌کند.

```python
from iot_sensor_integrity.monitoring import TrustCalibrationDriftMonitor
from iot_sensor_integrity.database import SQLiteStore

monitor = TrustCalibrationDriftMonitor.from_registry(
    registry,
    model_name="sensor-trust",
    version="1.0.0",
)
report = monitor.evaluate_window(
    window_id="plant-a-window-0001",
    probabilities=calibrated_probabilities,
    labels=independently_adjudicated_labels,
    message_authentic=authentication_results,
)
store = SQLiteStore("data/iot_integrity.sqlite3")
store.initialize()
monitoring_id = store.store_trust_calibration_report(report)
history = store.trust_calibration_history(
    model_name="sensor-trust",
    model_version="1.0.0",
)
```

برای PostgreSQL از `PostgresStore` و همان سه متد `store_trust_calibration_report`، `trust_calibration_count` و `trust_calibration_history` استفاده می‌شود. جدول به‌وسیله Migration `0007_trust_cal_drift` ساخته می‌شود. نقش Runtime فقط SELECT/INSERT دارد؛ UPDATE/DELETE روی تاریخچه مجاز نیست. داشبورد Streamlit صفحهٔ «تاریخچه Calibration Trust» را جدا از تاریخچه PSI/Latency نشان می‌دهد.

این ماژول داده واقعی جمع‌آوری یا Label ایجاد نمی‌کند. صحت علمی به استقلال Ground Truth، مجوز Dataset، گروه‌بندی درست دستگاه/زمان و بررسی کارشناسی وابسته است. SHA-256 هویت فایل را نسبت به Registry metadata تثبیت می‌کند؛ امضای دیجیتال یا اعتماد در برابر مدیر میزبان نیست.

## ۶. راه‌اندازی SQLite

```bash
python -c "from iot_sensor_integrity.database import SQLiteStore; s=SQLiteStore(); s.initialize(); print(s.health_check())"
```

این فرمان فایل محلی دیتابیس را در مسیر پیش‌فرض `data/iot_integrity.sqlite3` می‌سازد. این فایل در Git نادیده گرفته می‌شود.

## ۷. Migration نسخه‌بندی‌شده با Alembic

نصب وابستگی‌های پایگاه داده شامل Alembic است:

```bash
pip install -e ".[database]"
```

از ریشه مخزن، برای ایجاد/ارتقای Schema:

```bash
alembic upgrade head
alembic current
```

Revision `0001_schema_baseline` یک Baseline idempotent دارد: فایل `schema.sql` برای SQLite و `schema_postgres.sql` برای PostgreSQL اجرا می‌شود؛ هر دو از `CREATE TABLE/INDEX IF NOT EXISTS` استفاده می‌کنند. Revision افزایشی `0002_audit_event_time_idx` نیز ایندکس `idx_system_logs_event_time` را روی `(event_type, occurred_at DESC)` اضافه می‌کند تا جست‌وجو و مرتب‌سازی رویدادهای Audit بر اساس نوع و زمان بهتر پشتیبانی شود. اجرای Baseline روی دیتابیس خالی جداول را می‌سازد و روی دیتابیس قدیمی داده‌ها را حذف نمی‌کند.

**نکته مهم:** Baseline نخستین عمداً downgrade مخرب ندارد، چون ممکن است روی دیتابیسی با داده قبلی اجرا شود. Revision `0002` فقط ایندکس خودش را حذف و دوباره ایجاد می‌کند؛ `downgrade 0001_schema_baseline` ایندکس Audit را حذف می‌کند، اما جداول داده را حذف نمی‌کند. برای پاک‌سازی کامل، دیتابیس آزمایشی مستقل را حذف کنید؛ روی دیتابیس عملیاتی `alembic downgrade base` اجرا نکنید. Revisionهای بعدی باید افزایشی و با downgrade محدود و قابل‌بازگشت طراحی شوند.

CI اجرای دوبارهٔ Baseline و Upgrade/Downgrade/Re-upgrade Revision 0002 را روی SQLite و PostgreSQL 16 ایزوله آزمایش می‌کند؛ وجود/حذف ایندکس Audit و حفظ جداول داده بررسی می‌شوند. اجرای Migration با Owner URL نیز بدون Connection تزریقی آزموده می‌شود.

### فعال‌سازی اختیاری TimescaleDB

برای تبدیل جدول اندازه‌گیری‌ها، از فرمان مستقل `iot-integrity-db enable-timescale` استفاده کنید. این فرمان به Extension نصب‌شدهٔ TimescaleDB با نسخه حداقل 2.32.1، Backup معتبر از همان دیتابیس، تأیید نام مقصد و نقش مالک Schema نیاز دارد. قبل از تبدیل، Primary Key از `(measurement_id)` به `(measurement_id, event_time)` تغییر می‌کند تا محدودیت Unique Index در Hypertable رعایت شود. تبدیل در Migration پایه یا Startup برنامه اجرا نمی‌شود. راهنمای مرحله‌به‌مرحله، پیامد کلید مرکب، نگهداری و CI در [راهنمای TimescaleDB Hypertable](TIMESCALEDB_HYPERTABLE_FA.md) است.

### Production: جداسازی حساب Migration و Runtime

در Production، حساب برنامه نباید مجوز ساخت/تغییر جدول داشته باشد. فایل `src/iot_sensor_integrity/database/postgresql_roles.sql` دو نقش مستقل `iot_integrity_owner` و `iot_integrity_app` می‌سازد و مجوزهای runtime را محدود می‌کند. ابتدا آن را با حساب DBA اجرا و Passwordها را تعاملی تنظیم کنید؛ سپس:

```bash
export IOT_POSTGRES_MIGRATION_URL='postgresql+psycopg://iot_integrity_owner:REDACTED@db.example.internal:5432/iot_integrity?sslmode=verify-full'
alembic upgrade head

export IOT_ENV=production
export IOT_POSTGRES_URL='postgresql+psycopg://iot_integrity_app:REDACTED@db.example.internal:5432/iot_integrity?sslmode=verify-full'
```

متغیر `IOT_POSTGRES_MIGRATION_URL` فقط برای Alembic است؛ API از `IOT_POSTGRES_URL` runtime استفاده می‌کند و در Production دیگر `PostgresStore.initialize()` را اجرا نمی‌کند. Health Check وجود جدول‌های ضروری را قبل از پذیرش داده بررسی می‌کند. راهنمای کامل Roleها، مجوز هر جدول و آزمون پذیرش در [راهنمای PostgreSQL Least Privilege](POSTGRESQL_LEAST_PRIVILEGE_FA.md) آمده است.

در Development رفتار خودکار قبلی حفظ می‌شود. از حساب Owner در تنظیمات API یا Workerهای عملیاتی استفاده نکنید.

## ۸. پشتیبان‌گیری SQLite

```python
from iot_sensor_integrity.database import SQLiteStore

store = SQLiteStore("data/iot_integrity.sqlite3")
store.initialize()
backup_path = store.backup("backups/iot_integrity_backup.sqlite3")
print(backup_path)
```

این روش از Online Backup API خود SQLite استفاده می‌کند و Snapshot سازگار می‌سازد.

## ۹. پشتیبان‌گیری و بازیابی PostgreSQL

ابزار خط فرمان `iot-integrity-db` برای PostgreSQL custom-format backup، بررسی Manifest/Checksum و Restore کنترل‌شده اضافه شده است.

### پیش‌نیازها و Backup

1. وابستگی‌های Python و ابزارهای رسمی PostgreSQL Client (`pg_dump` و `pg_restore`) را نصب کنید. نسخه Client باید با نسخه سرور سازگار باشد؛ مسیر CI از PostgreSQL 16 استفاده می‌کند.
2. آدرس اتصال را از Secret Manager یا Environment تزریق کنید؛ URL یا Password را به‌عنوان آرگومان shell وارد نکنید.

```bash
pip install -e ".[database]"
export IOT_POSTGRES_URL='postgresql+psycopg://iot_app:CHANGE_ME@db.example.internal:5432/iot_integrity?sslmode=verify-full'
iot-integrity-db backup --destination backups/iot_integrity_2026-12-21.dump
```

فرمان Backup از `pg_dump --format=custom` استفاده می‌کند، فایل و Manifest را بدون overwrite منتشر می‌کند، برای هر دو مجوز owner-only اعمال می‌کند و SHA-256، اندازه، نام دیتابیس و زمان UTC را در فایل `.manifest.json` می‌نویسد. در صورت وجود Password در URL، رمز برای Process در آرگومان ظاهر نمی‌شود؛ فایل موقت libpq با مجوز محدود استفاده و پس از عملیات حذف می‌شود.

### بررسی Integrity و Restore

ابتدا Artifact را بررسی کنید:

```bash
iot-integrity-db verify --artifact backups/iot_integrity_2026-12-21.dump
```

Restore فقط در یک دیتابیس خالی و از قبل ساخته‌شده انجام می‌شود؛ ابزار دیتابیس ایجاد نمی‌کند و هیچ جدول یا دیتابیس موجود را پاک نمی‌کند:

```bash
createdb -h db.example.internal -U db_admin -O iot_app iot_integrity_restore
export IOT_POSTGRES_URL='postgresql+psycopg://iot_app:CHANGE_ME@db.example.internal:5432/iot_integrity_restore?sslmode=verify-full'
iot-integrity-db restore \
  --artifact backups/iot_integrity_2026-12-21.dump \
  --confirm-database iot_integrity_restore
```

نام `--confirm-database` باید دقیقاً با نام دیتابیس مقصد و نام موجود در URL برابر باشد. دیتابیس‌های رزروشده PostgreSQL و هر مقصدی که جدول، View، Sequence یا Schema غیرسیستمی از قبل داشته باشد، رد می‌شوند. Restore با `pg_restore --exit-on-error`، بدون گزینه‌های `--clean` و `--create` اجرا می‌شود. در صورت شکست میان Restore، ممکن است مقصد بخشی از داده را گرفته باشد؛ پیش از تلاش مجدد، اپراتور باید دیتابیس آزمایشی/مقصد را حذف و مجدداً از صفر بسازد.

**محدوده امنیت:** ابزار SHA-256 و مجوز محدود فایل را فراهم می‌کند، اما رمزنگاری Artifact در حالت سکون، انتقال Off-site، امضای کلیددار Manifest، retention، WORM و آزمون Disaster Recovery را پیاده نمی‌کند. برای Backup حساس باید مقصد رمزنگاری‌شده و سیاست نگهداری/حذف مستقل داشته باشید.

## ۱۰. امنیت

از Query پارامتری استفاده کنید؛ Secret و رمز دیتابیس را در متغیر محیطی یا Secret Manager قرار دهید. حساب برنامه در پایگاه داده عملیاتی نباید دسترسی مدیر داشته باشد. ابزار Backup برای اجرای `pg_dump` به مجوزهای لازم در دیتابیس مبدأ نیاز دارد؛ حساب برنامه را بی‌دلیل Superuser نکنید.

## ۱۱. محدودیت‌ها

- این Schema نسخه آموزشی و پایه است.
- Baseline نسخه‌بندی‌شده Alembic افزوده شده است؛ Revisionهای incremental آینده، schema diff و downgrade کنترل‌شده همچنان نیازمند توسعه‌اند.
- تست عملکرد و Query Plan روی داده حجیم انجام نشده است.
- PostgreSQL backup/verify/restore اکنون در CI با PostgreSQL 16 و `pg_dump/pg_restore` آزموده می‌شود؛ TimescaleDB/Hypertable، Backup encryption، Off-site retention، Load benchmark و DR عملیاتی هنوز باز هستند.


## آرشیو مستقل تاریخچه Trust Calibration

جدول `trust_calibration_monitoring_snapshots` append-only است. برای جابه‌جایی/حفظ تاریخچه از ابزار `iot-integrity-trust-archive` استفاده کنید؛ این ابزار حذف خودکار یا Prune ندارد.

- Export: `iot-integrity-trust-archive export --sqlite-path data/iot_integrity.sqlite3 --archive-dir backups/trust-history-001`
- Verify: `iot-integrity-trust-archive verify --archive-dir backups/trust-history-001`
- Restore: `iot-integrity-trust-archive restore --archive-dir backups/trust-history-001 --sqlite-path data/restored.sqlite3`
- PostgreSQL: به‌جای `--sqlite-path` از `--postgres` و `IOT_POSTGRES_URL` با Runtime Role استفاده کنید.

Archive شامل JSONL، Manifest، source monitoring ID، created_at اصلی، Policy SHA و دو Fingerprint است. Export از Keyset Paging و Upper-Bound ثابت استفاده می‌کند و پیش از انتشار پوشه SHA/Size را دوباره بررسی می‌کند. Restore ابتدا تمام بسته را Verify، سپس رکوردها را به‌شکل افزایشی ذخیره می‌کند؛ Restore مجدد همان Archive idempotent است و Window موجود با محتوای متفاوت overwrite نمی‌شود. خروجی PostgreSQL نیز می‌تواند به SQLite و بالعکس Restore شود؛ CI مسیر PostgreSQL 16 → Archive → SQLite و حفظ provenance را می‌آزماید.

برای امضای اختیاری Manifest، Extra زیر را نصب کنید:

```bash
pip install -e ".[archive-signing]"
```

Export امضاشده با کلید خصوصی Ed25519 خارج از مخزن و Bundle انجام می‌شود:

```bash
iot-integrity-trust-archive export --postgres \
  --archive-dir backups/trust-history-signed-001 \
  --signing-private-key /secure/keys/trust-archive-private.pem \
  --signing-key-id trust-backup-2026
```

Verify و Restore آرشیو امضاشده باید Public Key مستقل و Key ID مورد انتظار را دریافت کنند؛ برای جلوگیری از Downgrade، `--require-signature` را فعال کنید:

```bash
iot-integrity-trust-archive verify --archive-dir backups/trust-history-signed-001 \
  --verification-public-key /secure/keys/trust-archive-public.pem \
  --trusted-key-id trust-backup-2026 --require-signature

iot-integrity-trust-archive restore --archive-dir backups/trust-history-signed-001 --postgres \
  --verification-public-key /secure/keys/trust-archive-public.pem \
  --trusted-key-id trust-backup-2026 --require-signature
```

آرشیو امضاشده بدون Public Key معتبر Restore نمی‌شود. Verify بدون کلید فقط وجود Signature را نشان می‌دهد و احراز اصالت نیست. Public Key مورداعتماد باید از کانالی مستقل از Bundle دریافت شود؛ امضا رمزنگاری/محرمانگی فایل یا حفاظت در برابر افشای کلید خصوصی را فراهم نمی‌کند. کلید خصوصی را در Git یا Archive قرار ندهید و فایل آن را با دسترسی محدود نگه دارید.

شرح محدودیت‌ها و آزمون‌ها: [راهنمای آرشیو Trust Calibration](TRUST_CALIBRATION_ARCHIVE_FA.md).

**توجه:** SHA-256 کنترل تغییر بایت است، نه امضای دیجیتال یا اثبات منشأ مستقل. امضای Ed25519 اختیاری است و فقط منشأ Manifest را با Trust Anchor مستقل اعتبارسنجی می‌کند؛ تازگی Backup در برابر Replay یک آرشیو قدیمی، Encryption، Off-site replication یا DR آزموده‌شده را جایگزین نمی‌کند. مدت نگه‌داری و حذف سوابق تا زمان تصویب سیاست قانونی/شواهدی مالک سامانه فعال نیست.

</div>
