<div dir="rtl" align="right">

# شروع سریع فارسی

## ۱. پیش‌نیازها

- Python 3.11 یا جدیدتر
- Git
- حداقل ۲ گیگابایت فضای آزاد برای اجرای نمونه‌ها

## ۲. دریافت مخزن

```bash
git clone https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit.git
cd IoT-sensor-integrity-mentor-kit
```

## ۳. محیط مجازی و نصب

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Linux / macOS:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

برای مدل‌های یادگیری ماشین کلاسیک:

```bash
pip install -e ".[dev,ml]"
```

## ۴. اجرای آزمون‌ها

```bash
pytest -q
ruff check src tests
```

## ۵. ساخت دیتاست مصنوعی کامل

```bash
iot-integrity dataset --samples-per-sensor 1000 --seed 42 --level 1
```

خروجی شامل CSV پنج نوع حسگر و JSON Metadata است که شش خانواده حمله را پوشش می‌دهد.

سطوح:
- Level 1: حملات آشکار برای آموزش پایه
- Level 2: شدت کمتر همراه نویز
- Level 3: تغییرات ظریف‌تر و دامنه دشوارتر

توجه: این داده‌ها مصنوعی آموزشی‌اند و اندازه‌گیری واقعی فرایند صنعتی نیستند.

## ۶. تولید داده سالم یا یک حمله

```bash
iot-integrity generate --samples 1000 --seed 42 --attack none
```

```bash
iot-integrity generate --samples 1000 --seed 42 \
  --attack false_data_injection \
  --sensor-id temperature-01 \
  --start 300 --duration 60 --intensity 5
```

برای Replay، زمان شروع باید از طول پنجره Replay بزرگ‌تر باشد تا بلوک مرجع قدیمی وجود داشته باشد.

## ۷. ارزیابی Baseline

```bash
iot-integrity evaluate data/generated/sensor_data.csv \
  --sensor-id temperature-01 --threshold 3.5
```

این Baseline از Robust Z-score استفاده می‌کند و یک Detector عمومی/قطعی برای همه حملات نیست. نتیجه باید همراه با محدودیت، نرخ هشدار کاذب و معیار Event-Level تفسیر شود.

## ۸. راه‌اندازی SQLite

```bash
python -c "from iot_sensor_integrity.database import SQLiteStore; s=SQLiteStore(); s.initialize(); print(s.health_check())"
```

ثبت دیتاست با Python:

```python
from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.simulation import build_synthetic_dataset

data, metadata = build_synthetic_dataset(seed=42, level=1)
store = SQLiteStore("data/iot_integrity.sqlite3")
store.initialize()
print(store.store_dataframe(data, random_seed=metadata["seed"]))
print(store.measurement_count())
```

## ۹. اصول ایمنی و صحت آزمایش

- فقط از داده مصنوعی یا مجموعه‌داده‌ای استفاده کنید که مجوز استفاده از آن را بررسی کرده‌اید.
- هیچ پیام یا تغییری به حسگر یا سامانه عملیاتی ارسال نکنید.
- فایل داده اولیه را حفظ و نسخه دستکاری‌شده را جداگانه ذخیره کنید.
- زمان دستگاه، زمان رویداد و زمان دریافت را با هم اشتباه نگیرید.
- از ورود `original_value`، `attack_type` یا سایر برچسب‌های حقیقت مبنا به ویژگی‌های مدل جلوگیری کنید.
- برای ارزیابی، داده‌های یک رخداد یا پنجره‌های هم‌پوشان را میان آموزش و آزمون تقسیم نکنید.

## ۱۰. اجرای مسیر پروژه مرجع سرتاسری

~~~bash
iot-integrity reference-project --samples-per-sensor 1000 --calibration-samples 150 --seed 42 --level 1 --threshold 3.5 --output-dir artifacts/reference_project
~~~

این فرمان داده مصنوعی چندحسگری می‌سازد، Calibration را از Evaluation جدا می‌کند، تشخیص Robust Z-score را اجرا می‌کند، معیارهای Point/Event را محاسبه و تمام داده را در SQLite ذخیره می‌کند. محدودیت‌های تک‌متغیره بودن Detector و مصنوعی بودن داده را در گزارش لحاظ کنید.

## اجرای ده پروژه کوچک آموزشی

~~~bash
python -m examples.small_projects.run_all --seed 42 --output-dir artifacts/small_projects
~~~

اجرای یک پروژه به‌صورت جداگانه:

~~~bash
python -m examples.small_projects.run_all --project 04 --seed 42
~~~

خروجی هر پروژه در پوشه مستقل ذخیره می‌شود. راهنمای هر ده نمونه و محدودیت‌های آن‌ها در [examples/small_projects/README_FA.md](examples/small_projects/README_FA.md) قرار دارد.

## اجرای Benchmark تکرارپذیر چندSeed و چندLevel

```bash
iot-integrity benchmark --seeds 7 17 29 --levels 1 2 3 --samples-per-sensor 1000 --calibration-samples 100 --output-dir artifacts/synthetic_benchmark
```

خروجی شامل ۵۴ اجرای شش Detector روی ۹ سناریوی مصنوعی، CSV اجراها، تجمیع میانگین/انحراف معیار و JSON شامل SHA-256 دیتاست‌هاست. این Benchmark آموزشی است؛ برای ادعای عملکرد واقعی به داده دارای مجوز، Split مستقل و ارزیابی بین‌دامنه‌ای نیاز است. جزئیات در [راهنمای Benchmark](docs/SYNTHETIC_BENCHMARK_GUIDE_FA.md) آمده است.

## ۱۱. راهنماهای بعدی

- [راهنمای معماری](docs/architecture_fa.md)
- [امنیت و احراز هویت](docs/SECURITY_AUTHENTICATION_FA.md)
- [شش جزوه حمله](docs/attacks/)
- [راهنمای دیتاست‌ها](docs/datasets/dataset_profiles_fa.md)
- [فرهنگ داده](docs/data_dictionary_fa.md)
- [پروتکل ارزیابی](docs/evaluation_protocol_fa.md)
- [راهنمای نصب کامل](INSTALLATION_AND_SETUP_FA.md)
- [دفترچه آزمایشگاه](FULL_LAB_WORKBOOK_FA.md)
- [پروژه مرجع](docs/REFERENCE_PROJECT_GUIDE_FA.md)
- [واژه‌نامه دوزبانه](docs/technical_glossary_fa_en.md)
- [بانک پرسش منتور](docs/MENTOR_QUESTION_BANK_FA.md)
- [وضعیت پروژه](PROGRESS.md)

</div>


## بستهٔ مستندات نسخهٔ ۱٫۶

پس از موفقیت Workflow، نسخه‌های PDF/Word/PowerPoint مستقل در docs/releases/v1.6/files/ قرار می‌گیرند. بسته شامل کتابچه، کتاب جامع، آزمایشگاه، راهنمای کدنویسی، دیتاست، پایگاه داده، ارزیابی، گزارش و ارائه مسابقه، ۱۹ ماژول و شش راهنمای حمله است.

برای ردیابی نیازمندی‌ها و محدودیت هر پیاده‌سازی، به docs/MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md مراجعه کنید. نتایج مدل تنها با Dataset Card، Seed، Split بدون leakage، Model Card و فایل خروجی قابل بازتولید گزارش شوند.
