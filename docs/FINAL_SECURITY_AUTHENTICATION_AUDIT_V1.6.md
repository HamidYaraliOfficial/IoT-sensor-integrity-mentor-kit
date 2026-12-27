<div dir="rtl" align="right">

# ممیزی احراز هویت و اعتبارنامه‌ها — نسخه ۱٫۶

**مخزن:** `HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit`  
**تهیه‌کننده:** حمید یارعلی  
**دامنه ممیزی:** احراز هویت دستگاه، تمامیت درخواست، Timestamp/Nonce، Replay Guard، مدیریت Secret و مرز Tokenها.

## ۱. نتیجه اجرایی

در نسخه فعلی، هویت دستگاه از طریق HMAC-SHA256 و HTTP ingestion در FastAPI بررسی می‌شود. برای کاربران انسانی نیز `OIDCVerifier`، اعتبارسنجی Access Token مبتنی بر JWKS و Role check در `GET /api/v1/admin/models` پیاده‌سازی شده است؛ اما سامانه Login/Account Management نیست و به Identity Provider خارجی متکی است.

در نسخه ۱٫۶، Replay Guard حافظه‌ای محدود شده و آداپتور Redis با Claim اتمیک Nonce اضافه شده است. سیاست Timestamp/Nonce نیز اصلاح شده تا TTL حداقل تمام پنجره پذیرش Timestamp را پوشش دهد.

**وضعیت کلی:** Device HMAC + HTTP Ingestion = پیاده‌سازی و آزمون CI؛ Human Access Token Validation + RBAC = پیاده‌سازی پایه؛ Production Deployment و Identity Provider/Account Lifecycle = وابسته به استقرار خارجی.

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
| HTTP Adapter | `api/app.py::create_app` | تأیید HMAC روی بایت‌های خام، Replay Check، JSON/Schema Validation و Store |
| Storage Binding | SQLite/PostgresStore | اتصال Sensor ID به Device ID و جلوگیری از تغییر نوع/واحد ثبت‌شده |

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
11. فقط پس از موفقیت احراز هویت، بدنه JSON Parse می‌شود؛ سپس Schema/نوع داده Validate و Device ID فقط از هدر احرازشده اخذ می‌شود.
12. Sensor ID به Device ID، نوع و واحد ثبت‌شده مقید است؛ Claim حسگر متعلق به دستگاه دیگر یا تغییر Metadata رد می‌شود.
13. تمام نتیجه‌های رد/خطای HTTP ingestion با Request ID ثبت می‌شوند؛ Device ID فقط پس از HMAC معتبر به Audit نسبت داده می‌شود.

## ۴. سیاست Credential

- Secret برای هر دستگاه باید مستقل و حداقل ۳۲ بایت باشد.
- `key_id` شناسه نسخه کلید است و به‌تنهایی محرمانه نیست.
- Secret از `IOT_DEVICE_KEYS_JSON` یا فایل Secret معرفی‌شده با `IOT_DEVICE_KEYS_JSON_FILE` خوانده می‌شود؛ تعریف هم‌زمان هر دو منبع رد می‌شود.
- در استقرار Production فایل Secret باید خارج از مخزن، فقط‌خواندنی و با مجوز دسترسی محدود به فرایند API mount شود.
- Secret واقعی نباید در Git، Screenshot، PDF یا Log ثبت شود.
- `DeviceKeyStore.reload_from_environment()` برای چرخش/ابطال فایل‌محور به‌صورت اتمیک پیاده‌سازی شده است. Endpoint `POST /api/v1/admin/device-keys/reload` با OIDC، Role مدیریتی، Scope `device-keys:rotate` و Audit intent/result فقط پردازه دریافت‌کننده را Reload می‌کند. فرمان اپراتوری `iot-integrity-reload-device-keys` نیز URLهای مستقیم و صریح چند Worker را ترتیبی فراخوانی و پاسخ `this_api_process` هر پردازه را تأیید می‌کند؛ Service Discovery، watcher، rollback توزیع‌شده و اتصال KMS/Vault/HSM همچنان وجود ندارد.
- در Production باید Key Lifecycle، Audit و Recovery Runbook تعریف شوند.

## ۴-A. ممیزی پایدار دسترسی انسانی رجیستری

برای `GET /api/v1/admin/models`، تمام تصمیم‌های احراز هویت/مجوزدهی با شناسه درخواست مستقل ثبت می‌شوند: نبود Bearer، OIDC غیرفعال، رجیستری غیرفعال، JWT نامعتبر، رد Role، رد Scope، خواندن موفق و خطای رجیستری. کنترل دسترسی به Scope الزامی `models:read` علاوه بر allowlist نقش‌ها نیاز دارد.

