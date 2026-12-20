<div dir="rtl" align="right">

# مجموعه جامع یکپارچگی داده حسگرهای اینترنت اشیا

**Intelligent IoT Sensor Data Integrity, Tampering Detection & Mentor Training Platform**

تهیه‌کننده و مدرس: **حمید یارعلی**

این مخزن یک بسته آموزشی، پژوهشی و نرم‌افزاری برای طراحی، شبیه‌سازی و ارزیابی روش‌های کشف دستکاری و جعل داده‌های حسگرهای IoT است. تمرکز پروژه بر **اصالت، صحت، یکپارچگی و اعتمادپذیری داده حسگر** است؛ نه تشخیص نفوذ شبکه به‌صورت عمومی.

> **وضعیت توسعه:** نسخه آغازین مهندسی. وضعیت هر قابلیت در [PROGRESS.md](PROGRESS.md) ثبت می‌شود. هیچ قابلیت یا نتیجه‌ای پیش از آزمون موفق، «تکمیل‌شده و آزموده‌شده» معرفی نمی‌شود.

## شروع سریع

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest -q
```

تولید دیتاست مصنوعی با پنج نوع حسگر و شش خانواده حمله:

```bash
iot-integrity dataset --samples-per-sensor 1000 --seed 42 --level 1
```

تولید داده سالم یا یک حمله منفرد:

```bash
iot-integrity generate --samples 1000 --seed 42 --attack none
iot-integrity generate --samples 1000 --seed 42 \
  --attack false_data_injection --sensor-id temperature-01 \
  --start 300 --duration 60 --intensity 5
```

ارزیابی Baseline آماری:

```bash
iot-integrity evaluate data/generated/sensor_data.csv \
  --sensor-id temperature-01 --threshold 3.5
```

## نقشه مفهومی پروژه

```mermaid
flowchart RL
 A["حسگرها و داده خام"] --> B["دریافت و اعتبارسنجی"]
 B --> C["پیش‌پردازش و استخراج ویژگی"]
 C --> D["تشخیص آماری و یادگیری ماشین"]
 D --> E["طبقه‌بندی نوع حمله"]
 E --> F["تحلیل رخداد و حسگر متأثر"]
 F --> G["پایگاه داده و هشدار"]
 G --> H["ارزیابی و گزارش"]
