<div align="center">

<img src="docs/releases/v1.6/files/source_assets/visuals/illustrated_iot_cover_16x9.svg" alt="IoT Sensor Integrity and Trust Analytics" width="100%">

# IoT Sensor Integrity & Trust Analytics

### سامانه یکپارچگی، کشف دستکاری و تحلیل اعتماد داده حسگرهای اینترنت اشیا

**A research, software and hands-on learning platform for trustworthy IoT telemetry.**

<p>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/License-GPL--3.0-blue" alt="GPL-3.0-only">
  <a href="https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/workflows/ci.yml">
    <img src="https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/workflows/ci.yml/badge.svg?branch=main" alt="Python CI">
  </a>
  <a href="https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/workflows/secret-scan.yml">
    <img src="https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/workflows/secret-scan.yml/badge.svg?branch=main" alt="Secret scanning">
  </a>
</p>

<p>
  <a href="#quick-start">شروع سریع</a> ·
  <a href="#architecture-overview">معماری سامانه</a> ·
  <a href="#core-capabilities">قابلیت‌های اصلی</a> ·
  <a href="#student-resources">بسته آموزشی</a> ·
  <a href="#technical-docs">مستندات</a>
</p>
</div>

---

## مرجع اصلی پروژه

برای شرح یکپارچهٔ معماری، جریان احراز هویت، مدیریت Credentialها، نتایج پژوهشی، منشأ آزمایش‌ها و وضعیت تکمیل، به [فایل اصلی پروژه — MAIN.md](MAIN.md) مراجعه کنید.

## معرفی پروژه

این پروژه یک پلتفرم نرم‌افزاری و آموزشی برای **بررسی اعتمادپذیری داده‌های حسگر، شناسایی دستکاری و تحلیل رخدادهای مشکوک در سامانه‌های IoT** است.

در سامانه‌های صنعتی، رمزنگاری ارتباط به‌تنهایی تضمین نمی‌کند که مقدار اندازه‌گیری‌شده از نظر فیزیکی درست باشد. ممکن است پیام در مسیر انتقال دست‌کاری نشده باشد، اما خود حسگر، Firmware یا منبع تولید داده مقدار نادرستی تولید کند. این پروژه سه موضوع را از هم جدا می‌کند:

- **اصالت پیام (Authenticity):** داده از منبع دارای اعتبار دریافت شده است؟
- **یکپارچگی پیام (Integrity):** محتوای پیام در مسیر انتقال تغییر کرده است؟
- **اعتبار اندازه‌گیری (Measurement Trust):** مقدار حسگر با رفتار زمانی، محدوده‌های معتبر و روابط فیزیکی/چندحسگری سازگار است؟

سامانه از تولید داده و شبیه‌سازی حمله تا دریافت امن، اعتبارسنجی، استخراج ویژگی، تشخیص، ارزیابی، ذخیره‌سازی و نمایش نتایج را پوشش می‌دهد. در کنار کد، یک بسته آموزشی فارسی شامل ۱۹ ماژول، آزمایشگاه، تمرین، پاسخ‌نامه و راهنمای منتور نیز ارائه شده است.

<a id="architecture-overview"></a>

## معماری سامانه

نمای کلی معماری، اجزای اصلی و ارتباط میان آن‌ها را نشان می‌دهد:

<p align="center">
  <img src="docs/diagrams/system_architecture_overview.svg" alt="System architecture overview" width="100%">
</p>

### لایه‌های اعتماد و پردازش

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/trust_architecture_layers.svg" alt="Trust architecture layers" width="88%">
</p>

### جریان پردازش مرجع

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/reference_pipeline.svg" alt="Reference processing pipeline" width="100%">
</p>

جریان اصلی سامانه به این ترتیب است:

1. دریافت داده از شبیه‌ساز، فایل CSV یا مسیرهای ارتباطی تعریف‌شده.
2. بررسی ساختار، زمان، هویت دستگاه و تازگی پیام.
3. ثبت داده خام و حفظ شواهد ورودی.
4. آماده‌سازی داده و استخراج ویژگی‌های زمانی و چندحسگری.
5. اجرای آشکارساز آماری یا مدل یادگیری ماشین/عمیق.
6. تبدیل هشدارهای نقطه‌ای به رخداد و تحلیل حسگرهای متأثر.
7. ذخیره نتایج، محاسبه معیارها و ارائه گزارش یا نمودار.

