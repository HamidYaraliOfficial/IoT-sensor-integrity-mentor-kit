# راهنمای پایش نسخه مدل و تغییر توزیع داده

این ماژول یک پایشگر **Batch/Window-based** برای هر زوج `model_name@model_version` فراهم می‌کند. هدف آن هشدار زودهنگام درباره تغییر توزیع ورودی، افزایش داده مفقود، افزایش نسبت خروجی مثبت و افزایش تأخیر inference است. هشدار Drift به‌تنهایی به معنی حمله یا افت کیفیت مدل نیست.

## ۱. نصب و استفاده پایه

این قابلیت با وابستگی‌های اصلی پروژه (NumPy/Pandas) کار می‌کند:

```python
import numpy as np
import pandas as pd

from iot_sensor_integrity.monitoring import ModelMonitor, ModelMonitoringPolicy

# Reference window باید از داده سالم و نماینده محیط عملیاتی تهیه شود.
reference = pd.DataFrame({
    "temperature_z": np.random.default_rng(42).normal(0, 1, 500),
    "pressure_delta": np.random.default_rng(43).normal(0, 0.8, 500),
    "sequence_gap": np.random.default_rng(44).poisson(0.2, 500),
})

policy = ModelMonitoringPolicy(
    min_reference_samples=30,
    n_bins=10,
    psi_threshold=0.20,
    max_missing_rate=0.10,
    max_anomaly_rate=0.35,
    max_latency_p95_ms=100.0,
)
monitor = ModelMonitor("sensor-detector", "1.0.0", policy=policy)
monitor.fit_reference(reference)

# هر Batch از inference در همین قرارداد ارزیابی می‌شود.
report = monitor.evaluate(
    current_features,
    predictions,
    inference_latency_ms,
)
print(report.to_dict())
```

متغیرهای `current_features`، `predictions` و `inference_latency_ms` باید هم‌طول باشند. `predictions` فقط آرایه دودویی ۰/۱ و latency باید بر حسب میلی‌ثانیه و متناهی/نامنفی باشد.

## ۲. شاخص‌ها

| شاخص | تعریف | کاربرد |
|---|---|---|
| PSI per feature | فاصله توزیع binهای Reference و Current | هشدار تغییر توزیع هر ویژگی |
| Missing rate | سهم NaN، Inf یا مقدار غیرقابل تبدیل به عدد | افت کیفیت یا تغییر قرارداد داده |
| Anomaly rate | نسبت پیش‌بینی‌های مثبت مدل | تغییر در نرخ هشدار خروجی |
| Latency p50/p95 | صدک‌های زمان اجرای inference | پایش تأخیر سرویس |
| Labelled metrics | Precision، Recall، F1 و Confusion Counts در صورت وجود y_true | ارزیابی برچسب‌دار آفلاین/با Ground Truth مستقل |

PSI از binهای Quantile مرجع محاسبه می‌شود؛ مرز binها بعد از `fit_reference` ثابت می‌مانند. یک baseline ثابت مانع آن می‌شود که تغییر مداوم ورودی، بی‌صدا به‌عنوان وضعیت عادی جدید یاد گرفته شود.

## ۳. اتصال به Model Artifact Registry

در صورت ارائه Registry، هر پنجره قبل از محاسبه گزارش، checksum فایل مدل را دوباره بررسی می‌کند:

```python
from iot_sensor_integrity.registry import ModelArtifactRegistry
from iot_sensor_integrity.monitoring import ModelMonitor

registry = ModelArtifactRegistry("artifacts/model-registry")
monitor = ModelMonitor(
    "sensor-detector",
    "1.0.0",
    registry=registry,
)
monitor.fit_reference(reference)
report = monitor.evaluate(current_features, predictions, latency_ms)
```

اگر Artifact حذف یا دستکاری شده باشد، پایش با خطا متوقف می‌شود. رجیستری محلی فعلی single-writer است و خود فایل مدل را Deserialize یا Execute نمی‌کند.

### اتصال Registry به CLI و Daemon

