<div align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/illustrated_iot_cover_16x9.png" alt="نمای مفهومی سامانه پایش یکپارچگی داده حسگرهای اینترنت اشیا" width="100%" />
  <h1>سامانه پایش یکپارچگی و کشف دستکاری داده‌های حسگرهای IoT</h1>
  <p><strong>IoT Sensor Integrity & Tampering Detection Platform</strong></p>
  <p>از دریافت اندازه‌گیری تا تشخیص ناهنجاری، تحلیل رخداد و تولید شواهد قابل بازبینی</p>

  <a href="QUICKSTART_FA.md">شروع سریع</a> ·
  <a href="docs/curriculum_fa.md">دوره آموزشی ۱۹ ماژولی</a> ·
  <a href="docs/REFERENCE_PROJECT_GUIDE_FA.md">پروژه مرجع</a> ·
  <a href="docs/releases/v1.6/FINAL_RELEASE_STATUS_FA.md">بسته انتشار ۱٫۶</a>

  <p>
    <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+" />
    <img src="https://img.shields.io/badge/License-GPL--3.0-blue.svg" alt="GPL 3.0" />
    <img src="https://img.shields.io/badge/Course-19%20Modules-0E8A7A" alt="19 modules" />
    <img src="https://img.shields.io/badge/Attack%20Scenarios-6-D97706" alt="6 attack scenarios" />
    <br />
    <a href="https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/workflows/ci.yml">
      <img src="https://img.shields.io/github/actions/workflow/status/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/ci.yml?branch=main&label=Python%20CI" alt="Python CI" />
    </a>
    <a href="https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/workflows/platform-acceptance.yml">
      <img src="https://img.shields.io/github/actions/workflow/status/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/platform-acceptance.yml?branch=main&label=Windows%20%2F%20Linux" alt="Windows and Linux acceptance" />
    </a>
  </p>
</div>

<div dir="rtl" align="right">

## معرفی پروژه

این پروژه یک بستر نرم‌افزاری و آموزشی برای **بررسی اعتمادپذیری داده‌های حسگر، شناسایی الگوهای دستکاری و ارزیابی رخدادهای مشکوک** است. تمرکز آن بر داده‌ای است که از حسگرهای متصل به سامانه‌های IoT تولید و منتقل می‌شود؛ یعنی فقط سالم‌بودن کانال ارتباطی کافی نیست و خودِ اندازه‌گیری نیز باید از نظر زمانی، آماری و زمینهٔ فرایند بررسی شود.

سامانه این پرسش‌ها را در کنار هم بررسی می‌کند:

1. **هویت منبع:** پیام از دستگاه یا کلید مورد انتظار دریافت شده است؟
2. **تمامیت و تازگی:** پیام در مسیر تغییر نکرده و یک پیام قدیمی دوباره ارسال نشده است؟
3. **اعتبار اندازه‌گیری:** مقدار ثبت‌شده با رفتار زمانی، محدودهٔ قابل‌قبول و روابط حسگرهای مرتبط سازگار است؟

نکتهٔ کلیدی طراحی این است که **پیام دارای HMAC معتبر الزاماً یک اندازه‌گیری فیزیکی صحیح نیست**. ممکن است دستگاه یا Firmware آلوده باشد و مقدار نادرست را با کلید معتبر ارسال کند؛ بنابراین کنترل هویت پیام باید در کنار تحلیل رفتار و سازگاری داده قرار گیرد.

## معماری سامانه

### خط لولهٔ پردازش داده

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/reference_pipeline.png" alt="خط لوله پردازش داده از دریافت تا گزارش قابل ممیزی" width="100%" />
</p>

پردازش مرجع از هفت مرحله تشکیل می‌شود:

