<div dir="rtl" align="right">

# رجیستری نسخه و یکپارچگی Artifact مدل

این ماژول یک رجیستری فایل‌محور محلی برای ثبت Metadata و checksum مدل فراهم می‌کند. فایل Artifact را ذخیره می‌کند، نسخه را immutable نگه می‌دارد و پیش از اعتماد به فایل، SHA-256 آن را بررسی می‌کند. این قابلیت، Model Registry کامل سازمانی یا سامانه استقرار مدل نیست.

## نمونه

```python
import hashlib
from iot_sensor_integrity.registry import ModelArtifactRegistry

registry = ModelArtifactRegistry("artifacts/model-registry")
record = registry.register(
    "models/weights.bin",
    model_name="sensor-integrity-detector",
    version="1.0.0",
    algorithm="lstm",
    framework="pytorch",
    metrics={"f1": 0.94, "false_alarm_rate": 0.02},
    parameters={"hidden_size": 64, "seed": 42},
    dataset_fingerprint=hashlib.sha256(b"dataset-v1").hexdigest(),
    tags={"stage": "research", "owner": "ml-team"},
)

print(record["sha256"])
print(registry.verify("sensor-integrity-detector", "1.0.0"))
```

## ویژگی‌های ایمنی و یکپارچگی

- نسخهٔ ثبت‌شده immutable است؛ ثبت مجدد همان نام/نسخه با bytes متفاوت رد می‌شود.
- Artifact با نام محتوی SHA-256 در ساختار پوشه‌ای امن کپی می‌شود.
- مسیرهای شناسه و مسیر نهایی با root رجیستری محدود می‌شوند.
- Index با نوشتن موقت و atomic replace به‌روزرسانی می‌شود.
- فایل `.registry.lock` با کتابخانه `filelock` ایجاد می‌شود تا دو Process هم‌زمان نتوانند Index را روی هم overwrite کنند.
- Initialization رجیستری نیز زیر همان Lock انجام می‌شود تا نوشتن دیرهنگام Index خالی، رکورد تازه را از بین نبرد.
- Metadata باید JSON-compatible باشد و Metricها فقط مقادیر عددی متناهی می‌پذیرند.
- متد verify اندازه فایل و checksum را دوباره بررسی می‌کند.
- این کد هیچ pickle، joblib، TorchScript یا فایل ناشناس دیگری را deserialize یا execute نمی‌کند.

## ساختار فایل

```text
model-registry/
├── registry.json
└── artifacts/
    └── sensor-integrity-detector/
        └── 1.0.0/
            └── <sha256>.bin
```

## ثبت و بازیابی Policy کالیبره‌شدهٔ Sensor Trust

Policy کالیبره‌شده نیز به‌صورت یک Artifact JSON نسخه‌دار در همان Registry ذخیره می‌شود. هیچ فایل اجرایی، pickle یا joblib برای این نوع Artifact استفاده نمی‌شود؛ فایل JSON فقط پس از Verify کردن SHA-256 و سپس اعتبارسنجی Schema نسخه ۱ به شیء Policy تبدیل می‌شود.

~~~python
from iot_sensor_integrity.registry import (
    ModelArtifactRegistry,
    register_sensor_trust_policy,
    load_sensor_trust_policy,
)

registry = ModelArtifactRegistry("artifacts/model-registry")

# policy از چهار Split مستقل و Labelهای دارای Ground Truth ساخته شده است.
record = register_sensor_trust_policy(
    registry,
    policy,
    model_name="sensor-trust",
    version="1.0.0",
    # Hash canonical bundle: all four splits, feature values, labels and group IDs.
    dataset_fingerprint="<sha256-of-approved-calibration-bundle>",
    # Hash of the reviewed labeling rubric/protocol used to assign trusted/untrusted labels.
    label_policy_fingerprint="<sha256-of-labeling-protocol>",
)

# Verify + strict JSON/schema validation before use.
loaded_policy = load_sensor_trust_policy(
    registry,
    model_name="sensor-trust",
    version="1.0.0",
)
print(record["sha256"])
~~~

قواعد این مسیر:

