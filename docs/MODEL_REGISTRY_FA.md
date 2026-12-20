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

## محدوده و الزامات استقرار

این نسخه local metadata registry با قفل فایل cross-platform است؛ چند Thread/Process روی یک پوشه محلی به‌ترتیب ثبت می‌کنند و به‌روزرسانی `registry.json` با یک Lock مشترک انجام می‌شود. زمان انتظار قفل به‌صورت پیش‌فرض ۳۰ ثانیه است و در Constructor قابل تنظیم است. کنترل دسترسی رجیستری، artifact signing با کلید مستقل، SBOM، امضای provenance، promotion/rollback، deployment orchestration و retention policy در این نسخه پیاده نشده‌اند. این قفل برای Processهای روی یک میزبان و فایل‌سیستم محلی طراحی شده است؛ برای چند میزبان/چند Region به Object Storage و سرویس قفل/Metadata تراکنشی نیاز دارید. برای Production پوشه باید دسترسی محدود، backup، audit و کنترل تغییر داشته باشد.

## آزمون

```bash
pytest -q tests/test_model_registry.py
```

آزمون‌ها ثبت/بازیابی، idempotency، immutable version، tamper detection، ورودی نامعتبر، metric غیرمتناهی، schema ناسازگار Index و ثبت هم‌زمان شش Process مستقل بدون Lost Update را بررسی می‌کنند.

</div>