| مرحله | مسئولیت |
|---|---|
| ۱. دریافت داده | ورود اندازه‌گیری خام از شبیه‌ساز، فایل یا مسیر دریافت داده |
| ۲. کنترل اعتماد | بررسی هویت دستگاه، HMAC، تازگی پیام و ترتیب توالی |
| ۳. اعتبارسنجی | کنترل Schema، نوع مقدار، واحد و زمان |
| ۴. ویژگی‌سازی | استخراج ویژگی‌های زمانی، آماری و زمینه‌ای چندحسگری |
| ۵. تشخیص | اجرای روش‌های آماری و مدل‌های یادگیری متناسب با آزمایش |
| ۶. هم‌بستگی رخداد | تجمیع هشدارها و تحلیل نوع رخداد، حسگر متأثر و بازه زمانی |
| ۷. شواهد و گزارش | ذخیره نتیجه، ثبت منشأ داده و تولید گزارش قابل بازبینی |

### لایه‌های اعتماد داده

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/trust_architecture_layers.png" alt="چهار لایه اعتماد از هویت دستگاه تا اعتبار فیزیکی اندازه‌گیری" width="100%" />
</p>

این چهار لایه مستقل‌اند: احراز هویت دستگاه، تمامیت پیام، کنترل تازگی و ترتیب، و بررسی معقول‌بودن فیزیکی/رفتاری اندازه‌گیری. موفقیت هر لایه جایگزین کنترل لایه‌های بعدی نیست.

### مسیر برخط و اجزای اختیاری

علاوه بر مسیر آزمایشگاهی آفلاین، اجزای زیر برای دریافت و پردازش برخط در مخزن پیاده‌سازی شده‌اند. فعال‌سازی آن‌ها به نصب وابستگی‌ها و پیکربندی سرویس مربوط نیاز دارد.

```mermaid
flowchart TD
    A["دستگاه یا MQTT Bridge"] --> B["API دریافت و اعتبارسنجی"]
    B --> C{"HMAC / Nonce / Schema"}
    C -->|نامعتبر| D["ثبت علت رد و Audit"]
    C -->|معتبر| E["ثبت Measurement + Outbox در یک تراکنش"]
    E --> F["Outbox Dispatcher"]
    F --> G["Redis Streams"]
    G --> H["Consumer و Online Detection"]
    H --> I["تحلیل رخداد و پایش مدل"]
    I --> J["SQLite / PostgreSQL"]
    J --> K["گزارش، داشبورد و Prometheus"]
```

این نمودار معماری نرم‌افزار را نشان می‌دهد؛ اتصال به Broker، Redis، پایگاه داده و سرویس‌های هویتی باید در محیط مقصد پیکربندی شود. داشبورد Streamlit فعلی برای بررسی فایل‌ها و تاریخچه‌های ذخیره‌شده طراحی شده و به‌خودی‌خود پنل کنترل زندهٔ تجهیزات صنعتی نیست.

## حسگرها و سناریوهای دستکاری

شبیه‌ساز پایه پنج خانواده اندازه‌گیری را تولید می‌کند:

| حسگر | نمونه کمیت |
|---|---|
| دما | Temperature |
| فشار | Pressure |
| رطوبت نسبی | Relative Humidity |
| نرخ جریان | Flow Rate |
| سطح مایع | Liquid Level |

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/six_attack_patterns.png" alt="نمای مقایسه‌ای شش الگوی دستکاری داده حسگر" width="100%" />
</p>

شش خانوادهٔ حمله و اختلال قابل شبیه‌سازی عبارت‌اند از:

| سناریو | شرح |
|---|---|
| **False Data Injection** | افزودن مقدار جعلی، بایاس یا تغییر مقیاس اندازه‌گیری |
| **Replay Attack** | ارسال دوبارهٔ نمونه‌های معتبر قدیمی |
| **Sensor Freezing / Stuck-at** | تکرار غیرعادی یک مقدار ثابت |
| **Gradual Drift** | انحراف آهسته و انباشته از رفتار مرجع |
| **Spike Injection** | جهش کوتاه‌مدت یا غیرعادی در مقدار |
| **Cross-Sensor Inconsistency** | ناسازگاری یک حسگر با حسگرهای مرتبط |