<a id="core-capabilities"></a>

## قابلیت‌های اصلی

| حوزه | قابلیت‌ها |
|---|---|
| شبیه‌سازی و داده | تولید داده پنج حسگر دما، فشار، رطوبت نسبی، نرخ جریان و سطح مایع؛ Seed ثابت، Metadata و Manifest مبتنی بر SHA-256 |
| حملات حسگر | شش خانواده دستکاری شامل FDI، Replay، Freezing، Drift، Spike و ناسازگاری بین حسگرها |
| پردازش داده | اعتبارسنجی Schema، کنترل زمان، ویژگی‌های زمانی و مهندسی داده |
| تشخیص آماری | Robust Z-score، IQR، EWMA، CUSUM، Rate of Change و Stuck-at |
| یادگیری ماشین | Isolation Forest، Random Forest و طبقه‌بندی نوع حمله |
| یادگیری عمیق | MLP، CNN1D، LSTM، GRU و Sequence Autoencoder |
| تحلیل رخداد | Event Matching، ادغام هشدارها، Detection Delay و معیارهای Point/Event-Level |
| اعتماد حسگر | Trust Score، Calibration، پایش Drift و سیاست‌های نسخه‌دار |
| توضیح‌پذیری و عدم‌قطعیت | Feature Importance، روش‌های Shapley و Conformal Prediction |
| ذخیره‌سازی و پایش | SQLite، PostgreSQL، TimescaleDB اختیاری، Redis Streams و Prometheus |
| رابط و عملیات | Python CLI، FastAPI، داشبورد Streamlit و پل MQTT 5 |

قابلیت‌های یادگیری ماشین، یادگیری عمیق، API، پایگاه داده، داشبورد و MQTT از طریق Extraهای اختیاری نصب می‌شوند؛ نصب نسخه پایه به همه این وابستگی‌ها نیاز ندارد.

### خانواده‌های روش‌های تشخیص

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/model_family_map.svg" alt="Detection model families" width="100%">
</p>

این نمودار دسته‌بندی روش‌ها را نشان می‌دهد؛ انتخاب مدل اجرایی به مسیر آزمایش، داده، وابستگی نصب‌شده و معیار ارزیابی بستگی دارد. پیچیدگی بیشتر لزوماً به معنی عملکرد بهتر نیست.

## شش خانواده حمله

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/six_attack_patterns.svg" alt="Six sensor manipulation patterns" width="100%">
</p>

| نوع حمله | توضیح |
|---|---|
| False Data Injection | تزریق مقدار جعلی، بایاس یا مقدار مقیاس‌شده |
| Replay Attack | بازفرستادن پیام یا اندازه‌گیری معتبر قدیمی |
| Sensor Freezing / Stuck-at | ثابت‌ماندن غیرمنتظره مقدار خروجی حسگر |
| Gradual Drift | انحراف تدریجی از رفتار مرجع |
| Spike Injection | جهش کوتاه یا شدید در مقدار اندازه‌گیری |
| Cross-Sensor Inconsistency | ناسازگاری میان حسگرهایی که رابطه معتبر دارند |

راهنمای مستقل هر حمله:

- [False Data Injection](docs/attacks/10A_false_data_injection_fa.md)
- [Replay Attack](docs/attacks/10B_replay_attack_fa.md)
- [Sensor Freezing](docs/attacks/10C_sensor_freezing_fa.md)
- [Gradual Drift](docs/attacks/10D_gradual_drift_fa.md)
- [Spike Injection](docs/attacks/10E_spike_injection_fa.md)
- [Cross-Sensor Inconsistency](docs/attacks/10F_cross_sensor_inconsistency_fa.md)

## طراحی آزمایش و ارزیابی

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/evaluation_metric_map.svg" alt="Evaluation metrics across sample, event and operational levels" width="100%">
</p>

ارزیابی در سه سطح انجام می‌شود:

- **Point-Level:** Precision، Recall، F1، FPR و PR-AUC برای برچسب نمونه‌ها.
- **Event-Level:** تطبیق رخدادهای پیش‌بینی‌شده با رخداد مرجع، Event Precision/Recall/F1، Missed Events و Detection Delay.
- **Operational:** نرخ هشدار کاذب به ازای sensor-hour، زمان پردازش و شاخص‌های اجرایی.

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/evaluation_split_design.svg" alt="Temporal, device-based and event-based evaluation splits" width="100%">
</p>

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/event_level_matching.svg" alt="Event-level matching between ground-truth events and detected alerts" width="92%">
</p>

