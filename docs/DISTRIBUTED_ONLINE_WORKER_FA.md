<div dir="rtl" align="right">

# راه‌اندازی پردازش برخط با Transactional Outbox و Redis Streams

این راهنما مسیر کامل دریافت اندازه‌گیری احرازشده، ثبت اتمیک داده و Audit، انتشار قابل‌بازیابی در Redis و اجرای تشخیص برخط را توضیح می‌دهد.

## ۱. معماری و مرز مسئولیت‌ها

مسیر نهایی چهار مرحله دارد:

1. **API احرازشده:** بدنه خام درخواست با HMAC بررسی می‌شود؛ هویت دستگاه، Nonce، محدودیت نرخ، Schema، واحدها و فیلدهای مجاز کنترل می‌شوند.
2. **تراکنش PostgreSQL:** اندازه‌گیری‌ها، Security Audit و رکوردهای online_event_outbox در یک تراکنش واحد ثبت می‌شوند.
3. **Outbox Dispatcher:** Worker مستقل رکوردهای Outbox را Lease می‌کند، با XADD در Redis Streams منتشر می‌کند و پس از موفقیت انتشار، وضعیت رکورد را published می‌کند.
4. **Detection Consumer:** همان Worker یا Workerهای دیگر پیام Redis را با Consumer Group دریافت می‌کنند، OnlineStreamProcessor را اجرا می‌کنند و پس از Commit وضعیت Detector و Replay Ledger پیام را ACK می‌کنند.

API برای ثبت موفق به اتصال لحظه‌ای Redis احتیاج ندارد. پاسخ 201 با وضعیت outbox_committed به معنی ثبت اتمیک Measurement، Audit و Outbox در PostgreSQL است؛ نه تکمیل تشخیص یا ACK در Redis.

## ۲. پیش‌نیازها و Migration

- PostgreSQL با Migration تا `0006_model_artifact_digest` (شامل Outbox و lineage هش مدل در Snapshotهای پایش)؛
- حساب مجزای Schema Owner برای اجرای Alembic؛
- Runtime Role با حداقل مجوزهای تعریف‌شده در postgresql_roles.sql؛
- Redis 7 یا نسخه سازگار، با Streams، Consumer Groups، Lua و XAUTOCLAIM؛
- نصب افزونه‌های api، database و auth-distributed؛
- Calibration سالم و تأییدشده برای تمام حسگرهای هر دستگاه.

در محیط Production ابتدا با حساب مالک Schema اجرا کنید:

~~~bash
export IOT_POSTGRES_MIGRATION_URL='postgresql+psycopg://migration-owner:...@db-host/iot?sslmode=verify-full'
alembic upgrade head
~~~

سپس مجوزهای Runtime را با حساب Administrator طبق سیاست سازمان اعمال کنید:

~~~bash
psql "$IOT_POSTGRES_ADMIN_URL" \
  --no-psqlrc --set ON_ERROR_STOP=1 \
  --file src/iot_sensor_integrity/database/postgresql_roles.sql
~~~

API و Worker عملیاتی باید از IOT_POSTGRES_URL با Runtime Role استفاده کنند، نه از حساب Migration/Owner. Runtime Role مجوز DDL یا حذف Measurement ندارد. عملیات پاک‌سازی Outbox یک دستور نگهداری مجزا است و در بخش ۸ آمده است.

## ۳. ثبت Calibration دستگاه

فایل JSON باید شناسه حسگرها را به آرایه‌ای از مقادیر سالم، عددی و متناهی نگاشت کند:

~~~json
{
  "temperature-01": [20.1, 20.2, 20.0, 20.3, 20.1],
  "pressure-01": [101.1, 101.2, 101.0, 101.3, 101.1]
}
~~~

مثال بالا فقط قالب را نشان می‌دهد. با مقدار پیش‌فرض OnlineDetectorConfig یعنی min_reference_samples=30، برای هر حسگر حداقل ۳۰ نمونه سالم لازم است. از داده‌ای که سلامت آن تأیید نشده یا شامل حمله است برای Calibration استفاده نکنید.

