<div dir="rtl" align="right">

# راهنمای ارزیابی Cross-Domain برای آشکارساز Online

**وضعیت:** Adapter و CLI یکپارچهٔ PIADE پیاده‌سازی و با Fixture مصنوعی آزموده شده‌اند؛ اجرای تجربی روی فایل خام رسمی هنوز انجام نشده است.  
**ماژول:** `iot_sensor_integrity.evaluation.cross_domain`  
**فرمان CLI:** `iot-integrity cross-domain-evaluate`

## ۱. هدف و مرز ادعا

این ابزار ارزیابی انتقال کالیبراسیون سالم از یک دامنهٔ مبدأ به یک دامنهٔ مقصد را فراهم می‌کند. مدل از مقادیر سالم مبدأ برای ساخت Baseline هر حسگر استفاده می‌کند و سپس مقادیر مقصد را به ترتیب زمانی پردازش می‌کند. برچسب‌های Ground Truth مقصد از مسیر Fit و Prediction جدا هستند و پس از پایان پیش‌بینی به Metricها متصل می‌شوند.

این ابزار به‌تنهایی یک نتیجهٔ Cross-Domain تولید نمی‌کند. نتیجه فقط زمانی معتبر است که دو Dataset مستقل و مجاز، فایل‌های واقعی، Hash، مجوز، استناد، نگاشت معنایی حسگرها و Ground Truth قابل دفاع فراهم شده باشند. تست‌های CI از Fixture مصنوعی استفاده می‌کنند و نتیجهٔ تجربی محسوب نمی‌شوند.

## ۲. قرارداد سه ورودی

### ۲.۱ مرجع سالم مبدأ

فایل CSV باید این ستون‌ها را داشته باشد:

| ستون | الزام | توضیح |
|---|---|---|
| `sensor_id` | اجباری | شناسهٔ کانال مرجع |
| `value` | اجباری | مقدار عددی و متناهی |
| `label` | اختیاری | اگر وجود دارد، همهٔ مقادیر باید صفر باشند |

هیچ نمونهٔ برچسب‌خورده به‌عنوان حمله اجازهٔ ورود به کالیبراسیون مبدأ را ندارد. فایل مرجع باید فقط از پنجره سالم Train انتخاب شده باشد؛ مرز زمانی و روش انتخاب آن باید در Manifest پژوهش ثبت شود.

### ۲.۲ اندازه‌گیری‌های مقصد

| ستون | الزام | توضیح |
|---|---|---|
| `record_id` | اجباری | شناسه یکتای هر ردیف |
| `sensor_id` | اجباری | شناسه کانال در Dataset مقصد |
| `value` | اجباری | مقدار اندازه‌گیری |
| `event_time` | اجباری | زمان رخداد منبع |
| `received_at` | اختیاری | زمان دریافت Gateway؛ در صورت وجود مبنای Event metrics است |
| `scenario_id` | اختیاری | شناسه اجرای مستقل/سناریو |

فایل اندازه‌گیری مقصد نباید ستون‌های Ground Truth مانند `label`، `attack_event_id`، `attack_type` یا `original_value` داشته باشد. اگر چنین ستونی وجود داشته باشد، Runner اجرا را رد می‌کند. این جداسازی، جلوگیری از استفاده ناخواسته از Label در Prediction را کنترل می‌کند.

### ۲.۳ حقیقت مبنای مقصد

این فایل جداگانه است:

| ستون | الزام | توضیح |
|---|---|---|
| `record_id` | اجباری | باید دقیقاً با شناسه‌های فایل اندازه‌گیری یک‌به‌یک منطبق باشد |
| `label` | اجباری | برچسب دودویی صفر/یک |
| `attack_event_id` | اجباری | شناسه رخداد؛ برای نمونه‌های عادی خالی است |
| `attack_type` | اختیاری | برچسب تشخیصی رخداد، نه ورودی Detector دودویی |

شناسهٔ تکراری، ردیف مفقود یا ردیف اضافی بین Measurement و Ground Truth پذیرفته نمی‌شود.

## ۳. نگاشت معنایی و واحدها

یک فایل JSON نگاشت صریح لازم است. کلید، شناسهٔ حسگر مقصد و مقدار، شناسهٔ حسگر مرجع مبدأ است:

