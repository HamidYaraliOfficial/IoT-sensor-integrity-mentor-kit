<div dir="rtl" align="right">

# دفترچه جامع اجرای آزمایشگاه

**تهیه‌کننده و مدرس:** حمید یارعلی  
**محیط:** Python، داده مصنوعی و اجرای آفلاین

هر نتیجه پژوهشی باید همراه Commit، Seed، نسخه وابستگی، پیکربندی، Dataset ID و فایل خروجی ثبت شود. این دفترچه نتایج فرضی تولید نمی‌کند.

## اصول مشترک

1. فایل ورودی اصلی حفظ شود و هر دستکاری روی کپی انجام شود.
2. Event Time، Received Time و Timestamp دستگاه در ستون‌های مستقل بمانند.
3. Ground Truth شامل Label، Attack Type و Event ID وارد Featureهای Detector نشود.
4. پنجره‌های یک رخداد یا دستگاه بین Train و Test تقسیم نشوند.
5. Levelهای Dataset مصنوعی‌اند و نماینده فرایند کالیبره‌شده نیستند.

## آزمایش ۱ — آماده‌سازی محیط

~~~bash
python -m pip install -e ".[dev]"
python -m pip check
iot-integrity --help
pytest -q
~~~

**هدف:** کنترل نصب CLI و تست پایه.  
**شواهد:** نسخه Python، Commit SHA و Log تست.

## آزمایش ۲ — تولید سیگنال سالم

~~~bash
iot-integrity generate --samples 1000 --seed 42 --attack none --output data/lab/normal.csv
~~~

**هدف:** مشاهده رفتار پایه پنج خانواده حسگر.  
**کنترل:** Sensor ID، نوع، واحد، زمان و Sequence Number.  
**تفسیر:** روند و نویز طبیعی را از حمله جدا کنید؛ ثابت‌بودن کوتاه‌مدت الزاماً حمله نیست.  
**شواهد:** CSV، SHA-256 و Metadata اجرا.

## آزمایش ۳ — دیتاست شش‌حمله‌ای در سه سطح

~~~bash
iot-integrity dataset --samples-per-sensor 1000 --seed 42 --level 1 --output-dir data/lab/level1
iot-integrity dataset --samples-per-sensor 1000 --seed 42 --level 2 --output-dir data/lab/level2
iot-integrity dataset --samples-per-sensor 1000 --seed 42 --level 3 --output-dir data/lab/level3
~~~

**هدف:** مقایسه سناریوهای مصنوعی.  
**کنترل:** شش Attack Event، تعداد نمونه‌ها، توزیع برچسب، Seed و شناسه رخداد.  
**تفسیر:** Levelها شدت/دشواری سناریو را تغییر می‌دهند، نه سطح خطر واقعی را.

## آزمایش ۴ — تزریق داده جعلی (FDI)

~~~bash
iot-integrity generate --samples 1000 --seed 42 --attack false_data_injection --sensor-id temperature-01 --start 300 --duration 60 --intensity 5 --output data/lab/fdi.csv
~~~

**هدف:** مشاهده تغییر مقدار در پنجره مشخص.  
**کنترل:** مقدار اصلی فقط برای مقایسه پژوهشگر استفاده شود، نه ورودی Detector.  
**آزمایش تکمیلی:** شدت را تغییر دهید و نرخ هشدار کاذب و کشف را مقایسه کنید.  
**محدودیت:** تزریق خارج از محدوده فیزیکی آسان‌تر از FDI محدود به بازه مجاز است.

## آزمایش ۵ — بازپخش (Replay)

~~~bash
iot-integrity generate --samples 1000 --seed 42 --attack replay --sensor-id temperature-01 --start 300 --duration 60 --output data/lab/replay.csv
~~~

**هدف:** مشاهده محتوای قدیمی در زمان دریافت جدید.  
**کنترل:** Event Time و Sequence Number از بلوک قدیمی کپی می‌شوند، اما Received Time در موقعیت دریافت هدف باقی می‌ماند.  
**تفسیر:** مقدار عددی به‌تنهایی کافی نیست؛ تازگی، ترتیب پیام و Source Record ID نیز بررسی شوند.  
**خطای محتمل:** نبود بلوک مرجع قدیمی؛ start را افزایش دهید.