تنظیم Detector باید بین API/ثبت Calibration/تمام Workerها یکسان باشد. پس از تنظیم IOT_POSTGRES_URL و در صورت نیاز IOT_ONLINE_DETECTOR_CONFIG_JSON، دستگاه را ثبت کنید:

~~~bash
iot-integrity-online-register \
  --device-id device-01 \
  --calibration-json ./calibration/device-01.json \
  --initial-sequence 103
~~~

فرمان، Stream ID، Revision اولیه، فهرست حسگرها و SHA-256 فایل Calibration را گزارش می‌کند. این فرمان Migration یا DDL اجرا نمی‌کند.

## ۴. فعال‌سازی Outbox در API

متغیرهای محیطی نمونه:

~~~bash
IOT_ENV=production
IOT_POSTGRES_URL='postgresql+psycopg://runtime:...@db-host/iot?sslmode=verify-full'
IOT_REDIS_URL='rediss://...'
IOT_ONLINE_QUEUE_ENABLED=true
IOT_ONLINE_STREAM_NAME='iot:online:events'
IOT_ONLINE_CONSUMER_GROUP='iot-online-processors'
IOT_ONLINE_QUEUE_MAX_LENGTH=100000
~~~

IOT_ONLINE_QUEUE_ENABLED یک گزینه صریح است. API در زمان راه‌اندازی وجود URL مربوط به Redis و تنظیمات صف را اعتبارسنجی می‌کند، ولی به Redis متصل نمی‌شود و رویداد را مستقیماً منتشر نمی‌کند.

وقتی یک Batch معتبر دریافت شد، API هر اندازه‌گیری را به یک Envelope با Outbox ID یکتا تبدیل می‌کند و store_dataframe را با outbox_events صدا می‌زند. در SQLite و PostgreSQL، Measurement، Security Audit و تمام Outbox Envelopeهای همان Batch در یک تراکنش ذخیره می‌شوند. اگر هر بخش از درج شکست بخورد، تراکنش Rollback می‌شود و API پاسخ موفق نمی‌دهد.

پاسخ موفق نمونه شامل این بخش است:

~~~json
{
  "status": "accepted",
  "online_queue": {
    "status": "outbox_committed",
    "outbox_ids": ["..."]
  }
}
~~~

outbox_committed را با processed اشتباه نگیرید. تشخیص در Worker انجام می‌شود. در حالت معمول، API فقط پس از Commit پایدار در PostgreSQL پاسخ 201 می‌دهد.

## ۵. اجرای Worker و تنظیمات

Worker مستقل هم Outbox را به Redis منتشر می‌کند و هم پیام‌های Redis را برای تشخیص پردازش می‌کند:

~~~bash
IOT_POSTGRES_URL='postgresql+psycopg://runtime:...@db-host/iot?sslmode=verify-full' \
IOT_REDIS_URL='rediss://...' \
iot-integrity-online-worker \
  --consumer-name worker-node-01 \
  --batch-size 32 \
  --min-idle-ms 30000 \
  --poll-block-ms 1000
~~~

برای Workerهای بیشتر، --consumer-name یکتا تعیین کنید. همه Workerها باید به همان PostgreSQL، Redis Stream، Consumer Group و تنظیم Detector متصل باشند.

| متغیر | پیش‌فرض | کاربرد |
|---|---:|---|
| IOT_ONLINE_STREAM_NAME | iot:online:events | نام Redis Stream |
| IOT_ONLINE_CONSUMER_GROUP | iot-online-processors | گروه مصرف‌کنندگان |
| IOT_ONLINE_DEAD_LETTER_STREAM | پسوند :dead-letter | Stream رخدادهای غیرقابل‌پردازش |
| IOT_ONLINE_QUEUE_MAX_LENGTH | 100000 | سقف طول صف اصلی |
| IOT_ONLINE_OUTBOX_BATCH_SIZE | مقدار --batch-size | تعداد Outboxهای Lease‌شده در هر دور |
| IOT_ONLINE_OUTBOX_LEASE_SECONDS | 60 | مدت Lease هر Outbox |
| IOT_ONLINE_WORKER_MIN_IDLE_MS | 30000 | حداقل عمر Pending پیش از XAUTOCLAIM |
| IOT_ONLINE_POLL_BLOCK_MS | 1000 | زمان انتظار خواندن Redis |
| IOT_ONLINE_DETECTOR_CONFIG_JSON | تنظیم پیش‌فرض | پیکربندی مشترک Detector |

