<div dir="rtl" align="right">

# راه‌اندازی صف مشترک و Worker پردازش برخط

این راهنما مسیر دریافت داده دستگاه تا Redis Streams و سپس تشخیص پایدار با PostgreSQL را توضیح می‌دهد. Redis لایه انتقال و صف‌بندی است؛ جدول‌های وضعیت و دفتر ثبت رخداد در PostgreSQL مرجع جلوگیری از پردازش دوباره هستند.

## ۱. پیش‌نیازها

- PostgreSQL با Migrationهای پروژه تا نسخه 0004 اجراشده؛
- حساب Runtime با مجوزهای تعریف‌شده در فایل postgresql_roles.sql؛
- Redis با پشتیبانی از Streams، Consumer Groups، Lua و XAUTOCLAIM؛
- نصب بسته با افزونه‌های api، database و auth-distributed؛
- کالیبراسیون سالم و تأییدشده برای تمام حسگرهای هر دستگاه.

## ۲. ثبت کالیبراسیون دستگاه

فایل JSON باید شناسه حسگرها را به آرایه نمونه‌های سالم نگاشت کند. مقدارها باید عددی، متناهی و حداقل به تعداد min_reference_samples باشند.

نمونه فایل calibration.json:

~~~json
{
  "temperature-01": [20.1, 20.2, 20.0, 20.3, 20.1],
  "pressure-01": [101.1, 101.2, 101.0, 101.3, 101.1]
}
~~~

تعداد نمونه در مثال بالا فقط برای نمایش قالب است؛ با مقدار پیش‌فرض OnlineDetectorConfig که ۳۰ نمونه است، برای هر حسگر باید حداقل ۳۰ مقدار سالم ارائه شود.

پس از تنظیم IOT_POSTGRES_URL و یکسان‌سازی IOT_ONLINE_DETECTOR_CONFIG_JSON در ثبت کالیبراسیون و تمام Workerها، فرمان زیر را اجرا کنید:

~~~bash
iot-integrity-online-register \
  --device-id device-01 \
  --calibration-json ./calibration/device-01.json \
  --initial-sequence 103
~~~

فرمان، شناسه Stream، Revision اولیه، حسگرهای ثبت‌شده و SHA-256 فایل کالیبراسیون را گزارش می‌کند. این فرمان Migration یا DDL اجرا نمی‌کند؛ پایگاه داده باید قبلاً توسط حساب مالک Schema مهاجرت داده شده باشد.

## ۳. فعال‌سازی صف در API

برای فعال‌سازی صف مشترک در اجرای معمول API، متغیر زیر را تنظیم کنید:

~~~bash
IOT_ONLINE_QUEUE_ENABLED=true
IOT_REDIS_URL=redis://redis-host:6379/0
IOT_POSTGRES_URL=postgresql+psycopg://...
~~~

تنظیمات اختیاری:

| متغیر | پیش‌فرض |
|---|---|
| IOT_ONLINE_STREAM_NAME | iot:online:events |
| IOT_ONLINE_CONSUMER_GROUP | iot-online-processors |
| IOT_ONLINE_DEAD_LETTER_STREAM | نام صف اصلی به‌علاوه :dead-letter |
| IOT_ONLINE_QUEUE_MAX_LENGTH | 100000 |
| IOT_ONLINE_DETECTOR_CONFIG_JSON | تنظیم پیش‌فرض OnlineDetectorConfig |

در صورت نیاز می‌توان به‌جای متغیر محیطی، نمونه RedisOnlineEventQueue را مستقیماً به پارامتر online_queue در create_app تزریق کرد. دو مسیر online_consumer محلی و online_queue مشترک را نمی‌توان هم‌زمان فعال کرد.

## ۴. اجرای Worker

هر Worker باید نام مصرف‌کننده یکتا داشته باشد:

~~~bash
iot-integrity-online-worker \
  --consumer-name worker-node-01 \
  --batch-size 32 \
  --min-idle-ms 30000 \
  --poll-block-ms 1000
~~~

