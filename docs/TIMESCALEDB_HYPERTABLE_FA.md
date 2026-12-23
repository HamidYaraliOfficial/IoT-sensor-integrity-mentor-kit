<div dir="rtl" align="right">

# راهنمای فعال‌سازی اختیاری TimescaleDB برای اندازه‌گیری حسگرها

**نسخهٔ آزموده‌شده:** TimescaleDB 2.32.1 روی PostgreSQL 16.16  
**مسیر اجرا:** فقط فرمان مستقل DBA؛ خارج از Startup عادی API و خارج از Migration پایه Alembic.

## ۱. طراحی و مرز قابلیت

جدول \`public.sensor_measurements\` از ستون \`event_time\` برای زمان رویداد استفاده می‌کند. این راهنما آن را به یک Hypertable با پارتیشن زمانی تبدیل می‌کند تا دادهٔ اندازه‌گیری به Chunkهای زمان‌محور تقسیم شود.

این تبدیل عمداً اختیاری است؛ PostgreSQL معمولی بدون Extension همچنان مسیر پایه و پیش‌فرض پروژه است. اجرای \`alembic upgrade head\` یا راه‌اندازی API هیچ تبدیل TimescaleDB انجام نمی‌دهد.

### سازگاری نسخه

برای این استقرار PostgreSQL 16.16، حداقل نسخهٔ پذیرفته‌شده در کد \`TimescaleDB 2.32.1\` است. نسخهٔ 2.32.0 برای PostgreSQL 16.16 توصیه نمی‌شود؛ مشکل اجرای Jobهای Scheduler در این minor release در نسخهٔ 2.32.1 اصلاح شد.

منابع نسخه و سازگاری:
- [TimescaleDB 2.32.1 release notes](https://github.com/timescale/timescaledb/releases/tag/2.32.1)
- [TimescaleDB supported platforms](https://www.tigerdata.com/docs/get-started/timescaledb-supported-platforms)

## ۲. پیش‌نیازهای DBA

1. PostgreSQL 16.16 یا نسخهٔ سازگار نصب و در دسترس باشد.
2. بسته/ایمیج TimescaleDB حداقل 2.32.1 را نصب کنید.
3. \`timescaledb\` را به \`shared_preload_libraries\` اضافه و PostgreSQL را Restart کنید.
4. روی دیتابیس هدف، Extension را با حساب DBA فعال کنید:

\`\`\`sql
CREATE EXTENSION IF NOT EXISTS timescaledb;
SELECT extversion
FROM pg_catalog.pg_extension
WHERE extname = 'timescaledb';
\`\`\`

کد پروژه Extension را خودکار ایجاد نمی‌کند و به حساب Superuser نیاز پیدا نمی‌کند. اگر Extension موجود نباشد یا نسخهٔ آن کمتر از 2.32.1 باشد، فرمان تبدیل متوقف می‌شود.

## ۳. آماده‌سازی Schema و Role

ابتدا Baseline و Revisionهای Alembic را با نقش مالک اجرا کنید:

\`\`\`bash
export IOT_POSTGRES_MIGRATION_URL='postgresql+psycopg://iot_integrity_owner:REDACTED@db.example.internal:5432/iot_integrity?sslmode=verify-full'
pip install -e ".[database]"
alembic upgrade head
alembic current
\`\`\`

فایل Roleها باید قبلاً اجرا شده باشد تا \`iot_integrity_owner\` مالک جدول‌ها و Sequenceها باشد. راهنما: [PostgreSQL Least Privilege](POSTGRESQL_LEAST_PRIVILEGE_FA.md).

## ۴. ساخت Backup تازه و تأییدشده

تبدیل Schema و انتقال داده به Chunkها ممکن است زمان‌بر و قفل‌کننده باشد. پیش از اجرا، پنجرهٔ نگهداری انتخاب کنید، نوشتن دستگاه‌ها/Workerها را متوقف کنید و از همان دیتابیس Backup بگیرید.

\`\`\`bash
iot-integrity-db backup \\
  --database-url-env IOT_POSTGRES_MIGRATION_URL \\
  --destination backups/iot_integrity_before_timescale.dump
\`\`\`

فرمان بعدی علاوه بر بررسی SHA-256 و ساختار Archive، تطبیق نام دیتابیس در Manifest با مقصد را الزامی می‌کند. Backup را در مقصد امن خارج از همان میزبان نیز نگهداری کنید؛ ابزار این مخزن رمزنگاری یا Off-site replication را خودکار نمی‌کند.

## ۵. فعال‌سازی Hypertable

فرمان باید با نقش مالک/Migration اجرا شود، نه حساب runtime:

\`\`\`bash
iot-integrity-db enable-timescale \\
  --database-url-env IOT_POSTGRES_MIGRATION_URL \\
  --verified-backup backups/iot_integrity_before_timescale.dump \\
  --confirm-database iot_integrity \\
  --chunk-interval "7 days"
\`\`\`

پارامترهای مهم:

| پارامتر | رفتار |
|---|---|
| \`--verified-backup\` | مسیر Backup دارای Manifest و SHA-256؛ نام دیتابیس باید دقیقاً با مقصد برابر باشد |
| \`--confirm-database\` | نام دیتابیس باید دقیقاً با نام داخل URL اتصال برابر باشد |
| \`--database-url-env\` | پیش‌فرض \`IOT_POSTGRES_MIGRATION_URL\` |
| \`--chunk-interval\` | پیش‌فرض ۷ روز؛ بازه بر حسب ساعت یا روز، با حد مجاز اعتبارسنجی می‌شود |

فرمان این کنترل‌ها را اعمال می‌کند:

- وجود دیتابیس، جدول \`sensor_measurements\` و Extension سازگار TimescaleDB را بررسی می‌کند.
- اگر جدول قبلاً Hypertable باشد، بدون تغییر دوباره وضعیت \`already_enabled\` برمی‌گرداند.
- وجود Foreign Key ورودی به \`sensor_measurements\` را بررسی می‌کند؛ در صورت وجود، تبدیل را رد می‌کند تا مرجع‌های مبتنی بر \`measurement_id\` شکسته نشوند.
- Primary Key فعلی \`(measurement_id)\` را به \`(measurement_id, event_time)\` تبدیل می‌کند؛ ستون \`BIGSERIAL\` و Sequence آن حفظ می‌شوند.
- سپس جدول را با \`event_time\` به‌عنوان بُعد زمانی و \`migrate_data => TRUE\` تبدیل می‌کند.
- تغییر کلید و تبدیل Hypertable در یک تراکنش انجام می‌شود؛ خطا باعث Rollback همان تراکنش می‌شود.

## ۶. پیامد تغییر کلید اصلی

TimescaleDB برای Hypertable الزام می‌کند که هر Unique Index یا Primary Key تمام ستون‌های Partition را شامل شود. چون \`event_time\` ستون Partition است، کلید اصلی به \`(measurement_id, event_time)\` تغییر می‌کند.

Sequence مربوط به \`measurement_id\` حفظ می‌شود و درج‌های عادی PostgresStore همچنان شناسه‌های ترتیبی می‌گیرند؛ با این حال، دیتابیس دیگر یکتایی مستقل \`measurement_id\` را با یک Constraint جداگانه تضمین نمی‌کند. در نسخهٔ فعلی مخزن، جدول دیگری به \`measurement_id\` ارجاع نمی‌دهد و Store نیز برای خواندن Measurement به یکتایی سراسری این ستون وابسته نیست. سامانه‌های خارجی که روی یکتایی مستقل \`measurement_id\` یا Foreign Key به آن متکی‌اند، باید پیش از فعال‌سازی بازبینی شوند.

## ۷. بررسی نتیجه و اجرای API

پس از موفقیت:

\`\`\`sql
SELECT hypertable_schema, hypertable_name, num_dimensions
FROM timescaledb_information.hypertables
WHERE hypertable_schema = 'public'
  AND hypertable_name = 'sensor_measurements';

SELECT hypertable_schema, hypertable_name, COUNT(*) AS chunk_count
FROM timescaledb_information.chunks
WHERE hypertable_schema = 'public'
  AND hypertable_name = 'sensor_measurements'
GROUP BY hypertable_schema, hypertable_name;
\`\`\`

پس از تأیید، سرویس API را با حساب محدود runtime بالا بیاورید:

\`\`\`bash
export IOT_ENV=production
export IOT_POSTGRES_URL='postgresql+psycopg://iot_integrity_app:REDACTED@db.example.internal:5432/iot_integrity?sslmode=verify-full'
uvicorn iot_sensor_integrity.api.app:app --host 127.0.0.1 --port 8000
\`\`\`

\`PostgresStore\` همان نام جدول و قرارداد INSERT قبلی را استفاده می‌کند؛ بنابراین مسیر API تغییر نمی‌کند. آزمون واقعی CI این مسیر را پس از تبدیل نیز با درج دادهٔ جدید بررسی می‌کند.

## ۸. آزمون‌های CI و شواهد

Workflow مستقل \`timescale-integration\` از Image رسمی \`timescale/timescaledb:2.32.1-pg16\` استفاده می‌کند و PostgreSQL 16.16 را اجرا می‌کند. تست‌ها شامل موارد زیر هستند:

- ایجاد دیتابیس مجزا و نصب Extension؛
- ذخیرهٔ Measurement قبل از تبدیل و Backup custom-format؛
- رد نام دیتابیس تأییدنشده؛
- تبدیل جدول و حفظ ردیف‌های قبلی؛
- بررسی Primary Key مرکب و ثبت Hypertable در Metadata؛
- اجرای دوبارهٔ فرمان و پاسخ \`already_enabled\`؛
- درج Batch جدید با همان \`PostgresStore\` و بررسی تعداد Chunkها؛
- رد تبدیل در حضور Foreign Key ورودی و حفظ Primary Key قبلی.

**شاهد CI:** Python CI #50777292178 روی Commit \`8b5e4ca480c9f193b3cba1ff2c878898415137dbb8765ca093aa5a07c7b9ac6f\` موفق شد؛ Timescale Integration برابر ۱۵ passed، PostgreSQL Integration برابر ۲۰ passed، API برابر ۵۳ passed، MQTT برابر ۲۳ passed، Redis برابر ۲ passed و Unit Testهای Python 3.11/3.12 هرکدام ۲۲۰ passed و ۱۷ skipped داشتند. Ruff در تمام Jobها موفق بود.

## ۹. محدودیت‌های باقی‌مانده

- فعال‌سازی TimescaleDB روی دیتابیس واقعی توسط DBA انجام نشده؛ CI فقط سرویس موقت دارد.
- پنجرهٔ نگهداری و توقف نوشتن دستگاه‌ها/Workerها در زمان انتقال داده باید در Runbook استقرار تنظیم شود.
- Chunk Interval پیش‌فرض ۷ روز است و باید بر اساس نرخ تولید، اندازهٔ Chunk، حافظه و الگوی Query واقعی تنظیم شود.
- Compression/Columnstore، Retention Policy، Continuous Aggregate، سیاست نگهداری Chunk و Benchmark حجیم هنوز پیکربندی نشده‌اند.
- Backup encryption، Off-site replication، PITR/WAL و Disaster Recovery/RPO/RTO همچنان به زیرساخت عملیاتی جداگانه نیاز دارند.
- این تبدیل، جایگزین آزمون بار، تست Gateway/HIL و اعتبارسنجی رفتار روی دادهٔ واقعی نیست.

</div>
