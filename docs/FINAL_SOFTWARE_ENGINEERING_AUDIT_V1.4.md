<div dir="rtl" align="right">

# ممیزی مهندسی نرم‌افزار — نسخه ۱٫۴

## شواهد موجود در مخزن

پروژه Python ماژولار است و اجزای فعلی شامل شبیه‌سازی حسگر، تولید دیتاست، شش تبدیل حمله، اعتبارسنجی داده، ویژگی زمانی، تشخیص آماری، مدل‌های ML کلاسیک، معیارهای Point/Event، CLI، احراز هویت HMAC و ذخیره‌سازی SQLite هستند.

ماژول‌های قابل مشاهده:

- `src/iot_sensor_integrity/simulation/`
- `src/iot_sensor_integrity/attacks/`
- `src/iot_sensor_integrity/ingestion/`
- `src/iot_sensor_integrity/features/`
- `src/iot_sensor_integrity/detection/`
- `src/iot_sensor_integrity/evaluation/`
- `src/iot_sensor_integrity/security/`
- `src/iot_sensor_integrity/database/`
- `src/iot_sensor_integrity/cli/`

## یافته‌های مثبت

- اعتبارسنجی ورودی در detector آماری و ML وجود دارد.
- `classical_ml.py` ستون‌های Ground Truth را از ورودی مدل منع می‌کند.
- در `SQLiteStore` دستورات SQL پارامتری استفاده شده‌اند.
- داده Replay از نظر `source_record_id` قابل نگهداری است و مستندات آن این نکته را روشن می‌کنند.
- Seed و metadata در مولد دیتاست وجود دارند.
- تست واحد و Ruff در GitHub Actions فعال‌اند.

## محدودیت‌های قطعی

- تشخیص آماری فعلی یک Baseline univariate است؛ detector عمومی همه حملات نیست.
- Isolation Forest و Random Forest در مسیر اختیاری/نمونه قرار دارند؛ آموزش و benchmark کامل تمام مدل‌های فهرست‌شده اثبات نشده است.
- MLP، CNN، LSTM، GRU و Autoencoder هنوز pipeline اجرایی و مقایسه علمی کامل ندارند.
- REST API، داشبورد و MQTT زنده در نسخه فعلی تکمیل نشده‌اند.
- Replay Guard حافظه‌ای برای چند Worker یا چند میزبان کافی نیست.
- مدیریت کلید Production، Rotation/Revocation و اتصال KMS/HSM توسعه می‌خواهد.
- PostgreSQL/TimescaleDB در مسیر اتصال و integration test کامل نیست.

## چک‌لیست مهندسی

| کنترل | وضعیت ممیزی | اقدام بعدی |
|---|---|---|
| جداسازی ماژول‌ها | Partial/موجود | تکمیل config، logging و interfaces مشترک |
| Type Hints و Docstrings | موجود در بخش‌های بررسی‌شده | audit کل پکیج با Ruff/mypy |
| ورودی نامعتبر | بخشی از ماژول‌ها کنترل دارند | fuzz/property-based tests |
| Logging | نیازمند ممیزی سراسری | structured logging و correlation ID |
| Security | HMAC و پارامتری‌بودن SQL | replay store مشترک و key lifecycle |
| Unit Tests | موجود | پوشش مرزی تمام شش attack و metrics |
| Integration Tests | Partial | pipeline کامل generator→attack→detect→eval→DB |
| Performance Tests | Incomplete | زمان/حافظه/latency با datasetهای چنداندازه |
| Packaging | pyproject/requirements موجود | نصب روی محیط تمیز Windows/Linux |
| Documentation build | نسخه ۱٫۴ دارای workflow انتشار | آزمون regression رندر و RTL |

**نتیجه ممیزی:** هسته آموزشی/آفلاین قابل استفاده است؛ محصول Production یا پلتفرم زنده نیست. هر توسعه بعدی باید با تست یکپارچه و پذیرش کاربر جدید همراه باشد.

## افزوده‌های نسخه ۱٫۴: baseline آماری، اعتماد حسگر و Deep Learning

### Statistical baselines
ماژول advanced_detectors.py شامل EWMA، CUSUM دوطرفه، IQR با مرجع مستقل، Stuck-at و multi-detector vote fusion است. تست‌ها تغییر پله‌ای، انحراف پایدار، outlier، انجماد، مقادیر missing و پارامتر نامعتبر را بررسی می‌کنند.

### Sensor Trust Score
ماژول trust_score.py پنج مؤلفه اصالت پیام، تازگی، کیفیت سیگنال، سازگاری فیزیکی و قابلیت اتکای تاریخی را به شاخص ۰ تا ۱ تبدیل می‌کند. این شاخص heuristic است؛ احتمال کالیبره‌شده یا اثبات صحت فیزیکی نیست. وزن‌ها calibration نشده‌اند.

### Optional Deep Learning
ماژول deep_learning.py ساختارهای MLP، CNN1D، LSTM، GRU و Sequence Autoencoder، آموزش با early stopping، predict_proba و reconstruction score را فراهم می‌کند. PyTorch فقط در extra اختیاری deep-learning اضافه شده است.

### شواهد آزمون
در محیط توسعه با PyTorch CPU، ۲۴ تست واحد برای detectorها، trust score و مدل‌های عمیق موفق بوده‌اند. این تست‌ها benchmark تشخیص نیستند. Benchmark، calibration، class weighting، uncertainty، XAI، cross-domain و profiling همچنان Pending هستند.