برای راه‌اندازی چند Worker، همین فرمان را با consumer-name متفاوت روی هر میزبان اجرا کنید. همه Workerها باید به همان Redis Stream، Consumer Group، PostgreSQL و تنظیم Detector یکسان متصل باشند.

پارامتر min-idle-ms باید از بیشینه زمان معمول پردازش یک Batch بیشتر باشد؛ در غیر این صورت ممکن است پیام یک Worker سالم و کند، زودتر از موعد به Worker دیگری منتقل شود. با توقف Worker، پیام‌های ACK‌نشده در Pending Entries List می‌مانند و با XAUTOCLAIM قابل بازیابی‌اند.

## ۵. قرارداد تحویل و بازیابی

- API ابتدا Measurement و Security Audit را در PostgreSQL ثبت می‌کند و سپس رویداد را در Redis منتشر می‌کند.
- پاسخ موفق API شامل شناسه پیام‌های صف است؛ Worker مستقل تشخیص را انجام می‌دهد.
- تحویل Redis Streams در این طراحی at-least-once است؛ یعنی در Retry ممکن است یک رویداد بیش از یک بار تحویل شود.
- Worker پس از Commit موفق وضعیت Detector و Replay Ledger در PostgreSQL، پیام را ACK و از Stream حذف می‌کند.
- اگر Worker پس از Commit دیتابیس و پیش از ACK متوقف شود، پیام دوباره تحویل می‌شود. Replay Ledger نتیجه قبلی را برمی‌گرداند و Detector دوباره به‌روزرسانی نمی‌شود.
- رویدادی که از Sequence مورد انتظار جلوتر باشد در حالت Pending می‌ماند. پس از دریافت Sequence گمشده، Worker آن را دوباره امتحان می‌کند؛ پس از Restart نیز XAUTOCLAIM مسیر بازیابی را فراهم می‌کند.
- پیام‌هایی که قالب نامعتبر دارند یا با دفتر ثبت توالی تعارض دائمی دارند، به Dead-Letter Stream منتقل می‌شوند. این پیام‌ها باید برای بررسی اپراتور حفظ شوند.

## ۶. مرز تراکنش و Retry در API

ثبت Measurement/Audit در PostgreSQL و انتشار رویداد در Redis دو مرحله مستقل‌اند و در یک تراکنش توزیع‌شده مشترک نیستند. بنابراین اگر PostgreSQL موفق شود ولی Redis در میانه یک Batch در دسترس نباشد، API پاسخ موقت 429 یا 503 می‌دهد و داده ذخیره‌شده را حذف نمی‌کند. ارسال مجدد همان Batch می‌تواند رکورد خام تکراری در جدول شواهد ایجاد کند؛ این رفتار برای حفظ شواهد خام قابل مشاهده است. Replay Ledger از اجرای دوباره تغییر وضعیت Detector جلوگیری می‌کند، اما ادعای exactly-once برای ذخیره Measurement خام مطرح نیست.

برای محیطی که exactly-once انتشار یا حذف کامل رکورد خام تکراری لازم است، باید الگوی Transactional Outbox با ثبت Outbox در همان تراکنش Measurement/Audit و Dispatcher مستقل پیاده‌سازی شود. مسیر فعلی این تضمین را ارائه نمی‌کند.

## ۷. ظرفیت، پایش و عملیات

طول صف اصلی، شمار پیام‌های Pending، تعداد Dead-Letter، Sequence Gap، نرخ Duplicate، خطاهای Redis/PostgreSQL و زمان پردازش باید پایش شوند. ظرفیت صف، اندازه Batch و min-idle-ms را بر اساس تعداد دستگاه، نرخ نمونه‌برداری و زمان پردازش تنظیم کنید.

پیش از استقرار Production باید Redis ACL/TLS، persistence، replication/failover، backup، retention، alerting و آزمون بار/latency/throughput روی محیط هدف انجام شوند. CI با Redis 7 و PostgreSQL 16 رفتار نرم‌افزاری را تأیید می‌کند؛ این شواهد به‌تنهایی پذیرش Broker یا Gateway صنعتی نیست.

</div>