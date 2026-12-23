<div dir="rtl" align="right">

# امنیت، احراز هویت، درخواست‌ها، اعتبارنامه‌ها و توکن‌ها

## ۱. وضعیت فعلی و مرزبندی

در وضعیت فعلی مخزن، احراز هویت دستگاه با HMAC-SHA256 و API اختیاری FastAPI برای HTTP ingestion پیاده‌سازی شده‌اند. مسیر `POST /api/v1/measurements` بایت‌های خام را پیش از JSON parsing امضا‌سنجی می‌کند، Nonce را کنترل و داده را به Store ارسال می‌کند. برای کاربران انسانی نیز اعتبارسنجی Access Token مبتنی بر OIDC/JWT از Identity Provider خارجی برای `GET /api/v1/admin/models` و `POST /api/v1/admin/device-keys/reload` پیاده‌سازی شده است؛ مسیر چرخش کلید به Role مدیریتی و Scope اختصاصی `device-keys:rotate` نیاز دارد. صدور توکن، صفحه ورود و مدیریت حساب همچنان بر عهده IdP خارجی است.

سه مفهوم را با هم اشتباه نگیرید:

1. **Device Authentication:** اثبات اینکه درخواست با کلید منتسب به یک دستگاه امضا شده است.
2. **Message Integrity:** تشخیص تغییر بدنه پیام پس از امضا.
3. **Measurement Trustworthiness:** ارزیابی اینکه مقدار حسگر با رفتار فیزیکی و زمینه فرایند سازگار است.

امضای معتبر فقط دو مورد اول را تا سطح مفروضات کلید پوشش می‌دهد؛ درستی فیزیکی مقدار را اثبات نمی‌کند.

## ۲. اجزای معماری

| جزء | مسئولیت | وضعیت |
|---|---|---|
| Device Key Provider | بازیابی کلید بر اساس Key ID | Environment/فایل Secret؛ Reload اتمیک فایل‌محور برای چرخش و ابطال کنترل‌شده؛ بدون KMS مرکزی |
| Canonical Request Builder | ساخت نمای یکنواخت از درخواست | پیاده‌سازی |
| HMAC-SHA256 Signer | تولید امضای درخواست | پیاده‌سازی |
| Signature Verifier | مقایسه امن امضا با مقدار مورد انتظار | پیاده‌سازی |
| Timestamp Validator | رد درخواست خارج از پنجره زمانی | پیاده‌سازی |
| Replay Guard | جلوگیری از استفاده مجدد از nonce | Memory محدود + Redis اتمیک و fail-closed؛ Redis 7 در CI تست می‌شود |
| HTTP Ingestion | دریافت داده امضاشده | FastAPI؛ raw-body HMAC، validation، ۱ MB و ۵۰۰۰ رکورد limit |
| Secret Manager | نگهداری امن کلیدهای بلندمدت | Environment یا فایل mount‌شده؛ Reload فایل‌محور برای چرخش پایه؛ اتصال KMS/Vault/HSM هنوز پیاده‌سازی نشده |
| User Identity / RBAC | احراز هویت کاربر انسانی با Access Token خارجی؛ Role و Scope برای دو مسیر مدیریتی | OIDC Resource Server؛ IdP و چرخه حساب خارجی |
| Device Key Administration | Reload/ابطال فایل‌محور در پردازه دریافت‌کننده | `POST /api/v1/admin/device-keys/reload` با Role و `device-keys:rotate` و Audit؛ فرمان اپراتوری `iot-integrity-reload-device-keys` برای URLهای مستقیم چند Worker |
| JWT/OIDC Token Issuance | صدور/تمدید توکن کاربر | در مخزن صادر نمی‌شود؛ Access Token خارجی اعتبارسنجی می‌شود |

## ۳. اجزای یک درخواست امضاشده

دستگاه یا Gateway باید Headerهای زیر را بسازد:

| Header | معنا |
|---|---|
| `X-Device-ID` | شناسه دستگاه |
| `X-Key-ID` | شناسه نسخه کلید |
| `X-Timestamp` | زمان UTC درخواست به صورت Unix seconds |
| `X-Nonce` | مقدار تصادفی یکتا برای هر درخواست |
| `X-Signature` | امضای HMAC-SHA256 به صورت Hex |