تمام سناریوهای پیش‌فرض، مصنوعی و آفلاین‌اند. نمودارهای حمله برای آموزش و تحلیل روش‌ها تولید شده‌اند و اندازه‌گیری میدانی یا شاهد وقوع حمله در یک کارخانه محسوب نمی‌شوند.

## موتورهای تشخیص و تحلیل

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/model_family_map.png" alt="خانواده روش‌های آماری، یادگیری ماشین، یادگیری عمیق و تصمیم ترکیبی" width="100%" />
</p>

روش‌ها بر اساس نوع مسئله و سطح پیچیدگی انتخاب می‌شوند؛ وجود یک خانواده الگوریتم به معنی اجرای هم‌زمان تمام مدل‌ها در هر آزمایش نیست.

- **روش‌های آماری:** Robust Z-score، EWMA، CUSUM، IQR و تشخیص Stuck-at.
- **یادگیری ماشین کلاسیک:** مسیرهای اختیاری Scikit-learn از جمله Isolation Forest و Random Forest برای تشخیص ناهنجاری و طبقه‌بندی.
- **یادگیری عمیق:** پیاده‌سازی‌های اختیاری MLP، CNN1D، LSTM، GRU و Autoencoder با PyTorch.
- **روش‌های ترکیبی و زمینه‌ای:** قواعد، ترکیب رأی مدل‌ها، ویژگی‌های چندحسگری و باقیمانده‌های مبتنی بر قیود فیزیکی.

### ارزیابی در سطح نمونه و رخداد

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/evaluation_metric_map.png" alt="نقشه معیارهای ارزیابی در سه سطح نمونه، رخداد و عملیات" width="100%" />
</p>

ارزیابی صرفاً به Accuracy محدود نیست:

- **Point-Level:** Precision، Recall، F1، FPR و PR-AUC برای نمونه‌ها.
- **Event-Level:** تطبیق رخدادهای پیش‌بینی‌شده با رخدادهای مرجع، Event Precision/Recall/F1، رخدادهای ازدست‌رفته و Detection Delay.
- **Operational:** نرخ هشدار کاذب به ازای sensor-hour، زمان پردازش و شاخص‌های اجرایی.

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/evaluation_split_design.png" alt="نمونه طراحی جداسازی داده برای ارزیابی زمانی، دستگاهی و رخدادی" width="100%" />
</p>

برای جلوگیری از Data Leakage، واحد جداسازی باید با ادعای تعمیم سازگار باشد؛ پنجره‌های یک رخداد یا داده‌های وابسته نباید به‌صورت تصادفی میان آموزش و آزمون پخش شوند. مقادیر Ground Truth نیز فقط برای آموزش/ارزیابی مجازند و نباید به‌عنوان ویژگی ورودی Detector استفاده شوند.

## داده، ذخیره‌سازی و قابلیت ردیابی

خروجی آزمایش‌ها به داده و تنظیمات اجرا متصل می‌شود:

- تولید CSV همراه با Metadata شامل Seed، سناریو، سطح دشواری و نسخه مولد.
- ثبت Manifest و SHA-256 برای بررسی تمامیت فایل‌ها و Artifactها.
- جداسازی داده خام، داده مشتق‌شده، Prediction و Ground Truth.
- ذخیره‌سازی محلی با SQLite و مسیر چندکاربره با PostgreSQL؛ TimescaleDB نیز به‌صورت اختیاری پشتیبانی می‌شود.
- ثبت Measurement، Audit و Outbox در مسیر API در یک تراکنش پایگاه داده.
- پایش Model/Trust، نگهداری تاریخچهٔ Calibration و خروجی‌های Prometheus.

## اجزای نرم‌افزاری

