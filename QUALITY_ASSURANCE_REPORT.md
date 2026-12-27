# گزارش تضمین کیفیت و وضعیت شواهد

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

**Repository:** HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit  
**شاخه:** main  
**آخرین پذیرش کد ثبت‌شده:** ۲۲ دسامبر ۲۰۲۶ — SHA آزموده‌شده `8b4e748f004f6306e81e4b77124bf6c2e76b67f4cfa7fa1b40df9cf8cd2532ce`؛ HEAD مستندات پس از آن جداگانه ثبت می‌شود.

این گزارش وضعیت کد، آزمون‌ها و بسته انتشار را از هم جدا می‌کند. PASS فقط برای کنترل‌هایی ثبت شده که GitHub Actions یا Artifact قابل بازبینی آن را تأیید کرده‌اند. این گزارش پذیرش میدانی/HIL یا تأیید Production را ادعا نمی‌کند.

## ۱. آخرین آزمون‌های خودکار

جدول زیر جدیدترین پذیرش کامل کد را از شواهد تاریخی تفکیک می‌کند. تست Python/OS و SBOM روی SHA کد `8b4e748f` اجرا شده‌اند؛ Commitهای بعدی `main` در این مرحله صرفاً مستندات QA/Acceptance/Progress را به‌روز کرده‌اند.

