<div dir="rtl" align="right">

# راهنمای کدبه‌کد احراز هویت و اعتبارنامه‌ها

**مخزن:** `iot-sensor-integrity-mentor-kit`  
**تهیه‌کننده:** حمید یارعلی  
**مسیر کد:** `src/iot_sensor_integrity/security/auth.py`

## ۱. محدوده واقعی پیاده‌سازی

احراز هویت موجود در این مخزن، احراز هویت درخواست دستگاه و حفاظت از تمامیت پیام است. این کد یک ماژول Python است و به‌تنهایی وب‌سرور، REST endpoint، API Gateway، صفحه Login یا سامانه مدیریت کاربران ایجاد نمی‌کند.

| قابلیت | پیاده‌سازی واقعی |
|---|---|
| کلید اختصاصی دستگاه | `DeviceKeyStore` و متغیر محیطی |
| ساخت Canonical Request | `canonical_request` |
| امضای درخواست | `sign_request` با HMAC-SHA256 |
| بررسی امضا | `verify_request` با `hmac.compare_digest` |
| محدودیت زمانی | `AuthSettings` و Timestamp Validator |
| جلوگیری از Replay | `MemoryReplayGuard` و آداپتور توزیع‌شده `RedisReplayGuard` |
| اعتبارسنجی بدنه و واحد فیزیکی | در لایه Ingestion/Validation؛ پس از احراز هویت |
| TLS | الزام محیط استقرار؛ در این ماژول سرور TLS وجود ندارد |
| احراز هویت کاربر انسانی | OIDC Access Token خارجی با `OIDCVerifier` اعتبارسنجی می‌شود |
| RBAC | نقش‌های Claim روی `GET /api/v1/admin/models` اعمال می‌شوند |
| صدور JWT، Password Reset و Refresh Token | توسط IdP خارجی؛ در این مخزن صادر نمی‌شوند |

بنابراین، عبارت «احراز هویت» در مستندات این ماژول به دستگاه/درخواست اشاره دارد، نه Login کاربران.

## ۲. اجزای کد و مسئولیت آن‌ها

### ۲-۱. `DeviceKeyStore`

این کلاس کلید یک دستگاه را با دو شناسه پیدا می‌کند: `device_id` و `key_id`. تابع `from_environment()` مقدار `IOT_DEVICE_KEYS_JSON` را می‌خواند، JSON را Parse می‌کند و وجود کلیدهای حداقل ۳۲ بایتی را کنترل می‌کند. تابع `get(device_id, key_id)` در صورت ناشناخته بودن دستگاه یا شناسه کلید، Fail-Closed عمل می‌کند.

نمونه ساختاری `.env.example`:

```dotenv
IOT_DEVICE_KEYS_JSON={"sensor-01":{"key-v1":"REPLACE_WITH_RANDOM_SECRET"}}
IOT_AUTH_MAX_CLOCK_SKEW_SECONDS=300
IOT_AUTH_NONCE_TTL_SECONDS=600
```

این مقدار Placeholder است و نباید به‌عنوان Secret واقعی استفاده شود. برای ساخت Secret تصادفی:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

شناسه کلید Secret نیست؛ مقدار Secret باید خارج از Git، Log و فایل‌های مستندات نگهداری شود.

### ۲-۲. `canonical_request`

تابع امضا، نمای یکنواخت و قابل بازسازی درخواست را به بایت‌های UTF-8 تبدیل می‌کند:

```text
METHOD
PATH
DEVICE_ID
KEY_ID
TIMESTAMP
NONCE
SHA256(BODY)
```

متد به حروف بزرگ تبدیل می‌شود. هش بدنه باعث می‌شود تغییر یک بایت از Payload، امضای مورد انتظار را تغییر دهد. فرستنده و گیرنده باید دقیقاً قرارداد واحدی داشته باشند؛ حتی تفاوت در مسیر، ترتیب فیلدها یا کدگذاری بدنه می‌تواند امضا را نامعتبر کند.

