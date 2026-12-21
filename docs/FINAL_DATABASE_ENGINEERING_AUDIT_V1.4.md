<div dir="rtl" align="right">

# ممیزی مهندسی پایگاه داده — نسخه ۱٫۴

## وضعیت موجود

- SQLite مسیر اجرایی/آموزشی است و `SQLiteStore` برای initialize، health check و ذخیره DataFrame وجود دارد.
- Schema شامل دستگاه‌ها، حسگرها، اندازه‌گیری‌ها، سناریو/دیتاست، رخداد حمله و نتایج مرتبط است.
- کلید خارجی فعال و SQL پارامتری استفاده می‌شود.
- داده خام، برچسب رخداد و نتیجه تشخیص باید مستقل باقی بمانند.
- آداپتور `PostgresStore` با SQLAlchemy/psycopg، Schema مستقل و Integration Test روی PostgreSQL 16 اضافه شده است. Alembic Baseline و Revision افزایشی 0002 با Upgrade/Downgrade/Re-upgrade آزموده شده‌اند؛ TimescaleDB Hypertable نیز به‌صورت opt-in و مستقل از API پایه پیاده و روی PostgreSQL 16.16 آزموده شده است.

## کنترل‌های انجام‌شده/قابل مشاهده

| کنترل | وضعیت |
|---|---|
| SQLite initialization | موجود و دارای تست واحد |
| Foreign Keys | در اتصال SQLite فعال می‌شوند |
| Parameterized SQL | در Store استفاده شده |
| UTC timestamps | قرارداد و schema مستند شده |
| Point/Event separation | مدل داده و مستندات جدا می‌کنند |
| Backup/Restore | SQLite Online Backup موجود؛ PostgreSQL custom backup/verify/restore با Manifest/SHA-256 و restore فقط به مقصد خالی پیاده شده؛ آزمون واقعی PostgreSQL 16 در CI افزوده شده است |
| PostgreSQL connector | Implemented; PostgreSQL 16 CI integration and transaction tests |
| TimescaleDB hypertables | Optional conversion implemented; TimescaleDB 2.32.1 / PostgreSQL 16.16 integration CI passed (15 tests); production activation, compression/retention/aggregates and workload benchmark pending |
| Alembic migrations | Baseline + incremental revision `0002_audit_event_time_idx` implemented; upgrade/downgrade/re-upgrade tested on SQLite and PostgreSQL 16 |
| Sensor ownership / immutable metadata | Tested in SQLite and PostgreSQL integration tests |
| HTTP → Redis → PostgreSQL persistence | Tested in E2E CI; duplicate Nonce is rejected |
| Concurrent ingestion/load benchmark | Incomplete |
| Access roles/production secrets | Owner/runtime split implemented and PostgreSQL 16 CI-tested; external Secret Manager/IAM operations pending |

## برنامه بستن شکاف‌ها

1. PostgreSQL 16 service در CI با هشت Integration Test شامل schema، insert, duplicate evidence، constraint rollback، sensor ownership و immutable metadata اجرا می‌شود.
2. تست درج دسته‌ای، حفظ رکوردهای Replay، Rollback تراکنش و مسیر HTTP→Redis→PostgreSQL اضافه شده؛ CRUD کامل برای همه repositories هنوز لازم است.
3. Baseline و Revision افزایشی 0002 برای ایندکس Audit ایجاد شده‌اند؛ تست Upgrade/Downgrade/Re-upgrade روی SQLite و PostgreSQL 16 موفق است؛ Revisionهای بعدی و rollbackهای دامنه‌ای هنوز لازم‌اند.
4. Backup/restore در هر دو مسیر آزمایش و checksum تأیید شود.
5. queryهای زمان‌محور روی sensor_id/event_time با حجم افزایشی benchmark شوند.
6. Retention، least privilege، credential rotation و audit ثبت شوند.

