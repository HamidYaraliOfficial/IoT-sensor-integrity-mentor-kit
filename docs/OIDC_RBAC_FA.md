# راهنمای ورود انسانی OIDC و کنترل نقش در API

این ماژول، اعتبارسنجی Access Token کاربران انسانی را به‌عنوان **Resource Server** انجام می‌دهد. صدور توکن، صفحه ورود، ثبت‌نام، نگهداری رمز عبور، Password Reset و Refresh Token در این مخزن پیاده‌سازی نشده و باید توسط Identity Provider استاندارد انجام شوند.

احراز هویت دستگاه با HMAC-SHA256 مستقل از OIDC باقی می‌ماند.

## ۱. نصب وابستگی اختیاری

```bash
pip install -e ".[api,auth-user]"
```

Extra `auth-user` شامل PyJWT و backend رمزنگاری آن است.

## ۲. اتصال به Identity Provider

متغیرهای محیطی نمونه:

```bash
export IOT_OIDC_ISSUER='https://identity.example.org/realms/iot'
export IOT_OIDC_AUDIENCE='iot-sensor-api'
export IOT_OIDC_JWKS_URL='https://identity.example.org/realms/iot/protocol/openid-connect/certs'
export IOT_OIDC_ALGORITHMS='RS256'
export IOT_OIDC_LEEWAY_SECONDS=30
export IOT_OIDC_ROLE_CLAIM='roles'
export IOT_OIDC_KEYCLOAK_CLIENT_ID='iot-sensor-api'
export IOT_OIDC_MODEL_READ_ROLES='administrator,mentor,researcher'
export IOT_OIDC_KEY_ROTATION_ROLES='administrator'
export IOT_MODEL_REGISTRY_PATH='artifacts/model-registry'
```

`issuer`، `audience` و `jwks_url` باید دقیقاً با تنظیم Identity Provider هماهنگ باشند. هر سه مقدار باید با هم تنظیم شوند؛ پیکربندی ناقص در Startup رد می‌شود. کلیدهای عمومی از JWKS دریافت و با Cache داخلی PyJWKClient استفاده می‌شوند.

فقط الگوریتم‌های امضای نامتقارن مورد تأیید (مانند RS256، ES256 و EdDSA) مجازند؛ الگوریتم `none` و الگوریتم‌های HMAC رد می‌شوند تا از Algorithm Confusion جلوگیری شود.

## ۳. Claimهای اجباری و کنترل توکن

Access Token باید دست‌کم این Claimها را داشته باشد:

| Claim | کنترل |
|---|---|
| `iss` | تطبیق دقیق با IOT_OIDC_ISSUER |
| `aud` | شامل IOT_OIDC_AUDIENCE |
| `sub` | شناسه غیرخالی کاربر |
| `exp` | زمان انقضا |
| `iat` | زمان صدور |
| Header `kid` | یافتن کلید امضا در JWKS |
| Header `alg` | عضویت در فهرست الگوریتم‌های نامتقارن مجاز |

امضا، Issuer، Audience، انقضا، زمان صدور و Claimهای الزامی در سمت سرور بررسی می‌شوند. Token معتبر ولی بدون Role مجاز، دسترسی نمی‌گیرد.

## ۴. Role mapping

در پیاده‌سازی فعلی، Roleها به‌ترتیب از Claim مستقیم `roles` (یا Claim پیکربندی‌شده)، سپس `groups` و در صورت وجود از مسیرهای رایج Keycloak یعنی `realm_access.roles` و `resource_access.{client_id}.roles` خوانده می‌شوند.

نقش‌های مجاز پیش‌فرض برای مشاهدهٔ رجیستری مدل:

- `administrator`
- `mentor`
- `researcher`

این فهرست با `IOT_OIDC_MODEL_READ_ROLES` قابل تنظیم است. Roleهای `participant` و `viewer` به‌صورت پیش‌فرض به Endpoint مدیریت مدل دسترسی ندارند. برای عملیات حساس چرخش کلید، فهرست مستقلی در `IOT_OIDC_KEY_ROTATION_ROLES` وجود دارد که پیش‌فرض آن فقط `administrator` است.

