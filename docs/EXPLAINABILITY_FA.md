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

## تقریب Interventional Shapley با Monte Carlo

برای توزیع Score مدل بین چند ویژگی می‌توان از تقریب Shapley مبتنی بر ترتیب‌های تصادفی استفاده کرد. این تابع مدل‌مستقل است و فقط به یک تابع Score عددی نیاز دارد؛ در طبقه‌بندی معمولاً احتمال کلاس موردنظر مناسب است:

~~~python
from iot_sensor_integrity.explainability import shapley_feature_attribution

shapley_report = shapley_feature_attribution(
    reference_features=X_healthy_reference,
    instance=one_observation,
    predict_score_fn=lambda frame: model.predict_proba(frame)[:, 1],
    n_permutations=256,
    background_samples=32,
    random_state=42,
)
print(shapley_report[
    ["feature", "shapley_value", "attribution_se", "attribution_q025", "attribution_q975"]
])
~~~

الگوریتم، چند ردیف از Reference سالم را به‌عنوان Background برمی‌گزیند. برای هر تکرار، ترتیب ویژگی‌ها تصادفی است؛ ویژگی‌ها به‌ترتیب با مقدار مشاهدهٔ جاری جایگزین می‌شوند و تغییر Score متوسط به ویژگی همان گام نسبت داده می‌شود. میانگین این سهم‌های حاشیه‌ای، تخمین Shapley است. با جایگزینی تمام ویژگی‌ها، امتیاز هر ردیف Background به امتیاز همان مشاهده می‌رسد؛ بنابراین مجموع سهم‌ها باید با اختلاف Score مشاهده و میانگین Score مرجع هم‌خوان باشد. ستون `efficiency_residual` خطای عددی این خاصیت را گزارش می‌کند.

- `shapley_value`: سهم علامت‌دار تخمینی هر ویژگی نسبت به baseline مرجع.
- `mean_absolute_attribution`: میانگین قدرمطلق سهم در مسیرهای تصادفی؛ برای رتبه‌بندی پایداری اثر به‌کار می‌رود.
- `attribution_std` و `attribution_se`: پراکندگی و خطای استاندارد Monte Carlo بین ترتیب‌ها.
- `attribution_q025` و `attribution_q975`: صدک‌های تجربی مسیرها، نه فاصله اطمینان جمعیتی.
- `baseline_score`، `prediction_score` و `efficiency_residual`: مبنای مقایسه و کنترل جمع‌پذیری.

پارامتر `n_permutations` بین ۱ تا ۱۰٬۰۰۰ است. اگر `background_samples` تعیین نشود، تعداد Background برابر کوچک‌ترِ ۳۲ و تعداد ردیف‌های Reference است؛ مقدار صریح باید بین ۱ تا ۲۵۶ و از تعداد ردیف‌های Reference بیشتر نباشد. سقف کل کار محاسباتی ۵٬۰۰۰٬۰۰۰ ردیف مدل است. Reference باید فقط شامل ویژگی‌های عددی، متناهی و سالم باشد؛ نمونه نیز باید دقیقاً همان نام و ترتیب ویژگی‌ها را داشته باشد. Seed ثابت خروجی را برای مدل قطعی و ورودی ثابت بازتولیدپذیر می‌کند.

**مرز علمی مهم:** این یک تقریب Shapley از نوع *interventional* است، نه Conditional Shapley یا TreeSHAP. جایگزینی مستقل ویژگی‌های هم‌بسته ممکن است ترکیب‌های خارج از توزیع یا ناسازگار با قیود فیزیکی بسازد. سهم‌ها به‌تنهایی اثر علّی نیستند. خطای استاندارد/صدک‌ها تغییرپذیری عددی بین permutationها را می‌سنجند، نه عدم‌قطعیت تعمیم مدل. برای داده‌های هم‌بسته، نتیجه باید با دانش دامنه، ارزیابی وفاداری و در صورت نیاز روش‌های شرطی/Counterfactual معتبر تکمیل شود.

## Benchmark وفاداری حذف‌ویژگی با کنترل تصادفی

