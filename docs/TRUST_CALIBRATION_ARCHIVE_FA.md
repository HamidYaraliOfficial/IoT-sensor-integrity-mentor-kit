<div dir="rtl" align="right">

# آرشیو، Verify و Restore تاریخچهٔ Trust Calibration

این مسیر برای جابه‌جایی/حفظ Snapshotهای append-only جدول `trust_calibration_monitoring_snapshots` طراحی شده است. ابزار فعلی فقط Export، Verify و Restore افزایشی دارد؛ **هیچ دستور حذف، Prune یا Retention deletion ارائه نمی‌کند**، چون مدت نگه‌داری و سیاست حفظ شواهد باید توسط مالک سامانه تصویب شود.

## ساختار آرشیو

هر Archive یک پوشه با دو فایل دارد:

```text
trust-calibration-archive/
├── manifest.json
└── trust_calibration_history.jsonl
```

هر خط JSONL یک رکورد را با این اطلاعات نگه می‌دارد:
- `source_monitoring_id`: شناسهٔ رکورد در دیتابیس مبدأ، برای ممیزی و کنترل ترتیب.
- `created_at`: زمان اصلی درج Snapshot؛ Restore آن را حفظ می‌کند.
- `report`: گزارش کامل شامل Model/Version، Policy SHA-256، Dataset و Label Policy Fingerprints، Window ID، شمار نمونه‌ها، baseline، metrics/deltas/status و alerts.

Manifest شامل نوع/نسخه Schema آرشیو، تاریخ ساخت، نام جدول مبدأ، شمار رکوردها، اولین/آخرین source ID، اندازه بایت و SHA-256 فایل JSONL است. JSON به‌صورت Canonical (کلیدهای مرتب، UTF-8 و بدون NaN/Infinity) نوشته می‌شود.

## Export

```bash
iot-integrity-trust-archive export \
  --sqlite-path data/iot_integrity.sqlite3 \
  --archive-dir backups/trust-calibration-2026-12-23 \
  --page-size 500
```

برای PostgreSQL به‌جای `--sqlite-path` از `--postgres` و `IOT_POSTGRES_URL` با Runtime Role استفاده کنید. Migration `0007_trust_cal_drift` باید پیش‌تر توسط Migration Owner اجرا شده باشد.

Export:
- ابتدا یک upper ID و row count ثابت ثبت می‌کند.
- صفحات را با Keyset و ترتیب `monitoring_id ASC` می‌خواند؛ ورود Windowهای تازه بعد از watermark داخل Archive جاری نمی‌شود.
- اگر Row در حین Export ناپدید شود یا تعداد خروجی با شمار اولیه برابر نباشد، ساخت Archive را Fail می‌کند.
- ابتدا یک پوشهٔ موقت می‌سازد، SHA/Size را مجدداً بررسی می‌کند و سپس پوشه را با Rename اتمیک در مقصد منتشر می‌کند.
- پوشهٔ موجود را overwrite نمی‌کند. برای Archive جدید، مسیر جدید انتخاب کنید.

حداکثر Page Size برابر ۱۰۰۰، حداکثر اندازه فایل داده ۲ GiB، حداکثر اندازه هر رکورد ۲ MiB و حداکثر تعداد رکورد ۱۰ میلیون است.

## Verify

```bash
iot-integrity-trust-archive verify \
  --archive-dir backups/trust-calibration-2026-12-23
```

Verify فقط خواندنی است و موارد زیر را کنترل می‌کند:
- پوشه دقیقاً شامل دو فایل شناخته‌شده باشد و Symlink نداشته باشد.
- Manifest و Schema دقیقاً نسخهٔ پشتیبانی‌شده باشند.
- SHA-256 و byte size با فایل JSONL برابر باشند.
- تمام خطوط JSON معتبر، بدون کلید تکراری و فاقد عدد NaN/Infinity باشند.
- source IDها مثبت و صعودی باشند؛ Model/Version/Window identity تکراری وجود نداشته باشد.
- Timestampها timezone-aware و reportها با Schema فعلی Trust Calibration معتبر باشند.
- count، اولین/آخرین ID و اندازه با Manifest تطبیق داشته باشند.

SHA-256 صحت بایت‌ها را نسبت به Manifest بررسی می‌کند؛ به‌تنهایی **امضای دیجیتال یا اثبات منشأ مستقل نیست**. برای احراز منشأ، امضای اختیاری Ed25519 روی Manifest پشتیبانی می‌شود. کلید خصوصی نباید داخل آرشیو یا Git قرار بگیرد و Public Key باید از مسیر مستقل و مورداعتماد به مقصد Verify/Restore برسد.

## امضای دیجیتال Manifest با Ed25519

ابتدا Extra اختیاری امضا را نصب کنید:

```bash
pip install -e ".[archive-signing]"
```

