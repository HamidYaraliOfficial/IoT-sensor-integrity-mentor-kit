<div dir="rtl" align="right">

# ممیزی احراز هویت و اعتبارنامه‌ها — نسخه ۱٫۶

**مخزن:** `HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit`  
**تهیه‌کننده:** حمید یارعلی  
**دامنه ممیزی:** احراز هویت دستگاه، تمامیت درخواست، Timestamp/Nonce، Replay Guard، مدیریت Secret و مرز Tokenها.

## ۱. نتیجه اجرایی

در نسخه فعلی، هویت دستگاه از طریق HMAC-SHA256 روی Canonical Request بررسی می‌شود. این قابلیت یک ماژول Python است و به‌تنهایی API Server یا سامانه ورود کاربر نیست.

در نسخه ۱٫۶، Replay Guard حافظه‌ای محدود شده و آداپتور Redis با Claim اتمیک Nonce اضافه شده است. سیاست Timestamp/Nonce نیز اصلاح شده تا TTL حداقل تمام پنجره پذیرش Timestamp را پوشش دهد.

**وضعیت کلی:** Device Request Authentication = پیاده‌سازی ماژولی؛ Production Deployment = ناقص؛ Human User Authentication = پیاده‌سازی نشده.

## ۲. اجزای اجرایی

| جزء | مسیر/نماد | مسئولیت |
|---|---|---|
| Key Store | `security/auth.py::DeviceKeyStore` | خواندن کلید دستگاه با `device_id` و `key_id` از Environment |
| Canonical Builder | `canonical_request` | ساخت بایت‌های یکنواخت از Method، Path، شناسه‌ها، Timestamp، Nonce و SHA-256 بدنه |
| Request Signer | `sign_request` | تولید Nonce و HMAC-SHA256 در سمت Sensor/Gateway |
| Request Verifier | `verify_request` | کنترل Header، Timestamp، Secret، امضا و Nonce |
| Memory Guard | `MemoryReplayGuard` | Claim هم‌زمان ایمن در یک پردازه، با ظرفیت محدود |
| Redis Guard | `RedisReplayGuard` | Claim اتمیک مشترک با `SET NX EX`؛ بدون وابستگی اجباری به redis در هسته |
| Policy | `AuthSettings` | کنترل Clock Skew و حداقل TTL امن |

## ۳. جریان درخواست

1. Sensor یا Gateway بدنه دقیق درخواست را Serialize می‌کند.
2. دستگاه Timestamp و Nonce تولید و SHA-256 بدنه را محاسبه می‌کند.
3. `canonical_request` رشته canonical را می‌سازد.
4. دستگاه با Secret اختصاصی HMAC-SHA256 می‌سازد.
5. این Headerها ارسال می‌شوند: `X-Device-ID`، `X-Key-ID`، `X-Timestamp`، `X-Nonce` و `X-Signature`.
6. دریافت‌کننده کلید را با Device ID و Key ID پیدا می‌کند.
7. Timestamp با پنجره Clock Skew مقایسه می‌شود.
8. سرور Canonical Request و HMAC مورد انتظار را از روی بدنه خام دوباره محاسبه می‌کند.
9. امضا با مقایسه constant-time بررسی می‌شود.
10. Nonce در Replay Guard به‌صورت اتمیک Claim می‌شود.
11. فقط پس از موفقیت احراز هویت، Schema، واحد، محدوده و سازگاری فیزیکی داده بررسی می‌شود.
12. داده خام و نتیجه پذیرش/رد باید با Audit قابل ردیابی ذخیره شود.

## ۴. سیاست Credential

- Secret برای هر دستگاه باید مستقل و حداقل ۳۲ بایت باشد.
- `key_id` شناسه نسخه کلید است و به‌تنهایی محرمانه نیست.
- Secret از `IOT_DEVICE_KEYS_JSON` خوانده می‌شود؛ مقادیر داخل فایل نمونه Placeholder هستند.
- Secret واقعی نباید در Git، Screenshot، PDF یا Log ثبت شود.
- چرخش کلید، ابطال، بارگذاری مجدد در Workerهای فعال، و اتصال KMS/Vault/HSM هنوز API یا عملیات اجرایی تکمیل‌شده ندارند.
- در Production باید Key Lifecycle، Audit و Recovery Runbook تعریف شوند.