در اجرای عملیاتی نیز می‌توان Registry را مستقیماً به CLI متصل کرد. با فعال‌بودن این گزینه، زوج `model_name@model_version` باید از قبل ثبت شده باشد و SHA-256 فایل مدل پیش از هر پنجره پایش Verify می‌شود:

~~~bash
iot-integrity-model-monitor \
  --model-name sensor-detector \
  --model-version 1.2.0 \
  --model-registry-dir ./artifacts/model-registry \
  --reference-csv ./reference.csv \
  --window-csv ./window.csv \
  --sqlite-path ./data/model-monitoring.sqlite3
~~~

همین گزینه برای `iot-integrity-model-monitor-daemon` نیز وجود دارد:

~~~bash
iot-integrity-model-monitor-daemon \
  --model-name sensor-detector \
  --model-version 1.2.0 \
  --model-registry-dir ./artifacts/model-registry \
  --reference-csv ./monitoring/reference.csv \
  --inbox-dir ./monitoring/inbox \
  --archive-dir ./monitoring/inbox/processed \
  --sqlite-path ./data/model-monitoring.sqlite3 \
  --once
~~~

اگر نسخه مدل ثبت نشده یا فایل Artifact پس از ثبت تغییر کرده باشد، پایش قبل از درج Snapshot متوقف می‌شود. در Daemon، فایل Window ناموفق در Inbox باقی می‌ماند تا بررسی و Retry شود. فایل Manifest پردازش Daemon نیز `model_artifact_sha256` را در هر رکورد موفق ثبت می‌کند.

فیلد nullable `model_artifact_sha256` در `model_monitoring_snapshots` ذخیره می‌شود و در Queryهای latest/history و داشبورد read-only قابل مشاهده است. گزارش‌هایی که بدون Registry ساخته می‌شوند مقدار `null` دارند؛ این رفتار برای سازگاری با حالت‌های آموزشی/قدیمی حفظ شده است. Migration افزایشی Alembic با شناسه `0006_model_artifact_digest` ستون را به دیتابیس‌های موجود اضافه می‌کند و Snapshotهای قبلی را حفظ می‌کند. در SQLite محلی، `SQLiteStore.initialize()` نیز ستون را در دیتابیس قدیمی به‌صورت additive اضافه می‌کند.

این Hash، هویت بایت‌های مدلِ ثبت‌شده را به پنجره پایش متصل می‌کند؛ امضای دیجیتال، منشأ مستقل، کیفیت مدل یا صحت پیش‌بینی را اثبات نمی‌کند. Registry فعلی محلی و single-filesystem است؛ KMS/Vault/HSM، Manifest signing، trusted object storage و registry توزیع‌شده همچنان نیازمند استقرار جداگانه‌اند.

## ۴. سیاست هشدار و کالیبراسیون

مقادیر پیش‌فرض موجود در `ModelMonitoringPolicy` صرفاً نقطه شروع آموزشی‌اند:

- PSI threshold برابر ۰٫۲۰؛
- Missing rate حداکثر ۱۰٪؛
- Anomaly rate حداکثر ۳۵٪؛
- p95 latency حداکثر ۱۰۰ میلی‌ثانیه.

این اعداد استاندارد جهانی یا حد مجاز صنعتی نیستند. آستانه‌ها باید با داده Validation مجاز، نوع حسگر، فصل/رژیم محیطی، هزینه هشدار کاذب، ظرفیت سرویس و SLO واقعی کالیبره شوند. پس از تعیین آستانه، Test/Production نباید برای تنظیم مجدد آن استفاده شود.

## ۵. برچسب واقعی و جلوگیری از نشت

پارامتر `y_true` اختیاری است. در صورت عدم وجود آن، پایش بدون معیارهای برچسب‌دار اجرا می‌شود. اگر `y_true` ارائه شود، باید مستقل، دودویی و هم‌تراز با خروجی مدل باشد. داده Ground Truth نباید در Feature Matrix یا در تابع Prediction وارد شود.

درصد پیش‌بینی مثبت به‌تنهایی معیاری برای Precision یا Recall نیست. تغییر نرخ هشدار می‌تواند ناشی از تغییر واقعی محیط، خرابی حسگر، تغییر جمعیت داده یا رفتار مدل باشد.