```json
{
  "target-pressure-channel": "source-pressure-reference",
  "target-temperature-channel": "source-temperature-reference"
}
```

این نگاشت صرفاً نام‌گذاری نیست؛ دو کانال باید از نظر معنا، واحد و پیش‌پردازش قابل مقایسه باشند. تبدیل واحد یا نرمال‌سازی باید پیش از اجرای Runner و فقط با پارامترهای ثابت‌شده در Train/Reference انجام شود. Runner به‌طور خودکار تشخیص نمی‌دهد که مثلاً جریان، فشار یا یک متغیر فرایندی با متغیر دیگری معادل است.

## ۴. اجرای CLI

ابتدا بسته را با Extraهای پایه نصب کنید. فایل‌ها و Mapping باید خارج از مخزن و در مسیر کنترل‌شده قرار داشته باشند.

```bash
iot-integrity cross-domain-evaluate \
  --source-reference data/external/source_healthy.csv \
  --target-measurements data/external/target_measurements.csv \
  --target-ground-truth data/external/target_ground_truth.csv \
  --sensor-mapping-json data/external/sensor_mapping.json \
  --source-dataset-id source-dataset-v1 \
  --target-dataset-id target-dataset-v1 \
  --source-domain source-process-domain \
  --target-domain target-process-domain \
  --source-license CC0-1.0 \
  --target-license CC0-1.0 \
  --source-citation "Full source dataset citation and DOI" \
  --target-citation "Full target dataset citation and DOI" \
  --min-reference-samples 30 \
  --output reports/cross_domain_report.json
```

پارامترهای آشکارساز در CLI قابل تنظیم‌اند، اما نباید بر اساس برچسب‌های Test مقصد تنظیم شوند. آستانه باید پیش از اجرای Test از یک پروتکل مستقل یا Validation مجاز تثبیت شود. خروجی، Hash فایل‌های خام، Hash canonical جدول‌ها، Hash Predictionها، نگاشت حسگر، تعداد نمونه‌های Scored/Unscored، Point metrics، Event metrics و محدودیت‌ها را ثبت می‌کند. در کنار JSON Report، Markdown report با پسوند `.md` و Manifest با پسوند `_manifest.json` ساخته می‌شوند. Manifest اندازه و SHA-256 چهار ورودی و هر دو Report را ذخیره می‌کند؛ خودش را Hash نمی‌کند.

## ۵. روش ارزیابی و کنترل نشت

۱. فقط مقادیر سالم Dataset مبدأ به `OnlineSensorIntegrityMonitor.fit` داده می‌شوند.  
۲. برای هر حسگر مقصد، نگاشت صریح به یک حسگر مرجع مبدأ لازم است.  
۳. ردیف‌های مقصد طبق `received_at` و در نبود آن طبق `event_time` مرتب می‌شوند.  
۴. Prediction و Mask مربوط به نمونه‌های قابل امتیازدهی کامل می‌شوند.  
۵. پس از پایان Prediction، Ground Truth با `record_id` به جدول مقصد متصل می‌شود.  
۶. Point Precision/Recall/F1/FPR و Event Precision/Recall/F1، Detection Delay و خطای مرز رخداد گزارش می‌شوند.  
۷. نمونه‌های Missing/Unscored از مخرج Metricها کنار گذاشته و تعداد آن‌ها جداگانه گزارش می‌شود.

اگر هر یک از نگاشت‌ها واحدهای ناسازگار داشته باشند، پنجره مرجع آلوده باشد یا دو Dataset واقعاً مستقل نباشند، نتیجه نباید Cross-Domain نامیده شود.

## ۶. گزینه‌های دیتاست و وضعیت مجوز

این موارد گزینهٔ بررسی‌اند، نه ورودی اجراشده در مخزن:

| دیتاست | منبع/شناسه | اطلاعات و محدودیت |
|---|---|---|
| Tennessee Eastman Process (2017) | [Harvard Dataverse DOI 10.7910/DVN/6C3JR1](https://doi.org/10.7910/DVN/6C3JR1) | در کاتالوگ‌های داده صنعتی به‌عنوان عمومی/CC0 معرفی شده و حجم تقریبی نسخهٔ منتشرشده حدود ۱٫۳ GB گزارش می‌شود. پیش از استفاده باید متادیتا و مجوز همان نسخه در Dataverse مجدداً بررسی و فایل‌ها Hash شوند. |
| Extended Tennessee Eastman Reference Data | [DTU DOI 10.11583/DTU.13385936.v1](https://doi.org/10.11583/DTU.13385936.v1) | مجوز CC0؛ شامل ۲۸ خطای فرایندی در ۶ حالت بهره‌برداری و ۵۰۰ تکرار برای هر حالت/خطا؛ حجم Download all برابر ۱۳۲٫۹۶ GB است و برای CI یا ذخیره در Git مناسب نیست. |
| SWaT / WADI | [iTrust datasets](https://itrust.sutd.edu.sg/itrust-labs-home/itrust-labs_swat/) | دسترسی پژوهشی از مسیر درخواست و موافقت با شرایط استفاده است؛ تا اخذ داده و بررسی شرایط همان نسخه، مجوز بازتوزیع فرض نمی‌شود. |

برای استفاده از هر دیتاست، نسخه/DOI، صفحهٔ رسمی، متن مجوز، تاریخ دریافت، SHA-256 فایل اصلی، Schema، واحدها، Split و محدودیت‌های استناد باید در Manifest آزمایش ثبت شوند. فایل خام دیتاست خارجی در این مخزن Commit نمی‌شود مگر مجوز و تصمیم مالک صریحاً اجازه دهد.

## ۷. آنچه CI تأیید می‌کند و آنچه تأیید نمی‌کند

تست‌های `tests/test_cross_domain_evaluation.py` موارد زیر را با Fixture مصنوعی کنترل می‌کنند:

- Fit فقط با Reference سالم مبدأ؛
- جداسازی Ground Truth از اندازه‌گیری و پایداری Hash Prediction هنگام تغییر Label مقصد؛
- الزام تفاوت Dataset ID و Domain؛
- الزام نگاشت کامل/معتبر حسگرها؛
- انطباق یک‌به‌یک Record IDها؛
- رد Reference ناکافی و داده دارای Label نشت‌یافته؛
- اجرای CLI از CSVها تا گزارش JSON و Hash فایل‌های ورودی.

**این تست‌ها صحت نرم‌افزاری Runner را نشان می‌دهند، نه عملکرد روی دیتاست خارجی یا دستگاه واقعی.** تا زمانی که حداقل یک دیتاست مستقل با مجوز روشن وارد و ارزیابی شود، ردیف Cross-Domain در ماتریس پذیرش Pending باقی می‌ماند.


## ۷-A. گزارش و Manifest خروجی

برای فرمان `cross-domain-evaluate` با خروجی `reports/cross_domain_report.json`، این سه فایل تولید می‌شوند:

| خروجی | محتوا |
|---|---|
| `cross_domain_report.json` | نتایج کامل، Point/Event metrics، provenance، نگاشت حسگر، SHA-256 ورودی‌ها و Prediction |
| `cross_domain_report.md` | گزارش قابل‌خواندن با دامنه مبدأ/مقصد، Metricها، پوشش هر حسگر، سیاست Ground Truth و محدودیت‌ها |
| `cross_domain_report_manifest.json` | مسیر، byte size و SHA-256 چهار ورودی و هر دو Report |

برای `piade-evaluate` نیز همین قرارداد اعمال می‌شود؛ مثلاً `piade_s1_to_s2.json` در کنار `piade_s1_to_s2.md` و `piade_s1_to_s2_manifest.json` ساخته می‌شود. در Manifest، ورودی خام PIADE، Hashهای داده‌های مشتق‌شده، هویت دستگاه‌ها، label policy و hash خروجی Prediction قابل ردیابی‌اند. Manifest خودش را Hash نمی‌کند.

تست‌های CLI با Fixture مصنوعی، وجود هر سه فایل و تطبیق SHA-256/byte size ورودی‌ها و خروجی‌ها را از روی بایت‌های واقعی بررسی می‌کنند. این تست‌ها ساختار بستهٔ گزارش را می‌پذیرند؛ دادهٔ مصنوعی آن‌ها شاهد عملکرد Cross-Domain واقعی نیست.


## ۸. اجرای مستقیم Cross-Device روی PIADE

PIADE یک Benchmark عملیاتی صنعتی از پنج ماشین بسته‌بندی است. DOI رسمی مجموعه‌داده **[10.5281/zenodo.7071747](https://doi.org/10.5281/zenodo.7071747)** است؛ نسخهٔ منتشرشده شامل فایل raw_data.csv با ۴۲۹٬۳۹۴ ردیف و فایل تجمیع یک‌ساعته است و مجوز ثبت‌شده CC BY 4.0 است. منبع رسمی: [Zenodo record 7071747](https://zenodo.org/records/7071747).

پس از دریافت raw_data.csv از رکورد رسمی و رعایت انتساب CC BY 4.0، هر دو دستگاه را می‌توان بدون ساخت دستی سه CSV و Mapping ارزیابی کرد:

```bash
iot-integrity piade-evaluate \
  --raw-csv data/external/piade/raw_data.csv \
  --source-device-id s_1 \
  --target-device-id s_2 \
  --channels pi po speed \
  --healthy-states production \
  --impairment-states downtime performance_loss \
  --min-reference-samples 30 \
  --min-votes 2 \
  --output reports/piade_s1_to_s2.json
```

این فرمان به‌صورت خودکار Reference سالم مبدأ، Measurement مقصد، Ground Truth عملیاتی، Mapping، Hash داده خام/ورودی‌های مشتق‌شده، تنظیمات Detector، Point/Event metrics و DOI/License را در گزارش ثبت می‌کند. مسیر Label همچنان از Fit و Prediction جدا است. برای ارزیابی معکوس، شناسه‌های مبدأ و مقصد را جابه‌جا کنید. اجرای این فرمان برای هر جفت دستگاه باید جداگانه ثبت شود؛ یک نتیجهٔ Cross-Device به‌معنای اعتبارسنجی عمومی تمام پنج دستگاه نیست.

**محدودیت اجرا در وضعیت فعلی مخزن:** تست CLI فقط با Fixture مصنوعی اجرا شده است. فایل ۴۹٫۳ MB دادهٔ خام در این Commit قرار داده نشده و در این محیط امکان دریافت آن از Zenodo فراهم نشد؛ بنابراین هنوز هیچ Metric تجربی PIADE تولید یا ادعا نمی‌شود. پس از قراردادن فایل رسمی در مسیر محلی، فرمان بالا اجرای واقعی را انجام می‌دهد؛ تا آن زمان ردیف ارزیابی Cross-Device در ماتریس پذیرش باید باز بماند.

</div>

## دریافت و اعتبارسنجی فایل خام رسمی PIADE

رکورد رسمی Zenodo دو فایل منتشرشده دارد: raw_data.csv و sequences_1h_data.csv. مجوز ثبت‌شده CC BY 4.0 است. برای دریافت نسخه رسمی و ساخت Manifest ماشین‌خوان، فرمان زیر را در محیط دارای اینترنت اجرا کنید:

~~~bash
iot-integrity piade-download \
  --output-dir data/external/piade \
  --files raw_data.csv sequences_1h_data.csv
~~~

برای اجرای Cross-Device از فایل خام استفاده می‌شود:

~~~bash
iot-integrity piade-evaluate \
  --raw-csv data/external/piade/raw_data.csv \
  --source-device-id s_1 \
  --target-device-id s_2 \
  --output reports/piade_s1_to_s2.json
~~~

دانلودر پیش از انتقال فایل موقت به نام نهایی، MD5 منتشرشده در رکورد Zenodo را بررسی می‌کند؛ SHA-256 محلی را نیز برای بازتولیدپذیری در piade_download_manifest.json ثبت می‌کند. فایل خام در Git Commit نمی‌شود. مجوز و انتساب CC BY 4.0 باید هنگام انتشار هر مشتق/گزارش حفظ شود. این دیتاست برچسب حمله سایبری ندارد؛ مثبت‌ها صرفاً downtime و performance_loss عملیاتی هستند.

**محدودیت اجرای فعلی:** محیط CI و این نشست دسترسی شبکه‌ای مستقیم به Zenodo نداشتند؛ بنابراین CLI، گزارش Markdown و Manifest با Fixture مصنوعی کنترل می‌شوند، اما دانلود و Cross-Device روی فایل خام رسمی هنوز اجراشده تلقی نمی‌شود. گزارش/Manifest، Hash و provenance را مستند می‌کنند؛ به‌تنهایی صحت علمی داده یا عملکرد واقعی را اثبات نمی‌کنند.
