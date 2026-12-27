# راهنمای API دریافت داده با احراز هویت دستگاه

این API مسیر HTTP دستگاه و دو Endpoint مدیریتی اختیاری برای کاربران انسانی دارد. مسیر داده حسگر از **HMAC-SHA256 دستگاه** استفاده می‌کند؛ مسیر مشاهده رجیستری و Reload کلید دستگاه از **OIDC/JWT Access Token خارجی و RBAC/Scope** استفاده می‌کنند. این Credentialها مستقل‌اند. برای دریافت MQTT 5، پل جداگانه‌ای پیام خام و ویژگی‌های HMAC را به همین Endpoint منتقل می‌کند؛ احراز هویت و Replay همچنان در مسیر HTTP انجام می‌شوند. جزئیات قرارداد MQTT، mTLS سمت پل و ACK در [راهنمای پل MQTT](MQTT_BRIDGE_FA.md) آمده است.

## ۱. نصب

برای اجرای API همراه با PostgreSQL و Replay Store توزیع‌شده:

```bash
pip install -e ".[api,database,auth-distributed]"
```

برای اجرای محلی می‌توان `database` و `auth-distributed` را حذف کرد؛ در این حالت SQLite، `MemoryReplayGuard` و `MemorySlidingWindowRateLimiter` استفاده می‌شوند. در محیط Production، استفاده از حافظه محلی برای Replay Guard یا Rate Limiter مجاز نیست و `IOT_REDIS_URL` و `IOT_POSTGRES_URL` اجباری‌اند. همان Redis client برای Replay و Rate Limit با عملیات اتمیک Lua استفاده می‌شود.

## ۲. متغیرهای محیطی

نمونهٔ متغیرها (مقادیر نمایشی‌اند و باید با Secret واقعی جایگزین شوند):

```bash
export IOT_ENV=production
# Mount the key map from a secret manager; do not put production keys in environment text files.
export IOT_DEVICE_KEYS_JSON_FILE='/run/secrets/iot_device_keys.json'
# TLS and both Redis ACL username/password are mandatory for shared production replay state.
export IOT_REDIS_URL='rediss://default:REDACTED@redis.example.internal:6380/2'
# Require CA trust and hostname verification for the PostgreSQL runtime role.
export IOT_POSTGRES_URL='postgresql+psycopg://iot_app:REDACTED@db.example.internal:5432/iot_integrity?sslmode=verify-full'
export IOT_AUTH_MAX_CLOCK_SKEW_SECONDS=300
export IOT_AUTH_NONCE_TTL_SECONDS=600
```

- کلید HMAC باید برای هر Device/Key ID مجزا، حداقل ۳۲ بایت تصادفی باشد.
- کلیدها از `IOT_DEVICE_KEYS_JSON` یا فایل Secret معرفی‌شده با `IOT_DEVICE_KEYS_JSON_FILE` خوانده می‌شوند؛ تعریف هم‌زمان دو منبع رد می‌شود. اتصال مستقیم به KMS، HSM یا Vault هنوز پیاده‌سازی نشده است. در Production فایل باید خارج از Git، فقط‌خواندنی و با دسترسی محدود به فرایند API mount شود. پس از جایگزینی اتمیک فایل، `DeviceKeyStore.reload_from_environment()` می‌تواند Mapping کلیدهای همان پردازه را با اعتبارسنجی کامل و تعویض اتمیک تازه کند؛ در صورت شکست، کلیدهای قبلی حفظ می‌شوند. Endpoint مدیریتی `POST /api/v1/admin/device-keys/reload` فقط Key Store پردازه دریافت‌کننده را Reload می‌کند و watcher خودکار ندارد. برای اجرای ترتیبی عملیات روی چند پردازه، CLI اپراتوری `iot-integrity-reload-device-keys` فهرست صریح URLهای مستقیم Workerها را فراخوانی می‌کند؛ URL مربوط به Load Balancer جای فهرست مستقیم Workerها نیست. این CLI Service Discovery، فهرست خودکار ناوگان یا Rollback توزیع‌شده فراهم نمی‌کند. جزئیات پیکربندی و بازیابی در [Runbook چرخش و ابطال کلید دستگاه](DEVICE_KEY_ROTATION_RUNBOOK_FA.md) آمده است.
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