بدنه درخواست نیز به‌صورت JSON یا فرمت مورد توافق ارسال می‌شود. در امضا، هش SHA-256 بدنه قرار می‌گیرد تا تغییر حتی یک بایت، امضا را نامعتبر کند.

## ۴. ساخت Canonical Request

ساختار منطقی رشته امضا:

```text
METHOD
PATH
DEVICE_ID
KEY_ID
TIMESTAMP
NONCE
SHA256(BODY)
```

خطوط با newline استاندارد به هم متصل می‌شوند. در پیاده‌سازی، متد HTTP به حروف بزرگ تبدیل و مسیر به‌صورت دقیق نرمال می‌شود. فرستنده و گیرنده باید دقیقاً یک canonicalization داشته باشند؛ اختلاف در ترتیب فیلدها یا کدگذاری UTF-8 امضا را باطل می‌کند.

## ۵. جریان کامل درخواست

```mermaid
sequenceDiagram
 participant D as دستگاه / Gateway
 participant G as FastAPI Ingestion API
 participant K as Key Provider
 participant R as Replay Guard
 participant V as Validation
 participant S as Storage
 D->>D: ساخت Payload و Nonce
 D->>D: محاسبه HMAC-SHA256
 D->>G: HTTP پشت TLS Proxy + Headers + Body
 G->>K: بازیابی کلید با Device ID و Key ID
 K-->>G: کلید دستگاه
 G->>G: تأیید Timestamp و HMAC روی بایت‌های خام
 G->>G: JSON parsing فقط پس از احراز هویت
 G->>R: ثبت اتمیک Nonce با TTL
 R-->>G: Nonce جدید است
 G->>V: اعتبارسنجی Schema، Device ID و مالکیت Sensor ID
 V-->>G: نتیجه اعتبارسنجی
 G->>S: ثبت داده خام و Audit
 S-->>D: پاسخ پذیرش
```

ترتیب کنترل‌ها در سرویس واقعی باید طوری تنظیم شود که قبل از پذیرش نهایی، امضا، انقضای زمانی و عدم تکرار nonce بررسی شوند. داده نامعتبر نباید بی‌صدا دور ریخته شود؛ علت باید در Audit ثبت گردد.

## ۶. مدیریت اعتبارنامه‌ها (Credentials)

- برای هر دستگاه کلید مستقل با حداقل ۳۲ بایت تصادفی ایجاد کنید.
- کلید خام در مخزن Git، فایل نمونه یا Log قرار نمی‌گیرد.
- نمونه محلی از متغیر محیطی `IOT_DEVICE_KEYS_JSON` یا فایل UTF-8 معرفی‌شده با `IOT_DEVICE_KEYS_JSON_FILE` استفاده می‌کند؛ تنظیم هم‌زمان هر دو منبع رد می‌شود.
- فایل `.env` واقعی باید در `.gitignore` باشد؛ فقط `.env.example` بدون مقدار محرمانه منتشر شود.
- شناسه کلید (`key_id`) محرمانه نیست؛ مقدار Secret محرمانه است.
- برای چرخش فایل‌محور، دو `key_id` موقتاً هم‌زمان پذیرفته شوند؛ پس از مهاجرت دستگاه‌ها، کلید قدیمی از فایل حذف شود.
- فایل جدید را ابتدا در مسیر موقت بنویسید و با جایگزینی اتمیک منتشر کنید؛ سپس در هر Worker، `key_store.reload_from_environment()` را از مسیر عملیاتی مورد اعتماد اجرا کنید.
- متد Reload کل فایل را پیش از تعویض اعتبارسنجی می‌کند؛ در صورت خطا، کلیدهای فعال قبلی حفظ می‌شوند. پس از Reload موفق، کلید حذف‌شده دیگر معتبر نیست.
- خود متد `reload_from_environment()` watcher یا Service Discovery ایجاد نمی‌کند. Endpoint مدیریتی همان پردازه دریافت‌کننده را Reload می‌کند؛ فرمان مستقل `iot-integrity-reload-device-keys` می‌تواند URLهای مستقیم Workerها را ترتیبی فراخوانی و نتیجه هرکدام را کنترل کند. فهرست مرجع Workerها، rollback توزیع‌شده و اتصال KMS/Vault/HSM همچنان بر عهده استقرار هستند.
- در استقرار عملیاتی از KMS، Vault یا Secret Manager استفاده شود؛ فایل mount‌شده و Reload دستی فقط کنترل پایه است، نه جایگزین مدیریت متمرکز Secret.
- دسترسی به کلیدها باید Least Privilege باشد و عملیات چرخش/ابطال قابل ممیزی باشد.