min-idle-ms را از بیشینه زمان معمول پردازش یک Batch بزرگ‌تر انتخاب کنید؛ مقدار کوچک می‌تواند پیام Worker سالم و کند را زودتر از موعد به Worker دیگر منتقل کند.

## ۶. وضعیت‌های Outbox، Lease و بازیابی

هر Outbox یکی از سه وضعیت را دارد:

- pending: آماده انتشار یا آماده Retry؛
- leased: موقتاً در اختیار یک Dispatcher با مالک و زمان انقضا؛
- published: انتشار Redis موفق بوده و Dispatcher وضعیت را ثبت کرده است.

PostgreSQL از FOR UPDATE SKIP LOCKED و SQLite از تراکنش انحصاری برای Lease استفاده می‌کنند. پس از انقضای Lease، Worker دیگر می‌تواند همان Outbox را Claim کند. اگر XADD خطا دهد، Dispatcher Lease را آزاد می‌کند تا ردیف دوباره pending شود. اگر Worker بعد از XADD و قبل از ثبت published متوقف شود، ممکن است پیام دوباره منتشر شود؛ این طراحی عمداً at-least-once است.

پس از انتشار در Redis، Detection Consumer از Consumer Group استفاده می‌کند. پیام پس از Commit State و Replay Ledger در PostgreSQL ACK می‌شود. اگر پردازه بعد از Commit و قبل از ACK متوقف شود، Redis پیام را دوباره تحویل می‌دهد؛ Replay Ledger از اجرای مجدد انتقال State آشکارساز جلوگیری می‌کند.

Sequence Gap در مرحله تشخیص Pending می‌ماند. وقتی Sequence گمشده رسید، Worker پیام معوق را دوباره امتحان می‌کند. XAUTOCLAIM بازیابی Pendingهای Worker متوقف‌شده را نیز فراهم می‌کند.

پیام‌های دائماً نامعتبر یا متعارض به Dead-Letter Stream منتقل می‌شوند. انتقال Dead-Letter ابتدا پیام را در DLQ ثبت می‌کند و فقط پس از موفقیت آن، پیام اصلی را ACK می‌کند. اگر انتشار DLQ شکست بخورد، پیام اصلی Pending می‌ماند.

## ۷. تضمین اتمیک و مرز exactly-once

در این نسخه، Measurement + Security Audit + Outbox در یک تراکنش PostgreSQL ثبت می‌شوند. در نتیجه قطع Redis پس از دریافت API باعث از بین رفتن پیام قابل انتشار نمی‌شود؛ Outbox در پایگاه داده باقی می‌ماند و Worker پس از بازگشت Redis آن را منتشر می‌کند.

انتشار Outbox به Redis و ثبت وضعیت published در PostgreSQL دو سامانه جدا هستند؛ بنابراین ممکن است Redis یک پیام را بیش از یک بار دریافت کند. Replay Ledger از تغییر مجدد State Detector جلوگیری می‌کند، اما این پروژه ادعای exactly-once برای انتقال Redis یا جلوگیری مطلق از تکرار رکورد خام Measurement ندارد. اگر کلاینت پس از Commit پاسخ را از دست بدهد و با Nonce جدید درخواست جدیدی بفرستد، رکورد خام تکراری ممکن است باقی بماند؛ Sequence/Source Record Ledger از پیشروی دوباره Detector جلوگیری می‌کند.