| اجرا | Commit | کنترل | نتیجه |
|---|---|---|---|
| [Python CI #51106888606](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51106888606) | 8b4e748f | ۷ Job؛ Python 3.11 و 3.12 هرکدام ۴۸۲ passed و ۱۸ skipped؛ API/OIDC، PostgreSQL، TimescaleDB، MQTT، Redis و Ruff | **۷ از ۷ موفق؛ API ۶۲، PostgreSQL ۲۶، TimescaleDB ۱۵، MQTT ۲۳، Redis ۱۲** |
| [Clean OS #51106888575](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51106888575) | 8b4e748f | Windows/Ubuntu × Python 3.11/3.12، نصب تمیز، CLI، تست‌های پذیرش و Ruff | **۴ از ۴ Runner موفق** |
| [Gitleaks #51106888532](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51106888532) | 8b4e748f | اسکن تاریخچه کامل Git | **موفق** |
| [Supply-chain #51106888483](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51106888483) | 8b4e748f | CycloneDX 1.6 و pip-audit | **موفق؛ ۷۲ مؤلفه، یک یافته خام Pillow 13.0.0، یک VEX محدود و صفر یافته تأییدنشده** |

| [Python CI #51008674128](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51008674128) | 6e7c4dc | ۷ Job؛ ۳۵۳ passed و ۱۷ skipped در هر Python 3.11/3.12؛ API/DB/Redis/MQTT و Ruff | **۷ از ۷ موفق؛ API ۵۶، PostgreSQL ۲۲، TimescaleDB ۱۵، MQTT ۲۳، Redis ۳** |
| [Clean OS #51008674178](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51008674178) | 6e7c4dc | Windows/Ubuntu × Python 3.11/3.12 | **۴ از ۴ موفق** |
| [Gitleaks #51008674118](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51008674118) | 6e7c4dc | اسکن تاریخچه Git | **موفق؛ بدون یافته** |
| [Python CI #50917473961](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50917473961) | a04313fc | ۷ Job؛ ۳۳۰ passed و ۱۷ skipped در هر یک از Python 3.11/3.12؛ Cross-Domain CLI/test؛ API/DB/Redis/MQTT و Ruff | **۷ از ۷ موفق؛ PostgreSQL ۲۲ تست موفق** |
| [Clean OS #50917473932](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50917473932) | a04313fc | Windows/Ubuntu × Python 3.11/3.12 | **۴ از ۴ موفق** |
| [Gitleaks #50917473933](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50917473933) | a04313fc | اسکن تاریخچه Git | **موفق؛ بدون یافته** |
| [Benchmark #50902561473](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50902561473) | fb610c85 | ۱۰ Seed؛ ۱۸۰ اجرای پایه؛ ۱۲۶۰ Robustness؛ ۱۸/۴۲ تجمیع؛ ۶۰ Pairwise | **موفق؛ همه Validatorها و Artifact upload موفق** |
| [Python CI #50913089133](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50913089133) | aaffe337 | ۷ Job؛ ۳۲۱ passed و ۱۷ skipped در هر یک از Python 3.11/3.12؛ API/DB/Redis/MQTT و Ruff | **۷ از ۷ موفق؛ PostgreSQL ۲۲ تست موفق** |
| [Clean OS #50913089210](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50913089210) | aaffe337 | Windows/Ubuntu × Python 3.11/3.12 | **۴ از ۴ موفق** |
| [Gitleaks #50913089344](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50913089344) | aaffe337 | اسکن تاریخچه Git | **موفق؛ بدون یافته** |
| [Benchmark #50902561473](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50902561473) | fb610c85 | ۱۰ Seed؛ ۱۸۰ اجرای پایه؛ ۱۲۶۰ Robustness؛ ۱۸/۴۲ تجمیع؛ ۶۰ Pairwise | **موفق؛ همه Validatorها و Artifact upload موفق** |
| [Python CI #50911040835](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50911040835) | 24885e8d | ۷ Job؛ ۳۲۰ passed و ۱۷ skipped در هر یک از Python 3.11/3.12؛ API/DB/Redis/MQTT و Ruff | **۷ از ۷ موفق؛ PostgreSQL ۲۱ تست موفق** |
| [Clean OS #50911040750](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50911040750) | 24885e8d | Windows/Ubuntu × Python 3.11/3.12 | **۴ از ۴ موفق** |
| [Gitleaks #50911040891](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50911040891) | 24885e8d | اسکن تاریخچه Git | **موفق؛ بدون یافته** |
| [Benchmark #50902561473](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50902561473) | fb610c85 | ۱۰ Seed؛ ۱۸۰ اجرای پایه؛ ۱۲۶۰ Robustness؛ ۱۸/۴۲ تجمیع؛ ۶۰ Pairwise | **موفق؛ همه Validatorها و Artifact upload موفق** |
| [Python CI #50904973134](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50904973134) | c376f492 | ۷ Job؛ ۳۱۲ passed و ۱۷ skipped در هر یک از Python 3.11/3.12؛ Ruff موفق | **۷ از ۷ موفق** |
| [Clean OS #50904973099](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50904973099) | c376f492 | Windows/Ubuntu × Python 3.11/3.12 | **۴ از ۴ موفق** |
| [Gitleaks #50904973078](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50904973078) | c376f492 | ۶۶۶ Commit؛ حدود ۱۰٫۸۵ MB تاریخچه | **موفق؛ بدون Secret یافته‌شده** |
| [Benchmark #50902561473](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50902561473) | fb610c85 | ۱۰ Seed؛ ۱۸۰ اجرای پایه؛ ۱۲۶۰ Robustness؛ ۱۸/۴۲ تجمیع؛ ۶۰ Pairwise | **موفق؛ همه Validatorها و Artifact upload موفق** |
| [Deep Learning CPU #50901498554](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50901498554) | 66158e2f | PyTorch 2.16.0، انتخاب auto و CPU training/inference | **۹ passed؛ یک CUDA test به‌دلیل نبود GPU Skip شد** |
| [SBOM + pip-audit #50901498611](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50901498611) | 66158e2f | CycloneDX و ممیزی Dependency | **موفق؛ zero known CVEs در Snapshot** |
| [Python CI #50901498685](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50901498685) | 66158e2f | ۷ Job؛ ۲۹۸ تست موفق در هر Python؛ API، PostgreSQL، Timescale، MQTT و Redis | **۷ از ۷ موفق؛ Ruff سبز** |
| [Clean OS #50901498792](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50901498792) | 66158e2f | Windows/Ubuntu × Python 3.11/3.12 | **۴ از ۴ موفق** |
| [Deep Learning CPU #50901498554](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50901498554) | 66158e2f | PyTorch CPU training/inference، انتخاب auto، CUDA-unavailable guard | **۹ passed؛ یک CUDA test به‌دلیل نبود GPU Skip شد** |
| [SBOM + pip-audit #50901498611](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50901498611) | 66158e2f | CycloneDX و ممیزی Dependency | **موفق؛ zero known CVEs در Snapshot** |
| [Gitleaks #50901498591](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50901498591) | 66158e2f | اسکن تاریخچه Git | **موفق؛ بدون Secret یافته‌شده** |
| [Benchmark #50900435715](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50900435715) | 9050bbd3 | ۱۰ Seed، ۱۸۰ اجرای پایه و ۱۲۶۰ Robustness؛ Validator و Artifact | **موفق؛ آخرین Benchmark کامل** |
| [Python CI #50897740780](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50897740780) | 066a55d6 | ۷ Job؛ ۲۹۸ تست موفق در هر نسخه Python؛ API، PostgreSQL، Timescale، MQTT و Redis | **۷ از ۷ موفق؛ Ruff سبز** |
| [Clean OS #50897740768](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50897740768) | 066a55d6 | Windows/Ubuntu × Python 3.11/3.12 | **۴ از ۴ موفق** |
| [Benchmark #50897740799](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50897740799) | 066a55d6 | ده Seed، ۱۸۰ پایه، ۱۲۶۰ Robustness، Validator و Artifact | **موفق؛ Artifact تولید و Upload شد** |
| [Scikit-learn #50897740855](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50897740855) | 066a55d6 | مسیر اختیاری طبقه‌بندی حمله | **موفق** |
| [SBOM + pip-audit #50897740831](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50897740831) | 066a55d6 | ۷۲ مؤلفه؛ ۷۱ وابستگی؛ صفر CVE شناخته‌شده | **موفق** |
| [Gitleaks #50897740771](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50897740771) | 066a55d6 | ۶۵۷ Commit، حدود ۱۰٫۷۷ MB تاریخچه | **بدون Secret یافته‌شده** |
| [Python CI #50840195750](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50840195750) | 9c44ffba | ۷ Job: API، Redis، MQTT Bridge، PostgreSQL، TimescaleDB و Python 3.11/3.12 | **۷ از ۷ موفق** |
| [Clean OS acceptance #50840195794](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50840195794) | 9c44ffba | Windows و Ubuntu × Python 3.11/3.12؛ نصب تمیز، CLI، تست‌ها و Ruff | **۴ از ۴ موفق** |
| [Benchmark ده‌Seedی #50840195755](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50840195755) | 9c44ffba | ۱۸۰ اجرای پایه، ۱٬۲۶۰ اجرای Robustness، ۶۰ مقایسه زوجی | **موفق؛ Artifact تولید و اعتبارسنجی شد** |
| [SBOM + pip-audit #50840195757](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50840195757) | 9c44ffba | تولید SBOM و ممیزی وابستگی‌های ثالث | **موفق** |
| [Gitleaks #50840195731](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50840195731) | 9c44ffba | اسکن تاریخچه Git برای Secretها | **موفق** |
| [Release v1.3 #50724047456](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50724047456) | 5f62b78 | بازسازی و انتشار: ۲۹ PDF، ۲۷ DOCX، ۲ PPTX | **موفق** |
| [Release v1.4 #50724047492](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50724047492) | 5f62b78 | بازسازی و انتشار: ۵۹ PDF، ۳۸ DOCX، ۲۱ PPTX | **موفق** |
| [Release v1.5 #50724047511](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50724047511) | 5f62b78 | بازسازی و انتشار: ۵۹ PDF، ۳۸ DOCX، ۲۱ PPTX | **موفق** |
| [Build v1.6 #50681240101](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50681240101) | fbfeaea | بازتولید PDF/DOCX/PPTX، ZIP، Manifest و Push فایل‌های انتشار | **موفق** |
| [Validate v1.6 #50681240145](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50681240145) | fbfeaea | کنترل ساختار، تعداد فایل‌ها، فونت، RTL، ZIP و checksumها | **موفق** |

**Commit انتشار باینری نسخه ۱٫۶:** `83baab257a13`  
**آخرین Commit کد/پیکربندی آزموده‌شده در `main`:** `a04313fc0bc3bc361a9cf07f85264cec9c9c0f004c42cd6f3038a5f4e2e20716`  
**Benchmark ده‌Seedی آخرین بار در Run:** `#50902561473` روی Commit `fb610c85`  
**Commit ثبت Artifact طبقه‌بندی v0.4:** `1fed405cd15aab4ed3cfe852637d3712074d616033f609832c401672287a4fb3`  
**گزارش فنی مبنا:** `docs/FINAL_PROJECT_REPORT_FA_V1.6.md`  
**Commit کد/پیکربندی مبنای انتشار v1.6:** `5f62b78ccf9cf12c9c6cecb055e05783256f2a8c61a2ff4934a903cd419d515e`  
**Commitهای انتشار ماشینی پس از آزمون کد:** `8eccdd9` (v1.3)، `fa36070` (v1.4) و `956b944` (v1.5)؛ این Commitها فقط باینری‌ها و Manifestهای بسته‌های مربوط را اضافه کردند و سورس/پیکربندی آزموده‌شده را تغییر ندادند.

## ۱-الف. دامنهٔ جدید کد آزموده‌شده

- Explainability: Permutation Importance، Local Feature Ablation و Interventional Monte Carlo Shapley با Reference سالم، Seed، efficiency residual، Monte Carlo SE و سقف workload؛ تست‌های additive, interaction, reproducibility، اعتبارسنجی ورودی و عدم Mutation در Python CI سبز شدند.
- Dataset Card: Renderer با HTML/Markdown escaping، عنوان امن و Labelهای مطابق قرارداد تست اصلاح شد؛ وضعیت License بررسی‌نشده صریحاً `Unresolved` باقی می‌ماند.
- Model Monitoring: CSV one-shot CLI، Query تاریخچه SQLite/PostgreSQL، Prometheus exporter و داشبورد محلی read-only در همان Python CI سبز هستند.
- Dataset Registry: تست‌های رجیستری، Hash/Manifest، Metadata و Draft Dataset Card در همان Unit CI سبز هستند.

**مرز:** CI نرم‌افزاریِ GitHub-hosted، صحت داده واقعی، مجوز حقوقی Dataset، مدل Holdout مستقل، Conditional SHAP، HIL/Gateway یا استقرار Production را اثبات نمی‌کند.

## ۲. کنترل کیفیت بسته فارسی نسخه ۱٫۶

گزارش QA تولیدشده توسط Workflow اعتبارسنجی، این نتایج را ثبت کرده است:

| کنترل | نتیجه |
|---|---:|
| PDF | ۵۹ فایل |
| تعداد صفحات PDF | ۵۰۰ صفحه |
| DOCX قابل ویرایش | ۳۸ فایل |
| PPTX قابل ویرایش | ۲۱ فایل |
| ارائه مستقل ماژول‌ها | ۱۹ PPTX و ۱۹ PDF |
| جزوه‌های ۱۹ ماژول | ۱۹ DOCX |
| راهنمای مستقل حمله | ۶ DOCX |
| RTL پاراگراف‌های فارسی Word | ۱۰۰٪ |
| RTL متن فارسی Runها در Word | ۱۰۰٪ |
| RTL جدول‌های Word | ۱۰۰٪ |
| RTL پاراگراف‌های فارسی PowerPoint | ۱۰۰٪ |
| فونت فارسی خروجی | Noto Sans Arabic |
| تخلف فونت در PPTX | صفر |
| صفحات خالی/خطای صفحات PDF | صفر |
| پرتره یا تصویر شخصی | صفر |
| دارایی تصویری بسته | ۲۶ |
| Preview Sheetهای QA | ۳۷ |

کنترل QA تمام صفحات را برای صفحه خالی، نویسه جایگزین و بیرون‌زدگی متن بررسی کرده است؛ فهرست خطاهای صفحات خالی صفر است. نمونه‌های Contact Sheet کتابچه و ارائه اصلی نیز به‌صورت دیداری بررسی شده‌اند.

فایل‌های انتشار شامل ZIP، `RELEASE_MANIFEST_FA_v1.6.json`، `SHA256SUMS.txt` و `ZIP_SHA256.txt` هستند. Workflow اعتبارسنجی، تطبیق SHA-256 فایل‌های Manifest و CRC بسته ZIP را با موفقیت انجام داده است.

- [بسته ZIP نسخه ۱٫۶](docs/releases/v1.6/files/IoT_Sensor_Integrity_Deliverables_FA_v1.6.zip)
- [گزارش QA تولیدشده](docs/releases/v1.6/files/QA_REPORT_FA_v1.6.json)
- [Manifest فایل‌ها](docs/releases/v1.6/files/RELEASE_MANIFEST_FA_v1.6.json)
- [فهرست SHA-256](docs/releases/v1.6/files/SHA256SUMS.txt)

## ۳. قابلیت‌های دارای شاهد کد/آزمون

- تولید داده مصنوعی چندحسگری و Metadata مبتنی بر Seed.
- شش سناریوی آفلاین FDI، Replay، Freezing، Drift، Spike و Cross-Sensor Inconsistency.
- Baselineهای آماری و ارزیابی Point/Event.
- مسیر `reference-project` از Generator تا Calibration/Detection/Metrics و SQLite؛ تست انتها‌به‌انتها سبز.
- ده پروژه کوچک قابل اجرا در `examples/small_projects/` با آزمون یکپارچه؛ هر ده مسیر در Python CI اجرا می‌شوند.
- ذخیره‌سازی SQLite و PostgreSQL؛ Integration واقعی PostgreSQL 16 در CI.
- HMAC/Nonce برای دریافت دستگاه، `RedisReplayGuard` و Rate Limiting توزیع‌شده با Lua؛ تست Redis واقعی و چندClient در CI.
- OIDC/JWT Resource Server برای خواندن Model Registry و Endpoint مدیریتی Reload کلید با Role، Scope و Audit؛ فرمان اپراتوری `iot-integrity-reload-device-keys` نیز Reload ترتیبی فهرست صریح URLهای مستقیم Workerها، بررسی Scope پاسخ و رد Redirect را انجام می‌دهد؛ صدور توکن و چرخه حساب همچنان بر عهده IdP خارجی است.
- پل MQTT 5 به HTTP با mTLS سمت پل، QoS 1، نگاشت کنترل‌شده metadata و ACK؛ آزمون end-to-end با Mosquitto موقت، گواهی و ACL در CI موفق است.
- PostgreSQL Backup/Verify/Restore و کنترل امنیتی Owner/Runtime و TimescaleDB Hypertable اختیاری؛ آزمون‌ها روی سرویس‌های موقت CI اجرا شده‌اند.
- Model Artifact Registry، Model Monitoring، Explainability و Conformal Uncertainty در سطح و دامنه‌ای که در مستندات هر مؤلفه شرح داده شده است.

## ۴. موارد باقی‌مانده و مرز پذیرش

| مورد | وضعیت | شاهد/اقدام لازم |
|---|---|---|
| پذیرش GitHub-hosted Windows/Ubuntu | PASS | چهار Runner مستقل در Python 3.11/3.12 موفق؛ پذیرش دستی روی Desktop کاربر جداست |
| Benchmark چندSeed و چندLevel | PASS برای اجرای مصنوعی | ۱۰ Seed؛ ۱۸۰ اجرای پایه، ۱٬۲۶۰ اجرای Robustness، ۱۸ و ۴۲ تجمیع، ۶۰ مقایسه زوجی؛ Synthetic-only و محدودیت F1 Baselineها برقرار است |
| MQTT Bridge/mTLS در CI | PASS برای پذیرش نرم‌افزاری | پل MQTT 5 با mTLS سمت پل، QoS 1 و Mosquitto موقت با ACL در Run #50840195750 موفق؛ Broker Production، گواهی واقعی دستگاه‌ها، Failover و HIL همچنان بازند |
| Rate Limiting توزیع‌شده | PASS برای پذیرش نرم‌افزاری | Redis Lua sliding-window در CI چندClient آزموده شده؛ tuning بر اساس ترافیک میدانی و IP/global limits در Gateway باز است |
| OIDC/JWT و RBAC | PASS برای اعتبارسنجی Resource Server و ابزار اپراتوری Reload چند Worker | API و تست‌های Role/Scope/Audit، CLI با فهرست مستقیم Workerها، اجرای ترتیبی و رد Redirect موفق؛ IdP واقعی، MFA، Login، Token issuance/refresh و lifecycle بیرونی‌اند |
| MFA، مدیریت حساب و صدور/تمدید Token | External | تنظیم Identity Provider |
| TLS، Rate Limit، KMS/Vault/HSM | Deployment dependent | سخت‌سازی محیط Production |
| SIEM مرکزی و نگهداری Audit | Pending | انتقال امن، retention، tamper-evidence/WORM و alert routing |
| Cross-Domain و داده واقعی | Pending/Blocked | داده دارای مجوز، Split مستقل و Ground Truth معتبر لازم است |
| SBOM و ممیزی وابستگی‌ها | PASS | ۷۲ مؤلفه CycloneDX، ۷۱ بسته ثالث Pin‌شده، صفر آسیب‌پذیری شناخته‌شده؛ FileLock 4.7.0 |
| سیاست به‌روزرسانی وابستگی‌ها | PASS — first cycle reviewed | چهار PR ساخته شد؛ checkout v7.0.1، setup-python v7 و Redis 8.2.1 پذیرفته شدند؛ pandas کمتر از ۳ تا آزمون واقعی v3 حفظ شد؛ ادغام خودکار غیرفعال است |
| اسکن تاریخچه Secret | PASS | ۴۲۵ Commit و حدود ۹٫۹۳ MB تا Commit آزموده‌شده؛ یک Fingerprint دقیق تست ساختگی تاریخی مستثنا شده است |
| Pin کردن GitHub Actions | PASS | ۲۷ ارجاع Action در ۱۳ Workflow؛ همه با SHA ثابت ۴۰ کاراکتری Pin شده‌اند؛ هیچ Tag متغیر باقی نمانده است |
| دیتاست واقعی | Blocked تا بررسی مجوز | تأیید License، دسترسی، نسخه، برچسب‌ها و حق بازتوزیع |
| Classifier عملیاتی نوع حمله/حسگر/زمان | Partial | جداسازی Ground Truth و آزمون بدون Leakage |
| Backup/Restore و Load Test عملیاتی | Partial / signed Trust archive implementation added; CI pending | PostgreSQL Backup/Verify/Restore قبلاً در CI موفق بود؛ آرشیو Trust اکنون Export/Verify/Restore افزایشی با SHA-256 Manifest، امضای اختیاری Ed25519، الزام Public Key مستقل برای Restore امضاشده، تست tamper/key-id/wrong-key و Integration PostgreSQL 16 → SQLite، نمونهٔ systemd timer/service و تست shell برای اجرای ترتیبی Export/Verify و کنترل Permission/Symlink دارد | Backup encryption، Off-site، KMS/HSM private-key custody/rotation، PITR/WAL، RPO/RTO، retention approval، DR drill، HA/failover و Load/Scale عملیاتی باز است |
| پذیرش سخت‌افزاری/HIL | Pending | Gateway و حسگر واقعی در محیط مجاز |
| Branch protection و Required status checks | PASS / API verified | API زندهٔ `main` در ۲۴ دسامبر ۲۰۲۶ `protected=true`، هر ۱۳ Required Check و enforcement برابر `everyone` را گزارش می‌کند؛ `windows-latest / Python 3.11` نیز ثبت شده است. |

## آخرین اعتبارسنجی PR #19 — ۲۴ دسامبر ۲۰۲۶

- Current PR #19 head: `7454940b7f0492c81a1a1fc600dd082843165d897ae3722457c62e9da46ac091`.
- Python CI #51735136053: 7/7 jobs successful.
- Clean OS #51735136058: 4/4 runners successful.
- Gitleaks #51735136157: successful.
- Runtime + development Dependency Review #51735136065: both jobs successful; the development report keeps the Pillow advisory visible as a warning.
- Software supply-chain audit #51735136137: CycloneDX 1.6, 72 components, 71 audited packages, one raw Pillow finding covered by the narrow VEX, zero unapproved findings. Artifact #17827788989.
- v1.6 Build/Validate #51735136059: successful; 59 PDFs / 500 pages, 38 DOCX, 21 PPTX, 37 preview sheets and RTL/visual/checksum validation. QA artifact #17828971006 (SHA-256 `e9156f6f454a3d320adfe7550b1b8cd04f6b328b70769571a41afd7e2835fade`).
- These checks do not constitute owner approval of third-party distribution rights, nor a Pillow security patch.

## ۵. سیاست وضعیت

- **PASS:** آزمون/Workflow موفق و قابل ارجاع.
- **PARTIAL:** پیاده‌سازی یا پوشش ناقص.
- **PENDING:** آزمون یا شاهد هنوز تولید نشده است.
- **BLOCKED:** وابسته به مجوز داده، سرویس بیرونی یا تصمیم مالک.
- **EXTERNAL:** مسئولیت Identity Provider یا محیط استقرار است، نه این مخزن.

ماتریس تفصیلی ۱۷۱ الزام در `docs/MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md` نگهداری می‌شود. هیچ عدد عملکردی یا ادعای میدانی بدون Artifact، Seed، Split و پروتکل آزمون گزارش نمی‌شود.


## وضعیت تجمیعی آخرین Commit آزموده‌شده

- Commit روی `main`: `9c44ffba6dd910c366dfc4b6d6a38e4fc2e5d38ce42a0a40c360a2db8737e5f1`.
- Python CI: هفت از هفت Job موفق؛ API، Redis، MQTT Bridge، PostgreSQL، TimescaleDB و Python 3.11/3.12.
- پذیرش تمیز GitHub-hosted: Windows و Ubuntu روی Python 3.11/3.12، چهار از چهار Runner موفق.
- Benchmark مصنوعی: ۱۰ Seed، ۱۸۰ اجرای پایه، ۱٬۲۶۰ اجرای Robustness، ۱۸ و ۴۲ تجمیع و ۶۰ مقایسه زوجی؛ نتایج Synthetic-only هستند و Macro-F1/تعمیم میدانی محدودیت دارد.
- Gitleaks، SBOM و ممیزی وابستگی در Runهای مرتبط با همین Commit موفق‌اند؛ این به معنی اثبات نبود آسیب‌پذیری در کل محیط Production نیست.
- Release: نسخه‌های ۱٫۳، ۱٫۴ و ۱٫۵ بازساخته و Push شدند؛ ZIP نسخه‌های ۱٫۴ و ۱٫۵ از حد توصیه‌شده ۵۰ MB بزرگ‌ترند، هرچند GitHub آن‌ها را پذیرفته است.
- Broker Production، IdP/MFA، TLS/KMS/Vault/HSM، SIEM/WORM، دیتاست واقعی مجاز، Cross-Domain، HIL، Desktop acceptance و DR/Load هنوز نهایی نشده‌اند. Branch Protection پس از این Snapshot تاریخی در ۲۴ دسامبر ۲۰۲۶ فعال و در API با ۱۳/۱۳ Check و enforcement=`everyone` تأیید شد.


## Snapshot جدید QA و ارزیابی رخداد — Commit 066a55d6

- گزارش Event-Level در کد، علاوه بر Event P/R/F1 و Detection Delay، گزارش کلاس‌به‌کلاس نوع حمله و Sensor ID و خطای مرز شروع/پایان Episode را فراهم می‌کند؛ حدود این سنجه‌ها در پروتکل تصریح شده است.
- Python CI: هفت Job موفق؛ ۲۹۸ passed و ۱۷ skipped در هر یک از Python 3.11/3.12؛ API ۵۳ passed، PostgreSQL ۲۰، Timescale ۱۵، MQTT ۲۳ و Redis دو تست موفق؛ Ruff در همه Jobها موفق.
- Windows/Ubuntu: چهار Runner موفق.
- Benchmark: ۱۸۰ اجرای پایه و ۱۲۶۰ اجرای Robustness؛ Artifact شامل CSV/JSON و اعتبارسنجی سیاست جلوگیری از نشت.
- Gitleaks: اسکن کامل ۶۵۷ Commit و حدود ۱۰٫۷۷ MB تاریخچه، بدون یافته.
- SBOM/pip-audit: ۷۲ مؤلفه CycloneDX، ۷۱ Dependency بررسی‌شده، صفر Vulnerability شناخته‌شده در خروجی این اجرا.
- محدودیت اصلی کیفیت مدل همچنان باز است: Macro-F1 ضعیف و FPR/False Alarm بالا در Baselineهای مصنوعی، و شکست جدی FDI/Gradual Drift در طبقه‌بندی Test.

این نتایج پذیرش نرم‌افزاری روی Runnerهای GitHub-hosted را تأیید می‌کنند؛ داده واقعی، HIL، Desktop، Office واقعی و Production را تأیید نمی‌کنند.


## Snapshot پذیرش CI تفکیک‌شده — Commit 66158e2f

- Python CI #50901498685: هفت از هفت Job موفق؛ هر دو نسخه Python 3.11/3.12 هرکدام ۲۹۸ passed و ۱۷ skipped؛ Ruff موفق. API ۵۳ passed، PostgreSQL ۲۰، TimescaleDB ۱۵، MQTT ۲۳ و Redis دو تست موفق.
- پذیرش OS #50901498792: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Deep Learning CPU #50901498554: ۹ passed، یک skipped؛ PyTorch 2.16.0، معماری‌ها و آموزش/پیش‌بینی CPU موفق و Ruff سبز. CUDA test تنها به علت نبود دستگاه CUDA روی Runner Skip شد؛ پس GPU واقعی PASS اعلام نمی‌شود.
- SBOM #50901498611 و Gitleaks #50901498591 موفق‌اند.
- Benchmark #50900435715 آخرین بار روی Commit `9050bbd3` اجرا و ۱۸۰ اجرای پایه و ۱۲۶۰ اجرای Robustness را با همه Validatorها و Upload موفق تکمیل کرد. به‌علت Path Filter جدید، Benchmark روی Commit `66158e2f` دوباره اجرا نشد چون تغییرات مربوط به Detector/Generator/Evaluation نداشت.
- Path Filterهای CI از اجرای مکرر Benchmark و آزمون‌های سنگین در Pushهای صرفاً مستنداتی جلوگیری می‌کنند؛ Gitleaks همچنان روی تمام Pushها اجرا می‌شود.

این Runها پذیرش نرم‌افزاری GitHub-hosted را تأیید می‌کنند، نه GPU واقعی، HIL، Desktop یا Production را.


## Snapshot پذیرش Online Monitor و CI — Commit c376f492

- Python CI #50904973134: هفت Job موفق؛ هر دو نسخه Python 3.11/3.12 هرکدام ۳۱۲ passed و ۱۷ skipped؛ Ruff موفق.
- API ۵۳ passed، PostgreSQL ۲۰، TimescaleDB ۱۵، MQTT Bridge ۲۳ و Redis دو تست موفق.
- Clean OS #50904973099: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #50904973078: ۶۶۶ Commit و حدود ۱۰٫۸۵ MB تاریخچه بدون Secret یافته‌شده.
- Online Monitor اکنون Snapshot نسخه‌دار JSON-safe و ذخیره/بازیابی محلی اتمیک دارد؛ قفل فایل همان مسیر، فایل موقت، flush/fsync و os.replace به‌کار می‌رود. تست‌ها بازیابی بعد از Restart و رد JSON خراب بدون تغییر State را بررسی می‌کنند.
- این قابلیت یک Monitor محلی را ذخیره می‌کند؛ ذخیره مشترک/Version-CAS/merge/fan-out چند Worker، Broker/HTTP consumer، sequence/replay، Backpressure و Edge/Gateway acceptance همچنان باز هستند.
- Benchmark #50902561473 آخرین اجرای کامل ده‌Seedی است: ۱۸۰ پایه، ۱۲۶۰ Robustness، ۱۸/۴۲ aggregate و ۶۰ مقایسه زوجی؛ روی Commit `fb610c85` اجرا شد.

این Runها پذیرش نرم‌افزاری GitHub-hosted را تأیید می‌کنند، نه GPU واقعی، HIL، Desktop یا Production را.


## Snapshot پذیرش DB-backed Online Monitor — Commit 24885e8d

- Python CI #50911040835: هفت از هفت Job موفق؛ Python 3.11/3.12 هرکدام ۳۲۰ passed و ۱۷ skipped؛ Ruff موفق.
- API ۵۳ passed؛ PostgreSQL integration ۲۱ passed؛ TimescaleDB ۱۵ passed؛ MQTT Bridge ۲۳ passed؛ Redis دو تست موفق.
- PostgreSQL integration شامل Migration `0003_online_monitor_state`، Upgrade/Downgrade، role bootstrap، تست runtime CAS و کنترل مجوز ستون‌هاست.
- Clean OS #50911040750: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #50911040891 موفق.
- Online Monitor state در SQLite/PostgreSQL با Revision/CAS و SHA-256 ذخیره می‌شود؛ `expected_revision=0` فقط ایجاد اولیه است، Update باید Revision جاری را بدهد. نقش runtime حق تغییر `monitor_id` ندارد.
- CAS از Lost Update جلوگیری می‌کند اما Eventهای چند Worker را Merge نمی‌کند؛ ordering/replay، stream consumer، Backpressure و Reconciliation همچنان بازند.
- Benchmark #50902561473 آخرین اجرای کامل ده‌Seedی است و روی Commit `fb610c85` با ۱۸۰ پایه و ۱۲۶۰ Robustness موفق شد.


## Snapshot پذیرش هم‌زمانی CAS — Commit aaffe337

- Python CI #50913089133: هفت از هفت Job موفق؛ Python 3.11/3.12 هرکدام ۳۲۱ passed و ۱۷ skipped؛ Ruff سبز.
- PostgreSQL integration: ۲۲ passed؛ دو اتصال هم‌زمان با Revision یکسان فقط یک Update را پذیرفتند و دیگری Conflict گرفت.
- SQLite unit: دو Thread هم‌زمان با Revision یکسان فقط یک Update موفق داشتند و دیگری Conflict گرفت.
- API ۵۳ passed، TimescaleDB ۱۵ passed، MQTT Bridge ۲۳ passed و Redis دو تست موفق.
- Clean OS #50913089210: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #50913089344 موفق.
- این آزمون‌ها Lost Update را می‌گیرند؛ Event streamهای مستقل را Merge/Order نمی‌کنند و جایگزین Consumer/Backpressure/Reconciliation چندWorker نیستند.


## Snapshot پذیرش Cross-Domain harness — Commit a04313fc

- Python CI #50917473961: هفت از هفت Job موفق؛ Python 3.11/3.12 هرکدام ۳۳۰ passed و ۱۷ skipped؛ Ruff موفق.
- هشت تست Cross-Domain شامل جداسازی Fit و Ground Truth، تغییر Label بدون تغییر Prediction SHA-256، سلامت Reference مبدأ، نگاشت Sensor، انطباق Record ID، داده کافی و CLI CSV→JSON موفق شدند.
- API ۵۳ passed، PostgreSQL ۲۲ passed، TimescaleDB ۱۵ passed، MQTT Bridge ۲۳ passed، Redis دو تست.
- Clean OS #50917473932 چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق؛ Gitleaks #50917473933 موفق.
- **مرز مهم:** تست‌ها روی Fixture مصنوعی‌اند. تا زمان دریافت و اجرای یک دیتاست مستقل دارای مجوز و Hash، هیچ نتیجهٔ empirical Cross-Domain ادعا نمی‌شود و ردیف ۱۲۴ Pending می‌ماند.


## شواهد تکمیلی Commit 6e7c4dc

- Migration 0004 و SQLite/PostgreSQL online stream checkpoint + event ledger در Jobهای PostgreSQL و Python CI آزموده شدند.
- API integration شامل پردازش online، Replay، Gap/425، Backpressure/429 و Retry همان Nonce پس از Gap است: ۵۶ تست موفق.
- Redis integration شامل release کردن Nonce برای تحویل مجدد: ۳ تست موفق.
- PIADE Adapter/CLI، ensemble constrained calibration، online stream و nonce retry در Unit/Integration tests آزموده شدند؛ PIADE هنوز فقط Fixture مصنوعی است و عملکرد روی فایل خام واقعی تأیید نشده.
- این CI تأیید می‌کند که مسیر نرم‌افزار/آزمون‌ها سبز است؛ Broker Production، performance/load، GPU/HIL و نتیجه علمی روی داده واقعی در Scope آن نیستند.

## افزوده گزارش و یکپارچگی Artifactهای آزمایش — ۲۲ دسامبر ۲۰۲۶

مسیرهای زیر گزارش قابل‌خواندن و Manifest مستقل اضافه کرده‌اند:

- پروژه مرجع: `evaluation_report.md` و `run_manifest.json` برای داده، Metadata، Prediction، JSON/Markdown report و SQLite.
- Synthetic multi-seed Benchmark: `benchmark_report.md` و `benchmark_manifest.json` شامل ورودی‌های ۱۰ Seed × ۳ Level، جدول معیارهای تجمیعی و مقایسه‌های زوجی.
- Robustness Benchmark: `robustness_report.md` و `robustness_manifest.json` شامل Fingerprint دیتاست و perturbation، گزارش Scenario/Detector و محدودیت‌های آزمون.

ماژول مشترک `src/iot_sensor_integrity/evaluation/artifacts.py` اندازه بایت و SHA-256 تمام Artifactهای هر بسته را ثبت می‌کند. تست‌های Reference/Baseline/Robustness این Hashها را از روی بایت فایل‌ها دوباره محاسبه می‌کنند. Workflow مخصوص Synthetic Benchmark نیز اکنون وجود فایل‌ها و تطابق Hash/size را مستقل از کد برنامه اعتبارسنجی می‌کند.

**مرز QA:** این کنترل‌ها اصالت فایل خروجی و تکرارپذیری بستهٔ آزمایش را بررسی می‌کنند؛ داده‌ها هنوز synthetic هستند و این نتایج، Cross-Domain، Plant واقعی یا پذیرش صنعتی را اثبات نمی‌کنند. نتیجهٔ نهایی CI برای SHA نهایی پس از تکمیل Workflow ثبت خواهد شد.

### گزارش Cross-Domain/PIADE

مسیرهای `iot-integrity cross-domain-evaluate` و `iot-integrity piade-evaluate` نیز اکنون JSON، Markdown report و Manifest مستقل می‌سازند. Manifest، مسیر/اندازه/SHA-256 ورودی‌ها و هر دو Report را می‌سنجد؛ در PIADE، Hash فایل خام و داده‌های مشتق‌شده حفظ می‌شوند. تست‌های `tests/test_cross_domain_evaluation.py` و `tests/test_piade_adapter.py` با Fixture مصنوعی، فایل‌ها و Hashها را Verify می‌کنند.

**محدودیت:** این پذیرش نرم‌افزاری است. فایل رسمی PIADE در این Snapshot دانلود و ارزیابی نشده؛ هیچ نتیجهٔ تجربی Cross-Device یا Cross-Domain ادعا نمی‌شود.

## پذیرش Manifest دیتاست مصنوعی — ۲۲ دسامبر ۲۰۲۶

کد و تست‌های `write_dataset()` روی SHA `84b63af9e149e8c252c68b67beae4ee32acb2b4e6d0348d9949939c0d6bbb348` در Python CI #51151561830 پذیرفته شدند:

- Python CI: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **۵۶۹ passed و ۱۸ skipped**.
- API/OIDC: ۶۲؛ PostgreSQL 16: ۲۶؛ Redis: ۱۲؛ MQTT Bridge: ۲۳؛ TimescaleDB: ۱۵ تست موفق.
- دو Gate اختصاصی: ۷۹ و ۲۴ تست موفق؛ پوشش گزارش‌شده ۸۸٫۸۰٪ و ۹۰٫۴۱٪.
- Mypy پنج فایل بدون خطا؛ Ruff موفق.
- Clean OS #51151562406: چهار Runner Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51151914128 روی Snapshot مستنداتی بعدی `1213963480355641857a4a261401b62fccf2e23cc4976440ebd1494f67f1791b` موفق.

این پذیرش، تولید Manifest و آزمون Hash/size/Seed را در محیط CI ثابت می‌کند. آن را نباید به‌عنوان اعتبارسنجی حقوقی یا علمی داده، امضای دیجیتال Manifest یا ارزیابی روی Plant واقعی تفسیر کرد.

## پذیرش Point-Level CLI و گزارش/Manifest — ۲۲ دسامبر ۲۰۲۶

فرمان `iot-integrity evaluate` اکنون برای هر ارزیابی تک‌حسگر، JSON report، Markdown report و Manifest تولید می‌کند. Manifest، مسیر/اندازه/SHA-256 ورودی CSV و دو Report را ذخیره می‌کند؛ فرمان ستون‌های الزامی `sensor_id`, `value`, `label` را کنترل می‌کند و CSV ناقص را رد می‌کند. این مسیر فقط Point-Level Robust Z-score baseline است و Event metrics یا provenance/units/license را استنتاج نمی‌کند.

تست `tests/test_point_evaluation_cli.py` اجرای موفق، سه خروجی، تطبیق byte-size/SHA-256 و رد CSV ناقص را کنترل می‌کند.

### شواهد CI روی SHA کد/تست

- SHA: `a05e82785abf2e75fabc566c54a4ede3302e76876688b6e2a1f38c08f0e6ffaf`.
- Python CI #51152953959: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **571 passed و 18 skipped**.
- API/OIDC: ۶۲؛ PostgreSQL: ۲۶؛ Redis: ۱۲؛ MQTT Bridge: ۲۳؛ TimescaleDB: ۱۵ تست موفق.
- دو Gate اختصاصی: ۷۹ و ۲۴ تست موفق؛ Coverage برابر ۸۸٫۸۰٪ و ۹۰٫۴۱٪؛ Mypy در پنج فایل بدون خطا؛ Ruff موفق.
- Clean OS #51152954810: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51152954807 و SBOM #51152954812 روی همین SHA موفق.

Synthetic Benchmark #51152954789 در زمان ثبت این گزارش هنوز در حال اجراست؛ نتیجه آن جداگانه و فقط با SHA خودش ثبت خواهد شد. این CI نرم‌افزار/آزمون‌ها را می‌سنجد؛ داده واقعی، صحت برچسب، مجوز یا عملکرد میدانی را اثبات نمی‌کند.

### پذیرش کامل Synthetic/Robustness Benchmark

Workflow #51152954789 روی SHA `a05e82785abf2e75fabc566c54a4ede3302e76876688b6e2a1f38c08f0e6ffaf` موفق شد:

- Base benchmark: ۱۰ Seed × ۳ Level × ۶ Detector = **۱۸۰ اجرا**؛ ۳۰ سناریوی Dataset، ۱۸ Aggregate.
- Pairwise comparison: **۶۰ مقایسه** با ۱۰ تکرار.
- Robustness: ۱۰ Seed × ۳ Level × ۷ Scenario × ۶ Detector = **۱٬۲۶۰ اجرا**؛ ۴۲ Aggregate و **۲۱۰ Perturbation SHA-256 fingerprint**.
- Validator هر دو Manifest، وجود فایل‌ها، پیکربندی Detector/Scenario، ورودی‌ها، byte size و SHA-256 همه Artifactها را بررسی کرد.
- Artifact یازده‌فایلی با شناسه **17588000842** و اندازه ۱۸۸٬۵۰۲ بایت با موفقیت Upload شد.

نتایج همچنان Synthetic-only هستند؛ این Benchmark به‌تنهایی تعمیم Cross-Dataset، Cross-Device یا عملکرد صنعتی را ثابت نمی‌کند.

## پذیرش CLI تولید داده و Manifest — ۲۲ دسامبر ۲۰۲۶

فرمان‌های `iot-integrity generate` و `iot-integrity dataset` اکنون هر دو مسیرهای CSV/Metadata/Manifest را ارائه می‌کنند. `generate` حمله را به Sensor ID مشخص محدود می‌کند، برای Seed و نوع حمله شناسه رخداد قطعی می‌سازد و در صورت حذف `--sensor-id` قبل از تولید داده متوقف می‌شود. `dataset` مسیر فایل Manifest را در JSON خروجی CLI چاپ می‌کند.

تست‌ها:
- `tests/test_generate_cli_manifest.py`: سه فایل خروجی، SHA-256/size، شمار ردیف/حسگر، deterministic CSV و event ID ثابت، و رد حمله بدون Sensor ID.
- `tests/test_dataset_writer_manifest.py`: CSV/Metadata/Manifest، صحت Hash، reproducibility برای Seed ثابت و نمایش مسیر Manifest در خروجی CLI.

### شواهد نهایی

- SHA کد/تست: `de8c5c21f060b125d604daab8e804e8a3276d13c8c168882bf3b1977f2443c85`.
- Python CI #51156269243: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **575 passed و 18 skipped**.
- API/OIDC ۶۲؛ PostgreSQL ۲۶؛ Redis ۱۲؛ MQTT Bridge ۲۳؛ TimescaleDB ۱۵ تست موفق؛ دو Gate اختصاصی ۷۹ و ۲۴ تست موفق؛ Coverage برابر ۸۸٫۸۰٪ و ۹۰٫۴۱٪؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51156269121: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51156269146 روی همین SHA موفق.

Synthetic/Robustness Benchmark #51152954789 به‌طور مستقل روی SHA `a05e827` موفق شد؛ آمار و Artifact آن به همان Commit نسبت داده شده است و با SHA `de8c5c2` مخلوط نشده است.

**محدودیت:** این کنترل‌ها اصالت بایت فایل و تکرارپذیری Generator را بررسی می‌کنند؛ صحت Label، منشأ حقوقی، واحد فیزیکی یا عملکرد Plant واقعی را اثبات نمی‌کنند.

## پذیرش Model Registry → Monitoring lineage — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی

- `ModelMonitor` در صورت اتصال `ModelArtifactRegistry`، پیش از هر Window نسخه `model_name@model_version` را دریافت و فایل Artifact را با SHA-256 Verify می‌کند؛ Digest تأییدشده در `ModelMonitoringReport` درج می‌شود.
- CLI و Daemon با گزینه `--model-registry-dir` به Registry وصل می‌شوند. نسخهٔ ثبت‌نشده یا فایل دستکاری‌شده پیش از DB write رد می‌شود؛ Daemon Window ناموفق را در Inbox نگه می‌دارد.
- `model_artifact_sha256` در SQLite/PostgreSQL `model_monitoring_snapshots` ذخیره و در latest/history query، Dashboard read-only و Manifest پردازش Daemon قابل مشاهده است.
- Migration افزایشی `0006_model_artifact_digest` ستون nullable را به دیتابیس‌های Alembic-managed اضافه می‌کند؛ Snapshotهای موجود `NULL` می‌گیرند و حفظ می‌شوند. `SQLiteStore.initialize()` نیز دیتابیس SQLite قدیمی را به‌صورت additive به‌روز می‌کند.
- تست‌ها شامل Artifact سالم، مدل ثبت‌نشده، فایل tampered، نگهداری Digest در CLI/Daemon/SQLite/PostgreSQL، سازگاری جدول قدیمی SQLite، حفظ ردیف Legacy در Alembic، Upgrade/Downgrade/Re-upgrade و Dashboard هستند.

### شواهد قطعی CI

- SHA کد/تست: `570ff1ba6cf8e474a4f6d383ed073f41ba658b1abf74ec3a08bdca5f37b4d413`.
- Python CI #51165866693: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **۵۸۶ passed و ۱۸ skipped**.
- API/OIDC: ۶۲؛ PostgreSQL: ۲۶؛ Redis: ۱۲؛ MQTT Bridge: ۲۳؛ TimescaleDB: ۱۵ تست موفق.
- Dataset/PIADE branch-coverage gates: ۷۹ و ۲۴ تست موفق؛ coverage به‌ترتیب ۸۸٫۸۰٪ و ۹۰٫۴۱٪؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51165866928: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51165867034 روی همان SHA موفق.

**مرز امنیتی و عملیاتی:** Digest به پنجره پایش هویت بایت‌های Artifact ثبت‌شده را متصل می‌کند؛ امضای دیجیتال، منشأ ناشر، صحت مدل، کیفیت پیش‌بینی یا ایمنی Host/Registry محلی را اثبات نمی‌کند. Registry فعلی محلی و single-filesystem است؛ KMS/Vault/HSM، signed artifacts، trusted remote storage و هماهنگی چندمیزبانه باز هستند.

## پذیرش کالیبراسیون گروه‌محور Sensor Trust — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی و مرزهای روش

- `detection/trust_score.py` بدون تغییر معنایی باقی مانده است: امتیاز پایه یک Heuristic قابل‌توضیح است، نه احتمال فیزیکی.
- `detection/trust_calibration.py` چهار Split مستقل را اجباری می‌کند: Weight-Fit، Calibration، Operating و Holdout.
- وزن چهار مؤلفه freshness، signal quality، physical consistency و history reliability فقط روی Weight-Fit و با Youden J انتخاب می‌شود؛ سهم Authentication ثابت است و شکست اصالت Hard Veto غیرقابل‌Override باقی می‌ماند.
- نگاشت Platt فقط از Calibration Split Fit می‌شود؛ شیب غیرمنفی است.
- آستانه فقط روی Operating Split و تحت `max_false_accept_rate` و `min_trusted_recall` انتخاب می‌شود؛ نبود آستانه شدنی Fail-Closed است.
- هر Split حداقل ۸ ردیف، دو نمونه از هر کلاس و دو Group مستقل لازم دارد. شناسه گروه حسگر/دستگاه/Session بین هر چهار Split باید disjoint باشد.
- Holdout فقط برای Brier، Log Loss، ECE، MCE، Reliability Bins و Decision Metrics استفاده می‌شود. Baseline Brier از شیوع کلاس در Calibration ساخته می‌شود؛ Labelهای Holdout برای تنظیم آن استفاده نمی‌شوند.
- Policy قابل‌سریال‌سازی است و Sample/Group Counts، Operating Metrics، Calibration Prevalence و Holdout Metrics را ثبت می‌کند. API پیش‌بینی به Label دسترسی ندارد.
- تست ضدنشت، Labelهای Holdout را تغییر می‌دهد و ثابت می‌کند وزن‌ها، Platt و Threshold ثابت می‌مانند؛ فقط گزارش Holdout تغییر می‌کند.

### شواهد قطعی CI

- SHA کد/تست: `e14d6d8f4ba268033ead067b3bbc8b44620cae472ea37537396d7c20422b9825`.
- Python CI #51176400710: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **۵۹۷ passed و ۱۸ skipped**.
- API/OIDC: **۶۲**؛ PostgreSQL: **۲۶**؛ Redis: **۱۲**؛ MQTT Bridge: **۲۳**؛ TimescaleDB: **۱۵** تست موفق.
- Dataset/PIADE Gateها: **۷۹** و **۲۴** تست موفق؛ Coverage به‌ترتیب **۸۸٫۸۰٪** و **۹۰٫۴۱٪**؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51176400416: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51176400652 روی همان SHA موفق.
- SBOM #51176369064 روی SHA `72088ad30f35f8e7f35703519964c093b484c5db4a4e1d4c09ef3941ea2a2535` موفق؛ از آن Commit تا کد پذیرفته‌شده، وابستگی Runtime جدیدی اضافه نشده است.

### محدودیت اعتبار علمی

این CI فقط صحت پیاده‌سازی، جداسازی Splitها، رفتار الگوریتم، حفظ Hard Veto و گزارش Metricها را روی داده‌های آزمون تأیید می‌کند. هنوز Dataset فیزیکی دارای مجوز، Ground Truth مستقل تأییدشده، Cross-Device/Cross-Time Holdout واقعی، confidence interval و مطالعه موردی Plant اجرا نشده‌اند. Platt/ECE فقط احتمال Label عملیاتی ورودی را می‌سنجند؛ نه صحت فیزیکی حسگر، اصالت منبع داده یا تضمین Integrity.

## پذیرش ثبت نسخه‌دار Policy کالیبره‌شده و اتصال به Online/Monitoring — ۲۲ دسامبر ۲۰۲۶

### پیاده‌سازی

- `register_sensor_trust_policy` فقط `CalibratedSensorTrustPolicy` معتبر را قبول می‌کند و پیش از ذخیره، از مسیر `from_dict(to_dict())` اعتبارسنجی مجدد انجام می‌دهد.
- هر Policy به‌صورت JSON Envelope با `artifact_schema_version=1` و `policy schema_version=1` در ModelArtifactRegistry ثبت می‌شود. فایل اجرایی، pickle یا joblib بارگذاری نمی‌شود.
- ثبت دو Fingerprint اجباری است: `dataset_fingerprint` برای Bundle canonical چهار Split و `label_policy_fingerprint` برای پروتکل مستقل برچسب‌گذاری. هر دو در payload و Registry Metadata قرار می‌گیرند.
- ثبت `model_name@version` immutable و idempotent است؛ تغییر Policy/Metadata نیازمند Version جدید است.
- Loader نوع Artifact، الگوریتم، Framework، Schema، Path containment، اندازه محدود یک MiB و SHA-256 همان بایت‌های خوانده‌شده را قبل از Parse بررسی می‌کند. JSON دارای Duplicate Key، NaN/Infinity، فیلد اضافی/مفقود یا Schema ناشناخته رد می‌شود.
- تطبیق Dataset/Label Fingerprint میان Envelope و Registry Index اجباری است؛ تغییر Metadata provenance حتی با سالم‌ماندن Artifact نیز رد می‌شود.
- `OnlineSensorIntegrityMonitor.load_trust_policy` نسخه را Verify و Load می‌کند؛ `predict_trust` بدون Label پیش‌بینی می‌کند و Model Name/Version/SHA و دو Fingerprint را در هر خروجی می‌آورد. پس از Restart باید Policy دقیقاً با Version مجدداً از Registry Verify شود؛ Snapshot State جریان، Policy را کپی نمی‌کند.
- `ModelMonitor` می‌تواند همان Policy Artifact را با Model Name/Version پایش کند و SHA آن را در Snapshotهای Monitoring ذخیره کند.
- مستندات Registry، راهنمای Trust، README، ماتریس پوشش، Acceptance و Progress به‌روز شدند.

### تست‌های تخصصی

- [x] Strict policy schema round-trip و رد Schema Version ناشناخته/فیلد اضافی/وزن نامعتبر/NaN.
- [x] الزام هر دو Fingerprint و عدم ایجاد Record در صورت ورودی ناقص.
- [x] ثبت immutable و idempotent و بازیابی Policy یکسان.
- [x] Tamper بایت فایل بدون تغییر اندازه و رد SHA.
- [x] تغییر Label Policy Fingerprint فقط در Registry Index و کشف عدم تطابق Provenance.
- [x] رد Artifact عمومی مدل، Tag نادرست، JSON با Duplicate Key، NaN یا Schema نامعتبر.
- [x] Online prediction فقط بعد از Load نسخه، Hard Veto و درج شناسهٔ immutable Policy.
- [x] Restart و الزام Load مجدد Policy.
- [x] ثبت SHA Policy در Model Monitoring Snapshotهای SQLite.
- [x] Verify خطا در صورت نبودن Version ثبت‌شده.

### شواهد قطعی CI

- SHA کد/تست: `c36be1203ffda982b15001c38899d041e25043e92f99d2f727b1df7dfbc23586`.
- Python CI #51183254190: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **۶۱۸ passed و ۱۸ skipped**.
- API/OIDC: **۶۲**؛ PostgreSQL: **۲۶**؛ Redis: **۱۲**؛ MQTT Bridge: **۲۳**؛ TimescaleDB: **۱۵** تست موفق.
- Dataset/PIADE Gate: **۷۹** و **۲۴** تست موفق؛ Coverage برابر **۸۸٫۸۰٪** و **۹۰٫۴۱٪**؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51183254247: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51183254159 روی همین SHA موفق.
- SBOM #51182556775 روی SHA قبلی `934b88443086921f9f30ffb9be61ea510ac19045a229ae92ed49e47531ae5eae` موفق؛ تغییرات بعدی کد/تست/اسناد بودند و Dependency Runtime تازه‌ای اضافه نشد.

### محدودیت اعتماد و استقرار

SHA-256 تغییر فایل را نسبت به Registry Metadata کشف می‌کند؛ اگر مهاجم/مدیر میزبان بتواند هم Artifact و هم Registry Index را بازنویسی کند، SHA به‌تنهایی امضای ناشر یا اعتماد مستقل نیست. امضای دیجیتال با کلید مستقل، KMS/Vault/HSM، Remote Object Storage، Approval/Promotion/Rollback و کنترل دسترسی چندمیزبانه هنوز پیاده نشده‌اند. همچنین Calibration Drift Monitoring، مجوز داده واقعی و Ground Truth مستقل، Cross-Device/Cross-Time Holdout، HIL و پذیرش Production باز هستند.

## پذیرش نهایی Trust Calibration Drift، پایگاه داده و CLI — ۲۳ دسامبر ۲۰۲۶

### تحویل نرم‌افزاری

- `TrustCalibrationDriftMonitor.from_registry` نسخهٔ Policy را از ModelArtifactRegistry Verify می‌کند؛ هر گزارش با `model_name@version`، SHA-256، Dataset Fingerprint و Label Policy Fingerprint ثبت می‌شود.
- مسیر Online Prediction همچنان Label-free است؛ Label تنها پس از Inference وارد ارزیابی Window می‌شود.
- Metricهای پنجره: Brier، Log Loss، ECE/MCE، False-Accept Rate و Trusted Recall نسبت به Holdout baseline همان Policy.
- وضعیت Window: `ok`، `alert` یا `insufficient_samples`. پنجرهٔ ناکافی Healthy محسوب نمی‌شود؛ هشدار افت Calibration/Operating نیز اثبات حمله نیست.
- Migration افزایشی `0007_trust_cal_drift` جدول `trust_calibration_monitoring_snapshots` را در SQLite/PostgreSQL می‌سازد؛ Window ID برای هر Model/Version یکتا است؛ Retry با محتوای یکسان idempotent و استفادهٔ مجدد با محتوای متفاوت رد می‌شود.
- Runtime Role PostgreSQL فقط SELECT/INSERT دارد؛ UPDATE/DELETE روی تاریخچه Calibration مجاز نیست.
- داشبورد Streamlit صفحهٔ مستقل و فقط‌خواندنی «تاریخچه Calibration Trust» را جدا از PSI/Latency عمومی نمایش می‌دهد.
- فرمان نصب‌شدهٔ `iot-integrity-trust-monitor` CSV پس از Inference را با SHA/Version/Dataset Fingerprint/Label Policy Fingerprint همان Policy تطبیق می‌دهد؛ حجم CSV به 64 MiB و تعداد ردیف به `--max-rows` محدود است؛ Header تکراری، Label/Probability نامعتبر، Authentication failure با برچسب/احتمال غیرصفر و هویت Policy ناسازگار Fail-Closed هستند.
- `--fail-on-non-ok` پس از ذخیره گزارش برای `alert` و `insufficient_samples` کد خروج ۲ می‌دهد؛ خطای اعتبارسنجی/ذخیره کد ۱ می‌دهد. خطای DB به‌صورت Type-only بازمی‌گردد و DSN افشا نمی‌شود.

### تست‌های پذیرش

- [x] Baseline سالم در برابر Window سالم و محاسبه Delta.
- [x] افت احتمال‌ها و فعال‌شدن هشدارهای Calibration/Operating.
- [x] Window کوچک/تک‌کلاسه به‌عنوان insufficient و نه ok.
- [x] Label/Probability ناسازگار با Hard Veto، Feature نامعتبر و Timestamp بدون timezone رد می‌شود.
- [x] SQLite insert/history/count، Retry idempotent، رد Window ID تکراری با محتوای متفاوت و اعتبارسنجی Hash/Label Counts.
- [x] PostgreSQL integration برای Persistence، History، Idempotency و رد محتوای متعارض.
- [x] Migration SQLite/PostgreSQL Upgrade/Downgrade/Re-upgrade و Runtime Role SELECT/INSERT-only.
- [x] Dashboard تاریخچهٔ read-only، فیلتر Model/Version، SHA/Fingerprints و وضعیت insufficient.
- [x] CLI: ذخیره Window، کد خروج ۲ پس از Persist هشدار، ثبت Window ناکافی، رد Fingerprint اشتباه، رد Policy tampered، Header تکراری و سقف ردیف.

### شواهد قطعی CI روی HEAD

- SHA کد/تست: `d92147cb6ff71c7738345aa244a90d851ec104dc199a5bf977543ba70d4102d4`.
- Python CI #51255364976: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **۶۴۴ passed و ۱۸ skipped**.
- API/OIDC: **۶۲**؛ PostgreSQL: **۲۷**؛ Redis: **۱۲**؛ MQTT Bridge: **۲۳**؛ TimescaleDB: **۱۵** تست موفق.
- Dataset/PIADE Gateها: **۷۹** و **۲۴** تست موفق؛ Coverage به‌ترتیب **۸۸٫۸۰٪** و **۹۰٫۴۱٪**؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51255364809: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51255364865 روی همان SHA موفق.
- SBOM #51254967573 روی SHA `0cc998d87a432d71db42fd1193dc78b3761f2f148bac35a5cc953ab8c36902e9` موفق؛ تغییرات بعدی فقط تست، مستندات و اصلاح import بوده‌اند و وابستگی Runtime جدیدی اضافه نشده است.

### محدودیت‌های باقی‌مانده

این پذیرش، اجرای نرم‌افزاری Drift Monitor و زنجیرهٔ ذخیره‌سازی را تأیید می‌کند؛ هنوز Dataset حسگر واقعی دارای مجوز، پروتکل مستقل Ground Truth، Holdout واقعی Cross-Device/Cross-Time/Plant، Confidence Interval و اعتبارسنجی آستانه‌های صنعتی اجرا نشده است. Alert routing مرکزی، OpenTelemetry/SIEM، Scheduler چندمیزبانه، Retention/DR، امضای Policy با کلید مستقل/KMS/HSM و HIL/Production نیز باز هستند. احتمال کالیبره‌شده فقط نسبت به Label عملیاتی مالک داده معنا دارد، نه حقیقت فیزیکی حسگر.

## پذیرش Trust Calibration Drift Monitoring — ۲۳ دسامبر ۲۰۲۶

### رفتار و امنیت نرم‌افزار

- Policy با `TrustCalibrationDriftMonitor.from_registry` از ModelArtifactRegistry بارگذاری و SHA-256 آن پیش از مصرف Verify می‌شود.
- مسیر Drift پس از Inference و مستقل از Prediction است: CSV ارزیابی، Probability ثبت‌شده، Label مستقل و وضعیت `message_authentic` را می‌گیرد؛ Online Prediction هیچ Labelی دریافت نمی‌کند.
- هویت Model Name/Version، SHA Policy، Dataset Fingerprint و Label Policy Fingerprint در هر Window بررسی و در Report/DB ذخیره می‌شود.
- Auth failure باید Label صفر و Probability صفر داشته باشد؛ ناسازگاری Fail-Closed است.
- Window دارای Support کافی، Brier، Log-Loss، ECE/MCE، False-Accept Rate و Trusted Recall را با Holdout baseline و قیود Policy مقایسه می‌کند.
- وضعیت‌های خروجی `ok`، `alert` و `insufficient_samples` مستقل‌اند. Window ناکافی هرگز سالم محسوب نمی‌شود؛ `--fail-on-non-ok` پس از ذخیره گزارش برای alert/insufficient خروج ۲ می‌دهد.
- گزارش‌ها در جدول Append-only `trust_calibration_monitoring_snapshots` ذخیره می‌شوند؛ `window_id` برای هر Policy version یکتا است؛ Retry با JSON یکسان idempotent است و reuse با محتوای متفاوت رد می‌شود.
- Migration افزایشی Alembic با شناسه `0007_trust_cal_drift` از `0006_model_artifact_digest` منشعب می‌شود؛ تست Upgrade/Downgrade/Re-upgrade SQLite/PostgreSQL وجود دارد.
- Runtime Role در PostgreSQL فقط SELECT/INSERT دارد؛ UPDATE/DELETE برای جدول Trust Calibration Drift اعطا نمی‌شود.
- داشبورد Streamlit تاریخچهٔ Calibration را جدا از PSI/Latency و فقط‌خواندنی نشان می‌دهد.
- CLI ورودی CSV را با محدودیت 64 MiB/حداکثر ردیف، Headerهای یکتا و تطبیق هویت Policy اعتبارسنجی می‌کند؛ خروجی خطا DSN یا Credential چاپ نمی‌کند.

### شواهد قطعی CI روی SHA کد/تست

- SHA: `d92147cb6ff71c7738345aa244a90d851ec104dc199a5bf977543ba70d4102d4`.
- Python CI #51255364976: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **۶۴۴ passed و ۱۸ skipped**.
- API/OIDC: **۶۲**؛ PostgreSQL: **۲۷**؛ Redis: **۱۲**؛ MQTT Bridge: **۲۳**؛ TimescaleDB: **۱۵** تست موفق.
- Dataset/PIADE Gateها: **۷۹** و **۲۴** تست موفق؛ Coverage به‌ترتیب **۸۸٫۸۰٪** و **۹۰٫۴۱٪**؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51255364809: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51255364865 روی همین SHA موفق.
- SBOM #51254967573 روی SHA پایهٔ کد `0cc998d` موفق؛ تغییرات بعدی فقط مستندات و تست CLI بودند و وابستگی Runtime جدیدی اضافه نشد.

### محدودیت اعتبار علمی و Production

این پذیرش، اجرای نرم‌افزار، Verify هویت Policy، ذخیره تاریخچه، idempotency، Migration و حداقل دسترسی Runtime را تأیید می‌کند؛ اما اعتبار Ground Truth، صلاحیت برچسب‌گذار، Calibration صنعتی یا پایداری آستانه‌ها در دستگاه/فصل/Operating Mode واقعی را اثبات نمی‌کند. داده دارای مجوز، Cross-Device/Cross-Time/Plant holdout، Confidence Interval، اعتبارسنجی SLO هشدار و HIL/Production هنوز باز هستند. Alert فقط افت Calibration/Operating Metrics را نشان می‌دهد، نه حمله یا خرابی فیزیکی.

## پذیرش Prometheus Exporter برای Trust Calibration Drift — ۲۳ دسامبر ۲۰۲۶

### پیاده‌سازی

- [x] جمع‌آوری متریک، آخرین Window ذخیره‌شده را با PostgresStore.trust_calibration_history(limit=1) می‌خواند؛ Exporter خودش Calibration یا Label ingestion انجام نمی‌دهد.
- [x] آخرین status به‌صورت One-hot و با Label ثابت ok، alert یا insufficient_samples منتشر می‌شود.
- [x] وجود Window، sample/trusted/untrusted counts، timestamp و age، Brier، Log-Loss، ECE/MCE، False-Accept Rate و Trusted Recall صادر می‌شوند.
- [x] Metricهای محاسبه‌نشده در Window ناکافی با *_available=0 مشخص می‌شوند و مقدار عددی جعلی صفر به‌جای Metric واقعی تولید نمی‌شود.
- [x] Alertها به دسته‌های ثابت و محدود نگاشت می‌شوند؛ متن Alert خام، Sensor ID، Feature Name، Model Name/Version، Policy SHA، Dataset/Label Fingerprint و Window ID به Prometheus Label تبدیل نمی‌شوند.
- [x] در نبود Snapshot، latest_window_present=0 و تمام statusهای One-hot صفر صادر می‌شوند.
- [x] ارتباط HTTP همان کنترل‌های موجود را حفظ می‌کند: Loopback پیش‌فرض، Bearer برای Bind غیرمحلی، TLS از طریق Reverse Proxy/شبکه خصوصی و Health 503 در صورت شکست آخرین Collection.

### تست‌های افزوده

- [x] Snapshot حالت Alert، Metricهای Calibration/Operating و Alert Category.
- [x] نبود Labelهای پرکاردینالیتی/حساس در exposition.
- [x] حالت insufficient_samples: status جداگانه، عدم صدور Metric جعلی و available=0.
- [x] نبود کامل Window: present/status/alert count صفر.
- [x] Collector، Fake Postgres/Redis و بسته‌شدن اتصال‌ها با قرارداد Trust history.

### شواهد قطعی CI

- SHA کد/تست: 6b740bcf889b398f17c272f0480e96482af0104940dde6f5de4613b060fae989.
- Python CI #51256972140: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **۶۴۷ passed و ۱۸ skipped**.
- API/OIDC: ۶۲؛ PostgreSQL: ۲۷؛ Redis: ۱۲؛ MQTT Bridge: ۲۳؛ TimescaleDB: ۱۵ تست موفق.
- Dataset/PIADE Gateها: ۷۹ و ۲۴ تست موفق؛ Coverage برابر ۸۸٫۸۰٪ و ۹۰٫۴۱٪؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51256972133: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51256972139 روی همان SHA موفق.
- SBOM #51256739802 روی SHA ad383db623b99c0e1ca005cb1f6d93e9540e624a337480a86d41d9d7949f5e54 موفق؛ Commitهای بعدی شامل تست امنیت Runtime و اسناد بوده‌اند و وابستگی Runtime جدیدی اضافه نشده است.

### محدودیت

Exporter فقط آخرین Snapshot Persisted را منتشر می‌کند؛ نه Scheduler است و نه ارزیاب Window. Alertmanager، ruleهای عملیاتی مصوب، OTel/SIEM، TLS termination و شبکه/Secret مدیریت‌شدهٔ Production همچنان باید در محیط مقصد پیکربندی شوند. Metricهای پیش‌فرض یا Synthetic برای تعیین SLO/threshold صنعتی کافی نیستند.

## پذیرش نهایی Prometheus Trust Calibration Metrics و PostgreSQL Runtime No-DELETE — ۲۳ دسامبر ۲۰۲۶

Exporter موجود اکنون آخرین Window ذخیره‌شدهٔ Trust Calibration را از تاریخچه می‌خواند و متریک‌های ثابت زیر را منتشر می‌کند: وجود Window؛ وضعیت One-hot؛ شمار کل/Trusted/Untrusted؛ Timestamp و Age؛ Brier، Log-Loss، ECE، MCE، False-Accept Rate و Trusted Recall؛ Gaugeهای Availability؛ شمار و Category ثابت Alert.

کنترل Cardinality:
- Model Name/Version، Policy SHA، Dataset/Label Fingerprint، Window ID، Sensor ID، Feature Name و متن Alert خام Label متریک نیستند.
- فقط آخرین Window در هر Scrape خوانده می‌شود؛ Exporter ارزیابی، Label ingestion یا تولید Window انجام نمی‌دهد.
- در نبود Snapshot، latest_window_present=0؛ در Window ناکافی *_available=0 و مقدار Metric جعلی منتشر نمی‌شود.
- Loopback، Bearer Token برای Bind غیرمحلی و TLS/Reverse Proxy برای مسیر راه دور، قرارداد قبلی Exporter را حفظ می‌کنند.

تست PostgreSQL Runtime Role نیز صریحاً اثبات می‌کند که نقش iot_integrity_app برای trust_calibration_monitoring_snapshots نه UPDATE و نه DELETE دارد؛ SELECT/INSERT برای خواندن و ثبت Window مجاز است.

### شواهد قطعی CI روی SHA کد/تست

- SHA: 6b740bcf889b398f17c272f0480e96482af0104940dde6f5de4613b060fae989.
- Python CI #51256972140: **۷/۷ Job موفق**.
- Python 3.11 و 3.12: هرکدام **۶۴۷ passed و ۱۸ skipped**.
- API/OIDC: ۶۲؛ PostgreSQL: ۲۷؛ Redis: ۱۲؛ MQTT Bridge: ۲۳؛ TimescaleDB: ۱۵ تست موفق.
- Dataset/PIADE Gateها: ۷۹ و ۲۴ تست موفق؛ Coverage برابر ۸۸٫۸۰٪ و ۹۰٫۴۱٪؛ Mypy پنج فایل بدون خطا و Ruff موفق.
- Clean OS #51256972133: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- Gitleaks #51256972139 روی همان SHA موفق.
- SBOM #51256739802 روی SHA پایهٔ Runtime ad383db6 موفق؛ Commitهای بعدی فقط تست امنیتی و مستندات بوده‌اند و وابستگی Runtime جدیدی افزوده نشده است.

این شواهد نرم‌افزار و پیکربندی را می‌سنجند؛ هنوز Prometheus Alertmanager Rules/SLOها، مسیر OTel/SIEM، داده واقعی دارای مجوز، Ground Truth مستقل، Cross-Device/Cross-Time/Plant holdout، Confidence Interval و اعتبارسنجی HIL/Production باز هستند.


## پذیرش نهایی Prometheus Recording/Alert Rules و Promtool — ۲۳ دسامبر ۲۰۲۶

### تحویل و ساختار

- [x] یک فایل مرجع واحد نگهداری می‌شود: `prometheus/trust_calibration_rules.yml`. نسخهٔ موازی در `deploy/prometheus/` و تست تکراری حذف شده‌اند تا دو مجموعه Rule مشابه هم‌زمان فعال نشوند.
- [x] Recording Ruleها وضعیت One-hot، سن Snapshot و Categoryهای محدود را می‌سازند؛ Alert Ruleها نبود Snapshot، Window قدیمی، insufficient samples، Drift کلی، Brier/Log-Loss/ECE، False-Accept، Trusted Recall و شکست Refresh Exporter را جدا می‌کنند.
- [x] Labelها ثابت و کم‌کاردینالیتی‌اند؛ هیچ Model/Version، Policy SHA، Dataset/Label Fingerprint، Window ID، Sensor ID، Feature Name یا متن Alert خام به‌عنوان Label Prometheus منتشر نمی‌شود.
- [x] زمان نبود Window برابر ۱۵ دقیقه و سن Snapshot برابر ۹۰۰ ثانیه صرفاً مقادیر نمونه‌اند و قبل از Production باید با cadence/SLO مصوب بازتنظیم شوند.
- [x] فایل Rule هیچ Receiver/Notification route یا اقدام خودکار روی Policy/حسگر تعریف نمی‌کند.

### اعتبارسنجی نحوی و معنایی

- [x] `tests/test_prometheus_rules.py` ساختار YAML، یکتایی Group/Rule Name، ثابت‌بودن Labelها، عدم استفاده از شناسه‌های پرکاردینالیتی و Categoryهای لازم را بررسی می‌کند.
- [x] Workflow مستقل `.github/workflows/prometheus-rules.yml` با Docker image ثابت `prom/prometheus:v3.17.0`، دو فرمان رسمی را اجرا می‌کند: `promtool check rules --lint=all --lint-fatal` و `promtool test rules`.
- [x] Promtool Workflow #51261007844 روی SHA `166f937c7afd3c9d3b8b5d45635293eea0d6acc9e8f989de06987591fa4eb620` موفق شد؛ ابزار ۲۱ Rule را شناسایی کرد و تست‌های semantic را نیز با SUCCESS تمام کرد.
- [x] تست‌های سناریویی نبود Snapshot، Stale Window، insufficient class support، Drift/Brier و Exporter refresh failure را پوشش می‌دهند.
- [x] تست Python/Exporter/Rule Structure روی SHA `c4da0eec2ce61b0fc15ff10f10427ea2be585729c5f6934faffb1ccb07661354` موفق بود: Python CI #51259037980، **۷/۷ Job**؛ Python 3.11 و 3.12 هرکدام **۶۵۱ passed و ۱۸ skipped**.
- [x] Integrationها: API/OIDC ۶۲؛ PostgreSQL ۲۷؛ Redis ۱۲؛ MQTT Bridge ۲۳؛ TimescaleDB ۱۵ تست موفق؛ Dataset/PIADE Gateها ۷۹ و ۲۴؛ Coverage برابر ۸۸٫۸۰٪ و ۹۰٫۴۱٪؛ Mypy و Ruff موفق.
- [x] Clean OS #51259037977: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق؛ Gitleaks #51259038095 نیز روی همان SHA موفق بود.

**مرز پذیرش:** promtool نحو، PromQL، lint و رفتار Ruleها را بررسی کرده است؛ این نتیجه به معنی اجرای زنده Prometheus، اتصال به Alertmanager، تحویل Notification، SLO مصوب، OTel/SIEM یا پذیرش آستانه‌های صنعتی نیست. Alertها افت Calibration/Operating یا مشکل تازگی Snapshot را نشان می‌دهند و اثبات حمله نیستند.

## پذیرش Alertmanager امن برای Trust Calibration — ۲۳ دسامبر ۲۰۲۶

### پیاده‌سازی و مرزهای امنیتی

- [x] Template مرجع در `alertmanager/alertmanager.yml.example` قرار دارد؛ صرفاً فایل نمونه است و سرویس Alertmanager را اجرا یا به مقصد واقعی متصل نمی‌کند.
- [x] Route ریشه از Receiver خنثی `discard-unmatched` استفاده می‌کند؛ فقط ده نام مشخص `IotTrustCalibration...` با Severity برابر warning به Webhook Trust می‌روند.
- [x] Grouping فقط بر اساس `alertname` و `severity` است؛ Policy/Window/Sensor ID و Fingerprint در Group Key وجود ندارند.
- [x] URL Webhook از فایل Secret با `url_file` خوانده می‌شود؛ URL/Token واقعی در YAML، مخزن یا Docker image قرار نمی‌گیرد.
- [x] TLS validation خاموش نیست؛ حداقل TLS برابر TLS 1.2 است؛ Redirect دنبال نمی‌شود؛ فایل CA و Client Certificate/Key به‌صورت placeholder برای Secret mount امن مستند شده‌اند.
- [x] `send_resolved=false` به‌صورت صریح تنظیم شده است؛ فعال‌کردن اعلان Resolved نیازمند تأیید قرارداد مقصد است.
- [x] تست‌ها allowlist ده Alert، discard receiver، Grouping محدود، URL file، TLS validation، عدم Redirect، نبود Secret واقعی و نبود Inhibition خاموش‌کنندهٔ Categoryهای مستقل را بررسی می‌کنند.

### شواهد قطعی اعتبارسنجی

- [x] Workflow #51261294528 روی SHA `f6fa9eeb7e5396576734c2643df26662fb1e5089a60378e4d6fb89e59506f886` با Alertmanager `v0.35.1` و `amtool check-config --enable-feature=utf8-strict-mode` موفق شد.
- [x] Log ابزار: `Checking '/etc/alertmanager/alertmanager.yml.example' SUCCESS`.
- [x] Workflow فایل Secret موقت را در مسیر Runner با دسترسی محدود می‌سازد و URL از دامنه رزروشده `.invalid` استفاده می‌کند؛ هیچ درخواست Webhook یا Notification واقعی ارسال نمی‌شود.
- [x] Python CI #51261199717 روی SHA کد/تست `6adcedd56e005ee49f2ce3584cfcb63e0c3d552899778b903787bd8e8847ae3c`: **۷/۷ Job موفق**؛ Python 3.11 و 3.12 هرکدام **۶۵۵ passed و ۱۸ skipped**.
- [x] Integrationها: API/OIDC ۶۲؛ PostgreSQL ۲۷؛ Redis ۱۲؛ MQTT Bridge ۲۳؛ TimescaleDB ۱۵؛ Dataset/PIADE Gateها ۷۹ و ۲۴؛ Coverage ۸۸٫۸۰٪/۹۰٫۴۱٪؛ Mypy و Ruff موفق.
- [x] Clean OS #51261199812: **۴/۴ Runner** Windows/Ubuntu × Python 3.11/3.12 موفق.
- [x] Gitleaks #51262358018 روی آخرین SHA مستنداتی `ea8612f9c6b539e37924439821e631a7fd5d8462fa0529f5c07379480c69a5b1` موفق شد.

**محدودیت عملیاتی:** این Run فقط Parse/Validate پیکربندی را ثابت می‌کند؛ Webhook واقعی، URL/Token مقصد، CA خصوصی، Mutual TLS handshake، تحویل، Retry، Idempotency در مقصد، Alertmanager HA، On-call، Alertmanager clustering و Notification delivery آزمایش نشده‌اند. این موارد به Secretها، PKI، SLO و قرارداد API محیط مقصد وابسته‌اند. هشدار Calibration نیز اثبات حمله یا خرابی فیزیکی نیست.



## پذیرش امضای Ed25519 برای Trust Archive و نمونهٔ systemd Backup — ۲۲ دسامبر ۲۰۲۶

**SHA کد و تست آزموده‌شده:** `89812f24b51078f2e593afc5d81e4a39ca650ad2d93872322d81721e9b719e61`.

- Python CI #51281817526: **۷ از ۷ Job موفق**.
- Python 3.11: **685 passed، 18 skipped**؛ Python 3.12: **685 passed، 18 skipped**.
- API/OIDC: **62 passed**؛ PostgreSQL 16: **28 passed**؛ Redis: **12 passed**؛ TimescaleDB: **15 passed**؛ MQTT Bridge: **23 passed**.
- Ruff در Unit و Integration jobهای مربوط موفق بود.
- PostgreSQL integration اکنون Export تاریخچه Trust به JSONL و Restore به SQLite را با حفظ `created_at`، Policy SHA، Dataset/Label fingerprints و Window identity آزمون می‌کند؛ Restore مجدد idempotent است.
- Unit suite شامل Ed25519 signed Manifest، wrong key/key ID، تغییر Manifest، unsigned backward compatibility، strict signature requirement، Restore کلیددار، CLI و سه تست ایمنی systemd scheduler است.
- Clean OS acceptance #51281817463: **۴ از ۴ Runner موفق**؛ Windows/Ubuntu × Python 3.11/3.12؛ نصب Extra امضای آرشیو و هر دو CLI موفق.
- Gitleaks #51282185920 روی آخرین SHA مستنداتی `68c5d0c0` موفق شد.

**مرز پذیرش:** این نتایج پیاده‌سازی نرم‌افزاری و تست‌شدهٔ امضای آرشیو و قالب زمان‌بندی را تأیید می‌کنند؛ به معنی نصب Timer روی سرور مقصد، KMS/HSM، Backup encryption، Off-site replication، PITR/RPO/RTO، DR drill یا تصویب Retention نیست. ۱۸ Skip در Unit suite عمومی وابستگی‌های اختیاری نصب‌نشده در همان Job هستند؛ API/OIDC، Redis، PostgreSQL، TimescaleDB و MQTT در Jobهای مستقل اجرا شدند. هیچ تاریخچه‌ای به‌طور خودکار حذف نمی‌شود.

## پذیرش به‌روزشده کد/مستندات و بسته ۱٫۶ — ۲۳ دسامبر ۲۰۲۶

| کنترل | SHA | Run | نتیجه |
|---|---|---:|---|
| Python CI | `798f6d2184510de7fc48f4bbb991a4493231415a29c52cc7db2fc06092f6ff67` | [51334849827](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51334849827) | ۷/۷ Job موفق؛ Python 3.11/3.12 و API/PostgreSQL/Redis/TimescaleDB/MQTT |
| Clean OS | همان SHA | [51334849782](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51334849782) | ۴/۴ Runner موفق؛ Windows/Ubuntu × Python 3.11/3.12 |
| Gitleaks | HEAD مستندات قبلی | [51335631801](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51335631801) | موفق |
| SBOM/Supply-chain | SHA کد `ee5104374ffb24c9cf81bde06e25aa78507a8000cc56116f7fa54d4663aee906` | [51334813120](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51334813120) | موفق |
| Build release v1.6 | — | [51295923520](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51295923520) | موفق |
| Validate release v1.6 | — | [51295923439](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51295923439) | موفق |

پس از SHA تست‌های Python، تغییرات بعدی مستندات/گزارش بوده‌اند؛ Runtime code بعد از اجرای آزموده‌شده تغییر نکرد. SBOM روی SHA کد قبل از تست‌های توسعه‌ای اجرا شد و Dependency Runtime تازه‌ای افزوده نشد.

### موجودی و QA نسخه ۱٫۶
- ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX؛ ۱۹ جزوه و ۱۹ Deck ماژولی شش‌اسلایدی؛ شش راهنمای حمله.
- ۳۷ Preview Sheet و QA رندر ۵۰۰ صفحه PDF بدون issue.
- RTL فارسی Word (پاراگراف/Run/جدول) برابر ۱۰۰٪ و RTL PowerPoint برابر ۱۰۰٪؛ تخلف فونت/branding در QA گزارش نشده است.
- بسته Participant: ۱۳۴ عضو؛ Answer-leak scan و Mentor-path scan برابر PASS.
- All-in-one ZIP SHA-256: `b77420efe80bb3b3fe02b83e33514ee608cce6742c7ad7b9be15a35696cd2cf5`.
- Mentor ZIP SHA-256: `5d68cc511e51882714c560f4e139eb24fe8faa56006f8be25a6f3acc5381514b`.
- Participant ZIP SHA-256: `5dfa0864a0f6d6696717a2b27c74f05bd690d8677214fff7d02b7c77027a8f0e`.

### پذیرش باقی‌مانده
- Branch Protection شاخه `main` در ممیزی زندهٔ ۲۴ دسامبر ۲۰۲۶ مقدار `protected=true`، هر ۱۳ Required Check و enforcement برابر `everyone` دارد؛ این بخش PASS است. الزام یک Approval از Reviewer دارای Write با اسکریپت مرجع PR #19 (`required_approving_review_count = 1`) هم‌راستاست و در PRها به بازبین مستقل نیاز دارد.
- GitHub Releases list خالی و تگ رسمی `v1.6` ناموجود است؛ رکورد حقوق `RIGHTS_APPROVAL_FA_v1.6.json` هنوز pending است و Environment `v1.6-public-release` باید توسط مالک با بازبین مستقل/Prevent self-review تنظیم شود؛ اسکریپت PowerShell محلی انتشار عمداً غیرفعال است.
- License/Attribution دارایی‌های ثالث، داده واقعی دارای مجوز، Ground Truth مستقل، HIL/Gateway، GPU/CUDA و سرویس‌های Production نیازمند مالک و محیط بیرونی‌اند.

## آخرین اجرای پذیرش یکپارچه Release Validator — ۲۳ دسامبر ۲۰۲۶

کد/تست/اعتبارسنج روی SHA `a1d1bce1275a679bb7770243ca6e168efd46a76f9289186cd3d7ff9221423590`:

| کنترل | Run | نتیجه |
|---|---:|---|
| Python CI | [51368275748](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51368275748) | ۷/۷ Job موفق |
| Clean OS acceptance | [51368275907](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51368275907) | ۴/۴ Runner موفق |
| Gitleaks | [51368275703](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51368275703) | موفق |

در دو Job Python 3.11 و 3.12، تست واحد، تست‌های منفی/مثبت Release Validator، اجرای واقعی Validator روی بسته کامل، Coverage Gateها، mypy، Bandit و Ruff موفق شدند. در هر چهار Runner سیستم‌عامل، آزمون نصب تمیز، Smoke Testها و Parse اسکریپت‌های PowerShell موفق شدند.

Validator مشترک `scripts/validate_v1_6_release.py`:
- ۲۲۹ ورودی Manifest را از نظر وجود، اندازه و SHA-256 کنترل می‌کند؛
- هر سه فایل Checksum را می‌خواند و تمام ورودی‌ها را تطبیق می‌دهد؛
- QA و شمار ۵۹ PDF/۵۰۰ صفحه/۳۸ DOCX/۲۱ PPTX را کنترل می‌کند؛
- SHA-256، اندازه، تعداد اعضا و CRC هر سه ZIP را می‌آزماید؛
- مسیرهای خطرناک/خارج از ریشه را رد می‌کند.

همین Validator در Python CI، Workflow انتشار دستی GitHub و اسکریپت انتشار محلی استفاده می‌شود.



---

## ممیزی نهایی سخت‌سازی Workflow و Artifact نسخه ۱٫۶ — ۲۵ دسامبر ۲۰۲۶

**HEAD آزموده‌شده:** `5cb6e2e63bfb27f9f414bf3ca047fd2c138072f03dbcffe66b0c5375def86437`.

### نتایج CI

| کنترل | Run | نتیجه |
|---|---:|---|
| Python CI | [51746058868](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058868) | PASS؛ ۷/۷ Job |
| Clean OS | [51746058851](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058851) | PASS؛ ۴/۴ Runner |
| Dependency Review | [51746058921](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058921) | PASS؛ هر دو Job Runtime/Development |
| Gitleaks | [51746058855](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058855) | PASS |
| CycloneDX / pip-audit | [51746058867](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058867) | PASS |
| Persian release validation | [51746058896](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058896) | PASS؛ ۱۱/۱۱ Step |

### نتایج محتوایی
- Python CI: Unit suite در Python 3.11/3.12 و Integrationهای API/OIDC، Redis، PostgreSQL 16، TimescaleDB و MQTT موفق‌اند.
- Build/Validate: ۵۹ PDF، ۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX، ۱۹ Deck ماژولی و ۶۰ پاراگراف کد LTR؛ کنترل‌های RTL، فونت، QA صفحات، Manifest، SHA-256 و ZIP CRC موفق‌اند.
- SBOM: CycloneDX 1.6، ۷۲ مؤلفه و ۷۱ بسته ثالث؛ یک یافتهٔ خام Pillow با VEX محدود ارزیابی شده و هیچ یافتهٔ تأییدنشده‌ای وجود ندارد. این نتیجه به معنی Patch شدن Pillow 13.0.0 نیست.
- Workflow اعتبارسنجی PR فقط Artifact پیش‌نمایش `v1.6-visual-qa` را بارگذاری می‌کند: [Artifact #17833158099](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058896/artifacts/17833158099)، Retention تا ۱ ژانویهٔ ۲۰۲۷.
- Artifact ممیزی SBOM: [#17833410396](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51746058867/artifacts/17833410396)، Retention تا ۲۴ ژانویهٔ ۲۰۲۷.

### مرز Artifact و انتشار
`validate-release-v1-6.yml` در PR خروجی کامل سه ZIP را به‌عنوان Artifact انتشار نمی‌دهد؛ Artifact آن برای QA بصری/فایل‌های منتخب است. بستهٔ کامل سه ZIP از `build-release-v1-6.yml` روی `main` ساخته و با Artifact `v1.6-built-release-<sha>` برای ۱۴ روز نگهداری می‌شود. پس از Merge شدن PR #19، تغییر Workflow/Source باعث اجرای سازنده روی `main` خواهد شد. Workflow رسمی Release فایل‌های Commit‌شده در `main/docs/releases/v1.6/files/` را می‌خواند؛ بنابراین تفاوت Artifact و نسخهٔ `main` فقط از طریق Branch و PR بازبینی‌شده باید منتقل شود.

### نتیجه و محدودیت پذیرش
تمام شش Workflow اصلی روی SHA فوق موفق‌اند. با این حال PR #19 هنوز منتظر Approval مستقل است؛ Environment انتشار و تأیید حقوقی هشت حوزه کامل نشده‌اند. تا زمان تأیید صاحب حق، ساخت Release رسمی ممنوع/مسدود می‌ماند. این CI همچنین اثبات‌کنندهٔ پذیرش Office/چاپ، داده واقعی، HIL/GPU، IdP/KMS/PKI/SIEM یا استقرار Production نیست.


---

## ممیزی نهایی Workflow انتقال و بسته v1.6 — ۲۵ دسامبر ۲۰۲۶

**SHA کد/تست/Workflow آزموده‌شده:** `535ccc3321a046605b9e8e39a72d232154316f52c564590a43835165bdad3e26`.

### نتایج CI
- [Python CI #51751947610](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947610): ۷/۷ Job موفق؛ Python 3.11/3.12، API/OIDC، Redis، PostgreSQL، TimescaleDB و MQTT.
- [Clean OS #51751947584](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947584): ۴/۴ Runner موفق؛ Windows/Ubuntu × Python 3.11/3.12.
- [Dependency Review #51751947583](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947583): Runtime و Development هر دو موفق.
- [Gitleaks #51751947627](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947627): اسکن کامل تاریخچه موفق.
- [SBOM/Supply-chain #51751947657](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947657): ۷۲ مؤلفه CycloneDX 1.6، ۷۱ بسته ثالث، یک یافته خام Pillow تحت VEX محدود و صفر یافته تأییدنشده.
- [Validate Persian v1.6 #51751947595](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947595): ۱۱/۱۱ Step موفق؛ ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX و ۶۰ پاراگراف کد LTR. کنترل‌های RTL، فونت، PDF QA، Manifest، Checksum و ZIP CRC موفق‌اند.

### Artifactها
- [v1.6-visual-qa — #17835227245](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947595/artifacts/17835227245): پیش‌نمایش‌های QA و فایل‌های منتخب؛ تا ۱ ژانویهٔ ۲۰۲۷ نگهداری می‌شود.
- [SBOM — #17834652929](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51751947657/artifacts/17834652929): تا ۲۴ ژانویهٔ ۲۰۲۷ نگهداری می‌شود.
- Artifact پیش‌نمایش PR شامل سه ZIP کامل انتشار نیست. Artifact کامل سه ZIP فقط از `build-release-v1-6.yml` بعد از اجرای موفق روی `main` ساخته می‌شود؛ سپس Promotion workflow با `workflow_run` موفق روی `main` Artifact دقیق را دریافت، Validate و از مسیر Branch/PR بازبینی‌شده منتقل می‌کند.

### Workflow انتقال
- Trigger فقط `workflow_run` از Workflow سازندهٔ بستهٔ کامل v1.6 روی `main` است؛ Push مستقیم به main وجود ندارد.
- تطبیق SHA منبع با main جاری، نام Artifact دقیق، Validator، محدودیت فایل‌های Stage شده به `docs/releases/v1.6/files/` و شاخهٔ اختصاصی Automation اعمال می‌شود.
- GITHUB_TOKEN فقط Read مجوز دارد؛ Secret `V1_6_PROMOTION_TOKEN` برای Push شاخهٔ Automation و ایجاد PR لازم است. نبود Secret Fail-Closed است و هیچ Merge خودکاری انجام نمی‌شود.
- بدنهٔ PR با Heredoc داخل بلوک YAML تولید می‌شود و تست جدید تورفتگی تمام خطوط آن را کنترل می‌کند تا Workflow نامعتبر نشود.

### وضعیت نهایی قابل ادغام/انتشار
PR #19 باز و Mergeable است اما هیچ Review مستقلی ثبت نشده است. Branch `main` محافظت‌شده است. Secret Promotion، Environment محافظت‌شده، تأیید حقوق ۸ حوزه و بررسی Dependabot هنوز Owner/Admin action هستند. Release/Tag رسمی v1.6 وجود ندارد. Pillow 13.0.0 همچنان وصله‌شده اعلام نمی‌شود. آزمون واقعی Office/چاپ، داده و Ground Truth، HIL/GPU و زیرساخت Production خارج از شواهد CI هستند.


---

## پذیرش Pandas 3.1.2 و NumPy 2 پس از رفع Regressionها — ۲۵ دسامبر ۲۰۲۶

**SHA:** `d2a025cf15e23b20d8fb66b539eb50976caa35a512cf55848b8dc766310ddb3b`.

| کنترل | Run | نتیجه |
|---|---:|---|
| Python CI | [51755465706](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465706) | ۷/۷ Job؛ هر نسخه Python برابر ۷۲۲ passed و ۱۸ skipped |
| Clean OS | [51755465672](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465672) | ۴/۴ Runner موفق |
| SBOM/Supply-chain | [51755465731](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465731) | ۷۱ مؤلفه، ۷۰ بسته ثالث، یک VEX و صفر یافته تأییدنشده |
| Release v1.6 validation | [51755465717](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465717) | ۱۱/۱۱ Step؛ ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX و ۶۰ پاراگراف LTR |
| Synthetic benchmark | [51755465648](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465648) | ۱۲/۱۲ Step؛ ۱٬۲۶۰ اجرای Robustness و ۴۲ تجمیع |
| Gitleaks | [51755465645](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465645) | موفق |
| Dependency Review | [51755465709](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465709) | Runtime و Development موفق |

Python 3.11 با pandas 3.1.2/NumPy 2.4.6 و Python 3.12 با pandas 3.1.2/NumPy 2.5.5 آزموده شدند. Regressionهای read-only array و null-preservation اصلاح شدند؛ هشدارهای قبلی generic timedelta در لاگ Unit Test جدید مشاهده نشدند.

Artifactها: [QA #17837106665](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465717/artifacts/17837106665)، [SBOM #17836054171](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465731/artifacts/17836054171)، [Benchmark #17835289763](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51755465648/artifacts/17835289763).

این پذیرش سازگاری Runtime و بسته در Runnerهای CI را اثبات می‌کند؛ مجوز انتشار، ادغام PR یا پذیرش Production/میدانی را جایگزین نمی‌کند. Pillow 13.0.0 همچنان upstream-unpatched است.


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

## بازتأیید نهایی Workflow انتقال و CI — ۲۵ دسامبر ۲۰۲۶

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
- SBOM: [#17838637408](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814685/artifacts/17838637408)؛ تا ۲۴ ژانویهٔ ۲۰۲۷.
- Synthetic benchmark: [#17837564008](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51759814697/artifacts/17837564008)؛ تا ۲۵ مارس ۲۰۲۷.

### اصلاح منطق Promotion
Workflow ابتدا Artifact را Validate و با فایل‌های انتشار موجود در main مقایسه می‌کند. در حالت بدون تفاوت، پیش از بررسی Token با پیام موفق No-op خارج می‌شود؛ در صورت تفاوت، مسیر فایل‌ها را محدود می‌کند و سپس Token را مطالبه می‌کند. Regression Test همین ترتیب را کنترل می‌کند.

### وضعیت خارج از CI
PR #19 هنوز Approval مستقل از Collaborator دارای Write ندارد. رکورد حقوق انتشار pending است و هر هشت حوزه باید توسط صاحب حق با مدرک واقعی تأیید شوند. Environment محافظت‌شده و وضعیت Dependabot alerts/security updates نیز نیازمند بررسی مالک/Admin است. GitHub Release/Tag رسمی v1.6 وجود ندارد. Pillow 13.0.0 همچنان upstream-unpatched است و VEX در ۵ ژانویهٔ ۲۰۲۷ منقضی می‌شود. Dataset واقعی، Ground Truth، Office/چاپ، Production، HIL/GPU و پذیرش میدانی به شواهد بیرونی نیاز دارند.

## الحاقیهٔ شواهد تجربی عمومی HAI و PIADE — ۲۵ دسامبر ۲۰۲۶

این الحاقیه نتایج دو Workflow داده‌محور را به گزارش QA اضافه می‌کند. این شواهد فقط به Commit و Run مشخص خودشان نسبت دارند و جایگزین پذیرش سخت‌افزاری، HIL، Production یا ادغام PR در `main` نیستند.

| Benchmark | Workflow | پوشش تأییدشده | نتیجه CI و Artifact |
|---|---|---|---|
| HAI 21.03، پنج Capture | [#51826653382](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51826653382) | train1 نرمال + test1 تا test5؛ ۶۰ ردیف روش/Capture؛ ۱۲ خلاصه تجمیعی؛ دو خانواده Sensor-Stream و Process-Level | **Job موفق**؛ Artifact `17865250380`؛ manifest و فایل‌های تو در تو در Workflow اعتبارسنجی شدند |
| PIADE 1.0، Cross-Device | [#51817697066](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/51817697066) | ۴۲۹٬۳۹۴ رکورد؛ پنج ماشین؛ ۲۰ انتقال جهت‌دار؛ ۱۰۰ ارزیابی Pair/Method؛ ۳۰۰ ارزیابی Channel/Pair/Method | **Job موفق**؛ Artifact `17863907316`؛ MD5 رسمی ورودی و SHA-256 خروجی‌ها اعتبارسنجی شدند |

### HAI 21.03

- دیتاست از Commit ثابت `2a814cebc9a66b06c9e5cd545e2d72e65d383737` دریافت شد؛ Captureهای رسمی و پیاده‌سازی eTaPR با Hash ثابت کنترل شدند.
- Target labelها در Fit/Calibration/Prediction استفاده نشدند؛ Negative Control در هر Capture صفر Alarm مثبت تولید کرد.
- پنج Capture مجموعاً ۳٬۲۱۶٬۰۴۰ مشاهده Sensor-Stream دارند؛ این تعداد، Incident فیزیکی یکتا نیست.
- ترتیب زمانی بررسی شد: test1–test3 قبل از train1 هستند؛ test4–test5 بعد از آن. بنابراین کل آزمایش یک Forward-Time Holdout نیست.
- نتایج Point/Event/eTaPR در [گزارش پنج-Capture](docs/research/HAI_21_03_FIVE_CAPTURE_RESULTS.md) ثبت شده‌اند.
- **مرز عملکرد:** CUSUM میانگین Recall بالا ولی FPR حدود ۷۲–۷۵٪ دارد؛ Isolation Forest FPR را زیر ۱٪ نگه می‌دارد اما Recall زیر ۱٪ می‌ماند. هیچ روش فعلی Production-Ready نیست.

### PIADE 1.0

- فایل خام رسمی با MD5 رسمی Zenodo تأیید شد؛ SHA-256 برابر `b52561a399d714aa3b084520d6bf86d66c1d2f010fc8cbe1d85b2332806fcb72` است.
- Labelها downtime و performance_loss را به‌عنوان اختلال عملیاتی مشخص می‌کنند؛ PIADE Ground Truth حمله سایبری ندارد.
- CUSUM Point-F1 حدود ۰٫۶۵۷ دارد اما FPR حدود ۰٫۹۹۰ و Event Recall تقریباً صفر است؛ بنابراین Point-F1 به‌تنهایی معیار پذیرش قابل‌قبولی نیست.
- نتایج و محدودیت‌ها در [گزارش PIADE](docs/research/PIADE_V1_PUBLIC_BENCHMARK_RESULTS.md) ثبت شده‌اند.

### وضعیت باقیماندهٔ پژوهش و تحویل

- **Research quality — Partial:** هر دو دیتاست اجرا شده‌اند، اما بهبود Event Recall/eTaPR، کاهش False Positive و ممیزی Alarm Episodeها برای ادعای روش تشخیص قوی هنوز لازم است.
- **External validity — Partial:** HAI فقط یک HIL testbed است و PIADE فقط یک Dataset از پنج ماشین در یک دامنه؛ تعمیم بین کارخانه‌ها یا پذیرش میدانی اثبات نشده است.
- **Statistics — Partial:** میانگین و Sample SD بین Capture/Pair توصیفی هستند؛ CI و آزمون استنباطی معتبر برای این ساختار وابسته گزارش نشده است.
- **Security production — Pending:** KMS/Vault/HSM، SIEM/WORM، Redis HA/TLS، Broker ACL و چرخه واقعی IdP/MFA نیازمند سرویس و حساب مقصد هستند.
- **Hardware/HIL — Pending:** آزمون Gateway، PLC، حسگر واقعی، بار شبکه و failover عملیاتی انجام نشده است.
- **Release / governance — Pending:** PRهای پژوهشی در شاخهٔ تجمیع به ترتیب وابستگی ادغام می‌شوند؛ ورود نهایی به main همچنان نیازمند Review مستقل است. Release رسمی و تأیید حقوق انتشار نیز جداگانه باقی می‌مانند.

**نتیجه QA:** دو اجرای داده‌محور عمومی و Artifactهایشان PASS هستند؛ کیفیت عملکرد تشخیص در سطح Event و آمادگی Production PASS نیستند. نتایج فقط برای پروتکل‌ها و Hashهای ثبت‌شده قابل استنادند.
