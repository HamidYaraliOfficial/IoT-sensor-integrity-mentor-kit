# بسته خروجی و Manifest فرمان generate

فرمان `iot-integrity generate` یک جریان چندحسگری مصنوعی می‌سازد و می‌تواند یک خانواده حمله را روی پنجره مشخص اعمال کند. داده خروجی برای آموزش، آزمایش و بازتولیدپذیری آفلاین است و اندازه‌گیری Plant واقعی محسوب نمی‌شود.

## ۱. تولید داده سالم

~~~bash
iot-integrity generate --samples 1000 --seed 42 --attack none \
  --output data/generated/sensor_data.csv
~~~

## ۲. تولید یک حمله روی حسگر مشخص

~~~bash
iot-integrity generate --samples 1000 --seed 42 \
  --attack false_data_injection --sensor-id temperature-01 \
  --start 300 --duration 60 --intensity 5 \
  --output data/generated/temperature-01-fdi.csv
~~~

برای هر حملهٔ غیر از `none`، مشخص‌کردن `--sensor-id` اجباری است. فرمان قبل از تولید داده، این شرط را کنترل می‌کند تا پنجره حمله به چند حسگر به‌صورت مبهم اعمال نشود. `event_id` نیز به‌صورت قطعی از نوع حمله و Seed ساخته می‌شود؛ بنابراین اجرای مجدد با کد، نسخه وابستگی، پارامترها و Seed یکسان، خروجی یکسانی می‌سازد.

## ۳. سه فایل خروجی

اگر مسیر CSV برابر `data/generated/temperature-01-fdi.csv` باشد، سه فایل ایجاد می‌شوند:

| فایل | محتوا |
|---|---|
| `temperature-01-fdi.csv` | جریان دادهٔ چندحسگری و برچسب‌های مصنوعی |
| `temperature-01-fdi.metadata.json` | Dataset ID مبتنی بر SHA-256، مبدأ Synthetic، نسخه Generator، پارامترها، تعداد ردیف/حسگر، توزیع Label و مشخصات رخداد حمله |
| `temperature-01-fdi.manifest.json` | SHA-256 و اندازه دقیق بایت CSV و Metadata |

Manifest نوع `iot-sensor-integrity-cli-generated-dataset` دارد و خودش را Hash نمی‌کند؛ `manifest_self_hash` برابر null است تا چرخهٔ خودارجاعی ایجاد نشود. CLI مسیر سه فایل، Dataset ID، شمار ردیف‌ها، شمار حسگرها و SHA-256 فایل CSV را نیز در خروجی JSON چاپ می‌کند.

## ۴. Verify مستقل

~~~python
import hashlib
import json
from pathlib import Path

csv_path = Path("data/generated/temperature-01-fdi.csv")
metadata_path = csv_path.with_suffix(".metadata.json")
manifest_path = csv_path.with_suffix(".manifest.json")
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

expected = {
    "dataset_csv": csv_path,
    "metadata_json": metadata_path,
}
for name, path in expected.items():
    record = manifest["artifacts"][name]
    assert path.is_file()
    assert record["size_bytes"] == path.stat().st_size
    assert record["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()

print("Generated stream and metadata hashes are valid.")
~~~

تست `tests/test_generate_cli_manifest.py` موارد زیر را کنترل می‌کند:

- تولید CSV، Metadata و Manifest؛ پنج شناسه حسگر و تعداد ردیف مورد انتظار.
- تطبیق SHA-256 و اندازه بایت هر دو Artifact با فایل واقعی.
- تکرار دقیق CSV و Dataset ID برای Seed/پارامترهای یکسان، حتی با حمله فعال.
- الزام `--sensor-id` برای حمله و Event ID قطعی.

## ۵. مرزهای تفسیری

- داده در این فرمان Synthetic است؛ حمله و Ground Truth به‌صورت برنامه‌ای ساخته می‌شوند.
- Hash یکپارچگی بایت فایل را می‌سنجد؛ امضای دیجیتال یا اثبات منشأ ناشر نیست.
- تکرارپذیری به نسخه کد، نسخه وابستگی‌ها، پارامترها، محیط و Seed وابسته است.
- برچسب مصنوعی، معنای عملیاتی یا سایبری در دادهٔ واقعی را اثبات نمی‌کند.
- برای داده خارجی، مجوز، DOI/Terms، واحد فیزیکی، نگاشت حسگر و معنای Label باید جداگانه بررسی شوند.

## ۶. فرمان dataset و مسیر Manifest

فرمان `iot-integrity dataset` از `write_dataset()` استفاده می‌کند و اکنون مسیر فایل Manifest را در JSON خروجی CLI نیز نشان می‌دهد:

~~~bash
iot-integrity dataset --samples-per-sensor 1000 --seed 42 --level 1 \
  --output-dir data/generated
~~~

برای Seed برابر ۴۲ و Level برابر ۱، فایل‌های CSV، Metadata و Manifest در پوشه خروجی ساخته می‌شوند. نام CSV به شکل `iot_sensor_integrity_L1_seed42.csv` است و دو فایل جانبی با پسوندهای `.metadata.json` و `.manifest.json` ساخته می‌شوند. JSON خروجی CLI هر سه مسیر `csv`, `metadata`, `manifest` را برمی‌گرداند.

تفاوت این دو مسیر:
- `generate`: جریان چندحسگری پایه را می‌سازد و می‌تواند یک حمله مشخص را روی یک حسگر اعمال کند؛ شناسه رخداد برای Seed ثابت قطعی است.
- `dataset`: بسته چندحسگری با سطح حمله `level` می‌سازد و سیاست/شدت سناریوها را از Dataset Builder می‌گیرد.

هر دو مسیر CSV/Metadata را Hash و اندازه‌گیری می‌کنند؛ محتوا و سیاست تولید دو فرمان متفاوت است و نباید خروجی آن‌ها با هم اشتباه گرفته شود.

