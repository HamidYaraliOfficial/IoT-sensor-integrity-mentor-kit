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

## ۸. تست و محدودیت‌ها

`tests/test_model_monitor.py` مسیرهای حالت پایدار، تغییر توزیع، ویژگی ثابت، داده مفقود، نرخ خروجی مثبت، latency، هم‌ترازی آرایه‌ها، برچسب اختیاری و tampering در Artifact ثبت‌شده را پوشش می‌دهد. `tests/test_model_monitor_persistence.py` ذخیره و اعتبارسنجی SQLite را بررسی می‌کند و `tests/integration/test_postgres_store.py::test_postgres_store_persists_model_monitoring_snapshots` مسیر PostgreSQL واقعی را در CI آزمایش می‌کند.

**محدودیت‌های فعلی:**
- ماژول ارزیابی، پنجره‌ای است و اجرای خودکار دائمی ندارد؛ سرویس daemon و scheduler ارائه نمی‌کند. ذخیره Snapshotهای تاریخچه در SQLite و PostgreSQL پیاده‌سازی و آزمون شده، اما نمایش تاریخچه در Dashboard و Alert Routing توزیع‌شده هنوز وجود ندارد.
- PSI تغییر توزیع را تخمین می‌زند و به‌تنهایی تشخیص Concept Drift یا افت کیفیت پیش‌بینی نیست.
- برای اثبات افت کیفیت، به برچسب واقعیِ معتبر با تأخیر قابل کنترل و ارزیابی برون‌نمونه نیاز است.
- Threshold defaults بدون کالیبراسیون روی داده واقعی، معیار پذیرش Production محسوب نمی‌شوند.
- Exporter Prometheus برای آخرین Snapshot ذخیره‌شدهٔ هر مدل/نسخه اضافه شده است؛ اما scheduler/daemon برای تولید خودکار پنجره‌ها، نمایش تاریخچه در Dashboard، OpenTelemetry/SIEM، Alert Routing و هماهنگی چند Worker هنوز باقی است. Exporter معادل اجرای دوره‌ای ModelMonitor نیست.
