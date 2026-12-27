# ثبت حقوق و انتساب دارایی‌های نسخه ۱٫۶

**نسخه سند:** ۱٫۰  
**تاریخ ممیزی اولیه:** ۲۴ دسامبر ۲۰۲۶  
**دامنه:** دارایی‌های قابل شناسایی در بسته آموزشی v1.6 و مسیرهای ساخت آن  
**وضعیت کلی:** شواهد فنی و مجوزهای شناخته‌شده ثبت شده‌اند؛ تأیید نهایی صاحب حق و ممیزی محتوای متنی/اقتباسی همچنان باز است.

> این سند نظر حقوقی یا تأیید مالکیت نیست. مشاهده منبع در مخزن یا پیدا کردن مجوز عمومی، به‌تنهایی اثبات نمی‌کند که همه محتوای خروجی قابل بازتوزیع است.

## ۱. نمودارها و تصاویر تولیدشده توسط پروژه

منبع اصلی تولید:
- `docs/releases/v1.6/source/visuals/generate_visuals.py`
- خروجی‌ها در `docs/releases/v1.6/files/source_assets/visuals/`

در بررسی اسکریپت، نمودارها با Matplotlib، NumPy و primitiveهای ترسیمی تولید می‌شوند. در این اسکریپت فراخوانی شبکه، URL بارگیری تصویر، خواندن عکس خارجی یا واردسازی تصویر آماده مشاهده نشد. خروجی‌ها شامل ۱۳ خانواده PNG/SVG هستند:

| دارایی | ماهیت مشاهده‌شده | وضعیت حقوق |
|---|---|---|
| `evaluation_metric_map` | نمودار معیارهای ارزیابی، تولیدشده با کد | تأیید پدیدآورنده/صاحب حق لازم است |
| `evaluation_split_design` | نمودار طراحی Split و جلوگیری از Leakage | تأیید پدیدآورنده/صاحب حق لازم است |
| `event_level_matching` | خط زمانی تطبیق رخداد | تأیید پدیدآورنده/صاحب حق لازم است |
| `illustrated_iot_cover_16x9` | جلد تصویرسازی‌شده با اشکال ترسیمی | تأیید پدیدآورنده/صاحب حق لازم است |
| `iot_data_model_er` | مدل مفهومی داده/ER | تأیید پدیدآورنده/صاحب حق لازم است |
| `model_family_map` | نقشه خانواده‌های مدل | تأیید پدیدآورنده/صاحب حق لازم است |
| `official_scoring_100_40` | نمودار بارم‌بندی | علاوه بر مالکیت نمودار، منبع/اجازه بازنشر محتوای بارم‌بندی باید تأیید شود |
| `reference_pipeline` | نمودار خط لوله مرجع | تأیید پدیدآورنده/صاحب حق لازم است |
| `replay_time_semantics` | نمودار معنای زمان و Replay | تأیید پدیدآورنده/صاحب حق لازم است |
| `six_attack_patterns` | نمودار الگوهای مصنوعی شش حمله | تأیید پدیدآورنده/صاحب حق لازم است؛ اعداد/سیگنال‌ها باید مصنوعی و مستند بمانند |
| `synthetic_sensor_correlation` | ماتریس هم‌بستگی مصنوعی آموزشی | تأیید پدیدآورنده/صاحب حق لازم است؛ نباید به‌عنوان داده واقعی معرفی شود |
| `synthetic_v04_baseline_results` | نمودار نتایج Baseline مصنوعی | تأیید پدیدآورنده/صاحب حق لازم است؛ نتایج باید با برچسب Synthetic باقی بمانند |
| `trust_architecture_layers` | نمودار لایه‌های اعتماد | تأیید پدیدآورنده/صاحب حق لازم است |

**یافته فنی محدود:** منبع تولید این تصاویر در مسیر بررسی‌شده، کد ترسیمی داخلی مخزن است؛ هیچ دارایی تصویری ثالث در اسکریپت وارد نمی‌شود. این یافته مجوز استفاده از هر متن، استاندارد، جدول امتیازدهی یا مفهوم اقتباس‌شده‌ای را که ممکن است داخل نمودار آمده باشد، ثابت نمی‌کند.

## ۲. فونت‌های استفاده‌شده

