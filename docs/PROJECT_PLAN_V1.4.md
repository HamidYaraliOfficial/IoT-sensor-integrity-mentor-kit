# برنامه اجرایی و وابستگی‌های نسخه نهایی

| فاز | خروجی | وابستگی | وضعیت فعلی | معیار بستن |
|---|---|---|---|---|
| P0 | نیازمندی رسمی و ماتریس ۱۷۱ الزام | پروپوزال/پرامپت مادر | Partial | همه موارد trace و owner/status داشته باشند |
| P1 | محتوای آموزشی و فایل‌های قابل ویرایش | نقشه دروس | Partial | ۱۹ جلسه با متن تدریس/تمرین/پاسخ/اسلاید عمیق |
| P2 | شبیه‌ساز و شش حمله | مدل داده و threat model | Partial | tests و data quality برای هر سناریو |
| P3 | روش‌های آماری و ML | ویژگی‌سازی و split | Partial | benchmark قابل بازتولید |
| P4 | Deep Learning و advanced AI | دیتاست مجاز و evaluation protocol | Pending | MLP/CNN/LSTM/GRU/Autoencoder و analysis |
| P5 | Database | data schema و repositories | Partial | SQLite + PostgreSQL integration/restore/load tests |
| P6 | پروژه end-to-end | P2 تا P5 | Partial | user acceptance test کامل |
| P7 | پژوهش و گزارش علمی | benchmark و منابع | Partial | claim-evidence matrix و DOI verified |
| P8 | security/privacy/CI | codebase و repo permissions | Partial | secret/dependency scan و branch policy |
| P9 | PDF/DOCX/PPTX و QA | محتوا و assets | Partial | visual regression و RTL check همه فایل‌ها |
| P10 | انتشار GitHub | CI green و QA pass | Pending for v1.4 | binaries in main + commit + tree + checksums |
| P11 | پذیرش مستقل کاربر | Quickstart و بسته نهایی | Pending | Windows و Ubuntu test logs |

## وابستگی‌های بحرانی
۱. دیتاست واقعی و مجوز آن پیش از ادعای benchmark.
۲. Feature Pipeline و leakage checks پیش از آموزش مدل‌های پیچیده.
۳. Event Ground Truth و matching rule پیش از Event Metrics.
۴. PostgreSQL connector و schema قبل از integration/performance tests.
۵. final content freeze قبل از PDF/Word/PowerPoint production release.
۶. visual QA و test logs قبل از اعلام نسخه نهایی.