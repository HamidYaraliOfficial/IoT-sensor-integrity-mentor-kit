<div dir="rtl" align="right">

# راهنمای کدبه‌کد احراز هویت و اعتبارنامه‌ها

**مخزن:** `iot-sensor-integrity-mentor-kit`  
**تهیه‌کننده:** حمید یارعلی  
**مسیر کد:** `src/iot_sensor_integrity/security/auth.py`

## ۱. محدوده واقعی پیاده‌سازی

احراز هویت موجود در این مخزن، احراز هویت درخواست دستگاه و حفاظت از تمامیت پیام است. این کد یک ماژول Python است و به‌تنهایی وب‌سرور، REST endpoint، API Gateway، صفحه Login یا سامانه مدیریت کاربران ایجاد نمی‌کند.

| قابلیت | پیاده‌سازی واقعی |
|---|---|
| کلید اختصاصی دستگاه | `DeviceKeyStore` با یکی از دو منبع `IOT_DEVICE_KEYS_JSON` یا `IOT_DEVICE_KEYS_JSON_FILE` (نه هر دو) |
| ساخت Canonical Request | `canonical_request` |
| امضای درخواست | `sign_request` با HMAC-SHA256 |
| بررسی امضا | `verify_request` با `hmac.compare_digest` |
| محدودیت زمانی | `AuthSettings` و Timestamp Validator |
| جلوگیری از Replay | `MemoryReplayGuard` و آداپتور توزیع‌شده `RedisReplayGuard` |
| اعتبارسنجی بدنه و واحد فیزیکی | در لایه Ingestion/Validation؛ پس از احراز هویت |
| TLS | الزام محیط استقرار؛ در این ماژول سرور TLS وجود ندارد |
| احراز هویت کاربر انسانی | OIDC Access Token خارجی با `OIDCVerifier` اعتبارسنجی می‌شود |
| RBAC | Role allowlist و Scope الزامی `models:read` روی `GET /api/v1/admin/models` اعمال می‌شوند |
| مدیریت کلید دستگاه | `POST /api/v1/admin/device-keys/reload` با OIDC، Role مدیریتی، Scope `device-keys:rotate` و Audit |
| صدور JWT، Password Reset و Refresh Token | توسط IdP خارجی؛ در این مخزن صادر نمی‌شوند |

بنابراین، عبارت «احراز هویت» در مستندات این ماژول به دستگاه/درخواست اشاره دارد، نه Login کاربران. اعتبارسنجی توکن کاربران انسانی در ماژول مستقل `security/oidc.py` و دو Endpoint مدیریتی FastAPI پیاده‌سازی شده است؛ صدور توکن و ورود همچنان در IdP خارجی انجام می‌شود. شرح یکپارچه هر دو مسیر در [راهنمای انگلیسی معماری احراز هویت](AUTHENTICATION_ARCHITECTURE.md) آمده است.

## ۲. اجزای کد و مسئولیت آن‌ها

### ۲-۱. `DeviceKeyStore`

این کلاس کلید یک دستگاه را با دو شناسه `device_id` و `key_id` پیدا می‌کند. تابع `from_environment()` دقیقاً یکی از دو منبع را می‌پذیرد: JSON در متغیر `IOT_DEVICE_KEYS_JSON` یا مسیر فایل UTF-8 در `IOT_DEVICE_KEYS_JSON_FILE`. اگر هر دو تنظیم شوند، هیچ‌کدام انتخاب نمی‌شود و پیکربندی با خطا رد می‌شود. در هر دو حالت، JSON Parse و حداقل طول ۳۲ بایت برای هر Secret بررسی می‌شود. تابع `get(device_id, key_id)` در صورت ناشناخته بودن دستگاه/شناسه کلید یا Secret نامعتبر Fail-Closed عمل می‌کند. کلیدها هنگام راه‌اندازی در حافظه پردازه نگهداری می‌شوند؛ این کلاس KMS/Vault/HSM نیست.