## ۵. Endpoint محافظت‌شده

`GET /api/v1/admin/models`

نمونه:

```bash
curl -H "Authorization: Bearer $ACCESS_TOKEN" \
  https://api.example.org/api/v1/admin/models
```

پاسخ موفق شامل `subject` کاربر تأییدشده و Metadata رجیستری است. فایل مدل از API ارائه نمی‌شود و هیچ Artifactی Deserialize یا Execute نمی‌شود.

| HTTP | معنی |
|---|---|
| 200 | توکن معتبر و Role مجاز |
| 401 | نبود Bearer Token، امضای نامعتبر، issuer/audience نادرست یا توکن منقضی |
| 403 | کاربر معتبر است اما Role یا Scope لازم (`models:read`) را ندارد |
| 503 | OIDC یا رجیستری در Startup/Runtime پیکربندی نشده است |

## ۶. Endpoint مدیریتی چرخش کلید دستگاه

مسیر:

`POST /api/v1/admin/device-keys/reload`

این Endpoint از همان Identity Provider و JWKS استفاده می‌کند، اما مجوز آن مستقل از خواندن رجیستری است. درخواست باید هم‌زمان این شرایط را داشته باشد:

- Role مجاز در `IOT_OIDC_KEY_ROTATION_ROLES`؛ پیش‌فرض `administrator`.
- Scope دقیق `device-keys:rotate`.
- Access Token معتبر با Issuer/Audience/Expiry مورد انتظار.

نمونه درخواست:

```bash
curl -X POST \\
  -H "Authorization: Bearer $ACCESS_TOKEN" \\
  https://api.example.org/api/v1/admin/device-keys/reload
```

پاسخ موفق با `scope=this_api_process` نشان می‌دهد فقط Key Store همان پردازه FastAPI تازه شده است. این Endpoint به‌تنهایی به Worker یا Host دیگر fan-out نمی‌کند. برای اجرای کنترل‌شده روی چند Worker، ابزار اپراتوری `iot-integrity-reload-device-keys` در فایل `src/iot_sensor_integrity/security/key_reload.py` ارائه شده است.

### هماهنگ‌سازی Reload در چند Worker

این ابزار یک فهرست صریح از URLهای مستقیم Workerها را ترتیبی فراخوانی می‌کند؛ URL مربوط به Load Balancer یا Service عمومی را در فهرست قرار ندهید. هر URL باید دقیقاً به مسیر Reload همین API اشاره کند. حداکثر ۱۲۸ Worker پذیرفته می‌شود و مقصد غیرمحلی باید HTTPS داشته باشد.

تنظیمات از محیط اجرا خوانده می‌شوند:

| متغیر | کاربرد |
|---|---|
| `IOT_DEVICE_KEY_RELOAD_WORKER_URLS_JSON` | آرایه JSON شامل URL مستقیم هر Worker |
| `IOT_DEVICE_KEY_RELOAD_BEARER_TOKEN` | Access Token اپراتور؛ تزریق‌شده از Secret Manager |
| `IOT_DEVICE_KEY_RELOAD_TIMEOUT_SECONDS` | Timeout هر Worker؛ پیش‌فرض ۱۰ ثانیه و حداکثر ۳۰۰ ثانیه |
| `IOT_DEVICE_KEY_RELOAD_CA_BUNDLE` | مسیر CA خصوصی برای اعتبارسنجی TLS در صورت نیاز |

نمونه زیر فقط URLهای نمونه را نشان می‌دهد؛ Token واقعی را در Shell history، آرگومان CLI، فایل Git یا Issue قرار ندهید:

```bash
export IOT_DEVICE_KEY_RELOAD_WORKER_URLS_JSON='[
  "https://worker-1.example.internal/api/v1/admin/device-keys/reload",
  "https://worker-2.example.internal/api/v1/admin/device-keys/reload"
]'
# Inject IOT_DEVICE_KEY_RELOAD_BEARER_TOKEN through the deployment secret store.
export IOT_DEVICE_KEY_RELOAD_TIMEOUT_SECONDS=10

# Validate the worker inventory without sending requests.
iot-integrity-reload-device-keys --dry-run

# Execute the sequential reload after reviewing the dry-run output.
iot-integrity-reload-device-keys
```

ابزار Token را فقط در Header از نوع `Authorization: Bearer` می‌فرستد؛ Redirect را دنبال نمی‌کند و مقدار Token را در گزارش نتیجه قرار نمی‌دهد. حتی در صورت شکست یک Worker، تلاش برای Workerهای بعدی ادامه می‌یابد. خروجی JSON نتیجه هر مقصد را نشان می‌دهد و کد خروجی چنین است:

- `0`: همه Workerهای فهرست‌شده با پاسخ معتبر `status=reloaded` و `scope=this_api_process` تأیید شده‌اند.
- `1`: حداقل یک Worker ناموفق یا تأییدنشده است؛ ممکن است برخی Workerها قبلاً Reload شده باشند.
- `2`: تنظیمات محلی یا فهرست مقصدها نامعتبر است.

این ابزار Service Discovery، فهرست authoritative ناوگان، Rollback توزیع‌شده یا مدیریت KMS/Vault/HSM ایجاد نمی‌کند. در صورت شکست جزئی، وضعیت هر پردازه را تطبیق دهید و تا تأیید همه Workerهای مربوط، چرخش یا ابطال را کامل اعلام نکنید.

## ۷. مجوز Scope و ثبت رخدادهای دسترسی

برای خواندن رجیستری، داشتن Role مجاز به‌تنهایی کافی نیست. Access Token باید Scope دقیق `models:read` را نیز داشته باشد. نقش و Scope دو کنترل مستقل‌اند؛ شکست هرکدام پاسخ `403` تولید می‌کند.

تمام تصمیم‌های Endpoint رجیستری، شامل نبود Bearer Token، تنظیم‌نبودن OIDC/رجیستری، Token نامعتبر، رد Role، رد Scope، موفقیت خواندن و خطای رجیستری، با یک `request_id` مستقل ثبت می‌شوند. رخدادها در جدول موجود `system_logs` با `event_type=security.authorization` ذخیره می‌شوند؛ در SQLite زمان ISO-8601 UTC و در PostgreSQL مقدار `TIMESTAMPTZ` است. Endpoint چرخش کلید نیز رویدادهای درخواست، موفقیت یا شکست را با `event_type=security.credential_management` ثبت می‌کند. ابتدا رویداد intent ثبت می‌شود و تنها پس از موفقیت Audit عملیات Reload آغاز می‌شود.

ساختار پیام Audit شامل outcome، reason، شناسه کاربر و issuer تأییدشده، Roleها، Scopeها و تعداد مدل‌های بازگردانده‌شده است. **Access Token، Refresh Token، Authorization Header، Secret دستگاه و متن خام خطا در رخداد ذخیره نمی‌شوند.** اگر Audit Store در دسترس نباشد، Endpoint با `503` متوقف می‌شود و دسترسی بدون ثبت رخداد موفق اعلام نمی‌شود.

## ۸. اجرای سرور

```bash
uvicorn iot_sensor_integrity.api:create_app --factory --host 127.0.0.1 --port 8000
```

API در صورت تنظیم OIDC، verifier را از Environment می‌سازد. اگر OIDC پیکربندی نشده باشد، Endpoint مدیریتی غیرفعال می‌ماند و خطای 503 برمی‌گرداند؛ احراز هویت دستگاه با HMAC همچنان مستقل کار می‌کند.

## ۹. مرزهای امنیتی و عملیاتی