پیاده‌سازی در `security/audit.py::SecurityAuditEvent`، `SQLiteStore.record_security_event` و `PostgresStore.record_security_event` از جدول موجود `system_logs` استفاده می‌کند و Migration تازه‌ای لازم ندارد. پیام ثبت‌شده فقط Metadata تصمیم و هویت تأییدشده را نگه می‌دارد؛ هیچ Token، Authorization Header، Secret یا متن خام استثنا ذخیره نمی‌شود. عدم دسترسی به Audit Store باعث پاسخ 503 و جلوگیری از ادامه Endpoint می‌شود.

برای `POST /api/v1/measurements`، نتیجه‌های رد/خطا در Middleware با شناسه درخواست ثبت می‌شوند. Device ID فقط پس از عبور موفق HMAC و Replay Guard در Audit ظاهر می‌شود. در پاسخ موفق، Measurement و رویداد Audit در همان Transaction SQLite/PostgreSQL نوشته می‌شوند؛ بنابراین خطای درج Audit کل Batch را Rollback می‌کند و سرور پاسخ پذیرش نمی‌دهد.

این کنترل، ثبت پایدار محلی در دیتابیس را فراهم می‌کند؛ ارسال مرکزی به SIEM، retention/archival، tamper-evident storage و alert routing همچنان کار استقرار و عملیات Production است.

## ۴-B. ممیزی عملیات مدیریت کلید دستگاه

مسیر `POST /api/v1/admin/device-keys/reload` پس از اعتبارسنجی OIDC/JWKS، Role مجاز در `IOT_OIDC_KEY_ROTATION_ROLES` (پیش‌فرض `administrator`) و Scope دقیق `device-keys:rotate`، ابتدا رویداد `device_key_reload_requested` را در `system_logs` ثبت می‌کند. فقط در صورت موفقیت ثبت این intent، `DeviceKeyStore.reload_from_environment()` اجرا می‌شود. سپس رویداد `device_key_reload_succeeded` یا `device_key_reload_failed` ثبت می‌شود.

این رویدادها با `event_type=security.credential_management`، شناسه کاربر/Issuer تأییدشده، Roleها، Scopeها و Request ID ذخیره می‌شوند؛ هیچ Secret، Token، Authorization Header، مقدار کلید یا مسیر خام Exception در پیام Audit درج نمی‌شود. اگر Audit Store پیش از عملیات در دسترس نباشد، Reload انجام نمی‌شود. اگر ذخیره Audit نهایی پس از تغییر کلید شکست بخورد، API پاسخ 503 می‌دهد و اعلام می‌کند وضعیت همان پردازه باید بررسی شود.

**مرز:** Endpoint فقط Key Store همان پردازه‌ای را Reload می‌کند که درخواست را دریافت کرده است. فرمان اپراتوری اکنون درخواست‌ها را به‌ترتیب برای فهرست صریح URLهای مستقیم Workerها می‌فرستد؛ اما کشف خودکار اعضای ناوگان، watcher، rollback عملیاتی توزیع‌شده و ابطال متمرکز همچنان پیاده‌سازی نشده‌اند.

## ۵. HMAC در برابر Token

HMAC Signature به Method، Path، Device ID، Key ID، Timestamp، Nonce و Hash بدنه وابسته است. پس برای یک درخواست مشخص ساخته می‌شود و Bearer Credential عمومی برای چند درخواست نیست.

نسخه فعلی JWT، Access Token، Refresh Token، Cookie Session یا Password Login صادر نمی‌کند. Access Token مبتنی بر OIDC/JWT از IdP خارجی با JWKS، issuer، audience، exp/iat و الگوریتم نامتقارن مجاز اعتبارسنجی می‌شود. جریان ورود Authorization Code + PKCE، MFA، حساب کاربری و چرخه Refresh Token در IdP خارجی انجام می‌شود.

## ۶. اصلاحات امنیتی v1.6

