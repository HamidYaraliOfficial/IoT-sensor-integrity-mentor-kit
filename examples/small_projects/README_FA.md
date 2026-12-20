<div dir="rtl" align="right">

# ده پروژهٔ کوچک اجرایی — بسته نمونه نسخه ۱٫۶

این پوشه کاتالوگ را از فهرست ایده‌ها به نمونه‌های کدپذیر و قابل اجرا تبدیل می‌کند. تمام پروژه‌ها آفلاین‌اند، از داده مصنوعی استفاده می‌کنند و خروجی CSV/JSON/SQLite در مسیر artifacts تولید می‌کنند.

## نصب و اجرا

از ریشه مخزن:

~~~bash
python -m pip install -e ".[dev]"
python -m examples.small_projects.run_all --seed 42 --output-dir artifacts/small_projects
~~~

اجرای یک پروژه:

~~~bash
python -m examples.small_projects.run_all --project 04 --seed 42
~~~

## نگاشت ده پروژه

| شماره | پوشه خروجی | موضوع | خروجی قابل بررسی |
|---|---|---|---|
| 01 | project_01 | قرارداد داده و اعتبارسنجی Schema | validated_dataset.csv، schema_report.json |
| 02 | project_02 | HMAC و کنترل Nonce/Replay | authentication_demo.json |
| 03 | project_03 | Robust Z-score با Calibration مستقل | baseline_predictions.csv، point_metrics.json |
| 04 | project_04 | Replay و تفکیک Event/Received Time | replay_timeline.csv، replay_event_metrics.json |
| 05 | project_05 | Sensor Freezing با ویژگی علّی پنجره‌ای | freeze_features.csv، freeze_event_metrics.json |
| 06 | project_06 | EWMA/CUSUM در رانش تدریجی | cusum_drift_series.csv، cusum_report.json |
| 07 | project_07 | ویژگی‌های peer-context چندحسگری | peer_context_features.csv، peer_context_report.json |
| 08 | project_08 | Dataset Card، Seed و SHA-256 | dataset.csv، dataset_metadata.json، DATASET_CARD.md |
| 09 | project_09 | Point/Event Evaluation | event_predictions.csv، event_evaluation.json |
| 10 | project_10 | SQLite evidence store و Backup/Restore | evidence.sqlite3، evidence-backup.sqlite3، sqlite_evidence_report.json |

## اصول تفسیر

- پروژه ۰۲ از کلید ثابت عمومی فقط برای آموزش HMAC استفاده می‌کند؛ کلید آن Secret واقعی نیست و Nonce Store آن حافظه‌ای/محلی است.
- پروژه‌های ۰۳ تا ۰۹ از Ground Truth فقط پس از پیش‌بینی برای ارزیابی استفاده می‌کنند.
- پروژه ۰۶ یک CUSUM یک‌طرفه آموزشی است؛ حدود کنترل باید برای هر فرایند با Validation انتخاب شوند.
- پروژه ۰۷ از Peer Residual آماری استفاده می‌کند؛ این ویژگی معادل قید فیزیکی یا علیت نیست.
- پروژه ۱۰ فقط Backup محلی SQLite را می‌آزماید؛ رمزنگاری، نگهداری خارج میزبان و Disaster Recovery عملیاتی خارج از دامنه‌اند.

این نمونه‌ها برای تمرین و شروع توسعه هستند؛ هیچ‌کدام به‌تنهایی ادعای عملکرد صنعتی یا Production readiness ایجاد نمی‌کنند.

</div>