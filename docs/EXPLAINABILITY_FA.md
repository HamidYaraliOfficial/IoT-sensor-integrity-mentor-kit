<div dir="rtl" align="right">

# توضیح‌پذیری مدل با Permutation Feature Importance

این ماژول یک روش model-agnostic برای اندازه‌گیری سهم پیش‌بینی هر ویژگی فراهم می‌کند: امتیاز مدل روی مجموعهٔ توضیح را محاسبه می‌کند، مقادیر یک ویژگی را به‌صورت تصادفی جابه‌جا می‌کند و افت امتیاز را ثبت می‌کند. مقدار بزرگ‌تر یعنی مدل به آن ویژگی وابستگی بیشتری دارد.

## مثال

~~~python
from sklearn.metrics import f1_score
from iot_sensor_integrity.explainability import permutation_feature_importance

# مدل باید پیش‌تر فقط با داده Training آموزش دیده باشد.
report = permutation_feature_importance(
    X=X_test,
    y=y_test,
    predict_fn=lambda frame: model.predict(frame),
    score_fn=lambda truth, prediction: f1_score(truth, prediction, average="binary"),
    n_repeats=20,
    random_state=42,
)
print(report[["feature", "importance_mean", "importance_std"]])
~~~

## توضیح محلی یک مشاهده

برای توضیح یک نمونه می‌توان هر ویژگی را جداگانه با میانه همان ویژگی در Reference سالم جایگزین کرد و تغییر Score مدل را اندازه گرفت. این روش به Prediction تک‌نمونه‌ای و یک تابع Score عددی نیاز دارد:

~~~python
from iot_sensor_integrity.explainability import local_feature_ablation

local_report = local_feature_ablation(
    reference_features=X_healthy_reference,
    instance=one_observation,
    # برای مدل طبقه‌بندی: model.predict_proba(frame)[:, 1]
    predict_score_fn=lambda frame: model.predict_proba(frame)[:, 1],
)
print(local_report[
    ["feature", "observed_value", "reference_median", "score_change"]
])
~~~

`score_change` برابر Score اصلی منهای Score پس از جایگزینی همان ویژگی با میانه مرجع است. مقدار مثبت یعنی مقدار مشاهده‌شده Score را نسبت به جایگزین مرجع بالاتر برده و مقدار منفی یعنی آن را پایین‌تر برده است. ستون `absolute_score_change` برای مرتب‌سازی شدت تغییر استفاده می‌شود.

این توضیح‌گر فقط ویژگی‌های عددی را می‌پذیرد، مرجع سالم را تغییر نمی‌دهد و هیچ Label یا Ground Truthای را وارد Prediction نمی‌کند. جایگزینی تک‌ویژگی ممکن است نمونه‌ای خارج از توزیع یا ترکیب فیزیکی نامعتبر بسازد؛ هم‌بستگی و تعامل بین ویژگی‌ها را مدل نمی‌کند و نتیجه additive یا causal نیست. این روش SHAP/Shapley value محسوب نمی‌شود و جایگزین اعتبارسنجی دامنه‌ای یا Counterfactual معتبر نیست.

## توضیح گروهی برای حسگرها

برای داده چندحسگری می‌توان group_labels را برابر sensor_id قرار داد. در این حالت هر ویژگی فقط درون همان حسگر جابه‌جا می‌شود؛ اختلاف مقیاس پایه‌ای حسگرها به‌صورت مصنوعی در هم مخلوط نمی‌شود. این حالت رابطه ویژگی با برچسب را درون گروه می‌سنجد و می‌تواند از تفسیر گمراه‌کننده‌ای که صرفاً هویت حسگر را منعکس می‌کند، جلوگیری کند.

## تفسیر خروجی

- importance_mean: میانگین افت امتیاز baseline پس از جابه‌جایی.
- importance_std: پراکندگی افت امتیاز بین تکرارهای مستقل.
- importance_q025 و importance_q975: صدک‌های تجربی ۲٫۵ و ۹۷٫۵ تکرارها؛ این‌ها فاصله اطمینان جمعیتی نیستند.
- مقدار منفی یعنی جابه‌جایی تصادفی امتیاز را بهتر کرده است؛ ممکن است ویژگی نویز، overfit یا دارای اثر ناپایدار باشد.

## پروتکل ارزیابی درست

1. مدل را روی Training آموزش دهید و ابرپارامترها را با Validation تنظیم کنید.
2. فقط روی Holdout/Test قفل‌شده توضیح‌پذیری را محاسبه کنید؛ همان Test را برای انتخاب مدل یا آستانه دوباره مصرف نکنید.
3. چند Seed و چند تکرار permutation گزارش کنید.
4. ویژگی‌های هم‌بسته ممکن است اهمیت یکدیگر را تقسیم یا پنهان کنند؛ نتیجه را با دانش دامنه و ablation تکمیل کنید.
5. برای داده زمانی، ترتیب زمانی و ساختار گروهی را حفظ کنید؛ از جابه‌جایی بی‌قید در کل دیتاست پرهیز کنید.

## مرز علمی

Permutation importance یک وابستگی مدل به ویژگی را در مجموعه ارزیابی می‌سنجد؛ توضیح محلی نیز در تابع `local_feature_ablation` با perturbation تک‌ویژگی ارائه شده است. هیچ‌یک اثر علّی یا SHAP value نیستند. SHAP/Shapley، Counterfactual با قیود فیزیکی و benchmark وفاداری توضیح همچنان مستقل از این دو روش‌اند.

</div>
