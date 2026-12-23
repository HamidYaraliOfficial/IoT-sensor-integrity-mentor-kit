<div dir="rtl" align="right">

# کالیبراسیون گروه‌محور Sensor Trust Score

**ماژول:** `iot_sensor_integrity.detection.trust_calibration`  
**API:** `fit_calibrated_sensor_trust_policy` و `predict_sensor_trust_policy`  
**نوع روش:** Youden-J component weighting + monotone Platt scaling + constrained operating threshold  
**وابستگی جدید:** ندارد؛ فقط NumPy موجود در هسته پروژه استفاده می‌شود.

## ۱. مرز معنایی و قرارداد Label

Trust Score اصلی یک شاخص سیاستی/توضیح‌پذیر است، نه احتمال صحت فیزیکی حسگر. ماژول حاضر یک نگاشت احتمالاتی جداگانه برازش می‌کند و آن را فقط نسبت به **تعریف Label عملیاتی تأمین‌شده توسط مالک داده** کالیبره می‌کند:

- `1`: مشاهده‌ای که طبق پروتکل مستقل و مصوب، trusted تشخیص داده شده است.
- `0`: مشاهده untrusted، دستکاری‌شده، نامعتبر یا خارج از محدودهٔ مورد قبول پروتکل.

این Label معادل «اندازه‌گیری فیزیکی قطعاً درست است» نیست. اگر برچسب‌گذاری فقط بر اساس همان چهار Feature ورودی انجام شده باشد، ارزیابی دوری و بی‌اعتبار خواهد بود؛ Ground Truth باید از منبع مستقل نظیر شواهد HMAC، کالیبراسیون مرجع، آزمون فیزیکی، ثبت رخداد یا بازبینی اپراتور دارای صلاحیت حاصل شود.

**Authentication failure همیشه Hard Veto است.** هر ردیف با `message_authentic=False` باید Label صفر داشته باشد؛ امتیاز و احتمال کالیبره‌شده آن صفر می‌شود و هیچ Threshold اجازهٔ پذیرش آن را نمی‌دهد.

## ۲. ورودی ویژگی‌ها

هر Split دقیقاً این پنج آرایهٔ هم‌طول را می‌گیرد:

| کلید | بازه | معنا |
|---|---:|---|
| `freshness` | [0,1] | تازگی مشاهده؛ مقدار بزرگ‌تر بهتر |
| `signal_quality` | [0,1] | کیفیت سیگنال؛ مقدار بزرگ‌تر بهتر |
| `physical_consistency` | [0,1] | سازگاری فیزیکیِ مستقل/معتبر؛ مقدار بزرگ‌تر بهتر |
| `history_reliability` | [0,1] | قابلیت اتکای تاریخی محاسبه‌شده بدون Label آینده |
| `message_authentic` | Boolean | نتیجه احراز اصالت؛ False مساوی Hard Veto |

مؤلفه‌های عددی باید پیش از Fit به قرارداد یکسان و محدود [0,1] تبدیل شده باشند. این ماژول از مقدار خام، واحد فیزیکی یا معنی قیدهای فرایندی استنتاج نمی‌کند.

## ۳. چهار Split مستقل و جلوگیری از Leakage

| Split | کاربرد مجاز | استفاده از Label |
|---|---|---|
| Weight-Fit | انتخاب وزن نسبی چهار Feature با Youden J | فقط این Split وزن‌ها و آستانه تشخیصی Featureها را تعیین می‌کند |
| Calibration | برازش نگاشت Platt بر امتیاز ترکیبی | فقط این Split عرض از مبدأ و شیب Logistic را تعیین می‌کند |
| Operating | انتخاب آستانه تصمیم با قیود نرخ پذیرش اشتباه/Recall | فقط این Split آستانه نهایی را تعیین می‌کند |
| Holdout | ارزیابی نهایی یک‌باره | فقط برای محاسبه Metric؛ در Fit، وزن، Platt یا Threshold دخالت ندارد |

پارامتر `group_ids` برای هر Split اجباری است. شناسه گروه معمولاً باید حسگر، دستگاه، سایت، خط تولید یا Session رخداد باشد. اشتراک حتی یک Group ID بین هر دو Split باعث خطای Leakage می‌شود. در ارزیابی Cross-Time باید گروه/بازه زمانی مستقل تعریف شود؛ پنجره‌های یک رخداد یا یک دستگاه نباید تصادفی بین چهار Split پخش شوند.

