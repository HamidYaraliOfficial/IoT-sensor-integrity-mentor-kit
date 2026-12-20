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
| Backup/Restore | کد/راهنمای اولیه موجود؛ آزمون پذیرش کامل باید تکمیل شود |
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

**نتیجه ممیزی:** SQLite مسیر پیش‌فرض محلی و PostgreSQL مسیر اختیاری با Integration Test واقعی CI است. مسیر پایهٔ HTTP ingestion→Redis Replay Guard→PostgreSQL نیز E2E آزموده شده است. Revisionهای incremental/downgrade کنترل‌شده، backup/restore، role security، performance tests و TimescaleDB همچنان تکمیل نشده‌اند.