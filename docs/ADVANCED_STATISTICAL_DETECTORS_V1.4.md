# تکمیلات آماری برای تشخیص تمامیت داده حسگر — نسخه ۱٫۴

## پیاده‌سازی
ماژول advanced_detectors.py پنج baseline مستقل ارائه می‌کند.

### EWMA
برای نمونه x_t، حالت هموارشده با وزن alpha محاسبه می‌شود. Score هر نمونه نسبت به حالت قبل از update است تا داده جاری انحراف خود را پنهان نکند. مقیاس از Median/MAD مرجع استخراج می‌شود. این روش برای انحراف‌های تجمعی/تدریجی مناسب است؛ انتخاب alpha و حد باید با Train/Calibration صورت گیرد.

### CUSUM دوطرفه
دو انباشت مثبت و منفی، تغییر کوچک اما پایدار را جمع می‌کنند. Reference center/scale باید از بخش مرجع سالم بیاید. Drift و threshold روی Test تنظیم نشوند.

### IQR
مرزهای Q1 و Q3 می‌توانند از reference_values مستقل محاسبه شوند. استفاده از داده آزمون برای کالیبراسیون مجاز نیست.

### Stuck-at
پنجره لغزان، دامنه سیگنال و طول run را می‌سنجد. فرایند پایدار طبیعی هم ممکن است خروجی ثابت بدهد؛ context و sensor redundancy لازم است.

### Vote fusion
رأی دودویی چند Detector با حداقل تعداد رأی ترکیب می‌شود. این روش probabilistic ensemble یا calibration نیست.

## نمونه استفاده
python
from iot_sensor_integrity.detection.advanced_detectors import (
    ewma_detector, cusum_detector, iqr_detector, stuck_at_detector,
    fuse_binary_votes,
)
ewma = ewma_detector(values, reference_values=clean_reference)
cusum = cusum_detector(values, reference_values=clean_reference)
iqr = iqr_detector(values, reference_values=clean_reference)
freeze = stuck_at_detector(values, window=12, min_run=10)
combined = fuse_binary_votes(
    {"ewma": ewma["alarm"], "cusum": cusum["alarm"],
     "iqr": iqr["alarm"], "freeze": freeze}, min_votes=2
)

## محدودیت
این baselineها ادعای عملکرد یا benchmark ندارند. SPC، threshold calibration، event correlation، false alarms/time و cross-domain evaluation هنوز باید تکمیل شوند.
