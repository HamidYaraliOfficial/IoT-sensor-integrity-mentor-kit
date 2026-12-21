# ممیزی زنجیره تأمین نرم‌افزار

**Workflow:** [Software supply chain audit](../.github/workflows/supply-chain.yml)

## دامنه

این Workflow در Push، Pull Request، اجرای دستی و برنامه هفتگی اجرا می‌شود. در یک محیط مجازی جداگانه، بسته اصلی به‌صورت Wheel غیرEditable و Extraهای API، PostgreSQL، OIDC، Redis، ML کلاسیک و Dashboard نصب می‌شوند. Extra بسیار سنگین Deep Learning عمداً در این ممیزی runtime گنجانده نشده است؛ آن مؤلفه Workflow اعتبارسنجی CPU مستقل خود را دارد.

## خروجی‌ها

1. **CycloneDX 1.6 JSON SBOM:** از محیط نصب‌شده تولید می‌شود و Componentها، PURL، مجوز اعلام‌شده و ارتباط وابستگی‌ها را تا حد اطلاعات موجود در Metadata بسته‌ها ثبت می‌کند. بسته خود پروژه در SBOM حضور دارد.
2. **فهرست نسخه‌های دقیق وابستگی‌های ثالث:** از `pip freeze` همان محیط Runtime استخراج می‌شود. فقط توزیع محلی `iot-sensor-integrity` از فهرست ممیزی PyPI کنار گذاشته می‌شود، زیرا این پروژه در PyPI به‌عنوان توزیع عمومی منتشر نشده است؛ هیچ وابستگی ثالثی از فهرست حذف نمی‌شود.
3. **pip-audit JSON:** تمام نسخه‌های دقیق وابستگی‌های ثالث را با `--no-deps --disable-pip` مستقیماً از روی requirementهای Pin‌شده در برابر Python Packaging Advisory Database بررسی می‌کند؛ Resolve یا نصب ثانویه انجام نمی‌شود. وجود آسیب‌پذیری شناخته‌شده یا وابستگی نامعتبر باعث شکست Job می‌شود.
4. **pip check:** سازگاری نیازمندی‌های نصب‌شده را پیش از ممیزی کنترل می‌کند.

## اصلاح آسیب‌پذیری FileLock

اولین ممیزی کامل، نسخه `filelock 3.32.7` را با ۴۰ رکورد شناخته‌شده آسیب‌پذیری در یک بسته گزارش کرد. محدودیت مستقیم پروژه به `filelock>=4.7.0,<5` ارتقا یافت؛ آزمون‌های Python، API، Redis/PostgreSQL، Windows/Ubuntu و چندفرایندی رجیستری پس از ارتقا موفق شدند. اجرای نهایی [SBOM + pip-audit #50690503754](https://github.com/HamidYaraliOfficial/IoT-sensor-integrity-mentor-kit/actions/runs/50690503754) نسخه `filelock 4.7.0` را نصب کرد و **۷۲ مؤلفه SBOM، ۷۱ وابستگی ثالث و صفر آسیب‌پذیری شناخته‌شده** ثبت کرد.

## بازتولید محلی

Linux/macOS:

```bash
python3.12 -m venv .venv-audit
source .venv-audit/bin/activate
python -m pip install --upgrade pip
python -m pip install ".[api,database,auth-user,auth-distributed,ml,dashboard]"
python -m pip check
python -m pip install cyclonedx-bom==9.0.2 pip-audit==2.10.1
mkdir -p artifacts/supply-chain
python -m pip freeze --local > artifacts/supply-chain/runtime-requirements.all.txt
```

سپس از خروجی Freeze فقط توزیع محلی پروژه (`iot-sensor-integrity @ file://...` یا در صورت وجود `iot-sensor-integrity==version`) را حذف کنید. هیچ URL وابستگی ثالثی پذیرفته نمی‌شود و همه خطوط باقی‌مانده باید دقیقاً به شکل `name==version` باشند:

```bash
cyclonedx-py environment .venv-audit --pyproject pyproject.toml --spec-version 1.6 --output-format JSON --output-file artifacts/supply-chain/iot-sensor-integrity.cdx.json --output-reproducible
pip-audit --no-deps --disable-pip --requirement artifacts/supply-chain/runtime-requirements.txt --strict --format json --output artifacts/supply-chain/pip-audit.json
```

## به‌روزرسانی خودکار وابستگی‌ها

فایل [`.github/dependabot.yml`](../.github/dependabot.yml) به‌روزرسانی هفتگی دو اکوسیستم را تعریف می‌کند:

- **pip** در ریشه مخزن، دوشنبه‌ها ساعت ۰۴:۰۰ به وقت `Europe/Berlin`.
- **GitHub Actions** در ریشه مخزن، دوشنبه‌ها ساعت ۰۴:۱۵ به وقت `Europe/Berlin`.

به‌روزرسانی‌های Minor و Patch در گروه‌های جداگانه تجمیع می‌شوند؛ Majorها به‌صورت PR مستقل باقی می‌مانند تا تغییرات ناسازگار و بازه‌های نسخه در `pyproject.toml` آگاهانه بازبینی شوند. هیچ PR وابستگی به‌صورت خودکار Merge نمی‌شود.

### معیار بازبینی PR

1. یادداشت انتشار و تغییرات امنیتی بسته/Action بررسی شود.
2. محدودیت‌های نسخه و سازگاری Python 3.11/3.12 بررسی شوند.
3. CI، آزمون API/Redis/PostgreSQL، پذیرش Windows/Ubuntu و ممیزی SBOM/CVE متناسب با تغییر اجرا شوند.
4. برای تغییرات Major، تغییرات API و Migrationها بازبینی دستی و آزمون رگرسیون افزوده شود.

این تنظیم، به‌روزرسانی Manifestهای موجود را زمان‌بندی می‌کند؛ چون مخزن Lockfile کامل ندارد، Dependabot به‌تنهایی همه نسخه‌های Transitive محیط نصب‌شده را مدیریت نمی‌کند. ممیزی SBOM و `pip-audit` همچنان کنترل نسخه‌های دقیق Runtime را بر عهده دارد. همچنین ایجاد این فایل به‌معنای فعال‌بودن Dependabot security alerts/security updates یا Branch protection نیست؛ آن تنظیمات باید در تنظیمات امنیتی/مدیریتی GitHub مخزن بررسی و فعال شوند. نخستین اجرای زمان‌بندی‌شده پس از اضافه‌شدن پیکربندی هنوز در این گزارش به‌عنوان شاهد موفق ثبت نشده است.

## محدودیت

این SBOM مربوط به مجموعه Extraهای نصب‌شده در Workflow است؛ فهرست کامل اجزای اختیاری/سیستم‌عامل، Container base image، ابزارهای مستقل و زنجیره ساخت Release را ادعا نمی‌کند. توزیع محلی پروژه در SBOM موجود است، اما چون در PyPI منتشر نشده، ممیزی CVE مبتنی بر PyPI برای خود آن قابل انجام نیست؛ ممیزی، تمام وابستگی‌های ثالث دقیقاً Pin‌شده را در بر می‌گیرد. SBOM به‌تنهایی اثبات امنیت، عدم وجود آسیب‌پذیری روز صفر، provenance کامل یا امضای Artifact نیست.

نسخه ابزارها در Workflow صریح و ثابت شده‌اند تا تغییر ناخواسته در ابزار تولید SBOM یا ممیزی وارد Pipeline نشود.