هر Split حداقل ۸ ردیف، حداقل دو نمونه از هر کلاس و حداقل دو گروه مستقل می‌خواهد. در Weight-Fit و Calibration، هر دو کلاس باید در میان پیام‌های احرازشده نیز حداقل دو نمونه داشته باشند. این حداقل‌ها جایگزین حجم نمونه کافی برای استنباط علمی نیستند.

## ۴. روش کالیبراسیون

### ۴.۱ وزن مؤلفه‌ها

برای هر Feature روی Weight-Fit، آستانه‌ای که Youden J را بیشینه کند انتخاب می‌شود:

[
J_i = TPR_i - FPR_i
]

وزن منفی/صفر به صفر محدود و Utilityهای مثبت نرمال می‌شوند تا مجموع وزن چهار Feature برابر یک شود. اگر هیچ Feature قدرت تفکیک مثبت نشان ندهد، وزن یکنواخت با پرچم صریح `uniform_weight_fallback=True` ثبت می‌شود. این پرچم باید در بازبینی عملیاتی دیده شود؛ fallback نشانهٔ قدرت تفکیک اثبات‌شده نیست.

وزن احراز اصالت ۰٫۲۵ ثابت می‌ماند و شکست احراز اصالت را به Hard Veto تبدیل می‌کند. ۰٫۷۵ باقی‌مانده بین چهار Feature بر اساس وزن‌های آموخته‌شده توزیع می‌شود.

### ۴.۲ نگاشت Platt

روی Calibration Split، Logistic تک‌متغیره با ورودی امتیاز ترکیبی Fit می‌شود. شیب غیرمنفی مقید است تا با افزایش شواهد Trust، احتمال برآوردی Trusted کاهش نیابد. این نگاشت یک احتمال برای Label عملیاتی مشخص‌شده ایجاد می‌کند؛ مقدار خام `heuristic_trust_score` همچنان احتمال نیست.

### ۴.۳ انتخاب Operating Point

آستانه فقط روی Operating Split انتخاب می‌شود؛ قیدها:

- `max_false_accept_rate`: حداکثر نسبت نمونه‌های untrusted که اشتباهاً پذیرفته می‌شوند.
- `min_trusted_recall`: حداقل سهم مشاهدات trusted که پذیرفته می‌شوند.

در میان آستانه‌های شدنی، Balanced Accuracy و سپس F1، Recall، نرخ پذیرش اشتباه کمتر و Threshold محافظه‌کارانه‌تر مبنای انتخاب است. اگر هیچ آستانه‌ای قیود را برآورده نکند، Fit با خطا Fail-Closed می‌شود؛ محدودیت‌ها خودکار شل نمی‌شوند.

## ۵. معیارهای Reliability روی Holdout

فقط Holdout گزارش نهایی را می‌سازد:

- **Brier Score** و **Log Loss**: کیفیت احتمالات پیش‌بینی‌شده.
- **Expected Calibration Error (ECE)** و **Maximum Calibration Error (MCE)**: اختلاف میانگین احتمال و نرخ مشاهده‌شده در Binهای هم‌عرض.
- **Calibration-prevalence Brier baseline**: یک احتمال ثابت با شیوع کلاس در Calibration Split ساخته و روی Holdout محاسبه می‌شود؛ هیچ Label از Holdout برای ساخت Baseline استفاده نمی‌شود.
- **Balanced Accuracy، Precision، Trusted Recall و False Accept Rate**: عملکرد تصمیم نهایی.
- **Reliability bins**: تعداد، میانگین احتمال و نرخ Trusted مشاهده‌شده در هر Bin.

ECE به تعداد و مرزبندی Binها حساس است؛ به‌تنهایی معیار کافی برای ادعای کالیبراسیون نیست. همواره Brier، Log Loss، MCE، تعداد نمونه و توزیع کلاس‌ها نیز باید گزارش شوند.

## ۶. نمونه استفاده

```python
from iot_sensor_integrity.detection import (
    fit_calibrated_sensor_trust_policy,
    predict_sensor_trust_policy,
)

policy = fit_calibrated_sensor_trust_policy(
    weight_fit_features=weight_features,
    weight_fit_labels=weight_labels,
    weight_fit_group_ids=weight_sensor_ids,
    calibration_features=calibration_features,
    calibration_labels=calibration_labels,
    calibration_group_ids=calibration_sensor_ids,
    operating_features=operating_features,
    operating_labels=operating_labels,
    operating_group_ids=operating_sensor_ids,
    holdout_features=holdout_features,
    holdout_labels=holdout_labels,
    holdout_group_ids=holdout_sensor_ids,
    max_false_accept_rate=0.05,
    min_trusted_recall=0.80,
)

# خروجی Fit فقط یک بار در artifact/version کنترل‌شده ذخیره شود.
policy_report = policy.to_dict()

# Prediction به Label نیاز ندارد و نمی‌تواند دوباره Fit کند.
result = predict_sensor_trust_policy(inference_features, policy)
print(result["calibrated_trust_probability"])
print(result["trusted"])
print(result["hard_veto"])
```

