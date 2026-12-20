# کاتالوگ ده پروژه عملی — نسخه ۱٫۴

این پروژه‌ها در محیط آفلاین و با داده مصنوعی یا دارای مجوز اجرا می‌شوند. هر تحویل باید شامل کد، تست، داده نمونه، تنظیمات و گزارش محدودیت باشد.

| # | پروژه | هدف | معیار پذیرش |
|---:|---|---|---|
| ۱ | قرارداد داده حسگر | Schema، واحد، زمان و اعتبارسنجی | داده نامعتبر رد و نسخه خام حفظ شود |
| ۲ | اصالت و تازگی پیام | HMAC، Timestamp، Nonce و Sequence | تغییر بدنه و Nonce تکراری شناسایی شود |
| ۳ | Baseline آماری | Robust Z-score و نرخ تغییر | Score، threshold، FP و FN ثبت شوند |
| ۴ | تشخیص Replay | تفکیک event_time و received_at | Retry مشروع و Replay با سیاست مستند تفکیک شوند |
| ۵ | تشخیص Freeze | واریانس پنجره و طول run | اثر طول پنجره و هشدار کاذب تحلیل شود |
| ۶ | پایش Drift | EWMA یا CUSUM | نرخ Drift و هشدار کاذب در split مستقل گزارش شود |
| ۷ | ناسازگاری چندحسگری | Dependency graph و residual | فرض رابطه و تأخیر مستند؛ correlation با علیت اشتباه نشود |
| ۸ | Dataset Card | منشأ، برچسب، Seed و Hash | داده با Generator Version و Seed بازتولید شود |
| ۹ | Event Evaluation | تطبیق بازه هشدار و رخداد | Event Recall، Delay و False Alarms/Time محاسبه شود |
| ۱۰ | مخزن شواهد SQLite | ثبت measurement، event، prediction و experiment | Backup/Restore و traceability موفق باشد |

## قالب تحویل اجباری
۱. README هدف، پیش‌نیاز و فرمان اجرا؛ ۲. Seed و فایل پیکربندی؛ ۳. داده و Data Card؛ ۴. تست‌های مثبت/منفی؛ ۵. خروجی ماشین‌خوان و نمودار؛ ۶. گزارش معیار و تحلیل خطا؛ ۷. محدودیت‌ها.