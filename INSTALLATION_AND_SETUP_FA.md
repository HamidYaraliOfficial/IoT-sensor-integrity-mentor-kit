<div dir="rtl" align="right">

# راهنمای کامل نصب و راه‌اندازی
**تهیه‌کننده:** حمید یارعلی | **نسخه مستند:** 1.6

این راهنما مسیر نصب پایه، فعال‌سازی قابلیت‌های اختیاری، اجرای آزمون، تولید دیتاست و ذخیره‌سازی را توضیح می‌دهد. دستورهای آزمایشگاهی آفلاین‌اند و به تجهیزات عملیاتی فرمان نمی‌فرستند.

## ۱. پیش‌نیازها و سطح سازگاری

| مؤلفه | وضعیت |
|---|---|
| Python | نسخه‌های 3.11 و 3.12 در CI آزمون می‌شوند |
| Git | نسخه پایدار جدید |
| سیستم‌عامل | Linux و Windows؛ پذیرش مستقل روی دستگاه تمیز هر دو هنوز Pending است |
| SQLite | همراه Python؛ مسیر محلی پیش‌فرض |
| PostgreSQL | مسیر توسعه‌یافته؛ CI از PostgreSQL 16 استفاده می‌کند |
| Redis | Replay Guard توزیع‌شده؛ آزمون Redis واقعی در CI وجود دارد |

## ۲. دریافت مخزن

~~~bash
git clone https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit.git
cd IoT-sensor-integrity-mentor-kit
git status
~~~

برای بازتولید هر آزمایش، Commit SHA، Seed، Dataset ID، فایل تنظیمات و نسخه وابستگی‌ها را ذخیره کنید.

## ۳. ساخت محیط مجازی

### Windows PowerShell

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
~~~

اگر اجرای Activate مسدود شد، مجوز را فقط برای همان نشست PowerShell تنظیم کنید:

~~~powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
~~~

### Linux و macOS

~~~bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
~~~

## ۴. وابستگی‌های اختیاری

| Extra | کاربرد |
|---|---|
| dev | Pytest، Ruff و ابزار ساخت بسته |
| ml | Scikit-learn، SciPy و Matplotlib |
| deep-learning | PyTorch |
| database | SQLAlchemy، psycopg و Alembic |
| auth-distributed | Redis |
| auth-user | PyJWT و backend رمزنگاری |
| api | FastAPI، Uvicorn و HTTPX |
| dashboard | Streamlit |

نمونه‌ها:

~~~bash
python -m pip install -e ".[dev,ml]"
python -m pip install -e ".[dev,deep-learning]"
python -m pip install -e ".[dev,database]"
python -m pip install -e ".[dev,api,auth-user,auth-distributed,database]"
python -m pip install -e ".[dev,dashboard]"
~~~

نصب PyTorch ممکن است براساس CPU/GPU و سیستم‌عامل به دستور اختصاصی از راهنمای رسمی PyTorch نیاز داشته باشد. نصب Extra به‌تنهایی به معنای تأیید GPU نیست.

## ۵. کنترل نصب

~~~bash
python --version
python -m pip check
iot-integrity --help
pytest -q
ruff check src tests
~~~

اگر فرمان CLI در دسترس نبود، فعال‌بودن محیط مجازی و نصب Editable را کنترل کنید. مسیر جایگزین:

~~~bash
python -m iot_sensor_integrity.cli.main --help
~~~

## ۶. تولید دیتاست

~~~bash
iot-integrity dataset --samples-per-sensor 1000 --seed 42 --level 1
~~~

خروجی پیش‌فرض در مسیر داده تولیدشده قرار می‌گیرد و شامل CSV و Metadata است. پنج حسگر پایه دما، فشار، رطوبت، نرخ جریان و سطح مایع هستند.

- Level 1: تغییرات واضح برای آموزش مقدماتی.
- Level 2: تغییرات ملایم‌تر همراه نویز.
- Level 3: تغییرات ظریف‌تر و دشوارتر.

داده‌های این مسیر مصنوعی و آموزشی‌اند؛ آن‌ها را اندازه‌گیری واقعی فرایند صنعتی معرفی نکنید.

## ۷. شبیه‌سازی حمله

نمونه FDI:

~~~bash
iot-integrity generate --samples 1000 --seed 42 --attack false_data_injection --sensor-id temperature-01 --start 300 --duration 60 --intensity 5 --output data/lab/fdi.csv
~~~

نمونه Replay:

~~~bash
iot-integrity generate --samples 1000 --seed 42 --attack replay --sensor-id temperature-01 --start 300 --duration 60 --output data/lab/replay.csv
~~~

برای Replay باید بلوک منبع قدیمی پیش از پنجره هدف وجود داشته باشد. در صورت ابهام درباره گزینه‌ها، قرارداد قطعی همان نسخه را با `iot-integrity generate --help` ببینید.

## ۸. اجرای Baseline و پروژه مرجع

Baseline:

~~~bash
iot-integrity evaluate data/generated/sensor_data.csv --sensor-id temperature-01 --threshold 3.5
~~~

گردش سرتاسری:

~~~bash
iot-integrity reference-project --samples-per-sensor 1000 --calibration-samples 150 --seed 42 --level 1
~~~

پروژه مرجع داده چندحسگری می‌سازد، پنجره کالیبراسیون را از ارزیابی جدا می‌کند، پیش‌بینی مستقل ایجاد می‌کند، معیارهای Point/Event را محاسبه و داده را در SQLite ذخیره می‌کند. مستندات: [راهنمای پروژه مرجع](docs/REFERENCE_PROJECT_GUIDE_FA.md).

