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

این نسخه local metadata registry با یک writer process است. برای چند writer باید قفل یا datastore تراکنشی اضافه شود. کنترل دسترسی رجیستری، artifact signing با کلید مستقل، SBOM، امضای provenance، promotion/rollback، deployment orchestration و retention policy در این نسخه پیاده نشده‌اند. برای Production پوشه باید دسترسی محدود، backup، audit و کنترل تغییر داشته باشد.

## آزمون

```bash
pytest -q tests/test_model_registry.py
```

آزمون‌ها ثبت/بازیابی، idempotency، immutable version، tamper detection، ورودی نامعتبر، metric غیرمتناهی و schema ناسازگار Index را بررسی می‌کنند.

</div>
