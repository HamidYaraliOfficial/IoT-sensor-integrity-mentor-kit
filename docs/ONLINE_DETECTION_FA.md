<div dir="rtl" align="right">

# راهنمای تشخیص آنلاین و پایش Streaming چندحسگری

**ماژول:** \`iot_sensor_integrity.detection.online\`  
**الگوریتم‌ها:** Robust Z-score، EWMA و دوطرفه CUSUM  
**هدف:** پردازش تک‌نمونه‌ای و کم‌تأخیر پس از Calibration، بدون استفاده از Batchهای آینده یا تغییر خودکار Baseline.

## ۱. چرایی مسیر Online

Detectorهای Batch معمولاً یک آرایه کامل را دریافت و سپس Prediction تولید می‌کنند. در مسیر Streaming، هر مقدار در ترتیب دریافت وارد می‌شود و باید بلافاصله نتیجه بدهد. State الگوریتم، شمارنده‌ها و شواهد تجمعی نیز باید برای هر حسگر مستقل باشند.

\`OnlineSensorIntegrityMonitor\` این قرارداد را اجرا می‌کند:
- Calibration سالم و جداگانه برای هر حسگر الزامی است.
- بعد از Fit، Baseline به‌صورت پیش‌فرض ثابت می‌ماند.
- هر نمونه به‌صورت مستقل و در ترتیب فراخوانی پردازش می‌شود.
- حسگر ناشناخته خودکار ثبت نمی‌شود؛ درخواست آن رد می‌شود.
- تعداد حسگرهای ثبت‌شده با \`max_sensors\` محدود است.
- مقدار Missing به‌عنوان نمونهٔ دیده‌شده اما امتیازدهی‌نشده ثبت می‌شود و رأی عادی یا حمله تولید نمی‌کند.

## ۲. سه رأی Detector

| Detector | مبنای امتیاز | کاربرد |
|---|---|---|
| Robust Z-score | فاصله از Median/Scale مقاوم Baseline | انحراف بزرگ و لحظه‌ای |
| EWMA | باقیمانده نسبت به حالت نمایی قبل از به‌روزرسانی | تغییرات تجمعی و کوچک‌تر |
| CUSUM | مجموع یک‌طرفهٔ انحراف استانداردشده | تغییر پایدار مثبت یا منفی |

تصمیم نهایی بر اساس تعداد رأی‌هاست. مقدار پیش‌فرض \`min_votes=2\` است؛ می‌توان آن را بین یک تا سه تنظیم کرد. جهت مثبت/منفی از CUSUM یا علامت انحراف فعلی استخراج می‌شود؛ این مسیر، طبقه‌بندی نوع حمله نیست.

## ۳. استفاده

\`\`\`python
import numpy as np

from iot_sensor_integrity.detection import (
    OnlineDetectorConfig,
    OnlineSensorIntegrityMonitor,
)

config = OnlineDetectorConfig(
    min_reference_samples=50,
    zscore_threshold=3.5,
    ewma_alpha=0.2,
    ewma_threshold=3.0,
    cusum_drift=0.5,
    cusum_threshold=5.0,
    min_votes=2,
    max_sensors=1000,
)

monitor = OnlineSensorIntegrityMonitor(config).fit({
    "temperature": np.asarray(temperature_clean_reference),
    "pressure": np.asarray(pressure_clean_reference),
})

# هر فراخوانی یک نمونه از همان Stream را مصرف می‌کند.
result = monitor.update("temperature", 24.7)

print({
    "sensor_id": result.sensor_id,
    "observation_index": result.observation_index,
    "is_anomaly": result.is_anomaly,
    "votes": result.votes,
    "direction": result.direction,
    "robust_zscore": result.robust_zscore,
    "ewma_score": result.ewma_score,
    "cusum_positive": result.cusum_positive,
    "cusum_negative": result.cusum_negative,
})
\`\`\`

برای ارسال دسته‌ای از نمونه‌های یک حسگر نیز می‌توان از \`update_many(sensor_id, values)\` استفاده کرد؛ خروجی همان ترتیب ورودی را حفظ می‌کند.

## ۴. معنای خروجی و Missing Data

| فیلد | معنا |
|---|---|
| \`scored\` | آیا مقدار عددی معتبر برای Detectorها امتیازدهی شد؟ |
| \`is_anomaly\` | True/False برای نمونهٔ امتیازدهی‌شده؛ برای Missing برابر None است |
| \`votes\` | نام رأی‌دهنده‌هایی که از آستانه عبور کرده‌اند |
| \`direction\` | جهت مثبت/منفی، یا None |
| \`observations_seen\` | تعداد نمونه‌های دریافتی، شامل Missing |
| \`observations_scored\` | تعداد نمونه‌های عددی امتیازدهی‌شده |
| \`baseline_location/scale\` | Median و Scale مقاوم Calibration |

مقدار \`None\`، \`NaN\` و Infinity از امتیازدهی عبور نمی‌کنند؛ EWMA و CUSUM نیز با آن‌ها به‌روزرسانی نمی‌شوند. این مقادیر نباید به‌صورت «Normal» تلقی شوند؛ خروجی \`is_anomaly=None\` وضعیت Missing/Unscored را از Non-Anomaly جدا می‌کند.

## ۵. تنظیم Baseline و Reset

Baseline با Median و MAD ساخته می‌شود؛ اگر MAD کافی نباشد، IQR و سپس انحراف معیار به‌عنوان جایگزین استفاده می‌شوند. Scale حداقل \`scale_floor\` را دارد.

\`\`\`python
# پاک‌کردن شواهد تجمعی همه حسگرها و نگه‌داشتن Baseline
monitor.reset_monitoring()

# پاک‌کردن فقط State حسگر مشخص
monitor.reset_monitoring("temperature")

# خواندن Baseline ثابت
location, scale = monitor.baseline("temperature")
\`\`\`

برنامه Baseline را پس از Alarm به‌طور خودکار تغییر نمی‌دهد. Refit باید یک عملیات کنترل‌شده با پنجره سالم تازه، ثبت نسخه و تأیید اپراتور باشد؛ وگرنه یک حملهٔ طولانی ممکن است به‌عنوان رفتار عادی یاد گرفته شود.

## ۵.۱ Snapshot و بازیابی State

State هر حسگر را می‌توان به‌شکل JSON-safe صادر کرد و پس از Restart در Monitor جدیدی که دقیقاً همان پیکربندی را دارد بازیابی کرد:

```python
import json

