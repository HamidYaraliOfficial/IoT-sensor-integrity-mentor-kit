#!/usr/bin/env python3
"""Build the Persian IoT Sensor Integrity Mentor Kit release.

Produces editable DOCX/PPTX sources, PDFs via LibreOffice, 19 module handouts,
6 attack handouts, and a release ZIP. All numbers explicitly marked as
illustrative are pedagogical examples rather than measured model results.
"""
from __future__ import annotations
import argparse, os, re, subprocess, zipfile, hashlib, json, shutil, tempfile
from pathlib import Path
from datetime import date
from docx import Document
from docx.shared import Inches, Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pptx import Presentation
from pptx.util import Inches as PInches, Pt as PPt
from pptx.dml.color import RGBColor as PRGB
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.dml import MSO_LINE_DASH_STYLE

VERSION = "1.3"
TODAY = "۲۰ دسامبر ۲۰۲۶"
FONT = "Noto Sans Arabic"
FONT_LATIN = "DejaVu Sans"
NAVY = "10243A"
NAVY2 = "193653"
BLUE = "2563EB"
CYAN = "10B7A5"
AMBER = "F2A900"
RED = "D84A5B"
GREEN = "169B72"
INK = "1E2B3A"
SLATE = "64748B"
MUTED = "8A98A9"
PAPER = "F4F7FB"
PALE_BLUE = "EAF1FF"
PALE_CYAN = "E5F7F5"
PALE_AMBER = "FFF5DF"
PALE_RED = "FDECEF"
WHITE = "FFFFFF"

MODULES = [
 (0,"معرفی مسابقه و صورت‌بندی مسئله","تبدیل عنوان کلی مسابقه به یک مسئله قابل آزمون با مرز روشن.","دامنه کاربرد؛ دارایی و ذی‌نفع؛ تعریف دستکاری؛ فرضیات؛ معیار موفقیت.","یک منشور یک‌صفحه‌ای شامل مسئله، دامنه، فرضیات و خروجی‌های مورد انتظار بنویسید.","منشور مسئله و معیار موفقیت","مسئله را با «تشخیص نفوذ شبکه» اشتباه نگیرید؛ هدف، اعتمادپذیری داده حسگر است."),
 (1,"مبانی IoT و زنجیره اندازه‌گیری","شناخت مسیر تولید اندازه‌گیری تا ذخیره‌سازی و تصمیم.","حسگر و عملگر؛ Gateway؛ Edge/Cloud؛ زمان اندازه‌گیری و دریافت؛ واحد و کالیبراسیون.","یک زنجیره اندازه‌گیری برای سنسور دما یا فشار رسم و فیلدهای داده را مشخص کنید.","مدل زنجیره اندازه‌گیری و Data Contract","Timestamp رخداد را با زمان دریافت پیام یکی نگیرید."),
 (2,"امنیت IoT و یکپارچگی داده","تفکیک اصالت پیام، تمامیت انتقال و صحت فیزیکی مقدار.","HMAC؛ Hash؛ کلید دستگاه؛ Nonce؛ Timestamp؛ Secure Boot و چرخه کلید.","یک درخواست نمونه را امضا کنید؛ بدنه را تغییر دهید و شکست اعتبارسنجی را نشان دهید.","مدل اعتماد و گردش احراز هویت دستگاه","امضای معتبر، درستی فیزیکی اندازه‌گیری را اثبات نمی‌کند."),
 (3,"مدل‌سازی تهدید و طبقه‌بندی حملات","تعریف مهاجم، هدف، سطح حمله و اثر هر سناریو.","مهاجم بیرونی/داخلی؛ دسترسی فیزیکی؛ سرقت کلید؛ شش خانواده دستکاری؛ پیامد.","برای هر حمله یک جدول Actor–Capability–Action–Impact تدوین کنید.","Threat Model و ماتریس پوشش حملات","سناریو باید با فرضیات و شواهد قابل بازتولید باشد."),
 (4,"تحلیل سری زمانی حسگر","شناخت رفتار عادی پیش از جست‌وجوی ناهنجاری.","Trend؛ seasonality؛ نویز؛ drift طبیعی؛ missingness؛ sampling rate؛ operating regime.","یک سیگنال سالم را در چند پنجره تحلیل و baseline رفتار آن را تعریف کنید.","پروفایل سیگنال سالم و پنجره‌های زمانی","رفتار عادی به شرایط کارکرد و وضعیت فرایند وابسته است."),
 (5,"پیش‌پردازش و مهندسی ویژگی","ساخت Pipeline تکرارپذیر بدون حذف شواهد حمله.","Schema validation؛ واحدها؛ Scaling؛ rolling features؛ time deltas؛ provenance.","ویژگی‌های اختلاف، نرخ تغییر، میانگین و انحراف پنجره‌ای را تولید کنید.","Feature Matrix و گزارش کیفیت داده","Label، attack_type، original_value و event_id نباید وارد ورودی مدل شوند."),
 (6,"تشخیص ناهنجاری آماری","ساخت Baseline شفاف، کم‌هزینه و قابل توضیح.","Robust Z-score؛ Median/MAD؛ آستانه تطبیقی؛ Rate of Change؛ Freeze detector.","برای یک سیگنال سالم و دستکاری‌شده آستانه را تنظیم و خطاها را تحلیل کنید.","Detector آماری و تحلیل خطا","آستانه ثابت ممکن است با تغییر رژیم عملیاتی هشدار کاذب ایجاد کند."),
 (7,"مبانی AI و یادگیری ماشین","انتخاب نوع یادگیری براساس ماهیت داده و برچسب.","Supervised؛ Unsupervised؛ Semi-supervised؛ imbalance؛ leakage؛ calibration.","مسئله را به تشخیص ناهنجاری یا طبقه‌بندی حمله صورت‌بندی و انتخاب را توجیه کنید.","طرح انتخاب مدل و معیارها","مدل پیچیده‌تر الزاماً راهکار بهتر نیست."),
 (8,"مدل‌های یادگیری ماشین","مقایسه منصفانه مدل‌های کلاسیک برای داده جدولی.","Random Forest؛ SVM؛ Isolation Forest؛ LOF؛ Gradient Boosting؛ XGBoost.","با Split یکسان و تنظیمات ثبت‌شده، حداقل دو روش را مقایسه کنید.","جدول عملکرد و گزارش خطا","پیش‌پردازش و انتخاب ویژگی باید فقط روی داده آموزش Fit شود."),
 (9,"یادگیری عمیق برای داده حسگر","درک مدل‌های توالی و نمایش برای سیگنال‌های وابسته به زمان.","Autoencoder؛ LSTM؛ GRU؛ windowing؛ sequence labels؛ early warning.","یک پنجره زمانی را به مدل توالی بدهید و هزینه/دقت را با Baseline بسنجید.","انتخاب توجیه‌شده مدل عمیق","حجم داده و تنوع سناریو برای تعمیم مدل حیاتی است."),
 (10,"آزمایشگاه شش خانواده حمله","تولید و تحلیل سناریوهای دستکاری در محیط آفلاین.","FDI؛ Replay؛ Freeze؛ Drift؛ Spike؛ Cross-sensor inconsistency.","برای هر خانواده یک نمونه سالم/حمله‌ای بسازید و نشانه‌های قابل مشاهده را ثبت کنید.","داده برچسب‌خورده و Attack Coverage Matrix","داده مصنوعی باید با برچسب منبع و Seed مشخص شود."),
 (11,"همجوشی چندحسگری و قیود فیزیکی","استفاده از روابط بین حسگرها با توجه به فرایند واقعی.","Cross-correlation؛ residual؛ physical constraints؛ redundancy؛ context.","دو حسگر مرتبط را با رابطه فرآیندی تعریف و ناسازگاری متقابل را بررسی کنید.","ویژگی‌های چندحسگری و فرضیه فیزیکی","همبستگی صرف، رابطه علّی یا قید مهندسی را ثابت نمی‌کند."),
 (12,"مهندسی دیتاست و بازتولیدپذیری","ساخت داده قابل ممیزی، نسخه‌بندی‌شده و قابل بازتولید.","Dataset card؛ provenance؛ license؛ checksum؛ Seed؛ metadata؛ temporal split.","برای دیتاست یک کارت مشخصات و Hash بسازید و Generator Version را ثبت کنید.","Dataset و Dataset Card","مجوز مقاله لزوماً مجوز خود فایل داده نیست."),
 (13,"پایگاه داده و ذخیره‌سازی زمانی","ذخیره‌سازی ساختاریافته برای داده خام، رویداد و نتایج.","SQLite؛ PostgreSQL؛ time-series schema؛ indices؛ retention؛ audit trail.","رکورد اندازه‌گیری، هشدار و رخداد را در SQLite ذخیره و بازیابی کنید.","Schema و مسیر ذخیره‌سازی","نسخه فعلی ذخیره‌سازی اجرایی SQLite دارد؛ PostgreSQL در حد Schema اولیه است."),
 (14,"معماری سامانه تشخیص و یکپارچه‌سازی","اتصال مراحل از دریافت داده تا تصمیم و هشدار قابل ممیزی.","Ingestion؛ Authentication؛ Validation؛ Feature Store؛ Detector؛ Event Correlation.","برای هر مرحله ورودی، خروجی، خطا و مسئولیت تعیین کنید.","معماری و مرز مسئولیت‌ها","تفکیک Raw Data، Derived Features و Decision Record را حفظ کنید."),
 (15,"طراحی آزمایش و ارزیابی علمی","اندازه‌گیری عملکرد بدون خوش‌بینی کاذب یا نشت داده.","Temporal/device/event split؛ ablation؛ seeds؛ confidence intervals؛ baselines.","یک پروتکل آزمایش با Split، معیار، تکرار و کنترل نشت تدوین کنید.","پروتکل آزمایش و گزارش نتایج","Point-level و Event-level را جداگانه گزارش کنید."),
 (16,"پروژه نهایی و نمونه قابل اجرا","یکپارچه‌سازی اجزای پروژه در نمونه قابل دفاع.","Data generator؛ attack injector؛ detector؛ evaluation؛ persistence؛ reproducibility.","یک اجرای end-to-end با Seed ثابت و ثبت نسخه خروجی بگیرید.","نمونه بازتولیدپذیر و اجرای ثبت‌شده","دمو بدون گزارش خطا و سناریو، شاهد علمی کافی نیست."),
 (17,"گزارش علمی و ارائه به داور","دفاع از تصمیم‌های علمی با شواهد روشن و محدودیت‌های صریح.","Problem; related work; design; experiment; results; limitations; slides.","یک گزارش ساختاریافته و ارائه ۸ تا ۱۲ دقیقه‌ای تمرین کنید.","گزارش، اسلاید و پاسخ‌های داوری","ادعای عملکرد فقط با نتایج ثبت‌شده و پروتکل قابل تکرار مجاز است."),
 (18,"پژوهش پیشرفته و مسیر نوآوری","انتخاب توسعه پژوهشی بر پایه مسئله واقعی و شکاف اثبات‌شده.","Explainability؛ drift adaptation؛ multi-sensor graph؛ federated learning؛ edge inference.","یک سؤال پژوهشی، فرضیه، baseline و معیار موفقیت تعریف کنید.","نقشه پژوهش و ارزش افزوده","نوآوری باید نسبت به Baseline و ادبیات، قابل اندازه‌گیری باشد."),
]

