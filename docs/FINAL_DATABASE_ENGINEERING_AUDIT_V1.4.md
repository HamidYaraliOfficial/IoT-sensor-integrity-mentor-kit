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
| Alembic migrations | Baseline implemented; incremental revisions pending |
| Sensor ownership / immutable metadata | Tested in SQLite and PostgreSQL integration tests |
| HTTP → Redis → PostgreSQL persistence | Tested in E2E CI; duplicate Nonce is rejected |
| Concurrent ingestion/load benchmark | Incomplete |
| Access roles/production secrets | Incomplete |

## برنامه بستن شکاف‌ها

1. PostgreSQL 16 service در CI با هشت Integration Test شامل schema، insert, duplicate evidence، constraint rollback، sensor ownership و immutable metadata اجرا می‌شود.
2. تست درج دسته‌ای، حفظ رکوردهای Replay، Rollback تراکنش و مسیر HTTP→Redis→PostgreSQL اضافه شده؛ CRUD کامل برای همه repositories هنوز لازم است.
3. migration نسخه‌بندی‌شده و rollback test ایجاد شود.
4. Backup/restore در هر دو مسیر آزمایش و checksum تأیید شود.
5. queryهای زمان‌محور روی sensor_id/event_time با حجم افزایشی benchmark شوند.
6. Retention، least privilege، credential rotation و audit ثبت شوند.

**نتیجه ممیزی به‌روزشده:** SQLite مسیر پیش‌فرض محلی و PostgreSQL مسیر اختیاری با Integration Test واقعی CI است. مسیر HTTP→Redis Replay/Rate Limit→PostgreSQL و Backup/Verify/Restore PostgreSQL با pg_dump/pg_restore نیز دارای آزمون CI هستند. Revisionهای incremental/downgrade کنترل‌شده، role/least-privilege عملیاتی، Backup encryption و Off-site retention، PITR/DR، performance tests و TimescaleDB همچنان تکمیل نشده‌اند.

## افزوده‌های Backup/Restore PostgreSQL

- `src/iot_sensor_integrity/database/maintenance.py`: سه عملیات Backup، Verify و Restore به‌صورت API و CLI.
- فرمت Archive از نوع PostgreSQL custom؛ انتشار فایل و Manifest بدون overwrite و با مجوز owner-only.
- Manifest شامل Database Name، اندازه، SHA-256 و زمان UTC؛ Verify علاوه بر مقایسه checksum، ساختار Archive را با `pg_restore --list` می‌خواند.
- URL و Password به‌عنوان آرگومان shell ارسال نمی‌شوند؛ Password از PGPASSFILE موقت mode-0600 در محیط Process به libpq داده می‌شود.
- Restore فقط پس از تطبیق دقیق نام مقصد و خالی بودن دیتابیس انجام می‌شود؛ Schemaهای سیستمی PostgreSQL نادیده گرفته می‌شوند. `--clean` و `--create` استفاده نمی‌شوند.
- در صورت شکست Restore، مقصد ممکن است نیمه‌پر باشد؛ پاک‌سازی خودکار انجام نمی‌شود و اپراتور باید مقصد را بازسازی کند.
- محدودیت‌ها: Backup encryption، ذخیره Off-site، امضای Manifest، retention، PITR/WAL و Disaster Recovery کامل در این مخزن ادعا نمی‌شوند.

