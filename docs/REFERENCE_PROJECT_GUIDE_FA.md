<div dir="rtl" align="right">

# راهنمای پروژه مرجع قابل ارائه

**سناریو:** پایش مخزن صنعتی فرضی با پنج خانواده حسگر  
**تهیه‌کننده:** حمید یارعلی  
**وضعیت داده:** مصنوعی و آموزشی؛ نه اندازه‌گیری میدانی

## ۱. مسئله و دامنه

نمونه فرض می‌کند دما، فشار، رطوبت، نرخ جریان و سطح مایع از یک فرایند آموزشی دریافت می‌شوند. هدف، تشخیص نمونه‌های نامتعارف و ارزیابی رخدادهای شبیه‌سازی‌شده است. روابط میان سیگنال‌ها تقریبی‌اند و معادلات Plant واقعی نیستند.

## ۲. اجرای کامل

~~~bash
python -m pip install -e ".[dev]"
iot-integrity reference-project --samples-per-sensor 1000 --calibration-samples 150 --seed 42 --level 1 --threshold 3.5 --output-dir artifacts/reference_project
~~~

## ۳. گردش اجرایی

~~~mermaid
flowchart TD
 A["Synthetic sensor generator"] --> B["Six offline attack scenarios"]
 B --> C["CSV + dataset metadata"]
 C --> D["Per-sensor normal calibration"]
 D --> E["Reference-window Robust Z-score"]
 E --> F["Independent predictions"]
 F --> G["Point-Level metrics"]
 F --> H["Event-Level interval matching"]
 C --> I["SQLite storage"]
 G --> J["JSON experiment report"]
 H --> J
 I --> J
~~~

پنجره کالیبراسیون با تعداد نمونه مشخص از ابتدای جریان هر حسگر انتخاب می‌شود. Dataset Builder حمله‌ها را در بخش‌های بعدی جریان قرار می‌دهد و برنامه مرز را قبل از اجرا کنترل می‌کند. Label یا Attack Type به Detector داده نمی‌شود؛ Label فقط بعد از پیش‌بینی برای ارزیابی و ذخیره‌سازی استفاده می‌شود.

## ۴. روش تشخیص

Detector مرجع از Median و Median Absolute Deviation پنجره سالم استفاده می‌کند:

[
z_r(x)=0.67448975rac{x-operatorname{median}(R)}{operatorname{MAD}(R)}
]

R پنجره کالیبراسیون و x مشاهده ارزیابی است. اگر قدرمطلق امتیاز از آستانه عبور کند، پیش‌بینی ناهنجاری فعال می‌شود.

این روش Baseline تک‌متغیره است؛ نه Classifier شش‌کلاسه، نه راهکار عمومی تمام حملات و نه مدل فیزیکی. Replay می‌تواند مقدار عددی معقولی داشته باشد و با این Detector تنها کشف نشود.

## ۵. خروجی‌ها

| فایل | محتوا |
|---|---|
| synthetic_sensor_dataset.csv | داده کامل و Ground Truth آموزشی |
| dataset_metadata.json | Dataset ID، Seed، حملات، نسخه Generator و SHA-256 |
| detector_predictions.csv | Prediction و Score روی بخش ارزیابی |
| evaluation_report.json | معیار Point-Level و Event-Level، روش و محدودیت‌ها |
| reference_project.sqlite3 | جداول دیتابیس و Measurements |

## ۶. تفسیر گزارش

- Point-Level: Precision، Recall، F1، Accuracy و نرخ هشدار کاذب نمونه‌ای.
- Event-Level: تعداد رخداد واقعی/پیش‌بینی‌شده، کشف، Miss، False Alarm، Event-F1 و Detection Delay.
- Database: تعداد رکورد ذخیره‌شده و Health Check.

پیش‌بینی این نمونه نوع حمله را استنتاج نمی‌کند. نوع حمله و شناسه رخداد در CSV به‌عنوان Ground Truth مصنوعی برای ارزیابی موجودند؛ از آن‌ها ادعای Attack Classification واقعی استخراج نکنید. برای امتیاز تشخیص نوع/حسگر/زمان، یک طبقه‌بند و موتور همبستگی مستقل باید توسعه و روی Split بدون Leakage ارزیابی شوند.

## ۷. معیار پذیرش

- [ ] اجرا با Seed و Config ثبت‌شده.
- [ ] پنج Sensor ID و ۵۰۰۰ رکورد در تنظیم پیش‌فرض.
- [ ] شش Attack Event در Metadata.
- [ ] کالیبراسیون پیش از اولین حمله و بدون استفاده از Label.
- [ ] فایل پیش‌بینی مستقل.
- [ ] Point-Level و Event-Level گزارش شده‌اند.
- [ ] SQLite Health Check موفق و تعداد رکوردها با Dataset برابر است.
- [ ] محدودیت‌های Synthetic، Univariate، Replay و Domain Shift در ارائه ذکر شده‌اند.

آزمون CI این گردش در `tests/test_reference_project.py` قرار دارد. خروجی اجرای محلی را با نتایج CI یکی فرض نکنید؛ هر دو باید Artifact و Commit مشخص خود را داشته باشند.

</div>