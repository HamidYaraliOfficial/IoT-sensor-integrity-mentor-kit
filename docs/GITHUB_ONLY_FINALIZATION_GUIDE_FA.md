# راهنمای تکمیل نهایی فقط با رابط وب GitHub

**مخزن:** [HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit)  
**تاریخ ممیزی:** ۲۴ دسامبر ۲۰۲۶  
**نیاز به Terminal / Git / GitHub CLI:** ندارد؛ تمام مراحل این راهنما از مرورگر و رابط GitHub انجام می‌شوند.

این راهنما برای مالک مخزن نوشته شده تا کارهای باقی‌مانده را بدون اجرای فرمان در رایانه انجام دهد. تغییرات کد، مستندات و تست‌ها را می‌توان از داخل مخزن و GitHub Actions مدیریت کرد؛ اما تنظیمات امنیتی Repository به دسترسی Admin و انتشار رسمی به دسترسی Write نیاز دارد.

## ۰. وضعیت فعلی که باید مبنا قرار گیرد

- آخرین Commit شاخه `main` در زمان ممیزی: `28b24c6d14aec25238faa1d01b026d92576fdbfdf89cf9dfc2cad2d6c99eb6ce`.
- Python CI روی این Commit با ۷/۷ Job موفق است.
- Clean OS روی Windows و Ubuntu با ۴/۴ Runner موفق است.
- Gitleaks موفق است.
- روی Commit کد قبلی، SBOM / pip-audit و Synthetic + Robustness Benchmark نیز موفق‌اند.
- در بررسی مستقیم Releaseها، Release رسمی و Tag با نام `v1.6` پیدا نشد.
- آخرین وضعیت ثبت‌شده در Issue شماره ۱۵ برای Branch Protection، غیرفعال بودن حفاظت `main` است. اتصال فعلی ابزار ممیزی مجوز خواندن تنظیمات Admin را ندارد؛ بنابراین این وضعیت را در صفحه Settings دوباره بررسی کنید.

شواهد و پیگیری:
- [Issue نهایی‌سازی شماره ۱۵](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/issues/15)
- [Python CI آخرین Commit](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51420338008)
- [Clean OS آخرین Commit](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51420335090)
- [Gitleaks آخرین Commit](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51420335170)

## ۱. فعال‌کردن Dependency Graph و Dependabot

این مرحله را قبل از فعال‌کردن Required Check مربوط به Dependency Review انجام دهید؛ Workflow موجود بدون Dependency Graph نمی‌تواند بررسی تغییرات وابستگی را کامل کند.

۱. وارد صفحه مخزن شوید:  
   https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit

۲. از نوار بالای مخزن روی **Settings** کلیک کنید. اگر Settings دیده نمی‌شود، از منوی بیشتر مخزن آن را باز کنید. برای این مرحله دسترسی Admin لازم است.

۳. در ستون سمت چپ، در بخش **Security** یا **Security and quality** وارد **Advanced Security** شوید.

۴. وضعیت گزینه‌های زیر را بررسی کنید و در صورت خاموش بودن Enable را بزنید:
   - **Dependency graph**
   - **Dependabot alerts**
   - **Dependabot security updates**

۵. پس از فعال‌سازی، صفحه را دوباره بررسی کنید تا وضعیت هر سه گزینه Enabled باشد. تنظیمات ممکن است چند لحظه برای پردازش نیاز داشته باشند.

۶. فایل `.github/dependabot.yml` از قبل در مخزن وجود دارد و برنامه به‌روزرسانی هفتگی Dependencyها را تعریف می‌کند؛ لازم نیست فایل یا Workflow دیگری برای این کار بسازید.

۷. به Pull Request باز مربوط به این راهنما بروید و تب **Checks** را باز کنید. Job با نام دقیق `dependency-review` باید اجرا و سبز شود. این Job تغییرات Runtime Dependency را بررسی می‌کند و سطح Moderate یا بالاتر را مسدود می‌کند.

اگر Job قبل از فعال‌سازی Dependency Graph شکست خورده است، پس از فعال‌سازی آن وارد **Actions → Dependency Review** شوید، اجرای مربوط به همان Pull Request را باز کنید و در صورت وجود گزینه **Re-run jobs** آن را دوباره اجرا کنید. نتیجه نهایی باید Success باشد؛ صرف روشن‌کردن گزینه‌ها کافی نیست.