**نتیجه ممیزی به‌روزشده:** SQLite مسیر پیش‌فرض محلی و PostgreSQL مسیر اختیاری با Integration Test واقعی CI است. مسیر HTTP→Redis Replay/Rate Limit→PostgreSQL، Backup/Verify/Restore، تفکیک Role، Alembic 0002 و تبدیل opt-in TimescaleDB Hypertable در CI آزموده شده‌اند. Revisionهای دامنه‌ای بعدی، مدیریت Role/Secret در DBA، Backup encryption و Off-site retention، PITR/DR، Compression/Retention/Continuous Aggregate و performance tests میدانی همچنان تکمیل نشده‌اند.

## افزوده‌های Backup/Restore PostgreSQL

- `src/iot_sensor_integrity/database/maintenance.py`: سه عملیات Backup، Verify و Restore به‌صورت API و CLI.
- فرمت Archive از نوع PostgreSQL custom؛ انتشار فایل و Manifest بدون overwrite و با مجوز owner-only.
- Manifest شامل Database Name، اندازه، SHA-256 و زمان UTC؛ Verify علاوه بر مقایسه checksum، ساختار Archive را با `pg_restore --list` می‌خواند.
- URL و Password به‌عنوان آرگومان shell ارسال نمی‌شوند؛ Password از PGPASSFILE موقت mode-0600 در محیط Process به libpq داده می‌شود.
- Restore فقط پس از تطبیق دقیق نام مقصد و خالی بودن دیتابیس انجام می‌شود؛ Schemaهای سیستمی PostgreSQL نادیده گرفته می‌شوند. `--clean` و `--create` استفاده نمی‌شوند.
- در صورت شکست Restore، مقصد ممکن است نیمه‌پر باشد؛ پاک‌سازی خودکار انجام نمی‌شود و اپراتور باید مقصد را بازسازی کند.
- محدودیت‌ها: Backup encryption، ذخیره Off-site، امضای Manifest، retention، PITR/WAL و Disaster Recovery کامل در این مخزن ادعا نمی‌شوند.

## افزوده‌های تفکیک Role و DDL در PostgreSQL Production

- `src/iot_sensor_integrity/database/postgresql_roles.sql` دو نقش مستقل و غیرSuperuser ایجاد می‌کند: `iot_integrity_owner` برای مالکیت Schema و Migration و `iot_integrity_app` برای مسیر runtime.
- مجوز Runtime فقط شامل INSERTهای موردنیاز، SELECT محدود روی جدول‌هایی که Store می‌خواند، SELECT ستون `log_id` برای Audit و SELECT روی کلیدهای یکتای لازم برای `ON CONFLICT` است. UPDATE/DELETE/TRUNCATE/CREATE اعطا نمی‌شود. Default Privileges برای جدول‌های آینده فقط INSERT و برای Sequenceها USAGE/SELECT است.
- Alembic در `migrations/env.py` از `IOT_POSTGRES_MIGRATION_URL` استفاده می‌کند؛ برنامه در Production با `IOT_POSTGRES_URL` وصل می‌شود و دیگر Schema را خودکار ایجاد نمی‌کند.
- Health Check جدول‌های ضروری را بررسی می‌کند تا API با Schema ناقص وضعیت unhealthy بدهد. توسعه محلی همچنان Auto-initialize دارد.
- تست‌های واقعی PostgreSQL 16 مالکیت جدول، اجرای Alembic با Owner در دیتابیس مستقل، مجوزهای ستونی/کلیدی، default INSERT-only، درج Measurement/Event/Prediction/Audit با Runtime Role و رد SELECT/UPDATE/DDL غیرمجاز را بررسی می‌کنند.

**شاهد CI:** Python CI #50755797333 روی Commit `6f9641da964608914da6472ce3ae12376b799210850a70ba93936e9bb00c9602` سبز است؛ PostgreSQL Integration برابر ۱۸ passed و ۶ warnings؛ API/OIDC برابر ۵۳ passed و ۵ warnings؛ MQTT برابر ۲۳ passed؛ Redis برابر ۲ passed؛ Unit Test هر Python برابر ۲۰۷ passed و ۱۶ skipped. هر پنج Workflow سطح مخزن نیز موفق‌اند.

**محدودیت‌های باقی‌مانده:** خودکارسازی Secret/Password rotation، اتصال Secret Manager/KMS/Vault، IAM/federation سازمانی، نقش‌های مجزای read-only گزارش‌گیری، اجرای DBA روی Production، migrationهای افزایشی و downgrade، TimescaleDB، Backup encryption/off-site و DR/PITR هنوز جداگانه لازم‌اند.