برای بررسی اینکه رتبه‌بندی Attribution واقعاً با رفتار Score مدل سازگار است، می‌توان حذف ویژگی‌های با قدرمطلق Attribution بیشتر را با ترتیب‌های تصادفی مقایسه کرد. این سنجه مکمل Shapley/Feature Ablation است و جایگزین اعتبارسنجی مدل یا ارزیابی علّی نیست:

~~~python
from iot_sensor_integrity.explainability import explanation_fidelity_benchmark

fidelity = explanation_fidelity_benchmark(
    reference_features=X_healthy_reference,
    instance=one_observation,
    attributions=shapley_report,
    predict_score_fn=lambda frame: model.predict_proba(frame)[:, 1],
    attribution_column="shapley_value",
    n_random_orders=128,
    background_samples=32,
    random_state=42,
)
print(fidelity["summary"])
print(fidelity["ordered_curve"])
~~~

Benchmark ابتدا از Reference سالم تعدادی ردیف نمونه‌گیری می‌کند و ردیفی را که پس از مقیاس‌بندی IQR به میانهٔ مختصاتی نزدیک‌تر است به‌عنوان Baseline واقعی انتخاب می‌کند. سپس ویژگی‌ها را به‌ترتیب قدرمطلق Attribution با مقدار همان ردیف جایگزین می‌کند. منحنی Score و فاصلهٔ مطلق تا Score مرجع ثبت می‌شود. همین مسیر برای تعداد مشخصی ترتیب تصادفی نیز محاسبه می‌شود.

- `ordered_recovery_auc`: میانگین سهم بازیابی فاصله از Baseline پس از حذف ویژگی‌های مرتب‌شده.
- `random_order_recovery_auc_mean/std/q025/q975`: توزیع همان معیار برای ترتیب‌های تصادفی؛ صدک و انحراف معیار مربوط به تکرارهای Monte Carlo هستند، نه CI جمعیتی.
- `ordered_lift_vs_random`: اختلاف AUC ترتیب Attribution با میانگین کنترل تصادفی؛ مثبت‌بودن یعنی رتبه‌بندی انتخاب‌شده Score را سریع‌تر به Baseline نزدیک کرده است.
- `ordered_monotonicity_violations`: تعداد گام‌هایی که حذف ویژگی، فاصله از Baseline را افزایش داده است.
- `ordered_curve`: Score، فاصله و Recovery Fraction را از گام صفر تا حذف همهٔ ویژگی‌ها نگه می‌دارد.

اگر Score مشاهده و Baseline از ابتدا یکسان باشند، معیارهای نرمال‌شده در دسترس نیستند و AUC برابر `None` گزارش می‌شود. سقف محاسباتی ۱٬۰۰۰٬۰۰۰ ردیف مدل و ۵٬۰۰۰٬۰۰۰ سلول ورودی است؛ تعداد ترتیب‌های تصادفی بین ۱ تا ۱۰٬۰۰۰ محدود می‌شود.

**مرز تفسیر:** Recovery AUC یک آزمون حذف‌ویژگی وابسته به مدل، نمونه و Reference است؛ مقدار بالا اثبات نمی‌کند توضیح علّی، Conditional یا از نظر فیزیکی معتبر است. جایگزینی ویژگی‌ها می‌تواند نمونهٔ خارج از توزیع یا ناسازگار با حسگرهای هم‌بسته بسازد. نتیجه باید همراه با دانش دامنه، Holdout مستقل و بررسی پایداری گزارش شود.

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

Permutation importance وابستگی مدل به ویژگی را در مجموعه ارزیابی می‌سنجد؛ `local_feature_ablation` Score delta یک مشاهده را با جایگزینی تک‌ویژگی با میانه Reference نشان می‌دهد؛ `shapley_feature_attribution` سهم‌های Shapley بین ویژگی‌ها را با Monte Carlo و جایگزینی interventional تقریب می‌زند. هیچ‌یک اثر علّی نیستند. Conditional Shapley/TreeSHAP، Counterfactual دارای قیود فیزیکی و benchmark پایداری/وفاداری پیشرفته همچنان باز هستند؛ Recovery AUC فعلی صرفاً آزمون حذف‌ویژگی در برابر ترتیب تصادفی است.

</div>
