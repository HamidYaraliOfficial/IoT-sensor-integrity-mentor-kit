# وضعیت نهایی انتشار — IoT Sensor Integrity Mentor Kit v1.6

**تاریخ بسته:** ۲۳ دسامبر ۲۰۲۶  
**شاخه انتشار:** main  
**زبان بسته آموزشی:** فارسی، راست‌به‌چپ  
**وضعیت:** بسته ۱٫۶ در main commit و QA شده؛ انتشار رسمی GitHub Release هنوز نیازمند تأیید مالک است

## فایل‌های تحویل

| فایل | کاربرد |
|---|---|
| IoT_Sensor_Integrity_Deliverables_FA_v1.6.zip | بسته جامع همه اقلام خروجی نسخه ۱٫۶ |
| 01_MENTOR_PACKAGE_FA_v1.6.zip | نسخه کامل مدرس/منتور، شامل یادداشت‌ها، پاسخ‌ها، اسناد داوری، QA و منابع تصویری |
| 02_PARTICIPANT_PACKAGE_FA_v1.6.zip | نسخه قابل توزیع برای شرکت‌کنندگان، شامل جزوه‌ها و اسلایدهای پاک‌سازی‌شده و تمرین‌های بدون پاسخ‌نامه |
| ROLE_PACKAGE_MANIFEST_FA_v1.6.json و ROLE_PACKAGE_SHA256.txt | فهرست اعضا، تعداد فایل‌ها، حجم و SHA-256 بسته‌ها |

## محتوای تحویل

- ۱۹ جزوه ماژولی در Word/PDF.
- ۱۹ ارائه مستقل ماژولی در PowerPoint/PDF.
- شش راهنمای خانواده حمله.
- کتاب جامع، راهنمای آزمایشگاه، کدنویسی، Dataset Engineering، پایگاه داده، پژوهش و ارزیابی.
- راهنمای گزارش نهایی و ارائه مسابقه و قالب‌های عملی.
- محتوای اختصاصی مدرس در بسته منتور جدا شده است؛ پاسخ تشریحی انتهای ماژول‌ها از نسخه شرکت‌کنندگان حذف شده است.
- فایل‌های گرافیکی و نمودارهای PNG/SVG و Preview Sheetها در بسته کامل/منتور حفظ شده‌اند؛ تصویر شخصی در خروجی استفاده نشده است.

## معیارهای کنترل انتشار

Workflow انتشار قبل از Push نهایی موارد زیر را کنترل می‌کند:

1. تعداد اسناد نسخه اصلی: ۵۹ PDF با ۵۰۰ صفحه، ۳۸ DOCX و ۲۱ PPTX.
2. ۱۹ جزوه و ۱۹ Deck مستقل، همراه نسخه Word/PowerPoint قابل ویرایش.
3. CRC هر سه ZIP و SHA-256 هر سه فایل.
4. وجود یادداشت مدرس، راهنمای داوری و فایل امتیازدهی در بسته منتور.
5. وجود ۱۹ جزوه و ۱۹ ارائه در بسته شرکت‌کنندگان.
6. حذف پاسخ‌های تشریحی، یادداشت‌های ارائه و مسیرهای اختصاصی منتور از بسته شرکت‌کنندگان.

## مرز استفاده و ادعا

این انتشار، بسته آموزشی/اجرایی نسخه ۱٫۶ را برای استفاده منتور و شرکت‌کننده آماده می‌کند. نتایج benchmark مصنوعی در اسناد با برچسب Synthetic نگه داشته شده‌اند و به‌عنوان عملکرد صنعتی یا اعتبارسنجی روی داده میدانی معرفی نمی‌شوند. اتصال IdP و Broker واقعی، مدیریت KMS/Vault/HSM، استقرار چندمیزبانه، HIL/Gateway، پذیرش دستی روی Desktop و مجوز نهایی داده‌های بیرونی نیازمند محیط و دسترسی مالک پروژه‌اند؛ این موارد بخشی از ادعای انتشار بسته آموزشی نیستند.

## حقوق و انتساب دارایی‌ها

- ثبت اولیه منابع و مجوزهای شناسایی‌شده در [ASSET_RIGHTS_REGISTER_FA.md](ASSET_RIGHTS_REGISTER_FA.md) قرار دارد.
- فهرست مجوز ۷۲ مؤلفه SBOM ثبت شده است. `pydeck 0.9.4` در CycloneDX بدون License field بود؛ PyPI رسمی Apache-2.0 را برای همان نسخه اعلام می‌کند و Override دقیق آن در `docs/security/sbom_license_overrides.json` ثبت و با تست واحد اعتبارسنجی می‌شود. Provenance فایل Wheel موجود نیست.
- ۱۳ خانواده نمودار/تصویر از کد ترسیمی داخلی مخزن تولید شده‌اند؛ Noto Sans Arabic (OFL 1.1) و DejaVu Sans (Bitstream Vera-based) به‌عنوان فونت‌های ساخت شناسایی شده‌اند.
- این بررسی اولیه، حق بازنشر کامل متن‌ها، بارم‌بندی رسمی، داده‌ها، علائم تجاری یا محتوای اقتباسی را تأیید نمی‌کند. تأیید صاحب حق و کنترل Font embedding قبل از انتشار عمومی لازم است.
- تا ثبت این تأییدها، GitHub Release رسمی نباید ایجاد شود.