## آزمایش ۶ — انجماد حسگر

~~~python
iot-integrity generate --samples 1000 --seed 42 --attack sensor_freezing --sensor-id temperature-01 --start 300 --duration 60 --output data/lab/freezing.csv
~~~

**هدف:** تشخیص خروجی ثابت در برابر دوره طبیعی پایدار.  
**تفسیر:** Operating Mode، Sampling Rate و Variance مرجع باید لحاظ شوند.  
**شواهد:** نمودار قبل/بعد، شناسه رخداد و پنجره زمانی.

## آزمایش ۷ — رانش تدریجی و جهش

~~~bash
iot-integrity generate --samples 1000 --seed 42 --attack gradual_drift --sensor-id pressure-01 --start 300 --duration 60 --intensity 5 --output data/lab/drift.csv
iot-integrity generate --samples 1000 --seed 42 --attack spike_injection --sensor-id pressure-01 --start 300 --duration 60 --intensity 12 --output data/lab/spike.csv
~~~

**تحلیل:** برای Drift شیب، انباشت باقیمانده، EWMA/CUSUM و نرخ تغییر را بررسی کنید. برای Spike شدت، تعداد جهش، مدت و تأخیر کشف را ثبت کنید.  
**محدودیت:** تغییر طبیعی Setpoint می‌تواند شبیه Drift باشد.

## آزمایش ۸ — ناسازگاری بین‌حسگری

~~~bash
iot-integrity generate --samples 1000 --seed 42 --attack cross_sensor_inconsistency --sensor-id liquid_level-01 --start 300 --duration 60 --intensity 5 --output data/lab/cross_sensor.csv
~~~

**هدف:** مشاهده ناسازگاری حسگر در برابر رفتار مورد انتظار چندمتغیره.  
**تحلیل:** جریان، سطح، فشار و Operating Mode را کنار هم تحلیل کنید. همبستگی آماری معادل رابطه فیزیکی یا علیت نیست.  
**شواهد:** نمودار هم‌زمانی، Residual و فرضیات مدل.

## آزمایش ۹ — تغییر محیطی بدون حمله

از EnvironmentalProfile برای ایجاد تغییر رژیم، نویز و offset محیطی استفاده کنید. Label حمله نباید فقط به دلیل تغییر رژیم طبیعی فعال شود. آزمون باید نشان دهد که مدل چه زمانی هشدار کاذب می‌دهد و چه زمینه عملیاتی لازم دارد.

**هدف:** تفکیک تغییر طبیعی از دستکاری.  
**محدودیت:** مدل محیطی تقریبی است و جانشین شبیه‌ساز کالیبره‌شده Plant نیست.

## آزمایش ۱۰ — Feature و تشخیص مرجع

~~~python
import pandas as pd
from iot_sensor_integrity.detection import detect_reference_zscore
from iot_sensor_integrity.features import extract_temporal_features

frame = pd.read_csv("data/lab/normal.csv")
sensor = frame.loc[frame["sensor_id"].eq("temperature-01")].copy()
features = extract_temporal_features(sensor)
print(features.tail())

reference = sensor.loc[sensor["sample_index"] < 150, "value"]
evaluation = sensor.loc[sensor["sample_index"] >= 150, "value"]
scores = detect_reference_zscore(evaluation, reference, threshold=3.5)
print(scores.tail())
~~~

**هدف:** استفاده از پنجره کالیبراسیون جدا از ارزیابی.  
**تفسیر:** آمار مرجع فقط از Calibration محاسبه می‌شود؛ Detector از Label آزمون استفاده نمی‌کند. روش تک‌متغیره روابط بین حسگرها را مدل نمی‌کند.

## آزمایش ۱۱ — اجرای پروژه مرجع تا SQLite

