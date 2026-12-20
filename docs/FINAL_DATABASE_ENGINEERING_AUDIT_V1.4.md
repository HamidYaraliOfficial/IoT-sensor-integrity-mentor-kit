<div dir="rtl" align="right">

# ممیزی مهندسی پایگاه داده — نسخه ۱٫۴

## وضعیت موجود

- SQLite مسیر اجرایی/آموزشی است و `SQLiteStore` برای initialize، health check و ذخیره DataFrame وجود دارد.
- Schema شامل دستگاه‌ها، حسگرها، اندازه‌گیری‌ها، سناریو/دیتاست، رخداد حمله و نتایج مرتبط است.
- کلید خارجی فعال و SQL پارامتری استفاده می‌شود.
- داده خام، برچسب رخداد و نتیجه تشخیص باید مستقل باقی بمانند.
- آداپتور `PostgresStore` با SQLAlchemy/psycopg، Schema مستقل و Integration Test روی PostgreSQL 16 اضافه شده است؛ migration و عملیات Production هنوز تکمیل نیستند.

## کنترل‌های انجام‌شده/قابل مشاهده

| کنترل | وضعیت |
|---|---|
| SQLite initialization | موجود و دارای تست واحد |
| Foreign Keys | در اتصال SQLite فعال می‌شوند |
| Parameterized SQL | در Store استفاده شده |
| UTC timestamps | قرارداد و schema مستند شده |
| Point/Event separation | مدل داده و مستندات جدا می‌کنند |
| Backup/Restore | کد/راهنمای اولیه موجود؛ آزمون پذیرش کامل باید تکمیل شود |
| PostgreSQL connector | Implemented; PostgreSQL 16 CI integration |
| TimescaleDB hypertables | Incomplete |
| Alembic migrations | Incomplete |
| Concurrent ingestion/load benchmark | Incomplete |
| Access roles/production secrets | Incomplete |

## برنامه بستن شکاف‌ها

1. PostgreSQL service در CI اضافه شده و تست Schema و درج داده روی PostgreSQL 16 اجرا می‌شود.
2. تست درج دسته‌ای، حفظ رکوردهای Replay و Rollback تراکنش اضافه شده؛ CRUD کامل برای همه repositories هنوز لازم است.
3. migration نسخه‌بندی‌شده و rollback test ایجاد شود.
4. Backup/restore در هر دو مسیر آزمایش و checksum تأیید شود.
5. queryهای زمان‌محور روی sensor_id/event_time با حجم افزایشی benchmark شوند.
6. Retention، least privilege، credential rotation و audit ثبت شوند.

**نتیجه ممیزی:** SQLite مسیر آموزشی محلی و PostgreSQL مسیر اختیاری با Integration Test واقعی CI است. PostgreSQL connector را می‌توان از نظر مسیر پایهٔ درج داده آزموده‌شده دانست؛ Alembic، backup/restore، role security، performance tests و TimescaleDB همچنان تکمیل نشده‌اند.