### ۲-۳. `sign_request`

این تابع در سمت دستگاه یا Gateway اجرا می‌شود: Timestamp از ساعت Unix گرفته می‌شود، Nonce با مولد امن `secrets.token_urlsafe` تولید می‌شود، SHA-256 بدنه محاسبه و سپس HMAC-SHA256 تولید می‌شود.

```python
import json
from iot_sensor_integrity.security.auth import sign_request

payload = {
    "sensor_id": "temperature-01",
    "event_time": "2026-12-20T08:30:00Z",
    "sequence_number": 1204,
    "value": 24.7,
    "unit": "C",
}
body = json.dumps(
    payload, separators=(",", ":"), ensure_ascii=False
).encode("utf-8")

# Load this secret from a secure device-side secret store.
secret = b"REPLACE_WITH_A_RANDOM_SECRET_OF_AT_LEAST_32_BYTES"

headers = sign_request(
    secret=secret,
    method="POST",
    path="/api/v1/measurements",
    device_id="sensor-01",
    key_id="key-v1",
    body=body,
)
```

Headerهای ایجادشده: `X-Device-ID`، `X-Key-ID`، `X-Timestamp`، `X-Nonce` و `X-Signature`. این HMAC یک Bearer Token نیست؛ فقط برای همان متد، مسیر، زمان، Nonce و بدنه معتبر است.

### ۲-۴. `verify_request`

تابع سمت دریافت‌کننده به ترتیب زیر عمل می‌کند:

1. نام Headerها را بدون حساسیت به بزرگی/کوچکی حروف می‌خواند.
2. وجود پنج Header اجباری را کنترل می‌کند.
3. Timestamp را Parse و با پنجره Clock Skew مقایسه می‌کند.
4. کلید را با `device_id` و `key_id` پیدا می‌کند.
5. Canonical Request را مجدداً می‌سازد.
6. HMAC مورد انتظار را محاسبه و با `hmac.compare_digest` مقایسه می‌کند.
7. Nonce را به Replay Guard می‌سپارد.
8. فقط در صورت موفقیت، شناسه دستگاه احراز‌شده را برمی‌گرداند.

```python
from iot_sensor_integrity.security.auth import (
    AuthSettings,
    DeviceKeyStore,
    MemoryReplayGuard,
    verify_request,
)

key_store = DeviceKeyStore.from_environment()
replay_guard = MemoryReplayGuard(ttl_seconds=600)
settings = AuthSettings(
    max_clock_skew_seconds=300,
    nonce_ttl_seconds=600,
)

authenticated_device = verify_request(
    headers=request_headers,
    method="POST",
    path="/api/v1/measurements",
    body=raw_request_body,
    key_lookup=key_store.get,
    replay_guard=replay_guard,
    settings=settings,
)
# Continue with schema, unit and physical validation only after this point.
```

در مسیر فعلی این منطق در `src/iot_sensor_integrity/api/app.py` اجرا می‌شود: FastAPI بایت‌های خام را با محدودیت حجم می‌خواند، `verify_device_request` همان Method/Path/Headers/Body را به `verify_request` می‌دهد و فقط پس از اعتبارسنجی HMAC و Claim موفق Nonce، JSON Parse می‌شود.

## ۳. جریان درخواست از دستگاه تا ذخیره‌سازی