## ۶. ذخیره گزارش‌های پایش

خروجی `ModelMonitor.evaluate` را می‌توان بدون نگهداری در حافظه، در جدول `model_monitoring_snapshots` ذخیره کرد. هر سطر به نام و نسخه مدل، زمان UTC، تعداد نمونه، نرخ خروجی مثبت، تأخیر p50/p95، نرخ Missing هر ویژگی، PSI هر ویژگی، فهرست هشدارها و معیارهای برچسب‌دار اختیاری متصل است.

**SQLite (محلی):**

```python
from iot_sensor_integrity.database import SQLiteStore

store = SQLiteStore("data/iot_integrity.sqlite3")
store.initialize()
monitoring_id = store.store_monitoring_report(report)
history_count = store.monitoring_count("sensor-detector", "1.0.0")
print({"monitoring_id": monitoring_id, "history_count": history_count})
```

**PostgreSQL:**

```python
from iot_sensor_integrity.database import PostgresStore

store = PostgresStore()  # uses IOT_POSTGRES_URL
store.initialize()
monitoring_id = store.store_monitoring_report(report)
history_count = store.monitoring_count("sensor-detector", "1.0.0")
print({"monitoring_id": monitoring_id, "history_count": history_count})
store.close()
```

اعتبارسنجی پیش از Insert اجرا می‌شود: Timestamp باید timezone-aware باشد، نرخ‌ها و تأخیرها باید finite و در محدوده باشند و JSON فیلدهای ویژگی/هشدار نباید مقدار نامعتبر داشته باشد. ثبت در هر دو Backend با Query پارامتری و یک تراکنش انجام می‌شود.

## ۷. خواندن Snapshotهای اخیر و Export به Prometheus

دو Store متد `latest_monitoring_reports(limit=100)` را ارائه می‌کنند. این متد با رتبه‌بندی در پایگاه داده، آخرین پنجرهٔ هر زوج `model_name@model_version` را برمی‌گرداند؛ تاریخچهٔ کامل در جدول باقی می‌ماند. مقدار `limit` باید بین ۱ تا ۱۰۰۰ باشد. فیلدهای Missing Rate، PSI، Alerts و Labelled Metrics از JSON به ساختار Python تبدیل می‌شوند.

~~~python
from iot_sensor_integrity.database import PostgresStore

store = PostgresStore()  # IOT_POSTGRES_URL با Runtime Role
try:
    latest = store.latest_monitoring_reports(limit=100)
    for window in latest:
        print(
            window["model_name"],
            window["model_version"],
            window["observed_at"],
            window["anomaly_rate"],
            window["alerts"],
        )
finally:
    store.close()
~~~

فرمان جداگانهٔ `iot-integrity-online-exporter` آخرین Snapshot ذخیره‌شده برای هر مدل/نسخه را نیز به Prometheus صادر می‌کند. متریک‌های مدل شامل Sample Count، Anomaly Rate، p50/p95 Latency، Age آخرین Snapshot، Mean Missing Rate، Maximum PSI، تعداد Alert و Alert Count به تفکیک دسته است. در صورت ثبت Ground Truth مستقل، برخی معیارهای برچسب‌دار معتبر مانند Precision/Recall/F1 نیز به‌صورت Whitelist صادر می‌شوند.

نام Feature و متن Alert خام در Labelهای Prometheus قرار نمی‌گیرند؛ دسته‌های ثابت مانند `feature_drift` و `missing_rate` استفاده می‌شوند. Exporter دادهٔ ذخیره‌شده را می‌خواند و مدل را دوباره اجرا نمی‌کند. بنابراین تا زمانی که یک Scheduler/Daemon پنجره‌های جدید را با `store_monitoring_report` ذخیره نکند، Metricها به آخرین Snapshot موجود اشاره می‌کنند و با گذشت زمان `snapshot_age_seconds` افزایش می‌یابد.

## ۸. اجرای یک پنجره از CSV با CLI