اگر تراکنش پایگاه داده قبل از موفقیت رد شود، API خطای موقت می‌دهد و Nonce معتبر همان تحویل را برای Retry آزاد می‌کند. پس از Commit پایدار Outbox، Nonce آزاد نمی‌شود.

## ۸. نگهداری و پاک‌سازی Outbox

Outboxهای pending و leased را به‌صورت زمان‌بندی‌شده حذف نکنید؛ این ردیف‌ها پیام‌های تحویل‌نشده یا در حال پردازش را نگه می‌دارند. فقط ردیف‌های published که از بازه نگهداری مورد تأیید سازمان قدیمی‌ترند قابل پاک‌سازی‌اند.

Runtime Role عمداً مجوز DELETE ندارد. فرمان نگهداری باید به‌صورت One-shot با حساب مجزای Owner/Migration اجرا شود:

~~~bash
IOT_POSTGRES_MIGRATION_URL='postgresql+psycopg://migration-owner:...@db-host/iot?sslmode=verify-full' \
iot-integrity-online-outbox-prune --retention-days 30
~~~

--retention-days اجباری است و باید بر اساس نیاز Audit، قوانین نگهداری و سیاست Backup سازمان تعیین شود. فرمان فقط Outboxهای published قدیمی‌تر از Cutoff را حذف می‌کند و تعداد ردیف‌های حذف‌شده و Cutoff UTC را گزارش می‌دهد. این فرمان به‌صورت خودکار زمان‌بندی نمی‌شود؛ آن را در Job نگهداری کنترل‌شده اجرا کنید.

## ۹. پایش عملیاتی صف و Outbox

فرمان `iot-integrity-online-status` یک Snapshot فقط‌خواندنی از سه بخش می‌گیرد: شمار Outbox در PostgreSQL، وضعیت Stream/Consumer Group و شمار DLQ در Redis. این فرمان با نقش Runtime اجرا می‌شود و به مجوز حذف، Migration یا تغییر payload نیاز ندارد.

پیش‌نیازها: نصب Extraهای `database` و `auth-distributed`، تنظیم `IOT_POSTGRES_URL` با Runtime Role و `IOT_REDIS_URL` با مجوزهای خواندن لازم برای `PING`، `XLEN`، `XPENDING` و `XINFO GROUPS`.

نمونه اجرا:

~~~bash
IOT_POSTGRES_URL='postgresql+psycopg://runtime:...@db-host/iot?sslmode=verify-full' \
IOT_REDIS_URL='rediss://...' \
iot-integrity-online-status \
  --max-outbox-pending 500 \
  --max-outbox-leased 200 \
  --max-outbox-oldest-age-seconds 300 \
  --max-outbox-expired-leases 0 \
  --max-redis-pending 500 \
  --max-dead-letter 0
~~~

اعداد این مثال صرفاً نمونه‌اند و حد عملیاتی پیشنهادی نیستند؛ آستانه‌ها باید از SLO، نرخ ورودی، ظرفیت پایگاه داده/Redis و دوره مجاز بازیابی همان استقرار استخراج شوند. هر آستانه اختیاری است؛ اگر تعیین نشود، فرمان مقدار آن شاخص را فقط گزارش می‌کند و درباره ظرفیت آن قضاوت نمی‌کند. برای سن Pending، اگر Outbox معطلی وجود نداشته باشد مقدار JSON برابر `null` است و آن Threshold نقض محسوب نمی‌شود. Lease منقضی‌شده در شمار جداگانه گزارش می‌شود؛ Worker Dispatcher آن را در دور بعدی قابل Claim مجدد می‌کند.

خروجی JSON شامل موارد زیر است:

- Outbox: تعداد `pending`، `leased`، `published` و مجموع؛ سن قدیمی‌ترین ردیف Pending و Leased بر حسب ثانیه؛ تعداد Leaseهایی که مهلتشان منقضی شده است.
- Redis Stream: طول Stream اصلی، تعداد Pending، کمینه/بیشینه شناسه Pending، تفکیک Pending بر اساس Consumer، Lag گروه در صورت پشتیبانی سرور و سقف ظرفیت.
- Dead-Letter: تعداد پیام‌های نگهداری‌شده در Stream مربوط به DLQ.
- آستانه‌های ارسال‌شده و فهرست نقض‌ها با مقدار واقعی و حد تعیین‌شده.