نمونه فایل محیطی:

```dotenv
# مثال ساختاری؛ این مقادیر کلید واقعی نیستند.
IOT_DEVICE_KEYS_JSON={"sensor-01":{"key-v1":"REPLACE_WITH_RANDOM_SECRET"}}
IOT_AUTH_MAX_CLOCK_SKEW_SECONDS=300
IOT_AUTH_NONCE_TTL_SECONDS=600
```


## ۷-۲. محدودسازی نرخ توزیع‌شده دستگاه

API پس از اعتبارسنجی HMAC و Claim موفق Nonce، شناسه دستگاه تأییدشده را برای Rate Limit مصرف می‌کند. در نتیجه مهاجم نمی‌تواند با Header جعلی، سهمیه دستگاه دیگری را مصرف کند. مقدار پیش‌فرض ۱۲۰ درخواست در پنجره لغزان ۶۰ ثانیه است و با دو متغیر زیر تنظیم می‌شود:

- `IOT_DEVICE_RATE_LIMIT_REQUESTS`
- `IOT_DEVICE_RATE_LIMIT_WINDOW_SECONDS`

`RedisSlidingWindowRateLimiter` با یک Lua Script اتمیک، رویدادهای قدیمی Sorted Set را حذف، تعداد جاری را محاسبه و درخواست را قبول/رد می‌کند. زمان Redis مرجع است؛ نام کلید Redis از SHA-256 هویت ساخته می‌شود؛ شناسه یا Nonce خام در Key درج نمی‌شود. چند Worker از یک بودجه مشترک استفاده می‌کنند. توسعه محلی از `MemorySlidingWindowRateLimiter` با ظرفیت محدود بهره می‌گیرد؛ این پیاده‌سازی در Production ممنوع است.

در صورت تمام‌شدن بودجه، API پاسخ 429، هدر `Retry-After` و `X-RateLimit-Limit/Remaining` برمی‌گرداند و رد درخواست در Audit ثبت می‌شود. در صورت عدم دسترسی Redis، API پاسخ 503 می‌دهد و Rate Limit را دور نمی‌زند. Health Check نیز سلامت Rate Limiter را جداگانه بررسی می‌کند.

آزمون Redis 7 از دو Client مستقل و ۱۶ تلاش هم‌زمان استفاده می‌کند و انتظار دارد فقط تعداد درخواست‌های مجاز پذیرفته شوند. این تست صحت اتمیک الگوریتم را در CI تأیید می‌کند، اما تعیین سقف مناسب، ظرفیت نهایی و سیاست‌های burst باید با الگوی ترافیک واقعی دستگاه‌ها تنظیم شوند.

## ۷-۱. آداپتور توزیع‌شده Redis

نسخه توسعه‌یافته یک کلاس اختیاری `RedisReplayGuard` ارائه می‌کند. این کلاس از عملیات اتمیک `SET key value NX EX ttl` استفاده می‌کند تا چند Worker نتوانند یک Nonce یکسان را هم‌زمان قبول کنند. کلید ذخیره‌سازی، Hash ترکیب Device ID و Nonce است؛ بنابراین مقدار خام Nonce در نام کلید Redis قرار نمی‌گیرد.

نصب وابستگی اختیاری: `pip install -e ".[auth-distributed]"`. در صورت قطع Redis، درخواست رد می‌شود (Fail-Closed) و نباید به حافظه محلی fallback ناامن انجام شود. آزمون Integration روی Redis 7 با دو Client و ۱۶ تلاش هم‌زمان در GitHub Actions موفق شده است؛ Failover، ACL/TLS و persistence عملیاتی هنوز نیازمند آزمون‌اند.

