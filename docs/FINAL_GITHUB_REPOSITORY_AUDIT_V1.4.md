<div dir="rtl" align="right">

# ممیزی مخزن GitHub — نسخه ۱٫۴

## هویت مخزن

- Repository: `HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit`
- Branch انتشار: `main`
- زبان مستندات: فارسی
- زبان کد: Python

## نقاط مثبت

- README، Quickstart، Progress و نقشه مستندات موجودند.
- CI برای Python و lint/test وجود دارد.
- کد، تست‌ها، Schemaها، منابع، نمودارهای Mermaid و مستندات امنیتی در مخزن تفکیک شده‌اند.
- `.env.example` و `.gitignore` وجود دارند.
- خروجی باینری نسخه ۱٫۳ به‌صورت مستقیم در `docs/releases/v1.3/files/` commit شده است.
- انتشار نسخه ۱٫۴ از مسیر GitHub Actions طراحی شده تا فایل‌های تولیدشده نیز در همان مخزن commit شوند.

## کنترل‌های باقیمانده

| کنترل | وضعیت | اقدام |
|---|---|---|
| README و Quickstart | Partial | به‌روزرسانی لینک‌ها و ساختار نسخه ۱٫۴ |
| فایل‌های باینری v1.3 | Done | حفظ و کنترل hash |
| فایل‌های باینری v1.4 | Pending until Actions commit | بررسی tree پس از اجرای workflow |
| Secret scanning | نیازمند اجرای رسمی | بررسی فایل‌ها و Git history با ابزار Secret Scanning |
| License | تصمیم صاحب پروژه لازم است | تفکیک مجوز کد/مستندات/داده |
| Git LFS و حجم داده | باید کنترل شود | داده بزرگ/مجوزنامشخص وارد Git نشود |
| Branch protection | نیازمند تنظیم صریح مالک | بدون تغییر خودکار سطح دسترسی |
| Dependabot/Dependency Review | قابل فعال‌سازی | افزودن policy و بررسی سازگاری |
| CI docs build | workflow انتشار نسخه ۱٫۴ | افزودن QA تصاویر و RTL به gate |

## اصل انتشار

صرف وجود workflow یا سورس تولید سند به معنی انتشار خروجی باینری نیست. وضعیت نسخه ۱٫۴ تنها زمانی `Published` محسوب می‌شود که commit نهایی GitHub Actions در `main` وجود داشته باشد و tree مخزن، شمار فایل‌ها و CI موفق را تأیید کند.

**نتیجه ممیزی:** ساختار مخزن و انتشار نسخه ۱٫۳ تأیید شده است؛ ممیزی نهایی نسخه ۱٫۴ پس از commit خودکار باینری‌ها انجام می‌شود.