یک جفت کلید Ed25519 روی میزبان امن/آفلاین بسازید؛ کلید خصوصی را فقط در Secret Store یا مسیر محافظت‌شده نگه دارید:

```bash
umask 077
openssl genpkey -algorithm ED25519 -out /secure/keys/trust-archive-private.pem
chmod 600 /secure/keys/trust-archive-private.pem
openssl pkey -in /secure/keys/trust-archive-private.pem -pubout \
  -out /secure/keys/trust-archive-public.pem
```

Export امضاشده از SQLite:

```bash
iot-integrity-trust-archive export \
  --sqlite-path data/iot_integrity.sqlite3 \
  --archive-dir backups/trust-calibration-signed-001 \
  --signing-private-key /secure/keys/trust-archive-private.pem \
  --signing-key-id trust-backup-2026
```

برای PostgreSQL به‌جای `--sqlite-path`، گزینه `--postgres` و `IOT_POSTGRES_URL` را به‌کار ببرید. خروجی امضاشده سه فایل خواهد داشت: Manifest، JSONL و `manifest.signature.json`. فایل sidecar شامل الگوریتم، Key ID، Fingerprint کلید عمومی و امضای Base64 روی JSON Canonical Manifest است؛ کلید خصوصی هرگز در Bundle کپی نمی‌شود.

Verify اصالت باید با Public Key و Key ID مورد انتظار از کانال مستقل انجام شود:

```bash
iot-integrity-trust-archive verify \
  --archive-dir backups/trust-calibration-signed-001 \
  --verification-public-key /secure/keys/trust-archive-public.pem \
  --trusted-key-id trust-backup-2026 \
  --require-signature
```

Restore آرشیو امضاشده نیز باید همان Trust Anchor را دریافت کند:

```bash
iot-integrity-trust-archive restore \
  --archive-dir backups/trust-calibration-signed-001 \
  --sqlite-path data/restored.sqlite3 \
  --verification-public-key /secure/keys/trust-archive-public.pem \
  --trusted-key-id trust-backup-2026 \
  --require-signature
```

اگر Sidecar وجود داشته باشد اما Public Key معتبر ارائه نشود، Restore رد می‌شود. در حالت Verify بدون Public Key، وضعیت `present_not_verified` فقط وجود امضا را اعلام می‌کند و **احراز اصالت نیست**. `--require-signature` برای زمانی است که سیاست Backup امضا را الزامی کرده؛ در این حالت حذف Sidecar نیز به رد آرشیو می‌انجامد. آرشیوهای قدیمی و بدون امضا همچنان برای سازگاری قابل Verify/Restore هستند، مگر آنکه حالت سخت‌گیرانه درخواست شود.

امضا از جعل Manifest/Hash بدون کلید خصوصی جلوگیری می‌کند؛ اما رمزنگاری فایل در حالت سکون، محرمانگی داده، تازگی Backup در برابر Replay یک آرشیو قدیمی، امضای کد/Policy یا حفاظت در برابر افشای کلید خصوصی را فراهم نمی‌کند. Public Key مورداعتماد و فهرست Key IDهای مجاز باید خارج از همان Bundle نگهداری و دوره‌ای بازبینی شوند.

## Restore افزایشی

```bash
iot-integrity-trust-archive restore \
  --archive-dir backups/trust-calibration-2026-12-23 \
  --sqlite-path data/restored.sqlite3
```

برای PostgreSQL از `--postgres` و `IOT_POSTGRES_URL` استفاده کنید. Restore:
1. کل Archive را پیش از هر Write Verify می‌کند و یک کپی موقت با مجوز محدود می‌سازد.
2. رکوردها را با هویت اصلی Policy/Window و `created_at` اصلی به Store می‌فرستد.
3. اگر همان Model/Version/Window با محتوای یکسان وجود داشته باشد، Store آن را Idempotent می‌بیند و رکورد دوباره ساخته نمی‌شود.
4. اگر همان کلید Window با محتوای متفاوت وجود داشته باشد، آن را overwrite نمی‌کند و با خطا متوقف می‌شود.

در صورت قطع اتصال در میانهٔ Restore، ممکن است بخشی از رکوردها درج شده باشند؛ اجرای مجدد همان Archive امن و idempotent است. مقصد را پاک نکنید؛ ابتدا علت خطا را برطرف و Restore را مجدداً اجرا کنید. فایل آرشیو هرگز در جریان Restore تغییر نمی‌کند.

## زمان‌بندی نمونه در Linux با systemd

در مخزن، اسکریپت `scripts/archive_trust_calibration.sh` و نمونهٔ `deploy/systemd/iot-trust-archive.service` / `iot-trust-archive.timer` وجود دارد. Timer نمونه روزانه ساعت 02:15 UTC با تأخیر تصادفی حداکثر ۱۵ دقیقه اجرا می‌شود؛ این زمان‌بندی فقط مثال است و باید با Window/Load، Backup cadence و سیاست مالک سامانه تصویب شود. این نمونه فقط آرشیو Trust Calibration از PostgreSQL می‌سازد؛ جایگزین `pg_dump`، Backup کامل دیتابیس، Off-site replication یا PITR نیست.

