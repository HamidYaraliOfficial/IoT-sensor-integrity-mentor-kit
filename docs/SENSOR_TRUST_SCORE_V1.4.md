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