واحد جداسازی داده باید با ادعای تعمیم سازگار باشد؛ پنجره‌های هم‌پوشان یک رخداد یا داده وابسته به یک دستگاه نباید به‌صورت تصادفی میان آموزش و آزمون پخش شوند. مقادیر Ground Truth نیز فقط برای آموزش/ارزیابی مجازند و نباید به‌عنوان ویژگی ورودی Detector استفاده شوند.

### بنچمارک‌های عمومی پژوهشی

برای جدا نگه‌داشتن انواع Ground Truth، دو ارزیابی مستقل در پوشه پژوهش تعریف شده‌اند:

- **HAI 21.03 (ICS attacks):** کالیبراسیون روی Capture نرمال train1 و ارزیابی مستقل روی هر پنج Capture برچسب‌دار test1 تا test5؛ شامل دو خانوادهٔ مجزای ارزیابی Sensor-Stream و Process-Level، معیارهای Point/Event، پیاده‌سازی رسمی eTaPR و ممیزی ترتیب زمانی هر Capture. پروتکل چند-Capture و محدودیت‌های آن در [این سند](docs/research/HAI_21_03_MULTI_CAPTURE_METHODS.md) آمده است. نتایج فقط پس از موفقیت Workflow و اعتبارسنجی Manifest قابل استنادند.
- **PIADE 1.0 (industrial operational impairment):** انتقال از مبدأ به مقصد میان پنج ماشین صنعتی برای برچسب‌های downtime و performance_loss؛ این داده Ground Truth حمله سایبری ندارد. [روش‌شناسی و محدودیت‌ها](docs/research/PIADE_PUBLIC_BENCHMARK_METHODS.md)

این دو Benchmark نباید در یک جدول یا ادعای واحد با هم ادغام شوند؛ HAI برای برچسب حمله و PIADE برای اختلال عملیاتی است. نتایج پایهٔ اعتبارسنجی‌شده، جداول مقایسه و محدودیت‌های علمی در [گزارش جامع نتایج آمادهٔ مقاله](docs/research/PAPER_READY_RESULTS_V1.0.md) ثبت شده‌اند. ارزیابی حساسیت به تعداد ویژگی‌ها و مقایسهٔ مدل‌های چندمتغیرهٔ نرمال‌محور در [پروتکل Ablation چندمتغیره HAI](docs/research/HAI_21_03_FEATURE_DIMENSION_ABLATION.md) تعریف شده است. ارزیابی مکمل نظارت‌شده با جداسازی کامل Capture نیز در [پروتکل Leave-One-Capture-Out](docs/research/HAI_21_03_LOCO_SUPERVISED.md) مستند شده است؛ این آزمایش از نظر نوع یادگیری و Ground Truth جدا از بنچمارک نرمال‌محور گزارش می‌شود. ارزیابی نرمال‌محورِ مستقل روی داده‌های SCADA شبکه آب BATADAL نیز در [پروتکل BATADAL](docs/research/BATADAL_INDEPENDENT_BENCHMARK.md) و گزارش اجرای آن ثبت می‌شود. جمع‌بندی شواهد، محدودیت‌ها و جایگاه علمیِ مناسب مقاله در [سند تلفیقی نتایج پژوهش](docs/research/MANUSCRIPT_EVIDENCE_AND_POSITIONING.md) آمده است. پیش‌نویس مقاله در [MANUSCRIPT_DRAFT.md](docs/research/MANUSCRIPT_DRAFT.md) و منابع کتابشناختی در [references.bib](docs/research/references.bib) قرار دارند.

## امنیت و دریافت داده

لایه امنیتی، احراز هویت پیام دستگاه را از احراز هویت کاربران انسانی و اعتبار فیزیکی اندازه‌گیری جدا می‌کند.

- **Device HMAC:** اعتبارسنجی پیام بر اساس کلید دستگاه، Timestamp، Nonce و محتوای درخواست.
- **Replay Protection:** جلوگیری از پذیرش مجدد Nonce در مسیر مشترک Redis؛ مسیر Production به Store مشترک نیاز دارد.
- **Rate Limiting:** محدودسازی درخواست دستگاه با Redis و عملیات اتمیک.
- **OIDC/JWT:** اعتبارسنجی Access Token کاربران برای عملیات مدیریتی مشخص، همراه Role و Scope.
- **MQTT 5 Bridge:** اتصال Bridge به Broker با Mutual TLS و انتقال پیام دستگاه به API احراز هویت‌شده.
- **Audit:** ثبت رویدادهای حساس مدیریت Credential و عملیات امنیتی.

