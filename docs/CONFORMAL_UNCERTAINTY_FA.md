<div dir="rtl" align="right">

# عدم‌قطعیت پیش‌بینی با Split Conformal Classification

این ماژول برای مدل‌های چندکلاسه، به‌جای تحویل یک برچسب قطعی، یک مجموعه از کلاس‌های سازگار با سطح خطای هدف تولید می‌کند. آستانه فقط از یک مجموعه Calibration جداگانه محاسبه می‌شود؛ مدل روی آن مجموعه دوباره آموزش نمی‌بیند.

## نمونه

~~~python
from iot_sensor_integrity.evaluation.conformal import (
    fit_split_conformal_classifier,
    predict_conformal_sets,
    conformal_classification_metrics,
)

# این احتمال‌ها باید از مدلی بیایند که فقط روی Training آموزش دیده است.
calibration = fit_split_conformal_classifier(
    calibration_probabilities,
    calibration_labels,
    alpha=0.10,
)
prediction_sets = predict_conformal_sets(test_probabilities, calibration)
report = conformal_classification_metrics(test_labels, prediction_sets)
print(report)
~~~

## روش

برای هر ردیف Calibration، عدم‌انطباق برابر است با 1 منهای احتمال کلاس واقعی. سپس آماره ترتیبی محافظه‌کارانه با اندیس ceil((n+1)(1-alpha)) انتخاب می‌شود. مجموعه پیش‌بینی شامل تمام کلاس‌هایی است که 1-p آن‌ها از آستانه کالیبراسیون بیشتر نیست.

## سنجه‌های گزارش

- empirical_coverage: نسبت نمونه‌هایی که کلاس واقعی داخل مجموعه پیش‌بینی قرار گرفته است.
- average_set_size: متوسط تعداد کلاس‌های داخل مجموعه؛ مجموعه کوچک‌تر معمولاً تصمیم دقیق‌تری می‌دهد.
- singleton_rate: سهم مجموعه‌های تک‌عضوی؛ مناسب زمانی که تصمیم قطعی‌تر است.
- empty_set_rate: سهم مجموعه‌های خالی؛ برای این روش و آستانه معتبر معمولاً صفر است.

## فرض‌ها و محدودیت‌ها

1. Calibration و Test باید exchangeable باشند؛ تغییر دامنه، تغییر رژیم عملیاتی و drift می‌تواند پوشش را کاهش دهد.
2. سطح alpha تضمین حاشیه‌ای تحت فرض exchangeability است، نه تضمین جداگانه برای هر حسگر، هر کلاس یا هر نوع حمله.
3. احتمال‌های ورودی باید از مدل آموزش‌دیده و ترجیحاً کالیبره‌شده بیایند؛ این تابع خود مدل را کالیبره نمی‌کند.
4. مجموعه Calibration باید از Training جدا باشد؛ Test برای انتخاب alpha یا مدل مصرف نشود.
5. این نسخه فقط classification چندکلاسه با شناسه کلاس عددی صفرمبنا را پشتیبانی می‌کند؛ regression conformal و class-conditional conformal در این مرحله پیاده‌سازی نشده‌اند.

این ماژول یک baseline عدم‌قطعیت با تضمین محدود به فرض‌های بیان‌شده است؛ جایگزین ارزیابی تحت drift، adversarial shift یا بررسی ایمنی فرایندی نیست.

</div>