در Production، API قبل از اتصال سرویس‌ها URLها را Fail-Closed بررسی می‌کند: Redis باید `rediss://` باشد و PostgreSQL باید با `postgresql+psycopg://` و پارامتر `sslmode=verify-full` تنظیم شود. گواهی CA و نام میزبان باید معتبر باشند.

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
| 429 | بودجه درخواست احرازشده دستگاه در پنجره لغزان تمام شده است؛ `Retry-After` زمان انتظار را برمی‌گرداند |
| 503 | ذخیره‌سازی، Replay protection، Rate Limiter یا Audit Store در دسترس نیست؛ Batch تأییدنشده Commit نمی‌شود |

تمام پاسخ‌های مسیر ingestion شامل Header `X-Request-ID` هستند؛ همین شناسه در پاسخ موفق نیز با فیلد `request_id` بازگردانده می‌شود و در `system_logs` قابل جست‌وجو است. درخواست‌های ردشده/خطا نیز Audit می‌شوند؛ Device ID تنها پس از تأیید HMAC به رخداد نسبت داده می‌شود. در درخواست موفق، Measurement و Audit در یک Transaction مشترک Commit می‌شوند. اگر درج Audit شکست بخورد، Batch ذخیره نمی‌شود و پاسخ 503 برمی‌گردد.

مسیر `GET /healthz` سلامت Storage، Replay Guard و Device Rate Limiter را بررسی می‌کند. در Production، هر دو قابلیت امنیتی Replay و Rate Limit روی Redis مشترک اجرا می‌شوند؛ خرابی هرکدام پاسخ 503 و عدم پذیرش داده ایجاد می‌کند. محدودسازی پس از HMAC موفق و بر اساس Device ID تأییدشده اعمال می‌شود، نه Header جعلی یا ناشناس. API هدرهای `X-RateLimit-Limit` و `X-RateLimit-Remaining` را بازمی‌گرداند و برای پاسخ 429 مقدار `Retry-After` را تنظیم می‌کند.

## ۷. مدیریت OIDC و Endpoint چرخش کلید

برای مشاهده رجیستری، مسیر `GET /api/v1/admin/models` به Role مجاز و Scope `models:read` نیاز دارد. برای Reload کلید دستگاه، مسیر `POST /api/v1/admin/device-keys/reload` به Roleهای تعریف‌شده در `IOT_OIDC_KEY_ROTATION_ROLES` (پیش‌فرض `administrator`) و Scope اختصاصی `device-keys:rotate` نیاز دارد.

نمونه درخواست داخلی:

```bash
curl -X POST \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  https://api.example.org/api/v1/admin/device-keys/reload
```

پاسخ موفق با `scope=this_api_process` تنها Reload همان پردازه را تأیید می‌کند. برای استقرار چند Worker/Host، ابزار `iot-integrity-reload-device-keys` فهرست صریح URLهای مستقیم Workerها را به‌ترتیب فراخوانی می‌کند؛ از `--dry-run` برای اعتبارسنجی مقصدها پیش از ارسال درخواست استفاده کنید. Bearer Token با متغیر `IOT_DEVICE_KEY_RELOAD_BEARER_TOKEN` از Secret Store به محیط اپراتور تزریق می‌شود و نباید در آرگومان CLI یا Git قرار گیرد. مقصدهای غیرمحلی باید HTTPS باشند؛ CLI Redirect را دنبال نمی‌کند و نتیجه هر پردازه را با `status=reloaded`، `scope=this_api_process` و `request_id` بررسی می‌کند. Exit Code صفر موفقیت همه مقصدها، یک نتیجه جزئی/نامطمئن و دو پیکربندی محلی نامعتبر را نشان می‌دهد. فهرست Workerها باید از Orchestrator معتبر تأمین شود؛ CLI Service Discovery یا Rollback خودکار ندارد. برای پیکربندی کامل و رویه شکست جزئی، [Runbook چرخش و ابطال کلید دستگاه](DEVICE_KEY_ROTATION_RUNBOOK_FA.md) را ببینید.

