# سیاست مدیریت و به‌روزرسانی وابستگی‌ها

## هدف و دامنه

پیکربندی Dependabot در `.github/dependabot.yml` برای دو اکوسیستم موجود در مخزن فعال شده است: Python package manifests (pip) و GitHub Actions. پیکربندی به‌روزرسانی‌های عادی را به‌صورت هفتگی پیشنهاد می‌کند؛ هیچ ادغام خودکاری مجاز نشده است.

## زمان‌بندی

| اکوسیستم | مسیر | زمان |
|---|---|---|
| Python / pip | `/` | دوشنبه، ۰۴:۰۰، منطقه زمانی `Europe/Berlin` |
| GitHub Actions | `/` | دوشنبه، ۰۴:۱۵، منطقه زمانی `Europe/Berlin` |

به‌روزرسانی‌های Minor و Patch در گروه‌های مجزا تجمیع می‌شوند. Majorها جدا باقی می‌مانند تا سازگاری شکسته، تغییرات API و محدودیت‌های نسخه با بازبینی انسانی ارزیابی شوند. سقف PR باز برای pip برابر ۱۰ و برای GitHub Actions برابر ۵ است.

## فرایند پذیرش

هر PR وابستگی باید پیش از Merge بررسی شود:

1. یادداشت انتشار، CVEهای اعلام‌شده و تغییرات رفتاری نسخه بررسی شوند.
2. سازگاری محدودیت‌های `pyproject.toml` و نیازمندی‌های `requirements.txt` بررسی شود.
3. CI، آزمون API، Redis و PostgreSQL، پذیرش Windows/Ubuntu و ممیزی SBOM/CVE متناسب با دامنه تغییر موفق باشند.
4. در تغییرات Major یا تغییرات مؤثر بر قرارداد API/دیتابیس، آزمون رگرسیون و بازبینی دستی اضافه شود.

Dependabot فقط نسخه‌های قابل‌مدیریت در Manifestهای موجود را پیشنهاد می‌کند. مخزن در حال حاضر Lockfile جامع ندارد؛ بنابراین، وابستگی‌های Transitive نصب‌شده به‌طور مستقل توسط Workflow زنجیره تأمین، SBOM و `pip-audit` ممیزی می‌شوند. نتیجه ممیزی قبلی جایگزین ممیزی پس از هر تغییر جدید نیست.

## مواردی که این پیکربندی انجام نمی‌دهد

- PRها را خودکار Merge نمی‌کند.
- فعال‌بودن Dependabot alerts یا Dependabot security updates را اثبات نمی‌کند؛ این قابلیت‌ها باید در بخش **Settings → Code security and analysis** مخزن بررسی شوند.
- Branch protection یا Required status checks را فعال نمی‌کند؛ وضعیت فعلی شاخه `main` در زمان نگارش این سند محافظت اجباری را نشان نمی‌داد.
- جایگزین بررسی دستی Major updates، آزمون محیط Production، HIL یا ممیزی مجوز داده‌ها نیست.

## نتیجه نخستین چرخه Dependabot — ۲۱ دسامبر ۲۰۲۶

اولین چرخه، چهار PR واقعی ساخت و پس از بررسی Diff و شواهد CI، سه تغییر حفظ شد:

| PR | تغییر | تصمیم و شواهد |
|---|---|---|
| [#11](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/11) | actions/checkout از v7.0.0 به v7.0.1 | Merge؛ Python CI، پذیرش Windows/Ubuntu، Benchmark، Gitleaks و SBOM موفق |
| [#12](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/12) | actions/setup-python از v5 به v7 | Merge؛ CI کامل و اجرای واقعی انتشار v1.3، v1.4 و v1.5 با v7 موفق |
| [#13](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/13) | بازه pandas از کمتر از ۳ به کمتر از ۴ | ابتدا Merge، سپس Rollback؛ ممیزی فقط pandas 2.3.3 را نصب کرد و pandas 3.x را آزمایش نکرد، پس قید محافظه‌کارانه pandas>=2.1,<3 حفظ شد |
| [#14](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/pull/14) | بازه Redis از کمتر از ۷ به کمتر از ۹ | Merge؛ Redis 8.2.1 در SBOM نصب شد و Redis/API integration، CI، پذیرش سیستم‌عامل و pip-audit موفق بودند |

در ممیزی وابستگی پس از ارتقای Redis، ۷۲ مؤلفه CycloneDX، ۷۱ بسته ثالث و صفر رکورد آسیب‌پذیری شناخته‌شده ثبت شد. هیچ‌یک از PRها به‌صورت خودکار Merge نشدند. پس از پایان این چرخه، PR باز Dependabot باقی نماند.

## وضعیت تنظیمات مدیریتی GitHub

- شاخه main در آخرین بررسی API با protected=false گزارش شد؛ Required status checks و Branch protection هنوز فعال نیستند و برای فعال‌سازی به دسترسی مدیریتی مخزن نیاز است.
- فعال‌بودن Dependabot alerts و Dependabot security updates از طریق تنظیمات امنیتی مخزن تأیید نشده است؛ وجود .github/dependabot.yml به‌تنهایی این قابلیت‌ها را روشن نمی‌کند.
- ادغام خودکار PRها پیکربندی نشده است.
