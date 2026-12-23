<div dir="rtl" align="right">

# راهنمای عملیاتی چرخش و ابطال کلید دستگاه

**پروژه:** IoT Sensor Integrity Mentor Kit  
**مسیر پیاده‌سازی:** `src/iot_sensor_integrity/security/auth.py`  
**کلاس:** `DeviceKeyStore`  
**متد Reload:** `reload_from_environment()`

## ۱. دامنه و مرز قابلیت

مخزن از کلیدهای مستقل برای هر `device_id` و چند `key_id` برای هر دستگاه پشتیبانی می‌کند. Secret از یکی از دو منبع زیر خوانده می‌شود:

- متغیر `IOT_DEVICE_KEYS_JSON` برای نمونه محلی.
- فایل UTF-8 معرفی‌شده با `IOT_DEVICE_KEYS_JSON_FILE` برای استقرار فایل‌محور.

متد `DeviceKeyStore.reload_from_environment()` کل پیکربندی را دوباره می‌خواند، همه Secretها را اعتبارسنجی می‌کند و فقط پس از موفقیت، Mapping فعال را به‌صورت اتمیک جایگزین می‌کند. اگر خواندن یا اعتبارسنجی شکست بخورد، Mapping قبلی حفظ می‌شود.

**مرز Endpoint مدیریتی:** مسیر `POST /api/v1/admin/device-keys/reload` اکنون برای Reload کلید در همان پردازه API پیاده‌سازی شده است. این مسیر به Access Token معتبر OIDC، یکی از Roleهای تعیین‌شده در `IOT_OIDC_KEY_ROTATION_ROLES` (پیش‌فرض `administrator`) و Scope دقیق `device-keys:rotate` نیاز دارد. قبل از Reload، رخداد intent در `system_logs` ثبت می‌شود و پس از موفقیت/شکست نیز رویداد نتیجه نوشته می‌شود. در صورت خرابی Audit Store، عملیات آغاز نمی‌شود یا نتیجه با خطای قابل‌ردیابی برمی‌گردد.

این Endpoint **فقط Worker/پردازه‌ای را Reload می‌کند که درخواست را دریافت کرده است** و خودش fan-out ندارد. برای اجرای ترتیبی عملیات روی چند پردازه، فرمان اپراتوری `iot-integrity-reload-device-keys` فهرست صریح URLهای مستقیم Workerها را می‌گیرد و به هرکدام جداگانه درخواست می‌فرستد؛ بنابراین یک URL مربوط به Load Balancer جای فهرست مستقیم پردازه‌ها را نمی‌گیرد. این CLI هم Service Discovery، watcher، Signal Handler، rollback توزیع‌شده، KMS/Vault/HSM یا ابطال مرکزی چندمیزبانه فراهم نمی‌کند. Endpoint را پشت TLS و شبکه مدیریتی محدود قرار دهید و در معرض اینترنت عمومی نگذارید.

## ۲. پیش‌نیازهای امنیتی

- برای هر دستگاه Secret تصادفی مستقل با حداقل ۳۲ بایت داشته باشید.
- Secret را در Git، Issue، Pull Request، Log، Screenshot یا فرمانی که در Shell History ثبت می‌شود قرار ندهید.
- فایل Secret باید خارج از مخزن، فقط‌خواندنی برای فرایند API و با دسترسی محدود سیستم‌عامل باشد.
- در Linux، مالک فایل و مجوز خواندن را بررسی کنید؛ برای نمونه، فایل مختص سرویس می‌تواند با مجوز `0600` و مالک سرویس نگهداری شود.
- قبل از تغییر، نسخه پشتیبان رمزگذاری‌شده و کنترل‌شده از فایل فعلی تهیه کنید.
- ساعت دستگاه‌ها و سرورها باید با NTP همگام باشند.
- برای هر تغییر، شناسه Change، اپراتور، زمان، دستگاه‌های تحت‌تأثیر و نتیجه را در سامانه عملیاتی ثبت کنید؛ خود متد Reload این Audit مدیریتی را ایجاد نمی‌کند.

