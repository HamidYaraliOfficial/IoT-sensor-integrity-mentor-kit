<div dir="rtl" align="right">

# راهنمای پژوهش و انتخاب دیتاست — نسخه ۱٫۴

**تاریخ بررسی منابع:** ۲۰ دسامبر ۲۰۲۶

## ۱. ابتدا نوع داده را درست تشخیص دهید

برای مسئله «دستکاری و جعل داده حسگر» سه گروه داده را نباید با هم اشتباه گرفت:

1. **Process historian / sensor telemetry:** مقادیر حسگر و عملگر، زمان رخداد و برچسب رفتار فرایند. این گروه برای FDI، drift، freeze و ناسازگاری فرایندی مناسب‌تر است؛ به شرط آنکه نسخه و معنای label مشخص باشد.
2. **Network traffic / protocol telemetry:** PCAP، flow، پروتکل و alert. این گروه برای حمله به کانال ارتباطی و IDS شبکه مفید است؛ اما به‌تنهایی ground truth تغییر مقدار حسگر را فراهم نمی‌کند.
3. **System/host telemetry:** log، resource و endpoint event. این داده به امنیت سیستم میزبان کمک می‌کند و معادل اندازه‌گیری فیزیکی حسگر نیست.

## ۲. مجموعه‌داده‌های اصلی و تناسب آن‌ها

| مجموعه | مشخصات رسمی/منتشرشده | کاربرد معتبر در این پروژه | محدودیت |
|---|---|---|---|
| SWaT | iTrust برای نسخه SWaT.A1 (دسامبر ۲۰۱۵) ۱۱ روز عملیات پیوسته، ۵۱ مقدار حسگر/عملگر و ۴۱ سناریوی حمله را توصیف می‌کند. | داده فرایندی چندمتغیره برای تحلیل رفتار فرایند و برخی سناریوهای دستکاری. | باید label و شرح هر سناریو به نوع حمله نگاشت شود؛ برچسب abnormal خودبه‌خود FDI/Replay نیست. |
| WaDi | iTrust برای WaDi.A1 شانزده روز عملیات، ۱۲۳ حسگر/عملگر و ۱۵ سناریوی حمله را گزارش می‌کند. | تحلیل وابستگی‌های چندحسگری و فرایند توزیع آب. | نسخه‌های اصلاحی و رفتار ناپایدار برخی بازه‌ها باید بررسی شوند. |
| HAI / HAIEnd | HIL-based augmented ICS testbed با فرایندهای توربین بخار، بویلر و ذخیره‌سازی آبی؛ نسخه‌های مختلف و سناریوهای حمله دارد. | تحلیل رفتار فرایندی و حملات ICS با متغیرهای چندگانه. | مدل شبیه‌سازی HIL و سناریوهای محدود testbed معادل تمام صنعت نیستند. |
| Edge-IIoTset | testbed IoT/IIoT با دستگاه‌ها، حسگرها، پروتکل‌ها و حملات امنیت ارتباطات. | IDS شبکه و امنیت IoT؛ بخشی از تحلیل cross-layer. | صرف وجود سنسور در testbed، آن را دیتاست حمله مستقیم به مقدار historian نمی‌کند. |
| ICS-ADD | مقاله ۲۰۲۴ آن را مجموعه raw network traffic در محیط ICS به همراه خروجی ابزارهای مانیتورینگ معرفی می‌کند. | آزمون تشخیص تهدید شبکه/ICS. | برای برچسب‌گذاری جعل مقدار حسگر مناسب مستقیم نیست. |
| TON_IoT / BATADAL / TEP | مجموعه‌هایی برای telemetry، امنیت IoT یا فرایند صنعتی با ساختار و label وابسته به نسخه. | منبع تکمیلی پس از بررسی Data Card و mapping دقیق label. | هیچ نسخه‌ای بدون بررسی منشأ، مجوز، timestamp، label و ستون‌ها وارد benchmark نشود. |

## ۳. دسترسی، نسخه و مجوز

صفحه رسمی iTrust مجموعه‌های SWaT و WaDi را در مسیر درخواست Dataset و با Terms of Usage عرضه می‌کند؛ دریافت فایل خام را نباید معادل دسترسی آزاد بدون شرط فرض کرد. صفحه خلاصه iTrust، نسخه‌های جدیدتر SWaT را نیز فهرست می‌کند؛ قبل از انتخاب benchmark، نسخه موجود در زمان دریافت بررسی شود. 

- iTrust Dataset overview: https://www.sutd.edu.sg/itrust/itrust-labs/datasets
- SWaT: https://www.sutd.edu.sg/itrust/itrust-labs/datasets/dataset-characteristics/swat/
- WaDi: https://www.sutd.edu.sg/itrust/itrust-labs/datasets/dataset-characteristics/wadi/
- HAI repository: https://github.com/icsdataset/hai

## ۴. مقاله‌ها و مراجع قابل استناد

1. Ferrag, M. A., Friha, O., Hamouda, D., Maglaras, L., & Janicke, H. (2022). *Edge-IIoTset: A New Comprehensive Realistic Cyber Security Dataset of IoT and IIoT Applications for Centralized and Federated Learning*. IEEE Access, 10, 40281–40306. DOI: `10.1109/ACCESS.2022.3165809`.
2. *Industrial Control System-Anomaly Detection Dataset (ICS-ADD) for Cyber-Physical Security Monitoring in Smart Industry Environments*. IEEE Access, 12 (2024), 64140–64149. DOI: `10.1109/ACCESS.2024.3395991`.
3. Xing, W., & Shen, J. (2024). *Security Control of Cyber–Physical Systems under Cyber Attacks: A Survey*. Sensors, 24(12), 3815. DOI: `10.3390/s24123815`.
4. HAI dataset maintainers. *HIL-based Augmented ICS (HAI) Security Dataset*. Repository: https://github.com/icsdataset/hai.
5. iTrust, SUTD. *SWaT and WaDi Dataset Characteristics and Terms of Usage*. Official pages linked above.

## ۵. پروتکل پیشنهادی برای پذیرش دیتاست

- قبل از دریافت داده، هدف تشخیص را مشخص کنید: process-value integrity یا network intrusion.
- License، Terms of Usage، نسخه، تاریخ دریافت و hash را ثبت کنید.
- Point-Level و Event-Level labels را جدا نگه دارید.
- تمام ستون‌های ground truth (`label`, `attack_type`, `attack_event_id`, `original_value`) از ورودی مدل خارج باشند.
- برای هر مدل، split متناسب با ادعای تعمیم انتخاب کنید: زمان آینده، دستگاه جدید یا رخداد جدید.
- preprocessing و threshold فقط روی Train/Validation تنظیم شوند.
- داده واقعی و مصنوعی در فایل، نمودار، متن و جدول نتایج از هم تفکیک شوند.
- داده شبکه به‌عنوان داده جعل مقدار حسگر معرفی نشود.

## ۶. خط قرمز گزارش علمی

نمودارهای نسخه ۱٫۴ در صورت عدم وجود برچسب «واقعی» یا منبع benchmark، صرفاً نمونه‌های مصنوعی آموزشی‌اند. هر عدد عملکرد باید به dataset/version، split، seed، commit، model version، config و artifact نتیجه قابل بازتولید متصل باشد.