`MemoryReplayGuard` برای نمونه تک‌پردازه باقی مانده، اما ظرفیت محدود دارد و هنگام پرشدن، درخواست را رد می‌کند؛ Nonce معتبر را برای آزادسازی ظرفیت حذف نمی‌کند.

## ۷-۲. حداقل مدت نگهداری Nonce

Timestamp در بازه ±Clock Skew پذیرفته می‌شود؛ در نتیجه بازه کامل پذیرش می‌تواند تا دو برابر Clock Skew باشد. TTL نگهداری Nonce باید حداقل همین مدت باشد تا هیچ درخواست Timestamp-معتبر پس از حذف Nonce دوباره پذیرفته نشود. `AuthSettings` این شرط را بررسی می‌کند.

## ۷. کنترل بازپخش (Replay Protection)

امضای درخواست به تنهایی از بازپخش جلوگیری نمی‌کند؛ مهاجم ممکن است همان درخواست معتبر را دوباره ارسال کند. کنترل پیشنهادی:

1. Timestamp باید در پنجره مجاز باشد.
2. Nonce باید برای هر درخواست تصادفی و یکتا باشد.
3. کلید ذخیره nonce شامل شناسه دستگاه و nonce باشد.
4. ثبت nonce باید اتمیک باشد تا دو درخواست هم‌زمان هر دو پذیرفته نشوند.
5. TTL باید از پنجره زمانی و حداکثر تأخیر بیشتر باشد.

**محدودیت نسخه:** MemoryReplayGuard فقط برای توسعه محلی/تک‌پردازه است و در حالت Production رد می‌شود. در Production، Redis و PostgreSQL باید تنظیم شوند؛ Startup بدون `IOT_REDIS_URL` یا `IOT_POSTGRES_URL` شکست می‌خورد و fallback به حافظه/SQLite انجام نمی‌شود.

## ۸. توکن‌ها (Tokens)

در نسخه مرجع فعلی، سامانه **توکن Bearer، JWT یا Refresh Token صادر نمی‌کند**؛ اما به‌عنوان Resource Server، Access Token مبتنی بر OIDC/JWT را از IdP خارجی اعتبارسنجی می‌کند. امضای HMAC دستگاه یک توکن قابل حمل نیست؛ به یک درخواست و بدنه مشخص وابسته است و باید برای هر درخواست دوباره محاسبه شود.

برای اتصال IdP خارجی، متغیرهای `IOT_OIDC_ISSUER`، `IOT_OIDC_AUDIENCE` و `IOT_OIDC_JWKS_URL` را با مقادیر واقعی Discovery/Provider تنظیم کنید و Extra اختیاری `auth-user` را نصب کنید. الگوریتم نامتقارن مجاز، `kid`، Issuer، Audience، Subject، Expiry و Issued-At بررسی می‌شوند. مسیر `GET /api/v1/admin/models` نقش‌های `administrator`، `mentor` و `researcher` را به‌صورت پیش‌فرض می‌پذیرد.

مواردی که همچنان بر عهده IdP خارجی هستند:

- OIDC/OAuth 2.0 Authorization Code + PKCE برای ورود کاربر.
- Access Token کوتاه‌عمر و محدود به Audience و Scope.
- اعتبارسنجی `iss`، `aud`، `exp`، `iat`، `kid` و الگوریتم مجاز در Resource Server؛ Claim اختیاری `nbf` نیز در صورت وجود توسط اعتبارسنج JWT بررسی می‌شود، اما در کد به‌عنوان Claim اجباری مطالبه نشده است.
- عدم اعتماد به `alg` انتخابی ورودی؛ الگوریتم‌های مجاز باید سمت سرویس ثابت شوند.
- Refresh Token چرخشی، قابل ابطال و نگهداری‌شده در Cookie امن `HttpOnly` و `SameSite` برای وب، متناسب با معماری نهایی.
- RBAC/Least Privilege با Claimهای roles/groups و مسیرهای رایج Keycloak؛ فهرست مجاز Endpoint مدل از Environment قابل تنظیم است.
- عدم ثبت Access Token، Refresh Token یا Secret در Log، Issue، Screenshot یا فایل نمونه.

