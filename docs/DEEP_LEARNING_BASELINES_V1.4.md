# راهنمای مدل‌های Deep Learning — نسخه ۱٫۴

| مدل | ورودی | کاربرد |
|---|---|---|
| MLP | batch × features | ویژگی‌های پنجره‌ای |
| CNN1D | batch × time × features | الگوهای محلی زمانی |
| LSTM | batch × time × features | وابستگی زمانی |
| GRU | batch × time × features | مدل توالی سبک‌تر |
| Sequence Autoencoder | batch × time × features | خطای بازسازی |

## نصب اختیاری
pip install .[deep-learning]

PyTorch برای مسیر پایه اجباری نیست. نسخه سازگار باید با OS، Python و CUDA/GPU انتخاب شود.

## طبقه‌بندی
train_classifier فقط Train و Validation را می‌پذیرد و Test را در فرایند انتخاب مدل وارد نمی‌کند. Early stopping براساس Validation Loss، gradient clipping و seed اجرا می‌شوند. تابع predict_proba برای holdout مستقل به کار می‌رود.

## Autoencoder
Autoencoder فقط با پنجره‌های سالم Train آموزش می‌بیند و threshold از validation سالم مستقل به دست می‌آید. Reconstruction Error یک score است؛ برای ادعای طبقه‌بندی باید threshold و روش ارزیابی از پیش تعیین شوند.

## شکل داده
MLP: (batch, features). مدل‌های توالی: (batch, time_steps, features). Imputation و scaling فقط با Train fit شوند.

## محدودیت
این نسخه baseline معماری و training loop است. Hyperparameter search، class weighting، calibration، uncertainty، XAI، benchmark چنددیتاستی، latency/memory profiling و cross-domain evaluation هنوز تکمیل نشده‌اند. تا اجرای این موارد هیچ ادعای Accuracy/F1 یا برتری علمی ارائه نمی‌شود.
