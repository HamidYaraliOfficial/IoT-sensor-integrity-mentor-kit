<div dir="rtl" align="right">

# ۱۰-D | رانش تدریجی (Gradual Drift)

## تعریف
در رانش تدریجی مقدار گزارش‌شده به‌تدریج از مقدار یا رفتار مورد انتظار فاصله می‌گیرد. این رفتار می‌تواند ناشی از Calibration Drift، فرسودگی، تغییر فرایند یا دستکاری برنامه‌ریزی‌شده باشد. تشخیص باید علت و زمینه را از هم تفکیک کند.

## مدل‌های ریاضی
**Linear Drift**

[
x'_t = x_t + eta(t-t_s), quad t_s le t le t_e
]

**Nonlinear Drift**

[
x'_t = x_t + a(t-t_s)^p
]

در آن (eta)، (a) و (p) پارامتر شدت و شکل انحراف‌اند.

## مدل تهدید
- دارایی: دقت بلندمدت و اعتبار تصمیم.
- توانایی: تغییر تدریجی داده برای عبور از آستانه‌های نقطه‌ای.
- هدف: ایجاد خطای آرام و کم‌نمایان به جای جهش آشکار.
- اثر: انحراف تدریجی تصمیم کنترلی و نادیده‌ماندن هشدارهای ساده.

## نشانه‌ها
- تغییر میانگین پنجره‌ای نسبت به Baseline.
- Residual با روند غیرصفر.
- CUSUM تجمعی.
- EWMA با انحراف ماندگار.
- افت سازگاری چندحسگری یا مدل فیزیکی.

## تمایز از تغییر طبیعی
تغییر فصل، Setpoint، بار تولید، کالیبراسیون و پیرشدن حسگر می‌توانند Drift واقعی ایجاد کنند. باید Operating Mode و سابقه Calibration ثبت شود. یک مدل واحد برای همه فصل‌ها و Modeها معمولاً مناسب نیست.

## شبیه‌سازی
```python
from iot_sensor_integrity.simulation import generate_sensor_data
from iot_sensor_integrity.attacks import apply_attack

clean = generate_sensor_data(samples=1000, seed=31)
drifted = apply_attack(
    clean, "gradual_drift",
    sensor_id="temperature-01",
    start=300, duration=100,
    intensity=4.0, seed=31,
    event_id="demo-drift-001",
)
```

## الگوریتم‌های مناسب
- EWMA: میانگین متحرک نمایی برای حساسیت به تغییرات ماندگار.
- CUSUM: جمع انحرافات کوچک برای کشف تغییر متوسط.
- Linear Regression روی پنجره و بررسی شیب.
- Change Point Detection و Residual Analysis.
- مدل‌های Online و Concept Drift فقط در فاز پیشرفته.

## CUSUM مفهومی
[
S_t = max(0, S_{t-1} + r_t - k)
]

در آن (r_t) باقیمانده نرمال‌شده و (k) پارامتر مرجع است. هشدار زمانی فعال می‌شود که (S_t > h). انتخاب (k) و (h) باید با داده سالم و هدف نرخ هشدار کاذب کالیبره شود.

## برچسب و ارزیابی
شروع و پایان Drift باید روی سطح رخداد ثبت شود. Event Recall و Detection Delay اهمیت زیادی دارند؛ مدلی که در پایان Drift متوجه می‌شود، از نظر تأخیر ممکن است نامناسب باشد، حتی اگر Point Recall بالا به دست آورد.

## محدودیت‌ها
- Drift طبیعی و حمله می‌توانند از نظر آماری شبیه باشند.
- نشت Train/Test با پنجره‌های هم‌پوشان عملکرد را مصنوعی بالا می‌برد.
- Baseline باید با Mode و فصل سازگار شود.

## تمرین
شدت و طول Drift را تغییر دهید. Z-score نقطه‌ای، EWMA و CUSUM را با نرخ False Alarm یکسان مقایسه کنید.

</div>