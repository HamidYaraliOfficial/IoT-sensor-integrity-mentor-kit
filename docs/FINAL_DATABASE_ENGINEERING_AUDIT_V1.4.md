<div dir="rtl" align="right">

# ممیزی مهندسی پایگاه داده — نسخه ۱٫۴

## وضعیت موجود

- SQLite مسیر اجرایی/آموزشی است و `SQLiteStore` برای initialize، health check و ذخیره DataFrame وجود دارد.
- Schema شامل دستگاه‌ها، حسگرها، اندازه‌گیری‌ها، سناریو/دیتاست، رخداد حمله و نتایج مرتبط است.
- کلید خارجی فعال و SQL پارامتری استفاده می‌شود.
- داده خام، برچسب رخداد و نتیجه تشخیص باید مستقل باقی بمانند.
- PostgreSQL Schema اولیه در مستندات وجود دارد؛ connector و integration test عملیاتی تکمیل نشده است.

## کنترل‌های انجام‌شده/قابل مشاهده

| کنترل | وضعیت |
|---|---|
| SQLite initialization | موجود و دارای تست واحد |
| Foreign Keys | در اتصال SQLite فعال می‌شوند |
| Parameterized SQL | در Store استفاده شده |
| UTC timestamps | قرارداد و schema مستند شده |
| Point/Event separation | مدل داده و مستندات جدا می‌کنند |
| Backup/Restore | کد/راهنمای اولیه موجود؛ آزمون پذیرش کامل باید تکمیل شود |
| PostgreSQL connector | Incomplete |
| TimescaleDB hypertables | Incomplete |
| Alembic migrations | Incomplete |
| Concurrent ingestion/load benchmark | Incomplete |
| Access roles/production secrets | Incomplete |

## برنامه بستن شکاف‌ها

1. یک PostgreSQL service در CI اضافه و schema را روی آن اجرا کنید.
2. CRUD و transaction tests برای تمام repositories اضافه شوند.
3. migration نسخه‌بندی‌شده و rollback test ایجاد شود.
4. Backup/restore در هر دو مسیر آزمایش و checksum تأیید شود.
5. queryهای زمان‌محور روی sensor_id/event_time با حجم افزایشی benchmark شوند.
6. Retention، least privilege، credential rotation و audit ثبت شوند.

**نتیجه ممیزی:** SQLite برای نمونه آموزشی قابل استفاده است؛ PostgreSQL/TimescaleDB را تا پیش از اجرای integration و performance tests نباید تکمیل‌شده معرفی کرد.