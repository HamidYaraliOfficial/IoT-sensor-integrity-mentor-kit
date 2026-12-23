# راهنمای پذیرش Production برای احراز هویت و اعتبارنامه‌ها

این Runbook مکمل `AUTHENTICATION_ARCHITECTURE.md` و `AUTHENTICATION_CREDENTIALS_MATRIX.md` است. هدف آن جداکردن کنترل‌هایی است که کد هنگام Startup enforce می‌کند از اقداماتی که فقط در زیرساخت و عملیات واقعی قابل اثبات‌اند.

## ۱. کنترل‌های اجباری در Startup محیط Production

با تنظیم `IOT_ENV=production`، API باید بدون انتخاب خودکار Backend ناامن شروع به کار کند. کنترل‌های زیر در کد اعمال می‌شوند:

| کنترل | سیاست Startup | محل پیاده‌سازی |
|---|---|---|
| Replay protection | Redis مشترک اجباری؛ MemoryReplayGuard ممنوع | `api/app.py`، `security/auth.py` |
| Redis transport and ACL | URL باید `rediss://`، hostname، username و password غیرخالی داشته باشد؛ اتصال بدون TLS یا ACL رد می‌شود | `api/app.py::_validate_production_redis_transport` |
| Database | PostgreSQL اجباری؛ SQLite ممنوع | `api/app.py::_create_store` |
| PostgreSQL transport | فقط `postgresql+psycopg://` با `sslmode=verify-full` پذیرفته می‌شود | `api/app.py::_validate_production_postgres_transport` |
| Rate limiting | Backend مشترک؛ MemorySlidingWindowRateLimiter ممنوع | `api/app.py`، `security/rate_limit.py` |
| Human OIDC | اگر OIDC پیکربندی شود، Issuer و JWKS باید HTTPS باشند و سه تنظیم Issuer/Audience/JWKS با هم ارائه شوند | `api/app.py::_create_oidc_verifier` |
| Device credentials | کلید ناشناخته، Secret کوتاه یا پیکربندی نامعتبر رد می‌شود | `security/auth.py::DeviceKeyStore` |

الزام TLS در این نسخه به معنی نصب خودکار گواهی، ایجاد CA یا provision کردن Redis/PostgreSQL نیست. مسئولیت تأمین CA معتبر، hostname منطبق، ACL و حساب‌های سرویس همچنان بر عهده محیط استقرار است.

## ۲. متغیرهای Production

نمونه زیر فقط نام و قالب تنظیمات را نشان می‌دهد. مقادیر واقعی باید از Secret Manager یا فایل‌های Secret خارج از Git تأمین شوند.

```bash
export IOT_ENV=production

# Device key map: read-only secret file, outside the repository.
export IOT_DEVICE_KEYS_JSON_FILE=/run/secrets/iot_device_keys.json

# Redis over TLS. Both the ACL username and password are mandatory in Production.
export IOT_REDIS_URL='rediss://iot-api:REDACTED@redis.example.internal:6380/2'

# Runtime database role, with CA trust and hostname verification.
export IOT_POSTGRES_URL='postgresql+psycopg://iot_integrity_app:REDACTED@db.example.internal:5432/iot_integrity?sslmode=verify-full'

# Timestamp/nonce policy. TTL must cover the complete timestamp acceptance window.
export IOT_AUTH_MAX_CLOCK_SKEW_SECONDS=300
export IOT_AUTH_NONCE_TTL_SECONDS=600

# Human administration is optional; when enabled, configure all three values.
export IOT_OIDC_ISSUER=https://identity.example.org/realms/iot
export IOT_OIDC_AUDIENCE=iot-sensor-api
export IOT_OIDC_JWKS_URL=https://identity.example.org/realms/iot/protocol/openid-connect/certs
export IOT_OIDC_ALGORITHMS=RS256
```

از قرار دادن Password، Token، Private Key یا Device Secret واقعی در فایل‌های نمونه، README، Issue، Workflow، Screenshot یا Log خودداری کنید. در URIها، نویسه‌های رزروشده Password باید URL-encode شوند.

## ۳. ترتیب راه‌اندازی

۱. Redis را با TLS، ACL user اختصاصی، Persistence، ظرفیت و پایش مناسب ایجاد کنید. از بیرون محیط خصوصی به آن دسترسی عمومی ندهید.

۲. PostgreSQL را با TLS و CA معتبر آماده کنید. نقش مالک Schema فقط برای Migration استفاده شود؛ API باید با نقش محدود `iot_integrity_app` اجرا شود.

۳. Migration را جدا از API و با اعتبارنامه مالک اجرا کنید:

```bash
export IOT_POSTGRES_MIGRATION_URL='postgresql+psycopg://iot_integrity_owner:REDACTED@db.example.internal:5432/iot_integrity?sslmode=verify-full'
alembic upgrade head
```

۴. فایل Device Key را در مسیر Secret فقط‌خواندنی قرار دهید و دسترسی فایل را به حساب سرویس API محدود کنید.

۵. در صورت فعال بودن ورود انسانی، IdP واقعی را با Client/Audience، Role و Scopeهای صریح پیکربندی کنید. API فقط Access Token را اعتبارسنجی می‌کند؛ ورود کاربر، Password، MFA، صدور/تمدید/ابطال Token در IdP انجام می‌شود.

۶. API را پشت TLS Reverse Proxy یا Ingress معتبر اجرا کنید. Backend را فقط روی شبکه خصوصی یا Loopback در دسترس Proxy قرار دهید.