فرمان `iot-integrity-model-monitor` یک پنجرهٔ ورودی را ارزیابی و گزارش را در SQLite یا PostgreSQL ذخیره می‌کند. این فرمان برای اجرای دستی، Cron یا Windows Task Scheduler مناسب است؛ خودش Scheduler دائمی نیست.

ساختار ورودی:

- فایل `reference.csv`: فقط ستون‌های ویژگی عددی و دادهٔ مرجع سالم. ستون‌های `prediction`، `inference_latency_ms` و `true_label` در فایل Reference ممنوع‌اند.
- فایل `window.csv`: دقیقاً همان ستون‌های ویژگی به‌علاوهٔ `prediction` و `inference_latency_ms`. ستون `true_label` اختیاری و فقط برای معیارهای برچسب‌دار است.
- ستون `prediction` باید ۰/۱ و Latency میلی‌ثانیه و نامنفی باشد. برچسب واقعی وارد Feature Matrix یا مسیر تولید Prediction نمی‌شود.

نمونه فایل Window:

~~~csv
temperature_z,pressure_delta,prediction,inference_latency_ms,true_label
0.72,-0.15,0,8.4,0
3.81,0.93,1,11.2,1
~~~

اجرای محلی با SQLite:

~~~bash
iot-integrity-model-monitor \
  --model-name sensor-detector \
  --model-version 1.2.0 \
  --reference-csv ./reference.csv \
  --window-csv ./window.csv \
  --sqlite-path ./data/model-monitoring.sqlite3 \
  --observed-at 2026-12-22T12:00:00+00:00
~~~

اجرای PostgreSQL با Runtime Role و جدول‌های از پیش Migration‌شده:

~~~bash
IOT_POSTGRES_URL='postgresql+psycopg://runtime:...@db-host/iot?sslmode=verify-full' \
iot-integrity-model-monitor \
  --model-name sensor-detector \
  --model-version 1.2.0 \
  --reference-csv ./reference.csv \
  --window-csv ./window.csv \
  --postgres
~~~

گزینه‌های عملیاتی:

- `--policy-json`: سیاست آستانه‌ها در JSON؛ فیلد ناشناخته رد می‌شود.
- `--max-rows`: سقف ردیف هر CSV؛ پیش‌فرض ۱۰۰٬۰۰۰ و حداکثر ۱٬۰۰۰٬۰۰۰ است.
- `--observed-at`: زمان timezone-aware برای Snapshot؛ در نبود آن زمان UTC جاری استفاده می‌شود.
- `--fail-on-alert`: گزارش را ابتدا ذخیره می‌کند و در صورت وجود Alert کد خروج ۲ می‌دهد؛ کد خروج ۰ یعنی ذخیره بدون Alert یا بدون فعال‌بودن این گزینه، و کد خروج ۱ یعنی خطای ورودی/اجرا.

خروجی موفق JSON شامل `monitoring_id`، مدل/نسخه، تعداد نمونه، نرخ خروجی مثبت، latency، Alertها و معیارهای برچسب‌دار اختیاری است. خطاها عمداً فقط نوع Exception را به stderr می‌فرستند تا DSN، اطلاعات اتصال یا دادهٔ حساس در خروجی CLI افشا نشود. برای PostgreSQL این فرمان DDL یا Migration اجرا نمی‌کند؛ نصب `database` extra و اجرای قبلی Migrationها الزامی است.

## ۹. مشاهده تاریخچه در داشبورد Streamlit

داشبورد محلی علاوه بر آزمایشگاه آفلاین، صفحهٔ «تاریخچه پایش مدل» دارد. این صفحه داده‌های ذخیره‌شده را می‌خواند و مدل را دوباره اجرا نمی‌کند.

نصب و اجرای SQLite:

~~~bash
pip install -e ".[dashboard]"
export IOT_SQLITE_PATH='./data/model-monitoring.sqlite3'
streamlit run dashboard/app.py
~~~

در Sidebar صفحهٔ «تاریخچه پایش مدل» را انتخاب کنید. مسیر SQLite باید به فایل موجودی اشاره کند که قبلاً با فرمان `iot-integrity-model-monitor --sqlite-path ...` Snapshot در آن ذخیره شده است. این صفحه Schema یا فایل پایگاه داده را ایجاد نمی‌کند.

