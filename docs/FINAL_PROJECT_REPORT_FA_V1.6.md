<div dir="rtl" align="right">

> **وضعیت جاری در ۲۴ دسامبر ۲۰۲۶ — مرجع وضعیت بر یادداشت‌های تاریخی این سند مقدم است**
> - شاخه `main` در Commit `b0f8238292506c4ac5ec42af1d46702c8c0fc25c7ca08eec4130a5374e22be23` قرار دارد؛ PRهای #16 و #18 ادغام شده‌اند. PR #19 برای تفکیک وابستگی‌های ساخت اسناد از Runtime و به‌روزرسانی ممیزی زنجیره تأمین باز است.
> - Branch Protection شاخه `main` در ممیزی زندهٔ ۲۴ دسامبر ۲۰۲۶ `protected=true`، تمام ۱۳ Required Check و enforcement برابر `everyone` دارد. برای ادغام PRها یک Approval از Reviewer مستقل دارای Write لازم است؛ اسکریپت مرجع PR #19 نیز `required_approving_review_count = 1` را تنظیم می‌کند.
> - Dependency Review روی PRهای اخیر موفق است. Pillow 13.0.0 همچنان یک آسیب‌پذیری Moderate در Scope توسعه دارد؛ Job جداگانه آن را به‌شکل هشدار نمایش می‌دهد و این به‌معنی وصله‌شدن Pillow نیست.
> - Dependabot pip monitoring برای ریشه و manifestهای ساخت نسخه‌های ۱٫۳ تا ۱٫۶ در PR #19 گسترش یافته؛ روشن بودن Dependabot alerts/security updates هنوز باید از Settings مالک تأیید شود.
> - GitHub Release/Tag رسمی `v1.6` هنوز وجود ندارد. ثبت حقوق/Attribution در `docs/releases/v1.6/ASSET_RIGHTS_REGISTER_FA.md` ایجاد شده، اما تأیید حقوق محتوای ثالث و تأیید صاحب پروژه همچنان پیش‌شرط انتشار عمومی است.
> - داده واقعی دارای مجوز، Ground Truth مستقل، اجرای واقعی دوره، پذیرش Office، زیرساخت Production و آزمون سخت‌افزار/GPU به شواهد بیرونی نیاز دارند و با CI به‌تنهایی بسته نمی‌شوند.


# گزارش فنی و پژوهشی پروژه یکپارچگی داده حسگرهای اینترنت اشیا

**نسخه سند:** ۱٫۶ — گزارش شواهد فنی و وضعیت پذیرش  
**تاریخ مبنا:** ۲۱ دسامبر ۲۰۲۶  
**Commit کد مبنا:** `066a55d6f1e48fd22b5c111dbd0671b8197598d48d6ba63e002a47cc99f88502`  
**Commit ثبت Artifact طبقه‌بندی v0.4:** `1fed405cd15aab4ed3cfe852637d3712074d616033f609832c401672287a4fb3`

> **دامنه اعتبار:** این گزارش از کد، تست‌ها، Workflowها و Artifactهای مخزن استخراج شده است. نتایج داده‌ای این نسخه مصنوعی‌اند و هیچ ادعای اعتبارسنجی کارخانه، Gateway صنعتی یا شرایط میدانی ندارند. موفقیت CI به معنی پذیرش Production نیست.

## وضعیت اجرایی انتشار v1.6 — ۲۴ دسامبر ۲۰۲۶

- بسته v1.6 از نظر فنی Build/Validate و SHA-256 بررسی شده است؛ این وضعیت به‌معنی Release رسمی نیست.
- Workflow انتشار عمومی اکنون به رکورد `RIGHTS_APPROVAL_FA_v1.6.json`، تأیید Hash آرشیو، تأیید هشت حوزه حقوقی، همسانی حساب تأییدکننده با Workflow Actor و Environment محافظت‌شده `v1.6-public-release` وابسته است.
- رکورد حقوق عمداً `pending` است. صاحب حق باید مدارک واقعی را در GitHub UI تکمیل کند؛ Environment باید Required reviewer مستقل و Prevent self-review داشته باشد.
- اسکریپت محلی PowerShell غیرفعال شده تا این کنترل‌ها دور زده نشوند. تا ثبت تأییدهای بالا، GitHub Tag و Release رسمی v1.6 ساخته نمی‌شود.

## ۱. خلاصه اجرایی

هدف سامانه ساخت زنجیره‌ای برای ارزیابی اصالت پیام، اعتبار ساختاری و زمانی، سلامت رفتاری اندازه‌گیری حسگر و ردیابی شواهد است. این پروژه با تشخیص نفوذ شبکه عمومی یا سامانه ایمنی تأییدشده برای کنترل PLC یکسان نیست.

مخزن شامل شبیه‌ساز چندحسگری، شش خانواده سناریوی دستکاری، ویژگی‌های زمانی و چندحسگری، Detectorهای آماری و جریانی، مسیرهای اختیاری ML/DL، ارزیابی Point/Event، API، HMAC و OIDC Resource Server، Redis Replay/Rate Limit، پل MQTT 5، SQLite/PostgreSQL، TimescaleDB اختیاری، پایش و Registry مدل و داشبورد آموزشی آفلاین است.

بسته آموزشی فارسی نسخه ۱٫۶ شامل ۵۹ PDF و ۵۰۰ صفحه، ۳۸ DOCX و ۲۱ PPTX است. QA ماشینی، RTL، فونت، صفحات خالی، Manifest و Checksumها را بررسی کرده است؛ بازبینی کامل در Microsoft Office روی رایانه کاربر هنوز پذیرش جداگانه می‌خواهد.

Commit کد مبنای گزارش تمام شش Workflow خودکار را گذرانده است: Python CI، پذیرش Windows/Ubuntu، Benchmark ده‌Seedی، Scikit-learn validation، SBOM/dependency audit و Gitleaks. در عین حال، نتایج Benchmark ضعف Baselineها و محدودیت طبقه‌بندی چندکلاسه را نشان می‌دهد؛ بنابراین پروژه هنوز برای ادعای عملکرد صنعتی آماده نیست.

## ۲. مسئله و مدل تهدید

پیام ممکن است با کلید معتبر امضا شده باشد، اما مقدار اندازه‌گیری دستگاه همچنان نادرست باشد. HMAC تمامیت انتقال و اصالت دارنده کلید را کنترل می‌کند، نه صحت فیزیکی اندازه‌گیری را. سامانه سه مسئله را جدا می‌کند:

۱. اصالت پیام و جلوگیری از تغییر یا بازپخش در مسیر انتقال؛
۲. اعتبار Schema، ترتیب، تازگی و Timestamp؛
۳. سلامت رفتاری مقدار از نظر الگوی تاریخی، تغییرات زمانی و زمینه چندحسگری.

شش خانواده دستکاری در Generator وجود دارد: False Data Injection، Replay، Sensor Freezing/Stuck-at، Gradual Drift، Spike Injection و Cross-Sensor Inconsistency. این‌ها سناریوهای آموزشی آفلاین‌اند، نه شواهد حمله واقعی.

## ۳. معماری و جریان داده

جریان منطقی شامل Sensor/Simulator، دریافت و ثبت زمان Gateway، احراز هویت پیام، اعتبارسنجی Schema، ذخیره‌سازی، استخراج ویژگی، تشخیص، تحلیل رخداد، Registry/Monitoring و گزارش است. زمان دریافت پیام `received_at` مبنای ترتیب عملیاتی و Replay است؛ `event_time` زمان ادعایی دستگاه یا فرایند است و باید جداگانه حفظ شود.

داشبورد Streamlit فعلی ابزار آفلاین بارگذاری CSV و نمایش نمونه و مقایسه Detectorهاست؛ اتصال زنده و تأییدشده به API Production نیست. Online Monitor دارای `state_dict`/`load_state_dict`، ذخیره فایل محلی اتمیک و Store مشترک SQLite/PostgreSQL با Revision/CAS و SHA-256 است؛ CAS از overwrite نسخه قدیمی جلوگیری می‌کند، اما Eventهای چند Worker را Merge نمی‌کند. Consumer واقعی، Backpressure، ordering/replay و Reconciliation توزیع‌شده هنوز پذیرش عملیاتی نشده‌اند.

## ۴. داده و حقیقت مبنا

Simulator پنج نوع حسگر پایه را فراهم می‌کند: دما، فشار، رطوبت نسبی، دبی و سطح مایع. رابطه‌های محیط و فرایند تقریب‌های آموزشی‌اند و مدل کالیبره‌شده یک Plant نیستند.