## Revision افزایشی 0002 — ایندکس رویدادهای Audit

- شناسه کوتاه Alembic: `0002_audit_event_time_idx` (در محدوده ۳۲ کاراکتر PostgreSQL `alembic_version.version_num`).
- ایندکس: `idx_system_logs_event_time` روی `system_logs(event_type, occurred_at DESC)`.
- Revision از `CREATE INDEX IF NOT EXISTS` استفاده می‌کند و downgrade فقط همین ایندکس را حذف می‌کند؛ Baseline و داده‌های جدول دست‌نخورده باقی می‌مانند.
- Schemaهای SQLite و PostgreSQL برای نصب جدید با همین ایندکس هم‌تراز شده‌اند؛ Revision مستقل باعث می‌شود دیتابیس‌هایی که قبلاً روی 0001 بوده‌اند نیز آن را دریافت کنند.
- CI، ارتقا از 0001 به head، downgrade به 0001 و re-upgrade را روی SQLite و PostgreSQL 16 کنترل می‌کند.

**شاهد CI:** Python CI #50757649614 روی Commit `03b61ced9b78bf91330e9f3bf2436838e0b218aa13b676218a62819b22a3eeb4`؛ PostgreSQL Integration برابر ۲۰ passed و ۱۴ warnings؛ SQLite Migration در Unit suite موفق؛ Ruff در همه Jobها موفق. هر پنج Workflow سطح مخزن نیز سبز هستند.

## افزوده‌های TimescaleDB Hypertable اختیاری

- `src/iot_sensor_integrity/database/timescale.py` تابع `enable_sensor_measurements_hypertable` را ارائه می‌کند؛ `iot-integrity-db enable-timescale` فرمان عملیاتی مستقل آن است.
- فعال‌سازی خودکار نیست؛ DBA باید Extension را با preload/restart روی دیتابیس فعال کند. کد حداقل TimescaleDB 2.32.1 را برای PostgreSQL 16.16 الزام می‌کند.
- تبدیل فقط با نقش Owner/Migration، Backup معتبر با Manifest/SHA از همان دیتابیس و تأیید صریح نام مقصد انجام می‌شود.
- هرگونه Foreign Key ورودی به `sensor_measurements` موجب رد تبدیل می‌شود. کلید اصلی به `(measurement_id, event_time)` تغییر می‌کند تا ستون Partition در Unique Index لحاظ شود؛ Sequence حفظ می‌شود. این تغییر در تعاملات خارجی وابسته به یکتایی مستقل measurement_id باید پیش از فعال‌سازی بررسی شود.
- `create_hypertable` با `migrate_data => TRUE` در همان تراکنش اجرا می‌شود؛ خطا باعث Rollback می‌شود. اجرای دوبارهٔ فرمان وضعیت `already_enabled` را می‌دهد.
- تست CI با Image `timescale/timescaledb:2.32.1-pg16` و PostgreSQL 16.16، حفظ داده‌های قبلی، ایجاد Chunk، درج مجدد از مسیر PostgresStore، idempotency و رد FK ورودی را کنترل می‌کند.

**شاهد CI:** Python CI #50777292178 روی Commit `8b5e4ca480c9f193b3cba1ff2c878898415137dbb8765ca093aa5a07c7b9ac6f`؛ Timescale Integration برابر ۱۵ passed؛ PostgreSQL برابر ۲۰ passed؛ API برابر ۵۳ passed؛ MQTT برابر ۲۳ passed؛ Redis برابر ۲ passed؛ Unit Test هر Python برابر ۲۲۰ passed و ۱۷ skipped. هر پنج Workflow سطح مخزن نیز موفق‌اند.

**محدودیت‌ها:** این تست با سرویس موقت CI اجرا شده است؛ DBA هنوز آن را در Production فعال نکرده. Compression/Columnstore، Retention Policy، Continuous Aggregate، chunk interval tuning، benchmark حجیم، Backup encryption/Off-site و PITR/DR باقی هستند.