صدور Access/Refresh Token، ورود با Password، ثبت‌نام، MFA، Session و Password Reset هنوز پیاده‌سازی نشده‌اند و باید در IdP انجام شوند.

## ۹. مدیریت کلید دستگاه از مسیر OIDC

مسیر `POST /api/v1/admin/device-keys/reload` با همان OIDC Verifier کار می‌کند اما مجوز مستقل دارد:

- Roleهای مجاز از `IOT_OIDC_KEY_ROTATION_ROLES` خوانده می‌شوند؛ مقدار پیش‌فرض `administrator` است.
- Scope دقیق `device-keys:rotate` اجباری است؛ Scope مشاهده مدل (`models:read`) جایگزین آن نیست.
- Access Token، Issuer، Audience، امضا و زمان اعتبار مطابق تنظیمات OIDC بررسی می‌شوند.
- پس از موفقیت مجوزدهی، رویداد intent قبل از تغییر کلید ثبت می‌شود. در صورت شکست ثبت Audit، Reload انجام نمی‌شود.
- `DeviceKeyStore.reload_from_environment()` کل فایل را اعتبارسنجی و Mapping همان پردازه را اتمیک جایگزین می‌کند؛ در صورت شکست، Mapping قبلی حفظ می‌شود.
- پس از عملیات، رویداد موفقیت یا شکست در `system_logs` با `event_type=security.credential_management` ثبت می‌شود.
- پاسخ موفق `scope=this_api_process` دارد؛ خود Endpoint هیچ fan-out خودکاری به Worker یا Host دیگر انجام نمی‌دهد. برای اجرای ترتیبی عملیات روی چند پردازه، فرمان اپراتوری `iot-integrity-reload-device-keys` از ماژول `src/iot_sensor_integrity/security/key_reload.py` اضافه شده است.

این فرمان فهرست صریح و به‌روز Workerها را از `IOT_DEVICE_KEY_RELOAD_WORKER_URLS_JSON` دریافت می‌کند؛ هر URL باید مستقیماً به مسیر `/api/v1/admin/device-keys/reload` برسد و URL Load Balancer جای فهرست پردازه‌ها نیست. مقصدهای غیرمحلی باید HTTPS باشند. Token مجاز OIDC با Role مدیریتی و Scope دقیق `device-keys:rotate` از طریق `IOT_DEVICE_KEY_RELOAD_BEARER_TOKEN` و Secret Store به محیط اپراتور تزریق می‌شود، نه آرگومان CLI. `IOT_DEVICE_KEY_RELOAD_CA_BUNDLE` برای CA خصوصی و `IOT_DEVICE_KEY_RELOAD_TIMEOUT_SECONDS` برای Timeout هر مقصد قابل تنظیم‌اند.

ابتدا `iot-integrity-reload-device-keys --dry-run` را اجرا کنید؛ سپس فرمان را بدون `--dry-run` اجرا کنید. درخواست‌ها ترتیبی هستند، هر Worker حتی پس از شکست مقصد قبلی امتحان می‌شود و موفقیت فقط با پاسخ دارای `status=reloaded`، `scope=this_api_process` و `request_id` تأیید می‌شود. Exit code صفر یعنی همه مقصدها تأیید شده‌اند؛ یک یعنی شکست جزئی/نامطمئن؛ دو یعنی پیکربندی محلی نامعتبر است. ابزار rollback خودکار انجام نمی‌دهد و Service Discovery یا کنترل‌کننده دائمی ناوگان نیست؛ در شکست جزئی، اپراتور باید وضعیت هر پردازه را تطبیق دهد.

این Endpoint را فقط پشت TLS معتبر و روی شبکه مدیریتی محدود قرار دهید. CLI عملیاتی نیز جایگزین KMS/Vault/HSM، watcher، Service Discovery یا مدیریت مرکزی چرخه عمر Workerها نیست.

## ۱۰. لاگ و Audit