Endpoint چرخش کلید ابتدا رخداد intent را با `event_type=security.credential_management` در `system_logs` ثبت می‌کند. اگر این ثبت شکست بخورد، Reload انجام نمی‌شود. پس از عملیات نیز رخداد موفقیت/شکست ثبت می‌شود. در صورت شکست Audit نهایی بعد از Reload، پاسخ 503 شامل این هشدار است که وضعیت Worker باید بررسی شود.

## ۸. محدودیت‌های صریح

- این مخزن صفحه Login، حساب کاربری، Password Reset، صدور JWT/Refresh Token یا MFA ندارد؛ اما Access Token صادرشده از IdP خارجی را با JWKS و RBAC برای `GET /api/v1/admin/models` و `POST /api/v1/admin/device-keys/reload` اعتبارسنجی می‌کند.
- تنظیمات و مثال OIDC در [راهنمای OIDC/RBAC](OIDC_RBAC_FA.md) آمده است.
- Endpoint دریافت دستگاه در این API از HTTP استفاده می‌کند؛ آداپتور MQTT 5 در `src/iot_sensor_integrity/ingestion/mqtt_bridge.py` پیام‌ها را به همین Endpoint Forward می‌کند. پل برای اتصال خودش به Broker، mTLS و QoS 1 را اجباری می‌کند؛ mTLS/ACL دستگاه‌های منتشرکننده باید جداگانه در Broker تنظیم و با گواهی واقعی آزمایش شوند. Broker واقعی در CI فعلی راه‌اندازی نشده است.
- HMAC ثابت نمی‌کند اندازه‌گیری فیزیکی درست است؛ دستگاهِ دارای کلید معتبر می‌تواند مقدار غلط اما امضاشده بفرستد.
- TLS termination، KMS/Vault/HSM، مدیریت مرکزی چرخه عمر و کشف ناوگان Workerها، Rollback توزیع‌شده، Redis Failover/ACL/TLS/persistence و PostgreSQL least privilege باید در استقرار Production جداگانه تکمیل شوند. CLI اپراتوری، Reload ترتیبی فهرست صریح Workerها را پیاده‌سازی می‌کند، اما جایگزین Service Discovery یا کنترل‌کننده دائمی ناوگان نیست. Rate limiting توزیع‌شده با پنجره لغزان Lua در Redis پیاده‌سازی و در CI چندWorker آزمایش شده است؛ ظرفیت/سیاست نهایی باید با حجم ترافیک واقعی تنظیم شود.
- `MemoryReplayGuard` فقط برای توسعه محلی/تک‌پردازه است و در Production صریحاً رد می‌شود.

## ۹. آزمون

`tests/integration/test_ingestion_api.py` مسیرهای امضای معتبر، Replay، دستکاری بدنه، جعل شناسه دستگاه، تزریق Ground Truth، Timestamp نامعتبر، Content-Type/Query String، Audit شناسه جعلی/معتبر، شکست Audit، محدودیت نرخ 429 و Fail-Closed در قطع Rate Limiter و Rollback اتمیک SQLite را پوشش می‌دهد. `tests/integration/test_redis_rate_limiter.py` نیز ۱۶ تلاش هم‌زمان از دو Client مستقل را برای سقف مشترک Redis 7 بررسی می‌کند. `tests/integration/test_oidc_api.py` مسیرهای Role/Scope، Reload موفق همان پردازه، شکست امن پیکربندی جدید و Fail-Closed در صورت خرابی Audit Store را برای Endpoint چرخش کلید می‌آزماید. Integration test PostgreSQL 16 نیز Commit اتمیک Measurement و Audit را بررسی می‌کند.
