# نقشه ارتباط مفاهیم — نسخه ۱٫۶

این سند رابطه میان مسئله مسابقه، زنجیره اندازه‌گیری، امنیت پیام، تحلیل سری زمانی، مدل‌های تشخیص، پایگاه داده و ارزیابی را نشان می‌دهد.

~~~mermaid
flowchart TD
 A["مسئله مسابقه و بارم‌بندی رسمی"] --> B["حوزه کاربرد و Threat Model"]
 B --> C["IoT و زنجیره اندازه‌گیری حسگر"]
 C --> D["اصالت، تمامیت و تازگی پیام"]
 C --> E["سری زمانی و رفتار طبیعی"]
 E --> F["Data Quality و Preprocessing"]
 F --> G["Feature Engineering"]
 G --> H["تشخیص آماری"]
 G --> I["یادگیری ماشین"]
 G --> J["یادگیری عمیق"]
 H --> K["Anomaly Score و آستانه"]
 I --> K
 J --> K
 D --> L["Replay Guard و اعتماد پیام"]
 K --> M["Fusion و قیود معتبر فرایند"]
 L --> M
 M --> N["تحلیل رخداد و تعیین حسگر/زمان/نوع"]
 N --> O["Database و Audit"]
 O --> P["Point-Level و Event-Level Evaluation"]
 P --> Q["گزارش علمی، محدودیت و دفاع"]
 R["Dataset Card، منشأ و مجوز"] --> F
 S["SQL و Database Engineering"] --> O
 T["Experimental Design و Split بدون Leakage"] --> P
 U["Model Card، Versioning و Monitoring"] --> K
 U --> P
 V["Privacy و Secure Development"] --> D
 V --> O
~~~

## ترتیب پیش‌نیازها

1. دامنه حسگر، واحدها، زمان و رفتار طبیعی پیش از انتخاب Detector تعریف شود.
2. تهدید، اصالت پیام، تازگی و محدودیت شبکه مستقل از صحت فیزیکی آموزش داده شوند.
3. تحلیل سری زمانی و کیفیت داده پیش از مهندسی ویژگی و ML قرار گیرند.
4. Sensor Fusion پس از تعریف وابستگی معتبر و Operating Mode انجام شود.
5. ارزیابی پس از تعریف Ground Truth، Split، Baseline و Event Matching انجام شود.
6. Model Card، Dataset Card، License، Seed و Commit به هر نتیجه متصل باشند.

## مرزهای مفهومی کلیدی

- سلامت کانال ارتباطی معادل صحت اندازه‌گیری نیست.
- HMAC اصالت/تمامیت پیام نسبت به کلید را کنترل می‌کند، نه درستی فیزیکی مقدار را.
- Replay ممکن است مقدار عددی معقول داشته باشد؛ تازگی، ترتیب و زمان دریافت نیز مهم‌اند.
- همبستگی بین حسگرها به‌تنهایی قید فیزیکی یا علیت را اثبات نمی‌کند.
- Point-Level و Event-Level دو واحد ارزیابی متفاوت‌اند و نباید جایگزین یکدیگر شوند.
- Ground Truth برای ارزیابی نگهداری می‌شود و نباید به‌صورت ناخواسته وارد ورودی Detector شود.

## نگاشت به شش خانواده حمله

| خانواده | شواهد اصلی | روش‌های پایه قابل بررسی |
|---|---|---|
| False Data Injection | تغییر مقدار، residual، ناسازگاری زمینه | Robust Z-score، Rate of Change، قیود معتبر |
| Replay | Nonce، Sequence، Event Time و Received Time | Replay Guard، بررسی تازگی و ترتیب |
| Sensor Freezing | واریانس پنجره، run length، تغییر زمینه | Stuck-at، rolling variance |
| Gradual Drift | روند residual و تغییر توزیع | EWMA، CUSUM، change-point |
| Spike | جهش، burst و بازگشت | Robust residual، Rate of Change |
| Cross-Sensor Inconsistency | residual چندحسگری و قید فرایند | Sensor Fusion و constraint checks |

این نقشه یک مدل مفهومی است؛ وجود یک گره در نمودار به معنی پیاده‌سازی کامل آن قابلیت در Production نیست. وضعیت اجرایی را در PROGRESS.md و ماتریس ۱۷۱ الزام ببینید.