نمونه ساختاری `.env.example`:

```dotenv
# Local development only; never commit a real secret.
IOT_DEVICE_KEYS_JSON={"sensor-01":{"key-v1":"REPLACE_WITH_RANDOM_SECRET"}}
# Production alternative: set this instead of IOT_DEVICE_KEYS_JSON.
# IOT_DEVICE_KEYS_JSON_FILE=/run/secrets/iot_device_keys.json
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
| چرخش/ابطال فایل‌محور | `reload_from_environment()` و Endpoint محافظت‌شده برای پردازه دریافت‌کننده درخواست |
| هماهنگی Reload چند Worker | CLI اپراتوری `iot-integrity-reload-device-keys` با فهرست صریح URLهای مستقیم، اجرای ترتیبی و کنترل پاسخ هر پردازه؛ Service Discovery، watcher و rollback توزیع‌شده وجود ندارد |
| KMS/HSM/Vault integration | پیاده‌سازی نشده |

برای چرخش فایل‌محور کنترل‌شده، ابتدا Secret جدید را با `key_id` جدید در فایل اضافه کنید و نسخه قبلی را موقتاً نگه دارید؛ سپس دستگاه‌ها را به کلید جدید منتقل و مصرف نسخه قدیمی را پایش کنید. پس از پایان پنجره مهاجرت، کلید قدیمی را از فایل حذف کنید. فایل را با نوشتن فایل موقت و جایگزینی اتمیک (برای مثال `os.replace`) به‌روزرسانی کنید؛ سپس در هر پردازه API، متد زیر را از مسیر عملیاتی مورد اعتماد فراخوانی کنید:

```python
key_store.reload_from_environment()
```

این متد ابتدا کل پیکربندی جدید را می‌خواند و اعتبارسنجی می‌کند و تنها پس از موفقیت، Mapping فعال را به‌صورت اتمیک جایگزین می‌کند. اگر فایل خراب باشد یا Secret ضعیف داشته باشد، Reload شکست می‌خورد و کلیدهای فعال قبلی دست‌نخورده می‌مانند. پس از Reload موفق، کلید حذف‌شده دیگر پذیرفته نمی‌شود.

در API، مسیر `POST /api/v1/admin/device-keys/reload` همین متد را پس از اعتبارسنجی Bearer Access Token خارجی OIDC اجرا می‌کند. Roleهای مجاز از `IOT_OIDC_KEY_ROTATION_ROLES` و به‌صورت پیش‌فرض `administrator` هستند؛ Scope دقیق `device-keys:rotate` نیز اجباری است. نبود Bearer یا Token نامعتبر 401، Role/Scope ناکافی 403 و نبود OIDC یا خرابی Audit Store 503 می‌دهد.

قبل از اجرای Reload رویداد `device_key_reload_requested` و پس از آن رویداد موفقیت یا شکست در `system_logs` با `event_type=security.credential_management` ثبت می‌شود. در صورت نامعتبر بودن فایل جدید، Mapping فعال قبلی حفظ و خطا به‌صورت عمومی گزارش می‌شود. پاسخ موفق با `scope=this_api_process` فقط همان پردازه را تأیید می‌کند؛ خود Endpoint fan-out ندارد. برای اجرای ترتیبی روی چند پردازه، فرمان اپراتوری `iot-integrity-reload-device-keys` URL مستقیم هر Worker را از فهرست صریح می‌گیرد و پاسخ جداگانه آن را بررسی می‌کند. این CLI Service Discovery، watcher خودکار، rollback توزیع‌شده، KMS/Vault یا ابطال مرکزی چندمیزبانه نیست.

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
6. استخراج Role از Claim مستقیم، `groups`، `realm_access.roles` یا `resource_access[client_id].roles` در Keycloak.
7. استخراج Scope از Claim `scope` یا `scp`؛ برای این endpoint، Scope دقیق `models:read` نیز لازم است.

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
IOT_OIDC_KEY_ROTATION_ROLES=administrator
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

نقش‌های مجاز پیش‌فرض برای مشاهدهٔ رجیستری `administrator`، `mentor` و `researcher` هستند و از `IOT_OIDC_MODEL_READ_ROLES` قابل تنظیم‌اند. داشتن Role به‌تنهایی کافی نیست: Access Token باید Scope دقیق `models:read` را نیز داشته باشد. نبود Role یا Scope با HTTP 403 رد می‌شود؛ نبود Bearer یا Token نامعتبر HTTP 401 می‌دهد؛ و نبود پیکربندی OIDC/رجیستری یا خرابی Audit Store با HTTP 503 متوقف می‌شود. این endpoint فقط فهرست مدل‌ها را می‌خواند و در کد فعلی API مدیریت کاربر یا نوشتن رجیستری ارائه نمی‌کند.

این مسیر مستقل از HMAC دستگاه است. IdP خارجی مسئول ورود، Password، MFA، صدور و تمدید توکن است؛ سرویس IoT فقط Access Token را اعتبارسنجی و دسترسی را اعمال می‌کند.

### ۸-۱. Endpoint مدیریت کلید دستگاه

مسیر مدیریتی:

`POST /api/v1/admin/device-keys/reload`

نمونه درخواست:

```bash
curl -X POST \\
  -H "Authorization: Bearer $ACCESS_TOKEN" \\
  https://api.example.org/api/v1/admin/device-keys/reload