- `AuthSettings` اکنون `nonce_ttl_seconds >= 2 * max_clock_skew_seconds` را enforce می‌کند.
- `MemoryReplayGuard` سقف ظرفیت دارد و در صورت پرشدن بدون Nonce منقضی Fail-Closed است.
- `test_device_key_store_rotates_and_revokes_keys_after_atomic_reload` چرخش دو Key ID، مهاجرت و حذف نسخه قدیمی را بررسی می‌کند.
- `test_device_key_store_keeps_active_keys_when_rotation_source_is_invalid` حفظ کلیدهای قبلی در صورت شکست Reload را بررسی می‌کند.
- `RedisReplayGuard` با `SET key value NX EX ttl` از Claim تکراری بین Workerها جلوگیری می‌کند.
- کلید Redis از Hash ترکیب Device ID و Nonce ساخته می‌شود؛ Nonce خام در نام کلید ذخیره نمی‌شود.
- خطای Redis به AuthenticationError تبدیل می‌شود؛ fallback به حافظه محلی خودکار انجام نمی‌شود.
- خطای Key Provider و Secret نامعتبر با پیام عمومی کنترل می‌شود.
- دو آزمون مستقل چرخش/ابطال و حفظ Mapping فعال هنگام Reload نامعتبر اضافه شدند.
- تست‌های `tests/integration/test_oidc_api.py` ده مسیر Endpoint مدیریت کلید را پوشش می‌دهند: Role ناکافی، Scope ناکافی، Reload موفق همان پردازه، شکست تنظیمات جدید با حفظ Mapping قبلی، خرابی Audit intent پیش از Reload و شکست Audit نهایی پس از Reload همراه با پاسخ 503 و بررسی فعال‌شدن کلید جدید.
- Reload فایل Secret ابتدا نسخه جدید را کامل اعتبارسنجی می‌کند؛ در صورت شکست، Mapping فعال قبلی حفظ می‌شود.
- حذف Key ID از فایل فقط پس از Reload موفق در هر پردازه اثر می‌کند؛ انتشار فایل باید اتمیک باشد و Refresh تمام Workerها جزو Runbook است.

## ۷. شواهد تست

تست‌های جدید به `tests/test_auth.py` و `tests/integration/test_redis_replay_guard.py` افزوده شده‌اند:

- TTL کوتاه‌تر از دو برابر Clock Skew رد می‌شود.
- Memory Guard در ظرفیت کامل Fail-Closed می‌شود و پس از انقضای Nonce ظرفیت را بازیابی می‌کند.
- Redis Guard در درخواست دوم با Nonce تکراری رد می‌کند.
- کلید Redis مقدار خام Nonce/Device ID را آشکار نمی‌کند.
- خطای Redis باعث رد درخواست می‌شود.

روی Commit کد `5f6d2f7c8a107b558a02d45bf465a987b5dea15a96fd4935b859d599722972ea`، Python CI شماره `50743134958` با پنج Job موفق شد. این اجرا، Unit Test و Lint هر دو نسخه Python، API/OIDC، Redis و PostgreSQL را پوشش داد. اصلاح Import بلااستفاده و Header `X-Request-ID` در همین فاز به‌ترتیب با Commitهای `8cce834e` و `5f6d2f7c` ثبت شدند. شمار دقیق آزمون‌های Commit بعدی `37bf9b6c` در الحاقیه نهایی پایین‌تر آمده است؛ نتایج دو SHA با هم مخلوط نشده‌اند. Failover، شبکه ناپایدار، persistence، ACL/TLS، latency و ظرفیت Production همچنان آزموده نشده‌اند.

## ۸. موارد باقی‌مانده برای Production

| کنترل | وضعیت |
|---|---|
| FastAPI/HTTP ingestion endpoint | Implemented; integration tests and Redis/PostgreSQL E2E added |
| TLS termination و certificate policy | Deployment Pending |
| Redis integration (two independent clients) | Tested / CI success |
| Redis failover, ACL, TLS, persistence, monitoring | Pending |
| KMS/Vault/HSM adapter | Pending؛ فایل Secret فقط مسیر پایه است |
| Key rotation/revocation/runbook | Partial؛ Reload فایل‌محور، Endpoint OIDC با Audit و CLI ترتیبی برای فهرست صریح URLهای مستقیم Workerها پیاده‌سازی شده‌اند؛ کشف خودکار ناوگان، watcher، rollback توزیع‌شده و KMS/HSM باقی است |
| External Identity Provider / OIDC | External dependency; verifier implemented |
| JWT signature/issuer/audience/expiry validation | Implemented; RSA/JWKS tests in CI |
| Human RBAC model-registry read | Implemented: administrator/mentor/researcher roles plus `models:read`; persistent local authorization audit in `system_logs` |
| Request body / batch limits | Implemented: 1 MB / 5,000 records |
| Redis readiness probe | Implemented in `/healthz`; unhealthy replay storage returns 503 |
| File-mounted device-key secret | Implemented through `IOT_DEVICE_KEYS_JSON_FILE`; production secret delivery remains deployment-owned |
| Device-ingestion accept/reject security audit | Implemented: every HTTP outcome audited; authenticated device identity only after HMAC; successful batch and audit committed atomically |
| HTTP API → Redis → PostgreSQL E2E | Implemented as CI integration test; gateway hardware not included |
| MQTT Bridge client mTLS | Implemented and CI-tested with temporary client identities and ACL-configured test Broker; production Broker PKI, publisher mTLS and device Topic ACL remain deployment work |
| Prometheus Exporter Bearer authentication | Implemented; loopback-only token-optional policy, non-loopback minimum 32-character token, constant-time check for `/metrics` and `/healthz`; unit tests present |
| Multi-worker device-key reload coordinator | Implemented as an operator CLI; direct worker URL inventory is explicit, requests are sequential, process-scoped success responses are verified, and partial completion returns non-zero; no service discovery or rollback |

