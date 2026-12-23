# گزارش و Manifest فرمان ارزیابی Point-Level و Event-Level اختیاری

فرمان `iot-integrity evaluate` یک Baseline آماری تک‌حسگر با `robust_zscore` اجرا می‌کند. به‌صورت پیش‌فرض فقط معیارهای Point-Level را محاسبه می‌کند؛ با گزینه صریح `--event-level`، در صورت وجود زمان و شناسه رخداد معتبر، معیارهای Event-Level نیز با matching یک‌به‌یک افزوده می‌شوند. این فرمان آموزش مدل نیست و منشأ، واحد، معنای Label، مجوز یا کیفیت علمی فایل را استنتاج نمی‌کند.

## ۱. ورودی و اجرا

برای جلوگیری از آلودگی Baseline به نمونه‌های ارزیابی، یک CSV جداگانه برای کالیبراسیون که مسئول داده آن را از بازه سالم انتخاب و تأیید کرده است، می‌تواند با `--reference-csv` داده شود. این فایل باید ستون‌های `sensor_id` و `value` داشته باشد و به‌صورت مستقل از بازه ارزیابی انتخاب شده باشد. CLI فقط ساختار، وجود حسگر انتخابی و تفاوت مسیر فایل را کنترل می‌کند؛ سالم‌بودن داده و نبود هم‌پوشانی زمانی/ردیفی را اثبات نمی‌کند و این مسئولیت بر عهده متولی داده است. شناسه Reference با `--reference-sensor-id` تعیین می‌شود و در صورت حذف، برابر `--sensor-id` در نظر گرفته می‌شود.

CSV باید حداقل ستون‌های زیر را داشته باشد:

| ستون | نقش |
|---|---|
| `sensor_id` | شناسه حسگری که باید ارزیابی شود |
| `value` | مقدار عددی ورودی Detector |
| `label` | Ground Truth دودویی با مقادیر ۰ و ۱؛ فقط برای محاسبه معیارها |
| `event_time` | زمان رخداد دستگاه؛ برای Event-Level الزامی است |
| `attack_event_id` | شناسه غیرخالی برای تمام ردیف‌های دارای `label=1`؛ برای Event-Level الزامی است |
| `received_at` | زمان دریافت Gateway؛ در صورت وجود، برای matching رخداد بر `event_time` اولویت دارد |
| `scenario_id`، `attack_type` | اختیاری؛ برای تفکیک سناریو و توصیف نوع حمله در گزارش رخداد استفاده می‌شوند |

برای ساخت یک ورودی دارای رخداد برچسب‌خورده، ابتدا یک سناریوی حمله مصنوعی بسازید و سپس آن را ارزیابی کنید:

~~~bash
iot-integrity generate --samples 1000 --seed 42 \
  --attack false_data_injection --sensor-id sensor-01 \
  --start 300 --duration 60 --output data/generated/sensor_data.csv

iot-integrity evaluate data/generated/sensor_data.csv \
  --sensor-id sensor-01 --threshold 3.5 \
  --reference-csv data/calibration/healthy_reference.csv \
  --reference-sensor-id sensor-01 --event-level \
  --event-tolerance-seconds 1 --event-merge-gap-seconds 2 \
  --output reports/sensor-01-point-event-report.json
~~~

در صورت نبود فایل، نبود ستون الزامی یا نبودن شناسه حسگر، فرمان با خطای روشن متوقف می‌شود. `point_metrics()` نیز ورودی‌های دودویی و طول برابر Labelها را کنترل می‌کند.

## ۲. سه فایل خروجی

برای هر مسیر خروجی داده‌شده با `--output`، سه فایل هم‌نام کنار هم ساخته می‌شوند؛ پسوند JSON، Markdown و Manifest ثابت است:

| فایل | محتوا |
|---|---|
| `<output-stem>.json` | نوع ارزیابی، Hash/اندازه ورودی، تنظیمات، شمار کل ردیف‌ها و ردیف‌های حسگر انتخاب‌شده، Point metrics و محدودیت‌ها |
| `<output-stem>.md` | گزارش قابل‌خواندن شامل ورودی، Hash، حسگر، Threshold، شمار ردیف‌ها، معیارها و محدودیت‌ها |
| `<output-stem>_manifest.json` | SHA-256 و اندازه بایت CSV ورودی و هر دو Report |

در صورت استفاده از `--reference-csv`، گزارش JSON و Manifest علاوه بر ورودی ارزیابی، مسیر، اندازه، SHA-256، شناسه حسگر و دامنه کنترل ساختاری فایل Reference را نیز ثبت می‌کنند. استفاده از فایل جداگانه، استقلال واقعی بازه‌ها را اثبات نمی‌کند؛ انتخاب بازه سالم و عدم هم‌پوشانی باید توسط مسئول داده تأیید شود.