۷. پس از Startup، `GET /healthz` باید سلامت Storage، Replay Guard و Rate Limiter را گزارش کند. Health سبز، جایگزین آزمون Failover یا بررسی گواهی TLS نیست.

## ۴. MQTT Bridge

گواهی Client در Bridge هویت خود Bridge را نزد Broker مشخص می‌کند. این مورد به‌تنهایی هویت همه Publisherهای دستگاه را ثابت نمی‌کند.

در Broker عملیاتی باید موارد زیر جداگانه تنظیم و آزمایش شوند:

- mTLS برای هر هویت دستگاه، در صورت استفاده از گواهی دستگاه؛
- ACL محدودکننده Publish هر دستگاه به Topic مختص همان Device ID؛
- ACL مربوط به Bridge فقط برای Subscribe لازم و بدون دسترسی مدیریتی؛
- CA، انقضا، ابطال و چرخش گواهی‌های Bridge و دستگاه؛
- TLS برای ارتباط غیرمحلی Bridge با API؛
- QoS و سیاست Retry مطابق رفتار ACK در Bridge.

Bridge پنج Property مربوط به HMAC را به API منتقل می‌کند. احراز هویت نهایی درخواست دستگاه همچنان در API و با HMAC/Nonce/Replay Guard انجام می‌شود.

## ۵. Prometheus Exporter

- Bind روی Loopback می‌تواند بدون Bearer token باشد.
- Bind غیرمحلی نیازمند `IOT_METRICS_BEARER_TOKEN` با حداقل ۳۲ نویسه است.
- Bearer روی مسیرهای `/metrics` و `/healthz` اعمال می‌شود.
- Bearer محرمانگی یا رمزنگاری انتقال ایجاد نمی‌کند؛ برای Scrape غیرمحلی از TLS Reverse Proxy یا شبکه خصوصی استفاده کنید.
- Token را از Secret Manager تزریق و طبق سیاست سازمان چرخش دهید.

## ۶. چند Worker و چرخش کلید

Endpoint `POST /api/v1/admin/device-keys/reload` فقط Key Store همان پردازه دریافت‌کننده را Reload می‌کند. فرمان `iot-integrity-reload-device-keys` فهرست صریح URLهای مستقیم Worker را ترتیبی فراخوانی می‌کند و Redirect را دنبال نمی‌کند.

این ابزار Service Discovery، فهرست خودکار و authoritative Workerها، rollback توزیع‌شده یا اثبات کامل بودن فهرست مقصد را فراهم نمی‌کند. پیش از چرخش، فهرست Workerها را از Orchestrator معتبر بگیرید؛ پس از عملیات، نتیجه همه پردازه‌ها را تأیید کنید و برای شکست جزئی، Runbook بازیابی جداگانه داشته باشید.

## ۷. Audit و پاسخ به رخداد

Audit برنامه در دیتابیس عملیاتی ذخیره می‌شود و عمداً Token، Authorization Header، HMAC Signature، Secret و بدنه خام اندازه‌گیری را ثبت نمی‌کند. این قابلیت به معنی SIEM مرکزی، WORM، نگهداری تغییرناپذیر خارج از میزبان یا Alert Routing نیست.

برای پذیرش Production، مقصد مرکزی، انتقال امن، Retention، کنترل دسترسی، همگام‌سازی زمان، پایش حذف/وقفه و آزمون بازیابی رویدادها را در محیط سازمان تعریف کنید.

## ۸. آزمون‌های قابل اجرا در مخزن

در محیط توسعه با Extraهای لازم نصب‌شده:

```bash
pytest -q tests/test_auth.py tests/test_oidc_auth.py
pytest -q tests/integration/test_ingestion_api.py tests/integration/test_oidc_api.py
pytest -q tests/integration/test_redis_replay_guard.py tests/integration/test_redis_rate_limiter.py
pytest -q tests/test_key_reload.py
pytest -q tests/test_mqtt_bridge.py tests/test_prometheus_exporter.py
ruff check src tests
```

تست‌های CI با سرویس‌های موقت و اعتبارنامه‌های آزمایشی، صحت مسیرهای کد را بررسی می‌کنند؛ آن‌ها جایگزین آزمون گواهی/ACL/HA و حساب‌های واقعی سازمان نیستند.

## ۹. معیار پذیرش عملیاتی

| معیار | مدرک لازم برای بستن مورد |
|---|---|
| TLS API | گواهی معتبر، Chain کامل، hostname درست، چرخش و آزمون انقضا |
| Redis | `rediss://`، ACL اختصاصی، محدودیت شبکه، TLS verification، persistence و Failover drill |
| PostgreSQL | `sslmode=verify-full`، CA سازمانی، Roleهای جدا و تست Backup/Restore و Failover |
| IdP | Issuer/Audience/Role/Scope واقعی، MFA، چرخه حساب، Token expiry و سیاست ابطال |
| MQTT | PKI عملیاتی، Device mTLS، Topic ACL و تست قطع/بازیابی |
| Key rotation | Inventory معتبر Workerها، چرخش مرحله‌ای و Runbook شکست جزئی |
| Audit | انتقال SIEM/WORM، Retention، Alert و Restore evidence |
| سخت‌افزار و بار | آزمون Gateway/Sensor واقعی، تست بار و آستانه‌های تأخیر/نرخ خطا |

تا زمانی که شواهد هر ردیف از محیط واقعی ثبت نشده باشد، آن مورد باید `Blocked / Deployment required` باقی بماند؛ موفقیت CI به‌تنهایی پذیرش Production نیست.
