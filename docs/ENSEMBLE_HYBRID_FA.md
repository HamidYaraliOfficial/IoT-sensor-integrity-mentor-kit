<div dir="rtl" align="right">

# راهنمای Ensemble/Hybrid کالیبره‌شده برای Detectorهای یکپارچگی حسگر

**ماژول:** \`iot_sensor_integrity.detection.ensemble\`  
**روش:** Weighted Score Fusion با وزن‌های غیرمنفی مبتنی بر Youden J  
**مرز آموزش/ارزیابی:** وزن‌ها و آستانه فقط با Calibration Split تعیین می‌شوند.

## ۱. مسئله و قرارداد Score

Detectorهای مختلف ممکن است مقیاس و رفتار متفاوتی داشته باشند: Robust Z-score، EWMA، CUSUM، Isolation Forest یا مدل‌های supervised. جمع مستقیم امتیاز خام آن‌ها درست نیست؛ ابتدا باید Score هر Detector با روشی مستقل و فقط روی دادهٔ توسعه/Calibration به بازهٔ \`[0,1]\` تبدیل شود.

این پیاده‌سازی یک قرارداد مشخص می‌گیرد:

- هر Detector یک Score یک‌بعدی با مقدار محدود در \`[0,1]\` تولید می‌کند.
- مقدار بزرگ‌تر نشان‌دهندهٔ شواهد بیشتر برای Anomaly است.
- نام Detectorها هنگام Calibration و Prediction باید دقیقاً یکسان باشند.
- Calibration باید شامل نمونهٔ Normal و Anomaly باشد.
- Test/Production Label به API پیش‌بینی داده نمی‌شود.

نرمال‌سازی Score خام، مانند Min-Max یا تبدیل مبتنی بر ECDF، در این ماژول انجام نمی‌شود؛ این کار باید جداگانه با یک Fit/Transform که فقط از دادهٔ Train/Calibration استفاده می‌کند صورت گیرد.

## ۲. محاسبه وزن‌ها

برای هر Detector در نقطهٔ تصمیم پایهٔ ۰٫۵:

\[
J_i = TPR_i - FPR_i
\]

وزن منفی یا صفر به وزن صفر تبدیل می‌شود. وزن‌ها نرمال می‌شوند تا مجموع آن‌ها ۱ باشد:

\[
w_i = \frac{\max(0,J_i)}{\sum_j \max(0,J_j)}
\]

اگر همهٔ Detectorها \(J_i \le 0\) داشته باشند، وزن یکنواخت استفاده و پرچم \`uniform_weight_fallback=True\` ثبت می‌شود. این fallback به معنی معتبر بودن Ensemble نیست؛ نشان می‌دهد Calibration قدرت تفکیک قابل استفاده‌ای نشان نداده است و باید در گزارش بررسی شود.

امتیاز ترکیبی:

\[
s_{ens}(x) = \sum_i w_i s_i(x)
\]

برای هر Detector، بهترین نقطهٔ Youden J روی Scoreهای Calibration انتخاب می‌شود؛ وزن‌ها از J غیرمنفی همان نقطه محاسبه می‌شوند. آستانهٔ نهایی با بیشینه‌کردن Balanced Accuracy روی Score ترکیبی Calibration انتخاب می‌شود. در تساوی، F1 و Recall بهتر، FPR کمتر، نزدیکی به ۰٫۵ و سپس آستانهٔ بزرگ‌تر مبنای انتخاب قطعی هستند. می‌توان حداکثر FPR و حداقل Recall را نیز به‌صورت قید عملیاتی اعمال کرد؛ اگر هیچ آستانه‌ای قیود را برآورده نکند، Fit با خطا متوقف می‌شود.

## ۳. استفاده

\`\`\`python
import numpy as np

from iot_sensor_integrity.detection import (
    fit_calibrated_weighted_ensemble,
    predict_calibrated_weighted_ensemble,
)

calibration_scores = {
    "robust_zscore": np.asarray([0.05, 0.1, 0.15, 0.2, 0.8, 0.9, 0.95, 0.85]),
    "ewma": np.asarray([0.1, 0.2, 0.25, 0.4, 0.65, 0.75, 0.85, 0.7]),
    "cusum": np.asarray([0.05, 0.15, 0.2, 0.3, 0.7, 0.8, 0.9, 0.95]),
}
calibration_labels = np.asarray([0, 0, 0, 0, 1, 1, 1, 1])

calibration = fit_calibrated_weighted_ensemble(
    calibration_scores,
    calibration_labels,
    max_false_positive_rate=0.05,  # قید نمونه؛ فقط بر اساس Calibration
    min_recall=0.80,
)

test_scores = {
    "robust_zscore": np.asarray([0.08, 0.93]),
    "ewma": np.asarray([0.15, 0.82]),
    "cusum": np.asarray([0.1, 0.91]),
}
result = predict_calibrated_weighted_ensemble(test_scores, calibration)

print(result["anomaly_score"])
print(result["predicted_label"])
print(result["detector_weights"])
print(result["threshold"])
\`\`\`

## ۴. جلوگیری از نشت اطلاعات

| Split | کاربرد مجاز |
|---|---|
| Train | آموزش مدل‌های supervised و یادگیری تبدیل Score |
| Calibration | محاسبه Youden J، وزن‌ها و آستانهٔ Ensemble |
| Test | فقط ارزیابی نهایی؛ هیچ Fit، انتخاب وزن یا تنظیم آستانه انجام نمی‌شود |
| Production | فقط \`predict_calibrated_weighted_ensemble\` با State ثابت؛ بدون Label |

برای Time Series باید Split بر اساس زمان، دستگاه یا گروه رخداد انجام شود تا پنجره‌های یک حمله بین Calibration و Test پخش نشوند. اگر نرمال‌سازی Score نیز روی همهٔ داده انجام شود، حتی با وزن‌دهی صحیح، Leakage رخ می‌دهد.

## ۵. کنترل‌ها و خروجی Calibration

ساختار \`CalibratedWeightedEnsemble\` موارد زیر را نگه می‌دارد: نام Detectorها و ترتیب قطعی آن‌ها؛ وزن هر Detector؛ Youden J هر Detector؛ آستانهٔ نهایی؛ تعداد نمونه‌های Calibration؛ آستانه‌های نقطه‌ای هر Detector؛ Balanced Accuracy/Precision/Recall/F1/FPR روی Calibration؛ سیاست آستانه؛ و استفاده یا عدم استفاده از Uniform Fallback. مقادیر گزارش‌شده فقط متعلق به Calibration هستند.

در Prediction، تغییر نام/تعداد Detectorها یا Score خارج از \`[0,1]\` رد می‌شود. وزن‌ها باید غیرمنفی و مجموع آن‌ها برابر ۱ باشد.

## ۶. آزمون‌ها و تفسیر

\`tests/test_ensemble.py\` موارد زیر را پوشش می‌دهد: وزن بیشتر برای Detector قوی‌تر؛ ثابت‌ماندن وزن/آستانه هنگام Prediction؛ عدم نیاز به Label در API پیش‌بینی؛ Uniform Fallback برای Detectorهای فاقد utility؛ رد ورودی NaN/Inf، Score خارج از بازه، Label نامعتبر یا Calibration تک‌کلاسه؛ و رد تغییر فهرست Detectorها در Test.

Balanced Accuracy انتخاب‌شده، معیار Calibration است و برآورد عملکرد Test نیست. برای ادعای علمی لازم است خروجی روی Holdout مستقل با CI، Effect Size، چند Seed و چند Dataset گزارش شود.

## ۷. ارزیابی Leave-One-Synthetic-Sensor-Type-Out

در Benchmark چندSeedی، یک مسیر ارزیابی جداگانه اضافه شده است که مدل Weighted Ensemble را روی انواع حسگر مصنوعی ارزیابی می‌کند:

- در هر Fold، یک نوع/جریان حسگر به‌عنوان Holdout کنار گذاشته می‌شود و چهار حسگر دیگر نقش Source را دارند.
- Scoreهای Detectorهای پایه از ورودی Value-only و یک پیشوند سالم بدون برچسب برای هر حسگر ساخته می‌شوند.
- نگاشت ECDF هر Detector فقط از Scoreهای چهار حسگر Source برآورد می‌شود.
- برچسب‌های Calibration به‌صورت طبقه‌بندی‌شده فقط از Source Sensors انتخاب می‌شوند؛ وزن‌های Youden-J و آستانهٔ Ensemble فقط از همین بخش یاد گرفته می‌شوند.
- Labelهای حسگر Holdout در هیچ Fit یا انتخاب آستانه استفاده نمی‌شوند؛ پس از تولید Prediction فقط برای Point/Event Metrics مصرف می‌شوند.
- خروجی Full Weighted Ensemble با Majority Vote مقایسه می‌شود. در Ablation، هر بار یک Detector از وزن‌ها حذف و وزن‌های باقی‌مانده نرمال می‌شوند؛ آستانهٔ مدل کامل ثابت می‌ماند تا از استفادهٔ دوباره از Holdout برای تنظیم آستانه جلوگیری شود.

فایل‌های `cross_sensor_ensemble_*.csv` Fold، وزن/آستانهٔ Calibration، Metrics، CI و آزمون‌های زوجی/Holm را ذخیره می‌کنند. این آزمایش روی پنج Sensor Stream مصنوعی همین Generator انجام می‌شود؛ جایگزین Dataset مستقل Cross-Device/Cross-Plant یا پذیرش میدانی نیست.

## ۸. محدودیت‌های فعلی

- Score Calibration باید از قبل به \`[0,1]\` نگاشت شود؛ خود این ماژول نرمال‌ساز آموزش‌دیده ندارد.
- وزن Youden J با جست‌وجوی آستانه روی Calibration محاسبه می‌شود؛ با این حال کالیبراسیون مجزا، کلاس نامتوازن، اندازهٔ کافی نمونه‌ها و پایداری بین دستگاه‌ها همچنان باید در پروتکل ارزیابی گزارش شوند.
- این نسخه از وزن‌های غیرمنفی و ثابت استفاده می‌کند؛ Online/Adaptive weights ندارد.
- مدل به Model Registry یا API/Online Monitor متصل نشده است.
- قید FPR تضمین تجربی روی Test یا Production نیست؛ فقط رفتار روی Calibration را محدود می‌کند. Calibration روی داده‌های واقعی دارای مجوز، Split ضدنشت Cross-Device/Cross-Time، ablation و مقایسه آماری هنوز لازم است.
- Uniform Fallback نباید بدون بررسی اپراتوری به‌عنوان Ensemble معتبر منتشر شود.

</div>