پیش‌نیازهای نصب روی میزبان Linux:

1. یک حساب سرویس کم‌اختیار ایجاد و کلیدها را خارج از مخزن نصب کنید.
2. کلید خصوصی Ed25519 را فقط برای همان Service Account قابل‌خواندن و با مجوز `0600` نگه دارید؛ Public Key را مستقل از Archive توزیع کنید.
3. برنامه را در Virtualenv نصب کنید: `pip install -e ".[database,archive-signing]"`.
4. فایل Environment را با DSN پایگاه‌داده و مسیرهای کلید بسازید؛ Password باید URL-encoded و از Secret Store تحویل داده شود.

نمونهٔ Environment (Placeholder است و Secret واقعی نیست):

```dotenv
IOT_POSTGRES_URL=postgresql+psycopg://iot_archive:URL_ENCODED_PASSWORD@db.internal:5432/iot_integrity?sslmode=verify-full
IOT_TRUST_ARCHIVE_ROOT=/var/lib/iot-integrity/trust-archives
IOT_TRUST_ARCHIVE_SIGNING_KEY_FILE=/etc/iot-integrity/keys/trust-private.pem
IOT_TRUST_ARCHIVE_VERIFY_PUBLIC_KEY_FILE=/etc/iot-integrity/keys/trust-public.pem
IOT_TRUST_ARCHIVE_KEY_ID=trust-backup-2026
```

نمونهٔ آماده‌سازی فایل‌ها و نصب واحدها:

```bash
sudo useradd --system --home /var/lib/iot-integrity --shell /usr/sbin/nologin iot-integrity
sudo install -d -o iot-integrity -g iot-integrity -m 0700 /etc/iot-integrity/keys
sudo install -o iot-integrity -g iot-integrity -m 0600 trust-private.pem /etc/iot-integrity/keys/trust-private.pem
sudo install -o iot-integrity -g iot-integrity -m 0644 trust-public.pem /etc/iot-integrity/keys/trust-public.pem
sudo install -o root -g root -m 0600 trust-archive.env /etc/iot-integrity/trust-archive.env
sudo install -o root -g root -m 0755 scripts/archive_trust_calibration.sh /usr/local/libexec/archive_trust_calibration.sh
sudo install -o root -g root -m 0644 deploy/systemd/iot-trust-archive.service /etc/systemd/system/iot-trust-archive.service
sudo install -o root -g root -m 0644 deploy/systemd/iot-trust-archive.timer /etc/systemd/system/iot-trust-archive.timer
sudo systemctl daemon-reload
sudo systemctl start iot-trust-archive.service
```

پس از اجرای دستی و Verify موفق، و فقط پس از تأیید زمان‌بندی و ظرفیت ذخیره‌سازی، Timer را فعال کنید:

```bash
sudo systemctl enable --now iot-trust-archive.timer
systemctl list-timers iot-trust-archive.timer
journalctl -u iot-trust-archive.service
```

واحد Systemd با `ProtectSystem=strict`، `ProtectHome`، `NoNewPrivileges`، `PrivateTmp`، `UMask=0077` و محدودیت نوشتن به StateDirectory اجرا می‌شود. اسکریپت پیش از هر Backup مجوز مسیر و کلید خصوصی را بررسی می‌کند، با `flock` از اجرای هم‌زمان جلوگیری می‌کند و پس از Export، Verify کلیددار را با همان Key ID انجام می‌دهد. اگر Verify شکست بخورد، Archive برای بررسی باقی می‌ماند؛ چیزی خودکار حذف نمی‌شود.

این Timer هنوز روی هیچ سرور واقعی نصب یا فعال نشده است. Off-site sync، Storage encryption، KMS/HSM، مانیتورینگ شکست Job، ظرفیت/رشد دیسک، RPO/RTO و Restore Drill باید در محیط مقصد تنظیم و آزموده شوند.

## سیاست Retention

در این نسخه فرمان حذف یا پاک‌سازی خودکار وجود ندارد. قبل از تعریف Retention باید موارد زیر توسط مالک سامانه تصویب شود:
- مدت نگه‌داری و مبنای زمانی آن (created_at یا observed_at).
- الزامات قانونی/قراردادی، incident hold و جلوگیری از حذف شواهد باز.
- Backup cadence، محل Off-site، رمزنگاری، کلیدهای Restore، RPO/RTO و آزمون بازیابی.
- تأیید انسانی، dry-run، گزارش رکوردهای کاندید و ثبت Audit برای هر عملیات حذف آتی.

تا زمان تصویب این سیاست، تاریخچه Append-only باقی می‌ماند. Archive محلی یا Backup به‌تنهایی جایگزین Off-site/DR و کلید مستقل نیست.

</div>