## ۲. حفاظت شاخه main از داخل وب‌سایت

این تنظیم، از Push مستقیم و ادغام Pull Request بدون گذراندن کنترل‌های کیفیت جلوگیری می‌کند. مسیر زیر برای **Classic branch protection rule** است؛ چون اسکریپت آماده مخزن نیز همین نوع تنظیم را می‌سازد.

۱. به **Repository → Settings → Branches** بروید.

۲. در بخش **Branch protection rules** روی **Add classic branch protection rule** کلیک کنید.

۳. در **Branch name pattern** دقیقاً بنویسید:

```text
main
```

۴. گزینه **Require a pull request before merging** را فعال کنید. اسکریپت مرجع `scripts/configure_main_branch_protection.ps1` مقدار `required_approving_review_count = 0` را تعریف کرده است. اگر مدل نگهداری مخزن تک‌مالک است و بازبین مستقل در دسترس نیست، تعداد Required Approvals را مطابق همین اسکریپت روی `0` قرار دهید. اگر سیاست شما یک Approval مستقل می‌خواهد، مقدار `1` را نگه دارید؛ در آن صورت ادغام PR فقط پس از تأیید یک همکار دیگر با دسترسی Write ممکن است و نویسندهٔ PR نمی‌تواند PR خودش را تأیید کند.

**وضعیت ممیزی ۲۴ دسامبر ۲۰۲۶:** Branch Protection و ۱۳ Required Check فعال‌اند، اما تلاش ادغام PR #20 با خطای GitHub `At least 1 approving review is required by reviewers with write access` رد شد. مقدار Approval زنده با اسکریپت مرجع (صفر) ناسازگار است. قبل از Merge، این اختلاف را در Settings → Branches → Rule مربوط به `main` اصلاح کنید یا از بازبین مستقل تأیید بگیرید.

۵. گزینه **Require status checks to pass before merging** را فعال کنید.

۶. گزینه **Require branches to be up to date before merging** را نیز فعال کنید. این گزینه معادل Strict بودن Required Checks در اسکریپت مخزن است.

۷. نام Jobهای زیر را یکی‌یکی در قسمت جست‌وجوی Status Check پیدا و انتخاب کنید. این ۱۳ مورد در Workflowهای دائماً فعال CI، پذیرش سیستم‌عامل، اسکن Secret و Dependency Review تعریف شده‌اند. نام‌ها را عیناً انتخاب کنید؛ حروف بزرگ/کوچک و فاصله مهم‌اند:

```text
test (3.11)
test (3.12)
redis-integration
postgres-integration
timescale-integration
api-integration
mqtt-bridge
ubuntu-latest / Python 3.11
ubuntu-latest / Python 3.12
windows-latest / Python 3.11
windows-latest / Python 3.12
Scan complete Git history for secrets
dependency-review
```

این فهرست دقیقاً ۱۳ Check دائماً فعال دارد. Workflowهای SBOM/Dependency Audit و Synthetic + Robustness Benchmark به‌صورت شرطی و فقط هنگام تغییر فایل‌های مرتبط اجرا می‌شوند؛ آن‌ها را در Required Checks عمومی اضافه نکنید، زیرا Pull Request مستنداتی ممکن است آن Jobها را اصلاً اجرا نکند و در انتظار Check باقی بماند. در Pull Requestهای مرتبط با آن فایل‌ها، نتیجه این دو Workflow را جداگانه بررسی کنید. اگر یک مورد از فهرست ۱۳تایی ظاهر نمی‌شود، ابتدا مطمئن شوید Workflow مربوطه حداقل یک‌بار روی Pull Request اجرا شده است. برای `dependency-review` ابتدا مرحله ۱ را کامل کنید؛ سپس صفحه Pull Request را Refresh کنید.

۸. گزینه **Require conversation resolution before merging** را فعال کنید.

۹. گزینه **Do not allow bypassing the above settings** را فعال کنید تا محدودیت‌ها برای مدیر مخزن و نقش‌هایی که امکان دورزدن Branch Protection دارند نیز اعمال شود. در رابط قدیمی‌تر ممکن است همین مفهوم با عنوان **Include administrators** نمایش داده شود.

۱۰. گزینه‌های **Allow force pushes** و **Allow deletions** را فعال نکنید؛ هر دو باید خاموش بمانند.

