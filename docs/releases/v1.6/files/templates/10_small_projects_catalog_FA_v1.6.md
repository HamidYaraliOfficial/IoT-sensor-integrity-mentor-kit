# ده پروژه کوچک عملی — نسخه ۱٫۶

هر پروژه باید با داده مجاز/مصنوعی اجرا شود و خروجی قابل بازبینی داشته باشد.
## پروژه 01: قرارداد داده و اعتبارسنجی
**هدف:** تعریف schema، واحد، timestamp و گزارش کیفیت
**معیار پذیرش:** پذیرش schema نامعتبر و حفظ داده خام
**تحویل:** کد/پیکربندی، داده و metadata، تست، گزارش خطا و محدودیت.

## پروژه 02: امضای پیام و کنترل Replay
**هدف:** HMAC-SHA256، Timestamp، Nonce و Sequence
**معیار پذیرش:** تغییر بدنه و nonce تکراری به‌درستی رد شوند
**تحویل:** کد/پیکربندی، داده و metadata، تست، گزارش خطا و محدودیت.

## پروژه 03: Baseline آماری
**هدف:** Robust Z-score و Rate of Change روی داده سالم/حمله‌ای
**معیار پذیرش:** گزارش score، threshold، FP و FN
**تحویل:** کد/پیکربندی، داده و metadata، تست، گزارش خطا و محدودیت.

## پروژه 04: آشکارسازی Replay
**هدف:** تفکیک event_time و received_at و ردیابی source record
**معیار پذیرش:** مقایسه retry مشروع و replay با سیاست مشخص
**تحویل:** کد/پیکربندی، داده و metadata، تست، گزارش خطا و محدودیت.

## پروژه 05: تشخیص Freeze
**هدف:** rolling variance و run-length با پنجره‌های مختلف
**معیار پذیرش:** تحلیل تأخیر و هشدار کاذب در وضعیت پایدار
**تحویل:** کد/پیکربندی، داده و metadata، تست، گزارش خطا و محدودیت.

## پروژه 06: پایش Drift
**هدف:** EWMA یا CUSUM به‌عنوان توسعه کنترل‌شده
**معیار پذیرش:** تحلیل نرخ drift و نرخ هشدار کاذب
**تحویل:** کد/پیکربندی، داده و metadata، تست، گزارش خطا و محدودیت.

## پروژه 07: ناسازگاری چندحسگری
**هدف:** Sensor dependency graph و residual فرایندی
**معیار پذیرش:** تعریف فرض رابطه و تأخیر؛ عدم ادعای علیت صرفاً از correlation
**تحویل:** کد/پیکربندی، داده و metadata، تست، گزارش خطا و محدودیت.

## پروژه 08: Dataset Card و نسخه‌بندی
**هدف:** ساخت metadata، hash، Seed و label provenance
**معیار پذیرش:** تولید کارت مشخصات کامل و بازتولید داده
**تحویل:** کد/پیکربندی، داده و metadata، تست، گزارش خطا و محدودیت.

## پروژه 09: ارزیابی رخداد
**هدف:** تطبیق alarm interval و attack event
**معیار پذیرش:** Event Recall، Detection Delay و false alarms/time
**تحویل:** کد/پیکربندی، داده و metadata، تست، گزارش خطا و محدودیت.

## پروژه 10: مخزن شواهد SQLite
**هدف:** ذخیره measurement، event، prediction و experiment
**معیار پذیرش:** Backup/Restore و traceability موفق
**تحویل:** کد/پیکربندی، داده و metadata، تست، گزارش خطا و محدودیت.

## بسته کدهای قابل اجرا
نمونه کد هر ده پروژه در مخزن و همراه آزمون انتها‌به‌انتها نگهداری می‌شود:
- کدها: `examples/small_projects/projects.py` و `examples/small_projects/run_all.py`
- آزمون‌ها: `tests/test_small_projects.py`
- راهنمای فارسی: `examples/small_projects/README_FA.md`

### اجرای همه پروژه‌ها
```bash
python -m pip install -e ".[dev]"
python -m examples.small_projects.run_all --seed 42 --output-dir artifacts/small_projects
```

### اجرای یک پروژه
```bash
python -m examples.small_projects.run_all --project 04 --seed 42
```

تمام ورودی‌ها مصنوعی و آموزشی‌اند. کلید HMAC پروژه ۰۲ یک کلید عمومیِ نمونه است و نباید در Production استفاده شود؛ Nonce Store نمونه نیز حافظه‌ای است. سایر پروژه‌ها نیز Baseline آموزشی‌اند و جایگزین آزمون میدانی/HIL نیستند.