خروجی Prediction شامل `heuristic_trust_score`، `calibrated_trust_probability`، تصمیم `trusted` و پرچم `hard_veto` است. تابع Prediction هیچ آرگومان Label ندارد.

## ۷. ثبت نسخه‌دار و استفاده آنلاین

Policy کالیبره‌شده را می‌توان به‌صورت JSON و بدون Deserialize کردن کد اجرایی در ModelArtifactRegistry ثبت کرد. این ثبت، یک SHA-256 و شناسهٔ immutable `model_name@version` ایجاد می‌کند:

~~~python
from iot_sensor_integrity.registry import (
    ModelArtifactRegistry,
    register_sensor_trust_policy,
    load_sensor_trust_policy,
)
from iot_sensor_integrity.detection import OnlineSensorIntegrityMonitor

registry = ModelArtifactRegistry("artifacts/model-registry")
record = register_sensor_trust_policy(
    registry,
    policy,
    model_name="sensor-trust",
    version="1.0.0",
    # Canonical SHA-256 of all four splits, their features, labels and group IDs.
    dataset_fingerprint=approved_calibration_bundle_sha256,
    # SHA-256 of the independently reviewed trusted/untrusted labeling protocol.
    label_policy_fingerprint=approved_label_policy_sha256,
)

monitor = OnlineSensorIntegrityMonitor()
monitor.load_trust_policy(
    registry,
    model_name="sensor-trust",
    version="1.0.0",
)
result = monitor.predict_trust(inference_features)
assert result["trust_policy"]["sha256"] == record["sha256"]
~~~

ثبت Policy بدون دو Fingerprint اجباری نیست: `dataset_fingerprint` باید Bundle canonical چهار Split (Featureها، Labelها و Group IDها) را شناسایی کند و `label_policy_fingerprint` باید به Rubric/پروتکل مستقل برچسب‌گذاری اشاره کند. هر دو مقدار داخل Envelope JSON و Registry Metadata قرار می‌گیرند. در Load، فایل ابتدا از نظر مسیر، اندازه و SHA-256 Verify می‌شود؛ سپس Envelope و تطبیق Fingerprintها بررسی می‌شوند؛ JSON duplicate-key، NaN/Infinity، فیلدهای اضافی/مفقود، Schema Version نامعتبر، Feature/Metric ناسازگار، Group/Sample count نامعتبر و Operating Metric مغایر با قیود رد می‌شوند. تغییر Policy نیازمند نسخهٔ جدید است؛ نسخهٔ ثبت‌شده قابل جایگزینی نیست.

State مربوط به EWMA/CUSUM در `OnlineSensorIntegrityMonitor`، بایت Policy را در Snapshot خود کپی نمی‌کند. پس از Restart، همان Policy باید دوباره با `load_trust_policy(registry, model_name, version)` بارگذاری شود. هر خروجی آنلاین هویت Policy شامل نام، نسخه و SHA-256 را برمی‌گرداند. در نبود Policy بارگذاری‌شده، Prediction با خطا متوقف می‌شود و به Heuristic پیش‌فرض یا آستانهٔ حدسی برنمی‌گردد.

## ۸. آزمون و محدودیت ادعا

`tests/test_trust_calibration.py` موارد زیر را بررسی می‌کند: تفکیک چهار Split، عدم هم‌پوشانی Group ID، حداقل Support کلاس‌ها، Label ناسازگار با Hard Veto، Feature نامعتبر، API پیش‌بینی بدون Label، نگاشت احتمال یکنواخت، معیارهای Holdout، Reliability bins، قیود Operating Point و Fail-Closed در حالت غیرقابل‌تحقق بودن قیود.

این پیاده‌سازی یک روش نرم‌افزاری قابل‌بازتولید و قابل‌آزمون است. تا زمانی که داده واقعی دارای مجوز، پروتکل Ground Truth مستقل، Split معتبر Cross-Device/Cross-Time و Holdout میدانی اجرا نشده‌اند، هیچ عددی از CI مصنوعی/آزمونی نباید به‌عنوان Calibration صنعتی یا نرخ خطای Production گزارش شود. نتیجهٔ Calibration باید با Dataset ID/Version، Seed، Label policy، Group definition و SHA-256 ورودی‌ها همراه شود.

</div>
---

## ۸. پایش افت Calibration پس از استقرار

