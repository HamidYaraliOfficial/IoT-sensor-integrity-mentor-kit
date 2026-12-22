# راهنمای Benchmark چندSeed و چندسطحی داده مصنوعی

## هدف

این Benchmark شش Detector آماری/جریانی را روی سناریوهای مصنوعی چندحسگری و شش خانواده حمله مقایسه می‌کند. هدف آن بررسی حساسیت نتایج به Seed و سطح دشواری است؛ این خروجی، ارزیابی بین‌دامنه‌ای یا اعتبارسنجی Plant واقعی نیست.

## اجرا

```bash
python -m pip install -e ".[dev]"
iot-integrity benchmark --seeds 7 17 29 --levels 1 2 3 --samples-per-sensor 1000 --calibration-samples 100 --output-dir artifacts/synthetic_benchmark
```

خروجی‌ها:

- `benchmark_runs.csv`: یک ردیف برای هر ترکیب Seed، Level و Detector.
- `benchmark_aggregates.csv`: میانگین و انحراف معیار معیارها برای هر Level و Detector.
- `benchmark_summary.json`: پیکربندی، Hash دیتاست‌ها، سیاست جلوگیری از Leakage، آمار Bootstrap/مقایسه زوجی و محدودیت‌ها.
- `benchmark_report.md`: گزارش خوانا شامل پارامترها، جداسازی Ground Truth، جدول تجمیع معیارها، محدودیت‌ها و فهرست خروجی‌ها.
- `benchmark_manifest.json`: SHA-256 و اندازه بایت CSVها، Summary JSON و گزارش Markdown؛ Manifest خودش را Hash نمی‌کند.

## روش‌ها

1. Robust Z-score با Median/MAD و Reference مستقل.
2. EWMA با حالت اولیه مبتنی بر Calibration.
3. CUSUM دوطرفه با Reference و Scale ثابت.
4. IQR با Quantileهای Reference.
5. Stuck-at با پنجره ثابت.
6. Majority Vote با حداقل سه رأی از پنج روش.

تمام آستانه‌ها از قبل ثابت‌اند و در این Benchmark برای هر Seed یا Level بهینه‌سازی نمی‌شوند.

## جداسازی Calibration و Ground Truth

Generator برای شش رخداد حمله، شروع پنجره را در `sample_index >= 120` قرار می‌دهد. Benchmark، ۱۰۰ نمونه اول هر حسگر را فقط با شرط `sample_index < 100` برای Calibration انتخاب می‌کند. تابع Detector فقط `sensor_id`، `sample_index` و `value` را دریافت می‌کند؛ برچسب، نوع حمله، شناسه رخداد و مقدار اولیه در انتخاب/تولید پیش‌بینی وارد نمی‌شوند. این اطلاعات تنها پس از پایان پیش‌بینی برای محاسبه Point/Event metrics خوانده می‌شوند.

## معیارها

معیارهای نقطه‌ای: Accuracy، Precision، Recall، F1 و False Positive Rate.

معیارهای رخدادی: Event Precision/Recall/F1، تعداد رخداد تشخیص‌یافته/هشدار کاذب، False Alarms per Sensor-Hour و Mean Detection Delay.

برای تفسیر علمی، F1 را جدا از نرخ هشدار کاذب، تأخیر، Seed و Level گزارش کنید. یک میانگین بالا به‌تنهایی نشان‌دهنده پایداری عملیاتی نیست.

## نمونه نتیجه اجرای کامل در CI — ۲۰ دسامبر ۲۰۲۶

[Workflow کامل Benchmark #50690503686](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50690503686) با سه Seed، سه Level و شش Detector، ۵۴ اجرا و ۱۸ تجمیع تولید کرد. Macro-F1 میانگین سه Level و Event-F1 میانگین سه Level به شرح زیر است:

| Detector | Macro Point-F1 | Event-F1 | False Alarms / Sensor-Hour |
|---|---:|---:|---:|
| Robust Z-score | 0.117 | 0.040 | 2.593 |
| EWMA | 0.107 | 0.011 | 12.915 |
| CUSUM | 0.118 | 0.587 | 0.069 |
| IQR | 0.115 | 0.037 | 2.989 |
| Stuck-at | 0.283 | 0.286 | 0.000 |
| Majority Vote | 0.116 | 0.037 | 2.969 |

این نتیجه یک هشدار کیفیت است، نه ادعای عملکرد: F1 نقطه‌ای اکثر Baselineها پایین است و EWMA نرخ هشدار کاذب بالایی دارد. Event-F1 بالاتر CUSUM باید همراه با FPR نقطه‌ای و قواعد تطبیق رخداد تفسیر شود. گام بعد، تحلیل حساسیت آستانه فقط روی Validation، بهبود مدل‌های process-aware و ارزیابی مستقل است؛ انتخاب پارامتر با Ground Truth آزمون ممنوع است.

## محدودیت‌ها

- فقط Generator مصنوعی همین مخزن به‌کار می‌رود.
- مقایسه بین دستگاه، بین Dataset، Cross-Plant و داده واقعی در این آزمایش انجام نمی‌شود.
- آستانه‌ها Baseline آموزشی‌اند، نه پارامتر Production.
- نتایج برای انتخاب روش یا ادعای عملکرد میدانی کافی نیستند؛ ارزیابی واقعی به داده دارای مجوز، پروتکل زمانی، Split مستقل و Ground Truth معتبر نیاز دارد.

### بررسی سلامت خروجی‌ها

برای هر اجرا، Manifest مستقل تولید می‌شود. تمام مسیرها، اندازه‌ها و SHA-256 فایل‌های خروجی را می‌توان با Python دوباره محاسبه کرد. این کنترل، یکپارچگی فایل‌های Artifact پس از تولید/انتقال را بررسی می‌کند؛ صحت علمی داده یا تعمیم به Plant واقعی را اثبات نمی‌کند.