صدور Token، صفحه Login، MFA و چرخه عمر حساب کاربری وظیفه Identity Provider خارجی است. mTLS در اتصال Bridge، هویت خود Bridge را برای Broker کنترل می‌کند و جایگزین احراز هویت مستقل هر دستگاه نیست.

## ذخیره‌سازی، پایش و رابط کاربری

<p align="center">
  <img src="docs/releases/v1.6/files/source_assets/visuals/iot_data_model_er.svg" alt="IoT data model and entity relationships" width="92%">
</p>

- **SQLite:** گزینه سبک برای آزمایش و اجرای محلی.
- **PostgreSQL:** پایگاه داده سرویس و اجرای چندکاربره.
- **TimescaleDB:** گزینه توسعه‌یافته برای نگهداری و پرس‌وجوی سری زمانی.
- **Redis Streams / Outbox:** مسیر پردازش جریانی و تحویل رویداد.
- **Streamlit:** داشبورد آزمایشگاهی، نمایش آشکارسازها و تاریخچه پایش.
- **Prometheus / Alertmanager:** خروجی متریک و قالب‌های هشدار عملیاتی.
- **Trust Archive:** آرشیو JSONL با Manifest و SHA-256؛ امضای اختیاری Ed25519 برای Manifest و Verify/Restore با Public Key مورد اعتماد.

داشبورد Streamlit برای آزمایش‌های آفلاین، بارگذاری CSV، مقایسه آشکارسازها و مشاهده تاریخچه طراحی شده است؛ این رابط، پنل کنترل زنده تجهیزات یا PLC نیست.

<a id="quick-start"></a>

## شروع سریع

### ۱. دریافت مخزن و نصب نسخه پایه

Python نسخه 3.11 یا بالاتر لازم است.

```bash
git clone https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit.git
cd IoT-sensor-integrity-mentor-kit

python -m venv .venv
```

فعال‌سازی محیط مجازی:

```bash
# Linux / macOS
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

نصب ابزارهای پایه و وابستگی‌های توسعه:

```bash
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

### ۲. اجرای پروژه مرجع

فرمان زیر مسیر نمونه را از تولید داده مصنوعی تا تشخیص پایه، ارزیابی و ذخیره‌سازی اجرا می‌کند:

```bash
iot-integrity reference-project \
  --samples-per-sensor 1000 \
  --calibration-samples 150 \
  --seed 42 \
  --level 1 \
  --threshold 3.5 \
  --output-dir artifacts/reference_project
```

خروجی‌ها در پوشه `artifacts/reference_project/` قرار می‌گیرند؛ از جمله Dataset، Metadata، Prediction، گزارش JSON/Markdown، Manifest و پایگاه داده SQLite.

### ۳. تولید یک سناریوی حمله

برای نمونه، تولید داده دارای False Data Injection:

```bash
iot-integrity generate \
  --samples 1000 \
  --seed 42 \
  --attack false_data_injection \
  --sensor-id temperature-01 \
  --start 300 \
  --duration 60 \
  --intensity 5 \
  --output data/generated/fdi_example.csv
```

### ۴. اجرای تست‌ها

```bash
pytest -q
ruff check src tests
```

راهنمای گزینه‌های CLI و سناریوهای دیگر در [Quick Start فارسی](QUICKSTART_FA.md) و [راهنمای اجرای پروژه مرجع](docs/REFERENCE_PROJECT_GUIDE_FA.md) قرار دارد.

## نصب قابلیت‌های اختیاری

هر قابلیت را فقط در صورت نیاز نصب کنید:

| قابلیت | دستور نصب |
|---|---|
| مدل‌های کلاسیک ML و ابزارهای آماری | `pip install -e ".[ml]"` |
| مدل‌های Deep Learning مبتنی بر PyTorch | `pip install -e ".[deep-learning]"` |
| داشبورد Streamlit | `pip install -e ".[dashboard]"` |
| REST API و FastAPI | `pip install -e ".[api]"` |
| PostgreSQL و Migration | `pip install -e ".[database]"` |
| MQTT 5 Bridge | `pip install -e ".[mqtt]"` |
| Redis و پردازش توزیع‌شده | `pip install -e ".[auth-distributed]"` |
| اعتبارسنجی OIDC کاربران | `pip install -e ".[auth-user]"` |
| امضای آرشیو با Ed25519 | `pip install -e ".[archive-signing]"` |