ATTACKS = [
 {"id":"01","en":"False Data Injection (FDI)","fa":"تزریق داده جعلی","mechanism":"مهاجم مقدار اندازه‌گیری را تغییر می‌دهد یا مقداری ساختگی جایگزین می‌کند؛ پیام می‌تواند از نظر قالب و حتی امضای ارتباطی معتبر به نظر برسد، اما با وضعیت فیزیکی سازگار نباشد.","signals":["جهش یا تغییر غیرمنتظره نسبت به روند محلی","ناسازگاری با حسگرهای مرتبط یا قیود فرایندی","اختلاف میان مقدار گزارش‌شده و تخمین مبتنی بر زمینه"],"methods":"Robust Z-score و Rate of Change برای Baseline؛ مدل نظارت‌شده فقط با Split بدون نشت؛ residual چندحسگری برای کنترل زمینه.","lab":"یک کپی از داده سالم بسازید، مقدار چند نمونه را تغییر دهید، نسخه اصلی را حفظ کنید و تفاوت detectorها را ثبت کنید.","pitfall":"هر مقدار پرت الزاماً جعل نیست؛ تغییر بار، راه‌اندازی مجدد یا شرایط محیطی می‌تواند رفتار واقعی ایجاد کند.","mitigation":"ثبت provenance، احراز هویت دستگاه، کنترل محدوده/واحد، قیود فیزیکی، تحلیل چندحسگری و Audit Log."},
 {"id":"02","en":"Replay Attack","fa":"حمله بازپخش","mechanism":"یک اندازه‌گیری معتبر گذشته دوباره ارسال می‌شود. مقدار ممکن است واقعی و ظاهراً طبیعی باشد؛ نشانه کلیدی در تازگی پیام و تفاوت زمان رخداد از زمان دریافت نهفته است.","signals":["تکرار Nonce یا شناسه پیام","قدیمی بودن event_time در کنار received_at جدید","توالی یا الگوی تکراری با فاصله زمانی نامعمول"],"methods":"Replay Guard مبتنی بر Nonce/Sequence؛ بررسی Clock Skew؛ فاصله event_time و received_at؛ تشخیص تکرار در پنجره.","lab":"یک پیام معتبر را با Nonce تکراری و سپس با Nonce جدید ولی event_time قدیمی بازپخش کنید؛ دو حالت را جداگانه ارزیابی کنید.","pitfall":"رد همه داده‌های تکراری ممکن است داده‌های واقعیِ retry یا تأخیر شبکه را حذف کند؛ سیاست باید context-aware باشد.","mitigation":"Nonce اتمیک و ماندگار، Timestamp با پنجره مجاز، Sequence Number، deduplication حساب‌شده و Audit."},
 {"id":"03","en":"Sensor Freeze / Stuck-at","fa":"انجماد یا ثابت‌ماندن حسگر","mechanism":"خروجی حسگر در یک مقدار ثابت می‌ماند یا به‌روزرسانی واقعی متوقف می‌شود؛ مقدار ممکن است در محدوده مجاز باشد اما پویایی مورد انتظار را ندارد.","signals":["واریانس نزدیک صفر در پنجره طولانی","ثابت ماندن مقدار همراه با تغییر شرایط فرایند","تکرار Timestamp یا افت نرخ نمونه‌برداری"],"methods":"Window variance؛ run-length؛ expected-change test؛ مقایسه با حسگرهای هم‌پوشان و وضعیت فرآیند.","lab":"یک بازه را روی مقدار ثابت قفل کنید؛ اثر طول پنجره و آستانه را بر تأخیر تشخیص و هشدار کاذب بسنجید.","pitfall":"ثابت بودن واقعی در شرایط پایدار رخ می‌دهد؛ تشخیص باید بر اساس زمینه و نرخ به‌روزرسانی حسگر باشد.","mitigation":"Health monitoring، heartbeat، کنترل sampling interval، redundancy و اعلام کیفیت/سلامت حسگر."},
 {"id":"04","en":"Gradual Drift","fa":"رانش تدریجی","mechanism":"مقدار اندازه‌گیری به‌آرامی و در طول زمان از رفتار مرجع منحرف می‌شود؛ تغییر در هر نمونه ممکن است کوچک و در محدوده محلی قابل قبول باشد.","signals":["افزایش تدریجی residual یا bias","تغییر میانگین/میانه در پنجره‌های بلند","ناهمخوانی پایدار با حسگر مرجع یا کالیبراسیون"],"methods":"CUSUM یا EWMA؛ rolling median؛ residual trend؛ change-point detection؛ مقایسه با کالیبراسیون.","lab":"یک شیب کوچک و تدریجی به داده اضافه کنید؛ حساسیت روش‌ها را به طول پنجره و نرخ Drift ارزیابی کنید.","pitfall":"تغییر فصلی یا تغییر رژیم عملیاتی شبیه Drift است؛ برچسب رویداد و context لازم است.","mitigation":"کالیبراسیون دوره‌ای، baseline تطبیقی کنترل‌شده، ثبت نسخه مدل و بازبینی هشدار با داده زمینه."},
 {"id":"05","en":"Spike / Burst","fa":"جهش یا انفجار کوتاه‌مدت","mechanism":"یک یا چند نمونه با مقدار بسیار متفاوت از روند محلی ثبت می‌شود؛ رخداد ممکن است بسیار کوتاه باشد و در میانگین‌های بلندمدت گم شود.","signals":["Δx یا نرخ تغییر بسیار بزرگ","بازگشت سریع به مقدار قبلی","چند نمونه پرت متوالی یا burst با دامنه بالا"],"methods":"Rate of Change؛ Hampel filter؛ robust residual؛ detectorهای چندمقیاسی و تحلیل طول رخداد.","lab":"جهش تک‌نمونه‌ای و Burst چندنمونه‌ای را جدا بسازید؛ Precision/Recall و Detection Delay را مقایسه کنید.","pitfall":"ضربه، رخداد واقعی فرایند یا شرایط راه‌اندازی ممکن است جهش مشروع ایجاد کند؛ حذف خودکار نکنید.","mitigation":"اعتبارسنجی دامنه و نرخ تغییر، حفظ داده خام، برچسب‌گذاری رخداد و بررسی چندحسگری."},
 {"id":"06","en":"Cross-Sensor Inconsistency","fa":"ناسازگاری میان حسگرها","mechanism":"هر حسگر ممکن است به‌تنهایی مقدار معقولی گزارش کند، اما مجموعه اندازه‌گیری‌ها با روابط فیزیکی یا وابستگی‌های شناخته‌شده سیستم ناسازگار می‌شود.","signals":["Residual غیرمنتظره در رابطه بین حسگرها","تغییر همبستگی یا ترتیب زمانی مورد انتظار","تعارض با قید موازنه یا مدل فرایند"],"methods":"Residual-based checks؛ correlation و lag analysis؛ graph-based features؛ constraint violation؛ مدل فرایندی.","lab":"دو یا چند حسگر مصنوعی با رابطه مشخص بسازید؛ یک حسگر را تغییر دهید و هشدار رابطه‌ای را بررسی کنید.","pitfall":"همبستگی آماری، قانون فیزیکی نیست؛ رابطه باید بر اساس فرایند، تأخیر و شرایط کار معتبر باشد.","mitigation":"مدل زمینه، redundancy طراحی‌شده، ثبت واحد/مکان و تحلیل هم‌زمان چند حسگر."},
]

# ---------------- DOCX helpers ----------------
def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); shd = tcPr.find(qn('w:shd'))
    if shd is None: shd = OxmlElement('w:shd'); tcPr.append(shd)
    shd.set(qn('w:fill'), fill)

def set_cell_border(cell, color="D8E1EC", sz="6"):
    tc = cell._tc; tcPr = tc.get_or_add_tcPr(); borders = tcPr.first_child_found_in("w:tcBorders")
    if borders is None: borders = OxmlElement('w:tcBorders'); tcPr.append(borders)
    for edge in ("top","left","bottom","right","insideH","insideV"):
        tag='w:'+edge; el=borders.find(qn(tag))
        if el is None: el=OxmlElement(tag); borders.append(el)
        el.set(qn('w:val'),'single'); el.set(qn('w:sz'),sz); el.set(qn('w:color'),color)

def set_rtl_paragraph(p, align=WD_ALIGN_PARAGRAPH.RIGHT):
    p.alignment = align
    pPr = p._p.get_or_add_pPr(); bidi = pPr.find(qn('w:bidi'))
    if bidi is None: bidi=OxmlElement('w:bidi'); pPr.append(bidi)
    bidi.set(qn('w:val'),'1')

def set_run_font(run, size=11, bold=False, color=INK, font=FONT):
    run.font.name=font; run.font.size=Pt(size); run.font.bold=bold; run.font.color.rgb=RGBColor.from_string(color)
    rPr=run._element.get_or_add_rPr(); rFonts=rPr.rFonts
    if rFonts is None: rFonts=OxmlElement('w:rFonts'); rPr.insert(0,rFonts)
    for key in ('ascii','hAnsi','cs','eastAsia'): rFonts.set(qn('w:'+key),font)
    if font == FONT:
        rtl=OxmlElement('w:rtl'); rtl.set(qn('w:val'),'1'); rPr.append(rtl)

def add_page_field(p):
    r=p.add_run(); fldChar1=OxmlElement('w:fldChar'); fldChar1.set(qn('w:fldCharType'),'begin')
    instr=OxmlElement('w:instrText'); instr.set(qn('xml:space'),'preserve'); instr.text=' PAGE '
    fldChar2=OxmlElement('w:fldChar'); fldChar2.set(qn('w:fldCharType'),'end')
    r._r.append(fldChar1); r._r.append(instr); r._r.append(fldChar2); set_run_font(r,9,False,SLATE)

def set_repeat_table_header(row):
    trPr=row._tr.get_or_add_trPr(); tblHeader=OxmlElement('w:tblHeader'); tblHeader.set(qn('w:val'),'true'); trPr.append(tblHeader)

def init_doc(title, subtitle=""):
    d=Document(); s=d.sections[0]; s.page_width=Cm(21); s.page_height=Cm(29.7); s.left_margin=Cm(1.7); s.right_margin=Cm(1.7); s.top_margin=Cm(1.8); s.bottom_margin=Cm(1.7)
    normal=d.styles['Normal']; normal.font.name=FONT; normal.font.size=Pt(11.5); normal.font.color.rgb=RGBColor.from_string(INK)
    normal.paragraph_format.space_after=Pt(6); normal.paragraph_format.line_spacing=1.18
    for nm,sz,col in [('Title',30,NAVY),('Heading 1',19,NAVY),('Heading 2',14,BLUE),('Heading 3',12,CYAN)]:
        st=d.styles[nm]; st.font.name=FONT; st.font.size=Pt(sz); st.font.bold=True; st.font.color.rgb=RGBColor.from_string(col)
        st.paragraph_format.space_before=Pt(13 if nm!='Title' else 0); st.paragraph_format.space_after=Pt(6); st.paragraph_format.keep_with_next=True
    # Header/footer
    h=s.header.paragraphs[0]; set_rtl_paragraph(h); r=h.add_run('مجموعه آموزشی و پژوهشی یکپارچگی داده حسگرهای IoT  |  نسخه '+VERSION); set_run_font(r,8.5,False,SLATE)
    f=s.footer.paragraphs[0]; set_rtl_paragraph(f); r=f.add_run('تهیه و تدوین: حمید یارعلی  •  سند آموزشی و قابل توسعه  •  صفحه '); set_run_font(r,8.5,False,SLATE); add_page_field(f)
    return d

def add_p(d, text, size=11.5, color=INK, bold=False, style=None, align=WD_ALIGN_PARAGRAPH.RIGHT, after=6):
    p=d.add_paragraph(style=style) if style else d.add_paragraph(); set_rtl_paragraph(p,align); p.paragraph_format.space_after=Pt(after); p.paragraph_format.line_spacing=1.18
    r=p.add_run(text); set_run_font(r,size,bold,color); return p

def add_heading(d,text,level=1):
    p=d.add_paragraph(style=f'Heading {level}'); set_rtl_paragraph(p); r=p.add_run(text); set_run_font(r,{1:19,2:14,3:12}[level],True,{1:NAVY,2:BLUE,3:CYAN}[level]); return p

def add_callout(d, label, body, fill=PALE_BLUE, accent=BLUE):
    t=d.add_table(rows=1,cols=1); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=False; t.columns[0].width=Cm(17.2)
    c=t.cell(0,0); set_cell_shading(c,fill); set_cell_border(c,accent,"10"); c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p=c.paragraphs[0]; set_rtl_paragraph(p); p.paragraph_format.space_before=Pt(5); p.paragraph_format.space_after=Pt(5)
    r=p.add_run(label+' | '); set_run_font(r,11.5,True,accent); r=p.add_run(body); set_run_font(r,11.2,False,INK)
    d.add_paragraph().paragraph_format.space_after=Pt(1)
    return t

def add_table(d, headers, rows, widths=None, font_size=9.4):
    t=d.add_table(rows=1,cols=len(headers)); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=False
    if widths:
        for col,w in zip(t.columns,widths): col.width=Cm(w)
    hdr=t.rows[0]; set_repeat_table_header(hdr)
    for i,txt in enumerate(headers):
        c=hdr.cells[i]; set_cell_shading(c,NAVY); set_cell_border(c,"FFFFFF","5"); c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p=c.paragraphs[0]; set_rtl_paragraph(p); p.paragraph_format.space_after=Pt(3); r=p.add_run(str(txt)); set_run_font(r,font_size,True,WHITE)
    for ridx,row in enumerate(rows):
        cells=t.add_row().cells
        for i,val in enumerate(row):
            c=cells[i]; set_cell_shading(c,WHITE if ridx%2 else "F0F5FB"); set_cell_border(c,"D6E0EB","4"); c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p=c.paragraphs[0]; set_rtl_paragraph(p); p.paragraph_format.space_after=Pt(3); p.paragraph_format.line_spacing=1.08
            r=p.add_run(str(val)); set_run_font(r,font_size,False,INK)
    d.add_paragraph().paragraph_format.space_after=Pt(1)
    return t

def add_bullets(d, items):
    for item in items:
        p=d.add_paragraph(); set_rtl_paragraph(p); p.paragraph_format.right_indent=Cm(.25); p.paragraph_format.first_line_indent=Cm(-.2); p.paragraph_format.space_after=Pt(3)
        r=p.add_run('•  '+item); set_run_font(r,11.2,False,INK)

def add_code(d, text):
    t=d.add_table(rows=1,cols=1); c=t.cell(0,0); set_cell_shading(c,"EEF2F7"); set_cell_border(c,"CFD8E3","5")
    p=c.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.space_after=Pt(1); p.paragraph_format.line_spacing=1.0
    r=p.add_run(text); set_run_font(r,9.3,False,NAVY,FONT_LATIN)
    d.add_paragraph().paragraph_format.space_after=Pt(1)

def cover(d, title, subtitle, kind):
    p=d.add_paragraph(); set_rtl_paragraph(p); p.paragraph_format.space_before=Pt(46); p.paragraph_format.space_after=Pt(14)
    r=p.add_run(kind); set_run_font(r,13,True,CYAN)
    t=d.add_table(rows=1,cols=1); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=False; t.columns[0].width=Cm(17.2)
    c=t.cell(0,0); set_cell_shading(c,NAVY); set_cell_border(c,NAVY,"12")
    p=c.paragraphs[0]; set_rtl_paragraph(p); p.paragraph_format.space_before=Pt(24); p.paragraph_format.space_after=Pt(14)
    r=p.add_run(title); set_run_font(r,25,True,WHITE)
    p=c.add_paragraph(); set_rtl_paragraph(p); p.paragraph_format.space_after=Pt(22)
    r=p.add_run(subtitle); set_run_font(r,14,False,"D5E4F0")
    d.add_paragraph().paragraph_format.space_after=Pt(14)
    add_callout(d,"هدف این مجموعه","تبدیل موضوع مسابقه به یک مسیر آموزشی، فنی و پژوهشی قابل اجرا، قابل ممیزی و قابل دفاع.",PALE_CYAN,CYAN)
    p=d.add_paragraph(); set_rtl_paragraph(p); p.paragraph_format.space_before=Pt(52)
    r=p.add_run('تهیه‌کننده و مدرس اصلی: حمید یارعلی\nنسخه '+VERSION+'  |  '+TODAY); set_run_font(r,11,True,NAVY)
    d.add_page_break()