```mermaid
sequenceDiagram
    autonumber
    participant D as Sensor / Gateway
    participant API as FastAPI Ingestion API
    participant K as DeviceKeyStore
    participant H as HMAC Verifier
    participant R as Replay Guard
    participant V as Data Validator
    participant DB as Database

    D->>D: Serialize exact request bytes
    D->>D: Timestamp + Nonce + HMAC-SHA256
    D->>API: HTTP behind TLS proxy + 5 auth headers + body
    API->>K: Resolve device_id + key_id
    K-->>H: Device secret
    API->>H: method + path + headers + raw body
    H->>H: Clock-skew validation
    H->>H: Recompute HMAC and constant-time compare
    H->>R: Atomic nonce claim (Memory or Redis)
    R-->>H: New / duplicate / unavailable
    H-->>API: Authenticated device identity
    API->>V: Validate schema, type, unit and provenance
    V->>DB: Store raw record + audit outcome
    DB-->>D: Accept / reject

    Note over API,H: FastAPI endpoint is implemented; TLS termination remains an external deployment responsibility.
    Note over H,R: HMAC signature is request-bound, not a Bearer or JWT token.
```

نکته پیاده‌سازی: این مسیر در `POST /api/v1/measurements` پیاده‌سازی شده است. HTTPS باید در Reverse Proxy یا Load Balancer معتبر خاتمه یابد؛ خود FastAPI endpoint گواهی و TLS termination مدیریت نمی‌کند.

## ۴. Replay Guard: تفاوت حافظه و Redis

### حالت آموزشی: `MemoryReplayGuard`

- برای تست و اجرای تک‌پردازه مناسب است.
- قفل Thread برای جلوگیری از پذیرش هم‌زمان Nonce تکراری دارد.
- ظرفیت مشخص دارد و در زمان پرشدن، درخواست جدید را رد می‌کند؛ Nonceهای زنده را بی‌صدا حذف نمی‌کند.
- با Restart پاک می‌شود و بین چند Worker مشترک نیست.

### حالت چند Worker: `RedisReplayGuard`

در نسخه توسعه‌یافته، آداپتور Redis با یک عملیات اتمیک `SET key value NX EX ttl` اضافه شده است. این عملیات تضمین می‌کند فقط یکی از چند Worker می‌تواند Nonce مشخص را Claim کند. کلید Redis، Hash ترکیب Device ID و Nonce است و مقدار خام Nonce در نام کلید ذخیره نمی‌شود.

نصب اختیاری:

```bash
pip install -e ".[auth-distributed]"
```

نمونه راه‌اندازی:

```python
import os
import redis
from iot_sensor_integrity.security.auth import RedisReplayGuard

redis_client = redis.Redis.from_url(
    os.environ["REDIS_URL"],
    decode_responses=True,
    socket_connect_timeout=3,
    socket_timeout=3,
)
replay_guard = RedisReplayGuard(
    redis_client,
    ttl_seconds=600,
    key_prefix="iot:production:device-nonce:",
)
```

در صورت قطع Redis، آداپتور به‌صورت Fail-Closed خطای احراز هویت می‌دهد؛ نباید در زمان اختلال Redis به Memory Guard به‌صورت خودکار و بدون تصمیم امنیتی fallback کرد.

## ۵. مدیریت چرخه عمر کلید

| عملیات | وضعیت فعلی |
|---|---|
| کلید مستقل برای هر دستگاه | ساختار داده پشتیبانی می‌کند |
| چند `key_id` برای یک دستگاه | پشتیبانی می‌شود |
| حداقل طول Secret | ۳۲ بایت در UTF-8 بررسی می‌شود |
| نگهداری محیطی | پشتیبانی می‌شود |
| چرخش خودکار کلید | پیاده‌سازی نشده |
| ابطال مرکزی و فوری | API مدیریتی ندارد |
| KMS/HSM/Vault integration | پیاده‌سازی نشده |

برای چرخش دستی، Key ID جدید را کنار کلید فعلی در Key Provider منتشر کنید، دستگاه‌ها را به کلید جدید منتقل کنید، مصرف کلید قدیمی را پایش کنید و پس از پایان دوره سازگاری آن را حذف/ابطال کنید. این فرآیند باید با Audit و کنترل دسترسی انجام شود. بارگذاری مجدد کلیدها در پردازه‌های فعال، بسته به روش استقرار، نیازمند Restart امن یا سازوکار Refresh کنترل‌شده است.

## ۶. زمان و سیاست ضدبازپخش