## ۹. SQLite

~~~bash
python -c "from iot_sensor_integrity.database import SQLiteStore; s=SQLiteStore(); s.initialize(); print(s.health_check())"
~~~

نمونه:

~~~python
from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.simulation import build_synthetic_dataset

data, metadata = build_synthetic_dataset(seed=42, level=1)
store = SQLiteStore("data/iot_integrity.sqlite3")
store.initialize()
stored = store.store_dataframe(
    data,
    generator_version=str(metadata["generator_version"]),
    random_seed=int(metadata["seed"]),
)
print({"stored": stored, "count": store.measurement_count()})
~~~

Backup محلی:

~~~python
backup_path = store.backup("backups/iot_integrity.sqlite3")
print(backup_path)
~~~

## ۱۰. PostgreSQL

PostgreSQL برای مسیر توسعه‌یافته و هم‌زمانی بیشتر مناسب است. Extra مربوط به database را نصب کنید و Schema را از [راهنمای پایگاه داده](database_schema_fa.md) دنبال کنید. رمز عبور را در سورس، فایل Commitشده یا فرمان قابل ثبت قرار ندهید؛ از متغیر محیطی یا Secret Manager استفاده کنید.

~~~python
import os
from iot_sensor_integrity.database import PostgresStore

store = PostgresStore(os.environ["IOT_POSTGRES_URL"])
store.initialize()
print(store.health_check())
~~~

CI از PostgreSQL 16 استفاده می‌کند؛ این به معنای نصب و پیکربندی خودکار PostgreSQL روی سیستم شخصی نیست.

## ۱۱. API و احراز هویت

Extraهای `api`، `auth-user` و در صورت چند Worker بودن `auth-distributed` را نصب کنید. مستندات [OIDC/RBAC](docs/OIDC_RBAC_FA.md) و [گردش کد احراز هویت](docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md) را بخوانید.

- Secret دستگاه از `IOT_DEVICE_KEYS_JSON` خوانده می‌شود؛ برای Secret Mount می‌توان به‌جای آن مسیر فایل را در `IOT_DEVICE_KEYS_JSON_FILE` قرار داد. هم‌زمانی این دو تنظیم رد می‌شود.
- نام متغیرهای زمان احراز هویت `IOT_AUTH_MAX_CLOCK_SKEW_SECONDS` و `IOT_AUTH_NONCE_TTL_SECONDS` است؛ نام‌های قدیمی بدون پسوند `_SECONDS` برای سازگاری پذیرفته می‌شوند.

- دستگاه‌ها از HMAC-SHA256، Timestamp، Nonce و SHA-256 بدنه استفاده می‌کنند.
- کاربران انسانی Access Token را از Identity Provider خارجی دریافت می‌کنند؛ پروژه Password Login یا Token Issuance ندارد.
- Endpoint رجیستری به Role مجاز و Scope برابر `models:read` نیاز دارد.
- تصمیم‌های دسترسی در `system_logs` ثبت می‌شوند و در خرابی Audit Store، دسترسی Fail-Closed است.
- TLS، MFA، KMS/Vault/HSM و SIEM مرکزی باید در محیط استقرار جداگانه پیکربندی شوند.

## ۱۲. داشبورد اختیاری

پس از نصب Extra داشبورد، از راهنمای موجود برای اجرای Streamlit استفاده کنید. داشبورد فعلی برای مشاهده و آموزش آفلاین است؛ آن را بدون احراز هویت، محدودسازی دسترسی و TLS روی شبکه عمومی منتشر نکنید.

## ۱۳. مسیرهای مهم

| مسیر | کاربرد |
|---|---|
| `src/iot_sensor_integrity/` | کد کتابخانه |
| `tests/` | آزمون واحد و یکپارچه |
| `docs/attacks/` | شش راهنمای حمله |
| `docs/releases/v1.6/files/` | خروجی‌های انتشار ۱٫۶ |
| `docs/releases/v1.6/source/` | منبع تولید اسناد و نمودارها |
| `artifacts/reference_project/` | خروجی پروژه مرجع |
| `PROGRESS.md` | وضعیت تکمیل و موارد باز |

## ۱۴. خطاهای رایج

| نشانه | علت محتمل | اقدام |
|---|---|---|
| `iot-integrity` پیدا نمی‌شود | venv فعال یا نصب Editable نیست | فعال‌سازی venv و نصب dev |
| خطای sklearn | Extra یادگیری ماشین نصب نشده | نصب ml |
| خطای torch | Extra یادگیری عمیق نصب نشده | نصب deep-learning |
| Replay بدون بلوک قدیمی | start کوچک است | افزایش start |
| sensor id not found | شناسه در CSV وجود ندارد | بررسی ستون sensor_id |
| PostgreSQL connection refused | سرویس یا URL نادرست | بررسی سرویس، پورت و متغیر محیطی |
| OIDC 503 | تنظیم ناقص OIDC/Registry | بررسی راهنمای OIDC |
| OIDC 403 | Role یا Scope ناکافی | بررسی Role و `models:read` |

## ۱۵. ایمنی و محدودیت

آزمایش‌ها فقط روی داده مصنوعی، داده آزمایشگاهی مجاز یا داده عمومی با مجوز روشن اجرا شوند. بدون مجوز مکتوب روی حسگر، PLC، Gateway یا زیرساخت عملیاتی تغییر اعمال نکنید. خروجی شبیه‌ساز نتیجه میدانی نیست و باید Synthetic معرفی شود.

</div>