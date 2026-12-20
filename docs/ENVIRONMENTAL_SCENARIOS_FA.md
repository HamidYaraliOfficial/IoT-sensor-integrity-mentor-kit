<div dir="rtl" align="right">

# سناریوساز محیطی و خرابی حسگر

مولد داده اکنون یک پروفایل محیطی قابل‌تنظیم می‌پذیرد. هدف، جدا کردن تغییرات مشروع محیط/فرایند و خرابی‌های عملیاتی حسگر از دستکاری خصمانه است. این تمایز در Ground Truth حفظ می‌شود: تغییر محیطی یا خرابی حسگر به‌تنهایی برچسب حمله نمی‌گیرد.

## مثال

```python
from iot_sensor_integrity.simulation import (
    EnvironmentalProfile,
    build_synthetic_dataset,
)

profile = EnvironmentalProfile(
    ambient_temperature_offset_c=5.0,
    ambient_humidity_offset_pct=10.0,
    noise_scale=1.8,
    regime_change_index=500,
    regime_load_delta=0.15,
    fault_sensor_type="pressure",
    fault_mode="drift",
    fault_start_index=700,
    fault_duration=100,
    fault_intensity=8.0,
)

data, metadata = build_synthetic_dataset(
    samples_per_sensor=1_000,
    seed=42,
    level=2,
    environment=profile,
)
print(metadata["environment_profile"])
```

## پارامترهای محیط

| پارامتر | کاربرد |
|---|---|
| ambient_temperature_offset_c | شیفت دمای محیط روی کانال temperature |
| ambient_humidity_offset_pct | شیفت رطوبت محیط روی کانال humidity |
| process_load_scale | مقیاس بار فرایندی در کل بازه |
| noise_scale | ضریب نویز تصادفی هر حسگر |
| regime_change_index | اندیس شروع تغییر رژیم |
| regime_load_delta | تغییر افزایشی بار از شروع رژیم جدید |

## مدل خرابی حسگر

یک خرابی را می‌توان برای یک نوع حسگر و یک پنجره زمانی مشخص تعریف کرد:

- dropout: مقدارهای پنجره به NaN تبدیل می‌شوند.
- stuck: مقدار روی آخرین قرائت پیش از خرابی ثابت می‌ماند.
- bias: یک offset ثابت به مقدارهای پنجره اضافه می‌شود.
- drift: bias خطی و افزایشی در طول پنجره اعمال می‌شود.

پارامترهای مرتبط: fault_sensor_type، fault_mode، fault_start_index، fault_duration و fault_intensity. نوع حسگر باید در مجموعه حسگرهای انتخاب‌شده وجود داشته باشد.

## تفکیک Ground Truth

پروفایل محیطی یا خرابی عملیاتی، ستون label را صفر و attack_type را normal نگه می‌دارد. اگر آزمون به یک حمله نیاز دارد، باید جداگانه با attacks.apply_attack اعمال شود. این جداسازی برای سنجش false positive در حضور تغییرات محیطی لازم است.

## تکرارپذیری و محدودیت

Seed ثابت، پروفایل و تعداد نمونه ثابت باید خروجی یکسان ایجاد کنند. تنظیمات کامل پروفایل در metadata ثبت می‌شود. روابط فیزیکی این مولد تقریبی و آموزشی هستند؛ این داده‌ها جایگزین اندازه‌گیری plant واقعی، کالیبراسیون آزمایشگاهی یا دیتاست میدانی نیستند.

</div>