Manifest در حالت Point-Level نوع `iot-sensor-integrity-point-evaluation` و در حالت Event-Level نوع `iot-sensor-integrity-point-event-evaluation` دارد. تنظیمات matching نیز در حالت Event ثبت می‌شوند. خودش را Hash نمی‌کند؛ `manifest_self_hash` برابر null است تا چرخه خودارجاعی ایجاد نشود.

## ۳. ارزیابی Event-Level اختیاری

گزینه `--event-level` فقط وقتی فعال می‌شود که ستون‌های `event_time` و `attack_event_id` موجود باشند و هر ردیف مثبت (`label=1`) شناسه رخداد غیرخالی داشته باشد. فرمان در صورت فقدان ستون یا شناسه، با خطای روشن متوقف می‌شود؛ شناسه رخداد از روی زمان یا Label حدس زده نمی‌شود.

پارامترهای کنترل تطبیق:

- `--event-tolerance-seconds`: تلورانس زمانی در دو سوی بازه Ground Truth؛ پیش‌فرض صفر و مقدار منفی/غیرمتناهی رد می‌شود.
- `--event-merge-gap-seconds`: فاصله مجاز برای ادغام Alarmهای جدا از هم؛ پیش‌فرض صفر. نقاط Alarm مجاور در ترتیب زمانی در یک Episode قرار می‌گیرند.
- در صورت وجود `received_at`، این زمان دریافت Gateway ساعت اصلی رخداد است؛ در غیر این صورت `event_time` استفاده می‌شود.
- هر Prediction Episode حداکثر به یک Ground-Truth Event متصل می‌شود. گزارش Event Precision/Recall/F1، تعداد رخدادهای ازدست‌رفته و هشدار کاذب، Detection Delay و False Alarms per Sensor-Hour را ثبت می‌کند.

خروجی JSON علاوه بر `point_metrics`، کلید `event_metrics` و تنظیمات matching را دارد؛ Markdown جدول معیارها را نشان می‌دهد و Manifest نوع `iot-sensor-integrity-point-event-evaluation` را ثبت می‌کند. بدون گزینه `--event-level`، قرارداد قدیمی Point-Level حفظ می‌شود. اگر `--reference-csv` داده نشود، Robust Z-score همچنان از کل مقادیر فایل ارزیابی Median/MAD می‌سازد؛ در چنین حالتی آلودگی داده می‌تواند Baseline را جابه‌جا کند و نتیجه اکتشافی تلقی می‌شود.

## ۴. Point-Level metrics

گزارش معیارهای زیر را ثبت می‌کند:

- TP، TN، FP و FN
- Accuracy، Precision، Recall و F1
- False Positive Rate

بدون گزینه `--event-level`، این فرمان فقط Point metrics را محاسبه می‌کند. با گزینه Event-Level، Event-F1، Event matching، Detection Delay و False Alarms per Sensor-Hour نیز گزارش می‌شوند. هیچ‌یک از این معیارها به‌تنهایی صحت Ground Truth، هم‌زمانی ساعت‌ها یا اعتبار فیزیکی مرز رخداد را تضمین نمی‌کند.

## ۵. بررسی مستقل سلامت فایل‌ها

مسیر Manifest را از مقدار `--output` به‌دست آورید؛ برای نمونه، خروجی `reports/sensor-01-point-event-report.json` دارای Manifest با نام `reports/sensor-01-point-event-report_manifest.json` است. سپس Manifest را می‌توان بدون اتکا به منطق CLI از روی بایت فایل‌های واقعی بررسی کرد:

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

تست `tests/test_point_evaluation_cli.py` حالت‌های Point و Event، تولید هر سه فایل، تطبیق SHA-256/size، رد ستون‌های رخداد مفقود و رد شناسه رخداد ناقص را بررسی می‌کند.

## ۶. محدودیت‌های تفسیری

- Z-score مقاوم یک Baseline آماری است، نه یک مدل آموزش‌دیده یا اثبات تشخیص حمله.
- فایل Reference باید از یک بازه سالم مستقل انتخاب شود؛ کد به‌تنهایی سالم‌بودن Reference را اثبات نمی‌کند.
- کیفیت نتیجه به معنای Ground Truth، صحت واحدها، Split، کالیبراسیون و نمایندگی داده وابسته است.
- CSV دارای `label` به‌تنهایی اثبات نمی‌کند که Labelها بیانگر دستکاری/حمله‌اند.
- این فرمان مبدأ Synthetic/Real، License، DOI، Sensor mapping یا صحت فیزیکی داده را استنتاج نمی‌کند.
- Hash یکپارچگی بایت فایل را کنترل می‌کند؛ منشأ مستقل، صحت معنایی، مجوز یا اعتبار علمی را اثبات نمی‌کند.
- برای ادعای میدانی، باید داده دارای مجوز، پروتکل مستقل، Holdout مناسب و بازبینی انسانی اجرا شود.
