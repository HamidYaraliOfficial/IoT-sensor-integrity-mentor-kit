<div dir="rtl" align="right">

# ممیزی مهندسی پایگاه داده — نسخه ۱٫۴

## وضعیت موجود

- SQLite مسیر اجرایی/آموزشی است و `SQLiteStore` برای initialize، health check و ذخیره DataFrame وجود دارد.
- Schema شامل دستگاه‌ها، حسگرها، اندازه‌گیری‌ها، سناریو/دیتاست، رخداد حمله و نتایج مرتبط است.
- کلید خارجی فعال و SQL پارامتری استفاده می‌شود.
- داده خام، برچسب رخداد و نتیجه تشخیص باید مستقل باقی بمانند.
- آداپتور `PostgresStore` با SQLAlchemy/psycopg، Schema مستقل و Integration Test روی PostgreSQL 16 اضافه شده است. Baseline Alembic برای SQLite/PostgreSQL با تست اجرای دوباره در CI نیز افزوده شده؛ Revisionهای افزایشی، policy downgrade و عملیات Production هنوز تکمیل نیستند.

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
| TimescaleDB hypertables | Incomplete |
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

**نتیجه ممیزی به‌روزشده:** SQLite مسیر پیش‌فرض محلی و PostgreSQL مسیر اختیاری با Integration Test واقعی CI است. مسیر HTTP→Redis Replay/Rate Limit→PostgreSQL و Backup/Verify/Restore PostgreSQL با pg_dump/pg_restore نیز دارای آزمون CI هستند. Revisionهای افزایشی بعد از 0002 و downgradeهای دامنه‌ای آینده، مدیریت نقش/Secret در محیط DBA، Backup encryption و Off-site retention، PITR/DR، performance tests و TimescaleDB همچنان تکمیل نشده‌اند.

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

