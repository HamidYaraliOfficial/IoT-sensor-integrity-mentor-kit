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
  <a href="#technical-docs">مستندات</a> ·
  <a href="#research-completion-and-results">فرآیند و نتایج پژوهش</a>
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

### دسترسی سریع به مقاله، نتایج و خروجی‌های پژوهش

برای دسترسی مستقیم به مهم‌ترین خروجی‌های پژوهش، از پیوندهای زیر استفاده کنید:

| خروجی | پیوند |
|---|---|
| مقاله انگلیسی — PDF | [Paper_Manuscript_V1.0.pdf](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Manuscript_V1.0.pdf) |
| مقاله انگلیسی — Word قابل ویرایش | [Paper_Manuscript_V1.0.docx](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Manuscript_V1.0.docx) |
| اطلاعات تکمیلی مقاله — PDF و Word | [PDF](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Supplementary_Information_V1.0.pdf) · [DOCX](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Supplementary_Information_V1.0.docx) |
| بسته کامل مقاله و شواهد | [Paper_Submission_Bundle_V1.0.zip](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Submission_Bundle_V1.0.zip) |
| ترجمه کامل فارسی مقاله | [MANUSCRIPT_PERSIAN_TRANSLATION_V1.0.md](docs/research/PAPER_SUBMISSION_V1.0/MANUSCRIPT_PERSIAN_TRANSLATION_V1.0.md) |
| خلاصه جامع فارسی پژوهش | [COMPREHENSIVE_PERSIAN_SUMMARY_V1.0.md](docs/research/PAPER_SUBMISSION_V1.0/COMPREHENSIVE_PERSIAN_SUMMARY_V1.0.md) |
| جدول اصلی نتایج مقاله | [PAPER_MAIN_RESULT_TABLE.csv](docs/research/PAPER_SUBMISSION_V1.0/data/PAPER_MAIN_RESULT_TABLE.csv) |
| همه جداول نتایج مشتق‌شده | [پوشه data/](docs/research/PAPER_SUBMISSION_V1.0/data/) |
| پنج شکل مقاله — PNG و SVG | [پوشه figures/](docs/research/PAPER_SUBMISSION_V1.0/figures/) |
| فهرست بسته و محتوای آن | [PAPER_SUBMISSION_V1.0_INDEX.md](docs/research/PAPER_SUBMISSION_V1.0/PAPER_SUBMISSION_V1.0_INDEX.md) |
| منشأ و بازتولیدپذیری آزمایش‌ها | [EXPERIMENT_REPRODUCIBILITY_INDEX.md](docs/research/EXPERIMENT_REPRODUCIBILITY_INDEX.md) · [گزارش اجرای مجدد](docs/research/EXPERIMENT_RERUN_VALIDATION_2026-12-26.md) |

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


## جمع‌بندی مسیر اجرا، دستاوردها و نتایج پژوهش

<a id="research-completion-and-results"></a>

این بخش، گزارش عملیاتی و پژوهشی پروژه را از طراحی سامانه تا نسخهٔ فعلی مقاله و شواهد بازتولیدپذیر جمع‌بندی می‌کند. تمام مسیرها و فایل‌های این بخش از شاخهٔ اصلی مخزن قابل دسترسی‌اند.

### وضعیت یکپارچه‌سازی در شاخهٔ اصلی

در تاریخ **۲۷ دسامبر ۲۰۲۶**، دو مرحله ادغام به‌ترتیب انجام شد:

- **PR شمارهٔ ۲۹** با عنوان ادغام شواهد بازتولیدپذیر HAI/BATADAL و بستهٔ ارسال مقاله، در ساعت 17:42:59 UTC به شاخهٔ محافظت‌شدهٔ main ادغام شد. [Commit ادغام PR #29](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/commit/af19e286aa59b67673953d332e2033edd3e5a8e2cc2f290dd460c636f2283fbf).
- **PR شمارهٔ ۳۸** با عنوان مستندسازی گردش پژوهش، نتایج و بستهٔ مقاله، در ساعت 18:26:27 UTC ادغام شد. این PR فایل‌های README، MAIN، گزارش تکمیل فارسی، ممیزی ادغام شاخه‌ها و گزارش بازاجرای آزمایش‌ها را به‌روزرسانی کرد. [PR #38](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/38) · [Commit ادغام PR #38](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/commit/fe3c9a01e2b5dea15c77d0f23ffee09673eb21bc223f836949ad7b0f5f6b659e).
- PR #29 دامنهٔ یکپارچه‌سازی ۶۴۶ Commit تاریخی و ۳۱۴ فایل تغییرکرده داشت. PR #38 پنج فایل مستنداتی را با ۲۵۷ خط افزوده و دو خط حذف‌شده به‌روزرسانی کرد.
- آخرین SHA شاخهٔ main که این گزارش بر مبنای آن بازبینی شده، [fe3c9a01e2b5dea15c77d0f23ffee09673eb21bc223f836949ad7b0f5f6b659e](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/commit/fe3c9a01e2b5dea15c77d0f23ffee09673eb21bc223f836949ad7b0f5f6b659e) است.
- درخت main شامل کدهای پروژه، MAIN.md، گزارش فارسی، بستهٔ پژوهشی PAPER_SUBMISSION_V1.0، فایل‌های مقاله و Supplementary، پنج جفت شکل PNG/SVG، شانزده جدول CSV، Artifactهای منبع، Manifestها، ابزارهای بازتولید و گزارش‌های QA است.

### اعتبارسنجی پس از ادغام PR #38

چهار Workflow روی SHA دقیق `fe3c9a01...` پایان یافته‌اند و **هر ۱۳ Job از ۱۳ Job موفق** بوده‌اند:

| کنترل | تعداد Job | نتیجه و اجرای GitHub Actions |
|---|---:|---|
| Python CI؛ آزمون Python 3.11/3.12 و Integrationهای API، Redis، PostgreSQL، TimescaleDB و MQTT | ۷ | [موفق — Run 52152274090](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52152274090) |
| پذیرش Clean OS روی Windows و Ubuntu با Python 3.11/3.12 | ۴ | [موفق — Run 52152274123](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52152274123) |
| اسکن کامل تاریخچه با Gitleaks | ۱ | [موفق — Run 52152274080](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52152274080) |
| اعتبارسنجی ساختار مقاله، ارجاعات و دامنه پژوهش | ۱ | [موفق — Run 52152274121](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52152274121) |

این موفقیت‌ها به SHA ذکرشده مربوط‌اند؛ برای هر Commit بعدی باید وضعیت Workflow همان Commit جداگانه بررسی شود.

این ثبت، ادغام محتوا به مخزن را نشان می‌دهد؛ به‌معنای انتشار رسمی مقاله، تأیید حقوق همهٔ داده‌های ثالث یا پذیرش سامانه در محیط صنعتی نیست.

### مسیر انجام کار از مسئله تا خروجی نهایی

۱. **تعریف مسئله و مرزبندی اعتماد:** اصالت پیام، یکپارچگی پیام در مسیر انتقال و اعتبار فیزیکی/زمانی اندازه‌گیری به‌عنوان سه مسئلهٔ مستقل در نظر گرفته شدند. معتبر بودن امضای پیام به‌تنهایی تضمین نمی‌کند که مقدار تولیدشده توسط حسگر از نظر فیزیکی درست باشد.

۲. **تولید داده و سناریوهای دستکاری:** مسیر شبیه‌سازی، پنج نوع تله‌متری نمونه شامل دما، فشار، رطوبت نسبی، نرخ جریان و سطح مایع و شش خانوادهٔ حمله/دستکاری را پوشش می‌دهد: تزریق دادهٔ جعلی، بازپخش، ثابت‌شدن حسگر، انحراف تدریجی، جهش و ناسازگاری بین حسگرها. داده‌های شبیه‌سازی‌شده برای آموزش و آزمون نرم‌افزارند و شاهد میدانی محسوب نمی‌شوند.

۳. **دریافت و امنیت داده:** اعتبارسنجی پیام دستگاه با HMAC-SHA256، شناسهٔ دستگاه و کلید، Timestamp، Nonce و Digest بدنه انجام می‌شود. محافظت بازپخش در حالت توزیع‌شده از Redis و در اجرای توسعه‌ای از حافظهٔ فرایند استفاده می‌کند. احراز هویت کاربران مدیریتی از طریق اعتبارسنجی توکن‌های صادرشده توسط OIDC Provider خارجی، JWKS، نقش و Scope انجام می‌شود؛ صدور توکن، صفحهٔ ورود، MFA و چرخهٔ عمر حساب کاربری در این مخزن جایگزین Identity Provider نیستند.

۴. **خط لولهٔ پردازش و تشخیص:** اعتبارسنجی Schema و زمان، ثبت شواهد ورودی، آماده‌سازی داده، استخراج ویژگی‌های زمانی و چندحسگری، اجرای آشکارسازهای آماری و مدل‌های ML/DL، تجمیع هشدارها به رخداد و محاسبهٔ معیارهای نقطه‌ای و رویدادی در اجزای جداگانه پیاده‌سازی شده‌اند.

۵. **ذخیره‌سازی و مشاهده‌پذیری:** مسیرهای SQLite و PostgreSQL، پشتیبانی اختیاری TimescaleDB، Redis Streams/Outbox، API، داشبورد Streamlit، متریک‌های Prometheus و آرشیو مبتنی بر Manifest و SHA-256 در ساختار پروژه وجود دارند. قابلیت‌های اختیاری با Extraهای نصب جداگانه فعال می‌شوند.

۶. **طراحی آزمایش و بازتولیدپذیری:** آزمایش‌ها پروتکل‌های متفاوت را جدا نگه می‌دارند: ارزیابی تصادفی تشخیصی، ارزیابی زمانی، کنارگذاری Capture کامل، کالیبراسیون صرفاً نرمال، ablation ویژگی‌ها و ارزیابی بین‌دستگاهی. شناسهٔ Workflow، Commit مبدأ، نسخهٔ Runner، خروجی‌ها، Manifest و هش فایل‌ها برای ردیابی ذخیره شده‌اند.

۷. **تهیهٔ مقاله و بستهٔ تحویل:** متن اصلی انگلیسی، اطلاعات تکمیلی، ترجمه و خلاصهٔ فارسی، پنج جفت شکل PNG/SVG، جداول CSV، منابع BibTeX، خروجی‌های خام آزمایش‌ها، Manifestها، ابزار بازتولید، چک‌لیست نویسندگان و گزارش‌های QA در بستهٔ PAPER_SUBMISSION_V1.0 گردآوری شده‌اند.

### مقالهٔ پژوهشی و فایل‌های آمادهٔ بررسی

**عنوان مقاله:**

*Protocol Sensitivity and Event-Level Reliability in Industrial Telemetry Anomaly Detection: A Reproducible Evaluation of HAI 21.03 and BATADAL*

نویسندگان ثبت‌شده در پیش‌نویس فعلی: **Hamid Yarali و Hamed Yarali**. بسته، پیش‌نویس پژوهشی و قابل ویرایش است؛ تأیید نهایی ترتیب و املای نام‌ها، وابستگی سازمانی، نقش‌های CRediT، ایمیل نویسندهٔ مسئول، منابع مالی/تعارض منافع و موافقت هر دو نویسنده باید پیش از ارسال ثبت شود. ژورنال مقصد نیز هنوز باید انتخاب و قالب آن اعمال شود.

| خروجی | فایل |
|---|---|
| مقالهٔ انگلیسی، نسخهٔ Markdown | [MANUSCRIPT_SUBMISSION_V1.0.md](docs/research/PAPER_SUBMISSION_V1.0/MANUSCRIPT_SUBMISSION_V1.0.md) |
| مقالهٔ انگلیسی، Word قابل ویرایش | [Paper_Manuscript_V1.0.docx](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Manuscript_V1.0.docx) |
| مقالهٔ انگلیسی، PDF | [Paper_Manuscript_V1.0.pdf](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Manuscript_V1.0.pdf) |
| اطلاعات تکمیلی، Markdown | [SUPPLEMENTARY_INFORMATION_V1.0.md](docs/research/PAPER_SUBMISSION_V1.0/SUPPLEMENTARY_INFORMATION_V1.0.md) |
| اطلاعات تکمیلی، Word | [Paper_Supplementary_Information_V1.0.docx](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Supplementary_Information_V1.0.docx) |
| اطلاعات تکمیلی، PDF | [Paper_Supplementary_Information_V1.0.pdf](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Supplementary_Information_V1.0.pdf) |
| ترجمهٔ کامل فارسی مقاله | [MANUSCRIPT_PERSIAN_TRANSLATION_V1.0.md](docs/research/PAPER_SUBMISSION_V1.0/MANUSCRIPT_PERSIAN_TRANSLATION_V1.0.md) |
| خلاصهٔ جامع فارسی پژوهش و نتایج | [COMPREHENSIVE_PERSIAN_SUMMARY_V1.0.md](docs/research/PAPER_SUBMISSION_V1.0/COMPREHENSIVE_PERSIAN_SUMMARY_V1.0.md) |
| بستهٔ ZIP مقاله و مستندات ارسال | [Paper_Submission_Bundle_V1.0.zip](docs/research/PAPER_SUBMISSION_V1.0/submission_assets/Paper_Submission_Bundle_V1.0.zip) |
| فهرست کامل بسته | [PAPER_SUBMISSION_V1.0_INDEX.md](docs/research/PAPER_SUBMISSION_V1.0/PAPER_SUBMISSION_V1.0_INDEX.md) |
| چک‌لیست نهایی نویسندگان | [AUTHOR_FINALIZATION_CHECKLIST_V1.0.md](docs/research/PAPER_SUBMISSION_V1.0/AUTHOR_FINALIZATION_CHECKLIST_V1.0.md) |
| الگوی نامهٔ همراه | [COVER_LETTER_TEMPLATE_V1.0.md](docs/research/PAPER_SUBMISSION_V1.0/COVER_LETTER_TEMPLATE_V1.0.md) |
| منابع کتابشناختی | [references.bib](docs/research/PAPER_SUBMISSION_V1.0/references.bib) |

### نتایج اصلی و تفسیر علمی

هدف اصلی مقاله معرفی یک آشکارساز جدید نیست؛ تمرکز بر این است که پروتکل جداسازی داده، ویژگی‌ها، آستانه و نوع معیار ارزیابی چگونه برداشت ما از قابلیت اتکای تشخیص را تغییر می‌دهند.

#### HAI 21.03 — ارزیابی پنج-Capture با زمینهٔ زمانی

در پروتکل پنج‌Fold Leave-One-Complete-Capture-Out، مدل Extra Trees با ویژگی‌های زمانی علّی و زمینهٔ تله‌متری سراسری، روی پنج Capture آزمون ارزیابی شده است. دو نقطهٔ کاری زیر نشان می‌دهند که انتخاب آستانه، موازنهٔ بین امتیاز نقطه‌ای، تشخیص رخداد و هشدار کاذب را تغییر می‌دهد:

| معیار | آستانهٔ ۰٫۷۵ | آستانهٔ ۰٫۹۰ |
|---|---:|---:|
| Precision میانگین | 0.7006 | 0.8025 |
| Recall میانگین | 0.7489 | 0.5886 |
| Point F1 | **0.7166** | 0.6734 |
| Event F1 | 0.4959 | **0.5149** |
| eTaPR F1 | 0.6716 | **0.6990** |
| False Positive Rate | 0.0070 | **0.0032** |
| هشدار کاذب به ازای ساعت فرایند | 1.003 | **0.794** |
| میانگین تأخیر تشخیص | 15.45 ثانیه | 25.24 ثانیه |

بنابراین آستانهٔ ۰٫۷۵ در Point F1 بهتر است، اما آستانهٔ ۰٫۹۰ FPR و بار هشدار کمتری دارد و در این نتایج Event F1 و eTaPR F1 بالاتری ثبت می‌کند. گزارش مقاله باید این موازنه را نشان دهد، نه اینکه یک معیار را به‌عنوان اثبات برتری عملیاتی معرفی کند.

**محدودیت تعمیم:** پنج Capture هدف HAI از یک بستر Hardware-in-the-Loop مشترک‌اند؛ بنابراین پنج سایت صنعتی مستقل یا اعتبارسنجی بین‌کارخانه‌ای محسوب نمی‌شوند.

#### BATADAL — کالیبراسیون نرمال‌محور در SCADA شبیه‌سازی‌شده

برای PCA Reconstruction با بودجهٔ کالیبراسیون نرمال ۰٫۲۵٪، نتایج ثبت‌شده عبارت‌اند از:

- Point F1 برابر **0.4346**
- Event F1 برابر **0.3182**
- eTaPR F1 برابر **0.6547**
- FPR برابر **0.0107**
- شناسایی هر **۷ پنجرهٔ رسمی رخداد**
- میانگین تأخیر تشخیص **4.71 ساعت**

افزایش بودجهٔ کالیبراسیون می‌تواند Recall نقطه‌ای را بالا ببرد، اما هم‌زمان هشدار کاذب بیشتری ایجاد کند و Event F1 را کاهش دهد. BATADAL دادهٔ SCADA شبیه‌سازی‌شده است، نه دادهٔ میدانی از یک تأسیسات واقعی.

#### حساسیت به نوع تقسیم داده

در ارزیابی زمانی درون-Capture با تقسیم ۸۰/۲۰، روش Extra Trees با ویژگی‌های زمانی/سراسری در آستانهٔ ۰٫۵۰ به Point F1 برابر **0.4642**، Event F1 برابر **0.3873** و eTaPR F1 برابر **0.6672** رسیده است. این ارزیابی با پروتکل پنج-Capture LOCO یکسان نیست؛ علاوه بر آن، بخش آزمون پس از تقسیم در test1 نمونهٔ حملهٔ مثبت ندارد و بخش test4 در مرز تقسیم دارای رخداد چپ‌بریده است. نتایج Random Split صرفاً تشخیصی‌اند و نباید به‌عنوان شاهد تعمیم زمانی گزارش شوند.

#### Ablation ویژگی‌های فیزیکی/PID

در آستانهٔ ۰٫۷۵، افزودن ویژگی‌های فیزیکی/PID به ویژگی‌های زمانی/سراسری، بهبود افزایشی معنادار آماری را اثبات نکرده است. برای اختلاف مدل ترکیبی نسبت به زمانیِ تنها، آزمون Wilcoxon دقیق روی پنج Fold برای Point F1 مقدار p=1.000، برای Event F1 مقدار p=0.8125 و برای eTaPR F1 مقدار p=0.8125 دارد. بنابراین شواهد فعلی از ادعای برتری ویژگی‌های PID یا سود افزایشی قطعی آن‌ها پشتیبانی نمی‌کند.

#### PIADE — یکپارچگی عملیاتی، نه حملهٔ سایبری

در انتقال‌های جهت‌دار بین دستگاه‌ها، روش CUSUM میانگین Point F1 برابر **0.6570** و Recall برابر **0.9904** ثبت کرده، اما FPR حدود **0.9902** و Event F1 حدود **0.000071** است. این نقطهٔ کاری از نظر عملیاتی قابل قبول نیست. برچسب‌های PIADE نشان‌دهندهٔ توقف یا افت عملکرد ماشین هستند و Ground Truth حملهٔ سایبری محسوب نمی‌شوند.

#### آزمایش‌های تکمیلی و کنترل‌شده

- ارزیابی نظارت‌شدهٔ HAI با کنارگذاری Capture کامل، یک خط مبنای جداگانه است و نباید با نتیجهٔ اصلی Extra Trees/temporal ادغام شود.
- آزمایش نرمال‌محور چندمتغیرهٔ HAI، با وجود Recall نسبتاً بالا در برخی روش‌ها، FPR بالا و Event F1 ضعیفی داشته است؛ بنابراین در نقطهٔ کاری فعلی نتیجهٔ عملیاتی قابل قبول نیست.
- بنچمارک مصنوعی شامل ۱۸۰ اجرای آشکارساز و ۱٬۲۶۰ سناریوی کنترل‌شدهٔ تنش است؛ این‌ها آزمون‌های مصنوعی‌اند و توزیع خرابی یا حملهٔ واقعی صنعتی را اثبات نمی‌کنند.

### جداول نتایج و داده‌های مشتق‌شده

| موضوع | خروجی |
|---|---|
| جدول اصلی نتایج مقاله | [PAPER_MAIN_RESULT_TABLE.csv](docs/research/PAPER_SUBMISSION_V1.0/data/PAPER_MAIN_RESULT_TABLE.csv) |
| خلاصهٔ آستانه‌های HAI temporal LOCO | [HAI_temporal_LOCO_threshold_summary.csv](docs/research/PAPER_SUBMISSION_V1.0/data/HAI_temporal_LOCO_threshold_summary.csv) |
| نتایج هر Capture در HAI temporal LOCO | [HAI_temporal_LOCO_capture_results.csv](docs/research/PAPER_SUBMISSION_V1.0/data/HAI_temporal_LOCO_capture_results.csv) |
| آزمون‌های زوجی HAI temporal | [HAI_temporal_paired_tests.csv](docs/research/PAPER_SUBMISSION_V1.0/data/HAI_temporal_paired_tests.csv) |
| نتایج Ablation ویژگی‌های PID | [HAI_PID_LOCO_capture_results.csv](docs/research/PAPER_SUBMISSION_V1.0/data/HAI_PID_LOCO_capture_results.csv) |
| آزمون‌های زوجی PID | [HAI_PID_paired_tests.csv](docs/research/PAPER_SUBMISSION_V1.0/data/HAI_PID_paired_tests.csv) |
| تمام نقاط کاری BATADAL | [BATADAL_all_operating_points.csv](docs/research/PAPER_SUBMISSION_V1.0/data/BATADAL_all_operating_points.csv) |
| مقایسهٔ روش‌های PIADE | [PIADE_method_summary.csv](docs/research/PAPER_SUBMISSION_V1.0/data/PIADE_method_summary.csv) |
| ارزیابی زمانی درون-Capture | [HAI_chronological_capture_results.csv](docs/research/PAPER_SUBMISSION_V1.0/data/HAI_chronological_capture_results.csv) |
| تشخیص Split تصادفی | [HAI_random_split_summary.csv](docs/research/PAPER_SUBMISSION_V1.0/data/HAI_random_split_summary.csv) |
| Ablation نرمال‌محور و چندمتغیره | [HAI_normal_only_ablation_capture_results.csv](docs/research/PAPER_SUBMISSION_V1.0/data/HAI_normal_only_ablation_capture_results.csv) |
| خط مبنای نظارت‌شدهٔ HAI | [HAI_supervised_LOCO_RF075.csv](docs/research/PAPER_SUBMISSION_V1.0/data/HAI_supervised_LOCO_RF075.csv) |

تمام جداول فوق در کنار داده‌های خامِ مجاز، گزارش‌ها، Manifestها و Artifactهای اصلی نگهداری می‌شوند؛ فایل‌های CSV مشتق‌شده جایگزین آرشیو اصلی شواهد نیستند.

### گالری شکل‌های مقاله — PNG و SVG

هر شکل نسخهٔ PNG برای مشاهده و نسخهٔ SVG برای استفادهٔ برداری/ویرایش گرافیکی دارد. برای دریافت هر دو نسخه از پیوندهای همان ردیف استفاده کنید.

| شکل | موضوع | PNG | SVG |
|---|---|---|---|
| ۱ | نقاط کاری و حساسیت آستانه در HAI | [مشاهده PNG](docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_1_HAI_threshold_operating_points.png) | [دریافت SVG](docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_1_HAI_threshold_operating_points.svg) |
| ۲ | Ablation ویژگی‌های زمانی/سراسری HAI | [مشاهده PNG](docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_2_HAI_global_temporal_feature_ablation.png) | [دریافت SVG](docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_2_HAI_global_temporal_feature_ablation.svg) |
| ۳ | حساسیت به پروتکل تقسیم داده | [مشاهده PNG](docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_3_HAI_split_protocol_sensitivity.png) | [دریافت SVG](docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_3_HAI_split_protocol_sensitivity.svg) |
| ۴ | موازنهٔ کالیبراسیون PCA در BATADAL | [مشاهده PNG](docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_4_BATADAL_PCA_calibration_tradeoff.png) | [دریافت SVG](docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_4_BATADAL_PCA_calibration_tradeoff.svg) |
| ۵ | Ablation ویژگی‌های فیزیکی/PID در HAI | [مشاهده PNG](docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_5_HAI_PID_feature_ablation.png) | [دریافت SVG](docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_5_HAI_PID_feature_ablation.svg) |

<details>
<summary>نمایش پیش‌نمایش پنج شکل مقاله</summary>

<p align="center">
  <a href="docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_1_HAI_threshold_operating_points.svg"><img src="docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_1_HAI_threshold_operating_points.png" alt="Figure 1 — HAI threshold operating points" width="900"></a><br>
  شکل ۱ — نقاط کاری آستانه در HAI
</p>
<p align="center">
  <a href="docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_2_HAI_global_temporal_feature_ablation.svg"><img src="docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_2_HAI_global_temporal_feature_ablation.png" alt="Figure 2 — HAI global temporal feature ablation" width="900"></a><br>
  شکل ۲ — Ablation ویژگی‌های زمانی و سراسری
</p>
<p align="center">
  <a href="docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_3_HAI_split_protocol_sensitivity.svg"><img src="docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_3_HAI_split_protocol_sensitivity.png" alt="Figure 3 — HAI split protocol sensitivity" width="900"></a><br>
  شکل ۳ — حساسیت به پروتکل تقسیم
</p>
<p align="center">
  <a href="docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_4_BATADAL_PCA_calibration_tradeoff.svg"><img src="docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_4_BATADAL_PCA_calibration_tradeoff.png" alt="Figure 4 — BATADAL PCA calibration tradeoff" width="900"></a><br>
  شکل ۴ — موازنهٔ کالیبراسیون BATADAL
</p>
<p align="center">
  <a href="docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_5_HAI_PID_feature_ablation.svg"><img src="docs/research/PAPER_SUBMISSION_V1.0/figures/Figure_5_HAI_PID_feature_ablation.png" alt="Figure 5 — HAI PID feature ablation" width="900"></a><br>
  شکل ۵ — Ablation ویژگی‌های PID
</p>

</details>

گزارش کنترل بصری PDFها نیز در [VISUAL_QA_REPORT.md](docs/research/PAPER_SUBMISSION_V1.0/qa/VISUAL_QA_REPORT.md)، [پیش‌نمایش صفحات مقاله](docs/research/PAPER_SUBMISSION_V1.0/qa/main_pdf_contact_sheet.png) و [پیش‌نمایش صفحات اطلاعات تکمیلی](docs/research/PAPER_SUBMISSION_V1.0/qa/supplement_pdf_contact_sheet.png) قرار دارد.

### منشأ داده، بازتولید و کنترل یکپارچگی

- [نمایهٔ بازتولیدپذیری آزمایش‌ها](docs/research/EXPERIMENT_REPRODUCIBILITY_INDEX.md): Commit مبدأ Workflow، Blob SHA فایل‌های Runner، شناسهٔ اجرای Actions و شناسهٔ Artifact هر آزمایش را ثبت می‌کند.
- [گزارش اجرای مجدد و اعتبارسنجی مستقل](docs/research/EXPERIMENT_RERUN_VALIDATION_2026-12-26.md): اجرای مجدد، مقایسهٔ خروجی‌ها، نتایج آزمون‌های زوجی و هش‌های SHA-256 را ثبت می‌کند.
- [آرشیو Artifactهای مبدأ](docs/research/PAPER_SUBMISSION_V1.0/source_artifacts/): ZIPهای اصلی، CSV، JSON، گزارش‌ها و Manifestهای هر آزمایش.
- [Manifestهای Artifact](docs/research/PAPER_SUBMISSION_V1.0/manifests/): فرادادهٔ اجرا و شواهد منشأ خروجی‌ها.
- [ابزار بازتولید و کنترل خروجی‌ها](docs/research/PAPER_SUBMISSION_V1.0/reproduce_results.py): صحت Artifactهای ذخیره‌شده را با اندازه و SHA-256 کنترل و خلاصه‌های مشتق‌شده را بازسازی می‌کند؛ اجرای مجدد مدل‌ها و آموزش کامل از روی این فایل به‌تنهایی انجام نمی‌شود.
- [اعتبارسنج بستهٔ ارسال](docs/research/PAPER_SUBMISSION_V1.0/validate_submission_package.py): ساختار بستهٔ ارسال را بررسی می‌کند.
- [ممیزی مجوزها و منابع ثالث](docs/research/PAPER_SUBMISSION_V1.0/qa/REFERENCE_AND_LICENCE_AUDIT.md): محدودیت‌های حقوقی و انتساب منابع را ثبت می‌کند.

دیتاست‌های ثالث به‌صورت خام در مخزن بازنشر نشده‌اند، مگر در حدود مجوزهای تأییدشده. مجوز سطح مخزن، مجوز استفادهٔ مجدد از هر دیتاست یا شکل ثالث را به‌صورت خودکار تعیین نمی‌کند.

### وضعیت تکمیل و مواردی که هنوز نیازمند اقدام بیرونی‌اند

**انجام‌شده در مخزن:** ادغام PR شمارهٔ ۲۹ در main، یکپارچه‌سازی کد و مستندات، ثبت پروتکل‌های آزمایش، نگهداری جداول و Artifactها، تولید بستهٔ مقاله، ترجمه و خلاصهٔ فارسی، شکل‌های PNG/SVG و ثبت گزارش‌های QA و منشأ.

**نیازمند تکمیل پیش از ارسال مقاله:** تأیید نهایی هر دو نویسنده، اطلاعات وابستگی سازمانی و CRediT، ایمیل نویسندهٔ مسئول، اظهارنامه‌های مالی و تعارض منافع، انتخاب ژورنال و اعمال قالب آن. اختلاف/ابهام مجوز برخی فایل‌های دیتاست یا دارایی‌های ثالث نیز باید با شرایط فایل و تأیید صاحب حق رفع شود.

**نیازمند تکمیل پیش از انتشار بستهٔ آموزشی تازه:** اجرای ساخت نسخهٔ ۱.۶ و اعتبارسنجی بسته در [Workflow ساخت نسخهٔ ۱.۶](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52146919364) موفق بوده است؛ ولی مرحلهٔ جداگانهٔ انتقال Artifact تولیدشده به مخزن در [Workflow ترویج Artifact](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52147648622) به‌دلیل تنظیم‌نشدن Secret مخزن با نام V1_6_PROMOTION_TOKEN نتوانسته PR انتشار بسازد. این مسئله به معنی ناموفق بودن Build یا اعتبارسنجی بسته نیست؛ برای انتقال خروجی جدید باید Secret محدود به همین مخزن توسط مدیر مخزن تنظیم و فرایند PR انتشار دوباره اجرا شود. نسخه‌های موجود در مخزن همچنان از مسیرهای لینک‌شدهٔ بخش بستهٔ آموزشی قابل دسترسی‌اند.

**نیازمند شواهد میدانی و Production:** آزمون در سایت صنعتی مستقل یا بستر HIL مستقل، تأیید Ground Truth میدانی، KMS/HSM/Vault، IdP/MFA واقعی، گواهی و ACL تجهیزات و Broker، HA/Failover، Backup/DR، SIEM/WORM، آزمون سخت‌افزار و سنجش منابع GPU/Edge. وجود کد و موفقیت CI به‌تنهایی اثبات استقرار Production نیست.

وضعیت لحظه‌ای تست‌ها از [GitHub Actions شاخهٔ main](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions?query=branch%3Amain) قابل مشاهده است؛ Badgeها و نتایج Actions را برای وضعیت جاری بررسی کنید، نه Snapshot تاریخی این README.


## مرز علمی و محدودیت ادعا

داده‌ها و تصاویر نمونه‌ای که با شبیه‌ساز ساخته می‌شوند **مصنوعی و آموزشی** هستند؛ آن‌ها را نباید اندازه‌گیری میدانی یا Benchmark صنعتی تلقی کرد. فرمان پروژه مرجع از یک Baseline آماری تک‌متغیره استفاده می‌کند و به‌تنهایی یک طبقه‌بند شش‌کلاسه یا مدل فیزیکی کامل نیست. قابلیت‌های ML/DL، ارزیابی مستقل، اعتبارسنجی Ground Truth و تعمیم بین دستگاه‌ها/محیط‌ها باید با پروتکل و Dataset مجاز مربوط به همان آزمایش سنجیده شوند.

برای استقرار واقعی، TLS/PKI، IdP، Broker و ACL، مدیریت کلید، HA/Failover، Backup/DR، ظرفیت و پایش باید در محیط مقصد پیکربندی و آزموده شوند. وجود کد یا تست CI به‌تنهایی به معنای استقرار Production نیست.

## مجوز و استناد

- **License:** GPL-3.0-only — [متن مجوز](LICENSE)
- **Citation:** [CITATION.cff](CITATION.cff)
- **Maintainer:** [Hamid Yarali](https://github.com/HamidYaraliOfficial)


## Final repository and validation status — 27 December 2026

This section supersedes earlier merge-status snapshots in this README and records the final state after the documentation and dependency-maintenance integrations.

### Main-branch integrations

- **PR #39** added direct research-package links, corrected the historical merge record and synchronized the README, technical master document, Persian closeout report and branch audit. It was merged into protected `main` as [`6ff4568aa787b23f0ac0ce2a14a2c86918f6317bbb82683b28af1f3302819ebf`](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/commit/6ff4568aa787b23f0ac0ce2a14a2c86918f6317bbb82683b28af1f3302819ebf).
- **PR #40** consolidated and validated the three outstanding dependency updates. It updated `actions/dependency-review-action` to v5.0.1 and the v1.4/v1.5/v1.6 release-builder development pins to `numpy==2.5.5` and `matplotlib==3.11.2`. It was merged as [`03d78d33e50ce9d0e4dd5bd2bbf6024de5181c6a464d378fee4fa741e777ce96`](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/commit/03d78d33e50ce9d0e4dd5bd2bbf6024de5181c6a464d378fee4fa741e777ce96).
- Dependabot PRs [#35](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/35), [#36](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/36) and [#37](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/37) were closed as superseded after their patches were included in PR #40.

The verified `refs/heads/main` target is the PR #40 merge commit `03d78d33e50ce9d0e4dd5bd2bbf6024de5181c6a464d378fee4fa741e777ce96`.

### Post-merge validation on the exact main commit

All **7 workflows / 16 jobs** completed successfully on the exact main commit above:

| Workflow | Jobs | Result |
|---|---:|---|
| Python CI, including Python 3.11/3.12 and Redis/API/PostgreSQL/TimescaleDB/MQTT integration | 7 | Passed |
| Clean OS acceptance: Windows and Ubuntu, Python 3.11 and 3.12 | 4 | Passed |
| Gitleaks full-history scan | 1 | Passed |
| Release-builder package v1.4 | 1 | Passed |
| Release-builder package v1.5 | 1 | Passed |
| Release v1.6 validation, including output/visual/RTL/checksum gates | 1 | Passed |
| Release-builder package v1.6 | 1 | Passed |
| **Total** | **16** | **16 passed, 0 failed** |

Direct run records:
- [Python CI — 52156100604](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100604)
- [Clean OS — 52156100616](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100616)
- [Gitleaks — 52156100650](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100650)
- [Build v1.4 — 52156100686](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100686)
- [Build v1.5 — 52156100638](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100638)
- [Validate v1.6 — 52156100617](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100617)
- [Build v1.6 — 52156100712](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/52156100712)

The same dependency update set passed its PR checks before merge (PR #40: 15/15 jobs). The post-merge results above are the separate validation triggered by the resulting main commit.

### Remaining external and governance gates

The repository documentation, research assets and automated validation are consolidated in `main`. CI success is not a substitute for the following external approvals and deployment evidence:

- Author confirmation of names/order, affiliations, CRediT contributions, corresponding-author contact, funding/conflict declarations and final manuscript approval.
- Selection of the target journal and application of its submission template.
- Resolution of dataset and third-party asset rights, including the HAI license-metadata discrepancy and file-level terms for redistributed datasets.
- Public/repository promotion of the v1.6 artifact still requires the repository secret `V1_6_PROMOTION_TOKEN`; successful build and validation alone do not claim publication.
- Production deployment still requires organization-controlled KMS/HSM or Vault, real IdP/MFA, broker certificates/ACLs, HA/DR, SIEM/WORM, backup/restore and independent HIL/field validation.
- Branch history integration does not itself delete Git branch references. The repository still has non-main refs that require a separate administrative cleanup review; no branch deletion is claimed here.

For the manuscript, Persian translation/summary, result tables and figure gallery, use the direct links in the [research access table near the top of this README](#research-manuscript-and-reproducibility-package) and the dedicated [research results section](#research-completion-and-results).