برای PostgreSQL ابتدا Extra پایگاه داده را نیز نصب و Migrationها را اجرا کنید:

~~~bash
pip install -e ".[dashboard,database]"
export IOT_POSTGRES_URL='postgresql+psycopg://runtime:...@db-host/iot?sslmode=verify-full'
streamlit run dashboard/app.py
~~~

صفحهٔ PostgreSQL فقط از Runtime Role استفاده می‌کند و متدهای SELECT را فراخوانی می‌کند. نام مدل و نسخه را می‌توان با هم فیلتر کرد؛ انتخاب تعداد Snapshot حداکثر به ۱۰۰۰ محدود است. جدول، میانگین Missing Rate، بیشینه PSI، تعداد Alert و نمودار نرخ خروجی مثبت/latency را نمایش می‌دهد.

متغیرهای محیطی برای اتصال هستند و در UI چاپ نمی‌شوند. داشبورد برای اجرای محلی طراحی شده است؛ پورت Streamlit را بدون احراز هویت سازمانی و TLS در شبکه عمومی منتشر نکنید. اگر از PostgreSQL استفاده می‌کنید، دسترسی Runtime Role را به خواندن و درج ضروری محدود نگه دارید.

## ۱۰. اجرای Daemon و Inbox برای پایش دوره‌ای

برای پردازش Windowهای جدید بدون اجرای دستی CLI، فرمان `iot-integrity-model-monitor-daemon` را اجرا کنید. فایل‌های ورودی باید به‌صورت CSV کامل در یک Inbox قرار بگیرند؛ Daemon هر فایل را جداگانه با Reference ثابت ارزیابی، Snapshot را ذخیره و در صورت موفقیت فایل را به Archive منتقل می‌کند.

ساختار نمونه:

~~~text
monitoring/
  reference.csv
  inbox/
    window-000001.csv
    window-000002.csv
    processed/
      .processed-windows.json
      <sha256-prefix>_window-000001.csv
~~~

Reference باید بیرون از Inbox باشد. Window ورودی باید همان ستون‌های ویژگی Reference را به‌علاوهٔ `prediction` و `inference_latency_ms` داشته باشد؛ `true_label` اختیاری و فقط برای معیارهای برچسب‌دار است. هر فایل باید با نام `.csv` و در سطح اول Inbox قرار بگیرد. Daemon زیرپوشه‌ها را بازگشتی اسکن نمی‌کند.

**اجرای دائمی با SQLite:**

~~~bash
iot-integrity-model-monitor-daemon \
  --model-name sensor-detector \
  --model-version 1.2.0 \
  --reference-csv ./monitoring/reference.csv \
  --inbox-dir ./monitoring/inbox \
  --archive-dir ./monitoring/inbox/processed \
  --sqlite-path ./data/model-monitoring.sqlite3 \
  --poll-seconds 30 \
  --max-files-per-cycle 100 \
  --max-rows 100000 \
  --max-window-bytes 104857600
~~~

**اجرای یک چرخه برای Cron یا Windows Task Scheduler:**

~~~bash
iot-integrity-model-monitor-daemon \
  --model-name sensor-detector \
  --model-version 1.2.0 \
  --reference-csv ./monitoring/reference.csv \
  --inbox-dir ./monitoring/inbox \
  --archive-dir ./monitoring/inbox/processed \
  --postgres \
  --once
~~~

در حالت PostgreSQL، متغیر `IOT_POSTGRES_URL` باید به Runtime Role با مجوزهای لازم برای درج Snapshot اشاره کند و Migrationها باید از قبل اجرا شده باشند. Daemon خودش Migration یا DDL اجرا نمی‌کند. برای هر مدل/نسخه فقط یک Reference معتبر و ثابت استفاده کنید؛ تغییر Reference باید با نسخه‌بندی و تغییر مدل/نسخه به‌صورت کنترل‌شده انجام شود.

**قرارداد ورودی و پردازش:**