## ۵. HMAC در برابر Token

HMAC Signature به Method، Path، Device ID، Key ID، Timestamp، Nonce و Hash بدنه وابسته است. پس برای یک درخواست مشخص ساخته می‌شود و Bearer Credential عمومی برای چند درخواست نیست.

نسخه فعلی JWT، Access Token، Refresh Token، Cookie Session، Password Login یا OAuth/OIDC Token صادر نمی‌کند. برای ورود انسانی، استفاده از Identity Provider استاندارد OIDC/OAuth 2.0 با Authorization Code + PKCE پیشنهاد معماری است؛ این پیشنهاد، قابلیت موجود نیست.

## ۶. اصلاحات امنیتی v1.6

- `AuthSettings` اکنون `nonce_ttl_seconds >= 2 * max_clock_skew_seconds` را enforce می‌کند.
- `MemoryReplayGuard` سقف ظرفیت دارد و در صورت پرشدن بدون Nonce منقضی Fail-Closed است.
- `RedisReplayGuard` با `SET key value NX EX ttl` از Claim تکراری بین Workerها جلوگیری می‌کند.
- کلید Redis از Hash ترکیب Device ID و Nonce ساخته می‌شود؛ Nonce خام در نام کلید ذخیره نمی‌شود.
- خطای Redis به AuthenticationError تبدیل می‌شود؛ fallback به حافظه محلی خودکار انجام نمی‌شود.
- خطای Key Provider و Secret نامعتبر با پیام عمومی کنترل می‌شود.

## ۷. شواهد تست

تست‌های جدید به `tests/test_auth.py` و `tests/integration/test_redis_replay_guard.py` افزوده شده‌اند:

- TTL کوتاه‌تر از دو برابر Clock Skew رد می‌شود.
- Memory Guard در ظرفیت کامل Fail-Closed می‌شود و پس از انقضای Nonce ظرفیت را بازیابی می‌کند.
- Redis Guard در درخواست دوم با Nonce تکراری رد می‌کند.
- کلید Redis مقدار خام Nonce/Device ID را آشکار نمی‌کند.
- خطای Redis باعث رد درخواست می‌شود.

GitHub Actions روی Python 3.11 و 3.12، نصب، Pytest و Ruff را اجرا می‌کند. Job مستقل `redis-integration` با Redis 7-alpine دو اتصال مستقل Redis را می‌سازد و ۱۶ تلاش هم‌زمان برای Claim یک Nonce مشترک می‌فرستد؛ دقیقاً یک Claim باید موفق شود. در Workflow شماره `50660058256` هر سه Job (Python 3.11، Python 3.12 و Redis Integration) موفق شدند. این شاهد، اتمیک بودن Claim در رقابت پایه را تأیید می‌کند؛ اما Failover، شبکه ناپایدار، persistence، ACL/TLS، latency و ظرفیت Production هنوز آزموده نشده‌اند.

## ۸. موارد باقی‌مانده برای Production

| کنترل | وضعیت |
|---|---|
| FastAPI/HTTP ingestion endpoint | Pending |
| TLS termination و certificate policy | Deployment Pending |
| Redis integration (two independent clients) | Tested / CI success |
| Redis failover, ACL, TLS, persistence, monitoring | Pending |
| KMS/Vault/HSM adapter | Pending |
| Key rotation/revocation/runbook | Pending |
| User Identity Provider / OIDC | Pending |
| JWT validation, scopes, audience, issuer | Out of current implementation |
| Human RBAC و audit trail | Pending |
| Rate limiting و body-size limits | API-layer Pending |
| End-to-end test از gateway تا database | Pending |

## ۹. فایل‌های مرجع

- `src/iot_sensor_integrity/security/auth.py`
- `src/iot_sensor_integrity/security/__init__.py`
- `tests/test_auth.py`
- `docs/SECURITY_AUTHENTICATION_FA.md`
- `docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md`
- `docs/diagrams/authentication_flow.mmd`

</div>