# ---------------- Main handbook ----------------
def build_handbook(out):
    d=init_doc('راهنمای جامع منتور')
    cover(d,"راهنمای جامع منتور و معماری اجرایی","کشف هوشمند دستکاری و جعل داده‌های حسگرهای اینترنت اشیا","راهنمای تخصصی تدریس، پژوهش و پیاده‌سازی")
    add_heading(d,"راهنمای استفاده از این کتابچه",1)
    add_p(d,"این راهنما به‌عنوان نقشه کار منتور طراحی شده است: ابتدا مسئله و معیار داوری روشن می‌شود؛ سپس زنجیره اعتماد، مدل داده، خانواده‌های حمله، روش‌های تشخیص، طراحی آزمایش و ارزیابی پوشش داده می‌شوند. در پایان، وضعیت واقعی کد از قابلیت‌های پیشنهادی تفکیک و چک‌لیست تحویل ارائه می‌شود.")
    add_table(d,["بخش","محتوا","خروجی مورد انتظار"],[
      ("صورت‌بندی","دامنه، تهدید و معیار موفقیت","منشور مسئله و Threat Model"),
      ("طراحی فنی","جریان داده، امنیت، ویژگی‌ها و Detectorها","معماری و Pipeline"),
      ("آزمایش","دیتاست، Split، معیار و تکرارپذیری","پروتکل و گزارش"),
      ("آموزش و دفاع","۱۹ ماژول، تمرین، داوری و محدودیت","نمونه قابل دفاع")], [3.2,7.2,6.8],10)
    add_callout(d,"اصل کلیدی","هدف مسابقه تشخیص دستکاری و جعل داده حسگر است؛ نه تبدیل مسئله به IDS عمومی شبکه. امنیت ارتباطات فقط یکی از لایه‌های اعتماد به داده است.",PALE_AMBER,AMBER)

    add_heading(d,"۱. صورت‌بندی مسئله و انطباق با مسابقه",1)
    add_p(d,"مسئله اصلی، تشخیص تغییر غیرمجاز، جعل، بازپخش، ثابت‌ماندن غیرعادی، رانش تدریجی، جهش و ناسازگاری داده‌های حسگر است. راهکار باید نشان دهد چه داده‌ای مشکوک است، کدام حسگر درگیر است، رخداد چه زمانی آغاز شده و شواهد تصمیم چیست.")
    add_heading(d,"۱-۱. معیار رسمی امتیازدهی",2)
    add_table(d,["سطح امتیاز","حداکثر","ماهیت انتظار"],[
      ("امتیاز پایه","۱۰۰","نیازسنجی، تعریف حوزه و سناریو، طراحی محیط آزمایش و چارچوب ارزیابی؛ اجرای عملی مدل الزام پایه نیست."),
      ("امتیاز تشویقی","۴۰","پیاده‌سازی یا شبیه‌سازی، نتایج کمی معتبر، تشخیص نوع حمله/حسگر/زمان و نوآوری فنی مستدل.")], [3.2,2.2,11.8],10)
    add_callout(d,"برداشت اجرایی","برای امتیاز پایه، طراحی آزمایش و معیارها را دقیق و مستند کنید. برای امتیاز تشویقی، شواهد اجرای واقعی و خروجی‌های قابل بازتولید ارائه دهید.",PALE_CYAN,CYAN)
    add_heading(d,"۱-۲. مرزهای دامنه",2)
    add_bullets(d,["حسگر، حوزه کاربردی و فرضیات عملیاتی باید توسط تیم انتخاب و روشن شوند.","هیچ سخت‌افزار، دیتاست یا الگوریتم واحدی به‌عنوان الزام قطعی در پروپوزال تعیین نشده است.","برای هر داده، منبع، نسخه، مجوز استفاده و روش تولید مشخص شود.","نتایج نمونه یا داده مصنوعی نباید به‌عنوان نتیجه واقعی مدل معرفی شود."])

    add_heading(d,"۲. مدل اعتماد: پیام معتبر همیشه اندازه‌گیری درست نیست",1)
    add_p(d,"در ارزیابی یک قرائت حسگر باید چهار پرسش مستقل مطرح شود. پاسخ مثبت به یکی، پاسخ سه پرسش دیگر را تضمین نمی‌کند.")
    add_table(d,["لایه اعتماد","پرسش","کنترل یا شاهد"],[
      ("هویت دستگاه","چه دستگاهی پیام را فرستاده است؟","شناسه دستگاه، کلید اختصاصی، HMAC/امضای دیجیتال"),
      ("تمامیت پیام","آیا پیام پس از امضا تغییر کرده است؟","Hash، امضای پیام و مقایسه Constant-Time"),
      ("تازگی و ترتیب","آیا پیام متعلق به زمان/توالی مورد انتظار است؟","Timestamp، Nonce، Sequence و Replay Guard"),
      ("صحت فیزیکی","آیا مقدار با رفتار فرایند سازگار است؟","قیود فیزیکی، روند زمانی و همجوشی چندحسگری")], [3,5.1,9.1],9.8)
    add_callout(d,"خطای رایج","HMAC فقط اصالت کلید و تمامیت پیام را در محدوده کلید مورد اعتماد می‌سنجد؛ اگر دستگاه آلوده خودش مقدار جعلی بسازد و آن را امضا کند، HMAC به تنهایی جعل فیزیکی را کشف نمی‌کند.",PALE_RED,RED)

    add_heading(d,"۳. معماری مرجع و جریان داده",1)
    add_p(d,"مسیر پیشنهادی از دریافت تا گزارش باید مرحله‌بندی و قابل ممیزی باشد. داده خام را مستقل از ویژگی‌های مشتق‌شده حفظ کنید تا بعداً بتوان تصمیم را بازسازی کرد.")
    add_table(d,["مرحله","ورودی","عملیات","خروجی/شاهد"],[
      ("۱. دریافت","Payload و زمان وصول","ثبت خام و شناسه منبع","Raw record"),
      ("۲. احراز هویت","Header و بدنه","Timestamp، HMAC و Nonce","قبول/رد و دلیل"),
      ("۳. اعتبارسنجی","پیام معتبر","Schema، نوع، واحد و حدود","Data quality record"),
      ("۴. ویژگی‌سازی","داده خام/پاک‌سازی‌شده","ویژگی زمانی و چندحسگری","Feature Matrix"),
      ("۵. تشخیص","ویژگی‌ها و زمینه","Detector آماری/ML/DL","Point score/label"),
      ("۶. هم‌بستگی رخداد","خروجی Detectorها","ادغام هشدار، حسگر و زمان","Event record"),
      ("۷. گزارش","رخداد و شواهد","اولویت‌بندی و ثبت Audit","گزارش قابل دفاع")], [2.4,3.8,6.1,4.9],9.3)
    add_callout(d,"تفکیک مهم","Raw Data، Derived Features، Detection Decision و Incident/Event را در ساختار داده و پایگاه داده جدا نگه دارید.",PALE_BLUE,BLUE)

    add_heading(d,"۴. قرارداد داده و مدل حسگر",1)
    add_p(d,"هر اندازه‌گیری باید حداقل شناسه دستگاه و حسگر، مقدار، واحد، زمان رخداد، زمان دریافت و شناسه توالی یا پیام را مشخص کند. در پروژه‌های صنعتی، Context مانند وضعیت فرایند، بار، حالت راه‌اندازی و کالیبراسیون برای تفسیر ناهنجاری اهمیت دارد.")
    add_table(d,["فیلد","معنا","کنترل کیفیت"],[
      ("device_id / sensor_id","منبع اندازه‌گیری","شناسه معتبر و ثبت‌شده"),
      ("value / unit","مقدار و واحد","نوع عددی، واحد سازگار و محدوده مهندسی"),
      ("event_time","زمان وقوع اندازه‌گیری","UTC، ترتیب زمانی و نرخ نمونه‌برداری"),
      ("received_at","زمان دریافت در سامانه","محاسبه تأخیر و تشخیص Replay"),
      ("sequence / nonce","شناسه یکتا/توالی","عدم تکرار در پنجره معتبر"),
      ("quality / provenance","کیفیت و منشأ داده","نسخه Generator، کالیبراسیون، مسیر دریافت")], [4,6,7.2],9.5)
    add_p(d,"در نسخه آموزشی شبیه‌ساز، پنج نوع حسگر پایه با روابط فرایندی تقریبی استفاده می‌شود. این روابط برای تمرین مناسب‌اند، اما جایگزین مدل فرایندی یا کالیبراسیون واقعی نیستند.")

    add_heading(d,"۵. شش خانواده حمله و نشانه‌های قابل مشاهده",1)
    add_table(d,["حمله","الگوی اصلی","نشانه‌های داده","روش پایه"],[
      ("FDI","جایگزینی/تغییر مقدار","جهش، residual، ناسازگاری زمینه","Robust Z، Rate of Change، residual"),
      ("Replay","ارسال مجدد داده گذشته","Nonce تکراری، event_time قدیمی، توالی تکراری","Replay Guard و تحلیل زمان"),
      ("Freeze","ثابت‌ماندن خروجی","واریانس نزدیک صفر، توقف update","Window variance و run-length"),
      ("Drift","انحراف تدریجی","bias یا residual رو به رشد","EWMA، CUSUM، rolling median"),
      ("Spike","جهش کوتاه‌مدت","Δx بزرگ و بازگشت سریع","Rate of Change و Hampel"),
      ("Cross-sensor","تعارض بین حسگرها","نقض رابطه یا قید فرایندی","Residual و constraint checks")], [2.1,3.6,6.5,5],8.9)
    add_callout(d,"نکته ارزیابی","هر حمله را با سطح شدت، مدت، حسگر متأثر، زمان شروع و Seed مشخص کنید. فقط برچسب Dataset یا Metadata، خروجی تشخیص مستقل مدل محسوب نمی‌شود.",PALE_AMBER,AMBER)

    for atk in ATTACKS:
        add_heading(d,"۵."+atk['id']+" "+atk['fa'],2)
        add_p(d,"مکانیسم: "+atk['mechanism'])
        add_p(d,"نشانه‌ها: "+"؛ ".join(atk['signals']))
        add_p(d,"روش تشخیص: "+atk['methods'])
        add_p(d,"تمرین منتور: "+atk['lab'])
        add_callout(d,"محدودیت تفسیر",atk['pitfall'],PALE_RED,RED)

    add_heading(d,"۶. احراز هویت دستگاه و کنترل Replay",1)
    add_p(d,"برای هر دستگاه، کلید مستقل با آنتروپی کافی نگهداری کنید. Canonical Request باید در کلاینت و سرور دقیقاً یکسان ساخته شود؛ ترتیب فیلدها، UTF-8، مسیر و هش بدنه باید یک قرارداد واحد داشته باشند.")
    add_code(d,"METHOD\\nPATH\\nDEVICE_ID\\nKEY_ID\\nTIMESTAMP\\nNONCE\\nSHA256(BODY)")
    add_heading(d,"۶-۱. توالی اعتبارسنجی",2)
    add_bullets(d,["Device ID و Key ID را دریافت و کلید همان دستگاه را از Key Provider استخراج کنید.","Timestamp را با پنجره Clock Skew مقایسه کنید و Canonical Request را بسازید.","HMAC مورد انتظار را محاسبه و با مقایسه Constant-Time بررسی کنید.","Nonce را به‌صورت اتمیک ثبت کنید؛ تکرار آن در محدوده سیاست، نشانه Replay است.","پس از احراز هویت، Schema و واحدها را کنترل و پیام خام و Audit را ذخیره کنید."])
    add_heading(d,"۶-۲. وضعیت عملیاتی و مرز Production",2)
    add_p(d,"نمونه فعلی از HMAC برای امضای هر درخواست و MemoryReplayGuard تک‌پردازه‌ای استفاده می‌کند. این سازوکار آموزشی برای چند Worker یا چند میزبان کافی نیست؛ در محیط توزیع‌شده باید Nonce در Redis یا ذخیره‌ساز مشترک با ثبت اتمیک نگهداری شود. کلید خام نباید در Git قرار گیرد؛ برای استقرار واقعی از Secret Manager، Vault، KMS یا HSM و سیاست Rotation/Revocation استفاده کنید.")
    add_callout(d,"شفافیت قابلیت","در نسخه فعلی JWT، Refresh Token یا ورود کاربر انسانی پیاده‌سازی نشده است. HMAC امضای درخواست است و نباید به‌عنوان Bearer Token معرفی شود.",PALE_AMBER,AMBER)

    add_heading(d,"۷. مهندسی ویژگی و پیش‌پردازش",1)
    add_p(d,"ویژگی‌سازی باید رفتار سیگنال را در زمینه زمانی و عملیاتی بازنمایی کند. ابتدا قرارداد داده، واحد، زمان و Missingness را بررسی کنید؛ سپس ویژگی‌های پنجره‌ای، روند و روابط چندحسگری را بسازید.")
    add_code(d,"value_diff_1 = x(t) - x(t-1)\nrolling_mean = mean(x[t-w+1 : t])\nrolling_std  = std(x[t-w+1 : t])\nrate_of_change = value_diff_1 / elapsed_seconds")
    add_bullets(d,["زمان‌های event_time و received_at را مستقل نگه دارید.","پنجره‌ها را در مرز Train/Test قطع کنید تا نمونه‌های هم‌پوشان دو سوی Split نروند.","Scaling، imputation و انتخاب ویژگی فقط روی داده Train Fit شود.","ستون‌های label، attack_type، attack_event_id، original_value و سایر اطلاعات آینده/برچسب از ورودی مدل حذف شوند.","برای هر Feature، تعریف، واحد، پنجره و منطق محاسبه ثبت شود."])

    add_heading(d,"۸. راهبرد تشخیص: از Baseline تا مدل عمیق",1)
    add_table(d,["خانواده","نمونه روش","مزیت","ریسک/نیاز"],[
      ("آماری مقاوم","Robust Z-score، MAD، Rate of Change","سریع، توضیح‌پذیر، مناسب Baseline","حساس به آستانه و تغییر رژیم"),
      ("بدون‌نظارت","Isolation Forest، LOF، One-Class SVM","نیاز کمتر به برچسب حمله","تنظیم آلودگی و داده نماینده"),
      ("نظارت‌شده","Random Forest، SVM، XGBoost","طبقه‌بندی و اهمیت ویژگی","برچسب دقیق و کنترل Leakage"),
      ("توالی/عمیق","Autoencoder، LSTM، GRU","وابستگی زمانی و الگوی پنجره‌ای","داده کافی، زمان آموزش و Split زمانی"),
      ("ترکیبی","Rule + ML/DL + Event Correlation","پوشش مکمل و توضیح بهتر","کالیبراسیون و ممیزی تصمیم")], [2.7,4.5,4.9,5.1],9.2)
    add_callout(d,"اصل انتخاب مدل","ابتدا Baseline ساده و قابل توضیح بسازید. پیچیدگی مدل فقط زمانی توجیه دارد که روی Split سخت‌تر، بهبود پایدار و معنادار نشان دهد.",PALE_CYAN,CYAN)

    add_heading(d,"۹. دیتاست، کیفیت و حاکمیت داده",1)
    add_p(d,"برای دیتاست عمومی، مصنوعی یا واقعی، کارت مشخصات تهیه کنید: منبع، مجوز، نسخه، تاریخ دریافت، Hash، تعداد رکورد، دوره زمانی، شناسه حسگر، واحدها، برچسب‌ها و محدودیت‌های تعمیم. License مقاله لزوماً مجوز فایل خام داده نیست.")
    add_table(d,["کنترل","حداقل ثبت لازم"],[
      ("Provenance","منبع، URL، تاریخ، مالک/مجوز"),
      ("Integrity","SHA-256، نسخه و اندازه فایل"),
      ("Schema","نام ستون، نوع، واحد و Missingness"),
      ("Labels","تعریف Point/Event و روش برچسب‌گذاری"),
      ("Synthetic Data","Generator Version، Seed و سطح دشواری")], [4.1,13.1],9.8)
    add_p(d,"منابع قابل بررسی شامل SWaT، WADI، BATADAL، TON_IoT، HAI و Edge-IIoTset هستند. تناسب سناریو، مجوز و ساختار برچسب باید پیش از استفاده بررسی شود؛ هیچ‌کدام به‌صورت خودکار نماینده همه محیط‌های صنعتی نیستند.")

    add_heading(d,"۱۰. پایگاه داده و ثبت شواهد",1)
    add_p(d,"مدل داده باید حداقل دستگاه، حسگر، اندازه‌گیری، سناریو، نسخه دیتاست، رخداد، نتیجه تشخیص، هشدار، مدل و آزمایش را پوشش دهد. نگهداری داده خام و نتایج مشتق‌شده به‌صورت جداگانه، ممیزی و بازپخش آزمایش را ساده می‌کند.")
    add_table(d,["موجودیت","فیلدهای کلیدی پیشنهادی","هدف"],[
      ("Device/Sensor","device_id، sensor_id، type، unit","ثبت منبع و مشخصات حسگر"),
      ("Measurement","event_time، received_at، value، quality","ثبت خام و ترتیب زمانی"),
      ("Scenario/Dataset","scenario_id، seed، version، hash","بازتولید سناریو"),
      ("Detection/Event","score، label، attack_type، start/end","شاهد تشخیص نقطه و رخداد"),
      ("Model/Experiment","model_version، split، params، metrics","ردیابی ارزیابی و مدل")], [3,8,6.2],9.3)
    add_callout(d,"وضعیت فعلی","SQLite در مسیر آموزشی پیاده‌سازی شده است. Schema اولیه PostgreSQL وجود دارد، اما اتصال عملیاتی، Migration، کارایی و آزمون پذیرش PostgreSQL/TimescaleDB باید جداگانه انجام شود.",PALE_AMBER,AMBER)

    add_heading(d,"۱۱. طراحی آزمایش و جلوگیری از نشت داده",1)
    add_table(d,["Split","هدف","کنترل"],[
      ("Temporal Split","تعمیم به آینده","آموزش روی بازه قدیمی‌تر، آزمون روی بازه بعدی"),
      ("Device-Based Split","تعمیم به دستگاه دیده‌نشده","دستگاه‌های آزمون در Train حضور نداشته باشند"),
      ("Event/Scenario Split","تعمیم به رخداد/سناریوی جدید","یک رخداد یا نسخه سناریو بین دو بخش تقسیم نشود"),
      ("Window Boundary","جلوگیری از هم‌پوشانی","پنجره‌های یک سیگنال از مرز Train/Test عبور نکنند")], [3.2,5.2,8.8],9.5)
    add_bullets(d,["Seed و نسخه Generator برای همه اجراها ثبت شود.","آستانه‌ها و Hyperparameterها روی Validation تعیین شوند، نه Test.","نتایج چند Seed یا چند سناریو گزارش شوند؛ یک اجرای موفق کافی نیست.","Ablation، Baseline و تحلیل خطا در گزارش بیاید."])

    add_heading(d,"۱۲. معیارهای ارزیابی و گزارش",1)
    add_heading(d,"۱۲-۱. Point-Level",2)
    add_code(d,"Precision = TP / (TP + FP)\nRecall    = TP / (TP + FN)\nF1        = 2 * Precision * Recall / (Precision + Recall)\nFPR       = FP / (FP + TN)")
    add_heading(d,"۱۲-۲. Event-Level",2)
    add_bullets(d,["Event Recall و Event Precision با قانون تطبیق رخداد از پیش تعریف‌شده.","Detection Delay: زمان اولین هشدار معتبر منهای زمان شروع رخداد.","False Alarms per Time Unit برای سنجش بار هشدار عملیاتی.","Correct Sensor Identification و Correct Attack-Type Identification برای جزئیات تشخیص.","Point Label و Event Label دو سطح ارزیابی مستقل‌اند و نباید ادغام شوند."])
    add_callout(d,"از Accuracy فراتر بروید","در داده نامتوازن، Accuracy بالا ممکن است با Recall پایین برای حملات کم‌تعداد همراه باشد. ماتریس اغتشاش، PR-AUC، FPR، Event Recall و تأخیر را گزارش کنید.",PALE_BLUE,BLUE)

    add_heading(d,"۱۳. وضعیت پیاده‌سازی و مرز ادعاها",1)
    add_table(d,["قابلیت","وضعیت نسخه فعلی","توضیح دقیق"],[
      ("شبیه‌ساز و داده مصنوعی","پیاده‌سازی شده","پنج حسگر پایه، Seed و Metadata"),
      ("حملات","پیاده‌سازی شده","شش تبدیل آفلاین: FDI، Replay، Freeze، Drift، Spike، Cross-sensor"),
      ("احراز هویت","پیاده‌سازی ماژولی","HMAC دستگاه و Memory Replay Guard تک‌پردازه‌ای"),
      ("تشخیص آماری","پیاده‌سازی شده","Robust Z-score و Rate of Change"),
      ("مدل ML","اختیاری/نمونه","Isolation Forest و Random Forest در ماژول اختیاری"),
      ("ذخیره‌سازی","پیاده‌سازی شده","SQLite؛ PostgreSQL فقط Schema اولیه"),
      ("API/Dashboard/MQTT زنده","تکمیل نشده","نیازمند طراحی، پیاده‌سازی و آزمون پذیرش"),
      ("Deep Learning و مقایسه جامع","تکمیل نشده","نیازمند داده کافی، Pipeline و ارزیابی مستقل")], [4.1,3.8,9.3],9.1)
    add_callout(d,"قاعده انتشار علمی","نتایج دیتاست، Metadata و Label نباید با Prediction اشتباه گرفته شوند. فقط خروجی اجرای مدل با پروتکل مستند را به‌عنوان نتیجه عملکرد گزارش کنید.",PALE_RED,RED)

    add_heading(d,"۱۴. نقشه تدریس ۱۹ ماژولی",1)
    add_table(d,["کد","عنوان ماژول","خروجی ملموس"],[(f"{m[0]:02}",m[1],m[5]) for m in MODULES],[1.2,7.6,8.4],8.9)
    add_p(d,"پیشنهاد اجرایی: هر ماژول با یک سؤال مسئله‌محور آغاز شود، سپس مفهوم و مثال، تمرین کوتاه، مرور خطا و خروجی قابل ارزیابی داشته باشد. ماژول‌های ۰ تا ۳ صورت‌بندی، ۴ تا ۱۰ داده و تشخیص، ۱۱ تا ۱۵ زیرساخت و ارزیابی و ۱۶ تا ۱۸ پروژه و دفاع را پوشش می‌دهند.")

    add_heading(d,"۱۵. چک‌لیست تحویل تیم‌ها",1)
    add_table(d,["بخش گزارش","پرسش کنترل","شاهد قابل قبول"],[
      ("تعریف مسئله","کدام داده و کدام تهدید؟","دامنه، حسگر، مهاجم، فرضیات"),
      ("مرور روش‌ها","چرا این روش انتخاب شده؟","منابع معتبر و Baseline"),
      ("معماری","ورودی/خروجی هر جزء چیست؟","نمودار و مرز مسئولیت"),
      ("داده و آزمایش","نتیجه چگونه تکرار می‌شود؟","Dataset Card، Seed، Split، کد"),
      ("ارزیابی","آیا رخداد و نقطه جداگانه سنجیده شده؟","Metrics، خطاها و تحلیل"),
      ("محدودیت","چه چیزی هنوز پوشش داده نشده؟","محدودیت‌ها و برنامه توسعه"),
      ("ارائه","ادعاها با کدام شاهد پشتیبانی می‌شوند؟","اسلاید، دمو و گزارش")], [3.4,6.2,7.6],9.2)

    add_heading(d,"۱۶. پرسش‌های راهبردی داور و منتور",1)
    add_bullets(d,["چگونه جعل فیزیکی را از خطای اندازه‌گیری یا تغییر واقعی فرایند تفکیک می‌کنید؟","چرا HMAC برای کشف مقدار جعلی کافی نیست؟","Replay با تأخیر شبکه و retry مشروع چه تفاوتی دارد؟","آیا Train/Test از نظر زمان، دستگاه و رخداد مستقل هستند؟","چه شواهدی نشان می‌دهد مدل نوع حمله و حسگر متأثر را درست تشخیص داده است؟","عملکرد مدل در تغییر رژیم، Drift و داده گمشده چگونه سنجیده شده است؟","کدام اجزا اکنون اجرا می‌شوند و کدام فقط طرح توسعه‌اند؟"])
    add_callout(d,"آمادگی دفاع","منتور باید تیم را وادار کند برای هر ادعا یک شاهد، برای هر آزمایش یک پروتکل و برای هر محدودیت یک توضیح روشن ارائه دهد.",PALE_CYAN,CYAN)

    add_heading(d,"۱۷. منابع داده و مطالعه تکمیلی",1)
    refs=["SWaT: https://www.sutd.edu.sg/itrust/itrust-labs/datasets/dataset-characteristics/swat/","WADI: https://www.sutd.edu.sg/itrust/itrust-labs/datasets/dataset-characteristics/wadi/","BATADAL: https://www.batadal.net/data.html","TON_IoT: https://research.unsw.edu.au/projects/toniot-datasets","HAI Dataset: https://github.com/icsdataset/hai","Ferrag et al., Edge-IIoTset, IEEE Access, 2022, DOI: 10.1109/ACCESS.2022.3165809.","Moustafa et al., TON_IoT Telemetry Dataset, IEEE Access, 2020, DOI: 10.1109/ACCESS.2020.3022862."]
    add_bullets(d,refs)
    add_callout(d,"یادآوری پایانی","اعتماد به داده، فراتر از اعتماد به پیام است. راهکار قابل دفاع باید منشأ داده، زمینه فیزیکی، تازگی پیام، منطق تشخیص و کیفیت ارزیابی را یکجا پوشش دهد.",PALE_BLUE,BLUE)
    path=out/"IoT_Sensor_Integrity_Mentor_Handbook_FA_v1.3.docx"; d.save(path); return path