snapshot = monitor.state_dict()
serialized = json.dumps(snapshot, allow_nan=False)

restored = OnlineSensorIntegrityMonitor(config)
restored.load_state_dict(json.loads(serialized))
```

Snapshot نسخه‌دار است و Baseline، EWMA، CUSUM و شمارنده‌های دریافت/امتیازدهی را نگه می‌دارد. هنگام Restore، نسخه، پیکربندی، تعداد حسگرها، فیلدهای عددی و سازگاری شمارنده‌ها بررسی می‌شوند؛ State زنده فقط پس از اعتبارسنجی کامل جایگزین می‌شود. پیکربندی مقصد باید با پیکربندی Snapshot یکسان باشد.

متدهای `save_state` و `load_state` یک Snapshot محلی را در فایل JSON ذخیره/بازیابی می‌کنند. نوشتن با فایل موقت همان پوشه، flush/fsync و `os.replace` اتمیک انجام می‌شود؛ قفل فایل عملیات خواندن/نوشتن همان مسیر را سریالی می‌کند. فایل موقت با مجوز محدود ایجاد می‌شود. این قابلیت برای یک Monitor محلی است و Updateها را thread-safe نمی‌کند یا Snapshot دو Worker مستقل را Merge نمی‌کند.

### ۵.۲ ذخیره مشترک SQLite/PostgreSQL با CAS

برای استقرار چندپردازه‌ای می‌توان Snapshot را در جدول مشترک پایگاه داده ذخیره کرد:

```python
from iot_sensor_integrity.database import SQLiteStore
# برای PostgreSQL از PostgresStore و URL تزریق‌شده در محیط استفاده کنید.

store = SQLiteStore("data/online-state.sqlite3")
store.initialize()

monitor_id = "gateway-01.temperature"
revision = store.save_online_monitor_state(
    monitor_id,
    monitor.state_dict(),
    expected_revision=0,  # فقط ایجاد اولیه
)

record = store.load_online_monitor_state(monitor_id)
if record is None:
    raise RuntimeError("online monitor state was not found")