Timestamp به‌صورت Unix seconds و با Clock Skew محدود بررسی می‌شود. اگر پنجره مجاز `S` ثانیه باشد، یک Timestamp می‌تواند در بازه تقریبی `2 × S` ثانیه پذیرفته شود. بنابراین TTL ذخیره Nonce باید حداقل همین بازه را پوشش دهد؛ در غیر این صورت یک درخواست ممکن است پس از انقضای Nonce هنوز از نظر Timestamp معتبر باشد. `AuthSettings` این شرط را اکنون کنترل می‌کند.

مقادیر پیش‌فرض نمونه: Clock Skew برابر ۳۰۰ ثانیه و Nonce TTL برابر ۶۰۰ ثانیه. مقادیر Production باید با NTP، latency، محدودیت Gateway و سیاست امنیتی واقعی تنظیم شوند.

## ۷. Credential و Token چه تفاوتی دارند؟

- **Credential:** کلید محرمانه اختصاص‌یافته به دستگاه است؛ برای اثبات اصالت درخواست استفاده می‌شود.
- **HMAC Signature:** نتیجه امضای همان درخواست با Credential است؛ فقط برای آن درخواست معتبر است.
- **Nonce:** مقدار تصادفی یک‌بارمصرف برای کنترل Replay است.
- **JWT / Access Token:** توکن هویتی قابل اعتبارسنجی در چند درخواست، با Claimهایی مانند Issuer، Audience و Expiry است.
- **Refresh Token:** اعتبارنامه طولانی‌عمر برای تمدید نشست کاربر است.

این مخزن JWT یا Access Token صادر نمی‌کند؛ اما JWT Access Token خارجی را در `OIDCVerifier` اعتبارسنجی می‌کند. نباید HMAC Signature دستگاه را JWT یا Bearer Token معرفی کرد.

## ۸. ورود انسانی و RBAC با OIDC

در نسخه فعلی، ماژول `src/iot_sensor_integrity/security/oidc.py` یک Resource Server برای اعتبارسنجی Access Token است. توکن باید از IdP خارجی صادر شده باشد؛ این مخزن صفحه Login، Password Reset، MFA یا Refresh Token ندارد.

`OIDCVerifier` این موارد را کنترل می‌کند:

1. `kid` در Header برای پیدا کردن کلید عمومی در JWKS.
2. الگوریتم نامتقارن مجاز (پیش‌فرض RS256؛ الگوریتم `none` و HMAC رد می‌شوند).
3. امضای رمزنگاری‌شده با کلید عمومی IdP.
4. `iss` و `aud` دقیقاً مطابق تنظیمات.
5. Claimهای الزامی `sub`، `exp` و `iat`؛ `nbf` نیز در صورت وجود طبق قواعد JWT بررسی می‌شود.
6. استخراج Role از Claim مستقیم، `groups` یا مسیرهای رایج Keycloak.

پیکربندی نمونه:

```dotenv
IOT_OIDC_ISSUER=https://identity.example.org/realms/iot
IOT_OIDC_AUDIENCE=iot-sensor-api
IOT_OIDC_JWKS_URL=https://identity.example.org/realms/iot/protocol/openid-connect/certs
IOT_OIDC_ALGORITHMS=RS256
IOT_OIDC_LEEWAY_SECONDS=30
IOT_OIDC_ROLE_CLAIM=roles
IOT_OIDC_KEYCLOAK_CLIENT_ID=iot-sensor-api
IOT_OIDC_MODEL_READ_ROLES=administrator,mentor,researcher
IOT_MODEL_REGISTRY_PATH=artifacts/model-registry
```

هر سه مقدار Issuer/Audience/JWKS باید با هم تنظیم شوند؛ پیکربندی ناقص Startup را متوقف می‌کند. برای فعال‌سازی، Extra اختیاری را نصب کنید:

```bash
pip install -e ".[api,auth-user]"
```

