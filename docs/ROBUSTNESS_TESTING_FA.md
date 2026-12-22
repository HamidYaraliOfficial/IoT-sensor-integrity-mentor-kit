<div dir="rtl" align="right">

# راهنمای آزمون استحکام تشخیص یکپارچگی حسگرها

**نسخه:** Robustness Benchmark v1  
**ورودی:** دیتاست مصنوعی چندحسگری مخزن  
**هدف:** اندازه‌گیری حساسیت Detectorها به اختلال کیفیت داده و تغییر شرایط مشاهده، جدا از خانواده حمله‌ای که در Generator تولید شده است.

## ۱. محدوده و سیاست جلوگیری از Leakage

Robustness Benchmark داده را در دو مرحله مصرف می‌کند:

1. لایهٔ Perturbation فقط ستون‌های \`sensor_id\`، \`sample_index\` و \`value\` را دریافت می‌کند. هیچ Label، نوع حمله، Event ID یا مقدار اصلیِ مخفی‌شده به آن داده نمی‌شود.
2. لایهٔ Detector نیز فقط همان سه ورودی را می‌بیند و با Prefix کالیبراسیون قبل از حمله کار می‌کند. پس از تولید Prediction، Ground Truth اصلی برای Point/Event Metrics استفاده می‌شود.

سیاست این مسیر در فایل JSON ثبت و توسط Workflow اعتبارسنجی می‌شود:
- \`labels_used_for_perturbation = false\`
- \`attack_metadata_used_for_perturbation = false\`
- \`ground_truth_used_only_for_metrics = true\`

این طراحی مانع از آن می‌شود که انتخاب محل اغتشاش یا خروجی Detector از برچسب حمله اطلاع داشته باشد؛ با این حال، سناریوها هنوز مصنوعی و کنترل‌شده‌اند، نه توزیع آماری اثبات‌شدهٔ خرابی حسگر واقعی.

## ۲. سناریوهای موجود

| شناسه | روش اعمال | هدف آزمایش |
|---|---|---|
| \`clean\` | بدون تغییر مقدار | خط مبنای هر Seed/Level |
| \`noise_0_25sigma\` | نویز گاوسی با انحراف معیار ۰٫۲۵ برابر مقیاس Prefix | حساسیت به نویز کم |
| \`noise_0_50sigma\` | نویز گاوسی با انحراف معیار ۰٫۵ برابر مقیاس Prefix | حساسیت به نویز متوسط |
| \`missing_1pct\` | حذف تصادفی ۱٪ مقدارها و Forward-Fill | اثر Missingness کم |
| \`missing_5pct\` | حذف تصادفی ۵٪ مقدارها و Forward-Fill | اثر Missingness متوسط |
| \`gradual_drift_0_50sigma\` | افزایش خطی تا ۰٫۵ برابر مقیاس Prefix در بخش پس از کالیبراسیون | حساسیت به Drift تدریجی |
| \`random_spikes_1permille\` | Spike تصادفی در حدود ۱ در هزار نمونه با دامنه ۶σ | حساسیت به اختلال‌های لحظه‌ای |

برای هر حسگر، مقیاس Noise/Drift از Prefix کالیبراسیون مستقل محاسبه می‌شود. در صورت صفر بودن انحراف معیار، MAD به‌عنوان fallback استفاده می‌شود. Missingness با Forward-Fill جایگزین می‌شود؛ این نسخه هنوز سیاست‌های imputation دیگری را مقایسه نمی‌کند.

## ۳. اجرای محلی

ابتدا گروه وابستگی‌های پایه و ML را نصب کنید:

\`\`\`bash
pip install -e ".[dev,ml]"
\`\`\`

اجرای کامل ثابت همانند CI:

\`\`\`bash
iot-integrity robustness-benchmark \\
  --seeds 7 17 29 \\
  --levels 1 2 3 \\
  --scenarios clean noise_0_25sigma noise_0_50sigma missing_1pct missing_5pct gradual_drift_0_50sigma random_spikes_1permille \\
  --samples-per-sensor 1000 \\
  --calibration-samples 100 \\
  --output-dir artifacts/robustness-benchmark
\`\`\`

برای اجرای کوتاه توسعه:

\`\`\`bash
iot-integrity robustness-benchmark \\
  --seeds 7 \\
  --levels 1 \\
  --scenarios clean noise_0_25sigma missing_5pct \\
  --output-dir artifacts/robustness-smoke
\`\`\`

## ۴. خروجی‌ها

| فایل | محتوا |
|---|---|
| \`robustness_runs.csv\` | نتیجهٔ هر Detector، Seed، Level و Scenario با Point/Event Metrics |
| \`robustness_aggregates.csv\` | میانگین و انحراف معیار معیارها برای هر Scenario/Detector |
| \`robustness_summary.json\` | تنظیمات، سیاست Ground Truth، نسخهٔ سناریو، Hash داده و اغتشاش، شمار اجراها و محدودیت‌ها |
| \\`robustness_report.md\\` | گزارش قابل‌خواندن تنظیمات، جداسازی Ground Truth، جدول معیارهای تجمیعی، Fingerprintها و محدودیت‌ها |
| \\`robustness_manifest.json\\` | SHA-256 و اندازه بایت CSVها، Summary JSON و Markdown report برای Verify مستقل |

SHA-256 دیتاست اصلی و بردار مقدارهای اغتشاش‌یافته ذخیره می‌شود تا ورودی هر اجرای تکراری قابل مقایسه باشد. Seed مؤثر هر سناریو از Seed، Level و شمارهٔ سناریو ساخته می‌شود؛ ترتیب اجرا و نام سناریوها در Hash خروجی منعکس می‌شود.

در خروجی فعلی CI:
- ۳ Seed × ۳ Level × ۷ Scenario × ۶ Detector = **۳۷۸ اجرا**
- ۷ Scenario × ۶ Detector = **۴۲ تجمیع**
- ۹ دیتاست مبنا و ۶۳ Fingerprint اغتشاش

## ۵. تفسیر علمی

- افت F1 را همراه با تغییر False Positive Rate و Event False Alarm بررسی کنید؛ F1 به‌تنهایی کافی نیست.
- تأخیر کشف رخداد و تعداد False Alarm در ساعت حسگر باید کنار Recall گزارش شوند.
- نتایج هر Scenario را در سطح هر Detector و سپس میانگین/پراکندگی Seedها تحلیل کنید.
- Noise/Drift/Spike به‌عنوان اختلال کیفیت داده تعریف شده‌اند و لزوماً معادل یک حملهٔ سایبری نیستند.
- در Missingness، Forward-Fill ممکن است یک مقدار ثابت مصنوعی بسازد؛ اثر این imputation باید جدا از مدل Missingness بررسی شود.

## ۶. شواهد CI

Workflow \`.github/workflows/synthetic-benchmark.yml\` اکنون Benchmark پایه و Robustness را جداگانه اجرا می‌کند، متادیتا و سیاست عدم‌نشت را اعتبارسنجی می‌کند و CSV/JSON هر دو را در Artifact واحد ذخیره می‌کند.

**Commit آزموده‌شده:** \`29b5ce3df6a5c49a80405fc341405c63377403651da8c8e865f344e0efee838e\`

- Synthetic/Robustness Benchmark #50780341341: موفق؛ ۳۷۸ اجرا، ۴۲ تجمیع و ۶۳ Fingerprint.
- Python CI #50780341196: هفت Job موفق؛ Python 3.11/3.12 هرکدام ۲۳۸ passed و ۱۷ skipped؛ PostgreSQL ۲۰ passed؛ TimescaleDB ۱۵ passed؛ API ۵۳ passed؛ MQTT ۲۳ passed؛ Redis ۲ passed.
- Clean OS #50780341290: چهار Runner Windows/Ubuntu × Python 3.11/3.12، هرکدام ۱۰۲ passed.
- Gitleaks #50780341266، SBOM #50780341146 نیز موفق‌اند؛ Ruff در Jobهای تخصصی موفق است.

## ۷. محدودیت‌ها و گام بعد

- تمام داده‌ها مصنوعی‌اند؛ هیچ نتیجه‌ای را به‌عنوان عملکرد روی SWaT/WADI/HAI، کارخانه یا Gateway فیزیکی تفسیر نکنید.
- توزیع Noise/Missingness/Drift بر پایهٔ مدل‌های stress ساده است و هنوز از Datasheet/Field Logs کالیبره نشده.
- Forward-Fill تنها سیاست Imputation بررسی‌شده است.
- تعامل چند اغتشاش هم‌زمان، خطای کالیبراسیون، تغییر Sampling Rate، تأخیر/Out-of-order، سنسورهای خاموش و وابستگی‌های فیزیکی چندحسگری باید در نسخه‌های بعد اضافه شوند.
- Cross-Dataset/Cross-Device، calibration و uncertainty، ablation، آزمون بار و دادهٔ واقعی دارای مجوز همچنان الزامی‌اند.

</div>

### گزارش و یکپارچگی Artifactها

هر بار اجرای Benchmark سه فایل اصلی قبلی را حفظ می‌کند و دو خروجی تکمیلی نیز می‌سازد: robustness_report.md و robustness_manifest.json. Manifest شامل Hash و اندازه بایت فایل‌های Run CSV، Aggregate CSV، Summary JSON و Report Markdown است؛ خود Manifest عمداً از فهرست Hashها کنار گذاشته می‌شود تا چرخهٔ خودارجاعی ایجاد نشود. گزارش نیز Synthetic-only بودن آزمایش و محدودیت تعمیم میدانی را صریحاً حفظ می‌کند.
