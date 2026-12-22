<div dir="rtl" align="right">

# راهنمای پل دریافت امن MQTT 5

**وضعیت:** پل MQTT 5 به HTTP و اتصال اختیاری Online Stream Consumer پیاده‌سازی و در CI آزموده شده‌اند؛ اتصال Broker واقعی، صدور گواهی عملیاتی و آزمون میدانی همچنان نیازمند استقرار جداگانه است.

## ۱. معماری و مرز اعتماد

ماژول `iot_sensor_integrity.ingestion.mqtt_bridge` یک MQTT 5 Subscriber جداگانه است. این ماژول داده را تفسیر یا دوباره امضا نمی‌کند؛ بایت‌های payload و پنج ویژگی احراز هویت MQTT را به همان مسیر `POST /api/v1/measurements` منتقل می‌کند. در نتیجه زنجیرهٔ موجود API همچنان مرجع احراز هویت HMAC-SHA256، کنترل Timestamp/Nonce، Replay Guard، اعتبارسنجی Schema، محدودیت اندازه و ثبت اتمیک Measurement+Audit است.

این طراحی از ایجاد دو پیاده‌سازی متفاوت برای امنیت دستگاه جلوگیری می‌کند. پل MQTT جایگزین API نیست و داده را مستقیماً در پایگاه داده نمی‌نویسد.

## ۲. قرارداد پیام

- Topic دقیق: `iot/v1/devices/{device_id}/measurements`
- MQTT Protocol: نسخه ۵
- QoS: سطح ۱؛ تحویل QoS 0 پردازش نمی‌شود.
- Payload: دقیقاً همان آرایه JSON مورد قبول HTTP، با بایت‌های بدون تغییر.
- MQTT User Properties الزامی: `x-device-id`، `x-key-id`، `x-timestamp`، `x-nonce` و `x-signature`.

مقادیر User Property باید با Headerهای HTTP متناظر یکسان باشند. شناسه داخل Topic با `x-device-id` مقایسه می‌شود. ویژگی تکراری، ویژگی ناقص، Topic نامعتبر یا عدم تطابق شناسه، پیش از ارسال به API رد می‌شود.

دستگاه باید HMAC را دقیقاً برای `POST` و مسیر `/api/v1/measurements` و روی بایت‌های خام payload محاسبه کند؛ یعنی از همان قرارداد تابع `sign_request` استفاده شود. تغییر whitespace، ترتیب یا encoding بایت‌های JSON پس از امضا باعث رد درخواست خواهد شد.

## ۳. نمونه تولید پیام امضاشده

نمونه زیر فقط قرارداد امضا و انتشار را نشان می‌دهد. اتصال دستگاه به Broker باید با گواهی معتبر دستگاه و ACL محدود به Topic اختصاصی همان دستگاه انجام شود.

```python
import json
import time

from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.properties import Properties

from iot_sensor_integrity.security.auth import sign_request

device_id = "device-01"
key_id = "key-01"
secret = b"replace-with-a-secret-of-at-least-32-bytes"

payload = [{
    "timestamp": "2026-12-20T12:00:00Z",
    "event_time": "2026-12-20T11:59:59Z",
    "sensor_id": "temperature-01",
    "sensor_type": "temperature",
    "value": 24.7,
    "unit": "degC",
    "sequence_number": 104,
    "source_record_id": "temperature-01:104",
}]
raw_body = json.dumps(
    payload, separators=(",", ":"), ensure_ascii=False
).encode("utf-8")

headers = sign_request(
    secret,
    "POST",
    "/api/v1/measurements",
    device_id,
    key_id,
    raw_body,
    timestamp=int(time.time()),
)

properties = Properties(PacketTypes.PUBLISH)
properties.UserProperty = [
    (name.lower(), value) for name, value in headers.items()
]

topic = f"iot/v1/devices/{device_id}/measurements"
result = mqtt_client.publish(
    topic, payload=raw_body, qos=1, properties=properties
)
result.wait_for_publish()
```

در برنامه واقعی، `mqtt_client` باید با MQTT 5 و تنظیمات TLS Broker ساخته شود؛ Secret نباید در کد یا فایل نسخه‌بندی‌شده قرار گیرد. Nonce باید برای هر پیام یکتا باشد.