Audit مسیر دستگاه اکنون نتیجه‌های رد/خطا را با Request ID ثبت می‌کند. Device ID تنها پس از HMAC معتبر به رویداد افزوده می‌شود؛ شناسه ادعایی از درخواست ردشده هرگز به‌عنوان هویت تأییدشده ذخیره نمی‌شود. در Batch موفق، Measurement و Audit متناظر در یک Transaction ثبت می‌شوند. پیام Audit فقط Metadata محدود (نوع منبع، نتیجه، HTTP status و تعداد رکوردها) را نگه می‌دارد و شامل Body، Secret، Signature یا Nonce نیست. Audit انسانی Model Registry و عملیات Reload کلید نیز با هویت/Role/Scope تأییدشده ثبت می‌شوند. رخداد Reload شامل Secret یا Token نیست. انتقال مرکزی SIEM، WORM/tamper-evident storage و Retention عملیاتی همچنان لازم‌اند.

## ۱۰. تهدیدها و محدودیت‌ها

| تهدید | کنترل | محدودیت باقی‌مانده |
|---|---|---|
| تغییر بدنه در مسیر | امضای HMAC | اگر کلید سرقت شود، مهاجم می‌تواند پیام بسازد |
| بازپخش درخواست | Timestamp + Nonce | نیازمند ذخیره‌سازی nonce مشترک در محیط توزیع‌شده |
| حدس یا سرقت کلید | کلید تصادفی، چرخش، Secret Manager | مدیریت چرخه عمر کلید همچنان لازم است |
| تغییر ساعت دستگاه | پنجره تلورانس و پایش Clock Drift | تلورانس زیاد، سطح Replay را افزایش می‌دهد |
| دستگاه آلوده | تحلیل رفتاری و قیود بین‌حسگری | امضای درست، سنجش درست را تضمین نمی‌کند |
| نشت Log | Redaction و حداقل‌سازی | تنظیمات Log و Retention باید ممیزی شوند |

## ۱۱. آزمون‌های امنیتی ضروری

- بدنه دستکاری‌شده باید امضای نامعتبر بدهد.
- امضای کلید اشتباه باید رد شود.
- Timestamp منقضی یا بیش از حد آینده باید رد شود.
- nonce تکراری باید رد شود.
- دو درخواست هم‌زمان با nonce یکسان نباید هر دو پذیرفته شوند؛ این تست به Replay Guard توزیع‌شده نیاز دارد.
- کلید یا Token نباید در پیام خطا و Log چاپ شود.
- نبودن متغیر محیطی یا JSON خراب باید خطای قابل فهم و Fail-Closed ایجاد کند.

</div>


## ۱۲. مرز پیاده‌سازی و مسیر کد

این مخزن علاوه بر ماژول احراز هویت درخواست دستگاه، REST endpoint اختیاری FastAPI برای دریافت و ذخیره اندازه‌گیری دارد. اجزای قابل مشاهده در کد:

- `DeviceKeyStore`: دریافت کلید دستگاه از Environment یا فایل Secret معرفی‌شده با `IOT_DEVICE_KEYS_JSON_FILE`؛ `reload_from_environment()` با اعتبارسنجی کامل و تعویض اتمیک برای چرخش/ابطال فایل‌محور.
- `canonical_request`: ساخت ورودی بایت‌محور HMAC.
- `sign_request`: ساخت Headerهای امضاشده در سمت Sensor/Gateway.
- `verify_request`: کنترل Header، Timestamp، امضا و Nonce در سمت دریافت.
- `MemoryReplayGuard`: کنترل Replay تک‌پردازه‌ای و محدود.
- `RedisReplayGuard`: آداپتور اختیاری برای کنترل اتمیک مشترک.
- `AuthSettings`: کنترل Clock Skew و حداقل TTL امن.
- `create_app`: endpointهای `POST /api/v1/measurements`، `GET /healthz`، `GET /api/v1/admin/models` و `POST /api/v1/admin/device-keys/reload` با OIDC/RBAC اختیاری.
- `OIDCVerifier`: اعتبارسنجی Access Token با JWKS، issuer/audience، exp/iat و الگوریتم نامتقارن مجاز.
- `security/key_reload.py`: فرمان اپراتوری `iot-integrity-reload-device-keys` برای Reload ترتیبی فهرست صریح Workerها؛ تست‌ها در `tests/test_key_reload.py`.
- `SecurityAuditEvent`: ثبت تصمیم‌های ingestion، authorization و credential management در `system_logs`.
- `PostgresStore` و `SQLiteStore`: نگهداری داده با مقیدکردن Sensor ID به Device ID/type/unit.