## ۳. ساختار فایل کلید

نمونه ساختاری زیر فقط Placeholder است و Secret واقعی نیست:

```json
{
  "sensor-01": {
    "key-v1": "REPLACE_WITH_RANDOM_SECRET_32_BYTES_OR_MORE"
  },
  "sensor-02": {
    "key-v3": "REPLACE_WITH_ANOTHER_RANDOM_SECRET_32_BYTES_OR_MORE"
  }
}
```

هر دستگاه می‌تواند چند نسخه کلید داشته باشد. در مرحله مهاجرت، دو `key_id` هم‌زمان برای یک دستگاه نگهداری می‌شوند؛ پس از انتقال دستگاه، نسخه قدیمی حذف می‌شود.

برای تولید Secret تصادفی از مولد رمزنگاری‌شده استفاده کنید؛ مقدار تولیدشده باید در Secret Manager یا کانال امن مورد تأیید سازمان منتقل شود:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

خروجی این دستور را در Ticket، Log یا Shell History ذخیره نکنید.

## ۴. انتشار اتمیک فایل

فایل جدید را ابتدا در همان فایل‌سیستم و در مسیر موقت بسازید، محتوای JSON را کامل بنویسید، مجوز و مالک آن را اعمال و سپس با عملیات اتمیک جایگزین کنید. نمونه مفهومی در Linux:

```bash
# Write the new JSON to a protected temporary file in the same directory.
umask 077
# Populate the temporary file using an approved secret-delivery mechanism.
# Validate JSON and permissions before replacement.
install -m 600 -o iot-api -g iot-api /secure/staging/device-keys.json \
  /run/secrets/device-keys.json.next
mv -f /run/secrets/device-keys.json.next /run/secrets/device-keys.json
```

در محیط‌هایی که Secret توسط Kubernetes، Docker Secrets یا یک Secret Manager mount می‌شود، از روش رسمی همان پلتفرم استفاده کنید و فایل mount‌شده را مستقیماً دست‌کاری نکنید. بعضی Volumeها با Symlink یا مکانیزم Projection مدیریت می‌شوند.

## ۵. چرخش عادی مرحله‌ای

### فرمان هماهنگ‌سازی چند Worker

برای اجرای یکسان عملیات روی چند پردازه API، ابزار `iot-integrity-reload-device-keys` اضافه شده است. این ابزار از Endpoint مدیریتی موجود استفاده می‌کند و جایگزین کنترلر داخل API یا Service Discovery نیست؛ اپراتور باید فهرست کامل و به‌روز Workerها را از سامانه استقرار دریافت کند.

1. متغیر `IOT_DEVICE_KEY_RELOAD_WORKER_URLS_JSON` را با آرایه JSON از URL مستقیم هر Worker تنظیم کنید؛ مسیر هر URL باید دقیقاً `/api/v1/admin/device-keys/reload` باشد. URL مربوط به Load Balancer، query string، fragment و user-info پذیرفته نمی‌شود.
2. برای مقصدهای غیرمحلی HTTPS الزامی است. برای CA داخلی از `IOT_DEVICE_KEY_RELOAD_CA_BUNDLE` استفاده کنید؛ timeout هر Worker با `IOT_DEVICE_KEY_RELOAD_TIMEOUT_SECONDS` تنظیم می‌شود.
3. متغیر `IOT_DEVICE_KEY_RELOAD_BEARER_TOKEN` را از Secret Store به محیط فرایند اپراتور تزریق کنید. این Token باید همان Role مجاز و Scope دقیق `device-keys:rotate` را داشته باشد؛ Token در آرگومان CLI، خروجی یا گزارش ذخیره نمی‌شود.
4. ابتدا `iot-integrity-reload-device-keys --dry-run` را اجرا کنید. در این حالت فقط ساختار و مقصدها اعتبارسنجی می‌شوند و هیچ درخواست شبکه‌ای ارسال نمی‌شود.
5. سپس `iot-integrity-reload-device-keys` را اجرا کنید. ابزار درخواست‌ها را ترتیبی می‌فرستد، تمام مقصدها را حتی پس از شکست یک Worker بررسی می‌کند و فقط پاسخ دارای `status=reloaded`، `scope=this_api_process` و `request_id` را موفق می‌شمارد.