# ---------------- PPTX helpers ----------------
def rgb(hexstr): return PRGB.from_string(hexstr)
def rtl_ppt(p, align=PP_ALIGN.RIGHT):
    p.alignment=align
    pPr=p._p.get_or_add_pPr(); pPr.set('rtl','1')

def add_text(slide,text,x,y,w,h,size=18,color=INK,bold=False,align=PP_ALIGN.RIGHT,font=FONT,margin=0.07):
    sh=slide.shapes.add_textbox(PInches(x),PInches(y),PInches(w),PInches(h)); tf=sh.text_frame; tf.clear(); tf.word_wrap=True
    tf.margin_left=PInches(margin); tf.margin_right=PInches(margin); tf.margin_top=PInches(margin); tf.margin_bottom=PInches(margin); tf.vertical_anchor=MSO_ANCHOR.MIDDLE
    p=tf.paragraphs[0]; rtl_ppt(p,align); p.space_after=PPt(2)
    r=p.add_run(); r.text=text; r.font.name=font; r.font.size=PPt(size); r.font.bold=bold; r.font.color.rgb=rgb(color)
    return sh

def add_rect(slide,x,y,w,h,fill,outline=None,rounded=True,line_width=1):
    shape=slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,PInches(x),PInches(y),PInches(w),PInches(h))
    shape.fill.solid(); shape.fill.fore_color.rgb=rgb(fill)
    shape.line.color.rgb=rgb(outline or fill); shape.line.width=PPt(line_width)
    if rounded:
        try: shape.adjustments[0]=0.12
        except: pass
    return shape

