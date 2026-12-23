# برنامه بستن نهایی پروژه — نسخه ۱٫۶

**مبنای وضعیت:** ۲۳ دسامبر ۲۰۲۶  
**مرجع الزامات:** 'docs/MASTER_PROMPT_COVERAGE_MATRIX_V1.6.md' (۱۷۱ الزام)  
**مرجع پذیرش:** 'docs/FINAL_DELIVERY_ACCEPTANCE_V1.6.md'

این برنامه جایگزین ماتریس پوشش نیست؛ کارهای باقی‌مانده را به بسته‌های قابل تحویل و مدرک پذیرش تبدیل می‌کند. «در Git موجود است»، «CI موفق است» و «در محیط واقعی پذیرفته شده» سه وضعیت متفاوت‌اند.

## قواعد وضعیت

- **PASS:** مدرک معتبر و قابل بازتولید در مخزن یا محیط پذیرش ثبت شده است.
- **PARTIAL:** پیاده‌سازی پایه یا تست بخشی موجود است؛ معیار کامل هنوز اثبات نشده است.
- **BLOCKED:** به مجوز، داده، حساب، تصمیم مالک یا زیرساخت بیرونی نیاز دارد.
- **PENDING OWNER ACTION:** ابزار آماده است، اما اجرای تغییر مدیریتی/انتشار باید توسط مالک یا مدیر مجاز انجام شود.

## بسته‌های کاری و معیار بستن

| شناسه | بسته کاری | مالک لازم | وابستگی | مدرک لازم برای بستن | وضعیت فعلی |
|---|---|---|---|---|---|
| GH-01 | Required checks برای main | Repo Admin | CI و نام Jobهای پایدار | API شاخه با protected=true و تمام Required Contextها | PENDING OWNER ACTION |
| GH-02 | GitHub Release رسمی v1.6 | Repo Owner/Release Manager | Workflow دستی و تأیید انتشار | Tag v1.6، صفحه Release، تمام Assets و تأیید Hash پس از دانلود | PENDING OWNER ACTION |
| GH-03 | Dependabot alerts/security updates و dependency review | Repo Admin | فعال‌سازی Dependency Graph و تنظیمات Security مخزن | `.github/dependabot.yml` با برنامه هفتگی؛ SBOM/CycloneDX و `pip-audit` در `supply-chain.yml`؛ Workflow مستقل `dependency-review.yml` با Action ثابت‌شده و آستانه Moderate روی Pull Request؛ افزودن `dependency-review` به Required Checks script؛ اجرای `51371699445` شکست خورد و صریحاً گزارش کرد Dependency Graph مخزن فعال نیست | PARTIAL / PENDING OWNER ACTION — مدیر مخزن باید Dependency Graph، Dependabot alerts و security updates را فعال کند؛ سپس Workflow روی PR واقعی باید PASS شود |
| LIC-01 | حقوق انتشار فونت، تصویر، نمودار، متن و داده ثالث | Rights Holder / Repo Owner | موجودی کامل دارایی‌ها و منابع | جدول License/Attribution برای هر دارایی و تأیید کتبی موارد ابهام‌دار | BLOCKED |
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

## کارهایی که اکنون در مخزن آماده‌اند

1. روی SHA کد `05809ffe9f6d509b61437ba92b3a3ebb2e508b95ce266b4520dd8e42cc98554c`، Python CI #51414935583 با ۷/۷ Job، Clean OS #51414935684 با ۴/۴ Runner، Gitleaks #51414935501 و SBOM/`pip-audit` #51414935509 همگی موفق‌اند.
2. Dependency Review فقط برای Pull Requestهای مقصد `main` فعال است. اجرای آزمایشی روی Push برای تشخیص وضعیت تنظیمات در Run `51371699445` با پیام صریح `Dependency review is not supported on this repository. Please ensure that Dependency graph is enabled` شکست خورد؛ بنابراین Workflow به trigger استاندارد Pull Request محدود شد. تا فعال‌سازی Dependency Graph توسط Repo Admin و اجرای موفق روی PR، این کنترل PASS نیست.
3. Production API در Startup، Redis را به rediss:// دارای ACL username/password و PostgreSQL را به sslmode=verify-full محدود می‌کند.
4. اسکریپت Branch Protection در 'scripts/configure_main_branch_protection.ps1' آماده است؛ اجرای آن نیازمند مجوز Administration است.
5. اسکریپت محلی انتشار 'scripts/publish_release_v1_6.ps1' و Workflow دستی '.github/workflows/publish-release-v1.6.yml' آماده‌اند؛ هیچ‌کدام هنوز Release رسمی ایجاد نکرده‌اند.
6. بسته v1.6 در main شامل ۵۹ PDF/۵۰۰ صفحه، ۳۸ DOCX، ۲۱ PPTX و سه ZIP با Manifest/Checksum است.
7. فرمان تک‌حسگر `iot-integrity evaluate` اکنون با گزینه `--event-level` ارزیابی رخداد یک‌به‌یک را در کنار Point metrics انجام می‌دهد؛ زمان/شناسه رخداد کنترل می‌شود و Event F1، Detection Delay و False Alarms per Sensor-Hour در Report و Manifest ثبت می‌شوند. تست مثبت/منفی این قابلیت روی SHA `05809ffe9f6d509b61437ba92b3a3ebb2e508b95ce266b4520dd8e42cc98554c` در Python CI #51414935583 موفق است.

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

در SHA کد `05809ffe9f6d509b61437ba92b3a3ebb2e508b95ce266b4520dd8e42cc98554c`، Python CI برابر ۷/۷ Job، Clean OS برابر ۴/۴ Runner، Gitleaks و SBOM/`pip-audit` موفق شدند. تست‌های جدید CLI برای Point/Event-Level، کنترل شناسه رخداد، Manifest و Hash نیز در Python CI موفق‌اند. Synthetic Detector Benchmark #51414935538 و Robustness با تمام Validatorها موفق و Artifact #17698440504 آپلود شد. Commit بعدی `738c77aa28228db9eaa7b8a6f488d97d6534b57ff5192fdb8ee50e088455d394` فقط مستندات این نتایج را هماهنگ کرد؛ CI برای آن دوباره اجرا شده است. این شواهد کارهای داخل مخزن را می‌بندند؛ Branch Protection واقعی، انتشار GitHub Release، فعال‌سازی Dependency Graph، مجوزهای ثالث و پذیرش میدانی/Production همچنان نیازمند مالک و محیط واقعی‌اند.

