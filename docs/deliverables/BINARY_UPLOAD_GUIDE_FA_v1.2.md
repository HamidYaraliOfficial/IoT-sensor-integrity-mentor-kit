<div dir="rtl" align="right">

# راهنمای انتقال همه فایل‌های نسخه ۱٫۲ به GitHub

## وضعیت فعلی

فایل‌های باینری نسخه ۱٫۲ در این محیط تولید و QA شده‌اند، اما ابزار GitHub متصل در این نشست API بارگذاری مستقیم فایل باینری یا Release Asset را ارائه نمی‌کند. برای انجام انتقال بدون بازسازی فایل‌ها، اسکریپت PowerShell کنار آرشیو کامل قرار می‌گیرد و عملیات Git را روی رایانه‌ای انجام می‌دهد که GitHub CLI به حساب شما متصل است.

## پیش‌نیازها

۱. نصب Git for Windows  
۲. نصب GitHub CLI  
۳. ورود به حساب دارای دسترسی Push با دستور زیر در PowerShell:

    gh auth login --hostname github.com --web

## دو فایل لازم

این دو فایل را در یک پوشه قرار دهید:

- IoT_Sensor_Integrity_Deliverables_FA_v1.2.zip
- UPLOAD_TO_GITHUB_v1.2.ps1

SHA-256 آرشیو مورد انتظار:

    06be407b25b0001198b1d929d16543c4ddef93ea567e1940cc606c5c8e596f50

## اجرای انتقال

در PowerShell به پوشه فایل‌ها بروید و اجرا کنید:

    Set-ExecutionPolicy -Scope Process Bypass
    .\UPLOAD_TO_GITHUB_v1.2.ps1

در صورت وجود مخزن در مسیر دیگری:

    .\UPLOAD_TO_GITHUB_v1.2.ps1 -RepoPath "C:\Projects\IoT-sensor-integrity-mentor-kit"

اسکریپت به‌صورت خودکار SHA-256 آرشیو را کنترل می‌کند، احراز هویت GitHub را می‌سنجد، شاخه main را به‌روز می‌کند، ZIP را استخراج می‌کند، تعداد فایل‌ها را کنترل می‌کند و ۵۹ باینری (۲۹ PDF، ۲۷ DOCX، دو PPTX و ZIP) را در یک commit به origin/main Push می‌کند.

## محل فایل‌ها پس از انتشار

مسیر اصلی:

    docs/releases/v1.2/

محتوای استخراج‌شده در:

    docs/releases/v1.2/files/

**مهم:** تا زمان اجرای موفق اسکریپت، فایل‌های باینری در GitHub بارگذاری‌شده محسوب نمی‌شوند. پس از اجرای موفق، این مسیر را باز کنید:

https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/tree/main/docs/releases/v1.2

</div>