- زوج `model_name@version` immutable است؛ تغییر هر وزن، Platt parameter یا Operating Threshold مستلزم Version جدید است.
- ثبت Policy بدون دو SHA-256 متوقف می‌شود: `dataset_fingerprint` برای Bundle canonical هر چهار Split (Featureها، Labelها و Group IDها) و `label_policy_fingerprint` برای Rubric/پروتکل بازبینی‌شدهٔ برچسب‌گذاری.
- هر دو Fingerprint علاوه بر Metadata رجیستری داخل Envelope JSON نیز ذخیره می‌شوند. Load باید Envelope، Schema Version و تطبیق هر دو Fingerprint با Index رجیستری را تأیید کند؛ تغییر تنها Index نیز شناسایی می‌شود.
- Metadata رجیستری، نوع Artifact، Schema Version و Method را مشخص می‌کند؛ payload Policy شامل Label Contract، Split/Group Counts، Operating Metrics، Holdout Reliability Metrics و Decision Threshold است.
- Load ابتدا Metadata و مسیر/اندازه/Hash را بررسی می‌کند؛ سپس JSON duplicate-key و ثابت‌های عددی غیرمجاز را رد کرده و فقط Schema شناخته‌شده را می‌پذیرد.
- امضای دیجیتال یا provenance مستقل همچنان وجود ندارد؛ کنترل Hash در برابر تغییر فایل با index معتبر است و Registry محلی باید مورد اعتماد و محافظت‌شده باشد.

### اجرای آنلاین

`OnlineSensorIntegrityMonitor` می‌تواند Policy تأییدشده را مستقیماً از Registry بارگذاری کند:

~~~python
from iot_sensor_integrity.detection import OnlineSensorIntegrityMonitor

monitor = OnlineSensorIntegrityMonitor()
monitor.load_trust_policy(
    registry,
    model_name="sensor-trust",
    version="1.0.0",
)
result = monitor.predict_trust(feature_batch)
print(result["calibrated_trust_probability"])
print(result["trust_policy"])  # model_name, version, SHA-256
~~~

اگر Policy بارگذاری نشده باشد، Prediction با خطا متوقف می‌شود. پس از Restart نیز Policy از Snapshot متغیر جریان بازیابی نمی‌شود؛ باید همان Version دوباره از Registry Verify و Load شود. در نتیجه هویت Policy همراه هر خروجی online قابل ممیزی است. نتیجهٔ Trust فقط نسبت به Label عملیاتی کالیبره‌شده معنا دارد و اثبات صحت فیزیکی حسگر نیست.

## محدوده و الزامات استقرار

این نسخه local metadata registry با قفل فایل cross-platform است؛ چند Thread/Process روی یک پوشه محلی به‌ترتیب ثبت می‌کنند و به‌روزرسانی `registry.json` با یک Lock مشترک انجام می‌شود. زمان انتظار قفل به‌صورت پیش‌فرض ۳۰ ثانیه است و در Constructor قابل تنظیم است. کنترل دسترسی رجیستری، artifact signing با کلید مستقل، SBOM، امضای provenance، promotion/rollback، deployment orchestration و retention policy در این نسخه پیاده نشده‌اند. این قفل برای Processهای روی یک میزبان و فایل‌سیستم محلی طراحی شده است؛ برای چند میزبان/چند Region به Object Storage و سرویس قفل/Metadata تراکنشی نیاز دارید. برای Production پوشه باید دسترسی محدود، backup، audit و کنترل تغییر داشته باشد.

## آزمون

```bash
pytest -q tests/test_model_registry.py
```

آزمون‌ها ثبت/بازیابی، idempotency، immutable version، tamper detection، ورودی نامعتبر، metric غیرمتناهی، schema ناسازگار Index و ثبت هم‌زمان شش Process مستقل بدون Lost Update را بررسی می‌کنند. مسیر Policy کالیبره‌شده نیز در `tests/test_trust_policy_registry.py` با Envelope نسخه‌دار، دو Fingerprint، Hash verification، Tamper هم‌اندازه، تغییر Metadata provenance، Duplicate JSON Key، رد Artifact عمومی، immutable round-trip، اجرای Online پس از بارگذاری مجدد و ذخیره SHA در Monitoring Snapshot آزموده شده است.

</div>
