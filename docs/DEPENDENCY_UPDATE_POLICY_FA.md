# سیاست مدیریت و به‌روزرسانی وابستگی‌ها

## هدف و دامنه

پیکربندی Dependabot در `.github/dependabot.yml` برای دو اکوسیستم موجود در مخزن فعال شده است: Python package manifests (pip) و GitHub Actions. پیکربندی به‌روزرسانی‌های عادی را به‌صورت هفتگی پیشنهاد می‌کند؛ هیچ ادغام خودکاری مجاز نشده است.

## زمان‌بندی

| اکوسیستم | مسیر | زمان |
|---|---|---|
| Python / pip | `/` و `/docs/releases/*/source` (شامل چهار نسخه ۱٫۳ تا ۱٫۶) | دوشنبه، ۰۴:۰۰، منطقه زمانی `Europe/Berlin` |
| GitHub Actions | `/` | دوشنبه، ۰۴:۱۵، منطقه زمانی `Europe/Berlin` |

به‌روزرسانی‌های Minor و Patch بر اساس نام وابستگی در مسیرهای مشترک گروه‌بندی می‌شوند؛ مسیرهای دارای قید نسخه ناسازگار جداگانه باقی می‌مانند. Majorها جدا باقی می‌مانند تا سازگاری شکسته، تغییرات API و محدودیت‌های نسخه با بازبینی انسانی ارزیابی شوند. سقف PR باز برای pip برابر ۱۰ و برای GitHub Actions برابر ۵ است.

## تفکیک وابستگی‌های اجرایی و ابزارهای ساخت اسناد

- وابستگی‌های برنامه در `pyproject.toml` و گروه‌های اختیاری آن تعریف می‌شوند و ممیزی Runtime را تشکیل می‌دهند.
- فایل‌های `docs/releases/v*/source/requirements-dev.txt` فقط برای ساخت و کنترل اسناد انتشار استفاده می‌شوند؛ این‌ها وابستگی‌های محیط توسعه/ساخت هستند و جزو Runtime برنامه نیستند.
- پسوند `-dev` عمدی است: GitHub برای Manifestهای pip، فایل requirements با نام حاوی `dev` یا `test` را در Dependency Graph در Scope توسعه طبقه‌بندی می‌کند؛ فایل بدون این نشانه به‌طور پیش‌فرض Runtime در نظر گرفته می‌شود.
- Job `dependency-review` در `dependency-review.yml` همچنان روی آسیب‌پذیری Moderate یا بالاتر در Scope اجرایی سخت‌گیر است. Job جداگانه `development-dependency-review` نیز Scope توسعه را با `warn-only: true` بررسی می‌کند؛ بنابراین یافته‌های توسعه در لاگ به‌شکل هشدار دیده می‌شوند و با موفقیت Job پنهان نمی‌شوند، اما صرفاً به‌دلیل ابزار ساخت اسناد، PRهای بدون تغییر Runtime را متوقف نمی‌کنند. این یافته‌ها در Dependency Graph، Dependabot و ممیزی‌های SBOM نیز قابل مشاهده می‌مانند.
- این طبقه‌بندی راه دورزدن بررسی نیست: اگر بسته‌ای به کد برنامه منتقل شد، باید در `pyproject.toml` ثبت و در ممیزی Runtime ارزیابی شود.

## فرایند پذیرش

هر PR وابستگی باید پیش از Merge بررسی شود:

1. یادداشت انتشار، CVEهای اعلام‌شده و تغییرات رفتاری نسخه بررسی شوند.
2. سازگاری محدودیت‌های `pyproject.toml` و Manifestهای ساخت اسناد در `docs/releases/v*/source/requirements-dev.txt` بررسی شود.
3. CI، آزمون API، Redis و PostgreSQL، پذیرش Windows/Ubuntu و ممیزی SBOM/CVE متناسب با دامنه تغییر موفق باشند.
4. در تغییرات Major یا تغییرات مؤثر بر قرارداد API/دیتابیس، آزمون رگرسیون و بازبینی دستی اضافه شود.

Dependabot فقط نسخه‌های قابل‌مدیریت در Manifestهای موجود را پیشنهاد می‌کند. مخزن در حال حاضر Lockfile جامع ندارد؛ بنابراین، وابستگی‌های Transitive نصب‌شده به‌طور مستقل توسط Workflow زنجیره تأمین، SBOM و `pip-audit` ممیزی می‌شوند. نتیجه ممیزی قبلی جایگزین ممیزی پس از هر تغییر جدید نیست.

## مواردی که این پیکربندی انجام نمی‌دهد

- PRها را خودکار Merge نمی‌کند.
- فعال‌بودن Dependabot alerts یا Dependabot security updates را اثبات نمی‌کند؛ این قابلیت‌ها باید در بخش **Settings → Code security and analysis** مخزن بررسی شوند.
- Branch protection یا Required status checks را تغییر نمی‌دهد. وضعیت زنده و اقدام مالک در بخش «وضعیت تنظیمات مدیریتی GitHub» و راهنمای `docs/GITHUB_ONLY_FINALIZATION_GUIDE_FA.md` ثبت شده است.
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

- شاخه `main` اکنون `protected=true` است، اما Branch Protection هنوز کامل نیست: ۱۲ Required Check از ۱۳ مورد ثبت شده و `windows-latest / Python 3.11` جا افتاده است؛ مقدار enforcement برابر `non_admins` است و مالک باید **Do not allow bypassing the above settings** را فعال کند.
- فعال‌بودن Dependabot alerts و Dependabot security updates از طریق تنظیمات امنیتی مخزن تأیید نشده است؛ وجود .github/dependabot.yml به‌تنهایی این قابلیت‌ها را روشن نمی‌کند.
- ادغام خودکار PRها پیکربندی نشده است.
