# نقشه ارتباط مباحث و پیش‌نیازهای پروژه

```mermaid
flowchart TD
A[مسئله مسابقه و امتیازدهی رسمی] --> B[حوزه کاربرد و Threat Model]
B --> C[زنجیره اندازه‌گیری IoT]
C --> D[اصالت، تمامیت و تازگی پیام]
C --> E[سری زمانی و رفتار طبیعی]
E --> F[کیفیت داده و Preprocessing]
F --> G[Feature Engineering]
G --> H[روش‌های آماری]
G --> I[یادگیری ماشین]
G --> J[یادگیری عمیق]
H --> K[تشخیص و امتیاز ناهنجاری]
I --> K
J --> K
D --> L[کنترل Replay و اعتماد پیام]
K --> M[همجوشی چندحسگری و قیود فیزیکی]
L --> M
M --> N[همبستگی رخداد و تعیین نوع/حسگر/زمان]
N --> O[ذخیره‌سازی و Audit]
O --> P[Point-Level و Event-Level Evaluation]
P --> Q[گزارش علمی، محدودیت و دفاع]
R[Data Card و منشأ/مجوز] --> F
S[SQL و Database Engineering] --> O
T[Experimental Design و Split] --> P
U[Model Card و Versioning] --> K
U --> P
V[Privacy و Secure Development] --> D
V --> O
```

## پیش‌نیازهای محوری
- قبل از ML/DL باید داده، زمان، برچسب و جلوگیری از leakage آموزش داده شود.
- پیش از Sensor Fusion باید Sensor Dependency و شرایط اعتبار رابطه روشن باشد.
- پیش از Event Metrics باید Ground Truth event و matching tolerance ثابت شده باشد.
- پیش از ادعای عملکرد، Data Card، Model Card، split، baseline و seed باید آماده باشند.
- پیش از انتشار عمومی، License، Privacy، Security و GitHub release checks باید انجام شوند.