~~~bash
iot-integrity reference-project --samples-per-sensor 1000 --calibration-samples 150 --seed 42 --level 1 --threshold 3.5 --output-dir artifacts/lab-reference
~~~

**خروجی مورد انتظار:**
- `synthetic_sensor_dataset.csv`
- `dataset_metadata.json`
- `detector_predictions.csv`
- `evaluation_report.json`
- `evaluation_report.md` — گزارش انسانی Point/Event و محدودیت‌ها
- `run_manifest.json` — پیکربندی و SHA-256/size فایل‌های خروجی برای Verify مستقل
- `reference_project.sqlite3`

**کنترل:** پنج حسگر و ۵۰۰۰ رکورد برای تنظیم پیش‌فرض؛ گزارش Point-Level و Event-Level جدا؛ SQLite Health Check موفق.  
**محدودیت:** نتیجه متعلق به داده مصنوعی است و عملکرد میدانی را اثبات نمی‌کند.

## آزمایش ۱۲ — Backup و Restore SQLite

~~~python
from iot_sensor_integrity.database import SQLiteStore

store = SQLiteStore("artifacts/lab-reference/reference_project.sqlite3")
before = store.measurement_count()
backup = store.backup("artifacts/lab-reference/backup.sqlite3")

restored = SQLiteStore(backup)
restored.initialize()
after = restored.measurement_count()
assert before == after
print({"before": before, "after": after, "backup": str(backup)})
~~~

این آزمایش Backup محلی SQLite است؛ سیاست نگهداری، رمزنگاری، انتقال خارج میزبان و Disaster Recovery باید جدا طراحی و آزمون شوند.

## آزمایش ۱۳ — PostgreSQL و API

**پیش‌نیاز:** Extra database، سرویس PostgreSQL و متغیر محیطی امن.  
**کنترل:** تست‌های `tests/integration/test_postgres_store.py` و `tests/integration/test_postgres_migrations.py` قراردادهای ذخیره‌سازی را نشان می‌دهند. CI از PostgreSQL 16 استفاده می‌کند؛ این به معنای آماده بودن PostgreSQL روی سیستم شخصی نیست.

## آزمایش ۱۴ — مرور امنیت

**مطالعه:** [گردش احراز هویت](docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md) و [OIDC/RBAC](docs/OIDC_RBAC_FA.md).  
**کنترل:** Nonce، Timestamp، Digest بدنه، Role، Scope برابر `models:read` و Audit.  
**محدودیت:** Token Issuance، MFA، TLS termination، KMS/Vault/HSM و SIEM مرکزی خارج از پیاده‌سازی محلی‌اند.

## قالب ثبت نتیجه

| فیلد | مقدار |
|---|---|
| Experiment ID | شناسه یکتا |
| Commit SHA | نسخه دقیق کد |
| Python / OS | محیط اجرا |
| Seed / Config | تنظیمات بازتولید |
| Dataset ID / SHA-256 | نسخه داده و هش |
| Train/Calibration/Test | مرز پنجره‌ها/دستگاه‌ها/سناریوها |
| Command | فرمان کامل |
| Result files | مسیر CSV/JSON/PNG/SQLite |
| Metrics | Point/Event و هزینه پردازشی |
| Limitations | محدودیت‌ها و موارد خارج دامنه |

</div>

هر اجرای `reference-project` همچنین `run_manifest.json` تولید می‌کند. این Manifest Hash و اندازه بایت CSV داده، Metadata، Prediction، JSON/Markdown report و SQLite را ثبت می‌کند. برای Verify مستقل از کد نمونه زیر استفاده کنید:

```bash
python - <<'PY'
import hashlib, json
from pathlib import Path
root = Path("artifacts/lab-reference")
manifest = json.loads((root / "run_manifest.json").read_text(encoding="utf-8"))
for artifact in manifest["artifacts"].values():
    path = Path(artifact["path"])
    assert path.is_file()
    assert path.stat().st_size == artifact["size_bytes"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == artifact["sha256"]
print("Artifact verification passed")
PY
```

