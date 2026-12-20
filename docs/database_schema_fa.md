<div dir="rtl" align="right">

# طراحی پایگاه داده و راه‌اندازی SQLite

## ۱. مسیرهای پایگاه داده

**SQLite:** مسیر مقدماتی و قابل حمل برای آموزش و آزمایش محلی. فایل Schema رسمی در `src/iot_sensor_integrity/database/schema.sql` نگهداری می‌شود.

**PostgreSQL:** آداپتور اختیاری `PostgresStore` با SQLAlchemy و psycopg در `src/iot_sensor_integrity/database/postgres_store.py` اضافه شده است. Schema مستقل `schema_postgres.sql` دارد و ثبت دستگاه، حسگر، سناریو، رخداد و اندازه‌گیری را در یک تراکنش انجام می‌دهد. Integration Test با PostgreSQL 16 در CI اجرا می‌شود. **TimescaleDB** و Hypertable هنوز فعال یا benchmark نشده‌اند.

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
export IOT_POSTGRES_URL='postgresql+psycopg://iot_app:CHANGE_ME@localhost:5432/iot_integrity'
```

**Windows PowerShell:**
```powershell
$env:IOT_POSTGRES_URL = "postgresql+psycopg://iot_app:CHANGE_ME@localhost:5432/iot_integrity"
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

**محدوده:** Schema و اتصال PostgreSQL اکنون عملیاتی/آزموده‌شده در CI هستند؛ Alembic Migration، backup/restore عملیاتی، نقش‌ها و least privilege، بار/throughput benchmark و TimescaleDB Hypertable هنوز انجام نشده‌اند.
## ۴. ذخیره تاریخچه پایش مدل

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

جدول `model_monitoring_snapshots`، نام/نسخه مدل، زمان UTC، sample count، anomaly rate، latency p50/p95، نرخ Missing هر ویژگی، PSI هر ویژگی، alerts و labelled metrics اختیاری را ذخیره می‌کند. JSON و مقادیر عددی پیش از Insert اعتبارسنجی می‌شوند؛ ثبت هر گزارش پارامتری و تراکنشی است.

**محدوده:** ذخیره Snapshot و شمارش تاریخچه در SQLite و PostgreSQL پیاده شده است؛ Scheduler، retention policy، تجمیع بازه‌ای، Alert Routing و اتصال Prometheus/OpenTelemetry هنوز باقی‌اند.

## ۵. راه‌اندازی SQLite

```bash
python -c "from iot_sensor_integrity.database import SQLiteStore; s=SQLiteStore(); s.initialize(); print(s.health_check())"
```

این فرمان فایل محلی دیتابیس را در مسیر پیش‌فرض `data/iot_integrity.sqlite3` می‌سازد. این فایل در Git نادیده گرفته می‌شود.

## ۶. Migration نسخه‌بندی‌شده با Alembic

نصب وابستگی‌های پایگاه داده شامل Alembic است:

```bash
pip install -e ".[database]"
```

از ریشه مخزن، برای ایجاد/ارتقای Schema:

```bash
alembic upgrade head
alembic current
```

این نسخه یک Baseline idempotent دارد: فایل `schema.sql` برای SQLite و `schema_postgres.sql` برای PostgreSQL اجرا می‌شود؛ هر دو از `CREATE TABLE/INDEX IF NOT EXISTS` استفاده می‌کنند. بنابراین اجرای آن روی دیتابیس خالی جداول را می‌سازد و روی دیتابیسی که قبلاً با `SQLiteStore.initialize()` یا `PostgresStore.initialize()` ساخته شده، داده‌های موجود را حذف نمی‌کند و Revision را ثبت می‌کند.

**نکته مهم:** Baseline نخستین عمداً downgrade مخرب ندارد، چون ممکن است روی دیتابیسی با داده قبلی اجرا شود. برای تست پاک‌سازی کامل، دیتابیس آزمایشی مستقل بسازید و آن را حذف کنید؛ روی دیتابیس عملیاتی `alembic downgrade base` اجرا نکنید. تغییرات Schema آینده باید با Revisionهای افزایشی و downgradeهای کنترل‌شده نوشته شوند.

CI، Migration را روی SQLite و یک Schema ایزوله در PostgreSQL 16 دو بار اجرا می‌کند و انتظار دارد اجرای دوم idempotent باشد و جدول `model_monitoring_snapshots` نیز حاضر بماند.

## ۷. پشتیبان‌گیری

```python
from iot_sensor_integrity.database import SQLiteStore

store = SQLiteStore("data/iot_integrity.sqlite3")
store.initialize()
backup_path = store.backup("backups/iot_integrity_backup.sqlite3")
print(backup_path)
```

## ۸. امنیت

از Query پارامتری استفاده کنید؛ Secret و رمز دیتابیس را در متغیر محیطی یا Secret Manager قرار دهید. حساب برنامه در پایگاه داده عملیاتی نباید دسترسی مدیر داشته باشد. Backup حساس باید رمزنگاری و سیاست نگهداری/حذف مشخص داشته باشد.

## ۹. محدودیت‌ها

- این Schema نسخه آموزشی و پایه است.
- Baseline نسخه‌بندی‌شده Alembic افزوده شده است؛ Revisionهای incremental آینده، schema diff و downgrade کنترل‌شده همچنان نیازمند توسعه‌اند.
- تست عملکرد و Query Plan روی داده حجیم انجام نشده است.
- PostgreSQL adapter و Integration/Migration CI روی PostgreSQL 16 وجود دارند؛ backup/restore، load benchmark و TimescaleDB هنوز باقی‌اند.

</div>