وضعیت خروجی `connected` است اگر اتصال‌ها برقرار باشند و هیچ Threshold ارسال نشده باشد؛ `healthy` یعنی آستانه‌های پیکربندی‌شده رعایت شده‌اند؛ `degraded` یعنی حدی رد شده یا Consumer Group مورد انتظار وجود ندارد. کد خروج ۰ برای connected/healthy و ۲ برای degraded است. خطای اتصال یا خطای پایگاه داده نیز با خروج غیرصفر و خطای اجرایی گزارش می‌شود.

فرمان پیام‌ها را نمی‌خواند، ACK نمی‌کند، Consumer Group جدید نمی‌سازد و داده‌ای را حذف نمی‌کند. برای پایش پیوسته، آن را در Job زمان‌بندی‌شده اجرا و کد خروج/JSON را به سیستم مانیتورینگ سازمان منتقل کنید؛ این ابزار به‌تنهایی سرویس ارسال ایمیل، پیامک یا SIEM نیست. در دوره استقرار اولیه، نبود Consumer Group نیز degraded محسوب می‌شود تا پردازشگری که راه‌اندازی نشده پنهان نماند.

## ۱۰. اتصال به Prometheus

برای Scrape پیوسته، Exporter جداگانهٔ زیر را اجرا کنید. وابستگی‌های پایگاه داده و Redis باید نصب باشند:

~~~bash
pip install -e ".[database,auth-distributed]"
export IOT_POSTGRES_URL='postgresql+psycopg://runtime:...@db-host/iot?sslmode=verify-full'
export IOT_REDIS_URL='rediss://...'
export IOT_METRICS_BIND_HOST='127.0.0.1'
export IOT_METRICS_PORT=9108
export IOT_METRICS_REFRESH_SECONDS=15
iot-integrity-online-exporter
~~~

Bind پیش‌فرض فقط روی Loopback است. برای دسترسی Prometheus روی همان میزبان، Target را به `127.0.0.1:9108` تنظیم کنید. اگر لازم است روی Interface غیرمحلی Bind کنید، متغیر `IOT_METRICS_BEARER_TOKEN` الزامی است و باید حداقل ۳۲ نویسهٔ تصادفی داشته باشد. Token را در فایل پیکربندی عمومی، command-line argument یا Log قرار ندهید.

نمونه پیکربندی Prometheus برای Scrape محلی:

~~~yaml
scrape_configs:
  - job_name: iot-online-pipeline
    scrape_interval: 15s
    metrics_path: /metrics
    static_configs:
      - targets: ["127.0.0.1:9108"]
~~~

اگر Prometheus روی میزبان دیگری است، Exporter را پشت Reverse Proxy با TLS و کنترل دسترسی اجرا کنید یا آن را به شبکهٔ خصوصی محدود کنید. Bearer Token به‌تنهایی محرمانگی/رمزنگاری مسیر HTTP را فراهم نمی‌کند. از انتشار مستقیم پورت روی اینترنت خودداری کنید. در محیط غیرمحلی، Prometheus باید هدر `Authorization: Bearer ...` را از Secret Store خودش بفرستد؛ Token داخل فایل نسخه‌بندی‌شدهٔ مخزن قرار نمی‌گیرد.

Endpointهای HTTP:

- `GET /metrics`: خروجی استاندارد Prometheus text exposition نسخه 0.0.4؛ فقط برچسب‌های ثابت مانند state دارد و شناسه دستگاه/حسگر یا اطلاعات اتصال را منتشر نمی‌کند.
- `GET /healthz`: کد 200 بعد از جمع‌آوری موفق و کد 503 در صورت شکست آخرین جمع‌آوری.
- سایر مسیرها: 404؛ نبود/نامعتبر بودن Bearer Token در حالت احراز‌شده: 401.