```

Token باید Role مجاز (پیش‌فرض `administrator`) و Scope دقیق `device-keys:rotate` داشته باشد. متغیر `IOT_OIDC_KEY_ROTATION_ROLES` فهرست Roleها را تنظیم می‌کند. این Scope باید در IdP به‌صورت اختصاصی به اپراتورهای مجاز اعطا شود؛ Token عادی `models:read` به‌تنهایی کافی نیست.

پاسخ موفق شامل `status=reloaded`، شناسه درخواست و `scope=this_api_process` است؛ این مقدار فقط Key Store همان پردازه FastAPI را تأیید می‌کند. برای Reload ترتیبی چند پردازه، فرمان اپراتوری `iot-integrity-reload-device-keys` از ماژول `security/key_reload.py` اضافه شده است. این فرمان URL مستقیم هر Worker را از `IOT_DEVICE_KEY_RELOAD_WORKER_URLS_JSON` می‌گیرد؛ یک URL متعلق به Load Balancer برای تأیید همه پردازه‌ها پذیرفته نیست.

Token OIDC مجاز را از Secret Store در `IOT_DEVICE_KEY_RELOAD_BEARER_TOKEN` تزریق کنید؛ Role مدیریتی و Scope دقیق `device-keys:rotate` در خود API اعتبارسنجی می‌شوند. مقصدهای غیرمحلی باید HTTPS باشند؛ برای CA خصوصی از `IOT_DEVICE_KEY_RELOAD_CA_BUNDLE` و برای Timeout از `IOT_DEVICE_KEY_RELOAD_TIMEOUT_SECONDS` استفاده کنید. اجرای `iot-integrity-reload-device-keys --dry-run` فقط فهرست مقصدها را اعتبارسنجی می‌کند؛ اجرای عادی درخواست‌ها را ترتیبی ارسال کرده و برای هر پاسخ، `status=reloaded`، `scope=this_api_process` و `request_id` را بررسی می‌کند. سقف مقصدها ۱۲۸ است. کد خروجی صفر یعنی همه مقصدها موفق‌اند، یک یعنی نتیجه جزئی/نامطمئن و دو یعنی پیکربندی نامعتبر است. در شکست جزئی rollback خودکار نداریم؛ اپراتور باید هر پردازه را بررسی کند. این ابزار Service Discovery یا کنترل‌کننده مرکزی ناوگان نیست. در Production مسیر مدیریتی را فقط روی شبکه محدود و پشت TLS معتبر قرار دهید.

## ۹. ثبت رخدادهای امنیتی و Audit

برای درخواست دستگاه، middleware مسیر ingestion یک `request_id` می‌سازد و آن را در Header `X-Request-ID` برمی‌گرداند. شناسه دستگاه فقط پس از موفقیت HMAC و Replay Guard به رخداد Audit نسبت داده می‌شود؛ در درخواست ردشده، `X-Device-ID` تأییدنشده به‌عنوان هویت ذخیره نمی‌شود. نتیجه‌های موفق و ناموفق ثبت می‌شوند. در Batch موفق، درج Measurement و رخداد `security.ingestion` در یک Transaction انجام می‌شود؛ شکست Audit باعث Rollback و پاسخ 503 می‌شود.

در endpoint انسانی نیز تصمیم‌های نبود Bearer، Token نامعتبر، رد Role/Scope، موفقیت و خطای رجیستری در `system_logs` با `event_type=security.authorization` ذخیره می‌شوند. در endpoint چرخش کلید نیز درخواست، نتیجه موفق و شکست با `event_type=security.credential_management` ثبت می‌شوند. Access Token، Authorization Header، Secret، امضا، Nonce و بدنه خام درخواست وارد Audit یا پیام Log نمی‌شوند. Audit intent پیش از Reload نوشته می‌شود؛ اگر نوشتن آن شکست بخورد، Reload آغاز نمی‌شود. اگر ثبت Audit نهایی پس از Reload شکست بخورد، API وضعیت نامطمئن Audit را 503 می‌کند و باید وضعیت همان پردازه بررسی شود.

## ۱۰. آزمون‌های امنیتی

تست‌های `tests/test_auth.py` مسیرهای زیر را بررسی می‌کنند؛ همچنین `tests/integration/test_oidc_api.py` مجوز Endpoint مدیریت کلید را می‌آزماید:

- درخواست معتبر در بار اول پذیرفته می‌شود.
- Nonce تکراری رد می‌شود.
- بدنه دستکاری‌شده امضای نامعتبر می‌دهد.
- Timestamp خارج از پنجره رد می‌شود.
- TTL مطابق سیاست پیکربندی اعمال می‌شود.
- TTL کوتاه‌تر از پنجره کامل Timestamp پذیرفته نمی‌شود.
- Replay Guard حافظه‌ای از ظرفیت خود عبور نمی‌کند و در صورت پرشدن Fail-Closed است.
- Redis Guard Claim اتمیک و مهلت انقضا را درخواست می‌کند.
- در صورت قطعی Redis، درخواست رد می‌شود و به پذیرش ناامن fallback نمی‌کند.
- Reload موفق، چرخش Key ID و حذف کلید قدیمی را اعمال می‌کند.
- پیکربندی جدید نامعتبر باعث شکست Reload می‌شود و کلیدهای فعال قبلی را حفظ می‌کند.
- Endpoint مدیریت کلید Role و Scope را جداگانه کنترل می‌کند.
- Reload موفق فقط Key Store همان پردازه را جایگزین می‌کند.
- شکست تنظیمات جدید یا خرابی Audit Store از Reload ناامن جلوگیری می‌کند.
- `tests/test_key_reload.py` URL مقصد، اجبار HTTPS برای مقصد غیرمحلی، اجرای ترتیبی، کنترل Scope پاسخ، ادامه پس از شکست یک Worker، dry-run، Exit Code، عدم افشای Token و ردشدن HTTP Redirect بدون دنبال‌کردن مقصد جایگزین را پوشش می‌دهد.

علاوه بر تست Fake Redis، فایل `tests/integration/test_redis_replay_guard.py` در CI با سرویس Redis 7 اجرا می‌شود؛ ۱۶ تلاش هم‌زمان از دو Client مستقل برای یک Nonce فقط یک Claim موفق دارند. API نیز در `tests/integration/test_ingestion_api.py` از نظر امضای معتبر، Replay، دستکاری بدنه، Device ID جعلی و فیلدهای Ground Truth تست می‌شود. فایل `tests/integration/test_api_postgres_redis_e2e.py` مسیر واقعی FastAPI→Redis 7→PostgreSQL 16 را می‌آزماید. Failover، persistence، TLS/ACL، ازدحام، latency و بار Production همچنان باز هستند.

## ۱۱. مسیرهای تکمیلی احراز هویت: MQTT و Prometheus

دو مسیر مستقل دیگر نیز در مخزن وجود دارند. این‌ها نباید با HMAC دستگاه یا OIDC کاربران یکی فرض شوند.

### ۱۱-۱. احراز هویت MQTT Bridge با mTLS

پیاده‌سازی در `src/iot_sensor_integrity/ingestion/mqtt_bridge.py` قرار دارد:

- `IOT_MQTT_CA_CERTFILE`: فایل CA برای اعتبارسنجی گواهی Broker.
- `IOT_MQTT_CLIENT_CERTFILE`: گواهی هویت خود فرایند Bridge.
- `IOT_MQTT_CLIENT_KEYFILE`: کلید خصوصی متناظر با گواهی Bridge.
- Bridge با MQTT 5 متصل می‌شود، از گواهی Broker اعتبارسنجی‌شده استفاده می‌کند و `tls_insecure_set(False)` را اعمال می‌کند؛ فایل‌های گواهی/کلید ناموجود در تنظیمات رد می‌شوند.
- این mTLS هویت **Bridge به Broker** را ثابت می‌کند؛ به‌تنهایی احراز هویت گواهی همه حسگرهای منتشرکننده را انجام نمی‌دهد. Broker عملیاتی باید mTLS دستگاه‌ها و ACL محدودکننده Topic برای هر Device را جداگانه اعمال کند.
- پیام دستگاه همان پنج مقدار HMAC را در MQTT 5 User Properties حمل می‌کند. Bridge شناسه Topic را با `X-Device-ID` تطبیق می‌دهد و بایت‌های payload و metadata امضا را بدون بازسازی به `POST /api/v1/measurements` می‌فرستد؛ API همان HMAC، Timestamp، Nonce و Replay Guard را دوباره بررسی می‌کند.

آزمون‌ها: `tests/test_mqtt_bridge.py` و Job مستقل `mqtt-bridge` در CI. Job مربوطه هویت‌های mTLS موقت و Broker آزمایشی Mosquitto با ACL را ایجاد می‌کند. این آزمون، استقرار CA/Broker/ACL واقعی یا پذیرش Gateway فیزیکی را اثبات نمی‌کند.

### ۱۱-۲. Bearer Authentication در Prometheus Exporter

پیاده‌سازی مستقل در `src/iot_sensor_integrity/ingestion/prometheus_exporter.py` است و OIDC API را فراخوانی نمی‌کند:

- `IOT_METRICS_BIND_HOST` به‌صورت پیش‌فرض `127.0.0.1` است؛ در حالت Loopback، Token می‌تواند تنظیم نشود.
- برای Bind غیرمحلی، `IOT_METRICS_BEARER_TOKEN` الزامی است و باید حداقل ۳۲ نویسه داشته باشد.
- در صورت تنظیم Token، هر دو Endpoint یعنی `GET /metrics` و `GET /healthz` هدر `Authorization: Bearer ...` می‌خواهند.
- مقایسه Token با `hmac.compare_digest()` انجام می‌شود؛ مقدار Token در Log یا پاسخ HTTP نوشته نمی‌شود.
- این Token نه OIDC Access Token است و نه Secret دستگاه. Bearer Token به‌تنهایی ترافیک را رمزنگاری نمی‌کند؛ برای Scrape از میزبان دیگر باید شبکه خصوصی یا Reverse Proxy دارای TLS استفاده شود و Secret در سمت Prometheus از Secret Store خوانده شود.

آزمون‌ها: `tests/test_prometheus_exporter.py`، شامل سیاست Bind، حداقل طول Token، پاسخ 401، دسترسی مجاز به metrics/health و عدم افشای Token.

مرجع عملیات: `docs/DISTRIBUTED_ONLINE_WORKER_FA.md`. جدول همه Credentialها و مرزهای اعتماد در `docs/AUTHENTICATION_CREDENTIALS_MATRIX.md` آمده است.

## ۱۲. چک‌لیست Production Readiness

- TLS اجباری و بررسی گواهی در همه اتصال‌ها؛ خود FastAPI در این مخزن TLS termination ندارد.
- در Production، `IOT_OIDC_ISSUER` و `IOT_OIDC_JWKS_URL` باید HTTPS باشند؛ Issuer، Audience و JWKS باید هر سه با هم تنظیم شوند و Access Token باید Scope `models:read` داشته باشد.
- انتقال کلیدها از Environment یا فایل ساده به KMS/Vault/HSM متناسب با ریسک؛ Secret-file reload فقط سازوکار عملیاتی پایه است و جای KMS را نمی‌گیرد.
- Redis مشترک با احراز هویت، TLS، ACL و مانیتورینگ.
- تنظیم NTP و Clock Skew متناسب با Gatewayها.
- برای فایل Secret، `POST /api/v1/admin/device-keys/reload` همان پردازه را تازه می‌کند؛ فرمان `iot-integrity-reload-device-keys` می‌تواند URLهای مستقیم و صریح چند Worker را ترتیبی اجرا کند. فهرست مرجع Workerها، Service Discovery، کنترل چرخه عمر ناوگان و rollback توزیع‌شده همچنان نیازمند orchestrator/استقرار هستند.
- محدودیت اندازه بدنه (۱ MB) و تعداد رکورد (۵۰۰۰) در API پیاده‌سازی شده؛ Rate Limit توزیع‌شده Per-Device با Redis/Lua در خود API موجود است و محدودسازی تکمیلی IP/Global و سیاست‌های لبه‌ای در Gateway/Proxy همچنان لازم‌اند.
- عدم ثبت کلید، امضا، توکن یا داده حساس در Log.
- جداسازی احراز هویت دستگاه از ورود کاربران انسانی.
- بررسی فیزیکی/آماری مقدار پس از احراز هویت پیام.
- تست هم‌زمانی، خرابی Redis و بازیابی سرویس پیش از استقرار.

برای اجرای مرحله‌ای چرخش و ابطال کلید در محیط عملیاتی، تأمین فهرست مستقیم Workerها، اجرای Dry-run، بررسی نتیجه هر پردازه و واکنش به افشای Secret، [Runbook چرخش و ابطال کلید دستگاه](DEVICE_KEY_ROTATION_RUNBOOK_FA.md) را دنبال کنید.

**جمع‌بندی:** مسیر دستگاه از HMAC درخواست‌محور و Replay/Rate Limit مشترک استفاده می‌کند؛ مسیر انسانی Access Token خارجی OIDC/JWT را با JWKS، Issuer/Audience/Expiry، Role و Scope اعتبارسنجی می‌کند؛ MQTT Bridge برای اتصال خود به Broker از mTLS و برای payload دستگاه از همان HMAC استفاده می‌کند؛ Prometheus Exporter نیز Bearer Token مستقل و محدود به endpointهای مانیتورینگ دارد. فرمان `iot-integrity-reload-device-keys` عملیات OIDC-protected را برای فهرست صریح و مستقیم Workerها ترتیبی اجرا می‌کند، اما کشف ناوگان، ابطال/rollback توزیع‌شده یا مدیریت مرکزی کلید را انجام نمی‌دهد. API هیچ Password، Login، MFA یا Access/Refresh Token صادر/مدیریت نمی‌کند. برای Production هنوز TLS termination، KMS/Vault/HSM، Service Discovery و هماهنگی orchestrator، PKI و ACL واقعی Broker، Redis HA/Failover، SIEM/WORM و مانیتورینگ/آزمون بار لازم است.

</div>