```

## شش خانواده دستکاری

| حمله | مفهوم | جزوه مستقل |
|---|---|---|
| False Data Injection | تزریق مقدار جعلی، ثابت یا مقیاس‌شده | [۱۰-A](docs/attacks/10A_false_data_injection_fa.md) |
| Replay Attack | بازفرستادن نمونه معتبر قدیمی | [۱۰-B](docs/attacks/10B_replay_attack_fa.md) |
| Sensor Freezing / Stuck-at | ثابت‌ماندن غیرعادی خروجی حسگر | [۱۰-C](docs/attacks/10C_sensor_freezing_fa.md) |
| Gradual Drift | انحراف تدریجی از رفتار مورد انتظار | [۱۰-D](docs/attacks/10D_gradual_drift_fa.md) |
| Spike Injection | جهش کوتاه یا پایدار غیرعادی | [۱۰-E](docs/attacks/10E_spike_injection_fa.md) |
| Cross-Sensor Inconsistency | ناسازگاری میان حسگرهای مرتبط | [۱۰-F](docs/attacks/10F_cross_sensor_inconsistency_fa.md) |

تمام شبیه‌سازی‌ها فقط روی داده مصنوعی و محیط آفلاین انجام می‌شوند.

## معماری و مستندات

- [ماتریس رسمی الزامات استخراج‌شده از پروپوزال](docs/competition_requirements_analysis.md)
- [برنامه آموزشی ۱۹ ماژولی](docs/curriculum_fa.md)
- [راهنمای معماری سامانه](docs/architecture_fa.md)
- [احراز هویت، اعتبارنامه‌ها و توکن‌ها](docs/SECURITY_AUTHENTICATION_FA.md)
- [واژه‌نامه و فرهنگ داده](docs/data_dictionary_fa.md)
- [راهنمای SQLite/PostgreSQL](docs/database_schema_fa.md)
- [پروتکل طراحی و ارزیابی آزمایش](docs/evaluation_protocol_fa.md)
- [پروفایل دیتاست‌های عمومی](docs/datasets/dataset_profiles_fa.md)
- [چک‌لیست منتور و داوری](docs/mentor_delivery_checklist_fa.md)
- [شروع سریع](QUICKSTART_FA.md)
- [نقشه پیشرفت و اقلام باقی‌مانده](PROGRESS.md)
- [گزارش کنترل کیفیت راست‌چین نسخه ۱٫۰](docs/RTL_QA_REPORT_FA.md)
- [فهرست خروجی‌های نسخه ۱٫۰](docs/deliverables/DELIVERABLES_V1.0_FA.md)

## احراز هویت و مدیریت کلید

در مسیر داده دستگاه، الگوی امضای درخواست **HMAC-SHA256** با شناسه دستگاه/کلید، Timestamp، Nonce و SHA-256 بدنه پیاده‌سازی شده است. کلیدها از متغیر محیطی بارگذاری می‌شوند؛ هیچ Secret واقعی نباید در Git ثبت شود.

این امضا یک **Bearer Token** یا JWT نیست. در نسخه فعلی، صدور/تمدید JWT و ورود کاربران انسانی پیاده‌سازی نشده است. Replay Guard فعلی درون‌حافظه‌ای و تک‌پردازه‌ای است؛ استقرار چند Worker به Replay Store اتمیک مشترک نیاز دارد. همچنین امضای معتبر، درستی فیزیکی اندازه‌گیری حسگر را اثبات نمی‌کند. جزئیات در [سند امنیت](docs/SECURITY_AUTHENTICATION_FA.md) آمده است.

## اصول داده و ارزیابی

- زمان‌ها در UTC و با منطقه زمانی صریح ذخیره می‌شوند.
- برچسب نمونه (Point-Level) از رخداد (Event-Level) جداست.
- نسخه سالم داده در آزمایش حفظ می‌شود؛ دستکاری روی کپی انجام می‌شود.
- ستون‌های Ground Truth مانند `original_value` نباید Feature مدل باشند.
- Split باید زمانی/دستگاهی/سناریویی/رخدادی باشد تا نشت داده رخ ندهد.
- هیچ نتیجه نمونه یا فرضی به‌عنوان نتیجه آزمایش واقعی گزارش نمی‌شود.

## دیتاست‌ها

SWaT، WADI، BATADAL، HAI، TON_IoT، Edge-IIoTset و Tennessee Eastman بررسی اولیه شده‌اند. دیتاست‌های امنیت شبکه به‌جای شواهد جعل مقدار حسگر استفاده نمی‌شوند؛ جزئیات تناسب و محدودیت هرکدام در [راهنمای دیتاست](docs/datasets/dataset_profiles_fa.md) آمده است.

## معیارهای رسمی ارزیابی

بارم‌بندی درج‌شده در دستور مادر شامل ۱۰۰ امتیاز پایه و ۴۰ امتیاز تشویقی است. جزئیات و وضعیت تطبیق با فایل Word پروپوزال در سند تحلیل الزامات ثبت شده است. پیش از نهایی‌سازی رسمی، باید متن Word خط‌به‌خط بازبینی شود.

## مشارکت و گزارش خطا

برای پیشنهاد، خطا یا ابهام در دیتاست، الگوریتم، آموزش و آزمایش، یک Issue با شرح بازتولیدپذیر ایجاد کنید. قبل از انتشار هر تغییر، تست‌ها را اجرا کنید. فایل‌های حجیم یا داده‌های عمومی دارای مجوز نامشخص را در مخزن قرار ندهید.

</div>


## خروجی‌های آموزشی نسخه ۱٫۰

- [فهرست و موجودی فایل‌های PDF/Word/PowerPoint](docs/deliverables/DELIVERABLES_V1.0_FA.md)
- [گزارش QA راست‌چین](docs/RTL_QA_REPORT_FA.md)
- [گزارش پیشرفت و وضعیت انتشار](PROGRESS.md)

بسته نسخه ۱٫۰ شامل ۲۸ PDF، ۲۶ DOCX و ۲ PPTX است. تولید و بررسی محلی انجام شده، اما فایل‌های باینری تا زمان ثبت واقعی در شاخه `main` به‌عنوان فایل‌های GitHub معرفی نمی‌شوند؛ وضعیت آن‌ها در `PROGRESS.md` پیگیری می‌شود.


## بسته حرفه‌ای خروجی نسخه ۱٫۲

- [فهرست رسمی بسته تحویل نسخه ۱٫۲](docs/deliverables/DELIVERABLES_V1.2_FA.md)
- [متن کامل سخنرانی ۱۶ اسلایدی منتور](docs/deliverables/SPEAKER_SCRIPT_FA_v1.2.md)
- [گزارش QA نسخه ۱٫۲](docs/deliverables/RTL_QA_REPORT_FA_v1.2.md)
- [Manifest فایل‌ها و کنترل‌های RTL](docs/deliverables/ARTIFACT_MANIFEST_FA_v1.2.json)

بسته تحویل محلی شامل ۲۹ PDF، ۲۷ DOCX، دو PPTX، چهار پیش‌نمایش و سه فایل Markdown (در مجموع ۶۵ عضو) است. فایل‌های اصلی این نسخه شامل کتابچه ۱۵ صفحه‌ای، ارائه ۱۶ اسلایدی، متن سخنرانی ۷ صفحه‌ای و ارائه ۲۰ اسلایدی ۱۹ ماژول است.

**وضعیت انتشار باینری:** فایل‌های PDF/DOCX/PPTX در محیط تولید ساخته و کنترل شده‌اند؛ اما تا زمانی که فایل‌های واقعی در شاخه main دیده نشوند، آن‌ها را در GitHub بارگذاری‌شده معرفی نمی‌کنیم. وضعیت دقیق در PROGRESS.md ثبت شده است.


## راهنمای بارگذاری تمام فایل‌های باینری نسخه ۱٫۲

- [راهنمای انتقال باینری‌ها به GitHub](docs/deliverables/BINARY_UPLOAD_GUIDE_FA_v1.2.md)
- [اسکریپت انتقال Windows PowerShell](docs/deliverables/UPLOAD_TO_GITHUB_v1.2.ps1)
