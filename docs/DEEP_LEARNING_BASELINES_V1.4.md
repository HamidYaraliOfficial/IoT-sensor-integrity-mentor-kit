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


## انتخاب دستگاه CPU/GPU

تابع‌های `train_classifier`، `train_autoencoder`، `predict_proba` و `reconstruction_scores` آرگومان `device` دارند:

| مقدار | رفتار |
|---|---|
| `cpu` | اجرای صریح روی CPU؛ مناسب بازتولیدپذیری و Runnerهای عمومی |
| `auto` | انتخاب CUDA وقتی PyTorch آن را در دسترس تشخیص دهد؛ در غیر این صورت CPU |
| `cuda` | درخواست صریح GPU؛ اگر CUDA قابل استفاده نباشد، خطای روشن ایجاد می‌شود |

برای مسیر CPU، نصب Extra زیر کافی است: `pip install -e ".[deep-learning]"`. برای GPU باید Wheel سازگار PyTorch را متناسب با سیستم‌عامل، نسخه CUDA و Driver نصب کنید؛ نصب Extra به‌تنهایی تضمین‌کننده فعال بودن CUDA نیست. پیش از اجرا `torch.cuda.is_available()` را کنترل و مقدار `device` برگشتی از تابع آموزش را در گزارش ثبت کنید.

Workflow `deep-learning-validation.yml` مسیر CPU را روی Runner اوبونتو نصب و آزمایش می‌کند. تست CUDA در `tests/test_deep_learning_models.py` فقط هنگامی اجرا می‌شود که Runner واقعاً GPU قابل‌دسترسی داشته باشد؛ در Runner بدون GPU به‌صورت صریح Skip می‌شود. در نتیجه پشتیبانی نرم‌افزاری CPU/CUDA مستند شده، اما پذیرش GPU واقعی و سنجش latency، throughput، RAM/VRAM، توان و Driver روی سخت‌افزار هدف هنوز باز است.