## ۴. نصب و اجرا

نصب پل:

```bash
pip install -e ".[mqtt]"
```

ابتدا API احرازشده را جداگانه اجرا کنید. در نمونه توسعه محلی می‌توان از SQLite و Memory Replay Guard استفاده کرد؛ در Production، متغیرهای `IOT_ENV=production`، `IOT_POSTGRES_URL` و `IOT_REDIS_URL` مطابق راهنمای API باید تنظیم شوند و TLS API از طریق Reverse Proxy معتبر فراهم شود.

سپس متغیرهای زیر را برای پل تعریف کنید:

| متغیر | اجباری | مقدار/نقش |
|---|---:|---|
| `IOT_MQTT_BROKER_HOST` | بله | نام میزبان Broker |
| `IOT_MQTT_CA_CERTFILE` | بله | CA مورد اعتماد برای اعتبارسنجی گواهی Broker |
| `IOT_MQTT_CLIENT_CERTFILE` | بله | گواهی کلاینت پل برای mTLS |
| `IOT_MQTT_CLIENT_KEYFILE` | بله | کلید خصوصی کلاینت پل |
| `IOT_MQTT_BROKER_PORT` | خیر | پیش‌فرض 8883 |
| `IOT_MQTT_API_URL` | خیر | پیش‌فرض `http://127.0.0.1:8000/api/v1/measurements`؛ HTTP فقط برای loopback مجاز است |
| `IOT_MQTT_CLIENT_ID` | خیر | شناسه کلاینت پل |
| `IOT_MQTT_TOPIC_PREFIX` | خیر | پیش‌فرض `iot/v1/devices` |
| `IOT_MQTT_KEEPALIVE_SECONDS` | خیر | پیش‌فرض 60 |
| `IOT_MQTT_REQUEST_TIMEOUT_SECONDS` | خیر | پیش‌فرض 10 |
| `IOT_MQTT_MAX_PAYLOAD_BYTES` | خیر | پیش‌فرض 1,000,000؛ سقف پیکربندی 10,000,000 |

اجرای پل:

```bash
iot-integrity-mqtt-bridge
```

پل با MQTT 5 وصل می‌شود، اعتبارسنجی گواهی Broker را غیرفعال نمی‌کند و با گواهی/کلید کلاینت خود mTLS برقرار می‌سازد. اگر TLS، فایل CA یا گواهی کلاینت موجود نباشد، تنظیمات در زمان ساخت پل رد می‌شوند.

## ۵. سیاست ACK و تحویل مجدد

- پاسخ موفق 2xx از API: پیام MQTT تأیید می‌شود.
- پاسخ قطعی 4xx به‌جز 408، 425 و 429: پیام تأیید می‌شود؛ API درخواست معتبر/نامعتبر را در Audit خودش ثبت کرده است.
- پاسخ 408/425/429، پاسخ 5xx یا خطای ارتباط با API: پیام ACK نمی‌شود تا Broker بتواند آن را دوباره تحویل دهد.
- وقتی `online_consumer` به API تزریق شده باشد، 425 نشان‌دهنده Sequence Gap و 429 نشان‌دهنده پرشدن صف محدود است؛ هر دو Retry می‌شوند. پاسخ 201 می‌تواند نتیجه `processed` یا `duplicate` را برای هر رکورد شامل کند.
- پیام QoS 1 پس از پذیرش API و پیش از ACK ممکن است دوباره تحویل شود. اگر همان Nonce ارسال شود، Replay Guard پاسخ 401 می‌دهد و پل آن تحویل را خاتمه می‌دهد. اگر دستگاه همان رکورد را با Nonce جدید ارسال کند، Replay Ledger مسیر Online Stream آن را `duplicate` تشخیص می‌دهد و نتیجه قبلی را بدون Update مجدد Detector بازمی‌گرداند.
- پیام Sequence Gap با 425 بدون ACK می‌ماند؛ با رسیدن Sequence مفقود، Broker پیام‌های عقب‌مانده را دوباره تحویل می‌دهد. Replay قطعی 409 با Audit ثبت و ACK می‌شود.

