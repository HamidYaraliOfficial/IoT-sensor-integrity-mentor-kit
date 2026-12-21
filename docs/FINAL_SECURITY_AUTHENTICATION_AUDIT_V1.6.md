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
- `DeviceKeyStore.reload_from_environment()` برای چرخش/ابطال فایل‌محور به‌صورت اتمیک پیاده‌سازی شده است. Endpoint `POST /api/v1/admin/device-keys/reload` نیز با OIDC، Role مدیریتی، Scope `device-keys:rotate` و Audit intent/result افزوده شد؛ این Endpoint فقط پردازه دریافت‌کننده را Reload می‌کند و fan-out چند Worker/Host، watcher و اتصال KMS/Vault/HSM همچنان وجود ندارد.
- در Production باید Key Lifecycle، Audit و Recovery Runbook تعریف شوند.

## ۴-A. ممیزی پایدار دسترسی انسانی رجیستری

برای `GET /api/v1/admin/models`، تمام تصمیم‌های احراز هویت/مجوزدهی با شناسه درخواست مستقل ثبت می‌شوند: نبود Bearer، OIDC غیرفعال، رجیستری غیرفعال، JWT نامعتبر، رد Role، رد Scope، خواندن موفق و خطای رجیستری. کنترل دسترسی به Scope الزامی `models:read` علاوه بر allowlist نقش‌ها نیاز دارد.

پیاده‌سازی در `security/audit.py::SecurityAuditEvent`، `SQLiteStore.record_security_event` و `PostgresStore.record_security_event` از جدول موجود `system_logs` استفاده می‌کند و Migration تازه‌ای لازم ندارد. پیام ثبت‌شده فقط Metadata تصمیم و هویت تأییدشده را نگه می‌دارد؛ هیچ Token، Authorization Header، Secret یا متن خام استثنا ذخیره نمی‌شود. عدم دسترسی به Audit Store باعث پاسخ 503 و جلوگیری از ادامه Endpoint می‌شود.

برای `POST /api/v1/measurements`، نتیجه‌های رد/خطا در Middleware با شناسه درخواست ثبت می‌شوند. Device ID فقط پس از عبور موفق HMAC و Replay Guard در Audit ظاهر می‌شود. در پاسخ موفق، Measurement و رویداد Audit در همان Transaction SQLite/PostgreSQL نوشته می‌شوند؛ بنابراین خطای درج Audit کل Batch را Rollback می‌کند و سرور پاسخ پذیرش نمی‌دهد.

این کنترل، ثبت پایدار محلی در دیتابیس را فراهم می‌کند؛ ارسال مرکزی به SIEM، retention/archival، tamper-evident storage و alert routing همچنان کار استقرار و عملیات Production است.

## ۴-B. ممیزی عملیات مدیریت کلید دستگاه

مسیر `POST /api/v1/admin/device-keys/reload` پس از اعتبارسنجی OIDC/JWKS، Role مجاز در `IOT_OIDC_KEY_ROTATION_ROLES` (پیش‌فرض `administrator`) و Scope دقیق `device-keys:rotate`، ابتدا رویداد `device_key_reload_requested` را در `system_logs` ثبت می‌کند. فقط در صورت موفقیت ثبت این intent، `DeviceKeyStore.reload_from_environment()` اجرا می‌شود. سپس رویداد `device_key_reload_succeeded` یا `device_key_reload_failed` ثبت می‌شود.

این رویدادها با `event_type=security.credential_management`، شناسه کاربر/Issuer تأییدشده، Roleها، Scopeها و Request ID ذخیره می‌شوند؛ هیچ Secret، Token، Authorization Header، مقدار کلید یا مسیر خام Exception در پیام Audit درج نمی‌شود. اگر Audit Store پیش از عملیات در دسترس نباشد، Reload انجام نمی‌شود. اگر ذخیره Audit نهایی پس از تغییر کلید شکست بخورد، API پاسخ 503 می‌دهد و اعلام می‌کند وضعیت همان پردازه باید بررسی شود.

**مرز:** Endpoint فقط Key Store همان پردازه‌ای را Reload می‌کند که درخواست را دریافت کرده است. fan-out هماهنگ به Workerها/Hostهای دیگر و rollback عملیاتی توزیع‌شده پیاده‌سازی نشده است؛ برای استقرار چندپردازه باید درخواست داخلی مجزا به هر Worker ارسال شود یا از Restart چرخشی orchestrator استفاده شود.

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

روی Commit کد `5f6d2f7c8a107b558a02d45bf465a987b5dea15a96fd4935b859d599722972ea`، Python CI شماره `50743134958` با پنج Job موفق شد. Unit Test در هر دو نسخه Python برابر ۱۸۰ passed و ۱۲ skipped (به‌دلیل وابستگی‌های اختیاری) بود؛ Ruff در هر دو نسخه موفق شد. API/OIDC integration برابر ۵۱ passed با ۵ warning و Lint موفق بود؛ Redis و PostgreSQL integration نیز با ۱۵ passed، ۴ warning و Lint موفق شد؛ آزمون credential-management audit را نیز پوشش می‌دهد. Clean OS acceptance شماره `50743134887` در هر چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق شد. Gitleaks شماره `50743134994` و Synthetic Benchmark شماره `50743134863` نیز موفق شدند. SBOM شماره `50743134993`، CycloneDX 1.6 با ۷۲ مؤلفه و صفر آسیب‌پذیری شناخته‌شده ثبت کرد. خطاهای اولیه Lint (Import بلااستفاده) و تست Header درخواست در Commitهای `8cce834e` و `5f6d2f7c` اصلاح شدند. Failover، شبکه ناپایدار، persistence، ACL/TLS، latency و ظرفیت Production همچنان آزموده نشده‌اند.

## ۸. موارد باقی‌مانده برای Production

| کنترل | وضعیت |
|---|---|
| FastAPI/HTTP ingestion endpoint | Implemented; integration tests and Redis/PostgreSQL E2E added |
| TLS termination و certificate policy | Deployment Pending |
| Redis integration (two independent clients) | Tested / CI success |
| Redis failover, ACL, TLS, persistence, monitoring | Pending |
| KMS/Vault/HSM adapter | Pending؛ فایل Secret فقط مسیر پایه است |
| Key rotation/revocation/runbook | Partial؛ Reload فایل‌محور و Endpoint OIDC مدیریتی با Audit intent/result، تست API و Runbook پیاده‌سازی شده‌اند؛ fan-out همه Workerها/Hostها، watcher و KMS/HSM باقی است |
| External Identity Provider / OIDC | External dependency; verifier implemented |
| JWT signature/issuer/audience/expiry validation | Implemented; RSA/JWKS tests in CI |
| Human RBAC model-registry read | Implemented: administrator/mentor/researcher roles plus `models:read`; persistent local authorization audit in `system_logs` |
| Request body / batch limits | Implemented: 1 MB / 5,000 records |
| Redis readiness probe | Implemented in `/healthz`; unhealthy replay storage returns 503 |
| File-mounted device-key secret | Implemented through `IOT_DEVICE_KEYS_JSON_FILE`; production secret delivery remains deployment-owned |
| Device-ingestion accept/reject security audit | Implemented: every HTTP outcome audited; authenticated device identity only after HMAC; successful batch and audit committed atomically |
| HTTP API → Redis → PostgreSQL E2E | Implemented as CI integration test; gateway hardware not included |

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