متریک‌های اصلی شامل تعداد Outbox به تفکیک state، سن قدیمی‌ترین Pending/Leased، Lease منقضی، طول Stream، تعداد Pending، Consumer lag/count در صورت پشتیبانی Redis، تعداد DLQ و سقف طول صف هستند. علاوه بر آن، آخرین Snapshot پایدارشدهٔ هر `model_name@model_version` نیز صادر می‌شود: Sample Count، Anomaly Rate، p50/p95 Latency، Age Snapshot، Mean Missing Rate، Maximum PSI، تعداد Alert، Alert Count به تفکیک دسته‌های ثابت و معیارهای برچسب‌دار منتخب مانند Precision/Recall/F1 در صورت وجود Ground Truth. `iot_online_exporter_scrape_success` شکست/موفقیت آخرین Poll را نشان می‌دهد و `iot_online_exporter_last_success_timestamp_seconds` زمان آخرین Poll موفق را نگه می‌دارد. شکست Poll باعث پاک‌شدن Snapshot سالم قبلی نمی‌شود، اما Scrape success به صفر و Health به 503 می‌رود تا داده قدیمی به‌عنوان داده تازه تفسیر نشود.

این Exporter Pushgateway، Alertmanager، SIEM، داشبورد آماده یا تنظیمات TLS را نصب/پیکربندی نمی‌کند. تعریف Rule، آستانه و Alert routing با SLO و سیاست سازمان انجام می‌شود.

Exporter برای هر زوج مدل/نسخه فقط آخرین گزارش ذخیره‌شده را می‌خواند؛ اجرای دوبارهٔ ModelMonitor یا تولید Snapshot جدید بر عهدهٔ آن نیست. اگر Scheduler/Daemon هنوز اجرا نمی‌شود، Age آخرین Snapshot افزایش می‌یابد و Metricها فقط آخرین وضعیت ثبت‌شده را نشان می‌دهند. Feature Name و متن Alert خام به‌عنوان Label منتشر نمی‌شوند.

## ۱۱. پایش، ظرفیت و محدودیت Production

حداقل این موارد را پایش کنید: تعداد Outboxهای pending و leased، سن قدیمی‌ترین Outbox، تعداد پیام‌های Pending در Redis، طول DLQ، نرخ Retry/Duplicate، تعداد Sequence Gap، زمان پردازش و خطاهای PostgreSQL/Redis.

CI با PostgreSQL 16 و Redis 7 رفتار نرم‌افزاری را بررسی می‌کند. این شواهد به‌تنهایی پذیرش Production را اثبات نمی‌کنند. Redis ACL/TLS، persistence، replication/failover، HA، Backup/DR، retention/partition، load/throughput، latency p50/p95، چندWorker روی میزبان‌های مستقل، مانیتورینگ و آزمون Gateway/HIL باید در محیط هدف جداگانه بررسی شوند.



### متریک‌های Trust Calibration Drift

Exporter پس از اجرای Migration `0007_trust_cal_drift`، آخرین Window ثبت‌شدهٔ Trust Calibration را از جدول `trust_calibration_monitoring_snapshots` می‌خواند و فقط یک Window سراسری را در هر Scrape منتشر می‌کند. متریک‌های جدید:

- `iot_trust_calibration_latest_window_present`: وجود/عدم وجود Snapshot.
- `iot_trust_calibration_latest_window_status{status="ok|alert|insufficient_samples"}`: وضعیت One-hot با سه مقدار ثابت.
- `iot_trust_calibration_latest_sample_count`، `trusted_label_count` و `untrusted_label_count`.
- `iot_trust_calibration_latest_window_timestamp_seconds` و `window_age_seconds`.
- مقادیر `brier_score`، `log_loss`، `expected_calibration_error`، `maximum_calibration_error`، `false_accept_rate` و `trusted_recall` به‌همراه Gaugeهای `*_available`.
- `iot_trust_calibration_latest_alert_count` و `iot_trust_calibration_latest_alerts{category=...}` با دسته‌بندی ثابت و محدود.

