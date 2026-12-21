<div dir="rtl" align="right">

# راهنمای تشخیص مبتنی بر قیود فیزیکی و گراف وابستگی حسگرها

**ماژول:** \`iot_sensor_integrity.detection.physical_constraints\`  
**روش:** Residual Analysis روی روابط خطی نرمال‌شده و صریحاً تأییدشده  
**خروجی:** امتیاز ناسازگاری، Alarm یا Unscored به‌ازای هر قید

## ۱. مرز مسئولیت مهندسی

سامانه هیچ قانون فیزیکی یا رابطهٔ مخزن/کارخانه را حدس نمی‌زند. مهندس فرایند باید روابط معتبر را از P&ID، Datasheet، معادلهٔ موازنه، Operating Manual یا دادهٔ آزمایش‌شده استخراج و تأیید کند. این ماژول فقط همان روابط تأییدشده را اجرا و Residual را اندازه‌گیری می‌کند.

نمونهٔ رابطهٔ عمومی:

\[
z_{\text{temperature}} \approx
b + a \cdot z_{\text{flow}}
\]

در این‌جا \(z\) مقدار استانداردشدهٔ مقاوم نسبت به Calibration سالم است. ضرایب بی‌بُعدند؛ بنابراین رابطه باید در فضای نرمال‌شده تعریف و توسط متخصص فرایند تأیید شود. این فرمول مثال الگوریتم است، نه یک قانون واقعی برای تجهیزات خاص.

## ۲. تعریف قید

\`\`\`python
from iot_sensor_integrity.detection import (
    LinearSensorConstraint,
    PhysicsConstraintMonitor,
)

constraints = [
    LinearSensorConstraint(
        constraint_id="flow_to_temperature",
        target_sensor="temperature",
        source_coefficients={"flow": 1.0},
        intercept=0.0,
        threshold_sigma=4.0,
    ),
    LinearSensorConstraint(
        constraint_id="flow_to_pressure",
        target_sensor="pressure",
        source_coefficients={"flow": 1.0},
        intercept=0.0,
        threshold_sigma=4.0,
    ),
]
\`\`\`

هر قید یک Target، یک یا چند Source، ضرایب، Intercept و حد آستانه دارد. ضرایب و تنظیمات هنگام ساخت قید کپی و immutable می‌شوند؛ تغییر دیکشنری اولیه پس از Fit روی رفتار سامانه اثر نمی‌گذارد.

## ۳. Calibration سالم و هم‌زمان

Calibration باید یک DataFrame عریض، هم‌زمان و با یک ستون برای هر حسگر باشد. سطرهای آن باید از بازه‌ای سالم و عملیاتی انتخاب شوند که رابطهٔ موردنظر در آن معتبر است.

\`\`\`python
monitor = PhysicsConstraintMonitor(
    min_calibration_samples=50,
    scale_floor=1e-6,
).fit(
    calibration_frame,
    constraints,
)
\`\`\`

برای هر حسگر، Median و MAD محاسبه می‌شود؛ اگر MAD صفر/کوچک باشد، IQR و سپس Standard Deviation به‌عنوان fallback استفاده می‌شود. سپس Residual هر قید در تمام سطرهای کامل Calibration محاسبه و با Median/MAD مقاوم کالیبره می‌شود.

اگر تعداد نمونهٔ معتبر هر حسگر یا تعداد ردیف کامل برای هر قید کمتر از حداقل باشد، Fit متوقف می‌شود. Calibration ناقص یا کم‌نمونه به‌عنوان Baseline قابل اعتماد پذیرفته نمی‌شود.

## ۴. گراف وابستگی

هر ضریب غیرصفر یک یال جهت‌دار از Sensor مبدأ به Target ایجاد می‌کند. گراف پس از ساخت قیدها از نظر چرخه بررسی می‌شود؛ روابط چرخه‌ای در این نسخه رد می‌شوند تا وابستگی‌ها مبهم و بازگشتی نباشند.

\`\`\`python
print(monitor.graph_edges)
# (("flow", "pressure"), ("flow", "temperature"))
\`\`\`

این گراف، گراف وابستگی تعریف‌شده توسط مهندس است؛ الگوریتم رابطه‌ها را از داده یاد نمی‌گیرد و ادعای کشف خودکار توپولوژی فیزیکی ندارد.

## ۵. امتیازدهی یک مشاهده

\`\`\`python
results = monitor.score_one({
    "flow": 100.0,
    "temperature": 70.0,
    "pressure": 7.0,
})

for result in results:
    print(
        result.constraint_id,
        result.residual_score,
        result.alarm,
        result.scored,
    )
\`\`\`

Residual استانداردشده از اختلاف مقدار Target و رابطهٔ مورد انتظار محاسبه می‌شود:

\[
r = z_{\text{target}} -
\left(b + \sum_j a_j z_{\text{source},j}\right)
\]

\[
score = \left|\frac{r-\operatorname{median}(r_{\text{cal}})}
{\operatorname{robustScale}(r_{\text{cal}})}\right|
\]

اگر Score از \`threshold_sigma\` بیشتر یا مساوی باشد، قید Alarm می‌دهد. مقدار Alarm فقط ناسازگاری با قید را نشان می‌دهد؛ نوع حمله یا علت فیزیکی را به‌تنهایی مشخص نمی‌کند.

## ۶. Missing و هم‌زمانی داده

اگر هرکدام از Sensorهای لازم برای یک قید Missing باشد، همان قید \`scored=False\` و \`alarm=None\` می‌دهد. یک قید دیگر که همهٔ ورودی‌هایش حاضرند همچنان می‌تواند امتیاز بگیرد. Missing نباید به Normal یا Attack تبدیل شود.

برای \`score_frame\` سطرهای DataFrame باید از نظر زمانی و معنایی هم‌تراز باشند؛ این ماژول Timestamp Alignment، Resampling، تأخیر شبکه، Out-of-Order یا Freshness را انجام نمی‌دهد. این وظیفه متعلق به Ingestion/Feature Pipeline است.

## ۷. محدودیت‌های علمی و عملیاتی

- روابط خطی و ضرایب باید توسط مهندس فرایند و با واحدها/شرایط کارکرد تأیید شوند؛ فضای z فقط واحد عددی را حذف می‌کند، نه اعتبار فیزیکی قانون را.
- یک قید ممکن است فقط در Operating Mode مشخصی معتبر باشد؛ در صورت وجود چند Mode باید برای هر Mode قید/Calibration مستقل تعریف شود.
- رفتار غیرخطی، Hysteresis، Delay، Saturation، Valve/Controller State و موازنهٔ دینامیکی در این نسخه مدل نشده‌اند.
- Alarm به معنی حملهٔ قطعی نیست؛ خرابی حسگر، تغییر فرایند یا دادهٔ هم‌زمان‌نشده نیز می‌تواند Residual را بالا ببرد.
- این پیاده‌سازی یک residual monitor ساده است، نه Digital Twin کامل یا اثبات فیزیکی سیستم.
- دادهٔ آزمایش CI مصنوعی است؛ هیچ ضریب یا رابطه‌ای برای Plant واقعی تأیید نشده است.

## ۸. آزمون‌ها

\`tests/test_physical_constraints.py\` موارد زیر را بررسی می‌کند:

- ساخت گراف جهت‌دار و ترتیب یال‌ها؛
- تشخیص ناسازگاری در Target بدون Alarm اضافی روی قید مستقل دیگر؛
- رفتار Missing به‌صورت Unscored؛
- رد گراف چرخه‌ای؛
- رد ستون مفقود و Calibration کم‌نمونه؛
- رد ورودی غیرعددی و استفاده پیش از Fit؛
- خروجی جدولی برای چند مشاهده؛
- immutable بودن ضرایب و آستانهٔ قید.

</div>
