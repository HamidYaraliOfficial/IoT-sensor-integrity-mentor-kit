# گزارش و Manifest فرمان ارزیابی Point-Level

فرمان `iot-integrity evaluate` یک Baseline آماری تک‌حسگر با `robust_zscore` اجرا می‌کند. این فرمان آموزش مدل یا ارزیابی Event-Level نیست؛ Labelهای موجود در CSV فقط برای محاسبه Point-Level metrics استفاده می‌شوند و منشأ، واحد، معنای Label، مجوز یا کیفیت علمی فایل از روی آن استنتاج نمی‌شود.

## ۱. ورودی و اجرا

CSV باید حداقل ستون‌های زیر را داشته باشد:

| ستون | نقش |
|---|---|
| `sensor_id` | شناسه حسگری که باید ارزیابی شود |
| `value` | مقدار عددی ورودی Detector |
| `label` | Ground Truth دودویی با مقادیر ۰ و ۱؛ فقط برای محاسبه معیارها |

نمونه اجرا:

~~~bash
iot-integrity evaluate data/generated/sensor_data.csv \
  --sensor-id sensor-01 \
  --threshold 3.5 \
  --output reports/sensor-01-point-report.json
~~~

در صورت نبود فایل، نبود ستون الزامی یا نبودن شناسه حسگر، فرمان با خطای روشن متوقف می‌شود. `point_metrics()` نیز ورودی‌های دودویی و طول برابر Labelها را کنترل می‌کند.

## ۲. سه فایل خروجی

اگر مسیر خروجی `reports/sensor-01-point-report.json` باشد، سه فایل کنار هم ساخته می‌شوند:

| فایل | محتوا |
|---|---|
| `sensor-01-point-report.json` | نوع ارزیابی، Hash/اندازه ورودی، تنظیمات، شمار کل ردیف‌ها و ردیف‌های حسگر انتخاب‌شده، Point metrics و محدودیت‌ها |
| `sensor-01-point-report.md` | گزارش قابل‌خواندن شامل ورودی، Hash، حسگر، Threshold، شمار ردیف‌ها، معیارها و محدودیت‌ها |
| `sensor-01-point-report_manifest.json` | SHA-256 و اندازه بایت CSV ورودی و هر دو Report |

Manifest شامل نوع `iot-sensor-integrity-point-evaluation`، تنظیمات حسگر/Threshold، نوع Detector، تعداد ردیف‌ها و فهرست Artifactها است. خودش را Hash نمی‌کند؛ `manifest_self_hash` برابر null است تا چرخه خودارجاعی ایجاد نشود.

## ۳. Point-Level metrics

گزارش معیارهای زیر را ثبت می‌کند:

- TP، TN، FP و FN
- Accuracy، Precision، Recall و F1
- False Positive Rate

این فرمان Event-F1، Event matching، Detection Delay، False Alarms per Hour یا localization رخداد را محاسبه نمی‌کند. برای معیارهای Event-Level از مسیرهای ارزیابی و Benchmark مربوط استفاده کنید.

## ۴. بررسی مستقل سلامت فایل‌ها

Manifest را می‌توان بدون اتکا به منطق CLI از روی بایت فایل‌های واقعی بررسی کرد:

~~~python
import hashlib
import json
from pathlib import Path

manifest_path = Path("reports/sensor-01-point-report_manifest.json")
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

entries = {
    "input": manifest["input"],
    **manifest["artifacts"],
}
for name, entry in entries.items():
    path = Path(entry["path"])
    assert path.is_file(), f"Missing artifact: {name}"
    assert path.stat().st_size == entry["size_bytes"], f"Size mismatch: {name}"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == entry["sha256"], f"SHA-256 mismatch: {name}"

print("Point-evaluation inputs and reports are intact.")
~~~

تست `tests/test_point_evaluation_cli.py` اجرای موفق، تولید هر سه فایل، تطبیق SHA-256/size و رد CSV فاقد ستون `label` را بررسی می‌کند.

## ۵. محدودیت‌های تفسیری

- Z-score مقاوم یک Baseline آماری است، نه یک مدل آموزش‌دیده یا اثبات تشخیص حمله.
- کیفیت نتیجه به معنای Ground Truth، صحت واحدها، Split، کالیبراسیون و نمایندگی داده وابسته است.
- CSV دارای `label` به‌تنهایی اثبات نمی‌کند که Labelها بیانگر دستکاری/حمله‌اند.
- این فرمان مبدأ Synthetic/Real، License، DOI، Sensor mapping یا صحت فیزیکی داده را استنتاج نمی‌کند.
- Hash یکپارچگی بایت فایل را کنترل می‌کند؛ منشأ مستقل، صحت معنایی، مجوز یا اعتبار علمی را اثبات نمی‌کند.
- برای ادعای میدانی، باید داده دارای مجوز، پروتکل مستقل، Holdout مناسب و بازبینی انسانی اجرا شود.