- این مخزن Identity Provider راه‌اندازی نمی‌کند و توکن صادر نمی‌کند.
- رمز عبور کاربر، session، refresh token و password reset نگهداری یا مدیریت نمی‌شود.
- Endpoint چرخش کلید فقط پردازه دریافت‌کننده را Reload می‌کند؛ برای فهرست صریح Workerها، CLI اپراتوری `iot-integrity-reload-device-keys` فراخوانی ترتیبی با تأیید پاسخ هر پردازه را فراهم می‌کند، اما کشف ناوگان، Inventory معتبر، Rollback و تأیید همه Hostها همچنان بر عهده عملیات استقرار است.
- JWT باید Access Token صادرشده برای Audience همین API باشد؛ ID Token را به‌جای Access Token نفرستید.
- MFA، چرخه عمر حساب، فهرست کاربران، سیاست دعوت و حذف کاربر بر عهده Identity Provider است.
- TLS termination، rate limiting، انتقال متمرکز رخدادها به SIEM، و secret rotation در Reverse Proxy/Deployment هنوز نیازمند پیکربندی عملیاتی‌اند. ثبت محلی تصمیم‌های دسترسی رجیستری در `system_logs` پیاده‌سازی شده است.
- Role mapping باید از سمت IdP با least privilege پیکربندی شود؛ صرف قرار دادن نام Role در توکن، سیاست دسترسی را ایمن نمی‌کند.
- برای استقرار Production، JWKS URL باید HTTPS معتبر باشد و دسترسی شبکه به آن کنترل شود.

## ۱۰. جداسازی از احراز هویت دستگاه

| مسیر | هویت | سازوکار |
|---|---|---|
| `POST /api/v1/measurements` | دستگاه/درگاه حسگر | HMAC-SHA256، Timestamp، Nonce و Redis Replay Guard |
| `GET /api/v1/admin/models` | کاربر انسانی | OIDC Access Token، JWKS، issuer/audience، Role و Scope `models:read` |
| `POST /api/v1/admin/device-keys/reload` | مدیر/اپراتور کلید | OIDC Access Token، Role مدیریتی، Scope `device-keys:rotate` و Audit |
 
HMAC دستگاه Bearer Token نیست. JWT انسانی نیز جایگزین HMAC درخواست دستگاه نمی‌شود؛ هر دو باید در مرز مربوط خود بررسی شوند.

## ۱۱. آزمون

`tests/test_oidc_auth.py` اعتبارسنجی RSA، issuer/audience، انقضا، Subject، Key ID، الگوریتم غیرمجاز و Roleهای Keycloak را بررسی می‌کند. `tests/integration/test_oidc_api.py` علاوه بر endpoint رجیستری، Role/Scope مسیر چرخش کلید، Reload موفق همان پردازه، شکست امن تنظیمات نامعتبر و توقف عملیات هنگام خرابی Audit Store را می‌آزماید. آزمون SQLite و PostgreSQL نیز ذخیره رخداد را بررسی می‌کنند. Job `api-integration` در GitHub Actions، PyJWT و این تست‌ها را نصب و اجرا می‌کند.

## دامنه این راهنما و مسیرهای احراز هویت دیگر

این سند فقط مسیر هویت انسانی (OIDC/JWT) و مجوز Role/Scope را پوشش می‌دهد. احراز هویت دستگاه با HMAC در `docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md`، اتصال MQTT Bridge با mTLS در `docs/MQTT_BRIDGE_FA.md` و Bearer مستقل Prometheus در `docs/DISTRIBUTED_ONLINE_WORKER_FA.md` توضیح داده شده‌اند. برای مشاهده یکپارچه همه Credentialها، منبع نگهداری، مصرف‌کننده، کنترل‌ها و مسئولیت چرخش، به `docs/AUTHENTICATION_CREDENTIALS_MATRIX.md` و برای گردش کامل به `docs/AUTHENTICATION_ARCHITECTURE.md` مراجعه کنید.

