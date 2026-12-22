# Sensor Trust Score — نسخه ۱٫۴

## هدف
این شاخص چند نشانه اعتماد را خلاصه می‌کند. خروجی عددی بین صفر و یک احتمال صحت فیزیکی اندازه‌گیری نیست و نباید confidence کالیبره‌شده یا تضمین integrity معرفی شود.

## مؤلفه‌ها و وزن‌های پیش‌فرض
| مؤلفه | وزن | ورودی |
|---|---:|---|
| Authenticity | ۰٫۲۵ | موفقیت اعتبارسنجی HMAC/احراز پیام |
| Freshness | ۰٫۲۰ | سن پیام نسبت به حداکثر سن مجاز |
| Signal Quality | ۰٫۱۵ | سنجه کیفیت سیگنال در بازه [۰،۱] |
| Physical Consistency | ۰٫۲۵ | سازگاری با قید/حسگرهای مرجع در بازه [۰،۱] |
| Historical Reliability | ۰٫۱۵ | قابلیت اتکای سابقه حسگر در بازه [۰،۱] |

تازگی به‌شکل خطی تعریف می‌شود: freshness=max(0, 1-age/max_age). امتیاز ترکیبی، مجموع وزن‌دار مؤلفه‌ها تقسیم بر مجموع وزن‌هاست. شکست احراز اصالت hard veto است و score را صفر می‌کند.

## نمونه استفاده
from iot_sensor_integrity.detection.trust_score import compute_sensor_trust_score
result = compute_sensor_trust_score(
    message_authentic=True, age_seconds=2, max_age_seconds=30,
    signal_quality=0.95, physical_consistency=0.90, history_reliability=0.85,
)

## محدودیت و احتیاط
وزن‌های پیش‌فرض heuristic هستند؛ calibration صنعتی ندارند. Physical Consistency باید از قید فیزیکی معتبر یا روش مستقل محاسبه شود، نه correlation صرف. Historical Reliability نباید از label آینده یا Test استخراج شود. sensitivity analysis و calibration برای پژوهش لازم‌اند.

## افزوده نسخه ۱٫۵ — کالیبراسیون جدا از شاخص heuristic

پیاده‌سازی پایه و قرارداد وزن‌های پیش‌فرض این سند تغییر نکرده است؛ `compute_sensor_trust_score()` همچنان یک شاخص heuristic است و به‌تنهایی احتمال نیست.

برای داده‌ای که Label مستقل و مجاز دارد، یک Policy کالیبره‌شدهٔ جدا اضافه شده است:
- وزن چهار مؤلفه غیر از Authentication فقط از Weight-Fit Split انتخاب می‌شود.
- نگاشت احتمالاتی Platt فقط از Calibration Split می‌آید.
- آستانه پذیرش فقط با Operating Split و قیود False-Accept/Trusted Recall انتخاب می‌شود.
- Holdout مستقل برای Brier، Log Loss، ECE، MCE و معیارهای تصمیم استفاده می‌شود.
- شناسه گروه حسگر/دستگاه/Session باید میان هر چهار Split جدا باشد.
- Authentication failure بدون استثناء Hard Veto باقی می‌ماند.

API در `iot_sensor_integrity.detection.trust_calibration` قرار دارد و از Package `iot_sensor_integrity.detection` نیز Export می‌شود. راهنمای اجرایی، قرارداد Label، نمونه استفاده و محدودیت ادعا در [راهنمای کالیبراسیون گروه‌محور Sensor Trust](SENSOR_TRUST_CALIBRATION_FA.md) آمده است.

این مرحله یک قابلیت نرم‌افزاری قابل‌آزمون است. تا زمان اجرای داده واقعی دارای مجوز، Ground Truth مستقل و Holdout میدانی، احتمال کالیبره‌شده فقط نسبت به Label عملیاتی ورودی معنا دارد و نباید احتمال صحت فیزیکی حسگر یا Calibration صنعتی معرفی شود.

