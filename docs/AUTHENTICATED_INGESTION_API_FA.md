# راهنمای API دریافت داده با احراز هویت دستگاه

این API مسیر HTTP دستگاه و یک Endpoint مدیریتی اختیاری برای کاربران انسانی دارد. مسیر داده حسگر از **HMAC-SHA256 دستگاه** استفاده می‌کند؛ مسیر مشاهده رجیستری مدل از **OIDC/JWT Access Token خارجی و RBAC** استفاده می‌کند. این دو credential مستقل‌اند؛ MQTT در این نسخه پیاده نشده است.

## ۱. نصب

برای اجرای API همراه با PostgreSQL و Replay Store توزیع‌شده:

```bash
pip install -e ".[api,database,auth-distributed]"
```

برای اجرای محلی می‌توان `database` و `auth-distributed` را حذف کرد؛ در این حالت SQLite و `MemoryReplayGuard` استفاده می‌شوند. در محیط Production، استفاده از حافظه محلی برای Replay Guard مجاز نیست و `IOT_REDIS_URL` و `IOT_POSTGRES_URL` اجباری‌اند.

## ۲. متغیرهای محیطی

نمونهٔ متغیرها (مقادیر نمایشی‌اند و باید با Secret واقعی جایگزین شوند):

```bash
export IOT_ENV=production
export IOT_DEVICE_KEYS_JSON='{"device-plant-01":{"key-v1":"REPLACE_WITH_AT_LEAST_32_RANDOM_BYTES"}}'
export IOT_REDIS_URL='redis://127.0.0.1:6379/2'
export IOT_POSTGRES_URL='postgresql+psycopg://iot_app:CHANGE_ME@127.0.0.1:5432/iot_integrity'
export IOT_AUTH_MAX_CLOCK_SKEW=300
export IOT_AUTH_NONCE_TTL=600
```

- کلید HMAC باید برای هر Device/Key ID مجزا، حداقل ۳۲ بایت تصادفی باشد.
- کلیدها از `IOT_DEVICE_KEYS_JSON` یا فایل Secret معرفی‌شده با `IOT_DEVICE_KEYS_JSON_FILE` خوانده می‌شوند؛ تعریف هم‌زمان دو منبع رد می‌شود. اتصال مستقیم به KMS، HSM یا Vault هنوز پیاده‌سازی نشده است. در Production فایل باید خارج از Git، فقط‌خواندنی و با دسترسی محدود به فرایند API mount شود. پس از جایگزینی اتمیک فایل، `DeviceKeyStore.reload_from_environment()` می‌تواند Mapping کلیدهای همان پردازه را با اعتبارسنجی کامل و تعویض اتمیک تازه کند؛ در صورت شکست، کلیدهای قبلی حفظ می‌شوند. تمام Workerها باید جداگانه Refresh شوند و endpoint مدیریتی یا watcher خودکار وجود ندارد.
- `IOT_AUTH_NONCE_TTL` باید حداقل دو برابر `IOT_AUTH_MAX_CLOCK_SKEW` باشد.
- محیط Production در نبود Redis یا PostgreSQL به حافظه/SQLite fallback نمی‌کند و در Startup شکست می‌خورد.

## ۳. اجرای سرور

برای اجرای محلی:

```bash
IOT_ENV=development uvicorn iot_sensor_integrity.api:create_app --factory --host 127.0.0.1 --port 8000
```

در Windows PowerShell متغیرها را با `$env:NAME = "value"` تنظیم کنید. در Production، TLS را با Reverse Proxy یا Load Balancer معتبر خاتمه دهید؛ این برنامه به‌تنهایی TLS termination یا مدیریت گواهی را پیاده‌سازی نمی‌کند. API را بدون لایه TLS در معرض شبکه عمومی قرار ندهید.

## ۴. مسیر درخواست

`POST /api/v1/measurements`

درخواست باید `Content-Type: application/json` و بدنهٔ آرایه‌ای از رکوردها داشته باشد:

```json
[
  {
    "timestamp": "2026-12-20T12:00:00Z",
    "event_time": "2026-12-20T11:59:59Z",
    "sensor_id": "temperature-01",
    "sensor_type": "temperature",
    "value": 34.2,
    "unit": "degC",
    "sequence_number": 17,
    "source_record_id": "temperature-01:17"
  }
]
```

فیلدهای `timestamp`, `sensor_id`, `sensor_type`, `value`, `unit` و `sequence_number` اجباری‌اند. `event_time` در صورت حذف برابر timestamp در نظر گرفته می‌شود. `source_record_id` اختیاری است؛ در صورت حذف، یک شناسه بر پایه Device ID و Sequence Number ساخته می‌شود.

این فیلدها از سوی دستگاه پذیرفته نمی‌شوند، چون باید توسط سرور یا فرآیند ارزیابی تولید شوند: `received_at`, `label`, `point_label`, `attack_type`, `attack_event_id`, `original_value`, `predicted_label`, `anomaly_score`. دادهٔ خام و Ground Truth باید از هم جدا بمانند.

در صورت ارسال `device_id` در بدنه، مقدار آن باید دقیقاً با Device ID احرازشده در Header برابر باشد؛ مقدار نهایی همیشه از Header امضاشده گرفته می‌شود. هر Sensor ID نیز به Device ID، نوع حسگر و واحد ثبت‌شده مقید است و تغییر مالکیت یا Metadata آن رد می‌شود.

## ۵. امضای درخواست

دستگاه باید بایت‌های دقیق بدنه را امضا کند؛ JSON را پس از امضا نباید دوباره serialize یا تغییر داد:

