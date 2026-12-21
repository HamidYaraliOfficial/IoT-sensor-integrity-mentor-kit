<div dir="rtl" align="right">

# راهنمای تخمین عدم‌قطعیت و تصمیم Abstain

**روش:** Split Conformal Prediction برای طبقه‌بندی چندکلاسه  
**کاربرد:** خروجی تشخیص حسگرها زمانی که مدل نباید با اطمینان ظاهری یک کلاس را به‌اجبار انتخاب کند.

## ۱. مفهوم و مرز ادعا

مدل طبقه‌بندی برای هر نمونه یک بردار احتمال \`p(x)\` تولید می‌کند. Argmax همیشه یک کلاس را انتخاب می‌کند؛ حتی اگر دو یا چند کلاس تقریباً احتمال یکسان داشته باشند. این رفتار در سامانه امنیتی/IoT می‌تواند به تصمیم قطعیِ ضعیف منجر شود.

Split Conformal به‌جای انتخاب اجباری یک کلاس، یک مجموعه از کلاس‌های سازگار با سطح خطای هدف می‌سازد. اگر این مجموعه دقیقاً یک عضو داشته باشد، می‌توان تصمیم قطعی گرفت؛ در غیر این صورت سامانه Abstain می‌کند و نمونه را برای بررسی/تحلیل تکمیلی نگه می‌دارد.

این روش احتمال کالیبره‌شدهٔ صحت برای یک نمونه خاص تولید نمی‌کند. تضمین پوشش Conformal از نظر آماری و تحت فرض تبادل‌پذیری (exchangeability) بین Calibration و Test معنا دارد؛ تغییر توزیع، وابستگی زمانی و توالی‌های فیزیکی می‌توانند این فرض را نقض کنند. بنابراین Conformal را نباید معادل «احتمال واقعی درست بودن هر هشدار» معرفی کرد.

## ۲. روش پیاده‌سازی

در \`src/iot_sensor_integrity/evaluation/conformal.py\`:

1. دادهٔ Training برای برازش مدل استفاده می‌شود.
2. یک مجموعهٔ مستقل Calibration با برچسب‌های معتبر، برای محاسبه Nonconformity استفاده می‌شود.
3. برای کلاس واقعی \(y_i\)، امتیاز Nonconformity برابر \(1-p_i(y_i)\) است.
4. Quantile محافظه‌کارانهٔ finite-sample با رتبه \(\lceil(n+1)(1-\alpha)\rceil\) انتخاب می‌شود.
5. برای نمونهٔ جدید، هر کلاسی که \(1-p_k(x)\le q\) باشد به Prediction Set افزوده می‌شود.

اگر رتبهٔ موردنیاز از تعداد نمونه‌های Calibration بزرگ‌تر باشد، Quantile برابر ۱ و مجموعهٔ پیش‌بینی می‌تواند شامل همه کلاس‌ها شود؛ این رفتار محافظه‌کارانه است و در نمونهٔ کم‌حجم ممکن است Abstention زیادی ایجاد کند.

## ۳. استفاده

\`\`\`python
import numpy as np

from iot_sensor_integrity.evaluation import (
    fit_split_conformal_classifier,
    predict_conformal_sets,
    conformal_abstention_decisions,
    selective_classification_metrics,
)

# خروجی predict_proba مدل آموزش‌دیده است؛
# این آرایه‌ها فقط برای مثال آموزشی‌اند.
calibration_probabilities = np.asarray([
    [0.90, 0.06, 0.04],
    [0.12, 0.82, 0.06],
    [0.08, 0.11, 0.81],
    [0.76, 0.18, 0.06],
    [0.10, 0.79, 0.11],
    [0.05, 0.15, 0.80],
])
calibration_labels = np.asarray([0, 1, 2, 0, 1, 2])

test_probabilities = np.asarray([
    [0.92, 0.05, 0.03],
    [0.48, 0.45, 0.07],
    [0.15, 0.20, 0.65],
])
test_labels = np.asarray([0, 1, 2])  # فقط در ارزیابی، نه در تصمیم

calibration = fit_split_conformal_classifier(
    calibration_probabilities,
    calibration_labels,
    alpha=0.1,
)
prediction_sets = predict_conformal_sets(test_probabilities, calibration)
decisions = conformal_abstention_decisions(prediction_sets)

report = selective_classification_metrics(test_labels, decisions)
print({
    "prediction_sets": prediction_sets,
    "decisions": decisions,
    "selective_report": report,
})
\`\`\`

خروجی \`decisions\` به شکل زیر تفسیر می‌شود:

- \`int\`: مجموعه دقیقاً یک کلاس دارد و سامانه آن را پذیرفته است.
- \`None\`: مجموعه خالی یا چندعضوی است؛ سامانه از تصمیم قطعی خودداری می‌کند.

## ۴. شاخص‌های گزارش

| شاخص | تعریف | تفسیر |
|---|---|---|
| \`selective_coverage\` | تعداد تصمیم‌های پذیرفته‌شده / کل نمونه‌ها | سهم ورودی‌هایی که تصمیم قطعی گرفته‌اند |
| \`abstention_rate\` | تعداد Abstain / کل نمونه‌ها | سهم موارد نیازمند بررسی یا مسیر جایگزین |
| \`selective_accuracy\` | صحت روی تصمیم‌های پذیرفته‌شده | کیفیت تصمیم‌های غیر-Abstain |
| \`selective_risk\` | ۱ منهای Selective Accuracy | نرخ خطای تصمیم‌های پذیرفته‌شده |
| \`accepted_count\` | تعداد تصمیم‌های تک‌عضوی | حجم تصمیم قطعی |
| \`abstained_count\` | تعداد Abstain | حجم نیازمند بررسی تکمیلی |

وقتی هیچ نمونه‌ای پذیرفته نشده باشد، \`selective_accuracy\` و \`selective_risk\` برابر \`null\` هستند؛ صفر نمایش داده نمی‌شود، زیرا هیچ تصمیمی برای محاسبه خطا وجود ندارد.

## ۵. رفتار عملیاتی

در یک سامانه IoT، پیشنهاد تصمیم‌گیری به‌صورت زیر است:

- **Singleton:** کلاس خروجی می‌تواند به مرحلهٔ بعدی برود؛ ثبت Quantile، Alpha و نسخه مدل لازم است.
- **Multi-class:** به‌جای انتخاب Argmax، درخواست بررسی تکمیلی، دادهٔ بیشتر یا Detector مستقل صادر شود.
- **Empty set:** به‌عنوان وضعیت خارج از کالیبراسیون/عدم‌سازگاری دیده و برای بررسی ارجاع شود.
- **Calibration کم‌حجم یا تغییر توزیع:** افزایش Abstention باید قابل مشاهده باشد؛ Calibration مجدد فقط با پنجره سالم و کنترل‌شده انجام شود.

Abstain نباید به معنی «عادی» یا «بدون حمله» تلقی شود. در مسیر امنیتی، نمونهٔ Abstain‌شده همچنان نیازمند ثبت و رسیدگی است.

## ۶. آزمون و محدودیت‌ها

\`tests/test_conformal_uncertainty.py\` رفتارهای زیر را بررسی می‌کند:

- Calibration finite-sample و پوشش تجربی روی داده مصنوعی مستقل؛
- Quantile محافظه‌کارانه و full-set fallback؛
- ساخت Prediction Set و تصمیم تک‌عضوی/Abstain؛
- Selective Coverage، Abstention Rate، Selective Accuracy و Selective Risk؛
- حالت همه-Abstain و مقادیر \`null\`؛
- رد Probability نامعتبر، کلاس خارج از دامنه و داده نامنطبق.

این ماژول هنوز به یک مدل تولیدی خاص یا Registry متصل نشده است. Calibration روی دادهٔ واقعی مستقل، ارزیابی پوشش شرطی به تفکیک دستگاه/حمله/Operating Mode، پایش drift کالیبراسیون و آزمون Cross-Dataset همچنان لازم‌اند.

</div>