### شواهد احراز هویت انسانی (OIDC)

- `src/iot_sensor_integrity/security/oidc.py`: اعتبارسنجی JWT امضاشده با JWKS و Role/Scope extraction.
- `GET /api/v1/admin/models`: endpoint محافظت‌شده با Bearer Token؛ Role allowlist و Scope الزامی `models:read` از سمت API کنترل می‌شوند؛ همه تصمیم‌ها در `system_logs` ثبت می‌شوند.
- `tests/test_oidc_auth.py`: امضای RSA، issuer/audience، exp/iat، kid، الگوریتم غیرمجاز و Roleهای Keycloak.
- `tests/integration/test_oidc_api.py`: دسترسی مجاز، Token نامعتبر، نبود Token، Role غیرمجاز و سرویس پیکربندی‌نشده.
- Job `api-integration` در CI، Extra اختیاری `auth-user` را نصب و این آزمون‌ها را اجرا می‌کند.

## ۹. فایل‌های مرجع

- `src/iot_sensor_integrity/security/auth.py`
- `src/iot_sensor_integrity/api/app.py`
- `tests/integration/test_ingestion_api.py`
- `tests/integration/test_api_postgres_redis_e2e.py`
- `docs/AUTHENTICATED_INGESTION_API_FA.md`
- `src/iot_sensor_integrity/security/__init__.py`
- `tests/test_auth.py`
- `docs/SECURITY_AUTHENTICATION_FA.md`
- `docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md`
- `docs/AUTHENTICATION_ARCHITECTURE.md` — English, code-backed component, request-flow, credential, token, audit, and deployment-boundary reference.
- `docs/DEVICE_KEY_ROTATION_RUNBOOK_FA.md`
- `POST /api/v1/admin/device-keys/reload`؛ Role پیش‌فرض administrator و Scope `device-keys:rotate`
- `docs/diagrams/authentication_flow.mmd`

</div>

### تکمیل شواهد CI و Audit در PostgreSQL — ۲۱ دسامبر ۲۰۲۶

روی Commit `37bf9b6c7d7197d30e8564b8f443019135822c78f8ec58fb080c481ceccb1174`:
- Python CI #50744168296: پنج Job PASS؛ API/OIDC برابر ۵۱ passed، PostgreSQL برابر ۱۵ passed و Redis یک تست موفق.
- Unit Test در Python 3.11/3.12: هرکدام ۱۸۰ passed و ۱۲ skipped؛ Ruff سبز.
- Clean OS #50744168378: چهار از چهار Runner PASS.
- Gitleaks #50744168301: PASS؛ SBOM #50744168291: ۷۲ مؤلفه CycloneDX 1.6 و صفر آسیب‌پذیری شناخته‌شده؛ Benchmark #50744168275: PASS.
- `tests/integration/test_postgres_store.py::test_postgres_store_persists_device_key_management_audit` اکنون ذخیره رخداد `security.credential_management` را در PostgreSQL واقعی تأیید می‌کند.


## به‌روزرسانی شواهد اجرای جاری — ۲۲ دسامبر ۲۰۲۶

**کد آزموده‌شده:** `3f80e76dd717cca38b0de15d827fc5cfdb0ef9c5494bf10368c8e92ab1856057`. اجرای Python CI با شناسه `51066292423` تکمیل شد و هر ۷ Job آن موفق بود.

| مجموعه آزمون / کنترل | نتیجه ثبت‌شده |
|---|---:|
| Unit suite، Python 3.11 | 380 passed، 18 skipped |
| Unit suite، Python 3.12 | 380 passed، 18 skipped |
| Authenticated HTTP + OIDC API integration | 62 passed |
| PostgreSQL 16 integration | 24 passed |
| Redis 7 replay / rate-limit / online queue integration | 10 passed |
| TimescaleDB integration | 15 passed |
| MQTT bridge integration | 23 passed |
| Ruff در Jobهای مربوط | موفق |
| Clean OS acceptance | 4 از 4 Runner موفق |
| Gitleaks | موفق |

