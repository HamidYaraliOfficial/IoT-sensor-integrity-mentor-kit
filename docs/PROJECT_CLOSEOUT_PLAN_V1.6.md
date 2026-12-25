# برنامه بستن نهایی پروژه — نسخه ۱٫۶

> **وضعیت جاری — ۲۵ دسامبر ۲۰۲۶ | SHA آخرین کد/Workflow/تست پذیرفته‌شده برای PR #19: `66ec02d5ffe30dc057a32043d4c18d31f7ad05453e19506837b0a6aee25b7f82`**
> - PR #19 باز و Mergeable است؛ هنوز هیچ Review یا Approval مستقلی ثبت نشده است. نویسندهٔ PR نمی‌تواند خودش را Approve کند و Branch Protection دور زده نشده است.
> - هر هفت Workflow مربوط به همین SHA موفق‌اند: Python CI ۷/۷ Job، Clean OS چهار از چهار Runner، Dependency Review دو از دو Job، Gitleaks، SBOM/Supply-chain سیزده از سیزده Step، اعتبارسنجی بستهٔ فارسی یازده از یازده Step و Synthetic Benchmark دوازده از دوازده Step.
> - Branch `main` در API شاخه `protected=true` گزارش می‌شود؛ جزئیات کامل Rule از اتصال فعلی قابل‌خواندن نیست. ممیزی قبلی ثبت‌شده در راهنما ۱۳ Required Check و enforcement برابر everyone را نشان می‌دهد.
> - Unit suiteهای Python 3.11 و 3.12 هرکدام ۷۲۲ تست موفق و ۱۸ تست Skip اختیاری داشته‌اند؛ Integrationهای API/OIDC، Redis، PostgreSQL، TimescaleDB و MQTT نیز موفق‌اند.
> - بستهٔ v1.6: ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX و ۲۱ PPTX؛ ۶۰ پاراگراف کد LTR. QA گزارش می‌کند هر ۵۹ PDF بدون Issue، RTL پاراگراف/Run/جدول و PPTX برابر ۱٫۰، صفر تخلف فونت/Branding و بدون عکس شخصی.
> - SBOM CycloneDX 1.6 شامل ۷۱ مؤلفه و ۷۰ بسته ثالث است؛ یک یافتهٔ Pillow تحت VEX محدود و صفر یافتهٔ تأییدنشده وجود دارد. Pillow 13.0.0 هنوز upstream-unpatched است؛ VEX فقط مسیرهای بررسی‌شده را پوشش می‌دهد و در ۵ ژانویهٔ ۲۰۲۷ منقضی می‌شود.
> - Artifact QA: `17837292559`؛ SBOM: `17837931950`؛ Synthetic benchmark: `17838480105`. Release/Tag رسمی v1.6 وجود ندارد.
> - Repo Admin باید اطمینان حاصل کند Secret `V1_6_PROMOTION_TOKEN` با Fine-grained scope محدود به همین مخزن در دسترس است؛ این Secret فقط وقتی لازم می‌شود که Artifact تولیدشده با فایل‌های انتشار موجود در `main` تفاوت داشته باشد. Environment `v1.6-public-release` نیز به Required Reviewer مستقل، Prevent self-review و منع Admin Bypass نیاز دارد.
> - رکورد حقوق `RIGHTS_APPROVAL_FA_v1.6.json` عمداً `pending` است؛ هر هشت حوزه و Hash هر سه ZIP باید با مدرک واقعی توسط صاحب حق تأیید شوند. Dependabot alerts/security updates نیز باید در Settings توسط مالک تأیید شوند.
> - Dataset واقعی دارای مجوز، Ground Truth مستقل، اجرای واقعی دوره و پذیرش Office/چاپ، IdP/MFA، KMS/Vault/HSM، Broker PKI/ACL، HA/TLS، SIEM/WORM، DR، HIL و GPU/CUDA به شواهد بیرونی نیاز دارند و با CI به‌تنهایی بسته نمی‌شوند.

**مبنای وضعیت:** ۲۳ دسامبر ۲۰۲۶  
**مرجع الزامات:** 'docs/MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md' (۱۷۱ الزام)  
**مرجع پذیرش:** 'docs/FINAL_DELIVERY_ACCEPTANCE_V1.6.md'

این برنامه جایگزین ماتریس پوشش نیست؛ کارهای باقی‌مانده را به بسته‌های قابل تحویل و مدرک پذیرش تبدیل می‌کند. «در Git موجود است»، «CI موفق است» و «در محیط واقعی پذیرفته شده» سه وضعیت متفاوت‌اند.