کد خروجی صفر یعنی همه Workerهای فهرست‌شده تأیید شده‌اند؛ خروجی یک یعنی حداقل یک Worker Reload نشده یا پاسخ قابل‌تأیید نداده است؛ خروجی دو یعنی پیکربندی ورودی نامعتبر است. در حالت شکست جزئی، برخی Workerها ممکن است قبلاً Reload شده باشند؛ این ابزار rollback خودکار انجام نمی‌دهد و اپراتور باید نتیجهٔ هر Worker را بررسی و عملیات را تا تکمیل/بازیابی دنبال کند. سقف فهرست ۱۲۸ مقصد است.

### مرحله A — آماده‌سازی نسخه جدید

1. برای دستگاه هدف، یک Secret تازه و `key_id` جدید بسازید.
2. نسخه قدیمی را حذف نکنید؛ ابتدا هر دو نسخه را در فایل Secret قرار دهید.
3. فایل جدید را اعتبارسنجی و اتمیک منتشر کنید.
4. در استقرار چندپردازه، پس از `--dry-run` از فرمان `iot-integrity-reload-device-keys` با فهرست مستقیم تمام Workerها استفاده کنید؛ اگر مقصد مستقیم در دسترس نیست، Restart چرخشی orchestrator را اجرا کنید.
5. برای تک‌تک Workerها باید `status=reloaded` و `scope=this_api_process` همراه Request ID تأیید شود؛ گزارش موفق Load Balancer جای تأیید Workerها را نمی‌گیرد.
6. با یک درخواست امضاشده آزمایشی، استفاده از Key ID جدید را بررسی کنید.

نمونه فراخوانی در کد کنترل عملیاتیِ درون همان پردازه:

```python
# Only from a trusted in-process control hook.
app.state.key_store.reload_from_environment()
```

این فراخوانی درون‌پردازه‌ای است. معادل HTTP آن `POST /api/v1/admin/device-keys/reload` است و فقط پس از اعتبارسنجی OIDC، Role و Scope و ثبت Audit اجرا می‌شود. این Endpoint از راه دور به همه Workerها fan-out نمی‌کند.

### مرحله B — مهاجرت دستگاه

1. دستگاه یا Gateway را به نسخه جدید Secret منتقل کنید.
2. درخواست‌های موفق را بر اساس `device_id` و `key_id` ثبت و پایش کنید؛ Secret و HMAC را Log نکنید.
3. اطمینان حاصل کنید دستگاه‌های موردنظر دیگر از نسخه قدیمی استفاده نمی‌کنند.
4. برای دستگاه‌های آفلاین یا غیرقابل‌دسترس، دوره سازگاری و تصمیم عدم دسترسی را مستند کنید.

### مرحله C — ابطال نسخه قدیمی

1. نسخه قدیمی را از فایل Secret حذف کنید.
2. فایل را با روش اتمیک منتشر کنید.
3. همه Workerها را با `iot-integrity-reload-device-keys` و فهرست مستقیم مقصدها Reload کنید یا به‌صورت چرخشی Restart کنید؛ گزارش باید موفقیت هر پردازه را جداگانه نشان دهد.
4. ارسال درخواست جدید با Key ID قدیمی باید با خطای احراز هویت رد شود.
5. ارسال درخواست با Key ID جدید باید همچنان موفق باشد.
6. نتیجه را با Change ID، زمان، تعداد Workerهای Refresh‌شده و نتیجه آزمون ثبت کنید.

تا زمانی که همه Workerها نسخه جدید را بارگذاری نکرده‌اند، ابطال در سطح کل سرویس کامل محسوب نمی‌شود.

## ۶. ابطال اضطراری در صورت افشای Secret