Generator سه Level دارد: Level 1 با مدت رخداد ۴۰ و شدت ۱۴؛ Level 2 با مدت ۶۰ و شدت ۶؛ Level 3 با مدت ۸۰ و شدت ۳. حسگر هدف و موقعیت زمانی سناریو با Seed تصادفی می‌شوند. Metadata شامل Dataset/Scenario ID، Seed، سطح، نسخه Generator، توزیع کلاس و اطلاعات رخداد است.

ستون‌های `label`، `attack_type`، `attack_event_id` و `original_value` حقیقت مبنا هستند و نباید Feature ورودی مدل باشند. Split باید سناریو، دستگاه یا رخداد را گروه‌بندی کند تا نمونه‌های یک رخداد در Train و Test پخش نشوند.

## ۵. روش‌ها و پیاده‌سازی موجود

### ۵.۱ ویژگی‌ها و تشخیص

استخراج ویژگی زمانی با ترتیب دریافت پیام، پنجره‌های گذشته‌نگر، اختلاف مقدار، پیوستگی توالی، نشانه‌های Replay و زمینه آماری Peer انجام می‌شود. از شیفت پنجره استفاده می‌شود تا مشاهده جاری مرجع خودش را آلوده نکند. Peer residualها زمینه آماری‌اند، نه اثبات رابطه علّی یا مدل فیزیکی.

Baselineهای پیاده‌شده شامل Robust Z-score، EWMA، CUSUM، IQR، Stuck-at و Majority Vote هستند. مسیر اختیاری Scikit-learn شامل Isolation Forest، Random Forest دودویی و Random Forest چندکلاسه است. ستون‌های Ground Truth به‌عنوان Feature رد می‌شوند.

### ۵.۲ یادگیری عمیق، Ensemble و عدم‌قطعیت

ماژول اختیاری PyTorch ساخت MLP، CNN1D، LSTM، GRU و Sequence Autoencoder را فراهم می‌کند. مسیر CPU در تست نرم‌افزاری بررسی شده؛ این موضوع به معنی Benchmark منصفانه DL، برتری بر ML، GPU acceptance یا پروفایلینگ Gateway نیست.

Ensemble/Hybrid، Split Conformal و Drift Monitor به‌صورت ماژول‌های مستقل موجودند. اتصال کامل آن‌ها به Inference/Registry/Online Consumer و سیاست عملیاتی Abstention هنوز باز است. Drift Monitor فعلی Mean/Level Shift را می‌سنجد، نه تمام انواع Concept Drift. Explainability فعلی Permutation Feature Importance است؛ SHAP و توضیح محلی در این نسخه پیاده نشده‌اند.

### ۵.۳ قیود فیزیکی و توضیح‌پذیری

Physics-informed residual از قیود خطی صریح و گراف DAG استفاده می‌کند. ضرایب و آستانه‌ها باید توسط مهندس فرایند یا اسناد معتبر تأیید شوند؛ تأیید Plant واقعی وجود ندارد. این ماژول Digital Twin کالیبره‌شده یا کشف خودکار قانون فیزیکی نیست.

## ۶. ارزیابی کمی

### ۶.۱ Benchmark آماری ده‌Seedی

Artifact اجرای موفق `#50897740799` این پیکربندی را ثبت کرده است:
- Seedها: ۷، ۱۷، ۲۹، ۴۱، ۵۳، ۶۷، ۷۹، ۸۳، ۹۷ و ۱۰۱؛
- سه سطح دشواری، پنج حسگر و ۱۰۰۰ نمونه برای هر حسگر و سناریو؛
- ۳۰ Dataset/Scenario، شش Detector، ۱۸۰ اجرای پایه و ۱۸ تجمیع؛
- ۶۰ مقایسه زوجی در برابر Majority Vote؛
- Bootstrap صدکی ۹۵٪ با ۵۰۰۰ بازنمونه در سطح Seed؛
- آزمون استحکام هفت‌سناریویی، ۱۲۶۰ اجرا و ۴۲ تجمیع.

جدول زیر میانگین ساده سه Level از Aggregateهای ده Seed است؛ Point F1 و Event F1 جدا هستند و اعداد، میانگین روی داده‌های واقعی نیستند:

| Detector | Point F1 | Point FPR | Event F1 | هشدار کاذب/حسگر-ساعت | تأخیر متوسط (ثانیه) |
|---|---:|---:|---:|---:|---:|
| Robust Z-score | ۰٫۱۳۰۰ | ۰٫۴۷۳۹ | ۰٫۰۳۹۷ | ۲٫۵۸۸ | ۲۹۴٫۶ |
| EWMA | ۰٫۱۱۰۳ | ۰٫۳۲۹۷ | ۰٫۰۱۰۸ | ۱۲٫۵۴۰ | ۶۷٫۷ |
| CUSUM | ۰٫۱۱۸۲ | ۰٫۹۶۳۴ | ۰٫۵۴۱۱ | ۰٫۰۷۰ | ۰ |
| IQR | ۰٫۱۲۱۹ | ۰٫۵۶۶۴ | ۰٫۰۳۸۳ | ۲٫۸۹۶ | ۳۶۰٫۲ |
| Stuck-at | ۰٫۲۸۲۹ | ۰ | ۰٫۲۸۵۷ | ۰ | ۵۴۰ |
| Majority Vote | ۰٫۱۲۸۱ | ۰٫۵۰۳۳ | ۰٫۰۳۸۵ | ۲٫۸۹۹ | ۳۰۶٫۲ |

تفسیر:
- CUSUM در این تنظیم Event F1 بالاتری دارد، اما Point FPR حدود ۰٫۹۶۳ آن غیرقابل‌قبول است.
- EWMA حدود ۱۲٫۵۴ هشدار کاذب رخدادی در هر حسگر-ساعت تولید کرده است.
- Stuck-at با FPR صفر، Event F1 حدود ۰٫۲۸۶ و Recall رخدادی حدود یک‌ششم دارد؛ هشدار کم به‌معنی پوشش خوب رخدادها نیست.
- سایر Baselineها نیز Point F1 پایین و هشدار کاذب قابل توجه دارند.

بنابراین هیچ‌یک از این تنظیم‌ها آستانه Production نیست. کار بعدی باید بهبود F1/FPR و Event Recall با Calibration فقط روی Validation و هدف عملیاتی ازپیش‌تعریف‌شده باشد.

### ۶.۲ Robustness

سناریوهای آزموده‌شده شامل clean، نویز ۰٫۲۵ و ۰٫۵ سیگما، Missingness یک و پنج درصد، Drift تدریجی ۰٫۵ سیگما و Spike تصادفی یک در هزار هستند. هر سناریو با ده Seed، سه سطح و شش Detector اجرا شده است. آزمون نشت کنترل می‌کند که Detector و Perturbation فقط ویژگی‌های مجاز را ببینند و Ground Truth فقط پس از Prediction برای Metric خوانده شود.

این Robustness یک آزمایش کنترل‌شده روی Generator مصنوعی است؛ توزیع نویز، خرابی یا Drift یک تجهیز واقعی را نمایندگی نمی‌کند.

### ۶.۳ طبقه‌بندی مستقل نوع حمله — آزمایش جداگانه v0.4

Artifact طبقه‌بندی v0.4 یک Random Forest چندکلاسه را مستقل از Benchmark Baseline ده‌Seedی ارزیابی می‌کند:
- ده سناریو با Seedهای ۴۲ تا ۵۱، Level 2؛
- پنج حسگر × ۱۰۰۰ نمونه × ده سناریو = ۵۰٬۰۰۰ ردیف؛
- Group Split بر اساس Scenario: Train برابر ۳۰٬۰۰۰، Validation برابر ۱۰٬۰۰۰ و Test برابر ۱۰٬۰۰۰ ردیف؛
- Imputation فقط روی Train برازش شده؛ ۳۰۰ درخت؛
- انتخاب حداقل طول Run فقط روی Validation و مقدار منتخب ۸؛
- SHA-256 نمایش CSV برابر `8c411085996f8ebf12c55fb020a91f0a457ca459b77845481d0d4978fa6c2cbf`.