برای توضیح خط‌به‌خط به `docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md` و برای اتصال IdP به `docs/OIDC_RBAC_FA.md` مراجعه کنید. مرجع جامع انگلیسی اجزا، گردش درخواست و مدیریت Credential/Token در `docs/AUTHENTICATION_ARCHITECTURE.md` قرار دارد. ورود/ثبت‌نام و مدیریت حساب در IdP خارجی انجام می‌شود؛ صدور/تمدید JWT در این مخزن وجود ندارد.

## ۱۳. مسیرهای مکمل Credential: MQTT mTLS و Prometheus Bearer

احراز هویت مخزن تنها به دو مسیر HMAC و OIDC محدود نیست. دو سرویس مستقل نیز اعتبارنامه مختص خود دارند:

### MQTT 5 Bridge

در `src/iot_sensor_integrity/ingestion/mqtt_bridge.py`، اتصال فرایند Bridge به Broker با Mutual TLS برقرار می‌شود:

| تنظیم | کاربرد |
|---|---|
| `IOT_MQTT_CA_CERTFILE` | اعتبارسنجی زنجیره گواهی Broker |
| `IOT_MQTT_CLIENT_CERTFILE` | گواهی کلاینت Bridge |
| `IOT_MQTT_CLIENT_KEYFILE` | کلید خصوصی کلاینت Bridge |

گواهی Bridge تنها هویت همان Bridge را در اتصال Broker ثابت می‌کند. برای هویت دستگاه‌های منتشرکننده، Broker باید mTLS دستگاهی و ACL مستقل Topic را اعمال کند. داده منتشرشده همچنان باید امضای HMAC دستگاه را در User Properties داشته باشد؛ Bridge بایت‌های payload و این Properties را به API می‌فرستد و API اعتبارسنجی نهایی HMAC و Replay را انجام می‌دهد. ACL و PKI عملیاتی Broker، صدور/ابطال/تمدید گواهی‌ها و آزمون Gateway واقعی مسئولیت استقرارند.

### Prometheus Exporter

در `src/iot_sensor_integrity/ingestion/prometheus_exporter.py`، یک Bearer Token مستقل برای سرویس مانیتورینگ وجود دارد:

- تنظیم: `IOT_METRICS_BEARER_TOKEN`.
- Bind پیش‌فرض: `127.0.0.1`؛ در این حالت Token اختیاری است.
- Bind غیرمحلی: Token اجباری با حداقل طول ۳۲ نویسه.
- در صورت تنظیم Token، هر دو Endpoint یعنی `/metrics` و `/healthz` با هدر `Authorization: Bearer ...` محافظت می‌شوند.
- مقایسه با `hmac.compare_digest()` انجام می‌شود و Header احراز هویت در Log ثبت نمی‌شود.

این Token فقط برای Exporter است و با OIDC Access Token یا HMAC Secret دستگاه مشترک نیست. Token جایگزین TLS نیست؛ Scrape از میزبان دیگر باید روی شبکه خصوصی یا پشت Reverse Proxy دارای TLS انجام شود. Secret باید از Secret Store سمت Prometheus خوانده شود، نه از فایل عمومی یا مخزن Git.

### اصل جداسازی اعتبارنامه‌ها

| نوع | نباید با این مورد اشتباه شود |
|---|---|
| Device HMAC Secret | OIDC JWT یا Bearer Token |
| OIDC Access Token | Device HMAC یا Prometheus Token |
| MQTT Bridge client certificate/private key | گواهی دستگاه منتشرکننده یا HMAC payload |
| Prometheus Bearer Token | OIDC Access Token یا Redis/PostgreSQL password |
| Redis/PostgreSQL connection credentials | هویت کاربر انسانی یا دستگاه |

جدول یکپارچه منبع Credential، مصرف‌کننده، کنترل اعتبارسنجی و مسئولیت چرخش در `docs/AUTHENTICATION_CREDENTIALS_MATRIX.md` قرار دارد. نمودار جریان همه مرزها در `docs/diagrams/authentication_flow.mmd` نگهداری می‌شود.

