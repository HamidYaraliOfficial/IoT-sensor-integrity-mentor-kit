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

---

# الحاقیه ممیزی نهایی مخزن — وضعیت نسخه ۱٫۶

**شاخه بررسی‌شده:** `main`  
**Commit مبنای شواهد CI:** `b7e2e5f6cfaa78d46e6e8a42b55a84bfb220429d94050402b3ded436f9989315`

این بخش، نتیجه تاریخی نسخه ۱٫۴ را حذف نمی‌کند؛ وضعیت فعلی مخزن را با شواهد جدیدتر ثبت می‌کند.

## ۱. ساختار و محتوای مخزن

- README، Quickstart، Installation Guide، Progress و ماتریس پوشش ۱۷۱ الزام موجودند.
- کد Python در `src/`، آزمون‌ها در `tests/`، Schemaهای SQLite/PostgreSQL، مستندات، نمودارها و بسته‌های انتشار نسخه‌های ۱٫۳ تا ۱٫۶ در مسیرهای مستقل قرار دارند.
- بسته نسخه ۱٫۶ در مخزن موجود است و Manifest، Checksum و گزارش QA دارد.
- راهنمای کدبه‌کد احراز هویت، راهنمای API، OIDC/RBAC و Runbook چرخش/ابطال کلید از README قابل دسترسی‌اند.

## ۲. شواهد CI و امنیت

| کنترل | Run | نتیجه |
|---|---:|---|
| Python CI؛ Python 3.11/3.12، API، Redis و PostgreSQL | #50741637854 | PASS؛ پنج Job از پنج |
| Windows/Ubuntu؛ Python 3.11/3.12 | #50741637843 | PASS؛ چهار Runner از چهار |
| Gitleaks؛ اسکن تاریخچه | #50741637844 | PASS |
| SBOM و ممیزی وابستگی‌های ثالث | #50741637826 | PASS |
| Benchmark تکرارپذیر ۳ Seed × ۳ Level × ۶ Detector | #50741637868 | PASS |

این نتایج، Runnerهای GitHub-hosted و سناریوهای تست‌شده را پوشش می‌دهند؛ به‌معنی پذیرش دستی روی Desktop، Gateway/HIL، بار Production یا داده میدانی نیستند.

## ۳. ممیزی Branchها و همکاری

- ۱۲ Branch غیر اصلی با `main` مقایسه شدند.
- شاخه محیط‌سازی، کد و تست‌هایی داشت که محتوای آن‌ها با `main` یکسان بود؛ تغییرات README/Progress/Matrix آن شاخه قدیمی‌تر بودند.
- شاخه Model Registry نسخه قدیمی‌تری از پیاده‌سازی و تست داشت؛ نسخه کامل‌تر فعلی در `main` موجود است. انتقال آن شاخه باعث عقب‌گرد می‌شد.
- Branchهای Dependabot بررسی‌شده فایل‌هایی داشتند که با نسخه فعلی `main` یکسان بودند.
- در زمان بررسی، Pull Request و Issue باز در مخزن مشاهده نشد.

## ۴. کنترل‌های باقی‌مانده

| کنترل | وضعیت فعلی | محدودیت یا اقدام لازم |
|---|---|---|
| Branch protection برای `main` | BLOCKED | مقدار `protected=false` است؛ تنظیم آن به مجوز مدیریتی Repository نیاز دارد که اتصال فعلی ندارد |
| Required status checks | BLOCKED | تا فعال‌سازی Branch Protection، اجباری نیستند |
| Dependabot alerts/security updates | نیازمند تأیید تنظیمات حساب | وجود Workflow به‌تنهایی فعال بودن همه هشدارهای حساب را ثابت نمی‌کند |
| License محتوا و داده خارجی | Partial | GPL-3 در ریشه است؛ حقوق مستندات/تصاویر/داده ثالث باید موردی بازبینی شود |
| ZIPهای حجیم نسخه‌های ۱٫۴ و ۱٫۵ | هشدار حجمی تاریخی | به‌ترتیب حدود ۷۲٫۳۱ و ۵۶٫۸۵ MB؛ Git LFS یا روش توزیع جایگزین نیازمند تصمیم مالک است |
| Production hardening | Partial | TLS termination، KMS/Vault/HSM، SIEM/WORM، Redis Failover، Rate Limiting و DR به زیرساخت عملیاتی نیاز دارند |
| پذیرش Desktop و HIL | Not tested | باید روی میزکار و Gateway واقعی اجرا شود |

## ۵. نتیجه ممیزی

ساختار نسخه ۱٫۶، فایل‌های انتشار و گردش CI روی Commit آزموده‌شده شواهد موفق دارند. شاخه‌های قدیمی بررسی شدند و موردی که نیازمند Merge ایمن باشد پیدا نشد. مخزن از نظر CI، اسکن Secret و آزمون محیط تمیز وضعیت موفق دارد؛ اما به‌دلیل Branch Protection غیرفعال، کنترل‌های Production و پذیرش میدانی، **مخزن را Production-ready یا تمام الزامات پروژه را Done اعلام نمی‌کنیم**.