| فونت | کاربرد در ساخت | مجوز/انتساب شناسایی‌شده | اقدام باقی‌مانده |
|---|---|---|---|
| Noto Sans Arabic | متن فارسی Word/PowerPoint/PDF؛ نام خانواده در `build_release.py` ثبت شده و Workflow بسته‌های Noto را روی Runner نصب می‌کند | SIL Open Font License 1.1؛ © The Noto Project Authors. منبع رسمی: https://github.com/notofonts/arabic و https://notofonts.github.io/noto-docs/website/use/ | نسخه واقعی بسته سیستم‌عامل/فونت در Runner و وضعیت Embed شدن Font در PDF نهایی ثبت شود؛ اگر فایل فونت مستقلاً توزیع شد، متن کامل OFL و Reserved Font Nameها رعایت شود |
| DejaVu Sans / DejaVu Sans Mono | متن لاتین، کد و برخی شکل‌های برداری/نمودارها | مجوز DejaVu مبتنی بر Bitstream Vera؛ DejaVu changes در Public Domain است؛ copyright/trademark/permission notice برای کپی خود Font Software باید حفظ شود. منبع رسمی: https://github.com/dejavu-fonts/dejavu-fonts/blob/master/LICENSE و https://github.com/dejavu-fonts/dejavu-fonts/blob/master/README.md | نسخه واقعی و وضعیت Embed شدن در PDF/خروجی برداری کنترل شود؛ اگر فایل فونت مستقلاً توزیع شد، تمام noticeهای لازم همراه آن بیاید |

در فهرست فایل‌های بسته v1.6 که بررسی شد، فایل باینری مستقل با پسوند TTF/OTF در `source_assets/visuals` وجود نداشت؛ Workflow از بسته‌های فونت سیستم‌عامل استفاده می‌کند. این موضوع به‌تنهایی وضعیت Embed شدن فونت در PDF یا Word/PPTX را تعیین نمی‌کند. قبل از انتشار عمومی، خروجی‌های نهایی از نظر Font embedding/subsetting و noticeهای لازم بررسی شوند.

## ۳. ابزارهای ساخت و کتابخانه‌ها

- Matplotlib و NumPy برای تولید نمودارهای داخلی استفاده می‌شوند.
- python-docx و python-pptx برای ساخت اسناد Office استفاده می‌شوند.
- PyMuPDF برای پردازش PDF و Pillow برای QA/Contact Sheet استفاده می‌شود.
- مجوز هر کتابخانه باید از SBOM و metadata همان نسخه ثبت شود؛ این جدول جایگزین فهرست مجوزهای کامل وابستگی‌ها نیست.
- Pillow 13.0.0 در زمان این ممیزی یک یافته آسیب‌پذیری Moderate با شناسه GHSA-rr9w-vmjp-9cg9 دارد. این یافته با VEX محدود به مسیرهای داخلی بررسی‌شده گزارش می‌شود؛ **وصله‌شده تلقی نمی‌شود** و این سند مجوز عمومی استفاده downstream از آن را نمی‌دهد.

## ۴. فهرست مجوز وابستگی‌های نرم‌افزاری (SBOM)

این فهرست از Artifact واقعی SBOM زیر استخراج شده است، نه از حدس درباره فایل‌های requirements:

- Run: [Software supply-chain audit #51737151525](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51737151525)
- Override کنترل‌شدهٔ مجوز: `docs/security/sbom_license_overrides.json`. اسکریپت `scripts/validate_supply_chain.py` آن را فقط با PURL، نام و نسخهٔ دقیق تطبیق می‌دهد و `license-audit.json` را داخل Artifact می‌نویسد؛ فایل خام CycloneDX بدون تغییر باقی می‌ماند.
- PR head بررسی‌شده: `ec6bc38748de332d28c865044ed249d950ee38d8a66a2f8a50c3f5d6f0ff6469`
- Artifact: `software-supply-chain-7cb44a2488f9d50051ed6cdb4835c955acebd414fc3dccfae1bc5c3c7aad48dc` (ID `17829314455`)
- محیط نصب برای ممیزی شامل Extraهای `api,database,auth-user,auth-distributed,ml,dashboard` بوده است؛ بنابراین این فهرست مؤلفه‌های وابستگی این ترکیب اجرایی/اختیاری را پوشش می‌دهد، نه فقط نصب Core.
- CycloneDX: ۷۲ مؤلفه؛ pip-audit: ۷۱ بسته ثالث؛ یک یافته خام Pillow که فقط با VEX محدود ارزیابی شده است.

**توجه به کیفیت Metadata:** مقادیر زیر عیناً از فیلد License در SBOM گرفته شده‌اند. عباراتی مانند `License :: OSI Approved :: BSD License` طبقه‌بندی قدیمی PyPI هستند، نه شناسه SPDX دقیق؛ آن‌ها را بدون بررسی متن مجوز upstream به BSD-3-Clause تبدیل نکرده‌ام.

| بسته و نسخه | مقدار License ثبت‌شده در SBOM | اقدام |
|---|---|---|
| alembic 1.20.1 | MIT | ثبت اولیه |
| altair 6.4.0 | BSD-3-Clause | ثبت اولیه |
| annotated-doc 0.0.7 | MIT | ثبت اولیه |
| annotated-types 0.8.0 | MIT | ثبت اولیه |
| anyio 4.16.0 | MIT | ثبت اولیه |
| attrs 26.1.0 | MIT | ثبت اولیه |
| certifi 2026.11.20 | MPL-2.0؛ Mozilla Public License 2.0 | بررسی Notice توزیع |
| cffi 2.1.1 | MIT-0 | ثبت اولیه |
| charset-normalizer 3.5.3 | MIT | ثبت اولیه |
| click 8.5.1 | BSD-3-Clause | ثبت اولیه |
| cloudpickle 3.1.3 | BSD-3-Clause | ثبت اولیه |
| contourpy 1.4.0 | BSD-3-Clause | ثبت اولیه |
| cryptography 51.0.1 | Apache-2.0 OR BSD-3-Clause | انتخاب/رعایت یکی از مجوزهای دوگانه طبق Notice |
| cycler 0.12.1 | License :: OSI Approved :: BSD License | متن مجوز upstream باید کنترل شود؛ نوع دقیق BSD از SBOM قابل استنتاج نیست |
| fastapi 0.168.4 | MIT | ثبت اولیه |
| filelock 4.7.0 | MIT | ثبت اولیه |
| fonttools 4.69.1 | MIT | ثبت اولیه |
| h11 0.16.0 | MIT | ثبت اولیه |
| httpcore 1.0.9 | BSD-3-Clause | ثبت اولیه |
| httptools 0.9.0 | MIT | ثبت اولیه |
| httpx 0.29.0 | BSD-3-Clause | ثبت اولیه |
| idna 3.22 | BSD-3-Clause | ثبت اولیه |
| itsdangerous 2.2.0 | License :: OSI Approved :: BSD License | متن مجوز upstream باید کنترل شود |
| Jinja2 3.1.6 | License :: OSI Approved :: BSD License | متن مجوز upstream باید کنترل شود |
| joblib 1.6.0 | BSD-3-Clause | ثبت اولیه |
| jsonschema 4.26.0 | MIT | ثبت اولیه |
| jsonschema-specifications 2025.9.1 | MIT | ثبت اولیه |
| kiwisolver 1.5.1 | License :: OSI Approved :: BSD License | متن مجوز upstream باید کنترل شود |
| Mako 1.4.3 | MIT | ثبت اولیه |
| MarkupSafe 3.0.4 | BSD-3-Clause | ثبت اولیه |
| matplotlib 3.11.2 | Python-2.0 | Notice و تعهدات مجوز بررسی شود |
| narwhals 2.31.0 | MIT | ثبت اولیه |
| numpy 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | مجوزهای اجزای همراه و Noticeها حفظ شوند |
| opentelemetry-api 1.46.2 | Apache-2.0 | ثبت اولیه |
| packaging 26.4 | Apache-2.0 OR BSD-2-Clause | مجوز دوگانه؛ Notice مناسب حفظ شود |
| pandas 2.3.3 | License :: OSI Approved :: BSD License | متن مجوز upstream باید کنترل شود |
| pillow 13.0.0 | MIT-CMU | مجوز و آسیب‌پذیری امنیتی جداگانه‌اند؛ GHSA-rr9w-vmjp-9cg9 همچنان وصله‌نشده است |
| pip 26.3.1 | MIT | ابزار نصب موجود در محیط ممیزی |
| protobuf 7.37.1 | BSD-3-Clause | ثبت اولیه |
| psycopg 3.3.11 | LGPL-3.0-only | الزامات LGPL و نحوه توزیع/پیوند بررسی شود |
| psycopg-binary 3.3.11 | LGPL-3.0-only | الزامات LGPL و Noticeهای باینری بررسی شود |
| pyarrow 26.0.1 | Apache-2.0 | ثبت اولیه |
| pycparser 3.12 | BSD-3-Clause | ثبت اولیه |
| pydantic 2.14.4 | MIT | ثبت اولیه |
| pydantic_core 2.50.5 | MIT | ثبت اولیه |
| pydeck 0.9.4 | SBOM فیلد License ندارد؛ PyPI رسمی برای نسخه 0.9.4 مجوز Apache License 2.0 اعلام می‌کند: https://pypi.org/project/pydeck/0.9.4/ | مجوز از PyPI cross-check شد؛ SBOM باید در چرخه بعدی اصلاح/تکمیل شود. Wheel منتشرشده Provenance ندارد؛ قبل از توزیع باینری، hash و منبع upstream دوباره کنترل شود. SHA-256 Wheel ثبت‌شده در PyPI: `d9d5501e8aa82616751ff0649b2041dec774a2630c28d3655305f365de9e2895`. |
| PyJWT 2.15.1 | MIT | ثبت اولیه |
| pyparsing 3.3.4 | MIT | ثبت اولیه |
| python-dateutil 4.0.0 | BSD-3-Clause | ثبت اولیه |
| python-dotenv 1.2.4 | BSD-3-Clause | ثبت اولیه |
| python-multipart 0.0.37 | Apache-2.0 | ثبت اولیه |
| pytz 2026.6 | MIT | ثبت اولیه |
| PyYAML 6.0.5 | MIT | ثبت اولیه |
| redis 8.2.1 | MIT | ثبت اولیه |
| referencing 0.37.0 | MIT | ثبت اولیه |
| requests 2.34.2 | Apache-2.0؛ Apache Software License classifier | ثبت اولیه |
| rpds-py 2026.12.2 | MIT | ثبت اولیه |
| scikit-learn 1.10.0 | BSD-3-Clause | ثبت اولیه |
| scipy 1.18.1 | License :: OSI Approved :: BSD License | متن مجوز upstream باید کنترل شود |
| SQLAlchemy 2.1.10 | MIT | ثبت اولیه |
| starlette 1.11.2 | BSD-3-Clause | ثبت اولیه |
| streamlit 1.69.0 | Apache-2.0 | ثبت اولیه |
| threadpoolctl 3.8.0 | BSD-3-Clause | ثبت اولیه |
| typing-inspection 0.4.5 | MIT | ثبت اولیه |
| typing_extensions 4.16.0 | PSF-2.0 | Notice مجوز PSF حفظ شود |
| tzdata 2026.6 | Apache-2.0 | ثبت اولیه |
| urllib3 2.8.1 | MIT | ثبت اولیه |
| uvicorn 0.58.0 | BSD-3-Clause | ثبت اولیه |
| uvloop 0.24.0 | MIT؛ Apache Software License classifier | مجوز و Noticeهای upstream بررسی شود |
| watchdog 7.1.1 | Apache-2.0 | ثبت اولیه |
| watchfiles 1.3.0 | MIT | ثبت اولیه |
| websockets 17.4 | BSD-3-Clause | ثبت اولیه |

**نتیجهٔ این ثبت:** یک مورد (`pydeck 0.9.4`) در SBOM هیچ شناسه یا نام مجوزی نداشت؛ PyPI رسمی برای همان نسخه Apache License 2.0 اعلام می‌کند، اما این برچسب در CycloneDX درج نشده و Wheel نیز Provenance ندارد. موارد با classifier قدیمی نیز به شناسه SPDX مشخص تبدیل نشده‌اند. برای انتشار عمومی باید متن مجوز/Notice توزیع هر بسته در نسخهٔ دقیق مورد استفاده کنترل شود؛ برای `pydeck` مجوز Apache-2.0 با منبع PyPI به‌صورت Override دقیق ثبت و با تست واحد محافظت می‌شود، اما Provenance فایل انتشار همچنان موجود نیست و باید در تصمیم انتشار لحاظ شود. این جدول یک ممیزی Metadata است، نه تأیید حقوقی نهایی.

## ۵. متن، داده، استاندارد و محتوای اقتباسی

موارد زیر هنوز نیازمند ممیزی جداگانه‌اند:
1. منبع رسمی و شرایط بازنشر بارم‌بندی/قواعد مسابقه که در `official_scoring_100_40` و اسناد داوری بازتاب یافته است.
2. همه نقل‌قول‌ها، تصاویر، نمودارها، جداول و متن‌های اقتباسی در ۵۹ PDF، ۳۸ DOCX و ۲۱ PPTX.
3. منابع علمی، استانداردها، RFCها و وب‌سایت‌هایی که در متن اسناد ذکر شده‌اند؛ استناد علمی لزوماً مجوز بازتولید شکل/متن کامل نیست.
4. هر Dataset، نمونه‌داده یا بخشی از Benchmark که به‌صورت فایل واقعی داخل بسته آمده باشد؛ داشتن لینک یا citation با داشتن حق بازتوزیع فایل داده یکسان نیست.
5. لوگو، نشان مسابقه یا علامت تجاری هر سازمان ثالث؛ استفاده صرفاً آموزشی نیز باید طبق شرایط صاحب علامت ارزیابی شود.

## ۶. قفل انتشار و رکورد تأیید حقوق

فایل `RIGHTS_APPROVAL_FA_v1.6.json` یک رکورد تأییدکنندهٔ حقوق برای **همین Hash دقیق** آرشیو جامع است. وضعیت فعلی آن `pending` است و تا زمانی که صاحب حق همهٔ موارد را بررسی نکرده، نباید به `approved` تغییر کند.

قفل فنی انتشار:
- نام فایل و SHA-256 باید با `ZIP_SHA256.txt`، `ROLE_PACKAGE_SHA256.txt`، `ROLE_PACKAGE_MANIFEST_FA_v1.6.json` و بایت‌های ZIP واقعی برابر باشد.
- هشت حوزهٔ حقوقی باید `confirmed=true` و حداقل یک مدرک مشخص داشته باشند.
- نام، سمت، GitHub username، زمان ISO-8601 دارای Timezone و بیانیهٔ تأیید صاحب حق الزامی است.
- GitHub Actions باید توسط همان GitHub username ثبت‌شده Dispatch شود.
- Job انتشار از Environment `v1.6-public-release` عبور می‌کند؛ مالک مخزن باید در Settings برای آن Required reviewer مستقل، **Prevent self-review** و منع Bypass مدیران را فعال کند.
- اسکریپت قدیمی PowerShell عمداً غیرفعال است تا مسیر انتشار بیرون از Environment محافظت‌شده وجود نداشته باشد.

این قفل فنی به‌معنی تأیید حقوقی نیست؛ فقط از تبدیل یک وضعیت `pending` به Release عمومی جلوگیری می‌کند. فایل تأیید باید توسط صاحب حق در GitHub UI تکمیل و با بازبینی مستقل Commit شود.

## ۷. تصمیم و تأیید صاحب پروژه

موارد زیر باید توسط صاحب حق یا مسئول حقوقی تکمیل شوند؛ از روی دسترسی مخزن قابل استنتاج نیستند:

- [ ] تأیید اینکه کد تولید ۱۳ خانواده تصویر فوق توسط پروژه تولید شده و حق انتشار آن‌ها در بسته v1.6 وجود دارد.
- [ ] تأیید منبع و اجازه بازنشر محتوای بارم‌بندی و مواد رسمی مسابقه.
- [ ] بازبینی مستقل محتوای اقتباسی تمام فایل‌های DOCX/PDF/PPTX و ثبت Attribution دقیق.
- [ ] تأیید حقوق بازتوزیع هر Dataset یا نمونه‌داده واقعی؛ فایل بدون مجوز روشن از بسته عمومی حذف شود.
- [ ] تأیید شرایط استفاده از نام/لوگو/نشان هر سازمان ثالث.
- [ ] کنترل Font embedding/subsetting خروجی‌های PDF و ثبت نسخه فونت و noticeها.
- [ ] تکمیل ستون تصمیم هر مورد در `LICENSE_DECISION.md` و تأیید کتبی موارد ابهام‌دار.
- [ ] ثبت نام/سمت تأییدکننده، تاریخ، دامنه تأیید و نسخه دقیق بسته‌ای که تأیید شده است.

**قاعده انتشار:** تا زمان بسته‌شدن موارد حقوقی بالا، بسته v1.6 از نظر فنی قابل ساخت و دارای Manifest/Checksum است، اما برای اعلام «تأیید حقوقی انتشار عمومی» آماده نیست. انتشار رسمی GitHub Release را تا ثبت تأیید صاحب حق متوقف نگه دارید.

## ۸. منابع رسمی مجوز فونت

- Noto Arabic — منبع پروژه و OFL 1.1: https://github.com/notofonts/arabic
- Noto fonts usage/licensing: https://notofonts.github.io/noto-docs/website/use/
- DejaVu fonts — README و انتساب: https://github.com/dejavu-fonts/dejavu-fonts/blob/master/README.md
- DejaVu fonts — متن مجوز: https://github.com/dejavu-fonts/dejavu-fonts/blob/master/LICENSE
