<div dir="rtl" align="right">

# پروفایل دیتاست‌های عمومی برای تشخیص دستکاری داده حسگر

## ۱. معیار انتخاب

هر مجموعه‌داده باید با این پرسش‌ها ارزیابی شود:

1. آیا داده خام حسگر/فرایند دارد یا فقط جریان شبکه؟
2. آیا زمان نمونه، زمان دریافت و ترتیب پیام در دسترس است؟
3. آیا برچسب مربوط به دستکاری مقدار حسگر است یا فقط رخداد حمله سایبری؟
4. آیا نوع حمله، حسگر متأثر و بازه شروع/پایان مشخص‌اند؟
5. مجوز و شرایط دریافت دقیقاً چیست؟
6. آیا تقسیم‌بندی داده برای جلوگیری از نشت رخداد ممکن است؟

**قاعده کلیدی:** «داده حمله شبکه» معادل «داده جعل مقدار حسگر» نیست.

## ۲. مقایسه سریع

| دیتاست | حوزه و نوع داده | ارزش برای پروژه | محدودیت اصلی |
|---|---|---|---|
| SWaT | فرایند تصفیه آب، مقادیر ۵۱ حسگر/عملگر و داده شبکه در نسخه مرجع | مناسب تحلیل رفتار فرایند و سناریوهای حمله سایبر-فیزیکی | دسترسی با درخواست؛ نسخه‌ها و دوره‌های ثبت متفاوت‌اند |
| WADI / WaDi | شبکه توزیع آب، داده ۱۲۳ حسگر/عملگر و سناریو حمله | مناسب تحلیل چندحسگری و وابستگی‌های فرایندی | شرایط ثبت، نسخه و برچسب‌ها باید کنترل شوند |
| BATADAL | شبیه‌سازی SCADA شبکه توزیع آب با داده ساعتی | مناسب benchmark تشخیص حمله فرایندی و داده برچسب‌دار/نیمه‌برچسب‌دار | بخشی از داده آزمون بدون برچسب است؛ داده شبیه‌سازی‌شده است |
| HAI | تست‌بد صنعتی با Hardware-in-the-Loop و فرایندهای توان/آب | مناسب تحلیل داده چندمتغیره صنعتی | باید نسخه، ساختار Label و مجوز هر انتشار بررسی شود |
| TON_IoT | Telemetry حسگرهای IoT/IIoT + لاگ سیستم‌عامل + شبکه | مناسب پژوهش داده ناهمگن و زمینه امنیت IoT | برچسب حملات سایبری لزوماً برچسب جعل مقدار حسگر نیست |
| Edge-IIoTset | داده حسگر دستگاه‌ها، منابع سیستم، Alert و ترافیک شبکه | مناسب مطالعه تهدیدهای اتصال و ادغام چندمنبعی | تمرکز عمده بر امنیت/نفوذ IoT است، نه الزاماً دستکاری سری زمانی حسگر |
| Tennessee Eastman | فرایند شیمیایی شبیه‌سازی‌شده و Faultهای فرایندی | مناسب تفکیک خرابی/اختلال فرایند از حمله | Fault label معادل Cyberattack label نیست |

## ۳. پروفایل‌های تفصیلی

### ۳.۱ SWaT - Secure Water Treatment

صفحه iTrust نسخه SWaT.A1 مربوط به دسامبر ۲۰۱۵ را با ۱۱ روز عملیات پیوسته، ۷ روز عادی و ۴ روز دارای سناریو حمله معرفی می‌کند؛ مقادیر ۵۱ حسگر و عملگر و داده شبکه در آن ثبت شده و رفتار عادی/غیرعادی برچسب دارد. در همان صفحه، ۴۱ سناریوی حمله برای دوره مذکور ذکر شده است. نسخه‌های بعدی نیز وجود دارند و مشخصاتشان یکسان نیست؛ مثلاً نسخه ۱۰۰ ساعته دسامبر ۲۰۲۳ به‌صورت Clean معرفی شده و حمله‌ای در آن انجام نشده است.