برای اجرای داشبورد:

```bash
pip install -e ".[dashboard]"
streamlit run dashboard/app.py
```

پیکربندی سرویس‌ها، متغیرهای محیطی و استقرار Production در [راهنمای نصب و راه‌اندازی](INSTALLATION_AND_SETUP_FA.md) توضیح داده شده است.

<a id="student-resources"></a>

## بسته آموزشی و منابع دانشجویان

**بستهٔ تحویل نسخهٔ ۱٫۶ آماده دریافت است:** ۵۹ PDF در ۵۰۰ صفحه، ۳۸ فایل Word، ۲۱ فایل PowerPoint و سه آرشیو کنترل‌شده برای مجموعه کامل، منتور و شرکت‌کننده. گزارش QA، Manifest و SHA-256 نیز همراه بسته ثبت شده‌اند. وضعیت رسمی GitHub Release و راه فعال‌سازی حفاظت شاخه در [راهنمای انتشار و حفاظت شاخه](docs/GITHUB_RELEASE_AND_BRANCH_PROTECTION_FA.md) آمده است.

- [یادداشت انتشار نسخه ۱٫۶](docs/releases/v1.6/RELEASE_NOTES_FA_v1.6.md)
- [گزارش QA نسخه ۱٫۶](docs/releases/v1.6/files/QA_REPORT_FA_v1.6.json)
- [Manifest فایل‌های انتشار](docs/releases/v1.6/files/RELEASE_MANIFEST_FA_v1.6.json)
- [Checksum آرشیوها](docs/releases/v1.6/files/ROLE_PACKAGE_SHA256.txt)

این مخزن علاوه بر کد، مجموعه آموزشی فارسی و راست‌به‌چپ را در اختیار دانشجو و مدرس قرار می‌دهد:

| منبع | توضیح |
|---|---|
| [کتاب جامع دوره](docs/releases/v1.6/files/IoT_Sensor_Integrity_Complete_Course_Book_FA_v1.6.pdf) | محتوای آموزشی ۱۹ ماژول |
| [۱۹ جزوه مستقل](docs/releases/v1.6/files/19_modules/) | نسخه PDF و Word هر ماژول |
| [ارائه‌های مستقل ماژول‌ها](docs/releases/v1.6/files/module_decks/) | نسخه PowerPoint و PDF |
| [راهنمای آزمایشگاه](docs/releases/v1.6/files/IoT_Sensor_Integrity_Practical_Lab_Manual_FA_v1.6.pdf) | اجرای آزمایش و شبیه‌سازی |
| [راهنمای کدنویسی Python](docs/releases/v1.6/files/IoT_Sensor_Integrity_Python_Code_Guide_FA_v1.6.pdf) | ساختار کد و CLI |
| [تمرین‌های عملی ۱۹ ماژول](docs/MENTOR_PRACTICAL_EXERCISES_FA.md) | سه سطح Beginner، Intermediate و Advanced همراه خروجی مرجع |
| [بانک پرسش منتور](docs/MENTOR_QUESTION_BANK_FA.md) | ۸۴ پرسش و تمرین پاسخ‌دار به همراه Rubric |
| [راهنمای عیب‌یابی](docs/releases/v1.6/files/IoT_Sensor_Integrity_Troubleshooting_Handbook_FA_v1.6.pdf) | خطاهای رایج و روش بررسی |

بسته‌های قابل دریافت:

- [بسته شرکت‌کنندگان](docs/releases/v1.6/files/02_PARTICIPANT_PACKAGE_FA_v1.6.zip)
- [بسته کامل منتور](docs/releases/v1.6/files/01_MENTOR_PACKAGE_FA_v1.6.zip)
- [بسته جامع همه خروجی‌ها](docs/releases/v1.6/files/IoT_Sensor_Integrity_Deliverables_FA_v1.6.zip)

## ساختار مخزن

