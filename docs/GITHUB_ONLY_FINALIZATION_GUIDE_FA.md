# راهنمای تکمیل نهایی فقط با رابط وب GitHub

**مخزن:** [HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit)  
**تاریخ ممیزی:** ۲۴ دسامبر ۲۰۲۶  
**نیاز به Terminal / Git / GitHub CLI:** ندارد؛ تمام مراحل این راهنما از مرورگر و رابط GitHub انجام می‌شوند.

این راهنما برای مالک مخزن نوشته شده تا کارهای باقی‌مانده را بدون اجرای فرمان در رایانه انجام دهد. تغییرات کد، مستندات و تست‌ها را می‌توان از داخل مخزن و GitHub Actions مدیریت کرد؛ اما تنظیمات امنیتی Repository به دسترسی Admin و انتشار رسمی به دسترسی Write نیاز دارد.

## ۰. وضعیت فعلی که باید مبنا قرار گیرد

- آخرین Commit شاخه `main` پس از ادغام PR #18: `b0f8238292506c4ac5ec42af1d46702c8c0fc25c7ca08eec4130a5374e22be23`.
- PR #16 و PR #18 ادغام شده‌اند؛ PR #19 برای Scope وابستگی‌های ساخت اسناد، Dependabot، VEX و ثبت حقوق دارایی‌ها در حال بررسی است.
- Python CI روی main بعد از PR #16 با ۷/۷ Job موفق بوده است؛ Clean OS با ۴/۴ Runner و Gitleaks نیز موفق بوده‌اند.
- Branch Protection روی `main` در ممیزی زندهٔ ۲۴ دسامبر ۲۰۲۶ تأیید شده است: `protected=true`، ۱۳/۱۳ Required Check و `enforcement=everyone`. قانون همچنین یک Approval از Reviewer دارای Write می‌خواهد و اسکریپت مرجع PR #19 نیز `required_approving_review_count = 1` را اعمال می‌کند؛ برای Merge، نویسنده به بازبین مستقل نیاز دارد.
- Dependency Review روی PRهای اخیر موفق است. برای Pillow 13.0.0 در Scope توسعه هشدار Moderate ثبت می‌شود؛ این نسخه وصله‌شده نیست.
- وضعیت مستقل Dependabot alerts و Dependabot security updates هنوز توسط مالک در Settings باید تأیید شود.
- GitHub Release و Tag رسمی `v1.6` هنوز وجود ندارد. انتشار عمومی تا زمان تأیید حقوق/Attribution متوقف می‌ماند.
- فعالیت‌های Production، داده واقعی/Ground Truth، پذیرش آموزشی، HIL و GPU نیازمند مدرک بیرونی‌اند.