پیام‌های دارای Topic/metadata نامعتبر یا payload بزرگ در خود پل رد و ACK می‌شوند تا پیام معیوب دائماً در صف Broker نچرخد. این ردهای پیش از API، Audit پایگاه داده API را تولید نمی‌کنند؛ لاگ پل تنها نوع خطا/وضعیت را ثبت می‌کند و payload، امضا، Secret یا Nonce را لاگ نمی‌کند.

## ۶. الزامات Broker و استقرار Production

Online Stream Consumer از طریق پارامتر `online_consumer` در `create_app` تزریق می‌شود و برای هر Device باید پیش از شروع دریافت، مرجع سالم تمام حسگرهای آن با `OnlineStreamProcessor.register_device` ثبت شود. در صورت عدم تزریق Consumer، API رفتار ذخیره‌سازی قبلی را حفظ می‌کند و تشخیص Online اجرا نمی‌شود.

این مخزن Broker را نصب یا پیکربندی نمی‌کند. پیش از استفاده واقعی باید:
1. Broker، گواهی‌های TLS، زنجیره CA، تمدید و ابطال گواهی‌ها را مدیریت کند.
2. احراز هویت دستگاه با mTLS در Broker فعال شود و ACL هر دستگاه فقط Topic همان `device_id` را اجازه دهد.
3. هویت و ACL کلاینت پل از هویت/ACL دستگاه‌ها جدا باشد؛ پل فقط Topicهای measurements مورد نیاز را Subscribe کند.
4. Broker برای QoS 1، session persistence، محدودیت صف، message expiry و سیاست retry مناسب بار واقعی پیکربندی شود.
5. API از مسیر شبکه داخلی امن در دسترس پل باشد؛ endpoint عمومی بدون TLS در Production مجاز نیست.
6. مانیتورینگ اتصال Broker، صف پیام‌های معوق، نرخ redelivery، latency API و خطاهای ACK/HTTP به سامانه عملیاتی متصل شود.

mTLS کلاینت پل به Broker به‌تنهایی جایگزین mTLS و ACL مجزای دستگاه‌های منتشرکننده نیست. هر دو مرز باید در پیکربندی Broker اعمال شوند.

## ۷. آزمون و موارد باز

آزمون‌های `tests/test_mqtt_bridge.py` موارد زیر را پوشش می‌دهند: نگاشت بایت‌های خام و User Propertyها، اعتبارسنجی واقعی HMAC با verifier مشترک HTTP، تطبیق Topic و Device ID، metadata تکراری/ناقص، سقف payload، رفتار ACK برای پاسخ‌های موقت/قطعی، QoS 0، الزام TLS دوطرفه و اعتبارسنجی URL API. Job مستقل `mqtt-bridge` وابستگی Paho MQTT 5، آزمون‌ها و Ruff را اجرا می‌کند.

تست‌های API با Consumer تزریق‌شده نیز پردازش جدید، تحویل Duplicate، Sequence Gap/425 و Backpressure/429 را کنترل می‌کنند؛ `tests/test_online_stream.py` ترتیب، Replay، Restart و رقابت دو پردازه را روی SQLite می‌آزماید و CI PostgreSQL مسیر Role/CAS را بررسی می‌کند. این شواهد، آزمون نرم‌افزاری را ثابت می‌کنند؛ هنوز معادل آزمون Broker واقعی با CA/گواهی‌های صادرشده، ACL چنددستگاهی، failover، فشار/ظرفیت، retention و پذیرش Gateway/HIL نیستند. این اقلام در چک‌لیست تحویل نهایی باز باقی می‌مانند.

</div>

## ارتباط با معماری جامع احراز هویت

گواهی mTLS معرفی‌شده در این راهنما هویت کلاینت Bridge به Broker را بیان می‌کند؛ گواهی دستگاه‌های منتشرکننده و ACL مخصوص Topic باید جداگانه در Broker اعمال شوند. HMAC payload همچنان توسط HTTP API اعتبارسنجی می‌شود. برای تفکیک Credential دستگاه، گواهی/کلید Bridge، OIDC و Bearer مانیتورینگ، به `AUTHENTICATION_CREDENTIALS_MATRIX.md` و `AUTHENTICATION_ARCHITECTURE.md` مراجعه کنید.