monitor.load_state_dict(record["state"])
monitor.update("temperature", 25.0)
next_revision = store.save_online_monitor_state(
    monitor_id,
    monitor.state_dict(),
    expected_revision=record["revision"],
)
```

`SQLiteStore` و `PostgresStore` هر دو همین API را دارند. هر رکورد شامل `schema_version`، `revision`، JSON canonical و SHA-256 است. `expected_revision=0` فقط اجازه ایجاد اولیه می‌دهد؛ برای Update باید Revision آخرین Load ارسال شود. اگر Worker دیگری زودتر نوشته باشد، `OnlineMonitorStateConflictError` برمی‌گردد و Worker باید Snapshot جدید را Reload و سیاست Reconciliation خود را اجرا کند.

SHA-256 خرابی ناخواسته یا عدم تطابق Payload را آشکار می‌کند؛ امضای دیجیتال یا احراز اصالت در برابر مهاجم دارای دسترسی نوشتن به DB نیست. CAS از Lost Update جلوگیری می‌کند، اما دو Stream مستقل را Merge نمی‌کند و ترتیب Eventها را تضمین نمی‌کند.

در PostgreSQL، Migration `0004_online_stream_processing` (و جدول قبلی `online_monitor_states`) را با حساب Owner اجرا کنید و سپس `postgresql_roles.sql` را دوباره اجرا کنید تا نقش runtime مجوز SELECT/INSERT و UPDATE محدود به ستون‌های Revision/State را بگیرد. `monitor_id` برای نقش runtime غیرقابل‌تغییر است.

امضای دیجیتال State، رمزنگاری at-rest، Reorder Buffer، retention/partition و fan-out توزیع‌شده هنوز پیاده‌سازی نشده‌اند. پردازش متوالی با Cursor دستگاه، Replay Ledger، CAS و صف محدود در API موجود است. Snapshot دستکاری‌شده می‌تواند State الگوریتم را منحرف کند؛ در Production باید اصالت و دسترسی فایل/رکورد به‌صورت جداگانه محافظت شود.


### ۵.۳ پردازش پایدار، ترتیب دستگاه و جلوگیری از Replay

برای اتصال مسیر برخط به HMAC HTTP API، ماژول `iot_sensor_integrity.ingestion.online_stream` دو جزء دارد:

- `OnlineStreamProcessor`: State مدل و Cursor توالی را برای کل دستگاه در SQLite/PostgreSQL نگه می‌دارد. `register_device` باید پیش از پذیرش پیام‌ها و با مرجع سالم تأییدشده برای همه حسگرهای دستگاه اجرا شود.
- `BoundedOnlineStreamConsumer`: یک صف محدود و یک Worker در هر پردازه اجرا می‌کند. اندازه پیش‌فرض صف ۲۵۶ رویداد است؛ صف پر، به‌جای انباشته‌کردن بی‌حد داده، خطای Backpressure می‌دهد.

نمونه راه‌اندازی:

```python
import numpy as np

from iot_sensor_integrity.database import PostgresStore
from iot_sensor_integrity.detection.online import OnlineDetectorConfig
from iot_sensor_integrity.ingestion.online_stream import (
    BoundedOnlineStreamConsumer,
    OnlineStreamProcessor,
)
from iot_sensor_integrity.api import create_app

store = PostgresStore()  # IOT_POSTGRES_URL باید به Role runtime اشاره کند.
processor = OnlineStreamProcessor(
    store,
    config=OnlineDetectorConfig(min_reference_samples=50, min_votes=2),
)
processor.register_device(
    "device-01",
    {
        "temperature-01": np.asarray(temperature_clean_reference),
        "pressure-01": np.asarray(pressure_clean_reference),
    },
    initial_sequence=103,  # آخرین شماره‌ای که پیش از شروع این Consumer ثبت شده است.
)
consumer = BoundedOnlineStreamConsumer(processor, max_queue_size=256)