| بخش | فناوری‌ها و اجزای اصلی |
|---|---|
| زبان و پردازش داده | Python، NumPy، Pandas |
| تشخیص و مدل‌سازی | الگوریتم‌های آماری، Scikit-learn، PyTorch اختیاری |
| دریافت و امنیت | FastAPI اختیاری، HMAC-SHA256، Nonce/Replay Guard، OIDC/JWT |
| پیام‌رسانی | MQTT 5 Bridge، Redis Streams و Outbox |
| ذخیره‌سازی | SQLite، PostgreSQL و TimescaleDB اختیاری |
| پایش و نمایش | Streamlit، Prometheus و الگوهای Alertmanager |

## شروع سریع

### پیش‌نیازها

- Python نسخهٔ 3.11 یا جدیدتر
- Git
- سیستم‌عامل Windows، Linux یا macOS

### دریافت و نصب

**Windows PowerShell**

```powershell
git clone https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit.git
cd IoT-sensor-integrity-mentor-kit

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -e ".[dev]"
```

**Linux / macOS**

```bash
git clone https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit.git
cd IoT-sensor-integrity-mentor-kit

python3.11 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -e ".[dev]"
```

### تولید اولین دیتاست

```bash
iot-integrity dataset --samples-per-sensor 1000 --seed 42 --level 1
```

تولید یک سناریوی حملهٔ مشخص:

```bash
iot-integrity generate --samples 1000 --seed 42 \
  --attack false_data_injection \
  --sensor-id temperature-01 \
  --start 300 --duration 60 --intensity 5
```

مشاهدهٔ فرمان‌ها و گزینه‌های قابل استفاده:

```bash
iot-integrity --help
```

راهنمای کامل نصب، تولید داده، ذخیره‌سازی و اجرای پروژه مرجع در [راهنمای شروع سریع](QUICKSTART_FA.md) و [راهنمای نصب و راه‌اندازی](INSTALLATION_AND_SETUP_FA.md) قرار دارد.

### فعال‌سازی قابلیت‌های اختیاری

| قابلیت | نصب |
|---|---|
| مدل‌های ML | `pip install -e ".[dev,ml]"` |
| مدل‌های Deep Learning | `pip install -e ".[dev,deep-learning]"` |
| API و احراز هویت کاربر | `pip install -e ".[dev,api,auth-user]"` |
| Redis و پردازش توزیع‌شده | `pip install -e ".[dev,auth-distributed]"` |
| PostgreSQL | `pip install -e ".[dev,database]"` |
| پل MQTT | `pip install -e ".[dev,mqtt]"` |
| داشبورد | `pip install -e ".[dev,dashboard]"` |

برای اجرای داشبورد آفلاین:

```bash
streamlit run dashboard/app.py
```

## بسته آموزشی و منابع دانشجویی

این مخزن علاوه بر کد، یک مسیر آموزشی فارسی از مبانی تا پروژه نهایی فراهم می‌کند.

<p align="center">
  <img src="docs/releases/v1.6/files/qa_previews/module_overview_contact.png" alt="پیش‌نمایش مجموعه آموزشی ۱۹ ماژولی" width="92%" />
</p>

محتوای آموزشی نسخهٔ ۱٫۶ شامل ۱۹ جزوه و ارائهٔ ماژولی، شش راهنمای حمله، کتاب جامع، راهنمای منتور، متن تدریس، دفترچه آزمایشگاه، راهنمای کدنویسی، مهندسی داده، پایگاه داده، ارزیابی و رفع اشکال است.

### دریافت بسته‌ها

| بسته | محتوا |
|---|---|
| [بسته جامع نسخه ۱٫۶](docs/releases/v1.6/files/IoT_Sensor_Integrity_Deliverables_FA_v1.6.zip) | همهٔ اسناد، کدها، نمودارها و اقلام انتشار |
| [بسته مدرس و منتور](docs/releases/v1.6/files/01_MENTOR_PACKAGE_FA_v1.6.zip) | یادداشت مدرس، پاسخ‌نامه و اسناد داوری |
| [بسته دانشجویان و شرکت‌کنندگان](docs/releases/v1.6/files/02_PARTICIPANT_PACKAGE_FA_v1.6.zip) | جزوه‌ها، اسلایدها و تمرین‌ها بدون پاسخ‌نامه داخلی منتور |