- Producer باید Window را ابتدا در فایل موقت بنویسد، Flush/Close کند و سپس با Rename اتمیک به Inbox منتقل کند. فایل نیمه‌نوشته را داخل Inbox با پسوند `.csv` ایجاد نکنید.
- Daemon فایل را به یک staging file کپی می‌کند، Hash آن را محاسبه و تغییر فایل هنگام staging/پردازش را بررسی می‌کند. سقف پیش‌فرض اندازهٔ فایل ۱۰۰ MiB، سقف هر CSV یک‌صد هزار ردیف و سقف پردازش هر چرخه ۱۰۰ فایل است.
- پس از ذخیره موفق Snapshot، SHA-256 در `.processed-windows.json` به‌صورت اتمیک ثبت و فایل به Archive منتقل می‌شود. محتوای تکراری با همان SHA در چرخه بعد دوباره ارزیابی نمی‌شود؛ فایل تکراری نیز به‌جای حذف، آرشیو خواهد شد.
- Window نامعتبر، بیش‌ازحد بزرگ یا ناموفق در Inbox باقی می‌ماند تا اصلاح/بررسی و Retry شود. فایل خراب خودکار حذف یا به‌عنوان موفق علامت‌گذاری نمی‌شود.
- `--fail-on-alert` فقط برای `--once` کاربرد عملی دارد: اگر چرخه موفق باشد اما حداقل یک Alert ثبت شده باشد، Exit Code برابر ۲ است. خطای پردازش هر Window باعث Exit Code برابر ۱ می‌شود.
- اجرای دائمی با SIGINT/SIGTERM متوقف می‌شود. قفل FileLock مانع اجرای چند Daemon هم‌زمان برای یک Inbox روی یک فایل‌سیستم محلی می‌شود؛ این قفل جایگزین قفل توزیع‌شده برای چند Host/NFS نیست.

**مرز Idempotency:** اگر پردازشگر پس از Commit شدن Snapshot در دیتابیس اما پیش از ثبت Hash در Manifest متوقف شود، همان Window ممکن است در شروع بعدی دوباره ذخیره شود. تحویل این ورودی‌ها در این مرز at-least-once است، نه exactly-once. Manifest نیز برای بازیابی محلی است و جایگزین Audit/Backup/امضای رمزنگاری‌شدهٔ سازمانی نیست. از فایل Manifest نسخه پشتیبان محافظت‌شده بگیرید.

## ۱۱. تست و محدودیت‌ها

`tests/test_model_monitor.py` مسیرهای حالت پایدار، تغییر توزیع، ویژگی ثابت، داده مفقود، نرخ خروجی مثبت، latency، هم‌ترازی آرایه‌ها، برچسب اختیاری و tampering در Artifact ثبت‌شده را پوشش می‌دهد. `tests/test_model_monitor_persistence.py` ذخیره و اعتبارسنجی SQLite را بررسی می‌کند و `tests/integration/test_postgres_store.py::test_postgres_store_persists_model_monitoring_snapshots` مسیر PostgreSQL واقعی را در CI آزمایش می‌کند.

**محدودیت‌های فعلی:**
- ماژول ارزیابی، پنجره‌ای است و اجرای خودکار دائمی ندارد؛ سرویس daemon و scheduler ارائه نمی‌کند. ذخیره Snapshotهای تاریخچه در SQLite و PostgreSQL پیاده‌سازی و آزمون شده، اما تاریخچهٔ Snapshot در داشبورد محلی به‌صورت read-only نمایش داده می‌شود؛ Dashboard مرکزی/چندکاربره، کنترل دسترسی، Alert Routing توزیع‌شده و OpenTelemetry هنوز وجود ندارد.
- PSI تغییر توزیع را تخمین می‌زند و به‌تنهایی تشخیص Concept Drift یا افت کیفیت پیش‌بینی نیست.
- برای اثبات افت کیفیت، به برچسب واقعیِ معتبر با تأخیر قابل کنترل و ارزیابی برون‌نمونه نیاز است.
- Threshold defaults بدون کالیبراسیون روی داده واقعی، معیار پذیرش Production محسوب نمی‌شوند.
- Exporter Prometheus برای آخرین Snapshot ذخیره‌شدهٔ هر مدل/نسخه اضافه شده است؛ اما scheduler/daemon برای تولید خودکار پنجره‌ها، نمایش تاریخچه در Dashboard، OpenTelemetry/SIEM، Alert Routing و هماهنگی چند Worker هنوز باقی است. Exporter معادل اجرای دوره‌ای ModelMonitor نیست.
---