**تفسیر Skipها:** اجرای عمومی Unit suite وابستگی‌های اختیاری مانند FastAPI، PyJWT، Redis و SQLAlchemy را نصب نمی‌کند؛ ازاین‌رو بعضی تست‌ها در آن Job به‌صورت شرطی Skip شده‌اند. Jobهای تخصصی CI وابستگی‌های متناظر را نصب می‌کنند. مشخصاً Job مربوط به API، `auth-user`، `auth-distributed`، API و Database extras را نصب و `test_ingestion_api.py`، `test_api_postgres_redis_e2e.py`، `test_oidc_api.py` و `test_oidc_auth.py` را اجرا کرده است؛ نتیجه همان Job برابر ۶۲ تست موفق است.

**لینک‌های اجرای مرتبط:**
- Python CI: https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51066292423
- Clean OS acceptance: https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51066292197
- Gitleaks: https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51066292476

این اجرا روی Commit کد `3f80e76` بوده است. مستندات معماری و به‌روزرسانی README پس از این اجرای CI با Commitهای مستقل مستنداتی ثبت شدند؛ بنابراین شمار آزمون‌ها به Commit مستندات نسبت داده نمی‌شود.

### وضعیت دامنه مستندسازی

راهنمای انگلیسی `docs/AUTHENTICATION_ARCHITECTURE.md` به‌عنوان مرجع یکپارچه اضافه شد. این فایل اجزای واقعی کد، ترتیب HMAC، جریان ingestion، اعتبارسنجی OIDC/JWT، استخراج Role/Scope، سیاست‌های Credential و Token، رفتار Audit، Endpointها، پاسخ‌های HTTP، فرمان‌های تست و محدودیت‌های Production را مستند می‌کند. این مستند قابلیت‌های خارج از مخزن را به‌عنوان پیاده‌سازی موجود معرفی نمی‌کند.

**موارد خارج از تکمیل مستندات و همچنان باز:** استقرار TLS و گواهی‌ها، KMS/Vault/HSM، Service Discovery و کنترل‌کننده دائمی عضویت Workerها، rollback و ابطال توزیع‌شده، Redis HA/Failover و سخت‌سازی ACL/TLS/Persistence، IdP عملیاتی و چرخه حساب/MFA/Token، SIEM/WORM و آزمون سخت‌افزار/بار Production. اکنون CLI اپراتوری می‌تواند URLهای مستقیم و صریح Workerها را ترتیبی فراخوانی و موفقیت هر پردازه را بررسی کند؛ این قابلیت فهرست Workerها را کشف نمی‌کند و جای orchestrator یا زیرساخت واقعی را نمی‌گیرد.

## ۱۰. ممیزی تکمیلی همه مرزهای Credential — ۲۲ دسامبر ۲۰۲۶

این تکمیل، مسیرهایی را که خارج از دو endpoint اصلی HMAC/OIDC قرار دارند نیز وارد ممیزی مرکزی می‌کند؛ پیاده‌سازی کد این فاز تغییر نکرده و فقط مستندات و نقشه ردیابی به‌روز شده‌اند.

| مرز اعتماد | شاهد کد | سیاست Credential و وضعیت |
|---|---|---|
| Device HTTP HMAC | `security/auth.py`, `api/app.py` | کلید مستقل دستگاه، Key ID، HMAC روی Canonical Request، Timestamp، Nonce و Redis Replay Guard؛ پیاده‌سازی و CI-tested |
| Human OIDC/JWT | `security/oidc.py`, endpointهای مدیریتی | Access Token خارجی از IdP؛ JWKS، Issuer/Audience/Expiry/Issued-at، الگوریتم نامتقارن، Role و Scope؛ پیاده‌سازی و CI-tested؛ صدور/ابطال Token در IdP |
| MQTT Bridge mTLS | `ingestion/mqtt_bridge.py` | CA Broker و گواهی/کلید خصوصی Bridge الزامی؛ TLS peer verification فعال؛ CI job با مTLS identities موقت و Broker/ACL آزمایشی؛ PKI و Broker/Device ACL واقعی خارج از مخزن |
| Prometheus Bearer | `ingestion/prometheus_exporter.py` | در Loopback اختیاری؛ برای Bind غیرمحلی الزامی و حداقل ۳۲ نویسه؛ Constant-time روی هر دو Route؛ TLS و شبکه امن برای Scrape غیرمحلی به استقرار نیاز دارد |
| PostgreSQL/Redis runtime credentials | `IOT_POSTGRES_URL`, `IOT_REDIS_URL` | اعتبارنامه زیرساختی در Connection URL؛ مدیریت، چرخش و Secret Store بر عهده استقرار است؛ این‌ها JWT یا Device Credential نیستند |

### رفتار دقیق جریان MQTT

