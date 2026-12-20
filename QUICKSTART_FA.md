<div dir="rtl" align="right">

# شروع سریع فارسی

## ۱. پیش‌نیازها

- Python 3.11 یا جدیدتر
- Git
- حداقل ۲ گیگابایت فضای آزاد برای اجرای نمونه‌ها
- دسترسی مدیریتی برای نصب بسته‌ها فقط در صورت نیاز سیستم

## ۲. دریافت مخزن

```bash
git clone https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit.git
cd IoT-sensor-integrity-mentor-kit
```

## ۳. ساخت محیط مجازی

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

Linux / macOS:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

## ۴. نصب وابستگی‌ها

```bash
pip install -e ".[dev]"
```

اگر بسته نصب نشد، نسخه Python و خروجی کامل خطا را ثبت کنید. از نصب تصادفی نسخه‌های ناسازگار خودداری کنید.

## ۵. اجرای آزمون‌ها

```bash
pytest -q
```

## ۶. اجرای اولین آزمایش

فرمان‌های CLI پس از تکمیل پیاده‌سازی در این سند به‌روز می‌شوند. در وضعیت فعلی، از تست‌های کوچک کد برای اطمینان از نصب استفاده کنید و تا پیش از ثبت موفقیت آزمون CLI، اجرای یک فرمان تولید دیتاست را تضمین‌شده فرض نکنید.

## ۷. اصول ایمنی و صحت آزمایش

- فقط از داده مصنوعی یا مجموعه‌داده‌ای استفاده کنید که مجوز استفاده از آن را بررسی کرده‌اید.
- هیچ پیام یا تغییری به حسگر یا سامانه عملیاتی ارسال نکنید.
- فایل داده اولیه را حفظ و نسخه دستکاری‌شده را جداگانه ذخیره کنید.
- زمان دستگاه، زمان رویداد و زمان دریافت را با هم اشتباه نگیرید.
- از ورود `original_value`، `attack_type` یا سایر برچسب‌های حقیقت مبنا به ویژگی‌های مدل جلوگیری کنید.
- برای ارزیابی، داده‌های یک رخداد یا پنجره‌های هم‌پوشان را میان آموزش و آزمون تقسیم نکنید.

## ۸. راهنماهای بعدی

- [راهنمای معماری](docs/architecture_fa.md)
- [امنیت و احراز هویت](docs/SECURITY_AUTHENTICATION_FA.md)
- [فرهنگ داده](docs/data_dictionary_fa.md)
- [پروتکل ارزیابی](docs/evaluation_protocol_fa.md)
- [وضعیت پروژه](PROGRESS.md)

</div>
