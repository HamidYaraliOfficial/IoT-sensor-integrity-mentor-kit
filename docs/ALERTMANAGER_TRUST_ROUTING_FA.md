<div dir="rtl" align="right">

# راهنمای Alertmanager امن برای Trust Calibration

**فایل نمونه:** `alertmanager/alertmanager.yml.example`  
**اعتبارسنجی مستقل:** `amtool check-config` با Alertmanager `v0.35.1`  
**Workflow:** `.github/workflows/alertmanager-config.yml`

## ۱. محدوده و رفتار پیش‌فرض

این Template فقط Alertهای مشخص Trust Calibration را به Webhook می‌فرستد:

- Snapshot مفقود یا کهنه.
- نمونه/Support ناکافی.
- Drift کلی.
- افت Brier، Log-Loss و ECE.
- افزایش False-Accept Rate.
- افت Trusted Recall.
- خرابی Refresh در Prometheus Exporter.

Route ریشه به Receiver خنثی `discard-unmatched` وصل است؛ بنابراین Alertهای غیرمرتبط به Webhook Trust Calibration ارسال نمی‌شوند. Child route فقط نام‌های صریح `IotTrustCalibration...` با Severity ثابت `warning` را می‌پذیرد. Grouping بر اساس `alertname` و `severity` است و هیچ شناسه حسگر، Window، Policy یا Fingerprint وارد Group Key نمی‌شود.

هیچ Rule یا Route اقدام خودکاری روی حسگر، مدل یا Policy انجام نمی‌دهد. Alert فقط افت Metric یا مشکل مسیر پایش را نشان می‌دهد و اثبات حمله/خرابی فیزیکی نیست.

## ۲. Secret فایل URL

Alertmanager به‌جای نگهداری URL یا Token در YAML، از `url_file` استفاده می‌کند. مسیر پیش‌فرض Template:

```text
/run/secrets/iot_trust_alert_webhook_url
```

این فایل باید توسط Secret Manager یا Orchestrator محیط مقصد به‌صورت read-only mount شود. محتوای فایل یک URL کامل HTTPS متعلق به Webhook تأییدشده است؛ URL و Token آن را در Git، Docker image، فایل نمونه یا Log قرار ندهید. دسترسی فایل را محدود کنید (برای نمونه مالک سرویس و mode برابر 0400) و دسترسی مسیر والد نیز محدود باشد.

نمونه قرارداد mount، مستقل از ابزار استقرار:

```text
Host Secret Store
    └── iot_trust_alert_webhook_url
            └── mounted read-only at /run/secrets/iot_trust_alert_webhook_url
```

برای چرخش، فایل Secret را از منبع امن جایگزین کنید و پس از تأیید دسترسی فایل، پیکربندی Alertmanager را Reload کنید. مقدار Secret را در خط فرمان یا Shell History وارد نکنید.

## ۳. TLS و CA

در Template:

- Redirect HTTP غیرفعال است.
- `insecure_skip_verify: false` صریح است؛ اعتبارسنجی Certificate خاموش نمی‌شود.
- حداقل نسخه TLS برابر `TLS12` است.
- اگر Webhook از CA خصوصی استفاده می‌کند، CA را جداگانه read-only mount و `ca_file` را در YAML فعال کنید.
- اگر Receiver احراز هویت Mutual TLS می‌خواهد، فایل Client Certificate و Private Key را از Secret Store mount و هر دو گزینه `cert_file` و `key_file` را با هم فعال کنید. کلید خصوصی نباید وارد مخزن شود.

`url_file` و `url` در Alertmanager متقابلاً انحصاری‌اند؛ Template فقط `url_file` دارد. TLS رمزنگاری و اعتبارسنجی Server را فراهم می‌کند، اما صحت/صلاحیت خود Webhook یا رفتار API مقصد را تضمین نمی‌کند.

## ۴. Grouping، Retry و Inhibition

پیکربندی نمونه:

- `group_wait=30s`، `group_interval=5m`، `repeat_interval=4h`.
- `timeout=10s` و حداکثر ۲۰ Alert در هر Webhook request.
- `send_resolved=false` در Template فعلی، اعلان Resolved را به Receiver نمی‌فرستد؛ اگر مقصد به پیام Resolve نیاز دارد، پس از تأیید قرارداد API و آزمون end-to-end می‌توان آن را به‌صورت آگاهانه فعال کرد.
- Redirectها دنبال نمی‌شوند تا Endpoint نتواند درخواست را به مقصد دیگری هدایت کند.
- هیچ `inhibit_rules` عمومی تعریف نشده است؛ به‌خصوص Alert کمبود نمونه یا False-Accept نباید با یک هشدار Drift کلی پنهان شود.

Alertmanager ارسال ناموفق را طبق Retry/Notification Policy خودش مدیریت می‌کند؛ Receiver باید در برابر POST تکراری idempotent باشد. این Template جایگزین تست تحویل end-to-end، DLQ، تأیید انسانی یا مانیتورینگ خود Alertmanager نیست.

## ۵. اعتبارسنجی

در این مخزن دو سطح کنترل وجود دارد:

1. تست Python، YAML، Route، Matcherها، Grouping، Receiver خنثی، URL file، TLS و نبود Secret واقعی را بررسی می‌کند.
2. Workflow مستقل با Image نسخه‌دار `prom/alertmanager:v0.35.1` و `amtool check-config` در UTF-8 strict mode فایل را Parse/Validate می‌کند. برای تست، Workflow یک URL غیرقابل‌مسیریابی از دامنه رزروشده `.invalid` را در فایل موقت Secret قرار می‌دهد؛ هیچ درخواست شبکه‌ای به Webhook ارسال نمی‌شود.

اجرای دستی:

```bash
amtool check-config alertmanager/alertmanager.yml.example --enable-feature=utf8-strict-mode
```

برای استفاده عملی، ابتدا مسیر Secret/CA و Route را با محیط مقصد هماهنگ کنید؛ سپس فایل را در Alertmanager با `--config.file` بارگذاری کنید. پیکربندی Alertmanager را با `SIGHUP` یا POST به `/-/reload` می‌توان Reload کرد. در صورت نامعتبر بودن Config، Alertmanager پیکربندی جدید را اعمال نمی‌کند.

## ۶. مواردی که هنوز نیازمند محیط مقصدند

این مخزن هیچ Webhook واقعی، Token، CA، Client Certificate، Receiver یا SLO عملیاتی شما را ندارد. موارد زیر باید خارج از Git و توسط مالک سرویس تکمیل شوند:

- ایجاد Webhook و Secret آن در Secret Manager.
- CA/Client Certificate واقعی و چرخش آن.
- TLS termination، Firewall/Network Policy و دسترسی فقط از Alertmanager.
- Alertmanager HA، persistence، notification log، silences و audit.
- تأیید SLO، Notification receiver، grouping، repeat interval و On-call escalation.
- تست end-to-end ارسال/دریافت و رفتار retry/duplicate با Receiver واقعی.

</div>