گواهی کلاینتی که Bridge ارائه می‌کند، هویت خود Bridge را در اتصال به Broker مشخص می‌کند. این مورد به معنی احراز هویت گواهی همه Publisherهای دستگاه نیست. Broker عملیاتی باید برای هر دستگاه mTLS و ACL موضوعی را جداگانه Require/Enforce کند. دستگاه payload را با قرارداد HMAC امضا می‌کند؛ Bridge پنج فیلد احراز هویت را از MQTT 5 User Properties به درخواست HTTP منتقل می‌کند و FastAPI همچنان HMAC و Replay را مرجع نهایی پذیرش قرار می‌دهد.

### رفتار دقیق Prometheus

`IOT_METRICS_BEARER_TOKEN` یک Secret مستقل Exporter است. اگر Bind روی Loopback بماند، Token اختیاری است؛ با Bind غیرمحلی، startup بدون Token یا Token کوتاه‌تر از ۳۲ نویسه رد می‌شود. در صورت تنظیم Token، هر دو مسیر `/metrics` و `/healthz` در برابر درخواست فاقد/نامعتبر پاسخ 401 می‌دهند. Bearer Token ارتباط را رمزنگاری نمی‌کند و نباید Exporter بدون TLS reverse proxy یا شبکه خصوصی در معرض اینترنت قرار گیرد.

### شواهد CI روی آخرین SHA کد بررسی‌شده

آخرین Commit کد بررسی‌شده در این ممیزی `05b322bedecbfed726dab524eee397aec15d862e40042d1d6562f5e9ea629dab` است. اجرای Python CI شماره `51126502932` روی همین SHA با **۷ از ۷ Job موفق** پایان یافت:

- Python 3.11: **567 passed، 18 skipped**؛ Python 3.12: **567 passed، 18 skipped**.
- Authenticated API/OIDC integration: **62 passed**.
- PostgreSQL 16 integration: **26 passed**.
- Redis replay/rate-limit integration: **12 passed**.
- MQTT bridge integration: **23 passed**.
- TimescaleDB integration: **15 passed**.
- Ruff در Jobهای مربوط موفق بود؛ Clean OS acceptance `51126502959` چهار از چهار Runner را پذیرفت و Gitleaks `51126503066` موفق شد.

Skipهای دو Unit job به دلیل نصب‌نشدن Extraهای اختیاری در Job عمومی است؛ آزمون‌های API/OIDC، Redis، PostgreSQL و MQTT در Jobهای جداگانه با وابستگی‌ها و سرویس‌های مربوط اجرا شدند. این نتایج به SHA فوق نسبت دارند؛ Commitهای مستنداتی بعدی به‌عنوان Commit کد آزموده‌شده معرفی نمی‌شوند.

### مستندات یکپارچه

- `docs/AUTHENTICATION_ARCHITECTURE.md`: اجزا و گردش تمام مرزهای احراز هویت.
- `docs/AUTHENTICATION_CREDENTIALS_MATRIX.md`: فهرست Credentialها، منبع، مصرف‌کننده، کنترل و مالک چرخه عمر.
- `docs/diagrams/authentication_flow.mmd`: نمودار توالی کامل HTTP، MQTT، OIDC و Prometheus.
- `docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md` و `docs/SECURITY_AUTHENTICATION_FA.md`: تکمیل راهنماهای فارسی.

**مرز پذیرش:** نرم‌افزار و مسیرهای CI فوق پیاده‌سازی/آزموده شده‌اند؛ CLI هماهنگ‌سازی Reload فقط URLهای صریح اپراتور را پوشش می‌دهد و کشف خودکار ناوگان یا rollback توزیع‌شده ندارد. این پذیرش به معنی تکمیل استقرار KMS/Vault/HSM، TLS termination عمومی، Redis HA/failover/ACL/TLS/persistence، IdP/MFA عملیاتی، Broker PKI و ACL واقعی، SIEM/WORM، Gateway/HIL یا Load Test محیط Production نیست.

## ۱۱. پذیرش CLI هماهنگ‌سازی Reload و اصلاح رگرسیون آرشیو

**کد و تست آزموده‌شده:** Commit `224de7deb294e6e3a47254c490ad708a0d4e2bd47d744dc86d7c91af648c0830`؛ اجرای Python CI شماره `51273073116` با **۷ از ۷ Job موفق** پایان یافت.