Endpoint محافظت‌شده:

```bash
curl -H "Authorization: Bearer $ACCESS_TOKEN" \\
  https://api.example.org/api/v1/admin/models
```

نقش‌های مجاز پیش‌فرض برای مشاهدهٔ رجیستری `administrator`، `mentor` و `researcher` هستند. Roleهای دیگر با HTTP 403 رد می‌شوند. اگر OIDC یا رجیستری تنظیم نشده باشد، Endpoint با HTTP 503 غیرفعال می‌ماند.

این مسیر مستقل از HMAC دستگاه است. IdP خارجی مسئول ورود، Password، MFA، صدور و تمدید توکن است؛ سرویس IoT فقط Access Token را اعتبارسنجی و دسترسی را اعمال می‌کند.

## ۹. آزمون‌های امنیتی

تست‌های `tests/test_auth.py` مسیرهای زیر را بررسی می‌کنند:

- درخواست معتبر در بار اول پذیرفته می‌شود.
- Nonce تکراری رد می‌شود.
- بدنه دستکاری‌شده امضای نامعتبر می‌دهد.
- Timestamp خارج از پنجره رد می‌شود.
- TTL مطابق سیاست پیکربندی اعمال می‌شود.
- TTL کوتاه‌تر از پنجره کامل Timestamp پذیرفته نمی‌شود.
- Replay Guard حافظه‌ای از ظرفیت خود عبور نمی‌کند و در صورت پرشدن Fail-Closed است.
- Redis Guard Claim اتمیک و مهلت انقضا را درخواست می‌کند.
- در صورت قطعی Redis، درخواست رد می‌شود و به پذیرش ناامن fallback نمی‌کند.

علاوه بر تست Fake Redis، فایل `tests/integration/test_redis_replay_guard.py` در CI با سرویس Redis 7 اجرا می‌شود؛ ۱۶ تلاش هم‌زمان از دو Client مستقل برای یک Nonce فقط یک Claim موفق دارند. API نیز در `tests/integration/test_ingestion_api.py` از نظر امضای معتبر، Replay، دستکاری بدنه، Device ID جعلی و فیلدهای Ground Truth تست می‌شود. فایل `tests/integration/test_api_postgres_redis_e2e.py` مسیر واقعی FastAPI→Redis 7→PostgreSQL 16 را می‌آزماید. Failover، persistence، TLS/ACL، ازدحام، latency و بار Production همچنان باز هستند.

## ۱۰. چک‌لیست Production Readiness

- TLS اجباری و بررسی گواهی در همه اتصال‌ها.
- انتقال کلیدها از Environment به KMS/Vault/HSM متناسب با ریسک.
- Redis مشترک با احراز هویت، TLS، ACL و مانیتورینگ.
- تنظیم NTP و Clock Skew متناسب با Gatewayها.
- چرخش و ابطال کلید دارای Runbook و Audit.
- محدودیت اندازه بدنه (۱ MB) و تعداد رکورد (۵۰۰۰) در API پیاده‌سازی شده؛ Rate Limiting توزیع‌شده در Gateway/Proxy هنوز لازم است.
- عدم ثبت کلید، امضا، توکن یا داده حساس در Log.
- جداسازی احراز هویت دستگاه از ورود کاربران انسانی.
- بررسی فیزیکی/آماری مقدار پس از احراز هویت پیام.
- تست هم‌زمانی، خرابی Redis و بازیابی سرویس پیش از استقرار.

**جمع‌بندی:** نسخه فعلی HMAC/Replay دستگاه را به HTTP ingestion و OIDC/JWT خارجی را به RBAC انسانی برای مشاهده رجیستری متصل می‌کند. برای Production هنوز TLS termination، Secret Manager/KMS، چرخش/ابطال کلید، Rate Limiting، Redis Failover و مانیتورینگ/آزمون بار لازم است. صدور توکن و مدیریت حساب در IdP خارجی انجام می‌شود.

</div>