def add_line(slide,x1,y1,x2,y2,color=CYAN,width=2,dash=False):
    ln=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,PInches(x1),PInches(y1),PInches(x2),PInches(y2)); ln.line.color.rgb=rgb(color); ln.line.width=PPt(width)
    if dash: ln.line.dash_style=MSO_LINE_DASH_STYLE.DASH
    return ln

def add_card(slide,x,y,w,h,title,body,accent=BLUE,fill=WHITE,title_size=17,body_size=12.8):
    add_rect(slide,x,y,w,h,fill,"D8E2ED",True,0.8)
    add_rect(slide,x+w-0.09,y+0.12,0.055,h-0.24,accent,accent,False,0)
    add_text(slide,title,x+0.18,y+0.12,w-0.42,0.38,title_size,NAVY,True)
    add_text(slide,body,x+0.18,y+0.55,w-0.42,h-0.64,body_size,SLATE,False)

def setup_slide(prs, dark=False, section="راهنمای منتور"):
    s=prs.slides.add_slide(prs.slide_layouts[6]); bg=s.background.fill; bg.solid(); bg.fore_color.rgb=rgb(NAVY if dark else PAPER)
    if not dark:
        add_rect(s,0,0,13.333,0.075,BLUE,BLUE,False,0)
        add_text(s,section,0.45,0.12,4.0,0.28,9,SLATE,True,PP_ALIGN.LEFT)
    return s

def slide_title(s,title,subtitle=None,dark=False):
    add_text(s,title,0.55,0.48,12.2,0.7,25,WHITE if dark else NAVY,True)
    add_line(s,0.6,1.28,12.72,1.28,CYAN if dark else "D6E0EA",2)
    if subtitle: add_text(s,subtitle,0.65,1.38,12.0,0.46,12, "D1E2F0" if dark else SLATE,False)

def footer(s,n,dark=False):
    col="B9C9D8" if dark else MUTED
    add_text(s,"یکپارچگی داده حسگرهای اینترنت اشیا",0.45,7.12,5.7,0.18,8,col,False,PP_ALIGN.LEFT)
    add_text(s,f"{n:02}",12.3,7.1,0.55,0.2,8,col,True,PP_ALIGN.RIGHT)

def add_bullet_panel(s,x,y,w,h,title,bullets,accent=BLUE,fill=WHITE):
    add_rect(s,x,y,w,h,fill,"D8E2ED",True,0.8)
    add_rect(s,x+w-0.08,y+0.12,0.045,h-0.24,accent,accent,False,0)
    add_text(s,title,x+0.18,y+0.12,w-0.38,0.38,16,NAVY,True)
    line="\n".join("•  "+a for a in bullets)
    add_text(s,line,x+0.22,y+0.58,w-0.48,h-0.7,12.2,INK,False)

