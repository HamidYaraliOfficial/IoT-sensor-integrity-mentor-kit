<div dir="rtl" align="right">

# پروتکل طراحی آزمایش و ارزیابی

## ۱. هدف

ارزیابی باید نشان دهد سامانه چه نوع دستکاری را روی کدام حسگر، با چه تأخیری و با چه میزان هشدار اشتباه تشخیص می‌دهد. یک امتیاز Accuracy به‌تنهایی کفایت نمی‌کند.

## ۲. طراحی آزمایش

برای هر آزمایش این فراداده ثبت شود:

- Experiment ID
- Dataset ID و Version
- Generator Version و Random Seed
- Scenario Configuration
- Model Name و Version
- Feature Set
- Preprocessing Configuration
- Train / Validation / Test Strategy
- نوع حمله و حسگرهای متأثر
- زمان اجرا، منابع پردازشی و نتیجه

## ۳. جلوگیری از Data Leakage

بسته به سؤال پژوهش از یکی یا چند روش زیر استفاده کنید:

- **Temporal Split:** آموزش بر بازه گذشته و آزمون بر بازه زمانی آینده.
- **Device-Based Split:** دستگاه آزمون در آموزش دیده نشده باشد.
- **Scenario-Based Split:** سناریوها بین Train و Test جدا باشند.
- **Event-Based Split:** نمونه‌های یک رخداد واحد در دو بخش قرار نگیرند.
- **Group Split:** تمام پنجره‌های مشتق‌شده از یک گروه در یک بخش بمانند.

اگر پنجره‌های هم‌پوشان یا نمونه‌های بسیار مشابه یک رخداد بین آموزش و آزمون تقسیم شوند، برآورد عملکرد می‌تواند بیش از حد خوش‌بینانه شود.

## ۴. معیارهای Point-Level

برای TP، FP، TN و FN:

```text
Precision = TP / (TP + FP)
Recall    = TP / (TP + FN)
F1        = 2 * Precision * Recall / (Precision + Recall)
FPR       = FP / (FP + TN)
```

تعریف هر معیار باید در کد گزارش، با قرارداد رفتار در مخرج صفر، یکسان باشد. در داده نامتوازن، Macro-F1، PR-AUC و نرخ خطای مثبت باید در کنار Accuracy گزارش شوند.

## ۵. معیارهای Event-Level

- Event Precision و Event Recall
- Detection Delay = زمان اولین هشدار معتبر منهای زمان شروع رخداد
- False Alarms per Time Unit
- Correct Sensor Identification
- Correct Attack-Type Identification
- Event Boundary Error

قانون تطبیق هشدار با رخداد (مثلاً Overlap یا Tolerance Window) باید قبل از آزمایش تعریف شود؛ پس از دیدن نتیجه نباید عوض شود.

## ۶. Baseline و مدل‌ها

حداقل یک Rule-Based یا Threshold Baseline و یک روش آماری قابل توضیح ارائه شود. مدل‌های Classical ML و DL تنها در صورت تناسب با مقدار داده، کیفیت Label، هزینه و نیاز تفسیرپذیری اضافه شوند. تمام مدل‌ها باید از Split یکسان و داده ورودی یکسان استفاده کنند، مگر اختلافی که صریحاً توجیه شده باشد.

## ۷. گزارش‌دهی

برای هر آزمایش:
1. هدف و فرضیه
2. مشخصات داده و سناریو
3. تنظیمات و Seed
4. روش Split
5. نتایج Point-Level
6. نتایج Event-Level
7. زمان آموزش/Inference
8. نمودار Confusion Matrix و PR Curve در صورت مناسب بودن
9. خطاهای نمونه و False Alarm
10. نقاط قوت، محدودیت و تهدیدهای اعتبار

**اصل گزارش:** هیچ عددی پیش از اجرای واقعی آزمون به‌عنوان نتیجه مدل نوشته نمی‌شود. مثال‌های آموزشی باید با Sample یا Illustrative مشخص شوند.

</div>