## Trust Calibration Drift برای Policy کالیبره‌شده

پایش Calibration عمداً از PSI و Latency عمومی مدل جدا است؛ زیرا به Label مستقل نیاز دارد. مسیر Inference با `predict_trust` همچنان label-free می‌ماند. فقط بعد از تولید Prediction، یک ارزیاب جداگانه می‌تواند احتمال‌ها، نتیجهٔ احراز اصالت و Labelهای independently adjudicated را به `TrustCalibrationDriftMonitor.evaluate_window` بدهد.

~~~python
from iot_sensor_integrity.monitoring import TrustCalibrationDriftMonitor
from iot_sensor_integrity.database import SQLiteStore

monitor = TrustCalibrationDriftMonitor.from_registry(
    registry,
    model_name="sensor-trust",
    version="1.0.0",
)
report = monitor.evaluate_window(
    window_id="site-a-window-0001",
    probabilities=prediction["calibrated_trust_probability"],
    labels=approved_labels,
    message_authentic=prediction_authentication_flags,
)
store = SQLiteStore("data/iot_integrity.sqlite3")
store.initialize()
monitoring_id = store.store_trust_calibration_report(report)
~~~

### Metricها و هشدارها

پنجرهٔ کافی شامل Brier Score، Log Loss، ECE/MCE و Reliability/Decision Metrics می‌شود و با Holdout baseline همان نسخه مقایسه می‌گردد. هشدارها برای Brier/Log-Loss degradation، ECE، افزایش False-Accept Rate و افت Trusted Recall تعریف شده‌اند. آستانه‌ها در `TrustCalibrationDriftConfig` قابل تنظیم‌اند و باید قبل از Production با SLO و فراوانی رخداد مصوب شوند.

- `ok`: داده کافی است و هیچ هشدار فعال نیست.
- `alert`: یک یا چند معیار از حد مصوب عبور کرده‌اند؛ این وضعیت مدرک حمله یا خرابی فیزیکی نیست.
- `insufficient_samples`: تعداد Window یا Support هر کلاس کافی نیست؛ ارزیابی انجام نمی‌شود و پنجره Healthy نام‌گذاری نمی‌شود.

گزارش، نام/نسخه Policy، SHA-256 Artifact، Dataset Fingerprint و Label Policy Fingerprint، Window ID، شمار نمونه‌های دو کلاس، baseline، Metricهای Window، Delta و Alertها را حفظ می‌کند. این گزارش‌ها در جدول مستقل `trust_calibration_monitoring_snapshots` ذخیره می‌شوند؛ با تاریخچه PSI/Latency در `model_monitoring_snapshots` مخلوط نمی‌شوند. SQLite و PostgreSQL متدهای `store_trust_calibration_report`، `trust_calibration_count` و `trust_calibration_history` دارند. ثبت مجدد همان Window با محتوای یکسان idempotent است؛ محتوای متفاوت با همان ID رد می‌شود.

Migration افزایشی `0007_trust_cal_drift` جدول را به دیتابیس‌های Alembic-managed اضافه می‌کند. Runtime Role در PostgreSQL فقط SELECT/INSERT دارد و مجوز UPDATE/DELETE نمی‌گیرد. Dashboard Streamlit صفحهٔ مستقل «تاریخچه Calibration Trust» را برای مشاهده status، SHA، fingerprintها، Brier، Log-Loss، ECE، False-Accept و Recall نمایش می‌دهد.