def make_main_deck(out):
    p=Presentation(); p.slide_width=PInches(13.333); p.slide_height=PInches(7.5)
    # 1 cover
    s=setup_slide(p,True); add_rect(s,0.65,0.65,0.10,6.05,CYAN,CYAN,False,0)
    add_text(s,"راهنمای جامع منتور",1.1,0.95,6.5,0.45,16,"A8E8E1",True)
    add_text(s,"کشف هوشمند دستکاری و جعل\nداده‌های حسگرهای اینترنت اشیا",1.08,1.65,10.8,1.75,31,WHITE,True)
    add_text(s,"از مدل تهدید و زنجیره اعتماد تا تشخیص، ارزیابی و دفاع علمی",1.1,3.65,9.8,0.65,17,"C7D6E5",False)
    # cover graphic
    nodes=[(10.3,2.0,CYAN),(11.55,2.75,BLUE),(10.2,4.1,AMBER),(11.9,4.65,GREEN)]
    for (x,y,c) in nodes: add_rect(s,x,y,0.45,0.45,c,c,True,0)
    for i in range(len(nodes)-1): add_line(s,nodes[i][0]+.22,nodes[i][1]+.22,nodes[i+1][0]+.22,nodes[i+1][1]+.22,"5E7892",1.8)
    add_text(s,"تهیه‌کننده و مدرس اصلی: حمید یارعلی  |  نسخه ۱٫۳",1.1,6.25,8.2,0.35,11,"C7D6E5",False); footer(s,1,True)
    # 2 challenge
    s=setup_slide(p); slide_title(s,"مسئله اصلی، فقط قطع ارتباط نیست؛ ممکن است خود داده دروغ بگوید","هدف: سنجش اعتمادپذیری اندازه‌گیری، نه صرفاً زنده‌بودن اتصال")
    add_card(s,7.25,1.95,5.2,1.25,"۱ | داده جعلی","مقدار تغییر کرده، اما ظاهر پیام می‌تواند معتبر باشد.",BLUE)
    add_card(s,7.25,3.42,5.2,1.25,"۲ | داده قدیمی","اندازه‌گیری گذشته دوباره ارسال می‌شود.",AMBER)
    add_card(s,7.25,4.89,5.2,1.25,"۳ | رفتار ناسازگار","خروجی حسگر با زمان یا فرایند همخوانی ندارد.",CYAN)
    add_rect(s,.72,2.05,5.8,3.95,NAVY,NAVY,True,0)
    add_text(s,"پرسش محوری",1.0,2.35,5.1,.42,16,"A8E8E1",True)
    add_text(s,"اگر پیام بدون خطا به مرکز برسد،\nآیا مقدار آن الزاماً درست است؟",1.0,3.0,5.05,1.3,25,WHITE,True)
    add_text(s,"خیر؛ امضای معتبر، حقیقت فیزیکی را تضمین نمی‌کند.",1.0,4.75,5.05,.55,13,"D4E1EC",False)
    footer(s,2)
    # 3 trust layers
    s=setup_slide(p); slide_title(s,"چهار لایه اعتماد را جداگانه بررسی کنید","قبولی در یک لایه، قبولی در لایه‌های دیگر را تضمین نمی‌کند.")
    layers=[("هویت دستگاه","چه دستگاهی؟","کلید و شناسه",BLUE),("تمامیت پیام","آیا تغییر کرده؟","Hash / HMAC",CYAN),("تازگی پیام","آیا جدید است؟","Timestamp / Nonce",AMBER), ("صحت فیزیکی","آیا معقول است؟","قیود و چندحسگری",GREEN)]
    for i,(a,b,c,col) in enumerate(layers):
        x=.72+i*3.15
        add_rect(s,x,2.25,2.75,2.4,WHITE,"D8E2ED",True,.9)
        add_rect(s,x,2.25,2.75,.12,col,col,False,0)
        add_text(s,a,x+.18,2.68,2.35,.42,18,NAVY,True)
        add_text(s,b,x+.18,3.28,2.35,.34,13,SLATE,False)
        add_text(s,c,x+.18,3.9,2.35,.34,12,col,True,PP_ALIGN.RIGHT,FONT_LATIN)
    add_bullet_panel(s,.75,5.1,11.95,1.05,"نتیجه عملی",["دستگاه آلوده می‌تواند مقدار جعلی تولید کند و آن را با کلید معتبر امضا کند.","برای کشف جعل فیزیکی به تحلیل زمانی، زمینه فرایند و رابطه حسگرها نیاز است."],RED,PALE_RED)
    footer(s,3)
    # 4 architecture pipeline
    s=setup_slide(p); slide_title(s,"معماری مرجع: از پیام خام تا رخداد قابل ممیزی","هر مرحله ورودی، خروجی، مسئولیت و دلیل قبول/رد مشخص دارد.")
    stages=[("دریافت","Raw"), ("احراز هویت","HMAC"), ("اعتبارسنجی","Schema"), ("ویژگی‌سازی","Features"), ("تشخیص","Score"), ("هم‌بستگی","Event"), ("گزارش","Audit")]
    for i,(a,b) in enumerate(stages):
        x=.55+i*1.82; col=[BLUE,CYAN,AMBER,BLUE,GREEN,CYAN,NAVY2][i]
        add_rect(s,x,2.35,1.5,1.2,WHITE,"D8E2ED",True,.8)
        add_rect(s,x,2.35,1.5,.1,col,col,False,0)
        add_text(s,a,x+.08,2.68,1.34,.4,14,NAVY,True,PP_ALIGN.CENTER)
        add_text(s,b,x+.08,3.15,1.34,.22,10,col,True,PP_ALIGN.CENTER,FONT_LATIN)
        if i<6: add_text(s,"←",x+1.48,2.76,.35,.3,18,CYAN,True,PP_ALIGN.CENTER)
    add_card(s,.85,4.2,3.55,1.35,"مخزن داده خام","نسخه اصلی و زمان دریافت را حفظ کنید.",BLUE)
    add_card(s,4.88,4.2,3.55,1.35,"مخزن ویژگی","Featureها و نسخه Pipeline را ثبت کنید.",CYAN)
    add_card(s,8.91,4.2,3.55,1.35,"مخزن رخداد","Prediction، شواهد و Audit trail.",AMBER)
    add_text(s,"تفکیک Raw Data، Derived Features و Decision Record برای بازسازی نتیجه ضروری است.",1.0,6.0,11.3,.42,13,NAVY,True,PP_ALIGN.CENTER)
    footer(s,4)
    # 5 data contract
    s=setup_slide(p); slide_title(s,"قرارداد داده باید زمان، واحد و منشأ را حفظ کند","برای تشخیص Replay و تحلیل فیزیکی، مقدار به‌تنهایی کافی نیست.")
    headers=["فیلد","کارکرد","کنترل"]
    rows=[("device_id / sensor_id","شناسایی منبع","ثبت‌شده و معتبر"),("value / unit","مقدار اندازه‌گیری","نوع، واحد و محدوده"),("event_time","زمان رخداد","UTC و ترتیب زمانی"),("received_at","زمان دریافت","تأخیر و Replay"),("sequence / nonce","تازگی پیام","عدم تکرار"),("provenance","منشأ و کیفیت","نسخه و Seed")]
    x0=.82; y0=2.0; widths=[3.25,4.5,4.0]; x=x0
    for j,h in enumerate(headers):
        add_rect(s,x,y0,widths[j],.58,NAVY,NAVY,False,0); add_text(s,h,x+.12,y0+.07,widths[j]-.24,.38,13,WHITE,True,PP_ALIGN.CENTER); x+=widths[j]
    for i,row in enumerate(rows):
        x=x0; y=y0+.62+i*.57
        for j,val in enumerate(row):
            add_rect(s,x,y,widths[j],.52,WHITE if i%2 else PALE_BLUE,"D8E2ED",False,.6); add_text(s,val,x+.12,y+.05,widths[j]-.24,.4,12,INK,j==0,PP_ALIGN.CENTER); x+=widths[j]
    add_call=s
    add_text(s,"Replay ممکن است event_time قدیمی و received_at جدید داشته باشد؛ ادغام این دو زمان، نشانه کلیدی را از بین می‌برد.",1.0,6.2,11.4,.4,12,RED,True,PP_ALIGN.CENTER)
    footer(s,5)
    # 6 attacks
    s=setup_slide(p); slide_title(s,"شش خانواده دستکاری که باید مستقل پوشش داده شوند","برای هر خانواده: سناریو، زمان شروع، حسگر متأثر، شدت و Seed ثبت شود.")
    attack_cards=[("FDI","تزریق داده جعلی",BLUE),("Replay","بازپخش",AMBER),("Freeze","انجماد",CYAN),("Drift","رانش تدریجی",GREEN),("Spike","جهش",RED),("Cross-sensor","ناسازگاری چندحسگری",NAVY2)]
    for i,(en,fa,col) in enumerate(attack_cards):
        row=i//3; coln=i%3; x=.8+coln*4.15; y=2.0+row*1.8
        add_rect(s,x,y,3.65,1.35,WHITE,"D8E2ED",True,.8); add_rect(s,x,y,3.65,.11,col,col,False,0)
        add_text(s,en,x+.15,y+.28,3.35,.32,16,col,True,PP_ALIGN.LEFT,FONT_LATIN)
        add_text(s,fa,x+.15,y+.75,3.35,.35,17,NAVY,True)
    add_text(s,"برچسب Metadata تولیدکننده، جایگزین Prediction مستقل مدل نیست.",1.0,6.1,11.3,.38,13,RED,True,PP_ALIGN.CENTER)
    footer(s,6)
    # 7 visual time-series
    s=setup_slide(p); slide_title(s,"یک حمله ممکن است در نقطه، پنجره یا رابطه حسگرها دیده شود","سه مقیاس مشاهده را هم‌زمان بررسی کنید: مقدار، روند و زمینه.")
    # Chart panel
    add_rect(s,.8,1.95,7.4,4.35,WHITE,"D8E2ED",True,.8)
    add_text(s,"سیگنال مفهومی: داده سالم و بازه دستکاری",1.05,2.08,6.9,.35,13,NAVY,True)
    # axes
    add_line(s,1.35,5.55,7.75,5.55,SLATE,1); add_line(s,1.35,2.75,1.35,5.55,SLATE,1)
    vals=[3.95,3.8,3.9,3.65,3.75,3.6,3.85,3.9,3.7,3.8,3.85,3.75,3.7,3.9,3.8,3.7,3.85,3.9,3.75,3.8,3.7,3.95,3.8,3.7]
    for i in range(len(vals)-1):
        x1=1.55+i*.26; x2=1.55+(i+1)*.26; add_line(s,x1,vals[i],x2,vals[i+1],BLUE,2)
    # Highlight the attack interval, then redraw the signal over it so the line stays visible.
    add_rect(s,5.15,2.7,.85,2.95,PALE_RED,PALE_RED,False,0)
    for i in range(len(vals)-1):
        x1=1.55+i*.26; x2=1.55+(i+1)*.26; add_line(s,x1,vals[i],x2,vals[i+1],BLUE,2)
    add_line(s,5.2,3.9,5.48,2.95,RED,2.8); add_line(s,5.48,2.95,5.75,3.95,RED,2.8); add_line(s,5.75,3.95,6.0,3.82,BLUE,2)
    add_text(s,"بازه حمله",5.17,5.72,.82,.22,9,RED,True,PP_ALIGN.CENTER)
    add_bullet_panel(s,8.65,2.05,3.75,1.18,"نقطه‌ای",["جهش یا نرخ تغییر بالا"],BLUE)
    add_bullet_panel(s,8.65,3.48,3.75,1.18,"پنجره‌ای",["Freeze، Drift و روند"],CYAN)
    add_bullet_panel(s,8.65,4.91,3.75,1.18,"چندحسگری",["Residual و قید فرایندی"],AMBER)
    add_text(s,"این نمودار شماتیک آموزشی است؛ داده اندازه‌گیری واقعی یا نتیجه مدل نیست.",1.0,6.48,11.4,.22,9,SLATE,False,PP_ALIGN.CENTER)
    footer(s,7)
    # 8 replay timeline
    s=setup_slide(p); slide_title(s,"Replay را با دو ساعت و یک شناسه یکتا بررسی کنید","زمان رخداد با زمان دریافت تفاوت دارد؛ Nonce تکراری شاهد مستقل دیگری است.")
    add_card(s,.85,2.15,3.45,1.5,"پیام اصلی","event_time = 10:00\nreceived_at = 10:00\nnonce = N-41",BLUE,WHITE,15,12)
    add_card(s,4.95,2.15,3.45,1.5,"پیام بازپخش‌شده","event_time = 10:00\nreceived_at = 10:08\nnonce = N-41",RED,PALE_RED,15,12)
    add_card(s,9.05,2.15,3.45,1.5,"کنترل","Timestamp policy\nNonce store\nSequence window",CYAN,WHITE,15,12)
    add_line(s,4.3,2.92,4.95,2.92,RED,2); add_line(s,8.4,2.92,9.05,2.92,CYAN,2)
    add_bullet_panel(s,1.0,4.45,11.3,1.4,"نکته طراحی",["Replay Guard حافظه‌ای فقط برای نمونه تک‌پردازه‌ای مناسب است.","در چند Worker باید ثبت Nonce اتمیک و ماندگار در ذخیره‌ساز مشترک انجام شود.","Retry مشروع و تأخیر شبکه نباید بدون سیاست زمینه‌محور به‌عنوان حمله رد شوند."],AMBER,PALE_AMBER)
    footer(s,8)
    # 9 feature engineering
    s=setup_slide(p); slide_title(s,"ویژگی‌سازی باید زمینه را ببیند، نه فقط مقدار را","ویژگی‌ها را با تعریف، واحد، پنجره و منشأ نسخه‌بندی کنید.")
    formula=[("اختلاف نمونه‌ای","Δx = x(t) − x(t−1)",BLUE),("آمار پنجره‌ای","mean / std / median",CYAN),("نرخ تغییر","Δx / Δt",AMBER),("رابطه حسگرها","residual / constraint",GREEN)]
    for i,(a,b,c) in enumerate(formula):
        x=.8+i*3.13; add_card(s,x,2.15,2.72,1.55,a,b,c,WHITE,16,14)
    add_bullet_panel(s,.95,4.25,5.55,1.55,"حفظ شواهد",["Raw data حذف نشود.","event_time و received_at مستقل بمانند.","کیفیت و Missingness ثبت شود."],CYAN)
    add_bullet_panel(s,6.8,4.25,5.55,1.55,"جلوگیری از Leakage",["Label و attack metadata ورودی مدل نشود.","Scaling و Selection فقط روی Train Fit شود.","پنجره هم‌پوشان از مرز Split عبور نکند."],RED,PALE_RED)
    footer(s,9)
    # 10 detector ladder
    s=setup_slide(p); slide_title(s,"مسیر انتخاب مدل: از Baseline قابل توضیح شروع کنید","روش پیچیده‌تر فقط وقتی ارزش دارد که روی آزمون سخت‌تر بهبود پایدار بسازد.")
    levels=[("۱ | آماری","Robust Z-score\nRate of Change\nWindow variance",BLUE),("۲ | کلاسیک ML","Isolation Forest\nRandom Forest\nSVM / LOF",CYAN),("۳ | توالی/عمیق","Autoencoder\nLSTM / GRU",AMBER), ("۴ | ترکیبی","Rules + Models\nEvent correlation",GREEN)]
    for i,(title,body,col) in enumerate(levels):
        x=.75+i*3.15; add_rect(s,x,2.0,2.75,2.65,WHITE,"D8E2ED",True,.8); add_rect(s,x,2,.12,2.65,col,col,False,0)
        add_text(s,title,x+.23,2.25,2.3,.4,16,NAVY,True); add_text(s,body,x+.23,2.9,2.25,1.35,14,col,True,PP_ALIGN.RIGHT,FONT_LATIN)
    add_text(s,"در نسخه فعلی: Robust Z-score و Rate of Change اجرا می‌شوند؛ Isolation Forest و Random Forest در ماژول اختیاری هستند.",.9,5.35,11.65,.75,13,RED,True,PP_ALIGN.CENTER)
    footer(s,10)
    # 11 multi-sensor
    s=setup_slide(p); slide_title(s,"همجوشی چندحسگری: ناسازگاری را در زمینه فرایند بسنجید","رابطه آماری به‌تنهایی قانون فیزیکی نیست؛ فرضیه باید مهندسی و قابل دفاع باشد.")
    # flow graph
    points=[(2.0,3.0,"حسگر A",BLUE),(5.4,2.1,"حسگر B",CYAN),(5.4,4.2,"حسگر C",AMBER),(9.0,3.1,"Residual",GREEN)]
    for x,y,t,c in points: add_rect(s,x,y,2.0,.95,WHITE,"D8E2ED",True,.8); add_text(s,t,x+.12,y+.2,1.75,.5,16,c,True,PP_ALIGN.CENTER)
    add_line(s,4.0,3.45,5.4,2.6,BLUE,2); add_line(s,4.0,3.45,5.4,4.65,BLUE,2); add_line(s,7.4,2.6,9.0,3.45,CYAN,2); add_line(s,7.4,4.65,9.0,3.45,AMBER,2)
    add_text(s,"مدل زمینه / قید فرایندی",4.65,5.6,4.0,.35,13,NAVY,True,PP_ALIGN.CENTER)
    add_text(s,"ورودی‌های مستقل + زمان‌بندی + واحد + وضعیت عملیات",3.25,6.05,6.9,.3,11,SLATE,False,PP_ALIGN.CENTER)
    footer(s,11)
    # 12 datasets
    s=setup_slide(p); slide_title(s,"دیتاست باید کارت مشخصات و منشأ قابل ممیزی داشته باشد","داده عمومی، مصنوعی و واقعی هرکدام محدودیت‌های تعمیم متفاوت دارند.")
    items=[("Source & License","منبع، مجوز، تاریخ دریافت",BLUE),("Integrity","SHA-256، نسخه فایل",CYAN),("Schema","واحد، نرخ نمونه‌برداری، Missingness",AMBER),("Labels","تعریف Point و Event",RED),("Synthetic metadata","Generator، Seed، Difficulty",GREEN)]
    for i,(a,b,c) in enumerate(items):
        x=.85+i*2.48; add_card(s,x,2.25,2.12,1.85,a,b,c,WHITE,13.5,11.3)
    add_bullet_panel(s,1.0,4.75,11.25,1.35,"منابع قابل بررسی",["SWaT، WADI، BATADAL، TON_IoT، HAI و Edge-IIoTset؛ قبل از استفاده License، ساختار برچسب و تناسب با کاربرد را کنترل کنید.","برای داده مصنوعی، Seed و نسخه Generator بخشی از شواهد آزمایش است."],BLUE)
    footer(s,12)
    # 13 db
    s=setup_slide(p); slide_title(s,"داده خام، رخداد و نتیجه مدل را در ساختار جدا نگه دارید","ثبت زنجیره منشأ و نتیجه، بازسازی و ممیزی آزمایش را ممکن می‌کند.")
    db=[("Device / Sensor","هویت و مشخصات",BLUE),("Measurement","مقدار و زمان‌ها",CYAN),("Scenario / Dataset","Seed و نسخه",AMBER),("Detection / Event","امتیاز و رخداد",GREEN),("Model / Experiment","پارامتر و معیار",NAVY2)]
    for i,(a,b,c) in enumerate(db):
        x=.65+i*2.55; add_rect(s,x,2.4,2.15,1.55,WHITE,"D8E2ED",True,.8); add_rect(s,x,2.4,2.15,.1,c,c,False,0); add_text(s,a,x+.1,2.78,1.95,.42,13,c,True,PP_ALIGN.CENTER,FONT_LATIN); add_text(s,b,x+.1,3.35,1.95,.32,11,SLATE,False,PP_ALIGN.CENTER)
        if i<4: add_text(s,"↔",x+2.16,2.94,.35,.3,16,CYAN,True,PP_ALIGN.CENTER)
    add_text(s,"وضعیت فعلی: SQLite عملیاتی | PostgreSQL در حد Schema اولیه | Dashboard و API زنده تکمیل نشده‌اند.",1.0,5.25,11.2,.65,13,RED,True,PP_ALIGN.CENTER)
    footer(s,13)
    # 14 no leakage
    s=setup_slide(p); slide_title(s,"ارزیابی منصفانه به Split بدون نشت نیاز دارد","واحد جداسازی باید با سناریوی تعمیم مورد انتظار سازگار باشد.")
    splits=[("Temporal","تعمیم به آینده","آموزش قدیمی‌تر، آزمون جدیدتر",BLUE),("Device-based","دستگاه جدید","دستگاه آزمون در Train نباشد",CYAN),("Event-based","حمله/سناریوی جدید","یک رخداد بین دو Split تقسیم نشود",AMBER)]
    for i,(a,b,c,col) in enumerate(splits):
        x=.95+i*4.05; add_card(s,x,2.35,3.55,2.0,a,b+"\n"+c,col,WHITE,16,13)
    add_bullet_panel(s,1.0,4.9,11.1,1.15,"کنترل‌های ثابت",["Scaling، imputation، feature selection و threshold فقط با Train/Validation تنظیم شوند.","پنجره هم‌پوشان از مرز آموزش و آزمون عبور نکند؛ Seed و نسخه داده ثبت شود."],RED,PALE_RED)
    footer(s,14)
    # 15 metrics
    s=setup_slide(p); slide_title(s,"ارزیابی را در دو سطح Point و Event گزارش کنید","Accuracy به‌تنهایی رفتار عملیاتی Detector را نشان نمی‌دهد.")
    add_card(s,.9,2.05,5.4,2.15,"Point-level","Precision • Recall • F1\nFalse Positive Rate • PR-AUC\nماتریس اغتشاش",BLUE,WHITE,17,14)
    add_card(s,7.0,2.05,5.4,2.15,"Event-level","Event Precision / Recall\nDetection Delay\nFalse Alarms per Time Unit\nحسگر و نوع حمله درست",CYAN,WHITE,17,13.5)
    add_text(s,"قانون تطبیق رخداد (matching rule) باید پیش از اجرای آزمایش تعریف شود.",1.0,4.75,11.4,.4,14,RED,True,PP_ALIGN.CENTER)
    add_text(s,"در داده نامتوازن، معیارهای مبتنی بر Precision–Recall و نرخ هشدار کاذب را جدی بگیرید.",1.0,5.35,11.4,.55,13,SLATE,False,PP_ALIGN.CENTER)
    footer(s,15)
    # 16 score
    s=setup_slide(p); slide_title(s,"معیار رسمی مسابقه: ۱۰۰ امتیاز پایه + ۴۰ امتیاز تشویقی","الزام پایه با امتیاز تشویقی یکی نیست؛ این تفکیک را به تیم‌ها آموزش دهید.")
    add_rect(s,.95,2.05,6.3,3.45,NAVY,NAVY,True,0); add_text(s,"۱۰۰",1.25,2.4,5.6,1.0,44,WHITE,True,PP_ALIGN.CENTER); add_text(s,"امتیاز پایه",1.25,3.5,5.6,.5,21,"A8E8E1",True,PP_ALIGN.CENTER); add_text(s,"تعریف مسئله • نیازسنجی • طراحی محیط آزمایش\nسناریوها • چارچوب ارزیابی",1.4,4.25,5.3,.8,14,WHITE,False,PP_ALIGN.CENTER)
    add_rect(s,7.85,2.05,4.5,3.45,PALE_AMBER,"E9D9B6",True,1); add_text(s,"۴۰",8.1,2.4,4.0,1.0,42,AMBER,True,PP_ALIGN.CENTER); add_text(s,"امتیاز تشویقی",8.1,3.5,4.0,.5,20,NAVY,True,PP_ALIGN.CENTER); add_text(s,"پیاده‌سازی/شبیه‌سازی\nنتیجه کمی • جزئیات حمله و حسگر\nنوآوری فنی",8.2,4.15,3.8,.9,13,INK,False,PP_ALIGN.CENTER)
    add_text(s,"پروپوزال پیاده‌سازی را شرط امتیاز پایه قرار نداده است؛ اجرای معتبر برای امتیاز تشویقی ارزش دارد.",.9,5.9,11.55,.6,12.5,RED,True,PP_ALIGN.CENTER)
    footer(s,16)
    # 17 current status
    s=setup_slide(p); slide_title(s,"آنچه اکنون وجود دارد را از نقشه توسعه جدا کنید","شفافیت فنی، بخشی از کیفیت علمی و اعتبار ارائه است.")
    add_bullet_panel(s,.85,2.0,5.55,3.65,"پیاده‌سازی موجود",["شبیه‌ساز پنج حسگر پایه و داده مصنوعی","شش تبدیل حمله آفلاین","HMAC دستگاه و Replay Guard حافظه‌ای","Robust Z-score و Rate of Change","Isolation Forest و Random Forest در ماژول اختیاری","ارزیابی و ذخیره‌سازی SQLite"],GREEN,PALE_CYAN)
    add_bullet_panel(s,6.85,2.0,5.55,3.65,"نیازمند توسعه/آزمون",["Replay Store توزیع‌شده و مدیریت کلید Production","API وب، داشبورد و MQTT زنده","PostgreSQL/Timescale عملیاتی","مقایسه جامع Deep Learning","آزمون پذیرش و Benchmark مستقل"],AMBER,PALE_AMBER)
    add_text(s,"هر قابلیت را با وضعیت، شاهد کد، تست و محدودیت مستند کنید.",1.0,6.05,11.4,.35,13,NAVY,True,PP_ALIGN.CENTER)
    footer(s,17)
    # 18 final
    s=setup_slide(p,True); slide_title(s,"اعتماد به داده، فراتر از اعتماد به پیام است.","تحویل قابل دفاع یعنی مسئله روشن، شواهد قابل بازتولید و محدودیت‌های صریح.",True)
    add_card(s,.9,2.05,3.55,1.55,"۱ | صورت‌بندی","سناریو و تهدید مشخص",CYAN,NAVY2,16,13)
    add_card(s,4.9,2.05,3.55,1.55,"۲ | شواهد","داده، مدل و آزمایش",BLUE,NAVY2,16,13)
    add_card(s,8.9,2.05,3.55,1.55,"۳ | دفاع","نتیجه و محدودیت",AMBER,NAVY2,16,13)
    add_text(s,"ممنون از توجه شما",1.1,4.65,11,.65,25,WHITE,True,PP_ALIGN.CENTER)
    add_text(s,"حمید یارعلی  •  راهنمای منتور  •  نسخه ۱٫۳",1.1,5.55,11,.35,12,"C7D6E5",False,PP_ALIGN.CENTER)
    footer(s,18,True)
    path=out/"IoT_Sensor_Integrity_Mentor_Deck_FA_v1.3.pptx"; p.save(path); return path