نتایج Test خام: Accuracy برابر ۰٫۹۶۲۵، Macro-F1 برابر ۰٫۵۱۷۸ و Weighted-F1 برابر ۰٫۹۴۵۱. F1 کلاس FDI و Gradual Drift صفر، Recall ناسازگاری بین‌حسگری حدود ۰٫۰۰۸ و Spike فقط ده نمونه Test دارد. Accuracy بالا به‌شدت از کلاس عادی پرتعداد تأثیر می‌گیرد و معیار کافی برای سلامت مدل نیست.

در سطح رخداد، خروجی خام Event Precision=۰٫۵۳۸، Recall=۰٫۵۸۳ و F1=۰٫۵۶۰ دارد؛ شش هشدار کاذب و پنج رخداد ازدست‌رفته گزارش شده است. انتخاب `min_run=8` هشدار کاذب را صفر و Precision را ۱ می‌کند، اما Recall را به ۰٫۳۳۳ و تعداد رخدادهای ازدست‌رفته را به ۸ می‌رساند؛ Event F1 به ۰٫۵ کاهش می‌یابد. این یک Trade-off است، نه بهبود مطلق.

Sensor attribution در این آزمایش از Stream مبدأ می‌آید و یک مدل مستقل چندکلاسه برای پیش‌بینی حسگر متأثر نیست.

### ۶.۴ محدودیت استنباط

Bootstrap ده Seed، پراکندگی Seedهای یک Generator را خلاصه می‌کند؛ عدم‌قطعیت تعمیم به Dataset، دستگاه، کارخانه یا شرایط بهره‌برداری جدید را پوشش نمی‌دهد. Cross-Dataset، Cross-Device، Cross-Domain، Holdout واقعی، Bootstrap خوشه‌ای Dataset/Plant و کنترل آزمون‌های متعدد باقی‌اند.

### ۶.۵ ارزیابی رخداد

در Commit کد `066a55d6`، گزارش رخداد توسعه یافته است: علاوه بر Event Precision/Recall/F1 و Detection Delay، در صورت ارائه خروجی مستقل مدل، گزارش کلاس‌به‌کلاس نوع حمله و Sensor ID همراه Confusion Matrix و Macro/Weighted-F1 تولید می‌شود. خطای علامت‌دار و قدرمطلق مرز شروع و پایان Episode پیش‌بینی‌شده نیز جداگانه محاسبه می‌شود. معیار طبقه‌بندی رخدادی فقط روی رخدادهای تطبیق‌یافته با هر دو برچسب معتبر محاسبه می‌شود؛ رخدادهای ازدست‌رفته و هشدارهای کاذب همچنان در Event P/R/F1 باقی می‌مانند.

## ۷. API، امنیت، MQTT و پایگاه داده

### ۷.۱ API و احراز هویت

FastAPI مسیر `POST /api/v1/measurements` را فراهم می‌کند. احراز هویت دستگاه از HMAC-SHA256، Timestamp، Nonce و Hash بدنه استفاده می‌کند. Redis Replay Guard و Rate Limiting توزیع‌شده با Lua پیاده شده‌اند. OIDC/JWT/JWKS به‌عنوان Resource Server برای اعتبارسنجی هویت و Role/Scope کاربر وجود دارد؛ صدور Token، Login، MFA، مدیریت حساب و Refresh Token برعهده IdP خارجی است. مدیریت کلید دستگاه از Endpoint OIDC-protected با Scope `device-keys:rotate` و Audit انجام می‌شود؛ فرمان اپراتوری `iot-integrity-reload-device-keys` نیز می‌تواند URLهای مستقیم Workerها را ترتیبی فراخوانی کند و پاسخ process-scoped هر پردازه را تأیید کند. کشف خودکار Workerها، rollback توزیع‌شده، KMS/Vault/HSM و استقرار TLS همچنان به زیرساخت Production وابسته‌اند.

### ۷.۲ MQTT

پل MQTT 5 به HTTP از QoS 1، ACK و نگاشت Metadata کنترل‌شده پشتیبانی می‌کند. CI آن را با Mosquitto موقت و mTLS سمت پل آزموده است. Broker Production، گواهی واقعی همه دستگاه‌ها، PKI سازمانی، ACL نهایی و Failover در محیط واقعی هنوز راه‌اندازی نشده‌اند.

### ۷.۳ پایگاه داده

SQLite برای مسیر محلی و PostgreSQL 16 با Migrationهای Alembic برای ذخیره‌سازی فراهم است. Backup/Verify/Restore و نقش‌های Owner/Runtime تست شده‌اند. TimescaleDB Hypertable اختیاری است. Encryption و Off-site Backup، امضای Manifest، PITR/WAL، RPO/RTO، DR Drill، Compression/Retention/Continuous Aggregate و Load/Scale Production بازند.

### ۷.۴ Monitoring و Registry

شاخص‌های پایش شامل PSI، Missing Rate، Anomaly Rate، Latency و در صورت وجود Label معیار عملکردی‌اند. Snapshot در SQLite/PostgreSQL ذخیره می‌شود. Scheduler دائمی، داشبورد تاریخچه، alert routing چند Worker، SIEM و اتصال کامل Prometheus/Grafana/OpenTelemetry پذیرش عملیاتی نشده‌اند.

## ۸. شواهد CI روی Commit کد مبنا