```python
import json
import requests

from iot_sensor_integrity.security.auth import sign_request

device_id = "device-plant-01"
key_id = "key-v1"
secret = b"REPLACE_WITH_AT_LEAST_32_RANDOM_BYTES"

payload = [{
    "timestamp": "2026-12-20T12:00:00Z",
    "sensor_id": "temperature-01",
    "sensor_type": "temperature",
    "value": 34.2,
    "unit": "degC",
    "sequence_number": 17,
}]
body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

headers = {
    "Content-Type": "application/json",
    **sign_request(
        secret,
        "POST",
        "/api/v1/measurements",
        device_id,
        key_id,
        body,
    ),
}
response = requests.post(
    "http://127.0.0.1:8000/api/v1/measurements",
    data=body,
    headers=headers,
    timeout=10,
)
response.raise_for_status()
print(response.json())
```

Headerهای امنیتی عبارت‌اند از:

| Header | نقش |
|---|---|
| `X-Device-ID` | هویت دستگاه |
| `X-Key-ID` | شناسه نسخه/کلید |
| `X-Timestamp` | زمان Unix امضاشده |
| `X-Nonce` | مقدار تصادفی یک‌بارمصرف |
| `X-Signature` | HMAC-SHA256 درخواست canonical |

ترتیب کنترل در سرور: محدودیت بدنه و Content-Type، اعتبارسنجی Timestamp، بازیابی کلید، محاسبه و مقایسهٔ constant-time امضا، Claim اتمیک Nonce، سپس JSON parsing و validation. درخواست دارای Nonce تکراری رد می‌شود. در محیط چند Worker، Redis با `SET NX EX` از Claim تکراری جلوگیری می‌کند.

## ۶. پاسخ و خطا

پاسخ موفق با HTTP 201:

```json
{
  "status": "accepted",
  "device_id": "device-plant-01",
  "accepted_records": 1,
  "warnings": [],
  "request_id": "returned-request-id"
}
```

| HTTP | معنی |
|---|---|
| 201 | دستهٔ معتبر پذیرفته و ذخیره شد |
| 400 | JSON یا مسیر امضاشده نامعتبر؛ Query String پذیرفته نیست |
| 401 | امضا، Timestamp، Key ID یا Nonce معتبر نیست |
| 403 | Device ID داخل بدنه با Device ID احرازشده مغایرت دارد |
| 413 | بدنه بزرگ‌تر از ۱ مگابایت یا بیش از ۵۰۰۰ رکورد |
| 415 | Content-Type باید application/json باشد |
| 422 | Schema، نوع داده یا فیلدهای سرور-مالک معتبر نیست |
| 503 | ذخیره‌سازی، Replay protection یا Audit Store در دسترس نیست؛ Batch تأییدنشده Commit نمی‌شود |

تمام پاسخ‌های مسیر ingestion شامل Header `X-Request-ID` هستند؛ همین شناسه در پاسخ موفق نیز با فیلد `request_id` بازگردانده می‌شود و در `system_logs` قابل جست‌وجو است. درخواست‌های ردشده/خطا نیز Audit می‌شوند؛ Device ID تنها پس از تأیید HMAC به رخداد نسبت داده می‌شود. در درخواست موفق، Measurement و Audit در یک Transaction مشترک Commit می‌شوند. اگر درج Audit شکست بخورد، Batch ذخیره نمی‌شود و پاسخ 503 برمی‌گردد.

مسیر `GET /healthz` سلامت Storage و در صورت پشتیبانی Replay Guard، دسترس‌پذیری Redis را بررسی می‌کند. خرابی Replay protection پاسخ 503 دارد.

## ۷. محدودیت‌های صریح

- این مخزن صفحه Login، حساب کاربری، Password Reset، صدور JWT/Refresh Token یا MFA ندارد؛ اما Access Token صادرشده از IdP خارجی را با JWKS و RBAC برای `GET /api/v1/admin/models` اعتبارسنجی می‌کند.
- تنظیمات و مثال OIDC در [راهنمای OIDC/RBAC](OIDC_RBAC_FA.md) آمده است.
- API فعلی HTTP است؛ MQTT Broker، mutual TLS دستگاه، QoS و مدیریت پیام MQTT در این محدوده نیست.
- HMAC ثابت نمی‌کند اندازه‌گیری فیزیکی درست است؛ دستگاهِ دارای کلید معتبر می‌تواند مقدار غلط اما امضاشده بفرستد.
- TLS termination، rate limiting توزیع‌شده، KMS/Vault/HSM، هماهنگی چرخش/ابطال کلید میان Workerها و Hostها، Redis Failover/ACL/TLS/persistence و PostgreSQL least privilege باید در استقرار Production جداگانه تکمیل شوند. Reload فایل‌محور در کد وجود دارد، اما جانشین KMS، مدیریت مرکزی یا Runbook عملیاتی نیست.
- `MemoryReplayGuard` فقط برای توسعه محلی/تک‌پردازه است و در Production صریحاً رد می‌شود.

## ۸. آزمون

`tests/integration/test_ingestion_api.py` مسیرهای امضای معتبر، Replay، دستکاری بدنه، جعل شناسه دستگاه، تزریق Ground Truth، Timestamp نامعتبر، Content-Type/Query String، Audit شناسه جعلی/معتبر، شکست Audit و Rollback اتمیک SQLite را پوشش می‌دهد. Integration test PostgreSQL 16 نیز Commit اتمیک Measurement و Audit را بررسی می‌کند.
