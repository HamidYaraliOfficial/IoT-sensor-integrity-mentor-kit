# ممیزی زنجیره تأمین نرم‌افزار

**Workflow:** [Software supply chain audit](../.github/workflows/supply-chain.yml)

## دامنه

این Workflow در Push، Pull Request، اجرای دستی و برنامه هفتگی اجرا می‌شود. در یک محیط مجازی جداگانه، بسته اصلی و Extraهای API، PostgreSQL، OIDC، Redis، ML کلاسیک و Dashboard نصب می‌شوند. Extra بسیار سنگین Deep Learning عمداً در این ممیزی runtime گنجانده نشده است؛ آن مؤلفه Workflow اعتبارسنجی CPU مستقل خود را دارد.

## خروجی‌ها

1. **CycloneDX 1.6 JSON SBOM:** از محیط نصب‌شده تولید می‌شود و نسخه، PURL، مجوز اعلام‌شده و ارتباط وابستگی‌ها را تا حد اطلاعات موجود در Metadata بسته‌ها ثبت می‌کند.
2. **pip-audit JSON:** محیط runtime نصب‌شده را در برابر Python Packaging Advisory Database بررسی می‌کند. وجود آسیب‌پذیری شناخته‌شده باعث شکست Job می‌شود؛ گزارش حتی در صورت شکست نیز برای بررسی قابل بارگیری می‌ماند.
3. **pip check:** سازگاری نیازمندی‌های نصب‌شده را قبل از تولید گزارش کنترل می‌کند.

## بازتولید محلی

Linux/macOS:

```bash
python3.12 -m venv .venv-audit
source .venv-audit/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[api,database,auth-user,auth-distributed,ml,dashboard]"
python -m pip check
python -m pip install cyclonedx-bom==9.0.2 pip-audit==2.10.1
mkdir -p artifacts/supply-chain
cyclonedx-py environment . --pyproject pyproject.toml --spec-version 1.6 --output-format JSON --output-file artifacts/supply-chain/iot-sensor-integrity.cdx.json --output-reproducible
pip-audit --strict --format json --output artifacts/supply-chain/pip-audit.json
```

## محدودیت

این SBOM مربوط به مجموعه Extraهای نصب‌شده در Workflow است؛ فهرست کامل اجزای اختیاری/سیستم‌عامل، Container base image، ابزارهای مستقل و زنجیره ساخت Release را ادعا نمی‌کند. SBOM به‌تنهایی اثبات امنیت، عدم وجود آسیب‌پذیری روز صفر، provenance کامل یا امضای Artifact نیست. نتایج pip-audit نیز فقط آسیب‌پذیری‌های شناخته‌شده و قابل تطبیق با پایگاه داده در زمان اجرا را پوشش می‌دهند.

نسخه ابزارها در Workflow صریح و ثابت شده‌اند تا تغییر ناخواسته در ابزار تولید SBOM یا ممیزی وارد Pipeline نشود.