برای جلوگیری از Cardinality و نشت اطلاعات، Model Name/Version، Dataset/Label Fingerprint، Policy SHA، Window ID، Sensor ID، Feature Name و متن Alert خام به‌عنوان Prometheus Label منتشر نمی‌شوند. این هویت‌ها فقط در تاریخچهٔ محافظت‌شدهٔ SQLite/PostgreSQL قابل مشاهده‌اند. Exporter تنها آخرین Window کل Registry/DB را انتخاب می‌کند؛ Metricهای سریالی برای هر Window یا مدل ساخته نمی‌شود.

در وضعیت `insufficient_samples`، مقدار status جداگانه یک می‌شود و Metricهای محاسبه‌نشده با `*_available=0` معرفی می‌شوند؛ صفر به‌عنوان Brier/ECE یا نرخ واقعی جعلی منتشر نمی‌شود. اگر هنوز Snapshot وجود نداشته باشد، `latest_window_present=0` و همه وضعیت‌های One-hot صفر خواهند بود.

این متریک‌ها فقط آخرین گزارش **Persisted** را منعکس می‌کنند؛ Exporter خودش Window نمی‌سازد، Label دریافت نمی‌کند و Calibration اجرا نمی‌کند. CLI `iot-integrity-trust-monitor` یا Scheduler بیرونی باید ابتدا Window را ارزیابی و ذخیره کند. آستانه و Alert Rule در Prometheus/Alertmanager باید توسط مالک سرویس بر اساس داده واقعی و SLO تعیین شود؛ هشدار افت Calibration به‌تنهایی اثبات حمله نیست.
</div>

### ارتباط احراز هویت Exporter با معماری مرکزی

Bearer متغیر `IOT_METRICS_BEARER_TOKEN` فقط متعلق به HTTP Exporter است و با OIDC Access Token یا HMAC دستگاه مشترک نیست. Token برای Bind غیرمحلی الزامی و حداقل ۳۲ نویسه است؛ در صورت تنظیم، هم `/metrics` و هم `/healthz` محافظت می‌شوند. Bearer Token رمزنگاری انتقال نیست؛ برای Scrape خارج از Loopback از شبکه خصوصی یا Reverse Proxy دارای TLS استفاده کنید. جدول جامع Credentialها و مسئولیت چرخش در `AUTHENTICATION_CREDENTIALS_MATRIX.md` و معماری کامل در `AUTHENTICATION_ARCHITECTURE.md` ثبت شده‌اند.

## Templateهای Prometheus Recording/Alert Rules برای Trust Calibration

فایل نمونهٔ Ruleها در مسیر `prometheus/trust_calibration_rules.yml` قرار دارد و دو Group مجزا تعریف می‌کند: Recording Ruleهای وضعیت آخرین Window و Alert Ruleهای عملیاتی. این فایل باید در پیکربندی Prometheus مقصد به `rule_files` اضافه شود:

```yaml
rule_files:
  - /etc/prometheus/rules/trust_calibration_rules.yml
```

اعتبارسنجی قبل از Reload:

```bash
promtool check rules prometheus/trust_calibration_rules.yml
promtool check config /etc/prometheus/prometheus.yml
```

Ruleها این حالات را جدا می‌کنند:
- نبود Snapshot و قدیمی‌شدن آخرین Window.
- `insufficient_samples` که هرگز Healthy تلقی نمی‌شود.
- Drift کلی و هشدارهای مشخص Brier، Log-Loss، ECE، False-Accept و Trusted Recall.
- شکست آخرین Refresh در Prometheus Exporter.