شواهد و پیگیری:
- [Issue نهایی‌سازی شماره ۱۵](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/issues/15)
- [PR #16 ادغام‌شده](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/16)
- [PR #18 ادغام‌شده](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/18)
- [PR #19 در حال اعتبارسنجی](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/19)
- [تنظیمات Branch Protection](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/settings/branches)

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

۲. قانون Classic موجودی را که الگوی آن `main` است پیدا کنید و روی **Edit** بزنید. چون برای `main` از قبل Rule ثبت شده، **Rule دوم نسازید**. فقط اگر هیچ Rule برای `main` وجود نداشت، از **Add classic branch protection rule** استفاده کنید.

۳. مطمئن شوید **Branch name pattern** دقیقاً `main` است:

```text
main
```

۴. گزینه **Require a pull request before merging** را فعال کنید و حداقل **۱ Approving review** از کاربری با دسترسی **Write** لازم بدانید. GitHub در تلاش Merge PR #19 همین الزام را اعمال کرد. نویسندهٔ PR نمی‌تواند PR خودش را Approve کند؛ بنابراین یک همکار مستقل با Write access باید بازبینی و تأیید کند. اسکریپت `scripts/configure_main_branch_protection.ps1` نیز اکنون `required_approving_review_count = 1` را تنظیم می‌کند و بازبینی‌های قدیمی را پس از Push جدید باطل می‌سازد.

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

### گام صفر: ساخت، دریافت و انتقال کنترل‌شدهٔ بسته v1.6

**تفاوت مهم Build Artifact و فایل قابل انتشار:** سه Workflow را با هم اشتباه نگیرید:

- **Build and validate Persian IoT Sensor Integrity package v1.6** بستهٔ کامل سه ZIP را از Source می‌سازد، Validator را اجرا و Artifact با نام `v1.6-built-release-<commit-sha>` را برای ۱۴ روز بارگذاری می‌کند. هیچ فایل را مستقیماً به `main` Push نمی‌کند.
- **Validate Persian IoT Sensor Integrity release v1.6** روی Pull Request فقط Artifact با نام `v1.6-visual-qa` را می‌سازد؛ این Artifact پیش‌نمایش‌ها و فایل‌های منتخب QA را دارد، هفت روز نگهداری می‌شود و شامل سه ZIP کامل انتشار نیست.
- **Open reviewed PR for validated v1.6 build** فقط پس از موفقیت Build روی شاخهٔ `main` در همان مخزن اجرا می‌شود. Artifact همان Run/SHA را دانلود و با `scripts/validate_v1_6_release.py` دوباره اعتبارسنجی می‌کند؛ سپس در صورت تفاوت با فایل‌های موجود، شاخهٔ `automation/v1.6-artifact-<run-id>` می‌سازد و PR به `main` باز می‌کند. اگر همهٔ فایل‌ها بایت‌به‌بایت یکسان باشند، PR اضافی نمی‌سازد. این Workflow هرگز `main` را مستقیم تغییر نمی‌دهد و خودکار Merge نمی‌کند.

### مراحل ساخت و انتقال کنترل‌شده

۱. ابتدا PR #19 را فقط پس از Review مستقل و موفقیت تمام Required Checkها Merge کنید. این PR Workflowهای Artifact-only و مسیر Promotion را به `main` می‌آورد.

۲. بعد از Merge، Workflow **Build and validate Persian IoT Sensor Integrity package v1.6** روی `main` اجرا می‌شود. از تب **Actions** اجرای موفق را باز کنید و مطمئن شوید Artifact کامل `v1.6-built-release-<commit-sha>` بارگذاری شده است.

۳. Workflow **Open reviewed PR for validated v1.6 build** پس از Build موفق همان مخزن به‌صورت خودکار اجرا می‌شود. این Workflow فقط Run موفقی را می‌پذیرد که `head_branch=main` و Repository مبدأ همان مخزن جاری باشد؛ Artifact را با Run ID و SHA دقیق دانلود و با Validator رسمی کنترل می‌کند.

۴. اگر بسته با نسخهٔ موجود در `main/docs/releases/v1.6/files/` تفاوت داشته باشد، یک PR با شاخه‌ای شبیه `automation/v1.6-artifact-<run-id>` ساخته می‌شود. اگر فایل‌ها بایت‌به‌بایت یکسان باشند، PR اضافه ساخته نمی‌شود. هیچ Workflowی مستقیماً به `main` Push نمی‌کند و این PR نیز خودکار Merge نمی‌شود.

۵. **بررسی CI و بازبینی مستقل:** PR با Secret محدود `V1_6_PROMOTION_TOKEN` ساخته می‌شود، نه با `GITHUB_TOKEN`؛ بنابراین رویداد استاندارد `pull_request` باید Checkها را اجرا کند. منتظر بمانید تمام ۱۳ Required Check همان PR موفق شوند. سپس یک Reviewer مستقل، غیر از حساب سازندهٔ PR و دارای دسترسی Write، باید آن را Approve کند و فقط پس از آن **Merge pull request** را بزنید. اگر Checkها شروع نشدند یا شکست خوردند، هیچ شرطی را Bypass نکنید؛ ابتدا تنظیم Secret و گزارش Actions را بررسی کنید.

۶. پس از Merge، در تب **Code** روی `main` وجود سه ZIP، Manifest، QA و Checksumها را کنترل کنید.

۷. رکورد تأیید حقوق را فقط پس از تثبیت فایل‌های ادغام‌شده تکمیل کنید. صاحب حق باید Hash نهایی هر سه ZIP و هر هشت حوزه را روی همین نسخه بررسی کند. هر تغییر بعدی در ZIPها یا Manifest، تأیید قبلی را نامعتبر می‌کند و مستلزم بررسی و ثبت Hash جدید است.

**نکتهٔ عملی:** Artifact کامل ۱۴ روز نگهداری می‌شود. Artifact `v1.6-visual-qa` جایگزین آن نیست و نباید به‌عنوان بستهٔ کامل انتشار استفاده شود. Promotion Workflow مسئول دریافت و بازکردن PR برای فایل‌های کامل است؛ هیچ نیازی به Terminal یا Push دستی از رایانه نیست.

### مجوز ساخت PR توسط GitHub Actions

برای ساخت PR انتقال Artifact، Repo Admin باید یک Fine-grained Personal Access Token بسازد و آن را فقط به‌صورت Repository Secret ذخیره کند. این توکن به نام حساب سازنده متصل است؛ بنابراین سازندهٔ توکن باید روی مخزن دسترسی Write داشته باشد.

#### ساخت Fine-grained Token
۱. از تصویر پروفایل GitHub وارد **Settings → Developer settings → Personal access tokens → Fine-grained tokens** شوید و **Generate new token** را بزنید.

۲. نامی مانند `v1.6-artifact-promotion`، توضیحی روشن و Expiration مطابق سیاست سازمان انتخاب کنید. از Token بدون انقضا استفاده نکنید مگر سیاست امنیتی سازمان صریحاً آن را مجاز بداند.

۳. در **Resource owner** حساب مالک مخزن، یعنی `HamidYaraliOfficial`، و در **Repository access** گزینهٔ **Only select repositories** را انتخاب کنید؛ سپس فقط `IoT-sensor-integrity-mentor-kit` را علامت بزنید.

۴. در بخش **Repository permissions** فقط این دو مجوز را تنظیم کنید:
   - **Contents — Read and write**
   - **Pull requests — Read and write**

   سایر Repository permissions و تمام Organization/Account permissions را روی **No access** نگه دارید. برای این مسیر هیچ مجوز Admin، Actions write، Workflows، Secrets یا Bypass لازم نیست. اگر GitHub یا سیاست سازمان تأیید توکن را لازم بداند، ابتدا باید آن تأیید انجام شود.

۵. **Generate token** را بزنید و مقدار را فقط همان لحظه در محل امن کپی کنید؛ GitHub مقدار کامل را دوباره نمایش نمی‌دهد. Token را در متن، Issue، PR، فایل، Terminal history یا Chat قرار ندهید.

#### ذخیره Token در Repository Secret
۱. به مخزن برگردید و وارد **Settings → Secrets and variables → Actions → Secrets** شوید.

۲. **New repository secret** را انتخاب کنید؛ نام را دقیقاً `V1_6_PROMOTION_TOKEN` و مقدار را همان Fine-grained Token قرار دهید و **Add secret** را بزنید.

۳. وجود نام Secret را در فهرست بررسی کنید؛ GitHub مقدار آن را نمایش نمی‌دهد. اگر این نام اشتباه باشد یا Token منقضی/لغو شود، Promotion workflow فقط زمانی که Artifact واقعاً با فایل‌های موجود در main تفاوت داشته باشد، پیش از Push/ساخت PR با خطای روشن متوقف می‌شود.

Workflow ابتدا Artifact دقیق را دانلود و Validate می‌کند، سپس فقط فایل‌های docs/releases/v1.6/files/ را Stage و با محتوای main مقایسه می‌کند. اگر خروجی بایت‌به‌بایت یکسان باشد، با پیام No-op موفق خارج می‌شود و نه Secret، نه Push و نه PR لازم نیست. فقط در صورت وجود تفاوت، V1_6_PROMOTION_TOKEN برای Push شاخهٔ automation/v1.6-artifact-* و ایجاد PR لازم است تا رویدادهای عادی CI روی PR اجرا شوند. GITHUB_TOKEN خود Workflow فقط Actions: read و Contents: read دارد و برای دانلود Artifact و Checkout به‌کار می‌رود. نیازی به دادن contents: write به GITHUB_TOKEN یا فعال‌کردن Allow GitHub Actions to create and approve pull requests برای این مسیر نیست.

مستندات رسمی GitHub:
- [ساخت Fine-grained Personal Access Token](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)
- [ساخت Repository Secret برای Actions](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets#creating-secrets-for-a-repository)

مستند رسمی: https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository

## ۴. انتشار رسمی نسخه v1.6 از GitHub Actions

**پیش‌شرط حقوقی:** این عملیات یک انتشار عمومی ایجاد می‌کند. پیش از اجرا باید صاحب حق/مسئول حقوقی همه حوزه‌های ثبت‌شده در `docs/releases/v1.6/RIGHTS_APPROVAL_FA_v1.6.json` را بررسی کرده و فقط در صورت تأیید واقعی، همان فایل را از `pending` به `approved` تغییر دهد. برای هر حوزه، مدرک، نام/سمت، حساب GitHub، زمان دارای Timezone و بیانیه تأیید لازم است. Hash بسته باید دقیقاً با `ZIP_SHA256.txt`، `ROLE_PACKAGE_SHA256.txt`، Role Manifest و ZIP واقعی یکسان باشد. این فایل یک Template است و اکنون عمداً `pending` باقی مانده است؛ هیچ تأییدی از طرف دستیار ثبت نشده است.

### پیکربندی Environment محافظت‌شده

۱. از Repository → **Settings → Environments** وارد شوید و Environment با نام دقیق `v1.6-public-release` بسازید.

۲. بخش **Deployment branches and tags** را روی شاخه محافظت‌شده `main` محدود کنید.

۳. در **Required reviewers** دست‌کم یک بازبین مستقل انتخاب کنید (GitHub تا شش نفر/تیم را می‌پذیرد و تأیید یکی از آن‌ها کافی است). بازبین باید حداقل دسترسی Read به مخزن داشته باشد؛ بهتر است شخصی غیر از Dispatch‌کننده و مستقل از صاحب حق باشد.

۴. گزینه **Prevent self-review** را روشن کنید تا کاربری که Workflow را اجرا کرده نتواند همان Deployment را خودش تأیید کند.

۵. گزینه **Allow administrators to bypass configured protection rules** را از حالت انتخاب خارج کنید (Deselect) تا مدیران نیز نتوانند تأیید Environment را دور بزنند؛ سپس **Save protection rules** را بزنید. بعد از ساخت Environment، Required reviewers، Prevent self-review و غیرفعال‌بودن Bypass باید واقعاً در صفحه Settings دیده شوند؛ صرف وجود نام Environment در YAML به‌معنی فعال بودن این حفاظت‌ها نیست. [مستند رسمی GitHub درباره Required reviewers و Prevent self-review](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments).

### ثبت تأیید حقوقی در GitHub UI

۱. فایل `docs/releases/v1.6/RIGHTS_APPROVAL_FA_v1.6.json` را در تب Code باز کنید و Edit بزنید.

۲. فقط پس از تکمیل بررسی واقعی، `status` را به `approved` تغییر دهید؛ نام و سمت صاحب حق، `github_username`، زمان ISO-8601 دارای Offset، بیانیه صریح و تمام هشت بخش `review_scope` را تکمیل کنید.

۳. برای هر یک از هشت حوزه، `confirmed=true` و حداقل یک مسیر سند/URL مدرک وارد کنید. هیچ موردی را بر اساس حدس یا صرف وجود GPL در ریشه تأیید نکنید.

۴. در `package.sha256` فقط Hash دقیق آرشیو فعلی را نگه دارید. اگر ZIP یا فایل‌های آن تغییر کنند، Workflow عمداً رد می‌شود تا تأیید حقوق برای نسخهٔ جدید گرفته شود.

۵. Commit را با پیام روشن مانند `legal: record v1.6 rights-holder approval` ثبت کنید. اگر صاحب حق این موارد را تأیید نکرده است، فایل باید `pending` بماند و انتشار انجام نشود.

### اجرای Workflow انتشار

۱. وارد تب **Actions** شوید و **Publish v1.6 GitHub Release** را انتخاب کنید.

۲. دکمه **Run workflow** را بزنید و Branch را `main` انتخاب کنید.

۳. هر دو ورودی `confirm_release` و `rights_approval` را فقط پس از تکمیل مراحل فوق روی `yes` قرار دهید.

۴. حسابی که Workflow را Dispatch می‌کند باید همان `approved_by.github_username` ثبت‌شده در فایل تأیید باشد.

۵. Job باید ابتدا در Environment محافظت‌شده منتظر تأیید بازبین مستقل بماند. تا وقتی بازبین Deploy را Approve نکرده، Job اجرا نمی‌شود.

۶. پس از تأیید Environment، Workflow Validator بسته و اسکریپت `validate_release_rights.py` را اجرا می‌کند. اگر هر مدرک، تأیید، Hash یا هویت تطبیق نداشته باشد، Release ساخته نمی‌شود.

۷. اجرای Workflow را باز کنید و منتظر پایان تمام مراحل بمانید. در صورت شکست هر مرحله، Release را موفق تلقی نکنید.

این Workflow فقط پس از تأیید Environment، تأیید دو مرحله‌ای ورودی، رکورد حقوقی کامل و تطبیق SHA-256، Tag و Release رسمی `v1.6` را می‌سازد.

۸. پس از موفقیت Workflow، به صفحه **Releases** مخزن بروید و بررسی کنید:
   - Tag دقیقاً `v1.6` باشد.
   - عنوان Release، `IoT Sensor Integrity Mentor Kit v1.6` باشد.
   - سه ZIP اصلی و فایل‌های QA/Manifest/Checksum در Assets باشند.
   - لینک Release باز شود و دانلود Assets در دسترس باشد.

۹. لینک Release و Screenshot صفحه Assets را در Issue شماره ۱۵ ثبت کنید.

توجه: Validator داخل Workflow فایل‌های مبدأ و رکورد تأیید حقوق را قبل از Upload کنترل می‌کند؛ اسکریپت PowerShell قدیمی عمداً غیرفعال شده تا این Environment محافظت‌شده دور زده نشود. اگر سیاست تحویل سازمانی الزام به تأیید SHA-256 فایل دانلودشده پس از انتشار دارد، آن کنترل دانلود/Hash باید جداگانه با ابزار معتبر GUI یا دستگاه پذیرش انجام و مدرکش ثبت شود؛ صرف دیده‌شدن نام فایل در Release اثبات Hash دانلودشده نیست.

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
