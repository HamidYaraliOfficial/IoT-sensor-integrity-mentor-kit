<div dir="rtl" align="right">

# طراحی پایگاه داده و راه‌اندازی SQLite

## ۱. مسیرهای پایگاه داده

**SQLite:** مسیر مقدماتی و قابل حمل برای آموزش و آزمایش محلی. فایل Schema رسمی در `src/iot_sensor_integrity/database/schema.sql` نگهداری می‌شود.

**PostgreSQL و TimescaleDB:** مسیر توسعه‌یافته برای چندکاربره‌شدن، هم‌زمانی بیشتر، نگهداری و تحلیل داده زمانی. در نسخه آغازین، مسیر PostgreSQL مستندات معماری دارد اما هنوز اتصال و تست یکپارچه آن تکمیل نشده است.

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

## ۳. قیود طراحی

- کلید خارجی فعال باشد.
- timestamp، received_at و event_time با UTC ذخیره شوند.
- شاخص ترکیبی روی sensor_id و event_time ایجاد شده است.
- Point Label و Event Label از هم جدا باشند.
- داده خام و خروجی تشخیص در جداول جدا ذخیره شوند.
- شناسه رکورد منشأ برای تحلیل Replay حفظ شود.
- در آزمایش Replay، رکورد بازپخش‌شده باید قابل ثبت بماند؛ تکرار source_record_id به‌تنهایی نباید مانع ثبت رخداد بازپخش شود.

## ۴. راه‌اندازی SQLite

```bash
python -c "from iot_sensor_integrity.database import SQLiteStore; s=SQLiteStore(); s.initialize(); print(s.health_check())"
```

این فرمان فایل محلی دیتابیس را در مسیر پیش‌فرض `data/iot_integrity.sqlite3` می‌سازد. این فایل در Git نادیده گرفته می‌شود.

## ۵. پشتیبان‌گیری

```python
from iot_sensor_integrity.database import SQLiteStore

store = SQLiteStore("data/iot_integrity.sqlite3")
store.initialize()
backup_path = store.backup("backups/iot_integrity_backup.sqlite3")
print(backup_path)
```

## ۶. امنیت

از Query پارامتری استفاده کنید؛ Secret و رمز دیتابیس را در متغیر محیطی یا Secret Manager قرار دهید. حساب برنامه در پایگاه داده عملیاتی نباید دسترسی مدیر داشته باشد. Backup حساس باید رمزنگاری و سیاست نگهداری/حذف مشخص داشته باشد.

## ۷. محدودیت‌ها

- این Schema نسخه آموزشی و پایه است.
- Migration versioned هنوز اضافه نشده است.
- تست عملکرد و Query Plan روی داده حجیم انجام نشده است.
- PostgreSQL/TimescaleDB هنوز نیازمند پیاده‌سازی و آزمون پذیرش مستقل است.

</div>