```text
src/iot_sensor_integrity/
├── attacks/       # سناریوهای حمله
├── api/           # API دریافت داده و مدیریت
├── cli/           # رابط خط فرمان
├── database/      # SQLite، PostgreSQL و آرشیو
├── detection/     # آشکارسازهای آماری، ML و DL
├── evaluation/    # ارزیابی و معیارها
├── explainability/# توضیح‌پذیری مدل
├── features/      # ویژگی‌های زمانی
├── ingestion/     # HTTP، MQTT، Redis و Metrics
├── monitoring/    # Drift و Trust Calibration
├── registry/      # Dataset، Model و Trust Policy
├── security/      # HMAC، OIDC و مدیریت Credential
└── simulation/    # تولید داده و شبیه‌سازی

dashboard/         # رابط Streamlit
docs/              # معماری، راهنماها و منابع آموزشی
tests/             # آزمون‌های واحد و یکپارچه
deploy/            # نمونه‌های استقرار
prometheus/        # متریک‌ها و Ruleهای پایش
alertmanager/      # قالب مسیریابی هشدار
```

<a id="technical-docs"></a>

## مستندات فنی منتخب

- [معماری و گردش درخواست احراز هویت](docs/AUTHENTICATION_ARCHITECTURE.md)
- [راهنمای امنیت و Credential دستگاه](docs/SECURITY_AUTHENTICATION_FA.md)
- [راهنمای کدبه‌کد احراز هویت و اعتبارنامه‌ها](docs/AUTHENTICATION_CODE_WALKTHROUGH_FA.md)
- [راهنمای ورود انسانی OIDC، نقش‌ها و Scopeها](docs/OIDC_RBAC_FA.md)
- [راهنمای API دریافت احراز هویت‌شده](docs/AUTHENTICATED_INGESTION_API_FA.md)
- [ماتریس Credentialها و چرخه عمر](docs/AUTHENTICATION_CREDENTIALS_MATRIX.md)
- [چک‌لیست پذیرش Production احراز هویت](docs/AUTHENTICATION_PRODUCTION_READINESS_FA.md)
- [برنامه بستن نهایی پروژه و وابستگی‌های پذیرش](docs/PROJECT_CLOSEOUT_PLAN_V1.6.md)
- [راهنمای تکمیل نهایی فقط با رابط وب GitHub (بدون ترمینال)](docs/GITHUB_ONLY_FINALIZATION_GUIDE_FA.md)
- [معماری پایگاه داده](docs/database_schema_fa.md)
- [مدل و پایش Trust حسگر](docs/SENSOR_TRUST_CALIBRATION_FA.md)
- [مدیریت Drift](docs/DRIFT_MONITORING_FA.md)
- [ارزیابی Cross-Domain](docs/CROSS_DOMAIN_EVALUATION_FA.md)
- [پروتکل بنچمارک HAI 21.03 برای حملات ICS](docs/research/HAI_21_03_ICS_ATTACK_BENCHMARK_METHODS.md)
- [پروتکل ارزیابی پنج-Capture دیتاست HAI 21.03](docs/research/HAI_21_03_MULTI_CAPTURE_METHODS.md)
- [پروتکل بنچمارک PIADE برای اختلال عملیاتی صنعتی](docs/research/PIADE_PUBLIC_BENCHMARK_METHODS.md)
- [نتایج تجربی پنج Capture دیتاست HAI 21.03](docs/research/HAI_21_03_FIVE_CAPTURE_RESULTS.md)
- [نتایج اولیهٔ بنچمارک Cross-Device دیتاست PIADE 1.0](docs/research/PIADE_V1_PUBLIC_BENCHMARK_RESULTS.md)
- [نتایج پایهٔ بنچمارک‌های عمومی و تفسیر محدودیت‌ها](docs/research/PUBLIC_BENCHMARK_BASELINE_RESULTS_2026-12-25.md)
- [طرح نگارش مقاله و برنامهٔ پژوهش](docs/research/MANUSCRIPT_POSITIONING_AND_PLAN.md)
- [پروتکل طراحی ارزیابی](docs/evaluation_protocol_fa.md)
- [واژه‌نامه تخصصی فارسی–انگلیسی](docs/technical_glossary_fa_en.md)

## Reproducible HAI experiment protocols