Policy نسخه‌دار پس از ثبت در Registry می‌تواند توسط `TrustCalibrationDriftMonitor.from_registry` دوباره Verify و برای پایش پنجره‌های پس از استقرار استفاده شود. این مسیر جدا از Prediction است:

- Inference همچنان فقط Feature و Policy ثابت را می‌گیرد و هیچ Labelی دریافت نمی‌کند.
- پس از پیش‌بینی و دریافت Ground Truth از یک فرایند مستقل، `evaluate_window` احتمال‌ها، Labelها و پرچم احراز اصالت را می‌گیرد.
- Window دارای Support کافی، Brier، Log Loss، ECE/MCE، False-Accept Rate و Trusted Recall را محاسبه و با Holdout baseline ثبت‌شده مقایسه می‌کند.
- Window ناکافی `insufficient_samples` می‌گیرد؛ این وضعیت سالم یا بدون هشدار تلقی نمی‌شود.
- وضعیت `alert` فقط نشان‌دهندهٔ افت معیارهای Calibration/Operating نسبت به Baseline یا قیود Policy است؛ حمله/خرابی فیزیکی را اثبات نمی‌کند.

گزارش به SHA دقیق Policy، Dataset Fingerprint و Label Policy Fingerprint متصل است. `SQLiteStore` و `PostgresStore` تاریخچه را در جدول مجزای `trust_calibration_monitoring_snapshots` نگه می‌دارند. `window_id` برای هر نسخه Policy یکتا است؛ Retry با محتوای دقیقاً یکسان idempotent و استفادهٔ مجدد با محتوای متفاوت رد می‌شود. Migration افزایشی آن `0007_trust_cal_drift` است. داشبورد صفحهٔ «تاریخچه Calibration Trust» را جدا از Snapshotهای PSI/Latency نشان می‌دهد.

آستانه‌های پیش‌فرض صرفاً نقطهٔ شروع نرم‌افزاری‌اند؛ برای هر Deployment باید با دادهٔ واقعی مجاز، استقلال Label، میزان کلاس‌ها، تغییر دستگاه/فصل/Operating Mode و SLOهای مصوب بازتنظیم شوند. Alert routing مرکزی، OpenTelemetry/SIEM، Calibration Drift واقعی و اقدام خودکار روی Policy در این مرحله پیاده نشده‌اند.
## ۹. اجرای دوره‌ای پایش از CLI

پس از بارگذاری Policy نسخه‌دار، می‌توان خروجی هر Window را در یک CSV پس از Inference صادر و با فرمان `iot-integrity-trust-monitor` ارزیابی و ذخیره کرد. این فرمان احتمال‌های ثبت‌شده را از مسیر Predictor دوباره محاسبه نمی‌کند؛ فقط هویت Policy را Verify می‌کند و Label را در مرحلهٔ مستقل Calibration Drift مصرف می‌کند.

```bash
iot-integrity-trust-monitor \
  --model-name sensor-trust \
  --model-version 1.0.0 \
  --model-registry-dir artifacts/model-registry \
  --window-id site-a-window-0001 \
  --evaluation-csv reports/site-a-window.csv \
  --sqlite-path data/iot_integrity.sqlite3 \
  --fail-on-non-ok
```

CSV باید دقیقاً هشت ستون زیر را داشته باشد:
`model_name`, `model_version`, `policy_sha256`, `dataset_fingerprint`, `label_policy_fingerprint`, `calibrated_trust_probability`, `label` و `message_authentic`. هویت هر ردیف با Registry باید تطبیق کند. فایل به 64 MiB و تعداد ردیف به `--max-rows` محدود است؛ Header تکراری، Label خارج از ۰/۱، Probability نامتناهی/خارج از [۰,۱]، و احراز ناموفق با Label یا Probability غیرصفر Fail-Closed می‌شوند.

برای PostgreSQL به‌جای `--sqlite-path` از `--postgres` و `IOT_POSTGRES_URL` استفاده کنید. جدول `trust_calibration_monitoring_snapshots` باید قبلاً با Alembic Migration `0007_trust_cal_drift` ساخته شده باشد؛ CLI هیچ Migration یا DDL در حالت Runtime اجرا نمی‌کند.

`--fail-on-non-ok` بعد از Persist کردن گزارش، برای `alert` یا `insufficient_samples` کد ۲ می‌دهد؛ بدون آن نیز status دقیق در JSON و تاریخچه ذخیره می‌شود. خطای ثبت/اعتبارسنجی کد ۱ می‌دهد. خطاهای اتصال به دیتابیس به‌صورت Type-only گزارش می‌شوند تا DSN و Credentialها در خروجی افشا نشوند.