### منابع منتخب

- [برنامه آموزشی ۱۹ ماژولی](docs/curriculum_fa.md)
- [کتاب جامع آموزشی PDF](docs/releases/v1.6/files/IoT_Sensor_Integrity_Complete_Course_Book_FA_v1.6.pdf)
- [راهنمای عملی آزمایشگاه PDF](docs/releases/v1.6/files/IoT_Sensor_Integrity_Practical_Lab_Manual_FA_v1.6.pdf)
- [راهنمای کدنویسی Python PDF](docs/releases/v1.6/files/IoT_Sensor_Integrity_Python_Code_Guide_FA_v1.6.pdf)
- [راهنمای مهندسی دیتاست PDF](docs/releases/v1.6/files/IoT_Sensor_Integrity_Dataset_Engineering_Guide_FA_v1.6.pdf)
- [راهنمای ارزیابی آزمایش‌ها PDF](docs/releases/v1.6/files/IoT_Sensor_Integrity_Experimental_Evaluation_Guide_FA_v1.6.pdf)
- [بانک پرسش‌های منتور با پاسخ تشریحی](docs/MENTOR_QUESTION_BANK_FA.md)
- [چک‌لیست تحویل و ارزیابی تیم‌ها](docs/mentor_delivery_checklist_fa.md)

## ساختار اصلی مخزن

```text
src/iot_sensor_integrity/
├── attacks/       # سناریوهای دستکاری
├── simulation/    # تولید داده حسگر
├── features/      # ویژگی‌های زمانی و زمینه‌ای
├── detection/     # روش‌ها و مدل‌های تشخیص
├── evaluation/    # معیارهای Point/Event و Split
├── ingestion/     # API، MQTT و پردازش جریانی
├── security/      # HMAC، Nonce و احراز هویت
├── database/      # SQLite، PostgreSQL و Migration
├── registry/      # رجیستری Dataset و Artifact
├── monitoring/    # Model/Trust Monitoring
└── api/           # رابط‌های سرویس

dashboard/          # داشبورد آموزشی Streamlit
docs/               # مستندات فنی، آموزشی و معماری
tests/              # آزمون‌های واحد و یکپارچه
examples/           # پروژه‌های کوچک آموزشی
prometheus/         # الگوهای پایش
alertmanager/       # الگوی مسیریابی هشدار
deploy/systemd/     # نمونه زمان‌بندی آرشیو Trust
```

## محدوده و ملاحظات علمی

- داده‌های پیش‌فرض پروژه مصنوعی و آموزشی‌اند؛ نتایج آن‌ها معادل عملکرد روی تجهیزات یا داده صنعتی واقعی نیست.
- داشبورد فعلی آفلاین است و به‌صورت پیش‌فرض به حسگر یا PLC واقعی فرمان نمی‌دهد.
- احراز هویت پیام، کنترل تازگی و تحلیل فیزیکی داده سه کنترل متفاوت‌اند؛ هیچ‌کدام به‌تنهایی تضمین‌کنندهٔ صحت کامل سامانه نیستند.
- استفاده عملیاتی از API، Broker، Redis، PostgreSQL، مدیریت کلید، TLS/mTLS، پایش و بازیابی به پیکربندی و آزمون محیط مقصد نیاز دارد.
- برای ارزیابی معتبر، مجوز Dataset، استقلال Ground Truth، Split بدون Leakage و محدودیت‌های هر مدل باید گزارش شوند.

## مجوز و مشخصات

- **تهیه‌کننده:** حمید یارعلی
- **زبان بسته آموزشی:** فارسی
- **نسخه بسته آموزشی:** ۱٫۶
- **مجوز نرم‌افزار:** [GNU GPL v3](LICENSE)
- **ارجاع نرم‌افزار:** [CITATION.cff](CITATION.cff)

</div>