۱۱. سایر محدودیت‌های اختیاری مانند Restrict who can push را بدون نیاز واقعی فعال نکنید؛ ممکن است دسترسی مالک را ناخواسته محدود کنند.

۱۲. روی **Create** یا **Save changes** کلیک کنید.

۱۳. دوباره به **Settings → Branches** برگردید و بررسی کنید Rule برای `main` ثبت شده باشد. صفحه شاخه یا API باید در نهایت حفاظت فعال و هر ۱۳ Required Check را نشان دهد. از صفحه تنظیمات یک Screenshot نگه دارید و لینک آن را در Issue شماره ۱۵ ثبت کنید.

**هشدار:** اگر Dependency Review هنوز شکست می‌خورد یا Checkهای لازم در فهرست نیستند، قبل از فعال‌کردن Rule منتظر رفع همان مورد بمانید. فعال‌کردن Required Check ناموجود می‌تواند ادغام Pull Requestها را متوقف کند.

## ۳. بررسی Pull Request و ادغام تغییرات مستنداتی

۱. از تب **Pull requests**، Pull Request مربوط به راهنمای تکمیل نهایی را باز کنید.

۲. تب **Checks** را باز کنید و وضعیت این موارد را ببینید:
   - Python CI و هفت Job آن
   - Clean OS و چهار Runner آن
   - Gitleaks
   - Dependency Review
   - SBOM / Dependency Audit و Synthetic + Robustness Benchmark فقط در صورتی که فایل‌های مرتبط تغییر کرده باشند و Workflowهای شرطی اجرا شده باشند.

۳. فقط وقتی همه Checkهای لازم **Success** هستند و تغییرات فایل‌ها را بررسی کرده‌اید، از دکمه **Merge pull request** برای ادغام استفاده کنید.

۴. پس از ادغام، به صفحه اصلی مخزن برگردید و مطمئن شوید Commit جدید در `main` قرار گرفته است.

اگر Dependency Review به‌دلیل فعال نبودن Dependency Graph شکست خورده است، آن را نادیده نگیرید؛ مرحله ۱ را انجام دهید و Check را دوباره اجرا کنید.

## ۴. انتشار رسمی نسخه v1.6 از GitHub Actions

**پیش‌شرط حقوقی:** این عملیات یک انتشار عمومی ایجاد می‌کند. قبل از آن باید حق انتشار عمومی همه فایل‌های داخل آرشیوها، به‌ویژه فونت، تصویر، نمودار، متن اقتباسی و داده ثالث، بررسی و تأیید شده باشد. تا زمان تأیید حقوق انتشار، این مرحله را اجرا نکنید.

پس از تأیید حقوق انتشار:

۱. وارد مخزن شوید و تب **Actions** را باز کنید.

۲. از فهرست Workflowها، **Publish v1.6 GitHub Release** را انتخاب کنید.

۳. دکمه **Run workflow** را بزنید.

۴. در Branch گزینه `main` را انتخاب کنید.

۵. در ورودی `confirm_release` مقدار `yes` را انتخاب کنید.

۶. روی **Run workflow** کلیک کنید.

۷. اجرای Workflow را باز کنید و منتظر پایان تمام مراحل بمانید. در صورت شکست هر مرحله، Release را موفق تلقی نکنید.

این Workflow پیش از انتشار، Validator نسخه را اجرا می‌کند و Manifest، تعداد و ساختار فایل‌ها، Checksumها و آرشیوها را بررسی می‌کند؛ سپس Tag و Release رسمی `v1.6` را می‌سازد و سه بسته منتور، شرکت‌کننده و جامع را همراه گزارش‌ها و Manifest بارگذاری می‌کند.

۸. پس از موفقیت Workflow، به صفحه **Releases** مخزن بروید و بررسی کنید:
   - Tag دقیقاً `v1.6` باشد.
   - عنوان Release، `IoT Sensor Integrity Mentor Kit v1.6` باشد.
   - سه ZIP اصلی و فایل‌های QA/Manifest/Checksum در Assets باشند.
   - لینک Release باز شود و دانلود Assets در دسترس باشد.

۹. لینک Release و Screenshot صفحه Assets را در Issue شماره ۱۵ ثبت کنید.