- [Temporal-context LOCO](docs/research/HAI_21_03_TEMPORAL_CONTEXT_LOCO.md) · [Temporal results](docs/research/HAI_21_03_TEMPORAL_CONTEXT_RESULTS_2026-12-26.md)
- [Within-capture random split diagnostic](docs/research/HAI_21_03_WITHIN_CAPTURE_RANDOM.md)
- [Chronological within-capture evaluation](docs/research/HAI_21_03_CHRONOLOGICAL_WITHIN_CAPTURE.md)
- [Physics-informed feature ablation](docs/research/HAI_21_03_PHYSICS_INFORMED_LOCO.md)
- [Multi-protocol results](docs/research/HAI_21_03_MULTI_PROTOCOL_RESULTS_2026-12-26.md)
- [Experiment reproducibility index](docs/research/EXPERIMENT_REPRODUCIBILITY_INDEX.md)
- [Independent rerun results, artifact SHA-256 and integrity audit (26 Dec 2026)](docs/research/EXPERIMENT_RERUN_VALIDATION_2026-12-26.md)

## گزارش تکمیل پروژه

- [گزارش تکمیل و یکپارچه‌سازی پروژه](PROJECT_COMPLETION_REPORT_FA.txt)
- [ممیزی یکپارچه‌سازی شاخه‌ها و وضعیت Merge به main](docs/BRANCH_INTEGRATION_AUDIT_2026-12-27.md)

## Research manuscript and reproducibility package

The complete HAI/BATADAL research-paper package by **Hamid Yarali and Hamed Yarali** is maintained in [docs/research/PAPER_SUBMISSION_V1.0/](docs/research/PAPER_SUBMISSION_V1.0/). Author-specific declarations and journal formatting are listed in the package checklist.

- [Submission package index and contents](docs/research/PAPER_SUBMISSION_V1.0/PAPER_SUBMISSION_V1.0_INDEX.md)
- [Main manuscript — editable Word](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Manuscript_V1.0.docx) · [PDF](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Manuscript_V1.0.pdf)
- [Supplementary information — editable Word](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Supplementary_Information_V1.0.docx) · [PDF](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Supplementary_Information_V1.0.pdf)
- [Complete reproducibility and submission bundle](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Submission_Bundle_V1.0.zip)
- [Publication figures and editable SVG sources](docs/research/PAPER_SUBMISSION_V1.0/figures/)
- [Derived result tables](docs/research/PAPER_SUBMISSION_V1.0/data/)
- [Experiment artifacts and checksum manifests](docs/research/PAPER_SUBMISSION_V1.0/source_artifacts/) · [QA reports](docs/research/PAPER_SUBMISSION_V1.0/qa/)

The package contains derived results and provenance records; raw third-party datasets are not redistributed where dataset rights are unclear. See the package's licence audit and author finalization checklist before submission.


## Persian research documents

- [Full Persian manuscript translation](docs/research/PAPER_SUBMISSION_V1.0/MANUSCRIPT_PERSIAN_TRANSLATION_V1.0.md)
- [Comprehensive Persian research summary](docs/research/PAPER_SUBMISSION_V1.0/COMPREHENSIVE_PERSIAN_SUMMARY_V1.0.md)

## مرز علمی و محدودیت ادعا

داده‌ها و تصاویر نمونه‌ای که با شبیه‌ساز ساخته می‌شوند **مصنوعی و آموزشی** هستند؛ آن‌ها را نباید اندازه‌گیری میدانی یا Benchmark صنعتی تلقی کرد. فرمان پروژه مرجع از یک Baseline آماری تک‌متغیره استفاده می‌کند و به‌تنهایی یک طبقه‌بند شش‌کلاسه یا مدل فیزیکی کامل نیست. قابلیت‌های ML/DL، ارزیابی مستقل، اعتبارسنجی Ground Truth و تعمیم بین دستگاه‌ها/محیط‌ها باید با پروتکل و Dataset مجاز مربوط به همان آزمایش سنجیده شوند.

برای استقرار واقعی، TLS/PKI، IdP، Broker و ACL، مدیریت کلید، HA/Failover، Backup/DR، ظرفیت و پایش باید در محیط مقصد پیکربندی و آزموده شوند. وجود کد یا تست CI به‌تنهایی به معنای استقرار Production نیست.

## مجوز و استناد

- **License:** GPL-3.0-only — [متن مجوز](LICENSE)
- **Citation:** [CITATION.cff](CITATION.cff)
- **Maintainer:** [Hamid Yarali](https://github.com/HamidYaraliOfficial)
