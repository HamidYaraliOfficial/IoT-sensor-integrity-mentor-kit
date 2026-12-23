<div dir="rtl" align="right">

# راهنمای جداسازی نقش‌های PostgreSQL در Production

**هدف:** جلوگیری از اجرای DDL توسط حساب runtime برنامه. تغییر Schema فقط با نقش مالک Migration انجام می‌شود و API با حساب محدود عملیاتی به جداول وصل می‌شود.

## ۱. نقش‌ها و مرز دسترسی

دو Login مستقل ساخته می‌شوند:

| نقش | استفاده | مجوز اصلی |
|---|---|---|
| \`iot_integrity_owner\` | فقط اجرای Alembic و تغییر Schema | مالک Schema و اشیای public؛ CREATE در Schema؛ بدون SUPERUSER/CREATEDB/CREATEROLE |
| \`iot_integrity_app\` | اجرای API و PostgresStore | USAGE در Schema و DML محدود؛ بدون CREATE/UPDATE/DELETE/TRUNCATE |

فایل قابل اجرا در مخزن:

\`\`\`text
src/iot_sensor_integrity/database/postgresql_roles.sql
\`\`\`

این فایل را به‌عنوان DBA یا حسابی با CREATEROLE و حق انتقال مالکیت اجرا کنید. فایل هیچ Password یا Secret ثابتی ندارد. برای دیتابیس خالی، آن را یک‌بار پیش از اولین Migration اجرا کنید تا نقش Owner و Default Privileges ایجاد شوند و بار دیگر پس از `alembic upgrade head` اجرا کنید تا مالکیت و SELECTهای محدود روی جدول‌های موجود اعمال شوند. برای دیتابیس دارای Schema قبلی، اجرای پس از Migration کافی است.

## ۲. ایجاد نقش‌ها و تنظیم Password

ابتدا دیتابیس را توسط DBA بسازید. سپس از ریشه مخزن، اسکریپت Role را اجرا کنید. در نمونه زیر، psql در صورت نیاز Password حساب DBA را تعاملی می‌پرسد:

\`\`\`bash
psql -h db.example.internal -U postgres -d iot_integrity \\
  --set=ON_ERROR_STOP=1 \\
  --file=src/iot_sensor_integrity/database/postgresql_roles.sql
\`\`\`

برای هر دو حساب Password جداگانه تنظیم کنید؛ از قرار دادن رمز در Git، فایل SQL یا آرگومان command line پرهیز کنید:

\`\`\`bash
psql -h db.example.internal -U postgres -d iot_integrity \\
  --command='\\password iot_integrity_owner'
psql -h db.example.internal -U postgres -d iot_integrity \\
  --command='\\password iot_integrity_app'
\`\`\`

Passwordها را در Secret Manager یا مکانیزم امن استقرار نگهداری کنید.

## ۳. اجرای Migration با حساب Owner

در زمان Deployment، آدرس اتصال جداگانهٔ Migration را تزریق کنید:

\`\`\`bash
export IOT_POSTGRES_MIGRATION_URL='postgresql+psycopg://iot_integrity_owner:REDACTED@db.example.internal:5432/iot_integrity?sslmode=verify-full'
pip install -e ".[database]"
alembic upgrade head
alembic current
\`\`\`

Alembic در \`migrations/env.py\` متغیر \`IOT_POSTGRES_MIGRATION_URL\` را بر \`sqlalchemy.url\` پیش‌فرض ترجیح می‌دهد. بنابراین دستور Migration با مالک Schema اجرا می‌شود، نه با حساب runtime. رمز این URL را فقط از Secret Manager به Environment تزریق کنید.

برای محیط‌هایی که قبل از فعال‌سازی این تفکیک Schema را با حساب DBA ساخته‌اند، اسکریپت Role مالکیت جدول‌ها و Sequenceهای موجود را به \`iot_integrity_owner\` منتقل و مجوزهای محدود runtime را اعمال می‌کند. اجرای دوبارهٔ Migration baseline نیز غیرمخرب است؛ Revisionهای آینده باید افزایشی و کنترل‌شده نوشته شوند.

## ۴. اجرای API با Runtime Role

در فرایند API فقط حساب runtime را تنظیم کنید:

\`\`\`bash
export IOT_ENV=production
export IOT_POSTGRES_URL='postgresql+psycopg://iot_integrity_app:REDACTED@db.example.internal:5432/iot_integrity?sslmode=verify-full'
export IOT_REDIS_URL='rediss://...'
uvicorn iot_sensor_integrity.api.app:app --host 127.0.0.1 --port 8000
\`\`\`

در Production، \`_create_store()\` دیگر \`PostgresStore.initialize()\` را اجرا نمی‌کند. برنامه فرض می‌کند Migration جداگانه انجام شده است. \`PostgresStore.health_check()\` وجود جدول‌های ضروری را بررسی می‌کند؛ اگر Schema ناقص باشد، Health Check با خطا برمی‌گردد و داده‌ای قبل از آماده‌بودن دیتابیس پذیرفته نمی‌شود.

در Development، رفتار قبلی حفظ شده و \`PostgresStore.initialize()\` برای راه‌اندازی محلی در دسترس است.

## ۵. مجوزهای Runtime

| منبع | SELECT | INSERT | UPDATE/DELETE |
|---|---:|---:|---:|
| \`sensors\` | بله؛ برای بررسی مالکیت و Metadata حسگر | بله | خیر |
| \`sensor_measurements\` | بله؛ برای شمارش/خواندن داده | بله | خیر |
| \`detection_results\` | بله؛ برای شمارش پیش‌بینی | بله | خیر |
| \`model_monitoring_snapshots\` | بله؛ برای شمارش تاریخچه | بله | خیر |
| \`system_logs\` | فقط ستون \`log_id\` برای \`INSERT ... RETURNING\` | بله؛ Audit append-only | خیر |
| \`devices\`, \`scenarios\`, \`attack_events\`, \`attack_event_sensors\` | خیر | بله | خیر |

برای Sequenceها، \`USAGE\` و \`SELECT\` داده می‌شود تا ستون‌های \`BIGSERIAL\` و \`RETURNING\` کار کنند. Runtime روی Schema عمومی فقط \`USAGE\` دارد و مجوز CREATE ندارد. نقش Owner مالک جدول‌ها و Sequenceهاست؛ Default Privileges نیز دسترسی محدود SELECT/INSERT و Sequence را به اشیای بعدی ایجادشده توسط Owner اعمال می‌کند.

این مجوزها با رفتار فعلی \`PostgresStore\` هم‌ترازند: ثبت Measurement، Prediction، Monitoring Snapshot و Audit؛ خواندن Metadata حسگر و شمارش داده. اگر Repository جدیدی با نیاز UPDATE/DELETE اضافه شود، باید هم‌زمان در Threat Model، اسکریپت Role و آزمون پذیرش مجوز بازبینی شود؛ دسترسی گسترده به runtime اضافه نکنید.

## ۶. آزمون پذیرش و شواهد

\`tests/integration/test_postgres_roles.py\` در PostgreSQL 16 واقعی اجرا می‌شود و موارد زیر را بررسی می‌کند:

- اسکریپت نقش‌ها با psql اعمال می‌شود و مالکیت جدول به \`iot_integrity_owner\` منتقل می‌گردد.
- نقش runtime می‌تواند از مسیر واقعی \`PostgresStore\`، Measurement، Prediction و Audit را درج کند و شمارش کند.
- مجوز SELECT/INSERT موردنیاز، مجوز Sequence و Default Privileges برای جدول تازه ساخته‌شده بررسی می‌شوند.
- UPDATE و CREATE TABLE با حساب runtime رد می‌شوند.
- تست Migration نیز اجرای Alembic با \`IOT_POSTGRES_MIGRATION_URL\` را بدون Connection تزریقی بررسی می‌کند.
- API Production باید بدون DDL بالا بیاید؛ تست جداگانه تضمین می‌کند \`initialize()\` برای آن فراخوانی نشود.

این تست‌ها در Job اختصاصی PostgreSQL CI اجرا می‌شوند. اجرای CI صحت مدل مجوز و مسیر نرم‌افزاری را ثابت می‌کند؛ همچنان باید در محیط مقصد واقعی، DBA، Secret Manager، شبکه، اتصال TLS و سیاست Rotation با تنظیمات سازمان هماهنگ شود.

## ۷. محدودیت‌ها

- این اسکریپت نقش‌ها را ایجاد و مجوزهای PostgreSQL را تنظیم می‌کند؛ صدور/Rotation رمزها باید از Secret Manager انجام شود.
- KMS/Vault/HSM، گواهی TLS، Redis Failover/ACL/TLS/Persistence، SIEM/WORM، Backup encryption و Off-site retention در این فایل پیاده نشده‌اند.
- نقش Owner فقط برای Migration است و نباید در تنظیمات API یا Workerها استفاده شود.
- برای تغییرات Schema، ابتدا Migration را با Owner اجرا کنید و پس از موفقیت، API را با Runtime Role مستقر یا Restart کنید.

</div>