| کنترل | Run | نتیجه |
|---|---|---|
| Python CI | [#50897740780](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50897740780) | ۷/۷ Job موفق؛ Unit در هر Python: ۲۹۸ passed و ۱۷ skipped؛ API ۵۳ passed، PostgreSQL ۲۰، Timescale ۱۵، MQTT ۲۳، Redis ۲؛ Ruff موفق |
| Clean OS acceptance | [#50897740768](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50897740768) | چهار Runner: Windows/Ubuntu × Python 3.11/3.12 موفق |
| Benchmark | [#50897740799](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50897740799) | ۱۸۰ پایه، ۱۲۶۰ Robustness، ۱۸ و ۴۲ تجمیع، ۶۰ مقایسه؛ تمام Validatorها و Upload موفق |
| Scikit-learn validation | [#50897740855](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50897740855) | موفق |
| SBOM + pip-audit | [#50897740831](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50897740831) | CycloneDX با ۷۲ مؤلفه؛ ۷۱ وابستگی ممیزی‌شده و صفر یافته آسیب‌پذیری شناخته‌شده در Snapshot |
| Gitleaks | [#50897740771](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50897740771) | ۶۵۷ Commit، حدود ۱۰٫۷۷ MB تاریخچه؛ بدون Secret یافته‌شده |

۱۷ تست Skip شده در دو Job پایه Unit به وابستگی‌های اختیاری نصب‌نشده مربوط‌اند؛ مسیرهای تخصصی Scikit-learn، PostgreSQL، TimescaleDB، Redis، API و MQTT در Workflowهای مستقل نیز آزموده شده‌اند. Warningهای وابستگی و محیط در چند Job ثبت شده‌اند، اما هیچ Workflow بالا شکست نخورده است. این کنترل‌ها جایگزین SAST جامع، ممیزی محیط Production یا تضمین نبود هر آسیب‌پذیری نیستند.

## ۹. بازتولیدپذیری

برای اجرای محیط محلی، نسخه Python و Dependencyها را از فایل‌های پروژه نصب کنید، سپس pytest و دستورات Benchmark را مطابق راهنماهای مخزن اجرا کنید. برای هر نتیجه باید Commit SHA، نسخه ابزار، Seed، Dataset ID و Hash، Split، پیکربندی Detector، خروجی CSV/JSON و محدودیت‌ها نگهداری شوند. آزمون مجدد روی نسخه کتابخانه یا سخت‌افزار متفاوت ممکن است به کنترل محیط بیشتری نیاز داشته باشد.

## ۱۰. کارهای لازم برای پذیرش نهایی

| اولویت | کار | معیار بسته‌شدن |
|---|---|---|
| P0 | دیتاست واقعی یا عمومی دارای مجوز و Ground Truth معتبر | Dataset Card، مجوز قابل استناد، Hash، برچسب‌ها و Split مستقل |
| P0 | Cross-Dataset/Cross-Device/Cross-Domain | Holdout بین دامنه‌ای، Macro/Per-class/Event metrics، CI و تحلیل خطا |
| P0 | بهبود Detectorها و طبقه‌بندی | کاهش FPR/False Alarms، بهبود Macro-F1 و Event Recall، Calibration فقط روی Validation |
| P0 | اتصال Online/Ensemble/Conformal به Inference و Registry | تست سرتاسری، اتصال Registry، ذخیره پایدار/هماهنگ Snapshot و state recovery چندWorker، versioning و no-leakage |
| P1 | Scheduler، تاریخچه Monitoring و Alert Routing | چند Worker، دوام پس از Restart، Audit و آزمون بار |
| P1 | IdP واقعی، MFA، Token lifecycle، TLS و KMS/Vault/HSM | Stage امن و آزمون end-to-end با اسرار مدیریت‌شده |
| P1 | Broker واقعی، PKI/ACL دستگاه و HIL | گواهی دستگاه، Failover و آزمون Gateway/حسگر واقعی |
| P1 | SIEM/WORM، Backup encryption/off-site و DR/PITR | آرشیو Trust اکنون Manifest/SHA-256 و امضای اختیاری Ed25519، Restore افزایشی و Integration بین PostgreSQL/SQLite دارد؛ Backup کامل/رمزنگاری‌شده، Off-site، KMS/HSM، PITR، Restore Drill و RPO/RTO اندازه‌گیری‌شده همچنان لازم‌اند |
| P1 | Branch protection و Required Checks | PASS در ممیزی زندهٔ ۲۴ دسامبر ۲۰۲۶: `protected=true`، ۱۳/۱۳ Required Check و enforcement=`everyone`؛ یک Approval از Reviewer مستقل دارای Write برای ادغام هر PR لازم است |
| P1 | تعیین مجوز اسناد، تصاویر، فونت‌ها، داده و Binaryها | تصمیم مکتوب مالک و ممیزی حقوق منبع هر دارایی |
| P2 | تکمیل عمق علمی ۱۹ ماژول، Script مدرس، تمرین و پاسخ‌نامه | بازبینی هر زیرموضوع و تکمیل Rubric و حل تشریحی |
| P2 | Office/Visual acceptance | بازکردن Word/PowerPoint و بازبینی دستی تمام فایل‌های اصلی روی Windows |
| P2 | CPU/GPU و Edge profiling | CPU/GPU، latency، throughput، RAM/Power و HIL با ثبت سخت‌افزار/درایور |
| P2 | گزارش پژوهشی نهایی برای ارسال رسمی | جایگزینی نتایج مصنوعی با داده مجاز و ارزیابی مستقل |

## ۱۱. مجوز و انتشار

مجوز ریشه مخزن GPL-3.0-only برای کد است و به‌تنهایی حق بازتوزیع اسناد، تصاویر، فونت‌ها، دیتاست‌ها و محتوای ثالث را ثابت نمی‌کند. تصمیم مالک برای دامنه هر دارایی و ممیزی مجوزها هنوز لازم است.

## ۱۲. نتیجه‌گیری

مخزن یک بسته نرم‌افزاری و آموزشی با CI چندمحیطی، API، احراز هویت پیام، ذخیره‌سازی، MQTT، Detectorها، تحلیل رخداد و Artifactهای بازتولیدپذیر فراهم کرده است. گزارش رخداد و آزمون‌های خودکار روی Commit مبنا موفق‌اند؛ اما Benchmarkها ضعف Baseline و طبقه‌بندی در چند کلاس را آشکار می‌کنند. نبود داده مستقل، اعتبارسنجی میدانی، سرویس‌های Production، HIL و تصمیم‌های مالک مانع اعلام محصول صنعتی نهایی است.

**وضعیت صحیح نسخه:** پیاده‌سازی نرم‌افزاری و بسته آموزشی قابل‌آزمون؛ پذیرش میدانی و Production در انتظار. این گزارش ردیف ۱۵۵ ماتریس را از Pending به Partial ارتقا می‌دهد؛ تکمیل آن نیازمند داده مستقل، آزمایش معتبر و بازبینی نهایی است.

## مراجع داخلی

README.md، PROGRESS.md، QUALITY_ASSURANCE_REPORT.md، docs/architecture_fa.md، docs/data_dictionary_fa.md، docs/evaluation_protocol_fa.md، docs/STATISTICAL_ANALYSIS_FA.md، docs/ROBUSTNESS_TESTING_FA.md، docs/SECURITY_AUTHENTICATION_FA.md، docs/ONLINE_DETECTION_FA.md، docs/ENSEMBLE_HYBRID_FA.md، docs/CONFORMAL_UNCERTAINTY_FA.md، docs/EXPLAINABILITY_FA.md و docs/DRIFT_MONITORING_FA.md.

</div>

## الحاقیه پذیرش CPU/GPU و CI — Commit 66158e2f

در Commit `66158e2f464f6f2c6495433b381d28f9b08f5a0bccdb39f13510c07f2ee45b41` تست‌های انتخاب Device و رفتار CUDA unavailable اضافه شدند و راهنمای CPU/GPU تکمیل شد. Workflow مستقل Deep Learning CPU #50901498554 با PyTorch 2.16.0، **۹ passed و ۱ skipped** را ثبت کرد؛ تست Skip شده اجرای واقعی CUDA است، زیرا Runner GPU نداشت. بنابراین مسیر نرم‌افزاری CPU و fallback/guard در نبود CUDA آزموده شده، اما GPU واقعی هنوز پذیرفته نشده است.

روی همین Commit، Python CI #50901498685 هفت Job، پذیرش Windows/Ubuntu #50901498792 چهار Runner، SBOM #50901498611 و Gitleaks #50901498591 موفق شدند. Benchmark ده‌Seedی #50900435715 آخرین بار روی Commit مستنداتی `9050bbd3` موفق شد؛ چون در `66158e2f` Detector، Generator یا Evaluation تغییر نکرده بود، Path Filter عمداً از اجرای مجدد آن جلوگیری کرد. این انتخاب مانع ادعای اجرای Benchmark روی Commit 661 می‌شود.


## الحاقیه ذخیره State جریانی — ۲۱ دسامبر ۲۰۲۶

Online Detector علاوه بر `state_dict` و `load_state_dict` اکنون `save_state` و `load_state` برای ذخیره محلی JSON دارد. نوشتن با فایل موقت، flush/fsync و جایگزینی اتمیک انجام می‌شود؛ قفل فایل عملیات همان مسیر را سریالی می‌کند. آزمون‌ها بازیابی پس از Restart، تداوم Prediction و رد JSON خراب بدون تغییر State زنده را بررسی می‌کنند. این قابلیت ذخیرهٔ یک Monitor محلی است و ادعای هماهنگی چندWorker، Merge State، رمزنگاری یا Storage توزیع‌شده ندارد.


## الحاقیه پذیرش نهایی ذخیره State و CI — Commit c376f492

- Python CI #50904973134: هفت از هفت Job موفق؛ Python 3.11 و 3.12 هرکدام ۳۱۲ passed و ۱۷ skipped؛ Ruff موفق.
- API: ۵۳ passed؛ PostgreSQL: ۲۰؛ TimescaleDB: ۱۵؛ MQTT Bridge: ۲۳؛ Redis: ۲ تست موفق. در تست‌های منفی PostgreSQL پیام‌های Check Constraint و permission denial به‌عنوان رفتار مورد انتظار دیده می‌شوند و Job موفق است.
- Clean OS acceptance #50904973099: چهار Runner مستقل Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #50904973078: ۶۶۶ Commit و حدود ۱۰٫۸۵ MB تاریخچه، بدون Secret یافته‌شده.
- Online Monitor اکنون Snapshot نسخه‌دار JSON-safe را Export/Import و در فایل محلی به‌شکل اتمیک ذخیره/بازیابی می‌کند؛ Restore همهٔ فیلدها و پیکربندی را پیش از تغییر State زنده اعتبارسنجی می‌کند. تست‌های unit برای round-trip، تداوم Prediction، JSON خراب، Snapshot ناسازگار و فایل محلی در هر دو Python موفق‌اند.
- محدودیت: فایل Snapshot محلی است؛ ذخیره مشترک چندWorker، Version/CAS/merge و fan-out، امضای رمزنگاری‌شده و اتصال مستقیم به MQTT/HTTP consumer باقی است.
- Benchmark ده‌Seedی #50902561473 در Commit `fb610c85`، ۱۸۰ اجرای پایه و ۱۲۶۰ Robustness را با همه Validatorها و Artifact upload موفق تکمیل کرد.


## الحاقیه پذیرش پایگاه داده مشترک برای Online Monitor — Commit 24885e8d

Online Monitor state اکنون در SQLite و PostgreSQL از طریق جدول مستقل `online_monitor_states` ذخیره می‌شود. Migration افزایشی `0003_online_monitor_state` برای هر دو موتور اضافه شده است. Storeهای دو موتور API یکسان `save_online_monitor_state` و `load_online_monitor_state` دارند. ایجاد با `expected_revision=0` و Update با Revision جاری انجام می‌شود؛ Revision قدیمی به خطای Conflict می‌رسد. Payload به JSON canonical تبدیل و SHA-256 آن موقع خواندن کنترل می‌شود.

نقش `iot_integrity_app` در PostgreSQL فقط SELECT/INSERT و UPDATE محدود به ستون‌های State/Revision دارد؛ شناسه `monitor_id` قابل تغییر نیست. اسکریپت `postgresql_roles.sql` باید پس از اجرای Migration دوباره اجرا شود تا مجوز ستون‌های جدول جدید اعمال شود.

CI Commit `24885e8d`: Python CI #50911040835 هفت Job موفق؛ Unit هر دو نسخه ۳۲۰ passed و ۱۷ skipped؛ API ۵۳، PostgreSQL ۲۱، Timescale ۱۵، MQTT ۲۳ و Redis دو تست؛ Clean OS #50911040750 چهار Runner؛ Gitleaks #50911040891 موفق.

**محدودیت:** CAS از Lost Update جلوگیری می‌کند؛ اما State/Eventهای چند Worker را ادغام نمی‌کند. Worker بازنده باید State تازه را بخواند و Reconciliation/Replay را در لایه Stream انجام دهد. ترتیب پیام، Consumer، Backpressure، Load/Scale، Backup/DR و تست عملیاتی همچنان لازم‌اند.


## الحاقیه آزمون هم‌زمانی CAS — Commit aaffe337

برای سنجش Lost Update، دو نویسنده مستقل با یک Revision مشترک به‌صورت هم‌زمان روی SQLite و PostgreSQL نوشتند. در هر دو موتور دقیقاً یک عملیات موفق شد و عملیات دیگر `OnlineMonitorStateConflictError` گرفت؛ Revision نهایی ۲ ماند و Payload نهایی یکی از دو مقدار پذیرفته‌شده بود. این آزمایش، کنترل optimistic concurrency را تأیید می‌کند، اما Event merge، ترتیب Stream و Reconciliation را اثبات نمی‌کند.

CI Commit `aaffe337`: Python CI #50913089133 هفت از هفت Job؛ Unit در Python 3.11/3.12 هرکدام ۳۲۱ passed و ۱۷ skipped؛ PostgreSQL ۲۲، Timescale ۱۵، API ۵۳، MQTT ۲۳ و Redis دو تست؛ Clean OS #50913089210 چهار Runner؛ Gitleaks #50913089344 موفق.


## الحاقیه Cross-Domain Evaluation Runner — Commit a04313fc

برای آماده‌کردن ارزیابی منبع→مقصد، `run_cross_domain_online_evaluation` و فرمان `iot-integrity cross-domain-evaluate` اضافه شدند. ابزار سه ورودی مجزا می‌گیرد: مرجع سالم مبدأ، اندازه‌گیری‌های مقصد و Ground Truth مقصد؛ نگاشت صریح حسگر به حسگر مرجع اجباری است. Fit فقط روی Reference سالم مبدأ انجام می‌شود و Ground Truth پس از پایان Prediction با `record_id` Join می‌شود. فایل‌های ورودی، جدول‌های canonical و Prediction Hash می‌شوند و Point/Event metrics به تفکیک Sensor ثبت می‌شوند.

Commit `a04313fc`: Python CI #50917473961 هفت Job موفق؛ Python 3.11/3.12 هرکدام ۳۳۰ passed و ۱۷ skipped؛ PostgreSQL ۲۲، API ۵۳، Timescale ۱۵، MQTT ۲۳ و Redis دو تست؛ Clean OS #50917473932 چهار Runner؛ Gitleaks #50917473933 موفق.

**این ارزیابی هنوز empirical نیست.** تست‌ها از Fixture مصنوعی استفاده می‌کنند. دیتاست مستقل دارای مجوز، DOI/Hash و Data Card هنوز دریافت و اجرا نشده؛ بنابراین ردیف ۱۲۴ ماتریس همچنان Pending است.


## الحاقیه ارزیابی انتقال، کالیبراسیون Ensemble و پردازش پایدار برخط — Commit 6e7c4dc

### ۱. مسیر PIADE و حد اعتبار پژوهشی

Adapter دیتاست PIADE با DOI رسمی 10.5281/zenodo.7071747 اصلاح شد. CLI جدید iot-integrity piade-evaluate داده خام CSV را مستقیماً دریافت می‌کند، ماشین مبدأ/مقصد و کانال‌ها را انتخاب می‌کند، مرجع سالم مبدأ را از حالت production می‌سازد و برچسب اختلال عملیاتی مقصد را جداگانه تولید می‌کند. گزارش شامل DOI/License، شناسه ماشین‌ها، سیاست برچسب، SHA-256 فایل خام و ورودی‌های مشتق‌شده، تنظیمات Detector و Point/Event metrics است. Ground Truth در مسیر Fit/Prediction وارد نمی‌شود.

**نتیجه تجربی PIADE هنوز وجود ندارد.** در محیط فعلی فایل خام رسمی دریافت و اجرا نشد؛ بنابراین هیچ F1/FPR/Event-F1 یا عدد عملکرد روی PIADE گزارش نمی‌شود. همچنین PIADE درباره downtime و performance_loss عملیاتی است؛ برچسب حمله سایبری ارائه نمی‌کند و این اجرا را نباید ارزیابی DDoS یا حمله امنیتی نامید.

### ۲. کالیبراسیون آستانه Ensemble با قید FPR/Recall

کلاس CalibratedWeightedEnsemble اکنون برای هر Detector آستانه Youden-J را فقط از Calibration پیدا می‌کند و وزن‌های غیرمنفی را از آن به‌دست می‌آورد. آستانه نهایی Score ترکیبی با Balanced Accuracy، F1، Recall و FPR انتخاب می‌شود. اپراتور می‌تواند سقف FPR و کف Recall را تعیین کند؛ اگر هیچ آستانه‌ای روی Calibration قیدها را برآورده نکند، Fit متوقف می‌شود. معیارهای ثبت‌شده متعلق به Calibration هستند و ادعای Test performance نیستند.

### ۳. پردازشگر جریانی پایدار

Migration افزایشی 0004 دو جدول online_stream_states و online_stream_events می‌سازد. Storeهای SQLite و PostgreSQL ایجاد/بازیابی State، جست‌وجوی رخدادهای قبلی و Commit اتمیک State+Ledger را فراهم می‌کنند. OnlineStreamProcessor برای هر Device از Calibration سالم صریح استفاده می‌کند و Sequence باید پیوسته باشد؛ تحویل تکراری با Sequence و Source Record ID یکسان نتیجه قبلی را بدون Update مجدد برمی‌گرداند؛ Sequence قدیمی/متعارض رد می‌شود و Gap با HTTP 425 قابل Retry است. BoundedOnlineStreamConsumer صف محدود دارد و Backpressure را با 429 اعلام می‌کند. اتصال اختیاری به HTTP ingestion احراز‌شده انجام شده است؛ پیام MQTT از همان پل موجود mTLS/QoS1 به HTTP عبور می‌کند.

برای آنکه MQTT QoS1 پس از خطای موقت با همان HMAC Nonce متوقف نشود، در مسیر دارای Online Consumer Claim Nonce فقط در خطاهای موقت پیش از ذخیره Measurement آزاد می‌شود. پس از ذخیره Measurement، Nonce آزاد نمی‌شود. Event Ledger پردازش تکراری Detector را خنثی می‌کند؛ ذخیره Measurement و State/Event Ledger یک Transaction سراسری واحد نیستند.

### ۴. شواهد CI

روی Commit 6e7c4dc:

- Python CI #51008674128: هفت Job موفق؛ Python 3.11 و 3.12 هرکدام 353 passed و 17 skipped؛ Ruff سبز.
- API integration: 56 passed؛ PostgreSQL integration: 22 passed؛ TimescaleDB: 15 passed؛ MQTT Bridge: 23 passed؛ Redis integration: 3 passed.
- Clean OS #51008674178: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51008674118 موفق.

### ۵. محدودیت‌های باقی‌مانده

صف Consumer محلی به هر API Process تعلق دارد و Broker یا Queue توزیع‌شده نیست. CAS در DB از Lost Update جلوگیری می‌کند و توالی Device را کنترل می‌کند، اما Reorder Buffer، fan-out توزیع‌شده، ledger retention/partition، load/latency و failover واقعی نیازمند توسعه/آزمون‌اند. Broker Production، گواهی/ACL/HA، Gateway/HIL، GPU واقعی و داده مستقل دارای مجوز نیز تأیید نشده‌اند. مدل‌ها هنوز روی داده واقعی مستقل بهبود و ارزیابی نشده‌اند؛ بهبود کالیبراسیون نرم‌افزاری به‌تنهایی اثبات بهبود علمی نیست.


## الحاقیه صف مشترک Redis Streams و Worker چندمصرف‌کننده — ۲۲ دسامبر ۲۰۲۶

### معماری افزوده‌شده

مسیر آنلاین اکنون دو حالت دارد: Consumer محدود محلی قبلی از طریق `online_consumer` و صف مشترک Redis Streams از طریق `online_queue` یا تنظیم محیطی `IOT_ONLINE_QUEUE_ENABLED=true`. این دو حالت هم‌زمان قابل فعال‌سازی نیستند.

در حالت صف مشترک، API پس از اعتبارسنجی HMAC، ثبت Measurement و Security Audit در PostgreSQL، رویدادهای حسگر را به Redis Stream منتشر می‌کند. پاسخ API شناسه پیام‌های صف را برمی‌گرداند. Worker مستقل با Consumer Group پیام‌ها را می‌خواند، OnlineStreamProcessor را روی PostgreSQL اجرا می‌کند و پس از Commit وضعیت Detector و Replay Ledger پیام را ACK و حذف می‌کند.

فرمان‌های عملیاتی افزوده‌شده:

- `iot-integrity-online-register --device-id ... --calibration-json ...` برای ثبت Calibration سالم و تأییدشده هر حسگر و تعیین Sequence اولیه؛
- `iot-integrity-online-worker --consumer-name ...` برای اجرای Worker مستقل و بازیابی Pendingها.

تنظیمات اصلی شامل `IOT_REDIS_URL`، `IOT_POSTGRES_URL`، `IOT_ONLINE_QUEUE_ENABLED`، `IOT_ONLINE_STREAM_NAME`، `IOT_ONLINE_CONSUMER_GROUP`، `IOT_ONLINE_QUEUE_MAX_LENGTH` و `IOT_ONLINE_DETECTOR_CONFIG_JSON` است. تنظیم Detector در فرمان ثبت Calibration و تمام Workerها باید یکسان بماند.

### تضمین تحویل و شکست

صف Redis از Consumer Group، Pending Entries List و XAUTOCLAIM استفاده می‌کند. تحویل at-least-once است؛ اگر Worker بعد از Commit دیتابیس و قبل از ACK متوقف شود، پیام دوباره تحویل می‌شود و دفتر ثبت Replay نتیجه قبلی را بازمی‌گرداند، بدون آنکه State آشکارساز دوباره جلو برود. پیام‌های نامعتبر یا دارای تعارض دائمی به Dead-Letter می‌روند. انتشار Dead-Letter پیش از ACK پیام اصلی انجام می‌شود تا شکست نوشتن DLQ پیام اصلی را از دسترس بازیابی خارج نکند.

**مرز مهم:** ذخیره Measurement/Audit در PostgreSQL و انتشار به Redis یک تراکنش توزیع‌شده مشترک نیستند. اگر Redis پس از ذخیره داده از دسترس خارج شود یا Batch به‌صورت جزئی منتشر شود، API پاسخ موقت قابل Retry می‌دهد و Measurement ذخیره‌شده را پاک نمی‌کند. در نتیجه ممکن است رکورد خام تکراری باقی بماند؛ Replay Ledger فقط پردازش Detector را idempotent می‌کند. Transactional Outbox و exactly-once برای جدول Measurement در این نسخه پیاده‌سازی نشده‌اند.

### شواهد آزمون

- Python CI #51040555011: Python 3.11 و 3.12 هرکدام ۳۶۱ passed و ۱۸ skipped؛ API ۶۰، PostgreSQL ۲۲، TimescaleDB ۱۵، MQTT ۲۳ و Redis Streams ۹ تست موفق؛ Ruff موفق.
- Clean OS acceptance #51040555368: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51040851288 موفق.
- ممیزی زنجیره تأمین #51040554866: SBOM با ۷۲ مؤلفه و ۷۱ وابستگی ثالث؛ یک CVE در Pillow با VEX محدود مسیر فعلی ارزیابی شد و یافته تأییدنشده صفر بود.

### محدودیت‌های باز

این پیاده‌سازی پذیرش نرم‌افزاری صف و Worker را نشان می‌دهد؛ نه استقرار Broker Production. Redis ACL/TLS، persistence و failover عملیاتی، Broker HA، Reorder Buffer توزیع‌شده، retention/partition دفتر ثبت، throughput و latency p50/p95، آزمون بار چندمیزبانه و پروفایل RAM/CPU/توان روی Gateway/HIL هنوز نیازمند محیط Stage/Production و سخت‌افزار واقعی‌اند.

## الحاقیه VEX آسیب‌پذیری Pillow — ۲۲ دسامبر ۲۰۲۶

ممیزی وابستگی‌ها یک یافته خام برای Pillow 13.0.0 با شناسه CVE-2026-137940 گزارش کرد. این مورد در مسیر Integer divide/modulo ماژول ImageMath قرار دارد. کد برنامه در `src/` و `dashboard/` ImageMath را وارد یا اجرا نمی‌کند و داشبورد فقط CSV می‌پذیرد. سازنده‌های بسته‌های اسناد در `docs/releases/*/source/` از Pillow فقط برای ساخت QA contact sheet با `Image`، `ImageDraw` و `ImageFont` استفاده می‌کنند و ImageMath را فراخوانی نمی‌کنند. Workflow زنجیره تأمین اکنون Python sourceهای `src/`، `dashboard/` و `docs/releases/` را اسکن می‌کند. این VEX فقط به مسیرهای فعلی همین مخزن محدود است و به معنی وصله‌شدن Pillow 13.0.0 یا ایمنی آن برای استفاده عمومی/downstream نیست؛ تا ۵ ژانویه ۲۰۲۷ باید بازبینی شود و پس از انتشار نسخه اصلاحی نیز وابستگی ارتقا یابد.


## الحاقیه نهایی: Transactional Outbox و مسیر کامل API تا Detection — Commit 43aa49a5 — ۲۲ دسامبر ۲۰۲۶

### ۱. معماری نهایی

در نسخه نهایی مسیر Streaming، API دیگر Redis را مستقیماً فراخوانی نمی‌کند. رویدادها در یک Transaction پایگاه داده، همراه اندازه‌گیری و Audit ثبت می‌شوند. Migration 0005_online_event_outbox جدول Outbox را برای SQLite/PostgreSQL اضافه می‌کند و هر ردیف شامل Outbox ID، JSON canonical رخداد، وضعیت انتشار، Attempt Count، Lease Owner، Lease Expiry، زمان ایجاد/انتشار و آخرین خطاست. Migration افزایشی `0006_model_artifact_digest` نیز ستون nullable `model_artifact_sha256` را به Snapshotهای `model_monitoring_snapshots` در SQLite/PostgreSQL اضافه می‌کند؛ در صورت اتصال `ModelArtifactRegistry`، CLI/Daemon نسخهٔ مدل را پیش از هر پنجره Verify کرده و SHA همان فایل را در Report، تاریخچهٔ DB و Manifest پردازش ثبت می‌کنند. Snapshotهای قدیمی با مقدار NULL حفظ می‌شوند.

مسیر کامل:

1. HMAC و Nonce و محدودیت نرخ و Schema اعتبارسنجی می‌شوند.
2. API Envelopeهای برخط را از Measurementهای معتبر می‌سازد.
3. store_dataframe Measurement، Security Audit و تمام Outbox Envelopeهای Batch را در یک تراکنش Commit می‌کند.
4. API با 201 و وضعیت outbox_committed پاسخ می‌دهد. این پاسخ تنها پذیرش پایدار داده/پیام در PostgreSQL را تأیید می‌کند، نه انجام Detector.
5. Outbox Dispatcher با Lease امن DB پیام‌ها را Claim کرده، با XADD به Redis Streams می‌فرستد و سپس وضعیت Outbox را published می‌کند.
6. Detection Consumer از Consumer Group دریافت می‌کند؛ OnlineStreamProcessor State+Replay Ledger را به‌صورت اتمیک Commit و سپس پیام را ACK می‌کند.

### ۲. Lease، Retry و جلوگیری از گم‌شدن پیام

در PostgreSQL انتخاب ردیف‌ها با FOR UPDATE SKIP LOCKED انجام می‌شود و در SQLite تراکنش انحصاری به‌کار می‌رود. اگر Redis در دسترس نباشد، Outbox به pending برمی‌گردد؛ اگر Worker پیش از Mark Published متوقف شود، Lease منقضی و Worker دیگر آن را بازیابی می‌کند. پنجره Crash پس از XADD و پیش از ثبت published می‌تواند Duplicate تولید کند؛ بنابراین تحویل at-least-once است.

Redis Consumer Group، Pending Entries List و XAUTOCLAIM بازیابی Worker متوقف‌شده را فراهم می‌کنند. Sequence Gap در Pending می‌ماند و پس از رسیدن Sequence گمشده دوباره امتحان می‌شود. پیام دائماً نامعتبر به DLQ منتقل می‌شود؛ ابتدا DLQ ثبت می‌شود و بعد پیام اصلی ACK می‌شود تا شکست DLQ پیام را از بین نبرد.

### ۳. رفتار API در شکست تراکنش

اگر تراکنش DB شکست بخورد، API پاسخ 503 می‌دهد و Nonce همان تحویل امضاشده را آزاد می‌کند تا Retry با همان Nonce ممکن باشد. پس از Commit موفق، Nonce آزاد نمی‌شود. اگر کلاینت پاسخ Commit را گم کند و با Nonce جدید همان داده را دوباره بفرستد، رکورد خام تکراری ممکن است در جدول شواهد باقی بماند؛ Sequence/Source Replay Ledger از اجرای دوباره تغییر State Detector جلوگیری می‌کند.

### ۴. نگهداری Outbox و حداقل مجوز

Runtime Role فقط SELECT/INSERT و UPDATE محدود به Status/Lease/Attempt/Published fields دارد؛ payload و identity قابل Update نیستند و DELETE نیز ممنوع است. فرمان iot-integrity-online-outbox-prune --retention-days N برای نگهداری کنترل‌شده فقط ردیف‌های published قدیمی را پاک می‌کند. این فرمان به IOT_POSTGRES_MIGRATION_URL و حساب Owner نیاز دارد؛ Retention اجباری است و Pending/Leased هرگز حذف نمی‌شوند.

### ۵. آزمون و شواهد

Commit 43aa49a5 با شواهد زیر آزموده شد:

- Python CI #51061240782: Python 3.11 و 3.12 هرکدام ۳۷۰ passed و ۱۸ skipped؛ API ۶۲؛ PostgreSQL ۲۳؛ TimescaleDB ۱۵؛ MQTT ۲۳؛ Redis ۹؛ Ruff موفق.
- Clean OS #51061240799: Windows/Ubuntu × Python 3.11/3.12، چهار Runner موفق.
- Gitleaks #51061240660 موفق؛ Dashboard smoke #51061240749 هفت تست موفق.
- Supply-chain #51061240690: CycloneDX 1.6 با ۷۲ مؤلفه، ۷۱ وابستگی ثالث؛ یک یافته خام در Pillow 13.0.0/CVE-2026-137940 با VEX محدود بررسی شد و یافته تأییدنشده صفر ماند.

### ۶. محدودیت‌های باقی‌مانده

Outbox اتمیک بودن ثبت Measurement/Audit/پیام قابل انتشار در PostgreSQL را تأمین می‌کند، نه exactly-once انتقال Redis. Redis HA/ACL/TLS، persistence، Backup/DR، مانیتورینگ backlog، retention/partition واقعی، stress/load، throughput، latency p50/p95، failover چندمیزبانه و HIL/Gateway هنوز باید در Stage/Production تأیید شوند. اجرای PIADE خام و Dataset مستقل Cross-Domain دارای مجوز، ارزیابی مدل روی Holdout واقعی و GPU/HIL نیز باز هستند.


## الحاقیه شواهد E2E و PostgreSQL Lease Fencing — Commit 7fe13b8d — ۲۲ دسامبر ۲۰۲۶

آزمون جدید E2E در Redis واقعی، مسیر Outbox را از DB تا Detection می‌بندد: Measurement و Outbox در SQLite ذخیره می‌شوند؛ Dispatcher آن را در Redis Streams منتشر می‌کند؛ Outbox به published تغییر می‌کند؛ Detection Consumer پیام را می‌خواند، OnlineStreamProcessor را اجرا می‌کند، State و Replay Ledger را Commit و پیام را ACK می‌کند. آزمون تأیید می‌کند Redis Stream و Pending خالی شوند، State روی Sequence 11 باشد و Outbox در وضعیت published بماند. یک Poll بعدی Dispatcher نباید پیام دیگری منتشر کند.

در PostgreSQL، دو اتصال مستقل با Barrier هم‌زمان برای یک Outbox Claim می‌کنند؛ دقیقاً یک Worker Lease می‌گیرد. پس از انقضای Lease، Worker دوم پیام را Reclaim می‌کند. Worker قدیمی به‌علت Lease fencing اجازهٔ Mark Published ندارد و تنها مالک جدید موفق می‌شود. آزمون Runtime Role نیز درج/Claim/Published را با حساب عملیاتی واقعی انجام می‌دهد و عدم دسترسی DELETE را تأیید می‌کند.

شواهد: Python CI #51063594834، ۳۷۰ passed و ۱۸ skipped برای هر دو Python 3.11/3.12؛ API ۶۲؛ PostgreSQL ۲۴؛ TimescaleDB ۱۵؛ MQTT ۲۳؛ Redis ۱۰؛ Ruff موفق. Clean OS #51063594931 چهار Runner موفق و Gitleaks #51063594859 نیز موفق‌اند.

## الحاقیه نهایی Trust Calibration Drift، متریک‌های Prometheus و حداقل دسترسی Runtime — ۲۳ دسامبر ۲۰۲۶

### پایش پس از Inference و تاریخچه مستقل

پس از ثبت نسخه‌دار Policy کالیبره‌شده در ModelArtifactRegistry، مسیر ارزیابی Drift جدا از Online Prediction اجرا می‌شود. Predictor فقط Featureهای مجاز و وضعیت احراز اصالت را می‌بیند و Label دریافت نمی‌کند. CLI نصب‌شدهٔ `iot-integrity-trust-monitor` CSV خروجی پس از Inference را همراه هویت Policy ثبت‌شده می‌خواند؛ `policy_sha256`، `dataset_fingerprint` و `label_policy_fingerprint` هر ردیف باید با همان نسخهٔ Registry منطبق باشند. Label مستقل در این مرحله صرفاً برای ارزیابی post-inference مصرف می‌شود.

برای هر Window، Brier، Log-Loss، ECE، MCE، False-Accept Rate و Trusted Recall در برابر baseline ثابت Holdout و محدودیت‌های ثبت‌شدهٔ Policy مقایسه می‌شوند. سه وضعیت به‌صورت مجزا ذخیره می‌شوند: `ok`، `alert` و `insufficient_samples`. در وضعیت داده ناکافی، Metric ساختگی تولید نمی‌شود و Window سالم تلقی نمی‌شود. `--fail-on-non-ok` پس از ذخیره گزارش برای alert یا insufficient exit code ۲ می‌دهد؛ خطای اعتبارسنجی/ذخیره exit code ۱ دارد.

### پایگاه داده و حداقل مجوز

تاریخچهٔ Trust Calibration در جدول مستقل `trust_calibration_monitoring_snapshots` نگهداری می‌شود و با PSI/Latency جدول `model_monitoring_snapshots` مخلوط نمی‌شود. کلید یکتای `model_name@version + window_id` Retry با محتوای یکسان را idempotent می‌کند و بازاستفاده از همان Window ID با محتوای متفاوت رد می‌شود. Migration افزایشی `0007_trust_cal_drift` این جدول و Index تاریخچه را به SQLite/PostgreSQL می‌افزاید. Runtime Role PostgreSQL فقط SELECT/INSERT دارد؛ تست مجوز صریحاً ثابت می‌کند UPDATE و DELETE روی تاریخچهٔ Trust Calibration مجاز نیستند.

Dashboard Streamlit صفحهٔ Read-only مستقلی برای مشاهدهٔ وضعیت، SHA Policy، Fingerprintها، Metricها و Alertهای هر Window دارد.

### متریک‌های Prometheus با Cardinality محدود

Exporter موجود `iot-integrity-online-exporter` آخرین Snapshot Persisted Trust Calibration را با Query محدود به یک ردیف می‌خواند و Window یا Label جدیدی نمی‌سازد. متریک‌های ثابت عبارت‌اند از:

- وجود آخرین Window و وضعیت One-hot برای `ok`، `alert` و `insufficient_samples`.
- شمار نمونه‌ها و تعداد Labelهای Trusted/Untrusted.
- زمان Window و سن Snapshot.
- Brier، Log-Loss، ECE، MCE، False-Accept Rate و Trusted Recall همراه Gaugeهای `*_available`.
- شمار Alertها و دسته‌بندی ثابت Alertها.

برای جلوگیری از Cardinality و افشای هویت، Model Name/Version، Dataset/Label Fingerprint، Policy SHA، Window ID، Sensor ID، Feature Name و متن Alert خام به‌عنوان Prometheus Label منتشر نمی‌شوند. اگر Window وجود نداشته باشد، Gauge وجود برابر صفر و وضعیت‌های One-hot صفر هستند. در صورت insufficient samples، Gaugeهای `*_available=0` منتشر می‌شوند و مقدار صفر برای Metric محاسبه‌نشده جعل نمی‌شود.

Endpointهای Exporter به‌صورت پیش‌فرض روی Loopback Bind می‌شوند. Bind غیرمحلی به Bearer Token حداقل ۳۲ نویسه نیاز دارد؛ Bearer به‌تنهایی رمزنگاری انتقال نیست و برای دسترسی راه دور باید TLS/شبکه خصوصی یا Reverse Proxy امن استفاده شود.

### شواهد قطعی CI روی SHA کد/تست

- SHA: `6b740bcf889b398f17c272f0480e96482af0104940dde6f5de4613b060fae989`.
- Python CI #51256972140: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **۶۴۷ passed و ۱۸ skipped**.
- Dataset/PIADE Gateها: **۷۹** و **۲۴** تست موفق؛ Coverage برابر **۸۸٫۸۰٪** و **۹۰٫۴۱٪**؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Integration: API/OIDC **۶۲**؛ PostgreSQL **۲۷**؛ Redis **۱۲**؛ MQTT Bridge **۲۳**؛ TimescaleDB **۱۵** تست موفق.
- Clean OS #51256972133: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51256972139 روی همان SHA موفق.
- Commit شامل تست منفی Runtime Role است که نبود مجوز UPDATE و DELETE را برای Trust Calibration History کنترل می‌کند.

### محدودیت اعتبار علمی و Production

این شواهد، صحت نرم‌افزار، ذخیرهٔ Append-only، idempotency، کنترل مجوز، متریک‌های محدود از نظر Cardinality و رفتار Exporter را تأیید می‌کنند؛ اما Ground Truth مستقل، کیفیت Calibration، نرخ خطای میدانی، صحت فیزیکی اندازه‌گیری یا تشخیص حمله را اثبات نمی‌کنند. دادهٔ واقعی دارای مجوز، Cross-Device/Cross-Time/Plant holdout، Confidence Interval، SLO هشدار، Alertmanager/SIEM، Retention/Partition، Backup/DR، HA/Failover، امضای دیجیتال/KMS و HIL/Production همچنان باز هستند.


## الحاقیه Recording/Alert Rules برای Trust Calibration در Prometheus — ۲۳ دسامبر ۲۰۲۶

### منبع واحد Ruleها

فایل `prometheus/trust_calibration_rules.yml` دو گروه مستقل دارد:

1. **Recording Rules** برای وضعیت One-hot آخرین Window، وجود Snapshot، سن Window و Categoryهای ثابت Brier/Log-Loss/ECE/False-Accept/Trusted Recall/insufficient-support.
2. **Alert Rules** برای Snapshot missing/stale، insufficient samples، Drift کلی، افت متریک‌های Calibration، افت Operating Point و شکست آخرین Refresh در Exporter.

این Ruleها از Metricهای ثابت Exporter استفاده می‌کنند و شناسه Policy/Window/حسگر/Feature/Dataset/Fingerprint را به Label تبدیل نمی‌کنند. فایل هیچ Receiver یا مقصد Notification تعریف نمی‌کند؛ Routing در Alertmanager باید جداگانه با Secret Store و TLS تنظیم شود.

نمونهٔ اتصال Prometheus:

~~~yaml
rule_files:
  - /etc/prometheus/rules/trust_calibration_rules.yml
~~~

اعتبارسنجی:

~~~bash
promtool check rules prometheus/trust_calibration_rules.yml
promtool check config /etc/prometheus/prometheus.yml
~~~

تست `tests/test_prometheus_rules.py` ساختار YAML، یکتایی Group/Rule Name، ثابت‌بودن Labelها، عدم استفاده از شناسه‌های پرکاردینالیتی، Categoryهای لازم و جداسازی حالت‌های missing/stale/insufficient/degradation را بررسی می‌کند. اگر `promtool` در محیط آزمون نصب باشد، همان تست اعتبارسنجی Promtool را نیز اجرا می‌کند؛ در CI فعلی اعتبارسنجی ساختاری YAML تأیید شده است.

۱۵ دقیقه برای نبود Window، ۹۰۰ ثانیه برای Stale و Hold Durationهای ۵/۱۵ دقیقه **مقادیر نمونه** هستند؛ پیش از Production باید با Cadence ارزیابی، تاخیر Ground Truth و SLO مصوب تنظیم شوند. Ruleها هیچ اقدام خودکاری روی حسگر یا Policy انجام نمی‌دهند.

### شواهد قطعی CI روی SHA کد/تست

- SHA: `c4da0eec2ce61b0fc15ff10f10427ea2be585729c5f6934faffb1ccb07661354`.
- Python CI #51259037980: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **۶۵۱ passed و ۱۸ skipped**.
- API/OIDC ۶۲؛ PostgreSQL ۲۷؛ Redis ۱۲؛ MQTT Bridge ۲۳؛ TimescaleDB ۱۵ تست موفق.
- Dataset/PIADE Gateها ۷۹ و ۲۴ تست موفق؛ Coverage برابر ۸۸٫۸۰٪ و ۹۰٫۴۱٪؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51259037977: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق؛ Gitleaks #51259038095 روی همان SHA موفق.
- SBOM #51256739802 روی SHA پایهٔ Runtime `ad383db6` موفق؛ تغییرات بعدی Runtime Dependency جدیدی اضافه نکردند.

### محدودیت باقی‌مانده

Templateها Notification تحویل نمی‌دهند. Alertmanager Receiver، Secret File/Store، TLS، grouping/inhibition، retry/repeat، Alertmanager HA، Webhook/SIEM/Email/On-call و SLO مصوب باید متناسب با محیط مقصد تکمیل شوند. CI صحت YAML/Rule logic و Cardinality را بررسی می‌کند؛ تحویل عملیاتی هشدار یا SLA پاسخگویی را اثبات نمی‌کند.

## الحاقیه وضعیت مخزن و بستهٔ نسخه ۱٫۶ — ۲۳ دسامبر ۲۰۲۶

- Manifest/QA نهایی بسته، ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX و ۲۱ PPTX را ثبت می‌کنند؛ سه ZIP کامل، منتور و شرکت‌کننده نیز با Checksum مستقل و CRC موفق در مخزن موجودند.
- Python CI روی SHA `63e461f3c4cd666ab379864688718ac8be19b51d517d15f3cf6b1f861e1af9a9` با ۷/۷ Job و Clean OS با ۴/۴ Runner موفق شدند. Gitleaks نیز روی همان SHA موفق بود.
- آخرین HEAD مستندات/Workflow در زمان این الحاقیه `e868980afbc5b27ae0ed3a29cc153df6c2fe00fd15d14db800ca71d7620c8416` است و برای آن اجرای مجدد Python CI، Clean OS و Gitleaks شروع شده است.
- Workflow انتشار دستی v1.6 آماده و فعال است، اما GitHub Release/Tag هنوز ایجاد نشده است. Branch Protection شاخه main در ۲۴ دسامبر ۲۰۲۶ فعال و کامل شد (`protected=true`، ۱۳/۱۳ Required Check، enforcement=`everyone`)؛ برای ادغام PRها یک Approval از Reviewer مستقل با Write لازم است.
- نتایج تجربی این گزارش و بسته همچنان Synthetic-only هستند؛ داده واقعی مجاز، Ground Truth مستقل، Cross-Plant/HIL و سرویس‌های Production نیازمند شواهد بیرونی‌اند.