app = create_app(
    store=store,
    online_consumer=consumer,
    # key_store / replay_guard / سایر تنظیمات احراز هویت باید تزریق شوند.
)
```

این API از شماره توالی یکنواخت و پیوسته در سطح هر دستگاه استفاده می‌کند؛ پیام بعدی باید دقیقاً `last_sequence + 1` باشد. مرجع حسگر در Snapshot باید برای هر حسگر یک baseline معتبر داشته باشد. `stream_id` از شناسه دستگاه به‌صورت SHA-256 مشتق می‌شود؛ شناسه خام دستگاه در کلید جدول Stream ذخیره نمی‌شود، اما `device_id` برای تطبیق هویت در رکورد نگه‌داری می‌شود.

**قرارداد پاسخ و تحویل مجدد:**

| وضعیت | رفتار پردازشگر/API | رفتار MQTT QoS 1 |
|---|---|---|
| رویداد جدید و شماره توالی بعدی | State و Replay Ledger در یک Transaction ثبت می‌شوند؛ پاسخ شامل `status=processed` است | پس از پاسخ 2xx، ACK |
| همان Sequence و همان Source Record ID | نتیجه ثبت‌شده برگردانده می‌شود؛ Detector دوباره Update نمی‌شود؛ `status=duplicate` | 2xx و ACK |
| Sequence قدیمی با شناسه دیگر یا Source ID تکراری روی Sequence دیگر | Replay رد می‌شود؛ HTTP 409 | ACK قطعی پس از Audit |
| Sequence جلوتر از شماره مورد انتظار | هیچ Stateای تغییر نمی‌کند؛ HTTP 425 و شماره مورد انتظار/دریافت‌شده گزارش می‌شود | بدون ACK؛ Broker باید مجدداً تحویل دهد |
| صف پردازش پر | HTTP 429 با `Retry-After: 1` | بدون ACK؛ Retry پس از آزادشدن ظرفیت |
| خطای DB/Consumer | HTTP 503؛ جزئیات داخلی افشا نمی‌شوند | بدون ACK |

در این طراحی، ثبت Snapshot جدید و درج رکورد Replay Ledger در یک Transaction انجام می‌شود. در نتیجه، اگر دو پردازه یک پیام را هم‌زمان پردازش کنند، CAS فقط یک Commit را می‌پذیرد و پردازه دیگر State تازه را می‌خواند و پیام را Duplicate تشخیص می‌دهد. Ledger از روی Sequence و Source Record ID هویت رویداد را بررسی می‌کند.

برای PostgreSQL باید ابتدا Alembic revision **`0004_online_stream_processing`** با Role مالک Schema اجرا شود و سپس `postgresql_roles.sql` دوباره اجرا شود. Role runtime به State جدول دسترسی SELECT/INSERT و UPDATE محدود به ستون‌های State/Revision/Cursor دارد؛ جدول Event Ledger فقط SELECT/INSERT می‌پذیرد. SHA-256 برای تشخیص تغییر Payload است، نه امضای دیجیتال.

**محدودیت‌های مهم:** صف، داخل هر پردازه است و جای Broker/Queue توزیع‌شده را نمی‌گیرد. هماهنگی چند پردازه از طریق Transaction/CAS پایگاه داده انجام می‌شود؛ ترتیب یکپارچهٔ چند Broker مستقل تضمین نمی‌شود. رویداد خارج از ترتیب با 425 رد و منتظر Missing Sequence می‌ماند؛ این نسخه Reorder Buffer یا سیاست Auto-Skip ندارد. Replay Ledger در این نسخه retention/partition خودکار ندارد و رشد آن باید در برنامه نگهداری DB مدیریت شود. State/Replay و ذخیره Measurement نیز دو Transaction مجزا هستند؛ تکرار HTTP پس از Commit State و پیش از ذخیره Measurement با Ledger idempotent می‌شود، اما Atomicity سراسری دو جدول در یک Transaction واحد ادعا نمی‌شود.


### ۵.۴ Nonce و تحویل مجدد پیام موقتاً ردشده

HMAC nonce در حالت عادی یک‌بارمصرف است. اما MQTT QoS 1 هنگام دریافت HTTP 425/429/503 همان پیام و User Properties را دوباره تحویل می‌دهد؛ اگر Nonce پس از رد موقت مصرف‌شده باقی بماند، Retry همان پیام با 401 رد می‌شود و Broker ممکن است آن را ACK کند. برای جلوگیری از این شکاف، وقتی online_consumer فعال است، API Claim همان Nonce را فقط در خطاهای موقت پیش از ذخیره اندازه‌گیری آزاد می‌کند. این قابلیت در MemoryReplayGuard و RedisReplayGuard وجود دارد و هنگام ساخت API، پشتیبانی release(device_id, nonce) الزام می‌شود.

این آزادسازی فقط برای مسیر Streaming فعال است: پردازشگر قبل از ذخیره Measurement از Replay Ledger پایدار استفاده می‌کند؛ بنابراین اگر تعدادی از رویدادهای یک Batch پیش از خطای موقت Commit شده باشند، تحویل دوباره آن‌ها را duplicate برمی‌گرداند و State Detector دوباره جلو نمی‌رود. بعد از ذخیره موفق Measurement، Nonce آزاد نمی‌شود. خطای ذخیره‌سازی Measurement نیز به‌صورت خودکار Nonce را آزاد نمی‌کند، چون در شکست ارتباطی، وضعیت Commit ممکن است نامطمئن باشد.

## ۶. رفتار خطا و محدودیت‌های فعلی

- حسگری که در Calibration تعریف نشده باشد، با \`KeyError\` رد می‌شود.
- Calibration با کمتر از حداقل نمونهٔ معتبر رد می‌شود.
- ورودی نامعتبر پیش از تغییر شمارنده‌ها رد می‌شود.
- ظرفیت حسگرها در زمان Fit محدود می‌شود.
- فایل Snapshot محلی برای بازیابی یک Monitor پس از Restart موجود است. SQLite/PostgreSQL CAS نسخهٔ مشترک را نگه می‌دارند؛ اما Eventهای Workerها را Merge نمی‌کنند و ترتیب Stream را حل نمی‌کنند.
- ترتیب ورود نمونه‌ها همان ترتیب فراخوانی \`update\` است؛ تشخیص Out-of-order/Replay در Transport و API باید جداگانه انجام شود.
- این پیاده‌سازی یک روش آماری کم‌هزینه برای Streaming است؛ نه مدل Edge AI آموزش‌دیده، نه سیستم توزیع‌شده و نه کالیبراسیون فیزیکی کارخانه.

## ۷. آزمون‌ها

آزمون‌های `tests/test_online_detection.py`، `tests/test_online_state_persistence.py`، `tests/test_online_stream.py` و تست‌های API/PostgreSQL/Role، موارد زیر را پوشش می‌دهند:

- شناسایی شیفت پایدار با چند رأی؛
- ایزولاسیون State دما و فشار؛
- Missing بدون امتیاز و بدون رأی؛
- رد ورودی نامعتبر بدون تغییر شمارنده؛
- ثابت‌ماندن Baseline طی Streaming؛
- Reset با حفظ Baseline؛
- رد حسگر ناشناخته؛
- محدودیت تعداد حسگر و رد تنظیمات نامعتبر؛
- ذخیره/بازیابی Snapshot در SQLite و PostgreSQL؛
- تشخیص SHA-256 mismatch و رد Revision قدیمی؛
- رقابت دو نویسنده با Revision یکسان؛
- Replay دقیق، Sequence collision، Source ID تکراری، Gap، پردازش پس از Restart و دو Worker هم‌زمان روی SQLite؛
- Backpressure صف محدود و پاسخ‌های HTTP 425/429/409؛
- ثبت State و Event Ledger در Transaction واحد SQLite/PostgreSQL.

## ۸. وضعیت و کار باقی‌مانده

مسیر State الگوریتمی، پردازشگر پایدار و Consumer محدودظرفیت به HTTP ingestion متصل شده‌اند. موارد زیر برای استقرار صنعتی نیازمند توسعه‌اند:

- استقرار Broker واقعی و تنظیم ACK/Retry/ACL با گواهی‌های عملیاتی؛
- Reorder Buffer یا صف توزیع‌شده مرکزی و fan-out/leader coordination در چند Host؛
- retention/partition/archival برای Replay Ledger و پایش رشد جدول؛
- تست Failover/Recovery در خرابی هم‌زمان API و DB پس از Restart؛
- سنجش latency p50/p95، throughput، حافظه و concurrency در سخت‌افزار Edge واقعی؛
- بهینه‌سازی مدل و آزمون CPU/RAM/Power روی Gateway؛
- آستانه‌ها و Calibration مجاز/تأییدشده برای هر نوع حسگر و Operating Mode؛
- مقایسه با Online/Edge datasets و دادهٔ واقعی دارای مجوز.

</div>