1. دستگاه و Key ID مشکوک را از دامنه حادثه مشخص کنید.
2. Secret افشاشده را از فایل منبع حذف و فایل جایگزین را اتمیک منتشر کنید.
3. تمام Workerها را با فهرست مستقیم و فرمان هماهنگ‌سازی Reload یا به‌صورت چرخشی Restart کنید؛ زمان و نتیجه هر پردازه را ثبت کنید.
4. درخواست‌های دارای Key ID افشاشده را با آزمون منفی کنترل کنید.
5. رخدادهای `security.credential_management` با reasonهای `device_key_reload_requested`، `device_key_reload_succeeded` و `device_key_reload_failed` را در `system_logs` برای هر پردازه بررسی کنید.
6. برای دستگاه سالم، Secret و Key ID تازه خارج از کانال آلوده توزیع کنید.
7. Audit، Logهای امنیتی، سیستم مدیریت رخداد و منبع احتمالی افشا را بررسی کنید.

اگر هنوز Workerی نسخه قبلی را در حافظه دارد، حذف فایل به‌تنهایی آن کلید را از حافظه آن پردازه خارج نمی‌کند. تا تأیید Refresh همه Workerها، حادثه را بسته اعلام نکنید.

## ۷. شکست Reload و بازیابی

| وضعیت | رفتار مورد انتظار | اقدام |
|---|---|---|
| JSON نامعتبر | Reload شکست می‌خورد و کلیدهای قبلی حفظ می‌شوند | فایل را اصلاح و دوباره اعتبارسنجی کنید |
| Secret کوتاه‌تر از ۳۲ بایت | Reload رد می‌شود | Secret جدید تولید کنید |
| فایل در دسترس نیست | Reload با خطای امن شکست می‌خورد | Mount، مالکیت و مجوز را بررسی کنید |
| یک Worker Refresh نشده | آن Worker ممکن است هنوز کلید قبلی را بپذیرد | وضعیت تمام پردازه‌ها را بررسی و Restart کنید |
| حذف Key ID در فایل ولی Reload ناموفق | ابطال در حافظه اعمال نشده است | نتیجه را Failed نگه دارید؛ فایل را اصلاح و Reload را تکرار کنید |
| Redis در دسترس نیست | درخواست احراز هویت‌شده با Replay Guard توزیع‌شده رد می‌شود | Redis را بازیابی کنید؛ به Memory Guard ناامن fallback نکنید |

## ۸. آزمون‌های کد

دو آزمون زیر رفتار Key Store را بررسی می‌کنند:

- `test_device_key_store_rotates_and_revokes_keys_after_atomic_reload`: پذیرش هم‌زمان دو نسخه، انتقال به Key ID جدید و رد نسخه حذف‌شده.
- `test_device_key_store_keeps_active_keys_when_rotation_source_is_invalid`: حفظ کامل کلیدهای فعال در صورت نامعتبر بودن پیکربندی جدید.
- `tests/integration/test_oidc_api.py`: مجوز Role/Scope، Reload موفق همان پردازه، شکست امن در پیکربندی نامعتبر و توقف عملیات در صورت خرابی Audit Store.

برای اجرای محلی:

```bash
pytest -q tests/test_auth.py
ruff check src tests
```

آزمون‌ها رفتار ماژول Key Store را بررسی می‌کنند؛ به‌تنهایی هماهنگی چند ماشین، استقرار Secret Manager، سخت‌سازی Redis یا امنیت Gateway واقعی را اثبات نمی‌کنند.

## ۹. معیار تکمیل عملیات

عملیات تنها زمانی Complete است که:

- فایل جدید خارج از Git و با مجوز محدود منتشر شده باشد.
- تمام Workerها نسخه یکسان و مورد انتظار کلیدها را بارگذاری کرده باشند.
- درخواست با Key ID جدید پذیرفته شود.
- درخواست با Key ID حذف‌شده رد شود.
- هیچ Secret در Log یا Artifact عملیاتی ثبت نشده باشد.
- Change/Audit شامل شناسه اپراتور، زمان، دامنه اثر و نتیجه باشد.
- محدودیت‌های استقرار چندمیزبانه و هر Worker غیرقابل‌دسترس به‌صراحت ثبت شده باشند.

</div>