## وضعیت GitHub Release رسمی

فایل‌های سه بسته، Manifest، QA و Checksum در شاخه `main` موجودند. Workflow دستی `.github/workflows/publish-release-v1.6.yml` اکنون دو ورودی صریح `confirm_release=yes` و `rights_approval=yes`، رکورد `RIGHTS_APPROVAL_FA_v1.6.json` و Environment محافظت‌شده `v1.6-public-release` را لازم دارد. اسکریپت `scripts/validate_release_rights.py` تأیید صاحب حق، هشت حوزه بررسی و Hash بسته را با سه منبع Manifest و ZIP واقعی تطبیق می‌دهد. رکورد فعلی عمداً `pending` است؛ تا تأیید واقعی صاحب حق و تنظیم Required reviewer با Prevent self-review در Settings، Release ساخته نمی‌شود. اسکریپت PowerShell قدیمی `scripts/publish_release_v1_6.ps1` برای جلوگیری از دورزدن Environment غیرفعال شده است. این سند وضعیت فایل‌های بسته را تأیید می‌کند، نه انتشار در صفحه Releases.

Workflowهای ساخت نسخه‌های ۱٫۳ تا ۱٫۶ و آزمایش ML فقط Artifact می‌سازند و Push مستقیم به `main` ندارند. Workflow `promote-v1.6-artifact.yml` پس از Build موفق روی `main` Artifact دقیق را دانلود و Validate می‌کند و در صورت تفاوت، فقط روی شاخهٔ Automation Push کرده و PR می‌سازد؛ Merge خودکار ندارد. بنابراین از ۱۸ Workflow فقط دو مسیر نوشتن محدود دارند: همین Promotion روی شاخهٔ Automation و Workflow انتشار رسمی v1.6 که پشت Environment و تأیید حقوق است. تست `tests/test_workflow_safety.py` این مرز را کنترل می‌کند.

**Secret لازم برای Promotion:** Repo Admin باید Secret `V1_6_PROMOTION_TOKEN` را در Settings → Secrets and variables → Actions بسازد. مقدار آن Fine-grained Token محدود به همین Repository با فقط `Contents: Read and write` و `Pull requests: Read and write` است. این Secret فقط برای Push شاخهٔ Automation و ساخت PR استفاده می‌شود تا CI عادی `pull_request` اجرا شود؛ `GITHUB_TOKEN` خود Workflow فقط Actions/Contents read دارد. نبود Secret باعث توقف Fail-closed پیش از Push می‌شود؛ هیچ مجوز Admin، Workflows یا Bypass لازم نیست.

**مسیر انتقال خروجی Build:** Artifact با نام `v1.6-built-release-<commit-sha>` تا ۱۴ روز در Actions می‌ماند. Workflow `promote-v1.6-artifact.yml` پس از Build موفق روی `main` آن را دریافت، Validate و با فایل‌های `main/docs/releases/v1.6/files/` مقایسه می‌کند؛ در صورت تفاوت، PR بازبینی‌شده برای `main` می‌سازد و در صورت یکسانی، بدون PR خاتمه می‌یابد. هیچ Push مستقیمی به `main` و هیچ Merge خودکاری انجام نمی‌شود. راهنمای مرحله‌به‌مرحله در [راهنمای تکمیل فقط با رابط GitHub](../../GITHUB_ONLY_FINALIZATION_GUIDE_FA.md)، بخش «گام صفر: ساخت، دریافت و انتقال کنترل‌شدهٔ بسته v1.6» آمده است.

**Artifact مربوط به Validator در PR:** اجرای `Validate Persian IoT Sensor Integrity release v1.6` فقط Artifact با نام `v1.6-visual-qa` شامل پیش‌نمایش‌ها و فایل‌های QA منتخب را برای هفت روز بارگذاری می‌کند؛ سه ZIP کامل انتشار را از این Artifact دریافت نکنید. Artifact کامل سه بسته با Workflow جداگانه `Build and validate Persian IoT Sensor Integrity package v1.6` روی `main`، پس از Push تغییر Source/Workflow یا اجرای دستی ساخته می‌شود و نام آن `v1.6-built-release-<commit-sha>` با Retention چهارده‌روزه است.

## دریافت

پس از سبزشدن Workflow، فایل‌های ZIP و Manifest از پوشه زیر در شاخه main دریافت می‌شوند:

docs/releases/v1.6/files/