| مجموعه آزمون | نتیجه |
|---|---:|
| Unit suite، Python 3.11 | 678 passed، 18 skipped |
| Unit suite، Python 3.12 | 678 passed، 18 skipped |
| Authenticated API/OIDC integration | 62 passed |
| PostgreSQL 16 integration | 27 passed |
| Redis 7 replay/rate-limit/online stream integration | 12 passed |
| TimescaleDB integration | 15 passed |
| MQTT 5 Bridge و Broker آزمایشی mTLS/ACL | 23 passed |
| Ruff در Jobهای مربوط | موفق |
| Clean OS acceptance `51273312687` (کد Workflow: `21f902e`) | 4 از 4 Runner موفق؛ هر دو CLI در هر چهار محیط اجرا شدند |
| Gitleaks `51273312683` (کد Workflow: `21f902e`) | موفق |

۱۸ مورد Skip در دو Unit suite عمومی مربوط به Extraهای اختیاری نصب‌نشده در آن Job هستند؛ مسیرهای API/OIDC، Redis، PostgreSQL، TimescaleDB و MQTT در Jobهای مستقل با وابستگی‌ها و سرویس‌های خود اجرا شدند. در نتیجه، Skipها به‌عنوان تست موفق شمرده نشده‌اند. تست‌های `tests/test_key_reload.py` در هر دو نسخه Python اجرا شدند؛ از جمله تست HTTP واقعی که اثبات می‌کند کلاینت به پاسخ Redirect (302) دنبال نمی‌کند.

پذیرش تمیز روی Windows و Ubuntu نیز نصب و اجرای `iot-integrity-reload-device-keys --help` را در هر چهار ترکیب سیستم‌عامل/Python تأیید کرد. Commit `21f902e` فقط Workflow پذیرش را توسعه داد؛ کد و تست‌های Python در SHA `224de7d` آزموده شدند.

در همین مسیر، ناسازگاری serialization زمان `observed_at` در آرشیو Trust Calibration به ISO-8601 اصلاح و تست‌های tampering/manifest با قرارداد واقعی schema هماهنگ شدند. این اصلاح مستقل از احراز هویت بود اما برای سبزشدن کامل CI لازم بود.

**نتیجهٔ قابلیت جدید:** فرمان `iot-integrity-reload-device-keys` با URL مستقیم و صریح هر Worker، اجرای ترتیبی، تأیید scope پردازه، گزارش امن نتیجه و Exit Code غیرصفر برای شکست جزئی پیاده‌سازی و آزموده شده است. این ابزار به Service Discovery، KMS/Vault/HSM، rollback توزیع‌شده یا استقرار واقعی Workerها ادعایی ندارد.

## ۱۱. سخت‌سازی Transport در Production — ۲۳ دسامبر ۲۰۲۶

در ممیزی نهایی مشخص شد یک نمونه قدیمی در `docs/AUTHENTICATED_INGESTION_API_FA.md` برای Production از `redis://` و PostgreSQL بدون الزام TLS استفاده می‌کرد. علاوه بر اصلاح نمونه، Startup API اکنون سیاست Transport زیر را Fail-Closed enforce می‌کند:

- `IOT_ENV=production`: `IOT_REDIS_URL` باید Scheme برابر `rediss://` داشته باشد؛ اتصال TCP بدون TLS رد می‌شود.
- `IOT_ENV=production`: `IOT_POSTGRES_URL` باید Scheme برابر `postgresql+psycopg://` و دقیقاً `sslmode=verify-full` داشته باشد؛ حالت‌های بدون TLS، `require` یا پارامترهای تکراری رد می‌شوند.
- این کنترل‌ها پیش از ساخت Client/Store اعمال می‌شوند؛ هیچ مقدار URL، Password یا Secret در خطای کاربر چاپ نمی‌شود.

**شواهد کد:** `src/iot_sensor_integrity/api/app.py::_validate_production_redis_transport` و `_validate_production_postgres_transport`.

**تست رگرسیون:** `tests/integration/test_ingestion_api.py` شامل رد Redis بدون TLS، پذیرش `rediss://`، رد PostgreSQL فاقد `verify-full` و کنترل فراخوانی Factory است. نتیجه نهایی تست باید از اجرای CI روی Commit این تغییر ثبت شود.

**مستندات هماهنگ‌شده:** `.env.example`، `docs/AUTHENTICATED_INGESTION_API_FA.md`، `docs/POSTGRESQL_LEAST_PRIVILEGE_FA.md`، `docs/DISTRIBUTED_ONLINE_WORKER_FA.md`، `docs/TIMESCALEDB_HYPERTABLE_FA.md` و `docs/database_schema_fa.md`؛ Runbook عملیاتی نیز در `docs/AUTHENTICATION_PRODUCTION_READINESS_FA.md` اضافه شد.