متریک‌های آخرین Window ذخیره‌شده نیز از Exporter موجود قابل Scrape هستند: وضعیت One-hot `ok/alert/insufficient_samples`، شمار نمونه‌ها، Brier/Log-Loss/ECE/MCE، False-Accept/Trusted Recall، زمان/سن Snapshot و Alert Category ثابت. شناسه Policy/Window/حسگر و Fingerprintها به‌عنوان Label متریک منتشر نمی‌شوند تا Cardinality و افشای هویت کنترل شود؛ جزئیات دقیق در [راهنمای Exporter](DISTRIBUTED_ONLINE_WORKER_FA.md) آمده است. اگر Metric به‌دلیل نمونه ناکافی محاسبه نشده باشد، `*_available=0` صادر می‌شود و مقدار صفر جعلی منتشر نمی‌شود. Exporter فقط آخرین Snapshot Persisted را می‌خواند و Window یا Label تولید نمی‌کند.

نمونه Recording/Alert Ruleها در فایل `prometheus/trust_calibration_rules.yml` قرار دارند و با `promtool check rules prometheus/trust_calibration_rules.yml` قابل بررسی‌اند. Duration و thresholdهای نمونه باید قبل از استفاده با cadence و SLO محیط مقصد بازتنظیم شوند؛ Alertmanager/Notification route در مخزن فعال نشده است.\n\n**محدودیت:** تا زمانی که دادهٔ واقعی دارای مجوز، پروتکل Ground Truth مستقل و Holdout زمانی/دستگاهی اجرا نشده، این قابلیت فقط اجرای نرم‌افزاری پایش را ثابت می‌کند. افزایش ECE/Brier یا هشدار Operating Point فقط افت نسبت به Label عملیاتی را نشان می‌دهد؛ نه اثبات حمله. Thresholdهای CI یا داده مصنوعی نباید به‌عنوان Threshold صنعتی استفاده شوند.
### اجرای Window با CLI و CSV خروجی Prediction

فرمان نصب‌شده `iot-integrity-trust-monitor` یک Window ارزیابی‌شده را از CSV پس از پیش‌بینی می‌خواند، هویت Policy را با Registry Verify می‌کند، گزارش را ذخیره می‌کند و در صورت درخواست روی Alert/Insufficient exit code غیرصفر می‌دهد.

نمونه:
```bash
iot-integrity-trust-monitor \
  --model-name sensor-trust \
  --model-version 1.0.0 \
  --model-registry-dir artifacts/model-registry \
  --window-id site-a-window-2026-12-22-01 \
  --evaluation-csv reports/site-a-window.csv \
  --sqlite-path data/iot_integrity.sqlite3 \
  --observed-at 2026-12-22T12:00:00+00:00 \
  --fail-on-non-ok
```

برای PostgreSQL به‌جای `--sqlite-path` از `--postgres` و `IOT_POSTGRES_URL` با Runtime Role استفاده کنید؛ Migration `0007_trust_cal_drift` باید پیش‌تر توسط Migration Owner اجرا شده باشد.

CSV باید دقیقاً این ستون‌ها را داشته باشد:
`model_name, model_version, policy_sha256, dataset_fingerprint, label_policy_fingerprint, calibrated_trust_probability, label, message_authentic`.
هر ردیف باید هویت یکسان با همان Policy ثبت‌شده داشته باشد. CLI SHA و دو Fingerprint را برای هر ردیف بررسی می‌کند؛ مقادیر متفاوت، Label غیر دودویی، احراز اصالت نامعتبر، Probability خارج از [0,1]، CSV با Header تکراری، فایل بزرگ‌تر از 64 MiB یا تعداد ردیف بیش از `--max-rows` رد می‌شوند. Authentication failure باید هم Label صفر و هم Probability صفر داشته باشد.

`--fail-on-non-ok` پس از ذخیره گزارش، برای statusهای `alert` یا `insufficient_samples` کد خروج ۲ برمی‌گرداند. این کد به معنای شکست فرایند ذخیره نیست؛ وضعیت Window به‌صورت جداگانه در JSON خروجی گزارش می‌شود. بدون این گزینه، گزارش ذخیره می‌شود و کد خروج موفق خواهد بود مگر خطای اعتبارسنجی/ذخیره رخ دهد.