def make_module_deck(out):
    p=Presentation(); p.slide_width=PInches(13.333); p.slide_height=PInches(7.5)
    s=setup_slide(p,True); add_rect(s,.65,.65,.1,6.0,CYAN,CYAN,False,0)
    add_text(s,"برنامه آموزشی منتور",1.05,1.0,6,.45,16,"A8E8E1",True)
    add_text(s,"۱۹ ماژول برای طراحی،\nپیاده‌سازی و دفاع علمی",1.05,1.8,9.9,1.5,32,WHITE,True)
    add_text(s,"از مبانی IoT و مدل تهدید تا آزمایش، ارزیابی و نوآوری",1.1,3.65,9.7,.5,16,"C7D6E5",False)
    groups=[("صورت‌بندی و امنیت","ماژول ۰۰ تا ۰۳",BLUE),("داده و تشخیص","ماژول ۰۴ تا ۱۰",CYAN),("زیرساخت و ارزیابی","ماژول ۱۱ تا ۱۵",AMBER),("پروژه و پژوهش","ماژول ۱۶ تا ۱۸",GREEN)]
    for i,(a,b,c) in enumerate(groups):
        x=1.1+i*3.0; add_card(s,x,5.15,2.55,1.0,a,b,c,NAVY2,13,11)
    footer(s,1,True)
    for i,m in enumerate(MODULES,1):
        mid,title,obj,topics,lab,deliverable,pitfall=m
        s=setup_slide(p); slide_title(s,f"ماژول {mid:02d} | {title}",obj)
        add_card(s,8.8,2.0,3.55,2.35,"مفهوم و محتوای کلیدی",topics,BLUE,WHITE,15,13)
        add_card(s,4.9,2.0,3.55,2.35,"تمرین کارگاهی",lab,CYAN,WHITE,15,13)
        add_card(s,1.0,2.0,3.55,2.35,"خروجی قابل ارزیابی",deliverable,GREEN,WHITE,15,13)
        add_bullet_panel(s,1.0,4.9,11.35,1.1,"نکته منتور",[pitfall],AMBER,PALE_AMBER)
        add_text(s,f"جایگاه در مسیر: {('صورت‌بندی و امنیت' if mid<=3 else 'داده و تشخیص' if mid<=10 else 'زیرساخت و ارزیابی' if mid<=15 else 'پروژه و پژوهش')}  |  ماژول {mid:02d} از ۱۸",1.1,6.35,11.1,.26,10,SLATE,False,PP_ALIGN.CENTER)
        footer(s,i+1)
    path=out/"IoT_Sensor_Integrity_19_Module_Training_Deck_FA_v1.3.pptx"; p.save(path); return path

# ---------------- Speaker script ----------------
SPEAKER = [
 ("افتتاح و صورت مسئله","۰:۵۰","موضوع ارائه کشف هوشمند دستکاری و جعل داده حسگرهای IoT است. مسئله فقط قطع ارتباط یا نفوذ به شبکه نیست؛ ممکن است پیام به‌درستی منتقل شود اما مقدار اندازه‌گیری جعلی، قدیمی یا ناسازگار باشد. مسیر ارائه را از تعریف مسئله تا ارزیابی و مرز پیاده‌سازی مرور می‌کنم.","تفاوت سلامت اتصال و سلامت داده چیست؟"),
 ("سه الگوی اصلی خطا","۱:۰۰","داده می‌تواند مستقیماً تغییر داده شود، از گذشته بازپخش شود یا با شرایط زمانی و فرایندی سازگار نباشد. همین تفکیک نشان می‌دهد که یک کنترل امنیتی واحد برای همه سناریوها کافی نیست.","آیا داده‌ای با قالب معتبر می‌تواند نادرست باشد؟"),
 ("چهار لایه اعتماد","۱:۱۰","هویت دستگاه، تمامیت پیام، تازگی و ترتیب، و صحت فیزیکی باید جداگانه بررسی شوند. HMAC پاسخ دو پرسش اول را در چارچوب کلید معتبر پوشش می‌دهد، اما مقدار فیزیکی را تضمین نمی‌کند.","کدام لایه برای تشخیص مقدار جعلی ضروری است؟"),
 ("معماری مرجع","۱:۱۰","جریان از دریافت و ذخیره خام شروع می‌شود، از احراز هویت و اعتبارسنجی می‌گذرد، ویژگی‌ها ساخته می‌شوند، Detector تصمیم می‌گیرد و سپس هشدارها به رخداد تبدیل می‌شوند. هر مرحله باید ورودی، خروجی و دلیل خود را ثبت کند.","چرا داده خام را جدا نگه می‌داریم؟"),
 ("قرارداد داده","۰:۵۵","برای تحلیل درست، علاوه بر مقدار باید شناسه حسگر، واحد، event_time، received_at، Sequence و منشأ داده داشته باشیم. به‌ویژه در Replay، تفاوت زمان رخداد و زمان دریافت سرنخ مهمی است.","اگر دو زمان را یکی کنیم چه چیزی را از دست می‌دهیم؟"),
 ("شش خانواده حمله","۱:۱۵","شش خانواده اصلی شامل تزریق داده جعلی، بازپخش، انجماد، رانش تدریجی، جهش و ناسازگاری چندحسگری هستند. باید برای هرکدام سناریو و معیار مستقل تعریف شود، زیرا الگوی مشاهده و زمان تشخیص متفاوت است.","کدام حمله ممکن است مقدار معقول اما قدیمی داشته باشد؟"),
 ("نشانه‌های زمانی","۱:۰۰","برخی حملات در یک نقطه مشخص می‌شوند، برخی در پنجره زمانی و برخی فقط در رابطه بین حسگرها. نمودار این اسلاید شماتیک آموزشی است و نتیجه واقعی مدل نیست؛ در ارزیابی باید داده و برچسب مستند باشد.","چرا تحلیل پنجره‌ای برای Freeze مفید است؟"),
 ("جزئیات Replay","۱:۰۰","برای Replay دو کنترل مکمل لازم است: Timestamp و Nonce یا Sequence. بازپخش می‌تواند با event_time قدیمی و received_at جدید دیده شود. ذخیره‌ساز حافظه‌ای فقط برای نمونه تک‌پردازه‌ای است و در معماری توزیع‌شده کفایت نمی‌کند.","تفاوت Retry مشروع با Replay مخرب چیست؟"),
 ("مهندسی ویژگی","۱:۱۰","اختلاف نمونه، نرخ تغییر، میانگین و انحراف پنجره‌ای و residual بین حسگرها ویژگی‌های پایه‌اند. نکته حیاتی جلوگیری از نشت برچسب است؛ ستون‌هایی مانند label و attack_type نباید ورودی مدل باشند.","چرا Scaling باید فقط روی Train Fit شود؟"),
 ("انتخاب Detector","۱:۱۵","بهتر است از Baseline آماری قابل توضیح شروع کنیم و سپس ML یا DL را با Split سخت‌تر بیازماییم. در نسخه فعلی، Robust Z-score و Rate of Change پیاده‌سازی شده‌اند و Isolation Forest و Random Forest در مسیر اختیاری قرار دارند.","چه زمانی پیچیدگی مدل ارزش هزینه را دارد؟"),
 ("همجوشی چندحسگری","۰:۵۵","ناسازگاری ممکن است فقط وقتی آشکار شود که چند اندازه‌گیری کنار هم دیده شوند. اما همبستگی آماری الزاماً قید فیزیکی نیست؛ باید رابطه و تأخیرها بر اساس فرایند تعریف شوند.","یک رابطه معتبر بین دو حسگر را چگونه مستند می‌کنیم؟"),
 ("دیتاست و منشأ","۰:۵۵","برای هر دیتاست باید منبع، مجوز، Hash، نسخه، ساختار برچسب و محدودیت تعمیم ثبت شود. در داده مصنوعی نیز Seed و نسخه Generator ضروری‌اند؛ داده مصنوعی شاهد عملکرد صنعتی نیست.","چه چیزی بازتولیدپذیری را ممکن می‌کند؟"),
 ("پایگاه داده","۰:۵۵","داده اندازه‌گیری، سناریو، نتیجه تشخیص، رخداد و نسخه مدل باید به شکل قابل ردیابی ذخیره شوند. در نسخه فعلی SQLite اجرایی است و PostgreSQL در حد Schema اولیه قرار دارد.","چرا تصمیم مدل باید به نسخه مدل و داده وصل باشد؟"),
 ("Split و نشت داده","۱:۱۰","برای سنجش تعمیم به آینده از Temporal Split، برای دستگاه جدید Device Split و برای رخداد جدید Event Split استفاده می‌کنیم. پنجره‌های هم‌پوشان نباید بین Train و Test پخش شوند.","کدام Split به ادعای تعمیم تیم نزدیک‌تر است؟"),
 ("معیارهای ارزیابی","۱:۱۰","معیار Point-level با Precision، Recall، F1 و FPR ارزیابی می‌شود. در سطح رخداد، Recall رخداد، تأخیر تشخیص، تعداد هشدار کاذب در واحد زمان و شناسایی درست حسگر اهمیت دارند.","چرا Accuracy به تنهایی کافی نیست؟"),
 ("امتیاز رسمی","۱:۰۰","امتیاز پایه ۱۰۰ است و طراحی محیط آزمایش و چارچوب ارزیابی را می‌سنجد. ۴۰ امتیاز تشویقی به پیاده‌سازی یا شبیه‌سازی، نتایج کمی، تشخیص جزئیات حمله و نوآوری اختصاص دارد. پس طراحی دقیق را با اجرای عملی یکی نگیریم.","کدام موارد برای امتیاز پایه لازم‌اند؟"),
 ("وضعیت واقعی پیاده‌سازی","۱:۱۰","در نمونه فعلی، شبیه‌ساز پنج حسگر، شش حمله آفلاین، HMAC، Detectorهای پایه و SQLite وجود دارند. API زنده، داشبورد، PostgreSQL عملیاتی، Replay Store توزیع‌شده و مقایسه جامع Deep Learning هنوز در مسیر توسعه‌اند.","چرا باید وضعیت اجرا را شفاف گفت؟"),
 ("جمع‌بندی و پرسش","۰:۵۰","راهکار قابل دفاع باید چهار لایه اعتماد، شش خانواده حمله، داده قابل ممیزی، Split بدون نشت و معیارهای نقطه‌ای و رخدادی را پوشش دهد. ادعا باید متناسب با شواهد باشد و محدودیت‌ها بخشی از گزارش علمی هستند.","از هر ادعای فنی چه شاهدی ارائه می‌کنید؟"),
]