**محدودیت باقی‌مانده:** الزام Scheme و SSL Mode، خودِ Redis/PostgreSQL را ایجاد یا پیکربندی نمی‌کند. CA معتبر، hostname منطبق، ACL/اعتبارنامه Redis، HA/Failover/Persistence، TLS termination عمومی API، IdP/MFA عملیاتی، Broker PKI/ACL، SIEM/WORM، Gateway/HIL و Load Test باید در محیط مقصد provision و با شواهد عملیاتی تأیید شوند. موفقیت CI به‌تنهایی این اقلام را نمی‌بندد.

## الحاقیه ممیزی و شواهد زنده شاخه main — ۲۵ دسامبر ۲۰۲۶

این الحاقیه جایگزین شواهد تاریخی Commitهای قبلی نیست؛ نتایج هر اجرا همچنان به SHA مربوط به خودش متصل می‌ماند.

**شاخه و نسخه بررسی‌شده:** `main`  
**SHA:** `b0f8238292506c4ac5ec42af1d46702c8c0fc25c7ca08eec4130a5374e22be23`

### شواهد اجرای CI روی همین SHA

| Workflow / آزمون | شناسه اجرا | نتیجه |
|---|---:|---|
| Python CI | [51730804132](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51730804132) | ۷ از ۷ Job موفق |
| Clean OS acceptance | [51730804096](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51730804096) | ۴ از ۴ Runner موفق؛ Windows/Ubuntu × Python 3.11/3.12 |
| Gitleaks full-history scan | [51730804153](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51730804153) | موفق |

| مجموعه آزمون | نتیجه |
|---|---:|
| Unit suite، Python 3.11 | ۷۰۰ موفق، ۱۸ Skip |
| Unit suite، Python 3.12 | ۷۰۰ موفق، ۱۸ Skip |
| Authenticated API/OIDC integration | ۷۴ موفق |
| PostgreSQL integration | ۲۸ موفق |
| Redis replay/rate-limit/online-stream integration | ۱۲ موفق |
| TimescaleDB integration | ۱۵ موفق |
| MQTT 5 Bridge و Broker آزمایشی | ۲۳ موفق |
| Ruff | موفق در Jobهای مربوط |

۱۸ مورد Skip در هر Unit Job عمومی مربوط به وابستگی‌های اختیاری نصب‌نشده در همان Job است؛ از جمله تست واحد OIDC که به دلیل نصب‌نبودن PyJWT در Job عمومی Skip شده است. Job مستقل `api-integration` وابستگی `auth-user` را نصب کرده و `tests/test_oidc_auth.py` را همراه تست‌های Integration احراز هویت API اجرا کرده است؛ نتیجه این مجموعه ۷۴ تست موفق است. تست‌های PostgreSQL، Redis، TimescaleDB و MQTT نیز در Jobهای مستقل همراه سرویس‌های آزمایشی مربوط اجرا شده‌اند.

### اصلاح مستندات پس از تطبیق کد و راهنما

- `docs/OIDC_RBAC_FA.md` در توضیح قبلی خود، هماهنگی چند Worker را صرفاً به فراخوانی دستی یا Restart چرخشی واگذار می‌کرد. این توضیح با قابلیت موجود در `security/key_reload.py` هم‌راستا شد.
- راهنمای فارسی اکنون `iot-integrity-reload-device-keys`، فهرست صریح URLهای مستقیم، Dry-run، تزریق Bearer Token از Secret Manager، عدم دنبال‌کردن Redirect، گزارش نتیجه هر Worker و Exit Codeهای ۰/۱/۲ را مستند می‌کند.
- `docs/AUTHENTICATION_ARCHITECTURE.md` شواهد CI جاری main را با SHA و شناسه اجرای واقعی درج می‌کند و نتایج شاخه PR ادغام‌نشده را از main جدا نگه می‌دارد.

### وضعیت مرزهای Production

این شواهد، صحت مسیرهای کدی و سرویس‌های آزمایشی CI را تأیید می‌کنند؛ به معنی پذیرش Production نیستند. موارد زیر همچنان بدون مدرک محیط واقعی باز می‌مانند: IdP و چرخه حساب/MFA، KMS/Vault/HSM، تحویل و چرخش مرکزی Secret، Service Discovery و Rollback ناوگان، TLS termination و PKI واقعی، HA/Failover/Persistence برای Redis و PostgreSQL، Broker PKI و Topic ACL، SIEM/WORM، Backup/DR، Gateway/HIL و آزمون بار/تأخیر روی سخت‌افزار هدف.

**PR #19** شاخه‌ای مستقل و ادغام‌نشده است. موفقیت Workflowهای آن به‌عنوان تغییر ادغام‌شده در `main` گزارش نمی‌شود؛ ادغام همچنان به Approval واقعی یک همکار مستقل دارای دسترسی Write نیاز دارد. هیچ Review یا تأیید حقوقی به‌صورت صوری ثبت نشده است.