- **مناسب برای:** تحلیل سری زمانی صنعتی، تشخیص ناهنجاری فرایند، ارزیابی وابستگی چندحسگری و مطالعه حملات سایبر-فیزیکی.
- **نیازمند بررسی:** نام دقیق نسخه، فرکانس نمونه‌برداری، واحد هر ستون، نگاشت نام حسگر، Labelها، بازه‌های حمله و مجوز.
- **محدودیت:** نسخه‌های متفاوت را در یک آزمایش بدون مستندسازی نسخه ترکیب نکنید.
- **دریافت:** درخواست از iTrust؛ شرایط و دسترسی را در زمان استفاده بررسی کنید.

مرجع: [iTrust SWaT dataset](https://www.sutd.edu.sg/itrust/itrust-labs/datasets/dataset-characteristics/swat/)

### ۳.۲ WADI / WaDi - Water Distribution

صفحه iTrust نسخه WaDi.A1 را با ۱۶ روز عملیات پیوسته، شامل ۱۴ روز عادی و ۲ روز سناریو حمله معرفی می‌کند. داده تمام ۱۲۳ حسگر و عملگر جمع‌آوری شده و ۱۵ سناریوی حمله برای دوره مذکور گزارش شده‌اند. صفحه نسخه اصلاح‌شده ۲۰۱۹ نیز درباره حذف برخی قرائت‌های مربوط به دوره‌های ناپایدار و اصلاح فایل برچسب حمله توضیح می‌دهد.

- **مناسب برای:** تحلیل چندمتغیره، رابطه سطح/جریان، کشف ناسازگاری و آزمون Event-Level.
- **نیازمند بررسی:** استفاده از نسخه اصلاح‌شده، واحد اندازه‌گیری، نرخ نمونه‌برداری و تطبیق زمان حمله با رکورد.
- **محدودیت:** همه تغییرات داده لزوماً دستکاری مستقیم سنسور نیستند؛ سناریوی فرایندی را مطالعه کنید.
- **دریافت:** درخواست از iTrust و بررسی Terms of Usage.

مرجع: [iTrust WaDi dataset](https://www.sutd.edu.sg/itrust/itrust-labs/datasets/dataset-characteristics/wadi/)

### ۳.۳ BATADAL

BATADAL برای مقایسه الگوریتم‌های کشف حمله در شبکه توزیع آب C-Town تعریف شده است. مجموعه توسعه اول یک سال داده SCADA عادی دارد؛ مجموعه توسعه دوم حدود شش ماه داده شامل چند حمله و برچسب‌گذاری ناقص دارد؛ مجموعه آزمون سه ماه داده حمله‌دار دارد که در صفحه رسمی بدون برچسب معرفی شده است. واحدها و ساختار ستون‌ها باید از مستندات رسمی همراه داده بررسی شوند.

- **مناسب برای:** benchmark تشخیص حمله سایبر-فیزیکی در شبکه توزیع آب و مقایسه الگوریتم‌ها.
- **نیازمند بررسی:** Labelهای جزئی، تعریف بازه‌های آزمون و قواعد Benchmark.
- **محدودیت:** داده شبیه‌سازی‌شده است و برچسب حمله شبکه/فرایند را نباید مستقیماً برچسب هر نوع FDI مصنوعی تلقی کرد.

مراجع:
- [BATADAL Dataset](https://www.batadal.net/data.html)
- [BATADAL Competition](https://www.batadal.net/index.html)

### ۳.۴ HAI - HIL-based Augmented ICS

HAI بر پایه تست‌بد صنعتی همراه با Hardware-in-the-Loop ساخته شده و فرایندهایی مانند تولید برق با توربین بخار و نیروگاه تلمبه‌ذخیره‌ای را شبیه‌سازی می‌کند. این ساختار برای بررسی متغیرهای به‌هم‌وابسته فرایندی و تفکیک اختلال‌های عملیاتی مفید است.

- **مناسب برای:** تحلیل رفتار صنعتی، مدل چندمتغیره و مطالعه تشخیص ناهنجاری.
- **نیازمند بررسی:** نسخه دیتاست، Schema، نحوه Label، زمان رخداد و مجوز فایل.
- **محدودیت:** وجود یک برچسب رخداد در HAI به‌تنهایی برچسب‌گذاری دقیق یکی از شش خانواده پروژه را تضمین نمی‌کند.

مراجع:
- [HAI Dataset Repository](https://github.com/icsdataset/hai)
- [HAI Dataset README](https://github.com/icsdataset/hai/blob/master/README.md)

### ۳.۵ TON_IoT

مجموعه TON_IoT داده‌های ناهمگن شامل Telemetry حسگرهای IoT/IIoT، داده سیستم‌عامل و ترافیک شبکه را در بر می‌گیرد. وب‌سایت پژوهشی UNSW به منابعی مانند داده‌های سنسورهای هواشناسی و Modbus اشاره می‌کند و سناریوهای حمله را در سطوح وب، Gateway و سامانه‌های میزبان شرح می‌دهد.

- **مناسب برای:** تحلیل ناهمگنی، هم‌بستگی رخدادهای شبکه و Telemetry، و ساخت سناریوی چندمنبعی.
- **نیازمند بررسی:** انتخاب زیرمجموعه Telemetry، ستون‌های دارای مقدار حسگر و نوع دقیق Label.
- **محدودیت:** Label نوع حمله سایبری الزاماً نمی‌گوید کدام مقدار سنسور جعل شده یا کدام سنسور متأثر بوده است.

مراجع:
- [UNSW TON_IoT Datasets](https://research.unsw.edu.au/projects/toniot-datasets)
- Moustafa et al., TON_IoT Telemetry Dataset, IEEE Access, 2020, DOI: [10.1109/ACCESS.2020.3022862](https://doi.org/10.1109/ACCESS.2020.3022862)

### ۳.۶ Edge-IIoTset

مقاله Edge-IIoTset این مجموعه را برای ارزیابی امنیت IoT/IIoT و کاربردهای یادگیری متمرکز و فدرال معرفی می‌کند. تست‌بد از انواع حسگرهای دما، رطوبت، فاصله، سطح آب و موارد دیگر استفاده می‌کند و مجموعه‌ای از حمله‌های مربوط به پروتکل‌ها و ارتباطات را پوشش می‌دهد.

- **مناسب برای:** زمینه امنیت IoT، اتصال شبکه، داده چندمنبعی و آزمایش مدل‌های امنیتی.
- **نیازمند بررسی:** انتخاب فایل Telemetry در برابر فایل‌های PCAP/Network.
- **محدودیت:** بسیاری از سناریوها DDoS، شناسایی، MITM، Malware و حملات پروتکلی‌اند؛ نباید آن‌ها را بدون بررسی Label به شش نوع جعل مقدار حسگر نگاشت کرد.
- **مجوز مقاله:** مقاله با CC BY 4.0 منتشر شده؛ مجوز و شرایط خود فایل‌های داده را جداگانه بررسی کنید.

مرجع:
- Ferrag et al., IEEE Access, 2022, DOI: [10.1109/ACCESS.2022.3165809](https://doi.org/10.1109/ACCESS.2022.3165809)
- [Napier Repository Record](https://napier-repository.worktribe.com/output/2969370)

### ۳.۷ Tennessee Eastman Process

این مجموعه/محیط برای مطالعه پایش فرایند و Fault Diagnosis مناسب است و می‌تواند برای آموزش تمایز Fault از Attack مفید باشد. Faultهای فرایندی، مانند تغییرات تجهیزات یا پارامترها، معادل حمله سایبری نیستند. نسخه و منشأ هر فایل باید در Profile ثبت شود.

- **مناسب برای:** یادگیری رفتار چندمتغیره، تشخیص Fault و تحلیل دینامیک فرایند.
- **محدودیت:** برچسب Fault را به‌عنوان حمله Replay، FDI یا سایر حملات امنیتی استفاده نکنید.

نمونه منبع داده: [Additional Tennessee Eastman Process Simulation Data](https://dataverse.harvard.edu/)

## ۴. اولویت پیشنهادی استفاده

| اولویت | مجموعه‌داده | کاربرد |
|---|---|---|
| ۱ | SWaT یا WADI | داده مرجع فرایند چندحسگری همراه با سناریوهای حمله |
| ۲ | BATADAL | Benchmark شبیه‌سازی شبکه آب |
| ۳ | HAI | آزمون تعمیم به فرآیند صنعتی متفاوت |
| ۴ | TON_IoT | ادغام Telemetry و شواهد امنیتی ناهمگن |
| ۵ | Edge-IIoTset | زمینه امنیت IoT و داده‌های چندمنبعی |
| مکمل | Tennessee Eastman | تمایز Fault و تغییر طبیعی از دستکاری سایبری |

این ترتیب، یک پیشنهاد روش‌شناختی برای پروژه است؛ انتخاب نهایی باید بر اساس مجوز، متغیرها، Label، زمان و سؤال پژوهش انجام شود.

## ۵. فرم ثبت Dataset Profile

برای هر فایل دانلودشده یک نسخه از این Metadata ثبت شود:

```json
{
  "dataset_name": "REPLACE",
  "version": "REPLACE",
  "provider": "REPLACE",
  "download_date_utc": "REPLACE",
  "license": "VERIFY_BEFORE_USE",
  "sensor_columns": [],
  "timestamp_columns": [],
  "label_columns": [],
  "attack_taxonomy": [],
  "sampling_frequency": "UNKNOWN_UNTIL_VERIFIED",
  "sha256": "REPLACE",
  "notes": "Do not infer sensor-forgery labels from network-attack labels."
}
```

## ۶. ثبت نسخه Immutable و کنترل یکپارچگی

پروفایل بالا می‌تواند به‌عنوان Metadata ورودی رجیستری Dataset استفاده شود. برای ثبت، یک JSON object بسازید و حداقل این فیلدها را با مقدار واقعی جایگزین کنید:

~~~json
{
  "data_origin": "external",
  "license": "VERIFY_BEFORE_USE",
  "usage_rights_verified": false,
  "provider": "REPLACE",
  "domain": "REPLACE",
  "source_url": null,
  "doi": null,
  "citation": null,
  "download_date_utc": "YYYY-MM-DD",
  "sensor_columns": [],
  "actuator_columns": [],
  "timestamp_columns": [],
  "label_columns": [],
  "attack_types": [],
  "sampling_frequency": "UNKNOWN",
  "relevance_to_sensor_tampering": "UNASSESSED",
  "limitations": []
}
~~~

فیلد `data_origin` باید یکی از `synthetic`، `external`، `field` یا `user_provided` باشد. مقدار License باید صریح باشد؛ اگر مشخص نیست، `unknown` بنویسید. `usage_rights_verified` به‌صورت پیش‌فرض false است و فقط پس از بررسی واقعی مجوز، Terms of Use و شرایط بازتوزیع آن را true کنید. این مقدار صرفاً اظهار ثبت‌کننده است؛ ابزار License یا DOI را اعتبارسنجی حقوقی/آنلاین نمی‌کند.

### ثبت و بررسی از CLI

پس از نصب پکیج، فایل خام و Metadata را ثبت کنید:

~~~bash
iot-integrity-datasets register \
  --registry ./dataset-registry \
  --file ./data/raw_measurements.csv \
  --dataset-id swat-a1 \
  --version 1.0.0 \
  --metadata-json ./data/dataset-profile.json
~~~

سپس فهرست و جزئیات را بخوانید و Hash فایل ذخیره‌شده را بررسی کنید:

~~~bash
iot-integrity-datasets list --registry ./dataset-registry

iot-integrity-datasets show \
  --registry ./dataset-registry \
  --dataset-id swat-a1 \
  --version 1.0.0

iot-integrity-datasets verify \
  --registry ./dataset-registry \
  --dataset-id swat-a1 \
  --version 1.0.0
~~~

### پروفایل ساختاری و کنترل کیفیت CSV

پس از ثبت Artifact و تأیید Hash، گزارش کیفیت ساختاری را بسازید:

~~~bash
iot-integrity-datasets profile \
  --registry ./dataset-registry \
  --dataset-id swat-a1 \
  --version 1.0.0 \
  --output ./quality/swat-a1-1.0.0.json \
  --max-rows 250000 \
  --check-duplicates
~~~

گزینه `--check-duplicates` به `--max-rows` نیاز دارد تا مصرف حافظه محدود بماند. اگر فایل از سقف ردیف بیشتر باشد، گزارش `partial` می‌شود؛ اگر Schema یا Threshold نقض شود، `fail` برمی‌گردد. در هر دو حالت گزارش JSON ذخیره می‌شود تا نتیجهٔ بررسی از بین نرود، اما Exit Code برابر ۲ است. نبود Threshold به معنی `profiled_review_required` است، نه Pass خودکار.

پروفایل ساختاری شامل تعداد ردیف‌های بررسی‌شده، SHA-256 منبع، تطبیق ستون‌ها، مقادیر Missing، ردیف‌های Malformed، Duplicateهای دقیق در صورت فعال بودن، کیفیت مقادیر عددی و Timestamp و نقض Thresholdهای تنظیم‌شده است.

**نحوه تفسیر نرخ‌های خطا:** نرخ خطای عددی و Timestamp در سطح کل Dataset با میانگین تجمیعی محاسبه نمی‌شود؛ بدترین نرخ در میان ستون‌های پیکربندی‌شده، مقدار `max_invalid_numeric_rate` یا `max_invalid_timestamp_rate` است. در بخش `numeric_quality` و `timestamp_quality` برای هر ستون، `values_checked`، `invalid_count` و `invalid_rate` به‌صورت جداگانه ثبت می‌شوند. این کار مانع پنهان‌شدن ستون کاملاً خراب پشت تعداد زیادی ستون سالم می‌شود. Timestamp معتبر اما بدون Timezone در `naive_timestamp_count` جداگانه گزارش می‌شود و به‌صورت خودکار Timestamp نامعتبر محسوب نمی‌شود؛ سیاست timezone باید از سوی مالک Dataset تعیین شود.

سلول خالی همیشه Missing محسوب می‌شود؛ حتی وقتی فهرست سفارشی `missing_tokens` داده شده باشد. CSVیی که فقط Header دارد و هیچ ردیف داده‌ای ندارد، با Threshold صفر نیز FAIL می‌شود. وضعیت `pass` فقط پس از Scan کامل و عبور از Thresholdهای صریح معنی دارد؛ در نبود Threshold، وضعیت `profiled_review_required` است. این بررسی، واحد فیزیکی، معنای حسگر، صحت برچسب، License یا کفایت علمی Dataset را تعیین نمی‌کند.


### دانلود امن Dataset عمومی PIADE

برای Dataset عمومی PIADE یک دانلودر checksum-verified در بسته وجود دارد:

~~~bash
iot-integrity piade-download \
  --output-dir ./data/piade \
  --files raw_data.csv sequences_1h_data.csv \
  --timeout 60
~~~

دانلودر URLهای اولیه و مقصد هر Redirect را به HTTPS روی `zenodo.org` یا زیر‌دامنه‌های آن محدود می‌کند؛ پورت فقط ۴۴۳ پذیرفته می‌شود و URL دارای Userinfo، Fragment یا طرح غیر HTTPS رد می‌شود. سقف Redirect برابر پنج است. بایت‌ها ابتدا در فایل موقت نوشته می‌شوند و فقط پس از تطبیق MD5 رسمی هر فایل به مسیر نهایی منتقل می‌شوند؛ SHA-256 محلی نیز در Manifest ثبت می‌شود. سقف اندازهٔ هر فایل در کد ۱۲۸ MiB است.

این تست‌ها در CI با Fake Response و Redirectهای ساختگی اجرا می‌شوند و رفتار Downloader را مستقل از شبکه کنترل می‌کنند. **به‌روزرسانی شواهد تا ۲۶ دسامبر ۲۰۲۶:** فایل خام رسمی PIADE نیز در Workflow پژوهشی جداگانه دانلود شده، MD5 رسمی Zenodo آن تأیید و SHA-256 محلی ثبت شده است؛ اجرای Cross-Device روی پنج ماشین و ۲۰ انتقال جهت‌دار در run #51817697066 / artifact 17863907316 ثبت شده و بازاجرای سرشاخهٔ جاری #52014422362 در زمان تهیه این متن هنوز در حال انجام است. رکورد Zenodo در بخش Rights مجوز CC BY 4.0 را فهرست می‌کند؛ پیش از بازتوزیع باید انطباق مجوز با فایل‌های مورد استفاده و هر محدودیت ثالث/فایل‌محور بررسی شود. برچسب‌های PIADE وضعیت‌های عملیاتی فرایند/افت تولید هستند و Ground Truth حمله سایبری یا جعل حسگر نیستند.


### اتصال گزارش کیفیت به Dataset Card

برای ضمیمه کردن گزارش به کارت همان Artifact:

~~~bash
iot-integrity-datasets card \
  --registry ./dataset-registry \
  --dataset-id swat-a1 \
  --version 1.0.0 \
  --quality-report ./quality/swat-a1-1.0.0.json \
  --output ./dataset-cards/swat-a1-1.0.0.md
~~~

CLI قبل از تولید کارت بررسی می‌کند که `dataset_id`، `version`، `registry_sha256` و `source_sha256` گزارش با رکورد و فایل رجیستری یکسان باشند. Status، تعداد ردیف‌ها، شاخص‌های ساختاری، Thresholdها، نقض‌ها و SHA-256 فایل JSON گزارش در بخش **Automated structural quality profile** درج می‌شوند. در نتیجه، گزارش کیفیت مربوط به نسخه یا فایل دیگری نمی‌تواند به این کارت متصل شود.

Hash گزارش که در کارت نوشته می‌شود، بایت‌های دقیق JSON ضمیمه‌شده را مشخص می‌کند؛ امضای دیجیتال یا اثبات منشأ مستقل گزارش نیست. گزارش را در مسیر کنترل‌شده نگهداری کنید و در صورت نیاز برای زنجیرهٔ ممیزی سازمانی آن را با کلید مورد اعتماد امضا کنید.

فرمان `card` پیش از تولید، صحت Hash فایل Dataset را دوباره بررسی می‌کند. کارت همچنان Draft است و موارد ناقص یا نیازمند بازبینی انسانی را نشان می‌دهد. خروجی موجود بازنویسی نمی‌شود؛ برای تولید مجدد، نام فایل جدید انتخاب کنید. Hash خروجی Markdown نیز به‌صورت JSON گزارش می‌شود.

این خروجی یک **Draft** است، نه Data Card تأییدشده. رجیستری داده خام را از نظر Schema/واحد/Label تحلیل نمی‌کند و صحت License، DOI، Source URL یا حقوق بازتوزیع را تأیید نمی‌کند. مقدار `usage_rights_verified` همچنان اظهار ثبت‌کننده است؛ بررسی انسانی جداگانه لازم است.


رجیستری فایل را در مسیر content-addressed بر اساس SHA-256 ذخیره و رکورد Metadata را در `registry.json` نگهداری می‌کند. ثبت دوبارهٔ همان شناسه/نسخه با همان bytes و Metadata idempotent است؛ تغییر bytes یا Metadata همان نسخه با خطا رد می‌شود. برای فایل یا Metadata جدید، نسخهٔ جدید تعریف کنید. فرمان Verify در صورت تغییر یا خرابی فایل کد خروج ۲ می‌دهد.

رجیستری از FileLock بین‌پردازه‌ای روی همان فایل‌سیستم استفاده می‌کند؛ این یک سرویس Registry توزیع‌شده برای چند Host نیست. پوشهٔ Registry باید دسترسی نوشتن محدود، Backup و سیاست نگهداری مستقل داشته باشد. دادهٔ خام با ثبت رجیستری رمزنگاری یا Off-site نمی‌شود. فایل مبنا همچنان باید در محیط مجاز نگهداری شود و رکورد SHA-256 به‌تنهایی اثبات منشأ یا مجوز نیست.

</div>

## ۷. Manifest یکپارچگی برای دیتاست مصنوعی تولیدشده

تابع `write_dataset()` در `src/iot_sensor_integrity/simulation/dataset_builder.py` بعد از نوشتن CSV و Metadata، فایل سومی با پسوند `.manifest.json` ایجاد می‌کند. قرارداد قبلی تابع حفظ شده است: همچنان فقط دو مقدار `(csv_path, metadata_path)` برمی‌گرداند و مسیر Manifest از نام CSV قابل محاسبه است.

برای نمونه:

~~~python
from pathlib import Path
from iot_sensor_integrity.simulation import write_dataset

csv_path, metadata_path = write_dataset(
    Path("data/generated"),
    samples_per_sensor=1000,
    seed=73,
    level=2,
)
manifest_path = csv_path.with_suffix(".manifest.json")
print(csv_path, metadata_path, manifest_path)
~~~

Manifest شامل این موارد است:

- `schema_version` و نوع Manifest: `iot-sensor-integrity-synthetic-dataset`.
- شناسه دیتاست و `data_origin` صریح؛ داده تولیدشده همچنان Synthetic است و نباید داده Plant واقعی معرفی شود.
- پارامترهای بازتولید شامل تعداد نمونه، Seed، Level، نسخه Generator و استاندارد Timestamp.
- برای هر دو فایل CSV و Metadata: نام فایل، اندازه دقیق به بایت و SHA-256 محاسبه‌شده با خواندن Streaming.
- `manifest_self_hash: null`؛ فایل Manifest عمداً خودش را Hash نمی‌کند تا چرخه خودارجاعی ایجاد نشود.

### کنترل مستقل Hash و اندازه فایل

~~~python
import hashlib
import json
from pathlib import Path

csv_path = Path("data/generated/iot_sensor_integrity_L2_seed73.csv")
metadata_path = csv_path.with_suffix(".metadata.json")
manifest_path = csv_path.with_suffix(".manifest.json")
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

expected = {
    "dataset_csv": csv_path,
    "metadata_json": metadata_path,
}
for name, path in expected.items():
    record = manifest["artifacts"][name]
    assert record["size_bytes"] == path.stat().st_size
    assert record["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()

print("Synthetic dataset and metadata hashes are valid.")
~~~

تست `tests/test_dataset_writer_manifest.py` موارد زیر را بررسی می‌کند: وجود سه خروجی، تطبیق Dataset ID و تنظیمات با Metadata، صحت اندازه و SHA-256 هر دو فایل، خوانایی CSV و تکرارپذیری Hashها با Seed/Level یکسان. تکرارپذیری فقط در محیط و نسخه وابستگی‌های آزموده‌شده معنا دارد؛ Manifest جایگزین کنترل نسخه Python، وابستگی‌ها، مجوز یا اعتبار علمی داده نیست.