**Thresholdها و Durationهای YAML نمونه‌اند، نه SLO یا مقدار Production.** به‌خصوص Window stale پیش‌فرض نمونه ۱۵ دقیقه است؛ قبل از فعال‌سازی باید با دورهٔ واقعی ارزیابی، تاخیر Label adjudication و توافق SLO بازتنظیم شود. تمام Ruleها Severity ثابت و labelهای ثابت دارند و از شناسه Policy/Window/حسگر/Feature استفاده نمی‌کنند. Notification route در Alertmanager، OTel/SIEM و تأیید انسانی در این فایل تعریف نشده و باید جداگانه توسط مالک سامانه تنظیم شود.

تست `tests/test_prometheus_rules.py` ساختار YAML، یکتایی Rule Name، برچسب‌های ثابت، وجود Categoryهای لازم و جداسازی حالت کمبود نمونه از Drift را بررسی می‌کند. در محیطی که `promtool` نصب باشد، همان تست نیز `promtool check rules` را اجرا می‌کند؛ در CI بدون promtool، اعتبارسنجی YAML و ساختار به‌صورت مستقل انجام می‌شود.


## Alertmanager امن برای Trust Calibration

Prometheus Ruleها وضعیت آخرین Window را به Alert تبدیل می‌کنند؛ تحویل اعلان بر عهده Alertmanager است. Template مستقل در `alertmanager/alertmanager.yml.example` قرار دارد و فقط Alertهای مشخص `IotTrustCalibration...` را به Webhook می‌فرستد. Route ریشه Receiver خنثی دارد؛ سایر Alertها به مقصد Trust Calibration هدایت نمی‌شوند.

### Secret و TLS

- URL کامل HTTPS فقط در `/run/secrets/iot_trust_alert_webhook_url` قرار می‌گیرد و با `url_file` خوانده می‌شود؛ `url` inline استفاده نشده است.
- Secret باید read-only، با دسترسی محدود (برای نمونه 0400) و خارج از Git/Docker image mount شود.
- HTTP redirect غیرفعال است؛ TLS certificate verification خاموش نشده و حداقل TLS 1.2 است.
- برای Private CA، فایل CA باید از Secret/Config Store mount و `ca_file` فعال شود؛ برای mTLS باید Client Certificate و Private Key هر دو به‌صورت امن mount و با هم فعال شوند.
- `group_by` فقط `alertname` و `severity` دارد؛ هیچ شناسه حسگر، Window، Policy یا Fingerprint در Routing Key قرار نمی‌گیرد.
- هیچ Inhibition گسترده‌ای تعریف نشده تا Alertهای مستقل False-Accept/Recall و کمبود نمونه یکدیگر را پنهان نکنند.

### اعتبارسنجی نسخه‌دار

Workflow `.github/workflows/alertmanager-config.yml` از Image رسمی `prom/alertmanager:v0.35.1` و دستور زیر استفاده می‌کند:

~~~bash
amtool check-config alertmanager/alertmanager.yml.example --enable-feature=utf8-strict-mode
~~~

برای تست، Workflow یک URL غیرقابل‌مسیریابی از دامنه رزروشده `.invalid` را به شکل فایل موقت Secret می‌سازد و read-only mount می‌کند؛ هیچ درخواست HTTP به آن ارسال نمی‌شود. نتیجه اجرای واقعی Workflow در GitHub Actions، Run #51261294528 روی Commit `f6fa9eeb`، موفق بود.

اجرای نمونه در محیط مقصد:

~~~bash
alertmanager --config.file=/etc/alertmanager/alertmanager.yml
~~~

پس از تغییر Secret یا Config، مالک سرویس باید دسترسی فایل را بررسی و Reload کنترل‌شده را انجام دهد. Alertmanager از SIGHUP یا HTTP POST به `/-/reload` برای Reload پشتیبانی می‌کند. Receiver، Secret، CA، Client Certificate، TLS termination و SLO واقعی این مخزن را ندارند و باید در محیط مقصد Provision شوند.

**مرز پذیرش:** `amtool check-config` فقط اعتبار Schema/Matcher/Route و خواندن فایل URL آزمایشی را می‌سنجد؛ Webhook واقعی، احراز هویت مقصد، TLS handshake، تحویل/Retry end-to-end و Alertmanager HA در این CI اجرا نشده‌اند.