def build_speaker(out):
    d=init_doc("متن سخنرانی منتور")
    cover(d,"متن کامل سخنرانی منتور","هماهنگ با ارائه ۱۸ اسلایدی نسخه ۱٫۳","راهنمای اجرا، زمان‌بندی و پرسش تعاملی")
    add_heading(d,"راهنمای اجرا",1)
    add_bullets(d,["زمان پیشنهادی کل: حدود ۱۸ تا ۲۰ دقیقه؛ با پرسش و گفت‌وگو قابل افزایش است.","متن هر اسلاید را با بیان طبیعی ارائه کنید؛ لازم نیست عیناً خوانده شود.","نمودارهای مفهومی را به‌عنوان مثال آموزشی معرفی کنید، نه نتیجه تجربی.","در بیان وضعیت فنی، قابلیت پیاده‌سازی‌شده را از مسیر توسعه جدا کنید."])
    add_table(d,["اسلاید","موضوع","زمان پیشنهادی"],[(str(i+1),x[0],x[1]) for i,x in enumerate(SPEAKER)],[2.2,10.5,3.3],9.5)
    for i,(title,timing,body,question) in enumerate(SPEAKER,1):
        add_heading(d,f"اسلاید {i:02d} | {title}",2)
        add_callout(d,"زمان",timing,PALE_CYAN,CYAN)
        add_p(d,body,12)
        add_callout(d,"پرسش تعاملی",question,PALE_AMBER,AMBER)
    add_heading(d,"پاسخ به پرسش‌های احتمالی داور",1)
    qa=[
      ("آیا HMAC می‌تواند جعل مقدار حسگر را کشف کند؟","خیر؛ HMAC هویت کلید و تمامیت پیام را می‌سنجد. اگر دستگاه معتبر مقدار جعلی تولید و امضا کند، کنترل‌های فیزیکی و زمانی لازم است."),
      ("چرا Replay با جهش یکی نیست؟","در Replay مقدار ممکن است طبیعی باشد؛ تازگی، ترتیب و اختلاف event_time با received_at سرنخ اصلی است."),
      ("چگونه از نشت داده جلوگیری می‌کنید؟","Split زمانی/دستگاهی/رخدادی، Fit کردن پیش‌پردازش فقط روی Train و جلوگیری از عبور پنجره‌های هم‌پوشان از مرز Split."),
      ("آیا PostgreSQL یا Deep Learning اکنون اجرا می‌شود؟","در نسخه فعلی SQLite مسیر اجرایی است؛ PostgreSQL فقط Schema اولیه دارد و Deep Learning در وضعیت توسعه/آموزش قرار دارد."),
    ]
    add_table(d,["پرسش","پاسخ دقیق"],qa,[5.0,11.0],9.8)
    path=out/"IoT_Sensor_Integrity_Mentor_Speaker_Script_FA_v1.3.docx"; d.save(path); return path

# ---------------- Handouts ----------------
def build_module_handout(m,out):
    mid,title,obj,topics,lab,deliverable,pitfall=m
    d=init_doc(f"ماژول {mid:02d}")
    cover(d,f"ماژول {mid:02d} | {title}",obj,"جزوه مستقل آموزشی و کارگاهی")
    add_heading(d,"۱. هدف یادگیری",1); add_p(d,obj)
    add_heading(d,"۲. سرفصل‌های جلسه",1); add_bullets(d,[x.strip() for x in topics.split("؛")])
    add_heading(d,"۳. سناریوی کارگاهی",1); add_p(d,lab)
    add_heading(d,"۴. خروجی مورد انتظار",1); add_callout(d,"تحویل تیم",deliverable,PALE_CYAN,CYAN)
    add_heading(d,"۵. راهنمای منتور",1); add_callout(d,"نکته کلیدی",pitfall,PALE_AMBER,AMBER)
    add_heading(d,"۶. پرسش‌های سنجش یادگیری",1)
    qs=[f"در این ماژول، مسئله اصلی چیست و چرا برای یکپارچگی داده حسگر اهمیت دارد؟",f"چه فرضیاتی باید پیش از اجرای تمرین ثبت شوند؟",f"چه خطایی ممکن است نتیجه را خوش‌بینانه یا گمراه‌کننده کند؟",f"کدام شاهد نشان می‌دهد خروجی ماژول قابل ارزیابی است؟"]
    add_bullets(d,qs)
    add_heading(d,"۷. چک‌لیست ارزیابی",1)
    add_table(d,["معیار","حداقل انتظار"],[("تعریف مسئله","دامنه و فرضیات روشن"),("روش","گام‌ها و دلیل انتخاب مستند"),("بازتولیدپذیری","ورودی، نسخه و Seed ثبت"),("تحلیل","خطاها و محدودیت‌ها بیان")],[4.3,12.7],9.5)
    path=out/f"Module_{mid:02d}_FA_v1.3.docx"; d.save(path); return path

def build_attack_handout(a,out):
    d=init_doc(f"راهنمای حمله {a['id']}")
    cover(d,a['fa'],a['en'],"راهنمای مستقل تحلیل سناریو و تشخیص")
    add_heading(d,"۱. تعریف و مکانیسم",1); add_p(d,a['mechanism'])
    add_heading(d,"۲. نشانه‌های قابل مشاهده",1); add_bullets(d,a['signals'])
    add_heading(d,"۳. روش‌های تشخیص پیشنهادی",1); add_p(d,a['methods'])
    add_heading(d,"۴. تمرین کارگاهی",1); add_p(d,a['lab'])
    add_heading(d,"۵. محدودیت تفسیر",1); add_callout(d,"هشدار علمی",a['pitfall'],PALE_RED,RED)
    add_heading(d,"۶. راهکارهای کنترل و کاهش ریسک",1); add_p(d,a['mitigation'])
    add_heading(d,"۷. معیار ارزیابی",1)
    add_table(d,["سطح","موارد ثبت"],[("Point-level","Precision، Recall، F1، FPR و ماتریس اغتشاش"),("Event-level","Event Recall، Event Precision، Detection Delay"),("Operational","هشدار کاذب در واحد زمان و شناسایی حسگر"),("Reproducibility","Seed، نسخه داده، شدت، زمان و حسگر متأثر")],[3.3,13.7],9.5)
    add_heading(d,"۸. پرسش‌های منتور",1)
    add_bullets(d,["چه چیزی این سناریو را از خطای طبیعی حسگر متمایز می‌کند؟","کدام فیلد زمانی یا زمینه‌ای برای تشخیص ضروری است؟","چگونه تشخیص را بدون نشت برچسب ارزیابی می‌کنید؟","کدام کنترل پیشگیرانه و کدام کنترل کشف‌محور لازم است؟"])
    path=out/f"Attack_{a['id']}_{re.sub(r'[^A-Za-z0-9]+','_',a['en']).strip('_')}_FA_v1.3.docx"; d.save(path); return path

# ---------------- Build and export ----------------
def convert_group(files,out,profile):
    if not files: return
    cmd=["libreoffice","-env:UserInstallation=file://"+str(profile),"--headless","--convert-to","pdf","--outdir",str(out)] + [str(x) for x in files]
    run=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=240)
    if run.returncode!=0: raise RuntimeError(f"LibreOffice export failed: {run.stdout}")
    for f in files:
        pdf=out/(f.stem+".pdf")
        if not pdf.exists() or pdf.stat().st_size<1000: raise RuntimeError(f"PDF export missing/too small: {pdf}; log={run.stdout[-2000:]}")

def convert_pdfs(docx_files,pptx_files,out):
    for lock in out.glob(".~lock*"): lock.unlink(missing_ok=True)
    profile=Path(tempfile.mkdtemp(prefix="lo_iot_release_"))
    convert_group(docx_files,out,profile)
    # LibreOffice's CLI can silently skip a second presentation when multiple PPTX
    # inputs are passed in one invocation; export each deck in a fresh profile.
    for f in pptx_files:
        profile2=Path(tempfile.mkdtemp(prefix="lo_iot_deck_"))
        convert_group([f],out,profile2)
        shutil.rmtree(profile2,ignore_errors=True)
    shutil.rmtree(profile,ignore_errors=True)

def qa_and_manifest(out):
    import fitz
    pdfs=sorted(out.rglob("*.pdf")); report={"version":VERSION,"pdf_count":len(pdfs),"pdf_pages":0,"checks":[]}
    for f in pdfs:
        doc=fitz.open(f); report['pdf_pages']+=len(doc)
        bad=[]
        for i,page in enumerate(doc):
            text=page.get_text()
            if not text.strip(): bad.append(f"blank page {i+1}")
            if "\ufffd" in text: bad.append(f"replacement glyph page {i+1}")
        report['checks'].append({"file":str(f.relative_to(out)),"pages":len(doc),"issues":bad})
    (out/"QA_REPORT_FA_v1.3.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    if any(x['issues'] for x in report['checks']): raise RuntimeError("PDF QA checks failed")
    # README with complete contents
    lines=["# بسته تحویل نسخه ۱٫۳ – کشف هوشمند دستکاری و جعل داده حسگرهای IoT","","نسخه فارسی و قابل ویرایش؛ تهیه‌کننده و مدرس اصلی: حمید یارعلی.","","## فایل‌های اصلی","",
      "- `IoT_Sensor_Integrity_Mentor_Handbook_FA_v1.3.docx/.pdf` — راهنمای جامع منتور.",
      "- `IoT_Sensor_Integrity_Mentor_Deck_FA_v1.3.pptx/.pdf` — ارائه ۱۸ اسلایدی.",
      "- `IoT_Sensor_Integrity_Mentor_Speaker_Script_FA_v1.3.docx/.pdf` — متن سخنرانی هماهنگ با ۱۸ اسلاید.",
      "- `IoT_Sensor_Integrity_19_Module_Training_Deck_FA_v1.3.pptx/.pdf` — ارائه ۱۹ ماژول.","","## جزوه‌های مستقل","","- `19_modules/` — نوزده جزوه مستقل ماژول.","- `attack_guides/` — شش جزوه مستقل خانواده‌های حمله.","","## کنترل کیفیت","",f"- تعداد PDF: {report['pdf_count']}",f"- تعداد صفحات PDF: {report['pdf_pages']}","- همه PDFها از نظر صفحه خالی و نویسه جایگزین بررسی شده‌اند.","- نمودارهای شماتیک با برچسب آموزشی مشخص شده‌اند و نتیجه تجربی تلقی نمی‌شوند.","- خروجی‌ها از DOCX/PPTX قابل ویرایش تولید شده‌اند.",""]
    (out/"README_FA_v1.3.md").write_text("\n".join(lines),encoding="utf-8")
    return report

def build_release(out):
    out.mkdir(parents=True,exist_ok=True)
    moddir=out/"19_modules"; atkdir=out/"attack_guides"; moddir.mkdir(exist_ok=True); atkdir.mkdir(exist_ok=True)
    main_doc=build_handbook(out); speaker=build_speaker(out); main_ppt=make_main_deck(out); mod_ppt=make_module_deck(out)
    docx_files=[main_doc,speaker]; pptx_files=[main_ppt,mod_ppt]
    for m in MODULES: docx_files.append(build_module_handout(m,moddir))
    for a in ATTACKS: docx_files.append(build_attack_handout(a,atkdir))
    convert_pdfs(docx_files,pptx_files,out)
    # move modular PDF outputs into subfolders matching DOCX grouping
    for m in MODULES:
        f=moddir/f"Module_{m[0]:02d}_FA_v1.3.pdf"; src=out/f.name
        if src.exists(): shutil.move(src,f)
    for a in ATTACKS:
        stem=f"Attack_{a['id']}_{re.sub(r'[^A-Za-z0-9]+','_',a['en']).strip('_')}_FA_v1.3.pdf"; src=out/stem
        if src.exists(): shutil.move(src,atkdir/stem)
    report=qa_and_manifest(out)
    # Create one release zip; excludes LO temp/profile
    zip_path=out/"IoT_Sensor_Integrity_Deliverables_FA_v1.3.zip"
    with zipfile.ZipFile(zip_path,"w",zipfile.ZIP_DEFLATED,compresslevel=8) as z:
        for f in sorted(out.rglob('*')):
            if f.is_file() and f!=zip_path and "lo_profile" not in str(f): z.write(f,f.relative_to(out))
    sha=hashlib.sha256(zip_path.read_bytes()).hexdigest()
    (out/"SHA256SUMS.txt").write_text(f"{sha}  {zip_path.name}\n",encoding="utf-8")
    return report

if __name__ == "__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--out",default="docs/releases/v1.3/files"); args=ap.parse_args()
    rpt=build_release(Path(args.out)); print(json.dumps({"pdf_count":rpt['pdf_count'],"pdf_pages":rpt['pdf_pages']},ensure_ascii=False))