## شواهد آخرین اعتبارسنجی PR #19 — ۲۵ دسامبر ۲۰۲۶

آخرین SHA بررسی‌شده: `0df1fcadddee8bd88dfc2d2a6f5bad52580391bf9502f018fa97f38f8d965f97`.

- [Python CI #51742527133](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51742527133): ۷/۷ Job موفق؛ تست‌های اصلی Python 3.11 و 3.12 هرکدام ۷۱۷ passed و ۱۸ skipped. API، Redis، PostgreSQL، TimescaleDB و MQTT نیز موفق.
- [Clean OS #51742527094](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51742527094): ۴/۴ Runner موفق (Ubuntu/Windows × Python 3.11/3.12).
- [Gitleaks #51742527120](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51742527120): اسکن کامل تاریخچه موفق.
- [Dependency Review #51742527116](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51742527116): Job اجرایی و Development هر دو موفق؛ هشدار Pillow در Scope توسعه همچنان آشکار است.
- [SBOM #51742527106](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51742527106): ۷۲ مؤلفه CycloneDX، ۷۱ بسته ثالث، یک یافته خام Pillow تحت VEX محدود و صفر یافته تأییدنشده؛ License Audit یک Override دقیق pydeck، صفر missing و صفر stale دارد. Artifact #17831762631.
- [Build/Validate v1.6 #51742527100](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51742527100): موفق؛ ۵۹ PDF / ۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX و ۶۰ بلوک کد LTR. Artifact QA [17831148975](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51742527100/artifacts/17831148975) با SHA-256 `22bc84bfe370bdb6b733f7abdfc1919d5313ed5adccde84f9335bf2ac63542aa`.
- Branch Protection روی `main`: `protected=true`، ۱۳ Required Check و enforcement=`everyone`.
- همهٔ ۱۶ Check روی همین SHA سبز هستند، اما PR هنوز یک Approval مستقل از Reviewer دارای Write لازم دارد. تلاش Merge با HTTP 405 رد شد و هیچ bypass انجام نشد.

این شواهد وضعیت نرم‌افزار/بسته در CI را تأیید می‌کنند؛ به‌معنی وصله‌شدن Pillow، تأیید حقوق انتشار، پذیرش Production یا آزمایش میدانی نیستند.

**راهنمای اجرای مالک بدون ترمینال:** [راهنمای تکمیل نهایی فقط با رابط وب GitHub](GITHUB_ONLY_FINALIZATION_GUIDE_FA.md)؛ شامل Dependency Graph، Dependabot، Branch Protection، Required Checks و انتشار v1.6 از Actions.


## وضعیت جدید Gate انتشار و ممیزی حقوق — ۲۵ دسامبر ۲۰۲۶

- انتشار رسمی اکنون در `.github/workflows/publish-release-v1.6.yml` به دو ورودی صریح و Environment محافظت‌شده `v1.6-public-release` متصل است.
- `scripts/validate_release_rights.py` باید قبل از انتشار، هشت حوزه حقوقی، مدرک واقعی موجود در مخزن یا URL امن، هویت Dispatch‌کننده، نام/سمت صاحب حق، تاریخ ISO-8601 و تطبیق Hash هر سه ZIP با Checksumها و Role Manifest را تأیید کند.
- `docs/releases/v1.6/RIGHTS_APPROVAL_FA_v1.6.json` فعلاً `pending` است؛ این مدرک نباید توسط دستیار یا بدون اختیار حقوقی پر شود.
- Environment باید توسط Repo Admin ساخته/تنظیم شود: Required Reviewer مستقل، Prevent self-review و جلوگیری از Bypass مدیران. صرف تعریف Environment در YAML این تنظیمات را اعمال نمی‌کند.
- اسکریپت PowerShell قدیمی انتشار عمداً غیرفعال شده تا مسیر جایگزین از Environment عبور نکند.
- Workflowهای ساخت v1.3 تا v1.6 و Workflow آزمایش طبقه‌بندی حمله فقط Artifact تولید می‌کنند و به `main` Push نمی‌کنند. از میان ۱۸ Workflow، فقط دو مسیر مجاز به نوشتن‌اند: `promote-v1.6-artifact.yml` که فقط روی شاخهٔ `automation/v1.6-artifact-*` Push می‌کند و PR باز می‌کند، و `publish-release-v1.6.yml` که بعد از Environment و Gate حقوق، Tag/Release رسمی می‌سازد. تست‌های `tests/test_workflow_safety.py` این مرزها را کنترل می‌کنند.
- **انتقال خروجی Build به شاخهٔ اصلی:** پس از Build موفق روی `main`، Workflow `promote-v1.6-artifact.yml` Artifact کامل ۱۴روزه را با شناسه Run/SHA دقیق دریافت و دوباره Validate می‌کند؛ اگر خروجی با `main` تفاوت داشته باشد، یک شاخهٔ Automation و PR برای `main` می‌سازد. اگر بایت‌به‌بایت یکسان باشد، PR اضافی نمی‌سازد. این PR نیز ۱۳ Check و Review مستقل لازم دارد و هرگز خودکار Merge نمی‌شود؛ پس از Merge، صاحب حق باید Hash نسخهٔ نهایی را دوباره بررسی کند.
- اگر Artifact پس از Build با فایل‌های انتشار موجود در main یکسان نباشد، Promotion برای Push شاخهٔ Automation و ایجاد PR به Secret V1_6_PROMOTION_TOKEN نیاز دارد؛ در صورت برابری بایت‌به‌بایت، Workflow پیش از بررسی Secret با موفقیت No-op می‌کند. در صورت نیاز، Secret باید Fine-grained و محدود به همین Repository و فقط دارای Contents: Read and write و Pull requests: Read and write باشد. GITHUB_TOKEN فقط Actions: read و Contents: read دارد؛ هیچ Bypass یا مجوز Admin/Workflows لازم نیست.
- Artifact با نام `v1.6-visual-qa` که از Workflow اعتبارسنجی Pull Request می‌آید فقط پیش‌نمایش/QA منتخب با Retention هفت‌روزه است؛ بستهٔ کامل سه ZIP فقط از Workflow سازندهٔ `build-release-v1-6.yml` روی `main` با Artifact `v1.6-built-release-<commit-sha>` و Retention چهارده‌روزه تولید می‌شود.
- برای مجوز Third-party، ۷۲ مؤلفه SBOM فهرست شده و pydeck 0.9.4 با منبع PyPI به‌صورت Override دقیق Apache-2.0 ثبت شده؛ نبود Provenance برای Wheel و هشدار امنیتی Pillow همچنان بازند.

## قواعد وضعیت

- **PASS:** مدرک معتبر و قابل بازتولید در مخزن یا محیط پذیرش ثبت شده است.
- **PARTIAL:** پیاده‌سازی پایه یا تست بخشی موجود است؛ معیار کامل هنوز اثبات نشده است.
- **BLOCKED:** به مجوز، داده، حساب، تصمیم مالک یا زیرساخت بیرونی نیاز دارد.
- **PENDING OWNER ACTION:** ابزار آماده است، اما اجرای تغییر مدیریتی/انتشار باید توسط مالک یا مدیر مجاز انجام شود.

## بسته‌های کاری و معیار بستن

| شناسه | بسته کاری | مالک لازم | وابستگی | مدرک لازم برای بستن | وضعیت فعلی |
|---|---|---|---|---|---|
| GH-01 | Required checks برای main | Repo Admin | CI و نام Jobهای پایدار | API شاخه با `protected=true`، تمام ۱۳ Required Context و enforcement شامل Adminها | PASS — API زنده در ۲۴ دسامبر ۲۰۲۶ تمام ۱۳ Check و `enforcement=everyone` را تأیید می‌کند. |
| GH-02 | GitHub Release رسمی v1.6 | Repo Owner / Rights Holder / Independent Environment Reviewer | حقوق دارایی‌ها، رکورد تأیید به Hash بسته، Environment محافظت‌شده | Tag v1.6، صفحه Release، Assets و تأیید Hash دانلودشده؛ Workflow باید `confirm_release=yes` و `rights_approval=yes`، رکورد `RIGHTS_APPROVAL_FA_v1.6.json` با تمام ۸ حوزه تأییدشده و Environment `v1.6-public-release` را بگذراند | BLOCKED / OWNER ACTION — رکورد حقوق فعلاً `pending` است؛ مالک باید مدارک هر حوزه را ثبت و Environment را با Required reviewer، Prevent self-review و عدم Bypass پیکربندی کند. اسکریپت PowerShell قدیمی غیرفعال است. |
| GH-03 | Dependabot alerts/security updates و dependency review | Repo Admin | فعال‌سازی Dependency Graph و تنظیمات Security مخزن | `.github/dependabot.yml` با برنامه هفتگی؛ SBOM/CycloneDX و `pip-audit` در `supply-chain.yml`؛ Workflow مستقل `dependency-review.yml` با Action ثابت‌شده و آستانه Moderate روی Pull Request؛ افزودن `dependency-review` به Required Checks script؛ اجرای موفق `dependency-review` روی PR #16 در Run `51728327328` | PARTIAL / PENDING OWNER ACTION — Dependency Review روی PR واقعی PASS شده است؛ وضعیت مستقل Dependabot alerts و security updates هنوز باید توسط مالک در Settings بررسی و ثبت شود |
| GH-04 | رفع CVE-2026-137940 در Pillow ابزار ساخت | Release/Build Maintainer | انتشار رسمی نسخهٔ Pillow شامل اصلاح upstream | نسخهٔ منتشرشدهٔ اصلاح‌شده، Pinهای ابزار ساخت، Dependency Review و Build/CI موفق؛ سپس حذف/بستن VEX زمان‌دار | BLOCKED upstream — GitHub Advisory نسخه‌های `<=13.0.0` را متأثر و نسخهٔ اصلاح‌شده را فعلاً None می‌داند؛ اصلاح upstream در Pillow PR #10641 ادغام شده اما هنوز Release نشده است. PR #17 برای 13.0.0 بسته شد. VEX فعلی محدود به کد مخزن و تا ۵ ژانویهٔ ۲۰۲۷ معتبر است؛ Job توسعه یافته‌ها را به‌شکل هشدار نمایش می‌دهد. |
| GH-05 | تأیید مستقل Pull Request | Repo Owner / Reviewer با Write | الزام یک Approval در Branch Protection و اسکریپت مرجع | Review تأییدی توسط کاربر مستقلی غیر از نویسندهٔ PR | PENDING REVIEW — سیاست یک Approval عمداً فعال است و اسکریپت PR #19 نیز `required_approving_review_count = 1` را اعمال می‌کند؛ برای Merge PR #19 و PRهای بعدی، یک همکار مستقل با دسترسی Write باید هر PR را بررسی و Approve کند. |
| GH-06 | Secret توکن Promotion برای Artifact v1.6 | Repo Admin | مسیر خودکار Artifact-to-PR | Secret `V1_6_PROMOTION_TOKEN` با Fine-grained scope محدود به همین مخزن و فقط Contents RW / Pull requests RW؛ CI رویداد PR باید بعد از ساخت PR اجرا شود | PENDING OWNER ACTION — Workflow توکن پیش‌فرض را فقط read-only نگه می‌دارد و در نبود Secret Fail-closed است؛ مالک باید Secret را ایجاد و یک اجرای واقعی Promotion را با Checkهای PR تأیید کند. |
| LIC-01 | حقوق انتشار فونت، تصویر، نمودار، متن و داده ثالث | Rights Holder / Repo Owner | موجودی کامل دارایی‌ها، SBOM و مدارک صاحب حق | `ASSET_RIGHTS_REGISTER_FA.md`، `LICENSE_DECISION.md`، `RIGHTS_APPROVAL_FA_v1.6.json` با Hash دقیق و شواهد هر ۸ حوزه | BLOCKED / موجودی ۱۳ خانواده تصویر، Noto/DejaVu، ۷۲ مؤلفه SBOM و مجوزهای ثبت‌شده آماده است؛ `pydeck 0.9.4` با Apache-2.0 در PyPI cross-check و Override نسخه‌محدود تست شده، ولی Provenance Wheel موجود نیست. رکورد تأیید حقوق هنوز `pending` است؛ حقوق متن/بارم‌بندی/داده/علائم تجاری و Font embedding باید توسط صاحب حق مستند شود. |
| DATA-01 | دریافت Dataset واقعی دارای مجوز | Dataset Custodian | دسترسی ناشر/سازمان و قرارداد استفاده | فایل/نسخه، DOI یا منبع، مجوز، Hash، Dataset Card و ممیزی ساختاری | BLOCKED |
| DATA-02 | Ground Truth مستقل و قابل ممیزی | Domain Expert + Evaluator | DATA-01 و پروتکل Labeling | دستورالعمل Labeling، دو بازبین/داوری اختلاف، inter-rater agreement و نسخه برچسب | BLOCKED |
| RES-01 | Cross-Device/Cross-Time/Cross-Plant Holdout | Research Lead | DATA-01 و DATA-02 | Split manifest بدون leakage، کد بازتولید، نتایج هر دامنه و تحلیل خطا | BLOCKED |
| RES-02 | عدم قطعیت و مقایسه آماری | Research Lead | RES-01 و Seed/Runهای تکراری | Confidence interval، effect size، آزمون آماری مناسب، ablation و گزارش چند Seed | PARTIAL |
| ML-01 | بهبود Classifier/Ensemble و تحلیل خطا | ML Engineer | DATA-01 تا RES-02 | Baseline منصفانه، tuning فقط روی train/validation، Holdout قفل‌شده و Model Card | PARTIAL |
| EDU-01 | تکمیل متن تدریس و عمق ۱۹ ماژول | Lead Instructor | Curriculum و Matrix | چک‌لیست هر زیربخش، متن تدریس، منبع، شکل و تأیید مدرس مستقل | PARTIAL |
| EDU-02 | اجرای تمرین‌ها و آزمایش‌ها | Instructor + Test User | EDU-01 و Dataset/Environment | Artifact خروجی هر آزمایش، پاسخ‌نامه و ثبت اجرای مستقل | PARTIAL |
| EDU-03 | بازبینی Office/Desktop و چاپ | Independent Reviewer | بسته v1.6 | گزارش بازبینی Word/PowerPoint/PDF روی Office واقعی و چاپ نمونه | BLOCKED |
| PROD-01 | KMS/Vault/HSM و چرخه کلید | Security/Platform Owner | زیرساخت Secret Manager | provision، rotation، revoke، recovery drill و audit trail | BLOCKED |
| PROD-02 | IdP/OIDC/MFA عملیاتی | Identity Admin | Tenant/Client/Policy سازمانی | آزمون Login/PKCE/MFA، claim mapping، expiry/revocation و RBAC | BLOCKED |
| PROD-03 | MQTT PKI و Device ACL | OT/IoT Operator | CA و Broker عملیاتی | گواهی Device/Bridge، Topic ACL منفی/مثبت، rotation و revocation test | BLOCKED |
| PROD-04 | Redis/PostgreSQL HA و TLS | Platform/DBA | Redis ACL+TLS و PostgreSQL CA/Role | CA/hostname validation، failover، persistence، least privilege و restore evidence | PARTIAL |
| OPS-01 | Audit به SIEM/WORM و Alert Routing | SOC/Platform Owner | مقصد مرکزی و سیاست نگهداری | انتقال احراز‌شده، retention، tamper-evidence، rule و alert delivery test | BLOCKED |
| OPS-02 | Backup/PITR/DR و RPO/RTO | DBA/Operations | زیرساخت ذخیره‌سازی خارج میزبان | backup encrypted، off-site copy، restore drill، PITR و زمان‌های واقعی RPO/RTO | PARTIAL |
| HIL-01 | Gateway/Sensor و بار واقعی | Hardware/Field Owner | تجهیز و محیط آزمایش مجاز | لاگ HIL، مشخصات Firmware/Driver، بار، latency، packet-loss و گزارش خطا | BLOCKED |
| GPU-01 | CUDA و Edge profiling | Hardware/ML Owner | GPU واقعی و Driver/Wheel سازگار | CUDA tests و throughput/latency/RAM/VRAM/Power روی سخت‌افزار هدف | BLOCKED |
| FINAL-01 | ممیزی یکپارچه و امضای تحویل | Repo Owner + Independent Reviewer | بسته‌شدن GH/LIC/DATA/RES/EDU/PROD/HIL طبق دامنه | Checklist کامل، Manifest نهایی، Release URL، Branch Protection، شواهد و امضای پذیرش | BLOCKED |

## آخرین ممیزی GitHub پس از ادغام PR #16

**تاریخ ممیزی:** ۲۴ دسامبر ۲۰۲۶

- PR #16 شامل راهنمای استفاده از GitHub Web UI بدون Terminal ادغام شد: https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/16
- Merge commit در `main`: `3f876dea2ec8308b510f080fa16df680b56fc296a6f2457a03c4f4dafe46c7c8`.
- همه ۱۳ بررسی دائمی روی Commit نهایی PR موفق شدند: Python CI (۷ Job)، Clean OS (۴ Runner)، Gitleaks و Dependency Review.
- Branch Protection روی `main` در ممیزی زندهٔ ۲۴ دسامبر ۲۰۲۶ `protected=true`، ۱۳/۱۳ Required Context و `enforcement=everyone` دارد؛ GH-01 بسته است. یک Approval از Reviewer مستقل دارای Write برای ادغام PRها لازم است و در اسکریپت مرجع `required_approving_review_count = 1` تعریف شده است.
- در بررسی فعلی، هیچ GitHub Release در مخزن ثبت نشده است؛ GH-02 باز می‌ماند و انتشار عمومی همچنان به تأیید حقوق/Attribution نیاز دارد.
- اجرای CI روی Commit بعد از Merge باید از Actions با نتیجه نهایی بررسی شود؛ نتیجهٔ PR جایگزین اجرای Push روی `main` نیست.

## کارهایی که اکنون در مخزن آماده‌اند

1. روی SHA کد `cf6ca8979759f4a460d4669648f0037a2c69fbe5b8eab9da8758441b475c1e08`، Python CI #51418904166 با ۷/۷ Job (هر نسخه Python: ۷۰۰ passed و ۱۸ skipped)، Clean OS #51418904344 با ۴/۴ Runner، Gitleaks #51418904214 و SBOM/`pip-audit` #51418904267 موفق‌اند.
2. Dependency Review فقط برای Pull Requestهای مقصد `main` فعال است. اجرای تشخیصی قدیمی روی Push در Run `51371699445` به‌دلیل تنظیم نبودن Dependency Graph شکست خورد؛ پس از اصلاح تنظیمات، اجرای `dependency-review` روی PR #16 در Run `51728327328` موفق شد. وضعیت Dependabot alerts/security updates هنوز جداگانه از طریق تنظیمات مخزن تأیید نشده است.
3. Production API در Startup، Redis را به rediss:// دارای ACL username/password و PostgreSQL را به sslmode=verify-full محدود می‌کند.
4. اسکریپت Branch Protection در 'scripts/configure_main_branch_protection.ps1' آماده است؛ اجرای آن نیازمند مجوز Administration است.
5. اسکریپت محلی انتشار 'scripts/publish_release_v1_6.ps1' و Workflow دستی '.github/workflows/publish-release-v1.6.yml' آماده‌اند؛ هیچ‌کدام هنوز Release رسمی ایجاد نکرده‌اند.
6. بسته v1.6 در main شامل ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX و سه ZIP با Manifest/Checksum است.
7. فرمان تک‌حسگر `iot-integrity evaluate` هم Event-Level matching (`--event-level`) و هم کالیبراسیون مستقل (`--reference-csv`) را پشتیبانی می‌کند. کنترل شناسه رخداد، انتخاب حسگر Reference و ثبت SHA-256/size هر دو ورودی در Report/Manifest آزموده شده‌اند؛ گزارش صریحاً اعلام می‌کند که سلامت و عدم هم‌پوشانی Reference توسط CLI اثبات نمی‌شود؛ Python CI #51418904166 روی SHA `cf6ca8979759f4a460d4669648f0037a2c69fbe5b8eab9da8758441b475c1e08` موفق است.

## ترتیب وابستگی

~~~mermaid
flowchart TD
  A[Branch protection and required checks] --> B[Official v1.6 release]
  C[Third-party license and attribution] --> D[Public distribution approval]
  E[Licensed real datasets] --> F[Independent ground truth]
  F --> G[Cross-device/time/plant evaluation]
  G --> H[Statistical analysis and final research report]
  I[Production IdP, KMS, Broker, DB and SIEM] --> J[Deployment and failover acceptance]
  K[Real hardware and GPU] --> L[HIL and edge acceptance]
  B --> M[Final independent acceptance]
  D --> M
  H --> M
  J --> M
  L --> M
~~~

## چه چیزی نباید Done اعلام شود

- Synthetic benchmark به جای نتیجه روی Dataset واقعی مجاز؛
- OIDC verifier به جای IdP/MFA عملیاتی؛
- mTLS آزمایشگاهی Bridge به جای Broker PKI/ACL دستگاه در محیط واقعی؛
- URL با TLS به جای آزمون CA، ACL، HA و Failover؛
- اسکریپت Branch Protection به جای protected=true تأییدشده؛
- Workflow انتشار آماده به جای Release/Tag و Assets واقعاً منتشرشده؛
- وجود License GPL در مخزن به جای تأیید حقوق همه دارایی‌های ثالث.

## معیار نهایی تکمیل

پروژه زمانی «نهایی» اعلام می‌شود که تمام ردیف‌های داخل دامنه تحویل یا PASS شوند یا با تصمیم مستند مالک، دلیل، ریسک پذیرفته‌شده و مالک پیگیری به‌صورت رسمی Out-of-Scope شوند. هر موردی که به داده، سخت‌افزار، مجوز یا زیرساخت خارج از مخزن نیاز دارد، بدون مدرک آن محیط قابل بستن نیست.

## شواهد اجرای نهایی کد و بسته

در SHA کد `cf6ca8979759f4a460d4669648f0037a2c69fbe5b8eab9da8758441b475c1e08`، Python CI #51418904166 برابر ۷/۷ Job موفق است؛ Unit Tests در Python 3.11 و 3.12 هرکدام ۷۰۰ passed و ۱۸ skipped دارند. Clean OS #51418904344 برابر ۴/۴ Runner، Gitleaks #51418904214، SBOM/`pip-audit` #51418904267 و Synthetic Detector Benchmark #51418904283 نیز موفق‌اند. Benchmark Validatorها را کامل گذراند و Artifact #17699891280 آپلود شد. قابلیت `--reference-csv` و Event-Level نیز در همین CI پذیرفته شدند. این شواهد کارهای داخل مخزن را می‌بندند؛ Branch Protection واقعی، انتشار GitHub Release، فعال‌سازی Dependency Graph، مجوزهای ثالث و پذیرش میدانی/Production همچنان نیازمند مالک و محیط واقعی‌اند.



## بازتأیید Pandas 3.1.2 / NumPy 2 — ۲۵ دسامبر ۲۰۲۶

- Constraintهای Runtime: `pandas>=3.1,<4` و `numpy>=2.0.2,<3`.
- Python 3.11: pandas 3.1.2/NumPy 2.4.6؛ Python 3.12: pandas 3.1.2/NumPy 2.5.5.
- Python CI: ۷/۷ Job؛ هر Unit Suite برابر ۷۲۲ passed و ۱۸ skipped.
- Clean OS: ۴/۴ Runner؛ API/OIDC، Redis، PostgreSQL، TimescaleDB و MQTT موفق.
- SBOM: ۷۱ مؤلفه، ۷۰ بسته ثالث، یک VEX و صفر یافته تأییدنشده.
- Validate بسته: ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX و ۶۰ پاراگراف کد LTR.
- Synthetic Benchmark: ۱۲/۱۲ Step؛ ۱٬۲۶۰ اجرای Robustness، ۴۲ تجمیع Scenario/Detector و ۱۰ Seed.
- Regressionهای Pandas 3 در Robustness، Dashboard null handling و Explainability null preservation اصلاح و آزموده شدند.

شواهد: [Python CI](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465706)، [Clean OS](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465672)، [SBOM](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465731)، [Validate v1.6](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465717)، [Benchmark](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465648).


---

## پذیرش نهایی روی HEAD جاری — ۲۵ دسامبر ۲۰۲۶

**SHA:** `311e374a5afccc4c83938808b0a100e3622084a2fcb39df175c8d387cac6afc8`.

| کنترل | Run | نتیجه |
|---|---:|---|
| Python CI | [#51757943310](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943310) | ۷/۷ Job؛ Python 3.11 و 3.12 هرکدام ۷۲۲ passed و ۱۸ skipped؛ API/OIDC، Redis، PostgreSQL، TimescaleDB و MQTT موفق |
| Clean OS acceptance | [#51757943242](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943242) | ۴/۴ Runner؛ Ubuntu/Windows × Python 3.11/3.12 |
| Dependency Review | [#51757943470](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943470) | ۲/۲ Job؛ Runtime و Development موفق |
| Gitleaks | [#51757943236](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943236) | ۶/۶ Step؛ اسکن تاریخچه موفق |
| SBOM/Supply-chain | [#51757943249](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943249) | ۱۳/۱۳ Step؛ ۷۱ مؤلفه، ۷۰ بسته ثالث، یک VEX و صفر یافته تأییدنشده |
| Validate Persian v1.6 | [#51757943244](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943244) | ۱۱/۱۱ Step؛ ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX و ۶۰ بلوک کد LTR |
| Synthetic detector benchmark | [#51757943241](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943241) | ۱۲/۱۲ Step؛ ۱۰ Seed، ۳۰ مجموعه سناریو، ۱٬۲۶۰ اجرای Robustness و ۴۲ تجمیع |

### Artifactهای همین SHA
- QA: [#17837292559](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943244/artifacts/17837292559)؛ ۴۲ فایل، ۳۷ Preview Sheet؛ تا ۱ ژانویهٔ ۲۰۲۷.
- SBOM: [#17837931950](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943249/artifacts/17837931950)؛ تا ۲۴ ژانویهٔ ۲۰۲۷.
- Synthetic benchmark: [#17838480105](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51757943241/artifacts/17838480105)؛ تا ۲۵ مارس ۲۰۲۷.

### مانع‌های نهایی
PR #19 هنوز Approval مستقل از Collaborator دارای Write ندارد. Secret Promotion، Environment محافظت‌شده، تأیید حقوق هشت حوزه و فعال‌بودن Dependabot alerts/security updates به مالک/Admin نیاز دارند. GitHub Release/Tag رسمی v1.6 ساخته نشده است. داده واقعی، Ground Truth، Office/چاپ، Production، HIL/GPU و پذیرش میدانی نیز شواهد مستقل بیرونی می‌خواهند. هیچ‌یک به‌صورت صوری Done علامت‌گذاری نمی‌شوند.

 
---

## بازتأیید نهایی Workflow انتقال ו CI — ۲۵ دسامبر ۲۰۲۶

**SHA آزموده‌شده:** 66ec02d5ffe30dc057a32043d4c18d31f7ad05453e19506837b0a6aee25b7f82.

| کنترل | Run | نتیجه |
|---|---:|---|
| Python CI | [#51759814737](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814737) | PASS؛ ۷/۷ Job؛ Python 3.11 و 3.12 هرکدام ۷۲۲ passed و ۱۸ skipped؛ API/OIDC، Redis، PostgreSQL، TimescaleDB و MQTT موفق |
| Clean OS acceptance | [#51759814658](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814658) | PASS؛ ۴/۴ Runner؛ Ubuntu/Windows × Python 3.11/3.12 |
| Dependency Review | [#51759814776](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814776) | PASS؛ هر دو Job Runtime و Development |
| Gitleaks | [#51759814683](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814683) | PASS؛ ۶/۶ Step، اسکن تاریخچه |
| SBOM / Supply-chain | [#51759814685](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814685) | PASS؛ ۱۳/۱۳ Step؛ ۷۱ مؤلفه، ۷۰ بسته ثالث، یک VEX و صفر یافته تأییدنشده |
| Validate Persian v1.6 | [#51759814732](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814732) | PASS؛ ۱۱/۱۱ Step؛ ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX و ۶۰ پاراگراف کد LTR |
| Synthetic detector benchmark | [#51759814697](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814697) | PASS؛ ۱۲/۱۲ Step؛ ۱۰ Seed، ۳۰ مجموعه سناریو، ۱٬۲۶۰ اجرای Robustness و ۴۲ تجمیع |

### Artifactهای همین SHA
- QA: [#17839045354](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814732/artifacts/17839045354)؛ ۴۲ فایل، ۳۷ Preview Sheet؛ تا ۱ ژانویهٔ ۲۰۲۷.
- SBOM: [#17838637408](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/IoT-sensor-integrity-mentor-kit/actions/runs/51759814685/artifacts/17838637408)؛ تا ۲۴ ژانویهٔ ۲۰۲۷.
- Synthetic benchmark: [#17837564008](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/IoT-sensor-integrity-mentor-kit/actions/runs/51759814697/artifacts/17837564008)؛ تا ۲۵ مارس ۲۰۲۷.

### اصلاح منطق Promotion
Workflow ابتدا Artifact را Validate و با فایل‌های انتشار موجود در main مقایسه می‌کند. در حالت بدون تفاوت، پیش از بررسی Token با پیام موفق No-op خارج می‌شود؛ در صورت تفاوت، مسیر فایل‌ها را محدود می‌کند و سپس Token را مطالبه می‌کند. Regression Test همین ترتیب را کنترل می‌کند.

### وضعیت خارج از CI
PR #19 هنوز Approval مستقل از Collaborator دارای Write ندارد. رکورد حقوق انتشار pending است و هر هشت حوزه باید توسط صاحب حق با مدرک واقعی تأیید شوند. Environment محافظت‌شده و وضعیت Dependabot alerts/security updates نیز نیازمند بررسی مالک/Admin است. GitHub Release/Tag رسمی v1.6 وجود ندارد. Pillow 13.0.0 همچنان upstream-unpatched است و VEX در ۵ ژانویهٔ ۲۰۲۷ منقضی می‌شود. Dataset واقعی، Ground Truth، Office/چاپ، Production، HIL/GPU و پذیرش میدانی به شواهد بیرونی نیاز دارند.