توجه: Validator داخل Workflow فایل‌های مبدأ را قبل از Upload کنترل می‌کند. اگر سیاست تحویل سازمانی الزام به تأیید SHA-256 فایل دانلودشده پس از انتشار دارد، آن کنترل دانلود/Hash باید جداگانه با ابزار معتبر GUI یا دستگاه پذیرش انجام و مدرکش ثبت شود؛ صرف دیده‌شدن نام فایل در Release اثبات Hash دانلودشده نیست.

## ۵. کارهایی که فقط با دسترسی یا شواهد بیرونی بسته می‌شوند

این موارد با تغییر فایل یا اجرای GitHub Actions به‌تنهایی تکمیل نمی‌شوند. نتیجه واقعی را در Issue شماره ۱۵ ثبت کنید.

| مورد | اقدام لازم از مالک یا مسئول بیرونی | مدرک قابل ثبت در GitHub |
|---|---|---|
| LIC-01 | تعیین حقوق انتشار کد، فونت‌ها، تصاویر، نمودارها، اسناد و محتوای ثالث | تکمیل `LICENSE_DECISION.md` و جدول Attribution با منبع و مجوز هر دارایی |
| DATA-01 | تهیه Dataset واقعی دارای مجوز | DOI/URL، نام و نسخه، مجوز استفاده، SHA-256 و Dataset Card |
| DATA-02 | تعیین دو بازبین مستقل و دستورالعمل برچسب‌گذاری | نسخه Ground Truth، نتیجه داوری اختلاف و معیار توافق |
| RES-01 | اجرای Holdout واقعی Cross-Device/Cross-Time/Cross-Plant | Split Manifest، اسکریپت و گزارش بازتولیدپذیر |
| EDU-01/02 | اجرای دوره و آزمایش‌ها توسط مدرس/کاربر واقعی | خروجی تمرین‌ها، بازخورد و تأیید مدرس |
| EDU-03 | بازبینی مستقل Word/PowerPoint/PDF در Office و چاپ | گزارش خطا، Screenshot و نسخه تأییدشده |
| PROD-01/02 | provision سرویس KMS/Vault/HSM و IdP واقعی با MFA | گزارش آزمون Provision/Rotate/Revoke و Login/RBAC |
| PROD-03/04 | استقرار Broker/PKI/ACL و Redis/PostgreSQL واقعی با TLS/HA | گزارش آزمون گواهی، ACL، Failover و Restore |
| OPS-01/02 | راه‌اندازی SIEM/WORM، Alert Routing و Backup/DR | لاگ انتقال، Retention، Restore Drill و RPO/RTO |
| HIL-01/GPU-01 | آزمایش Gateway/Sensor و GPU روی سخت‌افزار هدف | نسخه Firmware/Driver، Latency، Throughput، RAM/VRAM، Power و Packet Loss |
| FINAL-01 | بازبینی مستقل کل تحویل | Checklist امضاشده، Release URL، شواهد و تصمیم Out-of-Scopeهای پذیرفته‌شده |

برای اطلاعات محرمانه، Password، Token، Private Key، گواهی خصوصی یا Secret را هرگز در Issue، Pull Request یا فایل‌های عمومی Git ثبت نکنید. فقط نام Secret و روش provision را مستند کنید؛ مقدار واقعی باید در Secret Manager یا محل امن محیط مقصد نگهداری شود.

## ۶. بستن Issue نهایی

Issue شماره ۱۵ را فقط وقتی ببندید که همه موارد داخل دامنه یا:
- شواهد PASS و لینک آن‌ها ثبت شده باشد؛ یا
- مالک به‌صورت صریح مورد را Out-of-Scope اعلام کرده باشد و دلیل، ریسک پذیرفته‌شده و مسئول پیگیری ثبت شده باشد.

برای هر مورد، در Issue یک Comment کوتاه شامل شناسه، نتیجه، تاریخ و لینک مدرک اضافه کنید. باز ماندن Issue برای مواردی که به داده، سخت‌افزار، مجوز یا زیرساخت واقعی نیاز دارند، بهتر از اعلام تکمیل غیرواقعی است.

## منابع رسمی رابط GitHub

- [فعال‌سازی Dependency Graph و قابلیت‌های امنیتی](https://docs.github.com/en/code-security/getting-started/quickstart-for-securing-your-repository)
- [مدیریت Branch Protection Rule](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/managing-a-branch-protection-rule)
- [اجرای دستی GitHub Actions Workflow](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)
