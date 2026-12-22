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

VERSION = "1.6"
TODAY = "۲۰ دسامبر ۲۰۲۶"
FONT = "Noto Sans Arabic"
FONT_LATIN = "DejaVu Sans"
NAVY = "102B46"
NAVY2 = "183E5C"
BLUE = "2457A6"
CYAN = "087F8C"
AMBER = "C58A21"
RED = "B94A56"
GREEN = "287A62"
INK = "1B2B3A"
SLATE = "53677B"
MUTED = "718397"
PAPER = "F6F8FB"
PALE_BLUE = "EAF1F8"
PALE_CYAN = "E8F4F3"
PALE_AMBER = "FBF3E4"
PALE_RED = "F9ECEE"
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
 (13,"پایگاه داده و ذخیره‌سازی زمانی","ذخیره‌سازی ساختاریافته برای داده خام، رویداد و نتایج.","SQLite؛ PostgreSQL؛ time-series schema؛ indices؛ retention؛ audit trail.","رکورد اندازه‌گیری، هشدار و رخداد را در SQLite ذخیره و بازیابی کنید.","Schema و مسیر ذخیره‌سازی","SQLite مسیر پیش‌فرض محلی و PostgresStore مسیر اختیاری آزموده‌شده با PostgreSQL 16 CI است؛ TimescaleDB هنوز benchmark نشده است."),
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

def set_table_direction(table):
    """Mark the table's visual column order as right-to-left."""
    tblPr = table._tbl.tblPr
    bidi = tblPr.find(qn("w:bidiVisual"))
    if bidi is None:
        bidi = OxmlElement("w:bidiVisual")
        tblPr.append(bidi)
    bidi.set(qn("w:val"), "1")
    table.alignment = WD_TABLE_ALIGNMENT.CENTER


def set_cell_margins(cell, top=90, start=130, bottom=90, end=130):
    """Give table cells readable internal spacing (twips)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = tcPr.find(qn("w:tcMar"))
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar")
        tcPr.append(tcMar)
    for edge, value in (("top",top),("start",start),("bottom",bottom),("end",end)):
        node = tcMar.find(qn("w:"+edge))
        if node is None:
            node = OxmlElement("w:"+edge)
            tcMar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_rtl_paragraph(p, align=WD_ALIGN_PARAGRAPH.RIGHT):
    p.alignment = align
    pPr = p._p.get_or_add_pPr()
    bidi = pPr.find(qn("w:bidi"))
    if bidi is None:
        bidi = OxmlElement("w:bidi")
        pPr.append(bidi)
    bidi.set(qn("w:val"), "1")
    keep = pPr.find(qn("w:keepLines"))
    if keep is None:
        keep = OxmlElement("w:keepLines")
        pPr.append(keep)


def set_run_font(run, size=11.8, bold=False, color=INK, font=FONT):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.rFonts
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for key in ("ascii","hAnsi","cs","eastAsia"):
        rFonts.set(qn("w:"+key), font)
    lang = rPr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rPr.append(lang)
    if font == FONT:
        lang.set(qn("w:val"), "fa-IR")
        lang.set(qn("w:eastAsia"), "fa-IR")
        rtl = rPr.find(qn("w:rtl"))
        if rtl is None:
            rtl = OxmlElement("w:rtl")
            rPr.append(rtl)
        rtl.set(qn("w:val"), "1")
    else:
        lang.set(qn("w:val"), "en-US")

def add_page_field(p):
    r=p.add_run(); fldChar1=OxmlElement('w:fldChar'); fldChar1.set(qn('w:fldCharType'),'begin')
    instr=OxmlElement('w:instrText'); instr.set(qn('xml:space'),'preserve'); instr.text=' PAGE '
    fldChar2=OxmlElement('w:fldChar'); fldChar2.set(qn('w:fldCharType'),'end')
    r._r.append(fldChar1); r._r.append(instr); r._r.append(fldChar2); set_run_font(r,9,False,SLATE)

def set_repeat_table_header(row):
    trPr=row._tr.get_or_add_trPr(); tblHeader=OxmlElement('w:tblHeader'); tblHeader.set(qn('w:val'),'true'); trPr.append(tblHeader)

def _set_style_rtl(style):
    """Make all paragraph styles inherit Persian direction and font."""
    pPr = style._element.get_or_add_pPr()
    bidi = pPr.find(qn("w:bidi"))
    if bidi is None:
        bidi = OxmlElement("w:bidi")
        pPr.append(bidi)
    bidi.set(qn("w:val"), "1")
    rPr = style._element.get_or_add_rPr()
    rFonts = rPr.rFonts
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for key in ("ascii","hAnsi","cs","eastAsia"):
        rFonts.set(qn("w:"+key), FONT)
    lang = rPr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rPr.append(lang)
    lang.set(qn("w:val"), "fa-IR")
    lang.set(qn("w:eastAsia"), "fa-IR")


def init_doc(title, subtitle=""):
    d = Document()
    section = d.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.15)
    section.right_margin = Cm(2.15)
    section.top_margin = Cm(2.05)
    section.bottom_margin = Cm(2.0)
    normal = d.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(12.4)
    normal.font.color.rgb = RGBColor.from_string(INK)
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.line_spacing = 1.32
    normal.paragraph_format.widow_control = True
    for name,size,color in [
        ("Normal",12.4,INK),("Title",31,NAVY),("Heading 1",21,NAVY),
        ("Heading 2",16,BLUE),("Heading 3",13.5,CYAN)
    ]:
        style = d.styles[name]
        style.font.name = FONT
        style.font.size = Pt(size)
        style.font.bold = name != "Normal"
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(14 if name != "Title" else 0)
        style.paragraph_format.space_after = Pt(7)
        # Keep headings with the following paragraph, but never chain all
        # Normal paragraphs together. That chain forced blank/near-empty pages
        # during LibreOffice pagination of long Persian tables and callouts.
        style.paragraph_format.keep_with_next = name in (
            "Title", "Heading 1", "Heading 2", "Heading 3"
        )
        style.paragraph_format.keep_together = False
        _set_style_rtl(style)
    h = section.header.paragraphs[0]
    set_rtl_paragraph(h)
    h.paragraph_format.space_after = Pt(5)
    r = h.add_run("راهنمای تخصصی یکپارچگی داده حسگرهای اینترنت اشیا  |  نسخه " + VERSION)
    set_run_font(r,9.2,True,BLUE)
    pPr = h._p.get_or_add_pPr()
    pBdr = pPr.find(qn("w:pBdr"))
    if pBdr is None:
        pBdr = OxmlElement("w:pBdr"); pPr.append(pBdr)
    bottom = OxmlElement("w:bottom"); bottom.set(qn("w:val"),"single"); bottom.set(qn("w:sz"),"8"); bottom.set(qn("w:space"),"5"); bottom.set(qn("w:color"),"D8E3ED"); pBdr.append(bottom)
    f = section.footer.paragraphs[0]
    set_rtl_paragraph(f)
    f.paragraph_format.space_before = Pt(5)
    r = f.add_run("حمید یارعلی  •  مجموعه آموزشی و پژوهشی  •  صفحه ")
    set_run_font(r,9,False,SLATE)
    add_page_field(f)
    return d

def add_p(d, text, size=11.5, color=INK, bold=False, style=None, align=WD_ALIGN_PARAGRAPH.RIGHT, after=6):
    p=d.add_paragraph(style=style) if style else d.add_paragraph(); set_rtl_paragraph(p,WD_ALIGN_PARAGRAPH.RIGHT); p.paragraph_format.space_after=Pt(after); p.paragraph_format.line_spacing=1.32; p.paragraph_format.widow_control=True
    r=p.add_run(text); set_run_font(r,size,bold,color); return p

def add_heading(d,text,level=1):
    p=d.add_paragraph(style=f'Heading {level}'); set_rtl_paragraph(p,WD_ALIGN_PARAGRAPH.RIGHT); p.paragraph_format.keep_with_next=True; p.paragraph_format.space_before=Pt({1:20,2:15,3:10}[level]); p.paragraph_format.space_after=Pt(8); r=p.add_run(text); set_run_font(r,{1:20.5,2:15.5,3:13}[level],True,{1:NAVY,2:BLUE,3:CYAN}[level]); return p

def add_callout(d, label, body, fill=PALE_BLUE, accent=BLUE):
    t=d.add_table(rows=1,cols=1); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=False; t.columns[0].width=Cm(17.2); set_table_direction(t)
    c=t.cell(0,0); set_cell_margins(c,top=130,start=160,bottom=130,end=160); set_cell_shading(c,fill); set_cell_border(c,accent,"10"); c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p=c.paragraphs[0]; set_rtl_paragraph(p,WD_ALIGN_PARAGRAPH.RIGHT); p.paragraph_format.space_before=Pt(7); p.paragraph_format.space_after=Pt(7); p.paragraph_format.line_spacing=1.25
    r=p.add_run(label+' | '); set_run_font(r,11.5,True,accent); r=p.add_run(body); set_run_font(r,11.2,False,INK)
    d.add_paragraph().paragraph_format.space_after=Pt(1)
    return t

def add_table(d, headers, rows, widths=None, font_size=9.4):
    t=d.add_table(rows=1,cols=len(headers)); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=False; set_table_direction(t)
    if widths:
        for col,w in zip(t.columns,widths): col.width=Cm(w)
    hdr=t.rows[0]; set_repeat_table_header(hdr)
    for i,txt in enumerate(headers):
        c=hdr.cells[i]; set_cell_shading(c,NAVY); set_cell_border(c,"FFFFFF","5"); set_cell_margins(c,top=120,start=140,bottom=120,end=140); c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p=c.paragraphs[0]; set_rtl_paragraph(p); p.paragraph_format.space_after=Pt(3); r=p.add_run(str(txt)); set_run_font(r,font_size,True,WHITE)
    for ridx,row in enumerate(rows):
        cells=t.add_row().cells
        for i,val in enumerate(row):
            c=cells[i]; set_cell_shading(c,WHITE if ridx%2 else "F0F5FB"); set_cell_border(c,"D6E0EB","4"); set_cell_margins(c); c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p=c.paragraphs[0]; set_rtl_paragraph(p); p.paragraph_format.space_after=Pt(3); p.paragraph_format.line_spacing=1.08
            r=p.add_run(str(val)); set_run_font(r,font_size,False,INK)
    d.add_paragraph().paragraph_format.space_after=Pt(1)
    return t

def add_bullets(d, items):
    for item in items:
        p=d.add_paragraph(); set_rtl_paragraph(p); p.paragraph_format.right_indent=Cm(.25); p.paragraph_format.first_line_indent=Cm(-.2); p.paragraph_format.space_after=Pt(3)
        r=p.add_run('•  '+item); set_run_font(r,11.2,False,INK)

def add_code(d, text):
    """Render code as a true left-to-right monospace block inside the RTL document."""
    t=d.add_table(rows=1,cols=1); set_table_direction(t); c=t.cell(0,0); set_cell_margins(c,top=120,start=140,bottom=120,end=140); set_cell_shading(c,"EEF2F7"); set_cell_border(c,"CFD8E3","5")
    p=c.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.space_after=Pt(1); p.paragraph_format.line_spacing=1.0
    pPr = p._p.get_or_add_pPr()
    bidi = pPr.find(qn("w:bidi"))
    if bidi is None:
        bidi = OxmlElement("w:bidi")
        pPr.append(bidi)
    bidi.set(qn("w:val"), "0")
    p.paragraph_format.keep_together = True
    r=p.add_run(text); set_run_font(r,9.3,False,NAVY,"DejaVu Sans Mono")
    rPr = r._element.get_or_add_rPr()
    rtl = rPr.find(qn("w:rtl"))
    if rtl is None:
        rtl = OxmlElement("w:rtl")
        rPr.append(rtl)
    rtl.set(qn("w:val"), "0")
    d.add_paragraph().paragraph_format.space_after=Pt(1)




def remove_trailing_empty_body_paragraphs(document):
    """Remove redundant empty body paragraphs after the final table/callout."""
    body = document._element.body
    # The final child is sectPr. Remove only empty paragraphs immediately before it.
    while len(body) >= 2 and body[-2].tag == qn("w:p"):
        paragraph = body[-2]
        text = "".join(paragraph.xpath(".//w:t/text()"))
        if text.replace("\u200b", "").strip():
            break
        body.remove(paragraph)


def add_figure(d, image_path, caption, width_cm=16.8):
    p=d.add_paragraph(); set_rtl_paragraph(p,WD_ALIGN_PARAGRAPH.RIGHT)
    p.paragraph_format.space_before=Pt(8); p.paragraph_format.space_after=Pt(3)
    p.add_run().add_picture(str(image_path), width=Cm(width_cm))
    cap=d.add_paragraph(); set_rtl_paragraph(cap, WD_ALIGN_PARAGRAPH.RIGHT)
    cap.paragraph_format.space_after=Pt(12); cap.paragraph_format.keep_with_next=False
    r=cap.add_run(caption); set_run_font(r,9,False,SLATE)

def cover(d, title, subtitle, kind):
    cover_img=Path(__file__).resolve().parent/"visuals"/"illustrated_iot_cover_16x9.png"
    p=d.add_paragraph(); set_rtl_paragraph(p,WD_ALIGN_PARAGRAPH.RIGHT)
    p.paragraph_format.space_before=Pt(0); p.paragraph_format.space_after=Pt(8)
    if cover_img.exists(): p.add_run().add_picture(str(cover_img), width=Cm(16.7))
    t=d.add_table(rows=1,cols=1); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=False; t.columns[0].width=Cm(17.2); set_table_direction(t)
    c=t.cell(0,0); set_cell_shading(c,NAVY); set_cell_border(c,CYAN,"16"); set_cell_margins(c,top=220,start=260,bottom=220,end=260)
    p=c.paragraphs[0]; set_rtl_paragraph(p); p.paragraph_format.space_before=Pt(12); p.paragraph_format.space_after=Pt(8)
    r=p.add_run(kind); set_run_font(r,10,True,"72E4D7")
    p=c.add_paragraph(); set_rtl_paragraph(p); p.paragraph_format.space_after=Pt(9)
    r=p.add_run(title); set_run_font(r,25,True,WHITE)
    p=c.add_paragraph(); set_rtl_paragraph(p); p.paragraph_format.space_after=Pt(12)
    r=p.add_run(subtitle); set_run_font(r,13,False,"D5E4F0")
    p=d.add_paragraph(); set_rtl_paragraph(p,WD_ALIGN_PARAGRAPH.RIGHT); p.paragraph_format.space_before=Pt(14); p.paragraph_format.space_after=Pt(5)
    r=p.add_run('تهیه‌کننده و مدرس اصلی: حمید یارعلی  |  نسخه '+VERSION+'  |  '+TODAY); set_run_font(r,10,True,NAVY)
    p=d.add_paragraph(); set_rtl_paragraph(p,WD_ALIGN_PARAGRAPH.RIGHT); p.paragraph_format.space_after=Pt(0)
    r=p.add_run('کشف هوشمند دستکاری و جعل داده‌های حسگر اینترنت اشیا'); set_run_font(r,10,True,SLATE)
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
    add_table(d,["معیار امتیاز پایه","امتیاز"],[
      ("انتخاب حوزه کاربردی و شناسایی و طبقه‌بندی حملات","۱۰"),
      ("مطالعه روش‌های موجود و تحلیل آن‌ها","۱۰"),
      ("کیفیت طراحی، توجیه فنی، معماری و منطق راهکار پیشنهادی","۳۰"),
      ("تحلیل دامنه پوشش، نقاط قوت و ضعف","۲۰"),
      ("طراحی محیط آزمایشی، نیازسنجی و چارچوب ارزیابی","۲۰"),
      ("کیفیت گزارش فنی و منابع","۵"),
      ("کیفیت ارائه و تشریح ایده","۵"),
      ("مجموع امتیاز پایه","۱۰۰")], [13.5,3.7],9.5)
    add_table(d,["معیار امتیاز تشویقی","امتیاز"],[
      ("پیاده‌سازی یا شبیه‌سازی عملی","۱۰"),
      ("ارائه نتایج کمی و تحلیل عملکرد","۱۰"),
      ("شناسایی نوع حمله، حسگر متأثر و زمان وقوع","۱۰"),
      ("ایده جدید و نوآوری فنی","۱۰"),
      ("مجموع امتیاز تشویقی","۴۰")], [13.5,3.7],9.5)
    add_callout(d,"تفسیر الزام‌آور","طراحی محیط آزمایش، نیازسنجی و چارچوب ارزیابی در امتیاز پایه قرار دارند؛ پیاده‌سازی/شبیه‌سازی و نتایج کمی در بخش امتیاز تشویقی هستند. این دو سطح را در گزارش و ارائه با هم ادغام نکنید.",PALE_AMBER,AMBER)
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
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"trust_architecture_layers.png","شکل ۱. چهار لایه اعتماد؛ معتبر بودن پیام به معنای صحت فیزیکی اندازه‌گیری نیست.")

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
    add_figure(d, Path(__file__).resolve().parent/"visuals"/"reference_pipeline.png", "شکل ۱. زنجیره مرجع پردازش؛ جداسازی داده خام، ویژگی، تصمیم و رخداد.")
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
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"replay_time_semantics.png","شکل ۲. زمان رخداد در دستگاه و زمان دریافت در سامانه باید مستقل نگهداری شوند.")

    add_heading(d,"۵. شش خانواده حمله و نشانه‌های قابل مشاهده",1)
    add_table(d,["حمله","الگوی اصلی","نشانه‌های داده","روش پایه"],[
      ("FDI","جایگزینی/تغییر مقدار","جهش، residual، ناسازگاری زمینه","Robust Z، Rate of Change، residual"),
      ("Replay","ارسال مجدد داده گذشته","Nonce تکراری، event_time قدیمی، توالی تکراری","Replay Guard و تحلیل زمان"),
      ("Freeze","ثابت‌ماندن خروجی","واریانس نزدیک صفر، توقف update","Window variance و run-length"),
      ("Drift","انحراف تدریجی","bias یا residual رو به رشد","EWMA، CUSUM، rolling median"),
      ("Spike","جهش کوتاه‌مدت","Δx بزرگ و بازگشت سریع","Rate of Change و Hampel"),
      ("Cross-sensor","تعارض بین حسگرها","نقض رابطه یا قید فرایندی","Residual و constraint checks")], [2.1,3.6,6.5,5],8.9)
    add_callout(d,"نکته ارزیابی","هر حمله را با سطح شدت، مدت، حسگر متأثر، زمان شروع و Seed مشخص کنید. فقط برچسب Dataset یا Metadata، خروجی تشخیص مستقل مدل محسوب نمی‌شود.",PALE_AMBER,AMBER)

    add_figure(d, Path(__file__).resolve().parent/"visuals"/"six_attack_patterns.png", "شکل ۲. الگوهای مصنوعی شش خانواده دستکاری؛ ناحیه سایه‌دار بازه تزریق سناریو است.")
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
    add_p(d,"نمونه فعلی از HMAC-SHA256 برای امضای هر درخواست استفاده می‌کند. MemoryReplayGuard برای محیط آموزشی و تک‌پردازه، ظرفیت محدود و Claim هم‌زمان ایمن دارد؛ در نسخه توسعه‌یافته، RedisReplayGuard با عملیات اتمیک SET NX EX برای چند Worker اضافه شده است. این Adapter به کتابخانه اختیاری redis وابسته است و در زمان قطع Redis به‌صورت Fail-Closed درخواست را رد می‌کند. تست فعلی از Fake Redis استفاده می‌کند و جایگزین آزمون Integration با Redis واقعی نیست. کلید خام نباید در Git یا Log قرار گیرد؛ KMS، Vault یا HSM و Runbook چرخش/ابطال کلید برای Production لازم‌اند.")
    add_heading(d,"۶-۳. TTL، Timestamp و چرخه کلید",2)
    add_p(d,"اگر Clock Skew مجاز S ثانیه باشد، Timestamp می‌تواند در بازه تقریبی ±S پذیرفته شود. بنابراین Nonce باید حداقل به مدت ۲S نگهداری شود تا پس از حذف Nonce هنوز Timestamp معتبر باقی نمانده باشد. AuthSettings این ناوردای امنیتی را کنترل می‌کند. مقادیر پیش‌فرض ۳۰۰ ثانیه برای Clock Skew و ۶۰۰ ثانیه برای Nonce TTL هستند؛ این مقادیر باید بر اساس NTP، latency و مشخصات Gateway بازتنظیم شوند.")
    add_code(d,"# Distributed replay claim (Redis SET NX EX)\ncreated = redis_client.set(nonce_key, \"1\", nx=True, ex=nonce_ttl_seconds)\nif not created:\n    reject_as_replay()")
    add_bullets(d,["یک کلید مستقل برای هر دستگاه و Key ID برای هر نسخه کلید استفاده کنید.","کلید جدید را منتشر کنید، دستگاه‌ها را مرحله‌ای به آن منتقل کنید، مصرف کلید قدیمی را پایش کنید و سپس آن را ابطال کنید.","قطع Redis نباید باعث fallback خودکار به حافظه محلی و پذیرش درخواست شود."])
    add_callout(d,"شفافیت قابلیت","در نسخه فعلی JWT، Refresh Token، Cookie Session یا ورود کاربر انسانی پیاده‌سازی نشده است. HMAC امضای وابسته به همان درخواست است و نباید Bearer Token معرفی شود.",PALE_AMBER,AMBER)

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
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"model_family_map.png","شکل ۳. خانواده روش‌ها از Baseline آماری تا یادگیری عمیق و تصمیم ترکیبی.")

    add_heading(d,"۹. دیتاست، کیفیت و حاکمیت داده",1)
    add_p(d,"برای دیتاست عمومی، مصنوعی یا واقعی، کارت مشخصات تهیه کنید: منبع، مجوز، نسخه، تاریخ دریافت، Hash، تعداد رکورد، دوره زمانی، شناسه حسگر، واحدها، برچسب‌ها و محدودیت‌های تعمیم. License مقاله لزوماً مجوز فایل خام داده نیست.")
    add_table(d,["کنترل","حداقل ثبت لازم"],[
      ("Provenance","منبع، URL، تاریخ، مالک/مجوز"),
      ("Integrity","SHA-256، نسخه و اندازه فایل"),
      ("Schema","نام ستون، نوع، واحد و Missingness"),
      ("Labels","تعریف Point/Event و روش برچسب‌گذاری"),
      ("Synthetic Data","Generator Version، Seed و سطح دشواری")], [4.1,13.1],9.8)
    add_p(d,"منابع قابل بررسی شامل SWaT، WADI، BATADAL، TON_IoT، HAI و Edge-IIoTset هستند. تناسب سناریو، مجوز و ساختار برچسب باید پیش از استفاده بررسی شود؛ هیچ‌کدام به‌صورت خودکار نماینده همه محیط‌های صنعتی نیستند.")
    add_figure(d, Path(__file__).resolve().parent/"visuals"/"synthetic_sensor_correlation.png", "شکل ۵. نمونه همبستگی داده مصنوعی چندحسگری؛ همبستگی جایگزین قید فیزیکی یا رابطه علّی نیست.")

    add_heading(d,"۱۰. پایگاه داده و ثبت شواهد",1)
    add_p(d,"مدل داده باید حداقل دستگاه، حسگر، اندازه‌گیری، سناریو، نسخه دیتاست، رخداد، نتیجه تشخیص، هشدار، مدل و آزمایش را پوشش دهد. نگهداری داده خام و نتایج مشتق‌شده به‌صورت جداگانه، ممیزی و بازپخش آزمایش را ساده می‌کند.")
    add_table(d,["موجودیت","فیلدهای کلیدی پیشنهادی","هدف"],[
      ("Device/Sensor","device_id، sensor_id، type، unit","ثبت منبع و مشخصات حسگر"),
      ("Measurement","event_time، received_at، value، quality","ثبت خام و ترتیب زمانی"),
      ("Scenario/Dataset","scenario_id، seed، version، hash","بازتولید سناریو"),
      ("Detection/Event","score، label، attack_type، start/end","شاهد تشخیص نقطه و رخداد"),
      ("Model/Experiment","model_version، split، params، metrics","ردیابی ارزیابی و مدل")], [3,8,6.2],9.3)
    add_callout(d,"وضعیت فعلی","SQLite مسیر محلی و PostgresStore مسیر اختیاری است؛ PostgreSQL 16 در CI برای درج تراکنشی، حفظ شواهد Replay و Rollback آزموده می‌شود. Alembic Migration، backup/restore عملیاتی، role security، benchmark و TimescaleDB/Hypertable همچنان باقی‌اند.",PALE_AMBER,AMBER)

    add_heading(d,"۱۱. طراحی آزمایش و جلوگیری از نشت داده",1)
    add_figure(d, Path(__file__).resolve().parent/"visuals"/"evaluation_split_design.png", "شکل ۳. سه الگوی Split بر اساس ادعای تعمیم؛ درصدها صرفاً شماتیک‌اند و قانون ثابت مسابقه نیستند.")
    add_table(d,["Split","هدف","کنترل"],[
      ("Temporal Split","تعمیم به آینده","آموزش روی بازه قدیمی‌تر، آزمون روی بازه بعدی"),
      ("Device-Based Split","تعمیم به دستگاه دیده‌نشده","دستگاه‌های آزمون در Train حضور نداشته باشند"),
      ("Event/Scenario Split","تعمیم به رخداد/سناریوی جدید","یک رخداد یا نسخه سناریو بین دو بخش تقسیم نشود"),
      ("Window Boundary","جلوگیری از هم‌پوشانی","پنجره‌های یک سیگنال از مرز Train/Test عبور نکنند")], [3.2,5.2,8.8],9.5)
    add_bullets(d,["Seed و نسخه Generator برای همه اجراها ثبت شود.","آستانه‌ها و Hyperparameterها روی Validation تعیین شوند، نه Test.","نتایج چند Seed یا چند سناریو گزارش شوند؛ یک اجرای موفق کافی نیست.","Ablation، Baseline و تحلیل خطا در گزارش بیاید."])

    add_heading(d,"۱۲. معیارهای ارزیابی و گزارش",1)
    add_figure(d, Path(__file__).resolve().parent/"visuals"/"event_level_matching.png", "شکل ۴. تطبیق رخداد با بازه هشدار و مفهوم Detection Delay؛ مثال شماتیک.")
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"evaluation_metric_map.png","شکل ۵. ارزیابی باید Point-level، Event-level و Operational را جدا کند.")
    add_heading(d,"۱۲-۱. Point-Level",2)
    add_code(d,"Precision = TP / (TP + FP)\nRecall    = TP / (TP + FN)\nF1        = 2 * Precision * Recall / (Precision + Recall)\nFPR       = FP / (FP + TN)")
    add_heading(d,"۱۲-۲. Event-Level",2)
    add_bullets(d,["Event Recall و Event Precision با قانون تطبیق رخداد از پیش تعریف‌شده.","Detection Delay: زمان اولین هشدار معتبر منهای زمان شروع رخداد.","False Alarms per Time Unit برای سنجش بار هشدار عملیاتی.","Correct Sensor Identification و Correct Attack-Type Identification برای جزئیات تشخیص.","Point Label و Event Label دو سطح ارزیابی مستقل‌اند و نباید ادغام شوند."])
    add_callout(d,"از Accuracy فراتر بروید","در داده نامتوازن، Accuracy بالا ممکن است با Recall پایین برای حملات کم‌تعداد همراه باشد. ماتریس اغتشاش، PR-AUC، FPR، Event Recall و تأخیر را گزارش کنید.",PALE_BLUE,BLUE)

    add_heading(d,"۱۳. وضعیت پیاده‌سازی و مرز ادعاها",1)
    add_table(d,["قابلیت","وضعیت نسخه فعلی","توضیح دقیق"],[
      ("شبیه‌ساز و داده مصنوعی","پیاده‌سازی شده","پنج حسگر پایه، Seed و Metadata"),
      ("حملات","پیاده‌سازی شده","شش تبدیل آفلاین: FDI، Replay، Freeze، Drift، Spike، Cross-sensor"),
      ("احراز هویت","پیاده‌سازی ماژولی","HMAC دستگاه؛ Memory Guard محدود و Redis SET NX EX Adapter اختیاری"),
      ("تشخیص آماری","پیاده‌سازی شده","Robust Z-score، Rate of Change، EWMA، CUSUM، IQR و Stuck-at"),
      ("مدل ML","اختیاری/ماژولی","Isolation Forest، Random Forest و Attack-type classifier؛ نیازمند extra مربوطه"),
      ("مدل DL","اختیاری/ماژولی","PyTorch MLP، CNN1D، LSTM، GRU و Autoencoder؛ Benchmark جامع هنوز باز است"),
      ("داشبورد","موجود آفلاین","Streamlit برای CSV/داده نمونه و اجرای detectorهای پایه؛ بدون اتصال زنده"),
      ("ذخیره‌سازی","پیاده‌سازی شده","SQLite + PostgresStore؛ PostgreSQL 16 Integration CI"),
      ("HTTP API دریافت داده","پیاده‌سازی پایه","FastAPI اختیاری؛ HMAC، Replay Guard، Validation و اتصال به Store"),
      ("MQTT امن و چرخه هویت انسانی","جزئی / پایه پیاده‌سازی شده","OIDC/JWT Resource Server، Role + models:read و Audit رجیستری اجرا و تست شده‌اند؛ MQTT/mTLS، MFA، صدور/تمدید Token در IdP و استقرار TLS/KMS/SIEM باز هستند")], [3.8,3.6,9.8],8.9)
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
    remove_trailing_empty_body_paragraphs(d)
    path=out/"IoT_Sensor_Integrity_Mentor_Handbook_FA_v1.6.docx"; d.save(path); return path

# ---------------- PPTX helpers ----------------
def rgb(hexstr): return PRGB.from_string(hexstr)

def rtl_ppt(p, align=PP_ALIGN.RIGHT, contains_persian=True):
    """Keep writing direction separate from visual alignment."""
    p.alignment = align
    pPr = p._p.get_or_add_pPr()
    pPr.set("rtl", "1" if contains_persian else "0")


def _set_pptx_run_font(run, font):
    """Set DrawingML Latin, East Asian and complex-script font slots."""
    from pptx.oxml.xmlchemy import OxmlElement as PxElement
    from pptx.oxml.ns import qn as px_qn
    run.font.name = font
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:latin","a:ea","a:cs"):
        node = rPr.find(px_qn(tag))
        if node is None:
            node = PxElement(tag)
            rPr.append(node)
        node.set("typeface", font)
    rPr.set("lang", "fa-IR" if font == FONT else "en-US")


def add_text(slide,text,x,y,w,h,size=18,color=INK,bold=False,align=PP_ALIGN.RIGHT,font=FONT,margin=0.10):
    sh=slide.shapes.add_textbox(PInches(x),PInches(y),PInches(w),PInches(h)); tf=sh.text_frame; tf.clear(); tf.word_wrap=True
    tf.margin_left=PInches(margin); tf.margin_right=PInches(margin); tf.margin_top=PInches(margin); tf.margin_bottom=PInches(margin); tf.vertical_anchor=MSO_ANCHOR.MIDDLE
    has_persian=bool(re.search(r"[\u0600-\u06FF]",str(text)))
    if has_persian:
        align=PP_ALIGN.RIGHT
        if font == FONT_LATIN: font=FONT
    p=tf.paragraphs[0]; rtl_ppt(p,align,has_persian); p.space_after=PPt(3)
    r=p.add_run(); r.text=text; _set_pptx_run_font(r,font); r.font.size=PPt(size); r.font.bold=bold; r.font.color.rgb=rgb(color)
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

def setup_slide(prs, dark=False, section="راهنمای تخصصی"):
    s=prs.slides.add_slide(prs.slide_layouts[6]); bg=s.background.fill; bg.solid(); bg.fore_color.rgb=rgb(NAVY if dark else PAPER)
    if not dark:
        add_rect(s,0,0,13.333,0.075,CYAN,CYAN,False,0)
        section_map={"IoT SENSOR INTEGRITY":"یکپارچگی داده حسگرهای اینترنت اشیا","LEARNING OUTCOMES":"اهداف یادگیری","TECHNICAL FOUNDATIONS":"مبانی فنی","METHOD AND EVIDENCE":"روش اجرا و شواهد","PRACTICAL LAB":"آزمایشگاه عملی","ASSESSMENT AND TAKEAWAYS":"ارزیابی و جمع‌بندی"}
        label=section_map.get(section,section if re.search(r"[\u0600-\u06FF]",section) else "راهنمای تخصصی")
        add_text(s,label,8.45,0.12,4.35,0.30,9.5,SLATE,True,PP_ALIGN.RIGHT)
    return s

def slide_title(s,title,subtitle=None,dark=False):
    add_text(s,title,0.72,0.43,11.95,0.78,25,WHITE if dark else NAVY,True,PP_ALIGN.RIGHT)
    add_line(s,0.72,1.30,12.62,1.30,CYAN if dark else "D6E0EA",2)
    if subtitle: add_text(s,subtitle,0.78,1.39,11.8,0.48,12.5, "D1E2F0" if dark else SLATE,False,PP_ALIGN.RIGHT)

def footer(s,n,dark=False):
    col="B9C9D8" if dark else MUTED
    add_text(s,"کشف هوشمند دستکاری و جعل داده حسگرهای اینترنت اشیا",6.75,7.10,5.9,0.20,8.2,col,False,PP_ALIGN.RIGHT)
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
    s=setup_slide(p,True)
    hero=Path(__file__).resolve().parent/"visuals"/"illustrated_iot_cover_16x9.png"
    if hero.exists(): s.shapes.add_picture(str(hero),0,0,width=PInches(13.333),height=PInches(7.5))
    overlay=add_rect(s,0,0,7.15,7.5,NAVY,NAVY,False,0)
    try:
        solid=overlay.fill._xPr.solidFill
        for child in list(solid): solid.remove(child)
        from pptx.oxml.xmlchemy import OxmlElement as _OE
        srgb=_OE('a:srgbClr'); srgb.set('val',NAVY); alpha=_OE('a:alpha'); alpha.set('val','90000'); srgb.append(alpha); solid.append(srgb)
    except Exception: pass
    add_rect(s,0.72,0.72,0.09,5.95,CYAN,CYAN,False,0)
    add_text(s,"پروژه مرجع مسابقه",1.1,0.95,6.0,0.45,15,"A8E8E1",True)
    add_text(s,"کشف هوشمند دستکاری و جعل\nداده‌های حسگرهای اینترنت اشیا",1.08,1.65,6.0,1.75,29,WHITE,True)
    add_text(s,"از مدل تهدید و زنجیره اعتماد تا تشخیص، ارزیابی و دفاع علمی",1.1,3.65,5.65,0.85,15,"C7D6E5",False)
    # cover graphic
    nodes=[(10.3,2.0,CYAN),(11.55,2.75,BLUE),(10.2,4.1,AMBER),(11.9,4.65,GREEN)]
    for (x,y,c) in nodes: add_rect(s,x,y,0.45,0.45,c,c,True,0)
    for i in range(len(nodes)-1): add_line(s,nodes[i][0]+.22,nodes[i][1]+.22,nodes[i+1][0]+.22,nodes[i+1][1]+.22,"5E7892",1.8)
    add_text(s,"حمید یارعلی  |  نسخه ۱٫۶",1.1,6.25,8.2,0.35,11,"C7D6E5",False); footer(s,1,True)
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
        add_text(s,c,x+.18,3.9,2.35,.34,12,col,True,PP_ALIGN.RIGHT)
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
        if i<6: add_text(s,"←",x+1.58,2.76,.35,.3,18,CYAN,True,PP_ALIGN.CENTER)
    add_card(s,.85,4.2,3.55,1.35,"مخزن داده خام","نسخه اصلی و زمان دریافت را حفظ کنید.",BLUE)
    add_card(s,4.88,4.2,3.55,1.35,"مخزن ویژگی","Featureها و نسخه Pipeline را ثبت کنید.",CYAN)
    add_card(s,8.91,4.2,3.55,1.35,"مخزن رخداد","Prediction، شواهد و Audit trail.",AMBER)
    # Pipeline cards are native editable PowerPoint shapes; no image overlay.
    add_text(s,"داده خام، ویژگی مشتق‌شده، تصمیم مدل و رخداد باید مستقل و قابل ردیابی باقی بمانند.",1.0,6.15,11.3,.35,11,NAVY,True,PP_ALIGN.CENTER)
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
    add_text(s,"Replay ممکن است event_time قدیمی و received_at جدید داشته باشد؛ ادغام این دو زمان، نشانه کلیدی را از بین می‌برد.",1.0,6.2,11.5,.4,12,RED,True,PP_ALIGN.CENTER)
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
    add_text(s,"این نمودار شماتیک آموزشی است؛ داده اندازه‌گیری واقعی یا نتیجه مدل نیست.",1.0,6.48,11.5,.22,9,SLATE,False,PP_ALIGN.CENTER)
    attack_img=Path(__file__).resolve().parent/"visuals"/"six_attack_patterns.png"
    if attack_img.exists(): s.shapes.add_picture(str(attack_img),PInches(.82),PInches(1.92),width=PInches(7.15),height=PInches(4.55))
    footer(s,7)
    # 8 replay timeline
    s=setup_slide(p); slide_title(s,"Replay را با دو ساعت و یک شناسه یکتا بررسی کنید","زمان رخداد با زمان دریافت تفاوت دارد؛ Nonce تکراری شاهد مستقل دیگری است.")
    add_card(s,.85,2.15,3.45,1.5,"پیام اصلی","event_time = 10:00\nreceived_at = 10:00\nnonce = N-41",BLUE,WHITE,15,12)
    add_card(s,4.95,2.15,3.45,1.5,"پیام بازپخش‌شده","event_time = 10:00\nreceived_at = 10:08\nnonce = N-41",RED,PALE_RED,15,12)
    add_card(s,9.05,2.15,3.45,1.5,"کنترل","Timestamp policy\nNonce store\nSequence window",CYAN,WHITE,15,12)
    add_line(s,4.3,2.92,4.95,2.92,RED,2); add_line(s,8.4,2.92,9.05,2.92,CYAN,2)
    add_bullet_panel(s,1.0,4.45,11.3,1.5,"نکته طراحی",["MemoryReplayGuard برای تست و یک پردازه است؛ ظرفیت آن محدود است.","RedisReplayGuard با SET NX EX برای Claim اتمیک مشترک ارائه شده؛ تست Redis واقعی هنوز لازم است.","Retry مشروع و تأخیر شبکه نباید بدون سیاست زمینه‌محور به‌عنوان حمله رد شوند."],AMBER,PALE_AMBER)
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
    levels=[("۱ | آماری","Robust Z • Rate of Change\nEWMA • CUSUM • IQR • Stuck-at",BLUE),("۲ | کلاسیک ML","Isolation Forest\nRandom Forest\nAttack-type classifier",CYAN),("۳ | توالی/عمیق","MLP • CNN1D\nLSTM • GRU\nAutoencoder",AMBER), ("۴ | ترکیبی","Rule + Vote fusion\nEvent postprocessing",GREEN)]
    for i,(title,body,col) in enumerate(levels):
        x=.75+i*3.15; add_rect(s,x,2.0,2.75,2.65,WHITE,"D8E2ED",True,.8); add_rect(s,x,2,.12,2.65,col,col,False,0)
        add_text(s,title,x+.23,2.25,2.3,.4,16,NAVY,True); add_text(s,body,x+.23,2.9,2.25,1.35,14,col,True,PP_ALIGN.RIGHT,FONT_LATIN)
    add_text(s,"Baselineهای آماری در کتابخانه و داشبورد آفلاین موجودند؛ ماژول‌های ML/DL اختیاری‌اند و Benchmark جامع هنوز انجام نشده است.",.9,5.35,11.65,.75,12.3,RED,True,PP_ALIGN.CENTER)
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
    add_text(s,"وضعیت فعلی: HTTP API با HMAC دستگاه، SQLite/PostgresStore و داشبورد Streamlit موجود | PostgreSQL 16 CI | OIDC/JWT انسانی با Role و models:read و Audit رجیستری پیاده‌سازی شده؛ MQTT/mTLS و استقرار TLS/KMS/SIEM باز است.",1.0,5.25,11.2,.65,12.5,RED,True,PP_ALIGN.CENTER)
    footer(s,13)
    # 14 no leakage
    s=setup_slide(p); slide_title(s,"ارزیابی منصفانه به Split بدون نشت نیاز دارد","واحد جداسازی باید با سناریوی تعمیم مورد انتظار سازگار باشد.")
    splits=[("Temporal","تعمیم به آینده","آموزش قدیمی‌تر، آزمون جدیدتر",BLUE),("Device-based","دستگاه جدید","دستگاه آزمون در Train نباشد",CYAN),("Event-based","حمله/سناریوی جدید","یک رخداد بین دو Split تقسیم نشود",AMBER)]
    for i,(a,b,c,col) in enumerate(splits):
        x=.95+i*4.05; add_card(s,x,2.35,3.55,2.0,a,b+"\n"+c,col,WHITE,16,13)
    add_bullet_panel(s,1.0,4.9,11.1,1.15,"کنترل‌های ثابت",["Scaling، imputation، feature selection و threshold فقط با Train/Validation تنظیم شوند.","پنجره هم‌پوشان از مرز آموزش و آزمون عبور نکند؛ Seed و نسخه داده ثبت شود."],RED,PALE_RED)
    split_img=Path(__file__).resolve().parent/"visuals"/"evaluation_split_design.png"
    if split_img.exists(): s.shapes.add_picture(str(split_img),PInches(.9),PInches(1.95),width=PInches(11.5),height=PInches(4.6))
    footer(s,14)
    # 15 metrics
    s=setup_slide(p); slide_title(s,"ارزیابی را در دو سطح Point و Event گزارش کنید","Accuracy به‌تنهایی رفتار عملیاتی Detector را نشان نمی‌دهد.")
    add_card(s,.9,2.05,5.4,2.15,"Point-level","Precision • Recall • F1\nFalse Positive Rate • PR-AUC\nماتریس اغتشاش",BLUE,WHITE,17,14)
    add_card(s,7.0,2.05,5.4,2.15,"Event-level","Event Precision / Recall\nDetection Delay\nFalse Alarms per Time Unit\nحسگر و نوع حمله درست",CYAN,WHITE,17,13.5)
    add_text(s,"قانون تطبیق رخداد (matching rule) باید پیش از اجرای آزمایش تعریف شود.",1.0,4.75,11.5,.4,14,RED,True,PP_ALIGN.CENTER)
    add_text(s,"در داده نامتوازن، معیارهای مبتنی بر Precision–Recall و نرخ هشدار کاذب را جدی بگیرید.",1.0,5.35,11.5,.55,13,SLATE,False,PP_ALIGN.CENTER)
    event_img=Path(__file__).resolve().parent/"visuals"/"event_level_matching.png"
    if event_img.exists(): s.shapes.add_picture(str(event_img),PInches(.9),PInches(4.45),width=PInches(11.5),height=PInches(1.9))
    footer(s,15)
    # 16 score
    s=setup_slide(p); slide_title(s,"معیار رسمی مسابقه: ۱۰۰ امتیاز پایه + ۴۰ امتیاز تشویقی","الزام پایه با امتیاز تشویقی یکی نیست؛ این تفکیک را به تیم‌ها آموزش دهید.")
    add_rect(s,.95,2.05,6.3,3.45,NAVY,NAVY,True,0); add_text(s,"۱۰۰",1.25,2.4,5.6,1.0,44,WHITE,True,PP_ALIGN.CENTER); add_text(s,"امتیاز پایه",1.25,3.5,5.6,.5,21,"A8E8E1",True,PP_ALIGN.CENTER); add_text(s,"تعریف مسئله • نیازسنجی • طراحی محیط آزمایش\nسناریوها • چارچوب ارزیابی",1.5,4.25,5.3,.8,14,WHITE,False,PP_ALIGN.CENTER)
    add_rect(s,7.85,2.05,4.5,3.45,PALE_AMBER,"E9D9B6",True,1); add_text(s,"۴۰",8.1,2.4,4.0,1.0,42,AMBER,True,PP_ALIGN.CENTER); add_text(s,"امتیاز تشویقی",8.1,3.5,4.0,.5,20,NAVY,True,PP_ALIGN.CENTER); add_text(s,"پیاده‌سازی/شبیه‌سازی\nنتیجه کمی • جزئیات حمله و حسگر\nنوآوری فنی",8.2,4.15,3.8,.9,13,INK,False,PP_ALIGN.CENTER)
    add_text(s,"پروپوزال پیاده‌سازی را شرط امتیاز پایه قرار نداده است؛ اجرای معتبر برای امتیاز تشویقی ارزش دارد.",.9,5.9,11.55,.6,12.5,RED,True,PP_ALIGN.CENTER)
    footer(s,16)
    # 17 current status
    s=setup_slide(p); slide_title(s,"آنچه اکنون وجود دارد را از نقشه توسعه جدا کنید","شفافیت فنی، بخشی از کیفیت علمی و اعتبار ارائه است.")
    add_bullet_panel(s,.85,2.0,5.55,3.65,"پیاده‌سازی موجود",["شبیه‌ساز پنج حسگر و شش حمله آفلاین","HMAC دستگاه و Redis Replay Guard با Race Test","REST API اختیاری: امضا پیش از JSON parsing، Validation و ذخیره‌سازی","PostgresStore پایه و SQLite با مالکیت ثابت Sensor ID","Baseline آماری، ماژول‌های ML/DL و داشبورد آفلاین","ارزیابی Point/Event و ثبت داده قابل ممیزی"],GREEN,PALE_CYAN)
    add_bullet_panel(s,6.85,2.0,5.55,3.65,"نیازمند توسعه/آزمون",["Redis 7 Integration و Race Test انجام شده؛ Failover/ACL/TLS/persistence و چرخش کلید باز","OIDC/JWT، Role + models:read و Audit رجیستری موجود؛ MFA/مدیریت حساب IdP و MQTT/mTLS باز","PostgreSQL: Migration/role security/backup/restore/TimescaleDB باز","TLS termination، KMS/Vault/HSM و SIEM مرکزی عملیاتی باز","Benchmark چنددیتاستی/Ablation و آزمون صنعتی/HIL"],AMBER,PALE_AMBER)
    add_text(s,"هر قابلیت را با وضعیت، شاهد کد، تست و محدودیت مستند کنید.",1.0,6.05,11.5,.35,13,NAVY,True,PP_ALIGN.CENTER)
    corr_img=Path(__file__).resolve().parent/"visuals"/"synthetic_sensor_correlation.png"
    if corr_img.exists(): s.shapes.add_picture(str(corr_img),PInches(8.55),PInches(2.35),width=PInches(3.35),height=PInches(3.45))
    footer(s,17)
    # 18 final
    s=setup_slide(p,True); slide_title(s,"اعتماد به داده، فراتر از اعتماد به پیام است.","تحویل قابل دفاع یعنی مسئله روشن، شواهد قابل بازتولید و محدودیت‌های صریح.",True)
    add_card(s,.9,2.05,3.55,1.55,"۱ | صورت‌بندی","سناریو و تهدید مشخص",CYAN,NAVY2,16,13)
    add_card(s,4.9,2.05,3.55,1.55,"۲ | شواهد","داده، مدل و آزمایش",BLUE,NAVY2,16,13)
    add_card(s,8.9,2.05,3.55,1.55,"۳ | دفاع","نتیجه و محدودیت",AMBER,NAVY2,16,13)
    add_text(s,"سپاس از توجه شما",1.1,4.65,11,.65,25,WHITE,True,PP_ALIGN.CENTER)
    add_text(s,"حمید یارعلی  •  پروژه مرجع یکپارچگی داده حسگر  •  نسخه ۱٫۶",1.1,5.55,11,.35,12,"C7D6E5",False,PP_ALIGN.CENTER)
    footer(s,18,True)
    path=out/"IoT_Sensor_Integrity_Mentor_Deck_FA_v1.6.pptx"; p.save(path); return path


def make_module_deck(out):
    p=Presentation(); p.slide_width=PInches(13.333); p.slide_height=PInches(7.5)
    s=setup_slide(p,True); add_rect(s,.65,.65,.1,6.0,CYAN,CYAN,False,0)
    add_text(s,"نقشه یادگیری و اجرای پروژه",6.7,1.0,5.5,.45,16,"A8E8E1",True,PP_ALIGN.RIGHT)
    add_text(s,"۱۹ ماژول برای طراحی،\nپیاده‌سازی و دفاع علمی",3.0,1.8,9.2,1.5,32,WHITE,True,PP_ALIGN.RIGHT)
    add_text(s,"از مبانی اینترنت اشیا و مدل تهدید تا آزمایش، ارزیابی و نوآوری",3.0,3.65,9.2,.5,16,"C7D6E5",False,PP_ALIGN.RIGHT)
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
        add_bullet_panel(s,1.0,4.9,11.35,1.1,"نکته کلیدی",[pitfall],AMBER,PALE_AMBER)
        add_text(s,f"جایگاه در مسیر: {('صورت‌بندی و امنیت' if mid<=3 else 'داده و تشخیص' if mid<=10 else 'زیرساخت و ارزیابی' if mid<=15 else 'پروژه و پژوهش')}  |  ماژول {mid:02d} از ۱۸",1.1,6.35,11.1,.26,10,SLATE,False,PP_ALIGN.CENTER)
        footer(s,i+1)
    path=out/"IoT_Sensor_Integrity_19_Module_Training_Deck_FA_v1.6.pptx"; p.save(path); return path

def set_slide_notes(slide, text):
    try:
        slide.notes_slide.notes_text_frame.text = text
    except Exception:
        pass

def build_individual_module_decks(out):
    deckdir=out/"module_decks"; deckdir.mkdir(parents=True,exist_ok=True)
    notesdir=out/"instructor_notes"; notesdir.mkdir(parents=True,exist_ok=True)
    exdir=out/"exercises"; exdir.mkdir(parents=True,exist_ok=True)
    for m in MODULES:
        mid,title,obj,topics,lab,deliverable,pitfall=m
        detail=MODULE_DETAIL[mid]
        prs=Presentation(); prs.slide_width=PInches(13.333); prs.slide_height=PInches(7.5)
        # Slide 1 — visual cover
        s=setup_slide(prs,True,section="IOT SENSOR INTEGRITY")
        hero=Path(__file__).resolve().parent/"visuals"/"illustrated_iot_cover_16x9.png"
        if hero.exists(): s.shapes.add_picture(str(hero),0,0,width=PInches(13.333),height=PInches(7.5))
        add_rect(s,5.13,0,8.2,7.5,NAVY,NAVY,False,0)
        add_text(s,f"ماژول {mid:02d} | مسیر آموزشی پروژه",5.55,.85,7.0,.38,14,"72E4D7",True,PP_ALIGN.RIGHT)
        add_text(s,title,5.55,1.65,7.0,1.25,28,WHITE,True,PP_ALIGN.RIGHT)
        add_text(s,obj,5.58,3.2,6.6,1.1,15,"D4E1EC",False,PP_ALIGN.RIGHT)
        add_text(s,f"خروجی جلسه: {deliverable}",5.55,5.55,6.8,.7,12,"A8E8E1",True,PP_ALIGN.RIGHT)
        add_text(s,"تهیه و تدوین: حمید یارعلی  |  نسخه ۱٫۶",7.45,6.55,5.0,.25,9,"C7D6E5",False,PP_ALIGN.RIGHT); footer(s,1,True)
        set_slide_notes(s,f"آغاز جلسه: مسئله را با این پرسش مطرح کنید: {obj}\nدر پایان این ماژول، خروجی زیر باید تحویل شود: {deliverable}")

        # Slide 2 — learning outcomes and vocabulary
        s=setup_slide(prs,False,section="LEARNING OUTCOMES")
        slide_title(s,"اهداف یادگیری و واژگان پایه", "پیش از اجرای کد، دامنه و واحد تحلیل را تثبیت کنید.")
        add_bullet_panel(s,.8,2.0,6.0,3.65,"در پایان جلسه باید بتوانید",[
            f"مفهوم {title} را با واژگان دقیق تعریف کنید.",
            "ورودی، خروجی، فرضیات و محدودیت روش را تعیین کنید.",
            "سناریو را با داده حسگر و زمان‌بندی روشن بازسازی کنید.",
            "یک خروجی قابل ممیزی با Seed و نسخه ثبت‌شده تحویل دهید.",
        ],CYAN,WHITE)
        terms=[x.strip() for x in topics.split("؛") if x.strip()][:5]
        add_bullet_panel(s,7.05,2.0,5.4,3.65,"واژگان کلیدی",terms,BLUE,WHITE)
        add_text(s,"Artifact مورد انتظار: "+deliverable,.95,6.1,11.3,.4,13,GREEN,True,PP_ALIGN.CENTER)
        footer(s,2); set_slide_notes(s,"اهداف یادگیری:\n"+"\n".join(terms)+"\n\nخروجی: "+deliverable)

        # Slide 3 — technical foundations
        s=setup_slide(prs,False,section="TECHNICAL FOUNDATIONS")
        slide_title(s,"مبانی علمی و مدل ذهنی", "فرض‌ها و زمینه عملیاتی را از تعریف الگوریتم جدا کنید.")
        add_card(s,.85,1.95,5.75,3.5,"مبانی و منطق فنی",detail['concept'],BLUE,WHITE,16,12.2)
        add_card(s,6.75,1.95,5.75,3.5,"مثال کاربردی",detail['example'],CYAN,WHITE,16,12.2)
        add_rect(s,.9,5.85,11.5,.55,PALE_AMBER,PALE_AMBER,True,0)
        add_text(s,"مرز علمی: "+pitfall,1.05,5.94,11.15,.35,11,INK,True,PP_ALIGN.RIGHT)
        footer(s,3); set_slide_notes(s,detail['concept']+"\n\nمثال:\n"+detail['example']+"\n\nمحدودیت:\n"+pitfall)

        # Slide 4 — method / code / evidence
        s=setup_slide(prs,False,section="METHOD AND EVIDENCE")
        slide_title(s,"روش اجرا، نمونه کد و شاهد قابل ارائه", "کد نمونه را با ورودی، خروجی و آزمون متناظر توضیح دهید.")
        add_rect(s,.8,1.95,6.15,4.35,NAVY,NAVY,True,0)
        add_text(s,"نمونه کد / قرارداد فنی",1.05,2.12,5.6,.38,14,"72E4D7",True)
        code="\n".join(detail['code'].split("\n")[:13])
        add_text(s,code,1.05,2.62,5.55,3.15,9.3,WHITE,False,PP_ALIGN.LEFT,FONT_LATIN)
        add_bullet_panel(s,7.25,1.95,5.25,4.35,"شواهدی که باید ثبت شوند",[
            "نسخه داده و Generator",
            "Seed و پارامترهای سناریو",
            "فرمان یا پیکربندی اجرا",
            "خروجی خام و نتیجه Detector",
            "معیارها و خطاهای مشاهده‌شده",
        ],AMBER,WHITE)
        footer(s,4); set_slide_notes(s,"نمونه کد/قرارداد فنی:\n"+detail['code']+"\n\nشواهد لازم: Seed، نسخه، پیکربندی، خروجی و معیار.")

        # Slide 5 — lab workflow
        s=setup_slide(prs,False,section="PRACTICAL LAB")
        slide_title(s,"آزمایش کارگاهی و مسیر اجرا", "خروجی باید قابل تکرار، قابل بازبینی و متصل به داده باشد.")
        add_bullet_panel(s,.8,1.95,5.6,3.9,"سناریوی آزمایش",[
            detail['lab'],
            "نسخه سالم را حفظ و دستکاری را فقط روی کپی مستقل اعمال کنید.",
            "Timestamp رخداد و زمان دریافت را مستقل نگه دارید.",
            "Seed، تنظیمات، نسخه داده و checksum را ثبت کنید.",
        ],CYAN,WHITE)
        add_bullet_panel(s,6.75,1.95,5.75,3.9,"مراحل تحویل",[
            "داده و پیکربندی ورودی را ذخیره کنید.",
            "خروجی الگوریتم و هشدارها را نگه دارید.",
            "Point/Event و تأخیر را جدا تحلیل کنید.",
            "False Positive، False Negative و محدودیت را مستند کنید.",
        ],GREEN,PALE_CYAN)
        add_text(s,"خروجی: "+deliverable,.95,6.2,11.5,.35,12,NAVY,True,PP_ALIGN.CENTER)
        footer(s,5); set_slide_notes(s,detail['lab']+"\n\nتحویل الزامی: "+deliverable)

        # Slide 6 — assessment, answer rationale, takeaways
        s=setup_slide(prs,True,section="ASSESSMENT AND TAKEAWAYS")
        slide_title(s,"سنجش یادگیری و معیار تحویل", "از تیم بخواهید ادعاها را با شواهد پشتیبانی کند.",True)
        add_card(s,.75,2.0,3.75,1.75,"مقدماتی","یک نمودار یا نمونه کوچک را تحلیل کنید.",CYAN,NAVY2,16,12.5)
        add_card(s,4.8,2.0,3.75,1.75,"متوسط","Pipeline را روی داده مصنوعی اجرا و ثبت کنید.",BLUE,NAVY2,16,12.5)
        add_card(s,8.85,2.0,3.75,1.75,"پیشرفته","محدودیت روش را با split سخت‌تر یا ablation بررسی کنید.",AMBER,NAVY2,16,12.5)
        add_text(s,"پرسش کلیدی",1.0,4.3,2.1,.35,13,"72E4D7",True)
        add_text(s,pitfall,1.0,4.72,11.2,.75,14,WHITE,False)
        add_text(s,"پاسخ راهبردی: فرضیات، زمینه، Seed، نسخه داده و شواهد اجرا باید در گزارش ثبت شوند.",1.0,5.75,11.1,.5,11,"C7D6E5",False)
        add_text(s,"خروجی نهایی جلسه: "+deliverable,1.0,6.45,11.1,.35,11,"A8E8E1",True)
        footer(s,6,True); set_slide_notes(s,"پرسش پایانی: "+pitfall+"\n\nراهنمای پاسخ: فرضیات و محدودیت روش را به شواهد آزمایش متصل کنید.\nArtifact: "+deliverable)

        safe=re.sub(r'[^A-Za-z0-9]+','_',title).strip('_')[:50] or f"topic_{mid:02d}"
        prs.save(deckdir/f"Module_{mid:02d}_{safe}_FA_v1.6.pptx")
        (notesdir/f"Module_{mid:02d}_instructor_notes_FA_v1.6.md").write_text(
            f"# متن تدریس ماژول {mid:02d}: {title}\n\n## شروع کلاس\n{obj}\n\n## اهداف یادگیری\n- تعریف مفاهیم و فرضیات\n- تشخیص مرزهای کاربرد روش\n- اجرای آزمایش و ثبت artifact\n\n## توضیح مفهومی\n{detail['concept']}\n\n## مثال روی تخته\n{detail['example']}\n\n## پرسش‌های مدرس\n- فرض اصلی این روش چیست؟\n- چه خطای طبیعی می‌تواند با حمله اشتباه شود؟\n- چه شاهدی برای بازتولیدپذیری لازم است؟\n\n## سناریوی کارگاهی\n{detail['lab']}\n\n## خروجی الزامی\n{deliverable}\n\n## خطای رایج و جمع‌بندی\n{pitfall}\n",encoding="utf-8")
        (exdir/f"Module_{mid:02d}_exercises_FA_v1.6.md").write_text(
            f"# تمرین‌های ماژول {mid:02d}: {title}\n\n## مقدماتی\nیک نمودار/نمونه کوچک را تحلیل و مفاهیم را برچسب بزنید.\n\n## متوسط\n{detail['lab']}\n\n## پیشرفته\nیک آزمون کنترل‌شده با split یا شرایط عملیاتی متفاوت طراحی کنید و baseline را مقایسه کنید.\n\n## پاسخ‌نامه و راهنمای ارزیابی\n{detail['concept']}\n\nخروجی مورد انتظار: {deliverable}\n",encoding="utf-8")
    return list(deckdir.glob("*.pptx"))

# ---------------- Speaker script ----------------
SPEAKER = [
 ("افتتاح و صورت مسئله","۰:۵۰","موضوع ارائه کشف هوشمند دستکاری و جعل داده حسگرهای IoT است. مسئله فقط قطع ارتباط یا نفوذ به شبکه نیست؛ ممکن است پیام به‌درستی منتقل شود اما مقدار اندازه‌گیری جعلی، قدیمی یا ناسازگار باشد. مسیر ارائه را از تعریف مسئله تا ارزیابی و مرز پیاده‌سازی مرور می‌کنم.","تفاوت سلامت اتصال و سلامت داده چیست؟"),
 ("سه الگوی اصلی خطا","۱:۰۰","داده می‌تواند مستقیماً تغییر داده شود، از گذشته بازپخش شود یا با شرایط زمانی و فرایندی سازگار نباشد. همین تفکیک نشان می‌دهد که یک کنترل امنیتی واحد برای همه سناریوها کافی نیست.","آیا داده‌ای با قالب معتبر می‌تواند نادرست باشد؟"),
 ("چهار لایه اعتماد","۱:۱۰","هویت دستگاه، تمامیت پیام، تازگی و ترتیب، و صحت فیزیکی باید جداگانه بررسی شوند. HMAC پاسخ دو پرسش اول را در چارچوب کلید معتبر پوشش می‌دهد، اما مقدار فیزیکی را تضمین نمی‌کند.","کدام لایه برای تشخیص مقدار جعلی ضروری است؟"),
 ("معماری مرجع","۱:۱۰","جریان از دریافت و ذخیره خام شروع می‌شود، از احراز هویت و اعتبارسنجی می‌گذرد، ویژگی‌ها ساخته می‌شوند، Detector تصمیم می‌گیرد و سپس هشدارها به رخداد تبدیل می‌شوند. هر مرحله باید ورودی، خروجی و دلیل خود را ثبت کند.","چرا داده خام را جدا نگه می‌داریم؟"),
 ("قرارداد داده","۰:۵۵","برای تحلیل درست، علاوه بر مقدار باید شناسه حسگر، واحد، event_time، received_at، Sequence و منشأ داده داشته باشیم. به‌ویژه در Replay، تفاوت زمان رخداد و زمان دریافت سرنخ مهمی است.","اگر دو زمان را یکی کنیم چه چیزی را از دست می‌دهیم؟"),
 ("شش خانواده حمله","۱:۱۵","شش خانواده اصلی شامل تزریق داده جعلی، بازپخش، انجماد، رانش تدریجی، جهش و ناسازگاری چندحسگری هستند. باید برای هرکدام سناریو و معیار مستقل تعریف شود، زیرا الگوی مشاهده و زمان تشخیص متفاوت است.","کدام حمله ممکن است مقدار معقول اما قدیمی داشته باشد؟"),
 ("نشانه‌های زمانی","۱:۰۰","برخی حملات در یک نقطه مشخص می‌شوند، برخی در پنجره زمانی و برخی فقط در رابطه بین حسگرها. نمودار این اسلاید شماتیک آموزشی است و نتیجه واقعی مدل نیست؛ در ارزیابی باید داده و برچسب مستند باشد.","چرا تحلیل پنجره‌ای برای Freeze مفید است؟"),
 ("جزئیات Replay","۱:۰۰","در API دریافت، بدنه خام با HMAC-SHA256 امضا می‌شود و سرور پیش از JSON parsing، Timestamp و امضا را بررسی و Nonce را Claim می‌کند. در چند Worker، Redis با SET NX EX مانع Claim هم‌زمان می‌شود. همچنین event_time قدیمی و received_at جدید می‌تواند Replay زمانی را آشکار کند؛ امضا به‌تنهایی حقیقت فیزیکی مقدار را اثبات نمی‌کند.","تفاوت Retry مشروع با Replay مخرب چیست؟"),
 ("مهندسی ویژگی","۱:۱۰","اختلاف نمونه، نرخ تغییر، میانگین و انحراف پنجره‌ای و residual بین حسگرها ویژگی‌های پایه‌اند. نکته حیاتی جلوگیری از نشت برچسب است؛ ستون‌هایی مانند label و attack_type نباید ورودی مدل باشند.","چرا Scaling باید فقط روی Train Fit شود؟"),
 ("انتخاب Detector","۱:۱۵","در کتابخانه، Baselineهای Robust Z-score، Rate of Change، EWMA، CUSUM، IQR و Stuck-at موجودند. ماژول‌های اختیاری scikit-learn و PyTorch نیز مدل‌های ML و MLP/CNN1D/LSTM/GRU/Autoencoder را فراهم می‌کنند؛ اما وجود ماژول با داشتن Benchmark جامع و برتری تجربی یکی نیست.","چه زمانی پیچیدگی مدل ارزش هزینه را دارد؟"),
 ("همجوشی چندحسگری","۰:۵۵","ناسازگاری ممکن است فقط وقتی آشکار شود که چند اندازه‌گیری کنار هم دیده شوند. اما همبستگی آماری الزاماً قید فیزیکی نیست؛ باید رابطه و تأخیرها بر اساس فرایند تعریف شوند.","یک رابطه معتبر بین دو حسگر را چگونه مستند می‌کنیم؟"),
 ("دیتاست و منشأ","۰:۵۵","برای هر دیتاست باید منبع، مجوز، Hash، نسخه، ساختار برچسب و محدودیت تعمیم ثبت شود. در داده مصنوعی نیز Seed و نسخه Generator ضروری‌اند؛ داده مصنوعی شاهد عملکرد صنعتی نیست.","چه چیزی بازتولیدپذیری را ممکن می‌کند؟"),
 ("پایگاه داده","۰:۵۵","داده اندازه‌گیری، سناریو، نتیجه تشخیص، رخداد و نسخه مدل باید به شکل قابل ردیابی ذخیره شوند. در نسخه فعلی SQLite اجرایی است و آداپتور اختیاری PostgresStore با تست Integration واقعی PostgreSQL 16 وجود دارد؛ Migration، TimescaleDB و benchmark باقی‌اند.","چرا تصمیم مدل باید به نسخه مدل و داده وصل باشد؟"),
 ("Split و نشت داده","۱:۱۰","برای سنجش تعمیم به آینده از Temporal Split، برای دستگاه جدید Device Split و برای رخداد جدید Event Split استفاده می‌کنیم. پنجره‌های هم‌پوشان نباید بین Train و Test پخش شوند.","کدام Split به ادعای تعمیم تیم نزدیک‌تر است؟"),
 ("معیارهای ارزیابی","۱:۱۰","معیار Point-level با Precision، Recall، F1 و FPR ارزیابی می‌شود. در سطح رخداد، Recall رخداد، تأخیر تشخیص، تعداد هشدار کاذب در واحد زمان و شناسایی درست حسگر اهمیت دارند.","چرا Accuracy به تنهایی کافی نیست؟"),
 ("امتیاز رسمی","۱:۰۰","امتیاز پایه ۱۰۰ است و طراحی محیط آزمایش و چارچوب ارزیابی را می‌سنجد. ۴۰ امتیاز تشویقی به پیاده‌سازی یا شبیه‌سازی، نتایج کمی، تشخیص جزئیات حمله و نوآوری اختصاص دارد. پس طراحی دقیق را با اجرای عملی یکی نگیریم.","کدام موارد برای امتیاز پایه لازم‌اند؟"),
 ("وضعیت واقعی پیاده‌سازی","۱:۱۰","در نسخه فعلی، شبیه‌ساز پنج حسگر، شش حمله آفلاین، HMAC، Detectorهای آماری، ماژول‌های اختیاری ML/DL، داشبورد آفلاین Streamlit، SQLite و PostgresStore وجود دارند. API ingestion و OIDC/JWT انسانی با Role و Scope و Audit برای Model Registry پیاده‌سازی شده‌اند؛ PostgreSQL 16 و Redis در CI آزموده می‌شوند. MQTT امن، MFA و چرخه حساب/Token در IdP، TLS/KMS/SIEM عملیاتی، Migration/TimescaleDB و Benchmark جامع چنددیتاستی باز هستند.","چرا باید وضعیت اجرا را شفاف گفت؟"),
 ("جمع‌بندی و پرسش","۰:۵۰","راهکار قابل دفاع باید چهار لایه اعتماد، شش خانواده حمله، داده قابل ممیزی، Split بدون نشت و معیارهای نقطه‌ای و رخدادی را پوشش دهد. ادعا باید متناسب با شواهد باشد و محدودیت‌ها بخشی از گزارش علمی هستند.","از هر ادعای فنی چه شاهدی ارائه می‌کنید؟"),
]

def build_speaker(out):
    d=init_doc("متن سخنرانی منتور")
    cover(d,"متن کامل سخنرانی منتور","هماهنگ با ارائه ۱۸ اسلایدی نسخه ۱٫۶","راهنمای ارائه، زمان‌بندی و پرسش تعاملی")
    add_heading(d,"راهنمای اجرا",1)
    add_bullets(d,["زمان پیشنهادی کل: حدود ۱۸ تا ۲۰ دقیقه؛ با پرسش و گفت‌وگو قابل افزایش است.","متن هر اسلاید را با بیان طبیعی ارائه کنید؛ لازم نیست عیناً خوانده شود.","نمودارهای مفهومی را به‌عنوان مثال آموزشی معرفی کنید، نه نتیجه تجربی.","در بیان وضعیت فنی، قابلیت پیاده‌سازی‌شده را از مسیر توسعه جدا کنید."])
    add_table(d,["اسلاید","موضوع","زمان پیشنهادی"],[(str(i+1),x[0],x[1]) for i,x in enumerate(SPEAKER)],[2.2,10.5,3.3],9.5)
    for i,(title,timing,body,question) in enumerate(SPEAKER,1):
        add_heading(d,f"اسلاید {i:02d} | {title}",2)
        add_callout(d,"زمان",timing,PALE_CYAN,CYAN)
        add_p(d,body,11.5)
        add_callout(d,"پرسش تعاملی",question,PALE_AMBER,AMBER)
    remove_trailing_empty_body_paragraphs(d)
    faq_heading = add_heading(d,"پاسخ به پرسش‌های احتمالی داور",1)
    # Keep the final Q&A table on its own content page. The final Word paragraph
    # after a table must exist; this prevents it spilling onto a blank PDF page.
    faq_heading.paragraph_format.page_break_before = True
    qa=[
      ("آیا HMAC می‌تواند جعل مقدار حسگر را کشف کند؟","خیر؛ HMAC هویت کلید و تمامیت پیام را می‌سنجد. اگر دستگاه معتبر مقدار جعلی تولید و امضا کند، کنترل‌های فیزیکی و زمانی لازم است."),
      ("چرا Replay با جهش یکی نیست؟","در Replay مقدار ممکن است طبیعی باشد؛ تازگی، ترتیب و اختلاف event_time با received_at سرنخ اصلی است."),
      ("چگونه از نشت داده جلوگیری می‌کنید؟","Split زمانی/دستگاهی/رخدادی، Fit کردن پیش‌پردازش فقط روی Train و جلوگیری از عبور پنجره‌های هم‌پوشان از مرز Split."),
      ("آیا PostgreSQL یا Deep Learning اکنون اجرا می‌شود؟","SQLite مسیر پیش‌فرض محلی و PostgresStore مسیر اختیاری است که روی PostgreSQL 16 در CI تست می‌شود؛ TimescaleDB و Migration هنوز تکمیل نشده‌اند. ماژول‌های اختیاری PyTorch شامل MLP، CNN1D، LSTM، GRU و Autoencoder هستند و CPU validation دارند؛ اما Benchmark جامع چنددیتاستی هنوز انجام نشده است."),
    ]
    add_table(d,["پرسش","پاسخ دقیق"],qa,[5.0,11.0],9.8)
    remove_trailing_empty_body_paragraphs(d)
    path=out/"IoT_Sensor_Integrity_Mentor_Speaker_Script_FA_v1.6.docx"; d.save(path); return path

# ---------------- Handouts ----------------
MODULE_DETAIL = {
0:{"concept":"مسئله مسابقه را به یک مسئله مهندسی قابل آزمون تبدیل کنید. ابتدا دامنه کاربرد، دارایی‌های داده‌ای، حسگرها، مسیر تولید اندازه‌گیری، دارایی‌های مورد اعتماد و پیامد یک تصمیم اشتباه را مشخص کنید. مسئله باید با واحد تحلیل روشن بیان شود: رکورد اندازه‌گیری، پنجره زمانی یا رخداد چندحسگری.","example":"در پایش مخزن، تیم به‌جای عنوان کلی «تشخیص حمله»، مسئله را چنین تعریف می‌کند: تشخیص هر تغییر غیرمجاز در دما، فشار، سطح و جریان؛ تعیین حسگر متأثر و زمان شروع رخداد؛ حفظ داده خام و ارائه شواهد قابل بازبینی.","lab":"یک Problem Charter یک‌صفحه‌ای بسازید: حوزه، حسگرها، کاربر نهایی، تهدیدها، فرضیات، پیامد خطا، داده در دسترس و معیار موفقیت.","code":"score = {\n    'domain_and_attack_taxonomy': 10,\n    'existing_methods_review': 10,\n    'technical_design_and_architecture': 30,\n    'coverage_strengths_weaknesses': 20,\n    'testbed_and_evaluation_framework': 20,\n    'technical_report_and_references': 5,\n    'presentation': 5,\n}\nassert sum(score.values()) == 100"},
1:{"concept":"IoT را به‌صورت یک زنجیره اندازه‌گیری ببینید: عنصر حسگر، مبدل، کنترلر/گیت‌وی، شبکه انتقال، سرویس دریافت و ذخیره‌سازی. تفاوت event_time و received_at باید از ابتدا حفظ شود. Sampling rate، واحد، محدوده، دقت، رزولوشن و زمان کالیبراسیون برای تفسیر داده حیاتی‌اند.","example":"در سامانه پایش دما، حسگر هر ثانیه نمونه می‌فرستد؛ گیت‌وی پیام MQTT را دریافت می‌کند و ممکن است به‌دلیل ازدحام، نمونه با تأخیر به سرویس برسد. ثبت یک زمان واحد، تأخیر انتقال را پنهان می‌کند.","lab":"یک Data Contract با پنج حسگر پایه ایجاد کنید. برای هر حسگر واحد، محدوده مهندسی، نرخ نمونه‌برداری، شناسه و سیاست Timestamp را مشخص کنید.","code":"from dataclasses import dataclass\nfrom datetime import datetime\n\n@dataclass(frozen=True)\nclass Measurement:\n    sensor_id: str\n    value: float\n    unit: str\n    event_time: datetime\n    received_at: datetime\n    sequence_number: int"},
2:{"concept":"امنیت داده حسگر حداقل چهار پرسش مستقل دارد: هویت دستگاه، تمامیت پیام، تازگی پیام و صحت فیزیکی اندازه‌گیری. Hash اثر انگشت داده است؛ HMAC تمامیت پیام را در چارچوب کلید مشترک می‌سنجد؛ Nonce/Sequence از پذیرش دوباره پیام جلوگیری می‌کند. هیچ‌یک به‌تنهایی درستی فیزیکی مقدار را اثبات نمی‌کند.","example":"اگر دستگاه معتبر و دارای کلید صحیح، به‌دلیل Firmware آلوده فشار جعلی تولید کند، HMAC معتبر خواهد بود. تشخیص این مورد نیازمند روند زمانی، حسگر مرجع یا قید فرایندی است.","lab":"پیام نمونه را با HMAC-SHA256 امضا کنید، یک بایت بدنه را تغییر دهید و اعتبارسنجی را تکرار کنید. سپس همان پیام را با Nonce تکراری ارسال و رفتار Replay Guard را بررسی کنید.","code":"import hmac, hashlib\n\ndef sign_message(key: bytes, body: bytes) -> str:\n    return hmac.new(key, body, hashlib.sha256).hexdigest()\n\ndef verify_message(key: bytes, body: bytes, signature: str) -> bool:\n    expected = sign_message(key, body)\n    return hmac.compare_digest(expected, signature)"},
3:{"concept":"مدل تهدید باید Actor، Capability، Access، Target، Action، Impact و Detection Opportunity را از هم جدا کند. حمله بیرونی به مسیر ارتباطی با مهاجم داخلی یا دستگاه آلوده تفاوت دارد. هر فرض باید صریح باشد: آیا مهاجم به کلید دسترسی دارد؟ آیا می‌تواند ساعت دستگاه را تغییر دهد؟ آیا به چند حسگر دسترسی دارد؟","example":"برای Replay فرض کنید مهاجم یک پیام معتبر ثبت‌شده را در همان کانال دوباره ارسال می‌کند اما کلید دستگاه را نمی‌داند. در این حالت کنترل تازگی و Sequence اهمیت بیشتری از تحلیل مقدار فیزیکی دارد.","lab":"برای هر یک از شش خانواده حمله یک ردیف Actor–Capability–Action–Impact–Evidence بنویسید و کنترل پیشگیرانه و کشف‌محور را جدا کنید.","code":"threat = {\n    'actor': 'compromised_gateway',\n    'capabilities': ['capture_and_retransmit'],\n    'target': 'sensor_measurement_stream',\n    'action': 'replay_old_measurement',\n    'impact': 'stale_state_is_accepted',\n    'evidence': ['event_time', 'sequence_number', 'nonce']\n}"},
4:{"concept":"سری زمانی فقط دنباله‌ای از اعداد نیست؛ روند، فصل‌مندی، خودهمبستگی، نویز، داده گمشده، تغییر رژیم عملیاتی و تأخیر نمونه‌برداری معنا ایجاد می‌کنند. تحلیل پنجره‌ای ویژگی محلی را در طول زمان محاسبه می‌کند؛ اندازه پنجره باید با سرعت پدیده و نرخ نمونه‌برداری متناسب باشد.","example":"اگر سنسور در وضعیت پایدار باشد، واریانس پایین طبیعی است؛ همان واریانس در زمانی که بار پمپ در حال تغییر است می‌تواند نشانه Freeze باشد. بنابراین زمینه عملیاتی لازم است.","lab":"داده سالم را روی پنجره‌های کوتاه و بلند رسم کنید؛ میانگین، انحراف معیار، نرخ تغییر و خودهمبستگی را محاسبه و اثر تغییر اندازه پنجره را تفسیر کنید.","code":"rolling_mean = df['value'].rolling(window=12, min_periods=6).mean()\nrolling_std = df['value'].rolling(window=12, min_periods=6).std()\ndelta = df['value'].diff()\nrate = delta / df['event_time'].diff().dt.total_seconds()"},
5:{"concept":"پیش‌پردازش باید کیفیت داده را بهتر کند، نه شواهد حمله را حذف کند. واحدها را یکسان کنید، timestamp را UTC کنید، رکورد تکراری را طبقه‌بندی کنید و Missingness را علامت بزنید. Imputation باید فقط روی داده آموزش برازش شود. ستون‌های برچسب، نوع حمله، شناسه رخداد یا مقدار اصلی نباید به‌طور تصادفی وارد ورودی مدل شوند.","example":"حذف همه outlierها پیش از آموزش ممکن است دقیقاً نمونه‌های Spike و FDI را پاک کند؛ بهتر است داده خام حفظ شود و ویژگی کیفیت یا پرچم مشکوک جداگانه اضافه شود.","lab":"یک Pipeline بسازید که schema validation، تبدیل واحد، sort زمانی، duplicate report و feature extraction را اجرا کند. قبل و بعد تعداد رکوردها را ثبت کنید.","code":"from sklearn.model_selection import GroupShuffleSplit\nfrom sklearn.preprocessing import StandardScaler\n\n# Split by attack event before fitting transformations\nsplit = GroupShuffleSplit(test_size=0.2, n_splits=1, random_state=42)\ntrain_idx, test_idx = next(split.split(X, y, groups=event_id))\nscaler = StandardScaler().fit(X.iloc[train_idx])\nX_train = scaler.transform(X.iloc[train_idx])\nX_test = scaler.transform(X.iloc[test_idx])"},
6:{"concept":"Robust Z-score از Median و MAD استفاده می‌کند و نسبت به مقدارهای پرت از میانگین/انحراف معیار مقاوم‌تر است. EWMA به داده‌های جدید وزن بیشتر می‌دهد؛ CUSUM انحراف‌های کوچک ولی پایدار را انباشته می‌کند؛ IQR دامنه مقاوم توزیع را تخمین می‌زند. انتخاب آستانه باید با هزینه هشدار کاذب و از دست‌دادن حمله توازن داشته باشد.","example":"در سیگنال فشار با Median=100 و MAD=2، مقدار 108 امتیاز مقاوم بزرگی می‌گیرد؛ اما آستانه نهایی باید با زمینه، واحد، روند و دوره‌های طبیعی بررسی شود.","lab":"برای FDI، Spike و Drift، Robust Z-score و EWMA را مقایسه کنید. اثر طول پنجره و آستانه را بر FPR و Detection Delay ثبت کنید.","code":"import numpy as np\nmedian = np.median(x)\nmad = np.median(np.abs(x - median))\nrobust_z = 0.6745 * (x - median) / max(mad, 1e-9)\nalert = np.abs(robust_z) > 3.5"},
7:{"concept":"یادگیری نظارت‌شده از برچسب‌های معتبر برای طبقه‌بندی استفاده می‌کند؛ بدون‌نظارت به ساختار داده سالم/مخلوط تکیه دارد؛ نیمه‌نظارت‌شده با تعداد محدود برچسب کار می‌کند. واحد Split باید با ادعای تعمیم سازگار باشد. Overfitting، عدم توازن کلاس‌ها و Data Leakage می‌توانند نتیجه ظاهراً عالی اما بی‌اعتبار بسازند.","example":"اگر هدف تشخیص حمله روی دستگاه جدید است، Split تصادفی رکوردها مناسب نیست؛ تمام نمونه‌های دستگاه آزمون باید از آموزش کنار گذاشته شوند.","lab":"برای هر یک از سه سناریوی تعمیم (آینده، دستگاه جدید، رخداد جدید) Split مناسب پیشنهاد و خطرهای نشت را فهرست کنید.","code":"from sklearn.metrics import classification_report\nprint(classification_report(y_test, y_pred, digits=3, zero_division=0))"},
8:{"concept":"Random Forest تعامل ویژگی‌ها را با مجموعه‌ای از درخت‌ها مدل می‌کند؛ SVM مرز تصمیم را با Margin می‌سازد؛ One-Class SVM برای مدل‌سازی ناحیه رفتار عادی استفاده می‌شود؛ Isolation Forest نمونه‌های زودایزوله‌شونده را ناهنجار می‌بیند؛ LOF چگالی محلی را مقایسه می‌کند؛ Gradient Boosting خطاهای مدل‌های متوالی را کاهش می‌دهد.","example":"برای حملات دارای برچسب مانند FDI و Spike، Random Forest می‌تواند baseline طبقه‌بندی باشد؛ برای داده بدون برچسب حمله، Isolation Forest روی دوره سالم گزینه بررسی است.","lab":"دو مدل را با Split، ویژگی‌ها، بودجه تنظیم و معیار یکسان مقایسه کنید. ماتریس اغتشاش، PR-AUC و FPR را در کنار زمان آموزش گزارش کنید.","code":"from sklearn.ensemble import RandomForestClassifier\nmodel = RandomForestClassifier(n_estimators=300, class_weight='balanced',\n                               random_state=42, n_jobs=-1)\nmodel.fit(X_train, y_train)\ny_pred = model.predict(X_test)"},
9:{"concept":"MLP روابط غیرخطی بین ویژگی‌ها را می‌آموزد؛ CNN الگوهای محلی پنجره را استخراج می‌کند؛ LSTM و GRU وابستگی ترتیبی را با سازوکار دروازه‌ای مدل می‌کنند؛ Autoencoder نمایش فشرده بازسازی را می‌آموزد و خطای بازسازی می‌تواند امتیاز ناهنجاری باشد. DL به داده کافی، کنترل ظرفیت و ارزیابی مستقل نیاز دارد.","example":"یک LSTM می‌تواند توالی پنجره‌ای فشار را دریافت کند؛ اما اگر پنجره‌های هم‌پوشان یک رخداد به‌صورت تصادفی در Train و Test قرار گیرند، نتیجه خوش‌بینانه می‌شود.","lab":"یک baseline آماری، یک مدل کلاسیک و یک مدل توالی را روی Split زمانی/رخدادی مقایسه کنید. زمان آموزش، latency استنتاج و footprint را نیز ثبت کنید.","code":"# Sequence construction: (samples, timesteps, features)\nX_seq = np.stack([X[i-window:i] for i in range(window, len(X))])\n# Keep event groups intact when splitting windows; never randomly\n# distribute adjacent windows from the same attack event."},
10:{"concept":"شش خانواده حمله از نظر شکل زمانی و شواهد مورد نیاز متفاوت‌اند. FDI مقدار را مستقیم تغییر می‌دهد؛ Replay محتوای معتبر اما قدیمی را بازمی‌گرداند؛ Freeze پویایی را متوقف می‌کند؛ Drift بایاس انباشته می‌سازد؛ Spike جهش کوتاه دارد؛ Cross-sensor رابطه مجموعه اندازه‌گیری‌ها را نقض می‌کند.","example":"در سناریوی مخزن، Replay ممکن است مقدار سطحی کاملاً معقول نشان دهد؛ ولی event_time قدیمی یا sequence تکراری است. Cross-sensor ممکن است زمانی آشکار شود که سطح مخزن با جریان ورودی/خروجی ناسازگار باشد.","lab":"برای هر حمله یک کپی از داده سالم بسازید، original را حفظ کنید، seed و پارامتر شدت/مدت را ثبت و برای point و event label رکورد بسازید.","code":"# Example: bounded false-data offset on a copied series\nmodified = healthy.copy()\nmodified.loc[start:end, 'value'] += offset\nmodified.loc[start:end, 'label'] = 1\nmodified.loc[start:end, 'attack_type'] = 'FDI'\n# Preserve healthy data and store event metadata separately."},
11:{"concept":"Sensor Fusion اطلاعات چند حسگر را در سطح داده، ویژگی یا تصمیم ترکیب می‌کند. Pearson رابطه خطی را می‌سنجد؛ Spearman وابستگی رتبه‌ای را؛ Covariance به مقیاس حساس است؛ Mutual Information وابستگی غیرخطی را می‌تواند نشان دهد. با این حال، correlation مساوی causality یا قانون فیزیکی نیست.","example":"در مخزن، تغییر سطح تابع جریان ورودی، خروجی و حجم هندسی است؛ رابطه باید با تأخیرها، وضعیت شیرها و سناریوی عملیاتی تنظیم شود، نه فقط با همبستگی داده تاریخی.","lab":"یک Sensor Dependency Graph بسازید و برای هر یال، نوع رابطه، تأخیر، واحد، شرایط اعتبار و منبع تأیید را ثبت کنید.","code":"corr = df[['temperature','pressure','flow_rate','level']].corr(method='pearson')\nresidual = level_observed - level_expected_from_process\n# A large residual is evidence to investigate, not proof of attack."},
12:{"concept":"مهندسی دیتاست شامل منشأ، ساختار، کیفیت، برچسب، نسخه‌بندی و مجوز است. دیتاست عمومی صنعتی لزوماً label مربوط به دستکاری داده حسگر را ندارد؛ برخی مجموعه‌ها بیشتر حمله به فرایند یا شبکه را ثبت کرده‌اند. داده مصنوعی باید با generator version، seed و پارامتر سناریو همراه باشد.","example":"یک Dataset Card باید روشن کند کدام ستون‌ها ground truth هستند، attack_type چطور تولید شده، آیا برچسب بر اساس تزریق مصنوعی است یا annotation انسانی و چه محدودیت‌هایی برای تعمیم وجود دارد.","lab":"برای هر دیتاست، metadata.json، schema، checksum، class distribution و گزارش missingness تولید کنید.","code":"import hashlib\nfrom pathlib import Path\nsha256 = hashlib.sha256(Path('measurements.csv').read_bytes()).hexdigest()\nprint(sha256)"},
13:{"concept":"مدل رابطه‌ای با Primary Key، Foreign Key، Constraint و Index یکپارچگی را حفظ می‌کند. SQLite برای مسیر ساده و آفلاین مناسب است؛ PostgreSQL برای هم‌زمانی، کنترل دسترسی و بار عملیاتی گسترده‌تر طراحی شده است. پایگاه داده سری زمانی برای حجم بالا و پرس‌وجوهای زمانی می‌تواند گزینه توسعه باشد.","example":"sensor_measurements به sensor_id ارجاع می‌دهد؛ attack_events رکورد رخداد را نگه می‌دارد و جدول واسط attack_event_sensors رابطه چندبه‌چند رخداد و حسگر را ثبت می‌کند.","lab":"Schema را اجرا کنید، رکورد معتبر و نامعتبر وارد کنید، Foreign Key را آزمایش و Backup/Restore را با checksum تأیید کنید.","code":"CREATE TABLE sensor_measurements (\n  measurement_id TEXT PRIMARY KEY,\n  sensor_id TEXT NOT NULL,\n  event_time TEXT NOT NULL,\n  received_at TEXT NOT NULL,\n  value REAL NOT NULL,\n  unit TEXT NOT NULL,\n  sequence_number INTEGER,\n  FOREIGN KEY(sensor_id) REFERENCES sensors(sensor_id)\n);"},
14:{"concept":"معماری باید مرز مسئولیت‌ها را روشن کند: ingestion، authentication، validation، raw storage، preprocessing، feature pipeline، detector، event correlation، alerting، audit و evaluation. هر مرحله باید خطاهای خود را ثبت کند؛ شکست یک مرحله نباید به تصمیم مبهم یا حذف داده منجر شود.","example":"وقتی Timestamp نامعتبر است، پیام باید با reason code مشخص به مسیر quarantine برود؛ نباید به‌عنوان نمونه سالم به مدل برسد یا بی‌ردپا حذف شود.","lab":"برای هر بلوک یک جدول Input–Output–Failure–Log–Owner بسازید و جریان داده را از نمونه ورودی تا Detection Record ردیابی کنید.","code":"def process_measurement(message, auth, validator, featurizer, detector):\n    auth_result = auth.verify(message)\n    if not auth_result.accepted:\n        return {'status': 'rejected', 'reason': auth_result.reason}\n    clean = validator.validate(message)\n    features = featurizer.transform(clean)\n    return detector.predict(features)"},
15:{"concept":"Experimental Design باید hypothesis، unit of analysis، baseline، split، metric، repeated seeds و uncertainty را پیش از مشاهده نتیجه مشخص کند. Point-level عملکرد روی رکوردها را می‌سنجد؛ Event-level توان کشف رخداد، تأخیر و بار هشدار را. تطبیق alarm-to-event باید tolerance و merge rule ثابت داشته باشد.","example":"اگر از یک رخداد ۱۰۰۰ نمونه وجود دارد، split تصادفی رکوردها می‌تواند همان الگو را در Train و Test قرار دهد. Event-based split رخدادها را مستقل نگه می‌دارد.","lab":"پروتکل آزمایش را قبل از اجرا بنویسید: فرضیه، baseline، split، seeds، معیار، روش تطبیق رخداد و تحلیل خطا.","code":"from sklearn.metrics import precision_score, recall_score, f1_score\nmetrics = {\n 'precision': precision_score(y_true, y_pred, zero_division=0),\n 'recall': recall_score(y_true, y_pred, zero_division=0),\n 'f1': f1_score(y_true, y_pred, zero_division=0),\n}"},
16:{"concept":"پروژه نهایی یک زنجیره قابل اجرا از داده سالم تا گزارش است. توسعه را به مراحل کوچک تقسیم کنید: پیکربندی، تولید داده، سناریوی حمله، validation، feature extraction، detector، event correlation، database و گزارش. هر مرحله باید CLI یا API مشخص و تست پذیرش داشته باشد.","example":"یک اجرای end-to-end با seed ثابت و پیکربندی ذخیره‌شده انجام دهید؛ سپس checksum فایل‌های ورودی/خروجی، نسخه کد، زمان اجرا و معیارها را در experiment record ثبت کنید.","lab":"یک سناریوی کامل شامل یک حسگر و یک حمله بسازید، خروجی CSV و JSON تولید کنید، در SQLite ذخیره کنید و گزارش point/event تحویل دهید.","code":"# Example command pattern from the repository\npython -m iot_sensor_integrity.cli.main --help\n# Use the documented project CLI options in README/QUICKSTART_FA.md\n# Record config, seed, package versions and output checksums."},
17:{"concept":"گزارش علمی باید مسئله، کار مرتبط، روش، داده، Threat Model، معماری، آزمایش، نتایج، محدودیت و منابع را پوشش دهد. هر ادعا باید به شاهد متصل باشد. نمودار باید واحد، محور، نمونه‌گیری، بازه عدم‌قطعیت در صورت وجود و عبارت روشن درباره داده واقعی/مصنوعی داشته باشد.","example":"به‌جای «مدل دقت بسیار بالایی دارد»، گزارش باید بگوید کدام داده، کدام split، کدام seed، کدام baseline و کدام metric استفاده شده و فایل نتیجه کجاست.","lab":"یک ارائه ۸ تا ۱۲ دقیقه‌ای بسازید که ۱) مسئله ۲) شکاف ۳) راهکار ۴) آزمایش ۵) نتیجه ۶) محدودیت را با ترتیب منطقی نمایش دهد.","code":"report_sections = [\n 'Problem and scope', 'Threat model', 'Related work',\n 'Method and architecture', 'Dataset and split',\n 'Experiments and metrics', 'Results and error analysis',\n 'Limitations', 'References'\n]"},
18:{"concept":"موضوعات پیشرفته زمانی معنا دارند که Baseline و شکاف علمی مشخص شده باشند. Explainable AI به علت تصمیم کمک می‌کند؛ Concept Drift تغییر توزیع یا رابطه را پایش می‌کند؛ Ensemble چند شاهد مکمل را ترکیب می‌کند؛ Uncertainty امکان abstention می‌دهد؛ Edge AI محدودیت حافظه و latency را لحاظ می‌کند؛ Physics-informed detection قیود فیزیکی را وارد مدل می‌کند.","example":"اگر مدل بین دو کلاس با اطمینان پایین مردد است، تصمیم abstain و ارسال به بررسی انسانی می‌تواند از طبقه‌بندی قطعی و اشتباه جلوگیری کند.","lab":"یک توسعه پیشرفته انتخاب کنید و سؤال پژوهشی، فرضیه، baseline، ablation، معیار و هزینه محاسباتی آن را تعریف کنید.","code":"# EWMA as a lightweight online monitoring baseline\nalpha = 0.2\nstate = float(x[0])\nfor value in x[1:]:\n    state = alpha * float(value) + (1 - alpha) * state\n# Monitor the residual between observation and expected state."}
}

def build_module_handout(m,out):
    mid,title,obj,topics,lab,deliverable,pitfall=m
    detail=MODULE_DETAIL[mid]
    d=init_doc(f"ماژول {mid:02d}")
    cover(d,f"ماژول {mid:02d} | {title}",obj,"جزوه تخصصی درس، کارگاه و ارزیابی")
    add_heading(d,"۱. جایگاه جلسه در مسیر پروژه",1)
    add_p(d,f"این جلسه بخشی از زنجیره آموزشی تشخیص دستکاری داده حسگر است. خروجی مورد انتظار آن «{deliverable}» است. آموزش باید با یک مسئله واقعی‌نما آغاز شود و در پایان به یک artifact قابل بررسی ختم شود.")
    add_heading(d,"۲. اهداف یادگیری",1)
    add_bullets(d,[f"مفهوم اصلی را با واژگان فنی درست تعریف کنید: {title}.","فرضیات، ورودی‌ها، خروجی‌ها و مرزهای کاربرد روش را مشخص کنید.","ارتباط موضوع را با شش خانواده دستکاری و معیارهای مسابقه توضیح دهید.","یک آزمایش کوچک و بازتولیدپذیر با ثبت Seed و نسخه داده طراحی کنید.","نتیجه، خطا و محدودیت را از ادعای اثبات‌نشده تفکیک کنید."])
    add_heading(d,"۳. پیش‌نیاز و واژگان کلیدی",1)
    add_p(d,"پیش‌نیاز: آشنایی مقدماتی با داده‌های حسگر، جدول‌های داده و مفهوم زمان. پیش‌نیازهای خاص‌تر باید پیش از شروع تمرین توسط مدرس مرور شوند.")
    add_table(d,["اصطلاح","تعریف کاربردی"],[(x.strip(),f"مفهومی که در {title} برای توصیف رفتار، داده یا تصمیم استفاده می‌شود؛ تعریف دقیق آن باید در قرارداد داده و گزارش حفظ شود.") for x in topics.split("؛")[:8]],[4.3,12.7],9.3)
    add_heading(d,"۴. مبانی نظری و منطق فنی",1); add_p(d,detail['concept'],12)
    add_heading(d,"۵. مثال کاربردی مرحله‌به‌مرحله",1); add_p(d,detail['example'],11.5)
    add_callout(d,"نکته تفسیری",pitfall,PALE_AMBER,AMBER)
    add_heading(d,"۶. روش اجرا و آزمایش",1)
    add_p(d,"سناریوی کارگاهی: "+detail['lab'],11.5)
    add_bullets(d,["نسخه سالم داده را فقط خواندنی نگه دارید و هر تغییر را روی کپی مستقل اعمال کنید.","Timestamp رخداد و زمان دریافت را جدا ذخیره کنید؛ واحدها و شناسه حسگر را حذف نکنید.","پیکربندی، Seed، نسخه Generator و پارامترهای حمله را همراه خروجی نگه دارید.","Point-level و Event-level را جدا ارزیابی کنید و هیچ برچسب Metadata را به‌جای Prediction مدل گزارش نکنید."])
    add_heading(d,"۷. نمونه کد یا قرارداد فنی",1); add_code(d,detail['code'])
    add_p(d,"نمونه کد بالا برای آموزش و تشریح اصل روش است. در اجرای پروژه، آن را با ماژول متناظر مخزن، نسخه وابستگی‌ها، schema واقعی و آزمون‌های موجود تطبیق دهید؛ خروجی مثال به‌تنهایی نتیجه آزمایش محسوب نمی‌شود.",10.2,SLATE)
    add_heading(d,"۸. خروجی‌های مورد انتظار و معیار تحویل",1)
    add_callout(d,"Artifact تحویلی",deliverable,PALE_CYAN,CYAN)
    add_table(d,["معیار","شاهد قابل قبول","کنترل مدرس"],[
      ("درستی فنی","تعریف، ورودی و خروجی دقیق","فرض‌ها و واحدها ثبت شده‌اند؟"),
      ("قابلیت بازتولید","Seed، نسخه، پیکربندی و checksum","اجرای مجدد قابل مقایسه است؟"),
      ("تحلیل","خطا، محدودیت و نمونه شکست","False Positive/Negative بررسی شده؟"),
      ("ارتباط با مسابقه","نگاشت به حمله/امتیاز/آزمایش","خروجی به معیار رسمی وصل است؟")],[3.1,6.8,7.1],9.1)
    add_heading(d,"۹. تمرین‌های سطح‌بندی‌شده",1)
    add_table(d,["سطح","تمرین"],[
      ("مقدماتی",f"یک نمونه کوچک مرتبط با «{title}» رسم کنید و مفاهیم اصلی را روی آن برچسب بزنید."),
      ("متوسط",f"روش یا Pipeline مربوط به «{title}» را روی داده مصنوعی اجرا و خروجی را ثبت کنید."),
      ("پیشرفته", "یک آزمون کنترل‌شده طراحی کنید که یک محدودیت روش را آشکار کند؛ با baseline مقایسه و خطاها را تحلیل کنید.")],[2.5,14.5],9.5)
    add_heading(d,"۱۰. آزمون پایان جلسه و پاسخ تشریحی",1)
    qa=[
      ("چرا فرضیات و زمینه عملیاتی باید ثبت شوند؟","زیرا یک الگوی آماری یکسان ممکن است در دو وضعیت فرآیندی معنای متفاوتی داشته باشد؛ بدون context، هشدار کاذب یا نتیجه گمراه‌کننده محتمل است."),
      ("چگونه از بازتولیدپذیری اطمینان می‌گیرید؟","Seed، نسخه Generator، فایل پیکربندی، نسخه کتابخانه‌ها، checksum ورودی و خروجی و فرمان اجرا باید ثبت شوند."),
      ("چه زمانی نتیجه آزمایش قابل تعمیم نیست؟","وقتی split با ادعای تعمیم سازگار نیست، داده آزمون از همان رخداد/دستگاه Train مشتق شده، یا سناریوها تنوع عملیاتی کافی ندارند."),
      ("کدام شاهد برای تحویل این ماژول ضروری است؟",deliverable+" به‌همراه داده/کد/گزارش یا خروجی قابل بازبینی و بیان محدودیت‌ها.")]
    add_table(d,["پرسش","پاسخ تشریحی"],qa,[5.0,12.0],9.2)
    add_heading(d,"۱۱. راهنمای تدریس و زمان‌بندی",1)
    add_table(d,["بخش جلسه","زمان","روش پیشنهادی"],[
      ("مسئله و انگیزه","۱۰ دقیقه","سناریوی کاربردی و پرسش آغازین"),
      ("مبانی و واژگان","۲۰ دقیقه","توضیح مفهومی و مثال روی تخته"),
      ("آزمایش و کد","۳۰ دقیقه","اجرای مرحله‌ای و مشاهده خروجی"),
      ("تحلیل و رفع اشکال","۱۵ دقیقه","بررسی خطا و محدودیت"),
      ("آزمون و جمع‌بندی","۱۰ دقیقه","پرسش و تحویل artifact")],[3.4,2.2,11.5],9.2)
    remove_trailing_empty_body_paragraphs(d)
    path=out/f"Module_{mid:02d}_FA_v1.6.docx"; d.save(path); return path

def build_attack_handout(a,out):
    d=init_doc(f"راهنمای حمله {a['id']}")
    cover(d,a['fa'],a['en'],"راهنمای مستقل تحلیل سناریو و تشخیص")
    add_heading(d,"۱. تعریف و مکانیسم",1); add_p(d,a['mechanism'])
    add_heading(d,"۲. مدل تهدید و شرایط وقوع",1)
    add_p(d,"قابلیت مهاجم، نقطه دسترسی، شناسه دستگاه و کلید، دسترسی به مسیر ارتباطی و سطح کنترل بر فرایند باید صریح ثبت شوند. یک حمله فقط زمانی قابل تفسیر است که فرضیات آن از خطای طبیعی و تغییر رژیم عملیاتی جدا شده باشد.")
    add_heading(d,"۳. نشانه‌های قابل مشاهده",1); add_bullets(d,a['signals'])
    add_heading(d,"۴. روش‌های تشخیص پیشنهادی",1); add_p(d,a['methods'])
    add_heading(d,"۵. نمودار آموزشی الگوهای داده",1)
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"six_attack_patterns.png","شکل. نمونه‌های مصنوعی خانواده‌های حمله؛ نمودارها برای آموزش‌اند، نه عملکرد مدل.",16.5)
    add_heading(d,"۶. تمرین کارگاهی",1); add_p(d,a['lab'])
    add_heading(d,"۷. محدودیت تفسیر",1); add_callout(d,"هشدار علمی",a['pitfall'],PALE_RED,RED)
    add_heading(d,"۸. راهکارهای کنترل و کاهش ریسک",1); add_p(d,a['mitigation'])
    add_heading(d,"۹. معیار ارزیابی",1)
    add_table(d,["سطح","موارد ثبت"],[("Point-level","Precision، Recall، F1، FPR و ماتریس اغتشاش"),("Event-level","Event Recall، Event Precision، Detection Delay"),("Operational","هشدار کاذب در واحد زمان و شناسایی حسگر"),("Reproducibility","Seed، نسخه داده، شدت، زمان و حسگر متأثر")],[3.3,13.7],9.5)
    add_heading(d,"۱۰. پرسش‌های بررسی",1)
    add_bullets(d,["چه چیزی این سناریو را از خطای طبیعی حسگر متمایز می‌کند؟","کدام فیلد زمانی یا زمینه‌ای برای تشخیص ضروری است؟","چگونه تشخیص را بدون نشت برچسب ارزیابی می‌کنید؟","کدام کنترل پیشگیرانه و کدام کنترل کشف‌محور لازم است؟"])
    path=out/f"Attack_{a['id']}_{re.sub(r'[^A-Za-z0-9]+','_',a['en']).strip('_')}_FA_v1.6.docx"; d.save(path); return path

def build_practical_lab_manual(out):
    d=init_doc("راهنمای آزمایشگاه عملی")
    cover(d,"راهنمای آزمایشگاه و شبیه‌سازی","طراحی، تولید، تشخیص و ارزیابی شش خانواده دستکاری داده حسگر","Practical laboratory manual")
    add_heading(d,"۱. اصول ایمنی و بازتولیدپذیری",1)
    add_bullets(d,["تمام سناریوها روی داده مصنوعی یا مجموعه‌داده دارای مجوز و در محیط آفلاین اجرا می‌شوند.","داده اصلی فقط خواندنی باقی می‌ماند؛ هر حمله روی کپی مستقل اعمال می‌شود.","Seed، پارامتر، نسخه Generator، نوع حسگر، واحد، زمان و شناسه رخداد ثبت می‌شوند.","نتیجه مصنوعی یا شماتیک، نتیجه عملکرد مدل واقعی نیست."])
    add_heading(d,"۲. چرخه استاندارد هر آزمایش",1)
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"reference_pipeline.png","شکل ۱. مسیر داده برای آزمایش قابل ممیزی.")
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"trust_architecture_layers.png","شکل ۲. لایه‌های اعتماد به پیام و اندازه‌گیری.")
    add_table(d,["گام","اقدام","فایل/شاهد"],[("۱","تولید baseline سالم","healthy.csv + config"),("۲","کپی داده و تزریق سناریو","modified.csv + attack metadata"),("۳","اعتبارسنجی و استخراج ویژگی","quality report + features.csv"),("۴","اجرای detector و ثبت تصمیم","predictions.csv + model version"),("۵","تطبیق رخداد و محاسبه معیار","event results + metrics.json"),("۶","ذخیره‌سازی و گزارش","SQLite record + figures + README")],[1.2,7.0,8.8],9.5)
    for a in ATTACKS:
        add_heading(d,"۳. آزمایش "+a['id']+" | "+a['fa'],1)
        add_p(d,a['mechanism'])
        add_heading(d,"نشانه‌ها و روش تشخیص",2); add_bullets(d,a['signals']); add_p(d,a['methods'])
        add_heading(d,"طرح اجرای کارگاه",2); add_p(d,a['lab'])
        add_callout(d,"محدودیت",a['pitfall'],PALE_AMBER,AMBER)
        add_table(d,["فیلد آزمایش","مقدار قابل ثبت"],[("scenario_id","شناسه یکتا و نسخه سناریو"),("sensor_id / device_id","حسگر و دستگاه متأثر"),("start / end","زمان شروع و پایان در UTC"),("severity / parameters","شدت و پارامترهای دقیق تزریق"),("seed / generator_version","برای بازتولید"),("point_label / event_id","دو سطح برچسب مستقل")],[4.4,12.6],9)
    add_heading(d,"۴. طراحی آزمایش‌های مقایسه‌ای",1)
    add_bullets(d,["حداقل یک Baseline آماری قابل توضیح را پیش از مدل پیچیده اجرا کنید.","مقایسه‌ها باید داده، split، ویژگی‌ها، budget و پروتکل یکسان داشته باشند.","برای سنجش تعمیم، Temporal، Device-based یا Event-based Split انتخاب کنید.","آستانه و hyperparameter فقط روی Train/Validation تنظیم می‌شوند.","عدم قطعیت، چند Seed، نرخ هشدار کاذب و Event Detection Delay را گزارش کنید."])
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"evaluation_split_design.png","شکل ۲. الگوهای Split برای ادعاهای متفاوت تعمیم.")
    add_heading(d,"۵. گزارش نتایج و خطا",1)
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"event_level_matching.png","شکل ۳. تطبیق هشدار با رخداد و محاسبه تأخیر تشخیص.")
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"evaluation_metric_map.png","شکل ۴. معیارها در سه سطح نقطه، رخداد و بهره‌برداری.")
    add_table(d,["سطح","معیارها","گزارش لازم"],[("Point-level","Precision، Recall، F1، FPR، PR-AUC","Confusion Matrix و تحلیل FN/FP"),("Event-level","Event Precision/Recall، Detection Delay","قانون matching و تعداد رخدادهای missed"),("Operational","False alarms/time، inference latency","هشدار کاذب در بازه زمانی و هزینه"),("Reproducibility","Seed، نسخه، checksum","فرمان اجرا و artifactهای خام")],[3.0,6.6,7.4],9.1)
    p=out/"IoT_Sensor_Integrity_Practical_Lab_Manual_FA_v1.6.docx"; d.save(p); return p

def build_judging_handbook(out):
    d=init_doc("راهنمای داوری و ارزیابی")
    cover(d,"راهنمای ارزیابی و داوری فنی","ماتریس امتیازدهی رسمی، شواهد مورد انتظار و کنترل ادعاها","Competition evaluation framework")
    add_heading(d,"۱. اصل داوری",1)
    add_p(d,"داوری باید بر مبنای معیار رسمی، شواهد قابل بررسی و تفکیک روشن طرح از پیاده‌سازی انجام شود. عددی که فایل نتیجه، داده، split و فرمان اجرای آن قابل بررسی نیست، نباید به‌عنوان شاهد عملکرد پذیرفته شود.")
    add_heading(d,"۲. امتیاز پایه: ۱۰۰",1)
    base=[("انتخاب حوزه کاربردی و شناسایی و طبقه‌بندی حملات",10),("مطالعه روش‌های موجود و تحلیل آن‌ها",10),("کیفیت طراحی، توجیه فنی، معماری و منطق راهکار پیشنهادی",30),("تحلیل دامنه پوشش، نقاط قوت و ضعف",20),("طراحی محیط آزمایشی، نیازسنجی و چارچوب ارزیابی",20),("کیفیت گزارش فنی و منابع",5),("کیفیت ارائه و تشریح ایده",5)]
    add_table(d,["معیار","امتیاز","سؤال داور","شاهد حداقلی"],[(a,str(b),"آیا انتخاب/ادعا با منطق علمی توجیه شده است؟","مستند، جدول، معماری یا منبع قابل بررسی") for a,b in base]+[("مجموع","۱۰۰","—","—")],[5.3,1.6,5.0,5.3],8.4)
    add_heading(d,"۳. امتیاز تشویقی: ۴۰",1)
    bonus=[("پیاده‌سازی یا شبیه‌سازی عملی",10),("ارائه نتایج کمی و تحلیل عملکرد",10),("شناسایی نوع حمله، حسگر متأثر و زمان وقوع",10),("ایده جدید و نوآوری فنی",10)]
    add_table(d,["معیار","امتیاز","شاهد مورد انتظار"],[(a,str(b),"کد/پیکربندی/نتیجه تکرارپذیر یا مقایسه کنترل‌شده") for a,b in bonus]+[("مجموع","۴۰","—")],[7.2,1.8,8.2],9)
    add_callout(d,"مرز رسمی","امتیاز پایه به طراحی محیط آزمایشی و چارچوب ارزیابی امتیاز می‌دهد؛ اجرای عملی، نتیجه کمی و نوآوری در امتیاز تشویقی قرار دارد.",PALE_AMBER,AMBER)
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"official_scoring_100_40.png","شکل ۶. تفکیک ۱۰۰ امتیاز پایه و ۴۰ امتیاز تشویقی طبق صورت‌بندی مسابقه.")
    add_heading(d,"۴. چک‌لیست فنی",1)
    add_table(d,["حوزه","سؤال بررسی","نشانه هشدار"],[("Threat Model","مهاجم، قابلیت، هدف و اثر چیست؟","حمله بدون فرضیات"),("Dataset","منشأ، مجوز، برچسب و نسخه چیست؟","Dataset نامرتبط یا metadata به جای label"),("Leakage","واحد split و fit چیست؟","پنجره هم‌پوشان یا event مشترک"),("Detector","Baseline و دلیل انتخاب چیست؟","مدل پیچیده بدون مقایسه"),("Evaluation","Point و Event جدا هستند؟","Accuracy تنها"),("Claim","نتیجه واقعی یا مصنوعی است؟","نمودار نمایشی به‌عنوان نتیجه")],[3.0,7.3,6.7],8.9)
    add_heading(d,"۵. شش خانواده حمله: پوشش و شواهد",1)
    add_table(d,["حمله","شاهد داده‌ای اصلی","پرسش داوری"],[(a['fa'],"نوع/حسگر/زمان/شدت/Seed و معیار مستقل",a['pitfall']) for a in ATTACKS],[3.1,6.2,7.7],8.5)
    add_heading(d,"۶. پرسش‌های دفاع",1)
    qs=[("چرا HMAC جعل فیزیکی را به‌تنهایی کشف نمی‌کند؟","چون تمامیت پیام را نسبت به کلید می‌سنجد، نه حقیقت مقدار اندازه‌گیری را."),("چرا split تصادفی ممکن است گمراه‌کننده باشد؟","زیرا نمونه‌های هم‌پوشان یا یک رخداد واحد ممکن است در Train و Test ظاهر شوند."),("چگونه Replay را از retry مشروع جدا می‌کنید؟","با Sequence/Nonce، timestamp، سیاست retry و پنجره پذیرش."),("چه چیزی نوآوری را اثبات می‌کند؟","baseline معتبر، ablation، فرضیه روشن و بهبود تکرارپذیر با هزینه/محدودیت گزارش‌شده.")]
    add_table(d,["پرسش","پاسخ پیشنهادی"],qs,[5.2,11.8],9.1)
    p=out/"IoT_Sensor_Integrity_Judging_Handbook_FA_v1.6.docx"; d.save(p); return p

def build_delivery_templates(out):
    template_dir=out/"templates"; template_dir.mkdir(parents=True,exist_ok=True)
    import csv
    with (template_dir/"official_score_sheet_FA_v1.6.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f); w.writerow(["بخش","معیار","حداکثر امتیاز","امتیاز تیم","شاهد/مسیر فایل","یادداشت داور"])
        for name,points in [("انتخاب حوزه کاربردی و طبقه‌بندی حملات",10),("مطالعه روش‌های موجود و تحلیل آن‌ها",10),("کیفیت طراحی، توجیه فنی، معماری و منطق راهکار",30),("تحلیل دامنه پوشش، نقاط قوت و ضعف",20),("طراحی محیط آزمایش، نیازسنجی و چارچوب ارزیابی",20),("گزارش فنی و منابع",5),("ارائه و تشریح ایده",5)]: w.writerow(["پایه",name,points,"","",""])
        for name,points in [("پیاده‌سازی یا شبیه‌سازی عملی",10),("نتایج کمی و تحلیل عملکرد",10),("تشخیص نوع حمله، حسگر متأثر و زمان وقوع",10),("ایده جدید و نوآوری فنی",10)]: w.writerow(["تشویقی",name,points,"","",""])
    with (template_dir/"attack_coverage_matrix_FA_v1.6.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f); w.writerow(["attack_type","scenario_id","sensor_id","start_utc","end_utc","severity","seed","generator_version","point_labels_verified","event_labels_verified","detector_prediction_file","event_result_file","notes"])
        for a in ATTACKS: w.writerow([a['en'],"","","","","","","","","","","",""])
    (template_dir/"experiment_protocol_template_FA_v1.6.md").write_text("""# قالب پروتکل آزمایش\n\n## فرضیه و سؤال پژوهشی\n\n## دامنه کاربرد و Threat Model\n\n## دیتاست و منشأ\n- منبع/مجوز:\n- نسخه و SHA-256:\n- Generator/Seed:\n- حسگر/واحد/بازه زمانی:\n\n## سناریوها و برچسب‌ها\n- Point-Level:\n- Event-Level:\n- شش خانواده حمله و پارامتر شدت:\n\n## Split و جلوگیری از Leakage\n- Temporal/Device/Event split:\n- گروه‌بندی رخدادها:\n- فیت preprocessing فقط روی Train:\n\n## Baselines و مدل‌ها\n\n## معیارهای Point/Event\n\n## Repeated Seeds و عدم قطعیت\n\n## نتایج و خطاها\n\n## محدودیت‌ها و تهدیدهای اعتبار\n\n## فرمان اجرا، commit و checksum خروجی\n""",encoding="utf-8")
    (template_dir/"final_report_template_FA_v1.6.md").write_text("""# گزارش فنی نهایی تیم\n\n## ۱. چکیده و مسئله\n## ۲. حوزه کاربردی و فرضیات\n## ۳. مرور روش‌های موجود\n## ۴. Threat Model و طبقه‌بندی حملات\n## ۵. معماری و منطق راهکار\n## ۶. قرارداد داده و Dataset Card\n## ۷. پیاده‌سازی/شبیه‌سازی (با تفکیک قابلیت موجود و توسعه‌ای)\n## ۸. طراحی محیط آزمایش و پروتکل\n## ۹. نتایج Point-Level و Event-Level\n## ۱۰. تحلیل خطا، False Positive و Detection Delay\n## ۱۱. نوآوری، مقایسه و ablation\n## ۱۲. محدودیت‌ها و تهدیدهای اعتبار\n## ۱۳. منابع و مجوز داده\n## پیوست: فرمان‌های اجرا، Seed، commit و SHA-256\n""",encoding="utf-8")
    (template_dir/"dataset_card_template_FA_v1.6.md").write_text("""# Dataset Card\n\n- نام و نسخه:\n- منبع/URL/تاریخ دریافت:\n- مجوز و محدودیت استفاده:\n- SHA-256:\n- تعداد رکورد/دستگاه/حسگر:\n- بازه زمانی و sampling rate:\n- نام ستون‌ها، نوع داده و واحدها:\n- Missingness و duplicate policy:\n- Point-Level labels:\n- Event-Level labels:\n- روش annotation یا تزریق مصنوعی:\n- Seed و نسخه Generator:\n- محدودیت‌های تعمیم و موارد استفاده نامناسب:\n""",encoding="utf-8")
    (template_dir/"model_card_template_FA_v1.6.md").write_text("""# Model Card\n\n- نام و نسخه مدل:\n- هدف/واحد پیش‌بینی:\n- داده آموزش و مجوز:\n- Split و جلوگیری از leakage:\n- Feature list و Ground Truth exclusion:\n- Hyperparameters و Seed:\n- معیارهای Point-Level:\n- معیارهای Event-Level:\n- Calibration/Uncertainty:\n- latency، memory و سخت‌افزار:\n- failure cases و limitations:\n- Intended use / Out-of-scope use:\n""",encoding="utf-8")
    projects=[
      (1,"قرارداد داده و اعتبارسنجی","تعریف schema، واحد، timestamp و گزارش کیفیت","پذیرش schema نامعتبر و حفظ داده خام"),
      (2,"امضای پیام و کنترل Replay","HMAC-SHA256، Timestamp، Nonce و Sequence","تغییر بدنه و nonce تکراری به‌درستی رد شوند"),
      (3,"Baseline آماری","Robust Z-score و Rate of Change روی داده سالم/حمله‌ای","گزارش score، threshold، FP و FN"),
      (4,"آشکارسازی Replay","تفکیک event_time و received_at و ردیابی source record","مقایسه retry مشروع و replay با سیاست مشخص"),
      (5,"تشخیص Freeze","rolling variance و run-length با پنجره‌های مختلف","تحلیل تأخیر و هشدار کاذب در وضعیت پایدار"),
      (6,"پایش Drift","EWMA یا CUSUM به‌عنوان توسعه کنترل‌شده","تحلیل نرخ drift و نرخ هشدار کاذب"),
      (7,"ناسازگاری چندحسگری","Sensor dependency graph و residual فرایندی","تعریف فرض رابطه و تأخیر؛ عدم ادعای علیت صرفاً از correlation"),
      (8,"Dataset Card و نسخه‌بندی","ساخت metadata، hash، Seed و label provenance","تولید کارت مشخصات کامل و بازتولید داده"),
      (9,"ارزیابی رخداد","تطبیق alarm interval و attack event","Event Recall، Detection Delay و false alarms/time"),
      (10,"مخزن شواهد SQLite","ذخیره measurement، event، prediction و experiment","Backup/Restore و traceability موفق"),
    ]
    lines=["# ده پروژه کوچک عملی — نسخه ۱٫۶","","هر پروژه باید با داده مجاز/مصنوعی اجرا شود و خروجی قابل بازبینی داشته باشد."]
    for no,name,description,acceptance in projects:
        lines += [f"## پروژه {no:02d}: {name}",f"**هدف:** {description}",f"**معیار پذیرش:** {acceptance}","**تحویل:** کد/پیکربندی، داده و metadata، تست، گزارش خطا و محدودیت.",""]
    lines += [
        "## بسته کدهای قابل اجرا",
        "نمونه کد هر ده پروژه در مخزن و همراه آزمون انتها‌به‌انتها نگهداری می‌شود:",
        "- کدها: `examples/small_projects/projects.py` و `examples/small_projects/run_all.py`",
        "- آزمون‌ها: `tests/test_small_projects.py`",
        "- راهنمای فارسی: `examples/small_projects/README_FA.md`",
        "",
        "### اجرای همه پروژه‌ها",
        "```bash",
        "python -m pip install -e \".[dev]\"",
        "python -m examples.small_projects.run_all --seed 42 --output-dir artifacts/small_projects",
        "```",
        "",
        "### اجرای یک پروژه",
        "```bash",
        "python -m examples.small_projects.run_all --project 04 --seed 42",
        "```",
        "",
        "تمام ورودی‌ها مصنوعی و آموزشی‌اند. کلید HMAC پروژه ۰۲ یک کلید عمومیِ نمونه است و نباید در Production استفاده شود؛ Nonce Store نمونه نیز حافظه‌ای است. سایر پروژه‌ها نیز Baseline آموزشی‌اند و جایگزین آزمون میدانی/HIL نیستند.",
    ]
    (template_dir/"10_small_projects_catalog_FA_v1.6.md").write_text("\n".join(lines),encoding="utf-8")

def build_complete_course_book(out):
    d=init_doc("کتاب جامع آموزشی")
    cover(d,"کتاب جامع آموزشی و کارگاهی","از مبانی IoT تا تشخیص، آزمایش، ارزیابی و دفاع علمی","Complete course book")
    add_heading(d,"راهنمای مطالعه",1)
    add_p(d,"این کتاب بر اساس مسیر آموزشی ۱۹ ماژولی طراحی شده است. هر فصل یک هدف یادگیری، توضیح فنی، مثال، مسیر آزمایش، نمونه کد/قرارداد و تمرین دارد. مثال‌های مصنوعی برای آموزش‌اند و نتیجه عملکرد مدل واقعی نیستند.")
    add_table(d,["بخش مسیر","ماژول‌ها","خروجی اصلی"],[
      ("صورت‌بندی و امنیت","۰۰ تا ۰۳","Problem Charter، Data Contract و Threat Model"),
      ("داده و تشخیص","۰۴ تا ۱۰","Feature Pipeline و Detectorهای پایه و پوشش شش حمله"),
      ("زیرساخت و ارزیابی","۱۱ تا ۱۵","Sensor Dependency، Dataset Card، DB و Evaluation Protocol"),
      ("پروژه و دفاع","۱۶ تا ۱۸","نمونه بازتولیدپذیر، گزارش و نقشه پژوهش")],[4.0,3.8,9.2],9.2)
    for m in MODULES:
        mid,title,obj,topics,lab,deliverable,pitfall=m; detail=MODULE_DETAIL[mid]
        add_heading(d,f"فصل {mid:02d} | {title}",1)
        add_callout(d,"هدف فصل",obj,PALE_CYAN,CYAN)
        add_heading(d,"مبانی و منطق فنی",2); add_p(d,detail['concept'],11.5)
        add_heading(d,"مثال و کاربرد",2); add_p(d,detail['example'],11)
        add_heading(d,"روش اجرا",2); add_p(d,detail['lab'],11)
        add_heading(d,"نمونه کد / قرارداد",2); add_code(d,detail['code'])
        add_heading(d,"تمرین و پاسخ راهبردی",2)
        add_bullets(d,["مقدماتی: یک نمونه یا نمودار از سناریو را تفسیر کنید.","متوسط: روش را روی داده مصنوعی با Seed ثابت اجرا کنید.","پیشرفته: یک محدودیت را با split یا ablation کنترل‌شده بسنجید.","پاسخ راهبردی: "+detail['concept'][:220]+"…"])
        add_callout(d,"تحویل و محدودیت",deliverable+" | "+pitfall,PALE_AMBER,AMBER)
        # Natural pagination avoids sparse pages caused by forced section breaks.
    add_heading(d,"پیوست A. نمودارهای مرجع",1)
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"six_attack_patterns.png","شکل A-1. شش خانواده دستکاری؛ سیگنال‌های مصنوعی آموزشی.")
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"reference_pipeline.png","شکل A-2. مسیر مرجع از داده خام تا تصمیم قابل ممیزی.")
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"evaluation_split_design.png","شکل A-3. الگوهای جداسازی داده برای ادعاهای تعمیم مختلف.")
    path=out/"IoT_Sensor_Integrity_Complete_Course_Book_FA_v1.6.docx"; d.save(path); return path

def build_python_code_guide(out):
    d=init_doc("راهنمای کدنویسی")
    cover(d,"راهنمای پیاده‌سازی Python","نقشه کد، نصب، اجرای CLI، تست و اصول توسعه","Python implementation guide")
    add_heading(d,"۱. ساختار مهندسی",1)
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"model_family_map.png","نمای کلی خانواده روش‌های آماری، ML، DL و تصمیم ترکیبی.")
    add_table(d,["ماژول","مسئولیت","خروجی"],[
      ("simulation/","تولید داده حسگر و دیتاست تکرارپذیر","CSV + JSON metadata"),
      ("attacks/","اعمال شش سناریو روی کپی داده سالم","modified series + labels"),
      ("ingestion/","اعتبارسنجی schema و دریافت","validated measurement"),
      ("features/","ویژگی زمانی و مشتق‌شده","feature frame"),
      ("detection/","آمار مقاوم و ML کلاسیک","score/prediction"),
      ("evaluation/","Point/Event metrics","metrics JSON/report"),
      ("security/","HMAC و جلوگیری از replay","auth result + audit"),
      ("database/","SQLite و PostgreSQL transactional persistence","stored records + atomic batch inserts"),
      ("api/","FastAPI HMAC device ingestion","authenticated telemetry + validation"),
      ("cli/","فرمان‌های کاربری","dataset/generate/evaluate"),("dashboard/","داشبورد آفلاین Streamlit","CSV و اجرای detectorهای پایه")],[3.1,7.2,6.7],9)
    add_heading(d,"۲. نصب محیط توسعه",1)
    add_code(d,"python -m venv .venv\n# Windows PowerShell\n.venv\\Scripts\\Activate.ps1\n# Linux/macOS\nsource .venv/bin/activate\npython -m pip install --upgrade pip\npip install -e \".[dev]\"\npytest -q\nruff check src tests")
    add_heading(d,"۳. نصب اختیاری PostgreSQL",1)
    add_code(d,"pip install -e \".[database]\"")
    add_code(d,"# Set IOT_POSTGRES_URL in the environment; never commit credentials.\nfrom iot_sensor_integrity.database import PostgresStore\n\nstore = PostgresStore()\nstore.initialize()\nprint(store.health_check())\n# store_dataframe writes device/sensor/scenario/event/measurements in one transaction\nstore.close()")
    add_heading(d,"۴. نصب و راه‌اندازی API دستگاه",1)
    add_code(d,"pip install -e \".[api,database,auth-distributed]\"\n# Production requires IOT_DEVICE_KEYS_JSON, IOT_REDIS_URL and IOT_POSTGRES_URL.")
    add_code(d,"uvicorn iot_sensor_integrity.api:create_app --factory --host 127.0.0.1 --port 8000")
    add_callout(d,"ترتیب امنیتی","در POST /api/v1/measurements، بدنه خام قبل از JSON parsing با HMAC تأیید می‌شود؛ Nonce در Redis Claim می‌شود؛ سپس Schema Validate و در Store ذخیره می‌شود. Label و Ground Truth از دستگاه پذیرفته نمی‌شود.",PALE_BLUE,BLUE)
    add_heading(d,"۵. فرمان‌های CLI نمونه",1)
    add_code(d,"iot-integrity dataset --samples-per-sensor 1000 --seed 42 --level 1\niot-integrity generate --samples 1000 --seed 42 --attack none\niot-integrity generate --samples 1000 --seed 42 \\\n  --attack false_data_injection --sensor-id temperature-01 \\\n  --start 300 --duration 60 --intensity 5\niot-integrity evaluate data/generated/sensor_data.csv \\\n  --sensor-id temperature-01 --threshold 3.5")
    add_heading(d,"۶. قراردادهای فنی مهم",1)
    add_bullets(d,["داده خام هرگز درجا overwrite نشود؛ transform روی کپی مستقل اجرا شود.","تمام زمان‌ها UTC و event_time از received_at جدا باشد.","Ground Truth مانند label، attack_type، attack_event_id و original_value وارد Feature Model نشود.","Random seed در هر Generator و Model ثبت شود.","هر Detector باید score و decision را از label حقیقت مبنا جدا نگه دارد.","Queryها پارامتری باشند و Secret در متغیر محیطی/Secret Manager ذخیره شود."])
    add_heading(d,"۷. نمونه امضای HMAC",1)
    add_code(d,"import hmac, hashlib\n\ndef sign(key: bytes, body: bytes) -> str:\n    return hmac.new(key, body, hashlib.sha256).hexdigest()\n\ndef verify(key: bytes, body: bytes, signature: str) -> bool:\n    return hmac.compare_digest(sign(key, body), signature)")
    add_callout(d,"محدودیت امنیتی","HMAC اعتبار کلید و تمامیت بدنه درخواست را کنترل می‌کند، نه حقیقت فیزیکی مقدار را. RedisReplayGuard پایه چند Worker را با Store مشترک پوشش می‌دهد؛ Failover، ACL/TLS، persistence و مدیریت چرخه کلید Production هنوز باید آزموده شوند.",PALE_AMBER,AMBER)
    add_heading(d,"۸. تست و کیفیت کد",1)
    add_bullets(d,["Unit tests برای هر تبدیل حمله، boundary و validation لازم است.","Integration test باید زنجیره generator→attack→features→detector→evaluation→database را پوشش دهد.","برای ورودی خالی، NaN، Timestamp نامعتبر و شناسه ناشناخته آزمون منفی تعریف شود.","Performance test زمان/حافظه و inference latency را با حجم‌های متفاوت بسنجند."])
    add_heading(d,"۹. مرز وضعیت فعلی",1)
    add_table(d,["قابلیت","وضعیت"],[("شبیه‌ساز پنج حسگر و شش حمله آفلاین","موجود"),("EnvironmentalProfile","Offset محیط، بار، نویز، regime shift و faultهای dropout/stuck/bias/drift"),("Baseline آماری: Robust Z، Rate of Change، EWMA، CUSUM، IQR، Stuck-at","موجود در کتابخانه و داشبورد آفلاین"),("Isolation Forest و Random Forest","ماژول اختیاری scikit-learn"),("Attack-type classifier","ماژول اختیاری scikit-learn"),("PyTorch: MLP، CNN1D، LSTM، GRU و Autoencoder","ماژول اختیاری؛ CPU validation؛ Benchmark جامع باز"),("ModelArtifactRegistry","رجیستری محلی single-writer با SHA-256 و metadata immutable؛ بدون اجرای Artifact"),("ModelMonitor","PSI، missingness، anomaly rate، p50/p95 latency و labelled metrics اختیاری"),("داشبورد Streamlit آفلاین","موجود؛ بارگذاری CSV/داده نمونه؛ بدون اتصال زنده"),("SQLite","موجود"),("PostgreSQL","PostgresStore و Integration Test واقعی PostgreSQL 16 موجود؛ Migration/benchmark باز"),("TimescaleDB","Hypertable فعال نشده و benchmark نشده"),("HTTP API دستگاه","FastAPI اختیاری؛ HMAC و Redis/SQLite/PostgreSQL؛ Integration CI"),("MQTT امن / lifecycle حساب و Token انسانی","MQTT/mTLS و چرخه حساب/Token در IdP باز؛ OIDC/JWT Resource Server، Role، models:read و Audit رجیستری پیاده‌سازی و آزموده شده")],[7.8,9.2],8.8)
    add_heading(d,"۱۰. سناریوهای محیطی و خرابی حسگر",1)
    add_p(d,"تغییر محیط، تغییر رژیم فرایند یا خرابی یک حسگر لزوماً حمله نیست. EnvironmentalProfile این شرایط را جداگانه تنظیم می‌کند و Label را Normal نگه می‌دارد؛ حمله باید در گام مستقل و با Ground Truth مستقل اعمال شود.")
    add_code(d,"from iot_sensor_integrity.simulation import EnvironmentalProfile, generate_sensor_data\n\nprofile = EnvironmentalProfile(\n    ambient_temperature_offset_c=5.0,\n    noise_scale=1.5,\n    regime_change_index=500,\n    regime_load_delta=0.1,\n    fault_sensor_type=\"temperature\",\n    fault_mode=\"bias\",  # dropout / stuck / bias / drift\n    fault_start_index=600,\n    fault_duration=50,\n    fault_intensity=3.0,\n)\ndata = generate_sensor_data(samples=1000, seed=42, environment=profile)\nassert data[\"label\"].eq(0).all()")
    add_callout(d,"مرز علمی","این سناریوها مصنوعی و آموزشی‌اند؛ مدل فرایند کالیبره‌شده یا شواهد عملکرد صنعتی نیستند. خرابی و تغییر محیط را با Attack Label یکی نگیرید.",PALE_AMBER,AMBER)
    add_heading(d,"۱۱. ثبت و یکپارچگی Artifact مدل",1)
    add_code(d,"from iot_sensor_integrity.registry import ModelArtifactRegistry\n\nregistry = ModelArtifactRegistry(\"artifacts/model-registry\")\nrecord = registry.register(\n    \"artifacts/trained_model.bin\",\n    model_name=\"sensor-detector\",\n    version=\"1.0.0\",\n    algorithm=\"random-forest\",\n    framework=\"scikit-learn\",\n    metrics={\"f1\": 0.91},\n    parameters={\"n_estimators\": 200},\n)\nassert registry.verify(\"sensor-detector\", \"1.0.0\")\nprint(record[\"sha256\"])")
    add_callout(d,"مرز رجیستری","رجیستری فایل را Deserialize یا Execute نمی‌کند. نسخه و Metadata پس از ثبت immutable هستند؛ رجیستری فعلی محلی و single-writer است و هنوز امضای Artifact، SBOM، Object Storage و promotion/rollback ندارد.",PALE_BLUE,BLUE)
    add_heading(d,"۱۲. پایش Drift و کیفیت عملیاتی مدل",1)
    add_p(d,"پایشگر هر نسخه مدل را با یک پنجره مرجع ثابت مقایسه می‌کند. PSI تغییر توزیع Feature، Missing Rate کیفیت داده، Anomaly Rate نسبت خروجی مثبت و p95 زمان inference را خلاصه می‌کند. هشدار Drift مساوی حمله یا افت کیفیت مدل نیست.")
    add_code(d,"from iot_sensor_integrity.monitoring import ModelMonitor, ModelMonitoringPolicy\nfrom iot_sensor_integrity.registry import ModelArtifactRegistry\n\nregistry = ModelArtifactRegistry(\"artifacts/model-registry\")\nmonitor = ModelMonitor(\n    \"sensor-detector\", \"1.0.0\",\n    policy=ModelMonitoringPolicy(psi_threshold=0.20, max_latency_p95_ms=100.0),\n    registry=registry,\n)\nmonitor.fit_reference(reference_features)  # clean, representative window\nreport = monitor.evaluate(\n    current_features, predictions, inference_latency_ms,\n    # y_true=independent_labels,  # optional; never used as model input\n)\nprint(report.to_dict())")
    add_callout(d,"مرز پایش","Thresholdهای پیش‌فرض آموزشی‌اند و باید روی Validation/SLO واقعی کالیبره شوند. Scheduler، Alert Routing و Prometheus/OpenTelemetry در این نسخه پیاده نشده‌اند؛ ذخیره Window Report در SQLite/PostgreSQL پیاده شده است.",PALE_AMBER,AMBER)
    add_code(d,"from iot_sensor_integrity.database import PostgresStore  # or SQLiteStore\n\nstore = PostgresStore()\nstore.initialize()\nmonitoring_id = store.store_monitoring_report(report)\nhistory_count = store.monitoring_count(\"sensor-detector\", \"1.0.0\")\nprint(monitoring_id, history_count)\nstore.close()")
    add_heading(d,"۱۳. تاریخچه پایش در پایگاه داده",1)
    add_p(d,"هر Window Report در جدول model_monitoring_snapshots با نام/نسخه مدل، زمان UTC، PSI، نرخ داده مفقود، نرخ خروجی مثبت، latency و فهرست هشدارها ثبت می‌شود. در SQLite و PostgreSQL اعتبارسنجی JSON و مقادیر پیش از Insert انجام می‌شود.")
    add_table(d,["آزمون","معیار پذیرش"],[("Schema","جدول monitoring snapshots در هر دو DB"),("Persist","ذخیره یک گزارش و بازیابی شمارش نسخه مدل"),("Validation","رد anomaly_rate خارج [0,1] و عدم Insert"),("JSON","ساختار feature PSI/missing/alerts قابل Parse")],[4.0,13.0],9.0)
    p=out/"IoT_Sensor_Integrity_Python_Code_Guide_FA_v1.6.docx"; d.save(p); return p

def build_dataset_engineering_guide(out):
    d=init_doc("راهنمای مهندسی دیتاست")
    cover(d,"راهنمای مهندسی دیتاست","ساخت، برچسب‌گذاری، کیفیت، منشأ و جلوگیری از نشت داده","Dataset engineering guide")
    add_heading(d,"۱. اصول طراحی دیتاست",1)
    add_p(d,"دیتاست باید هر اندازه‌گیری را همراه هویت حسگر، واحد، زمان رخداد، زمان دریافت، توالی، منشأ و زمینه عملیاتی توصیف کند. برچسب نقطه‌ای از رخداد جداست و metadata تولیدکننده جای Prediction مدل را نمی‌گیرد.")
    add_table(d,["فیلد","معنا","استفاده مدل"],[
      ("sensor_id / device_id","منبع اندازه‌گیری","بله، با کنترل تعمیم"),("value / unit","مقدار و واحد","بله"),("event_time / received_at","زمان فرایند و زمان دریافت","ویژگی مستقل"),("sequence_number / nonce","توالی و تازگی","بله، با policy"),("operating_mode","حالت بهره‌برداری","بله، در صورت در دسترس بودن هنگام inference"),("label / attack_type","حقیقت مبنا","هرگز"),("attack_event_id","شناسه رخداد","فقط Group Split و Evaluation"),("original_value","مقدار مبنا پیش از تزریق","فقط ارزیابی")],[4.5,7.0,5.5],8.9)
    add_heading(d,"۲. مولد داده مصنوعی",1)
    add_code(d,"iot-integrity dataset --samples-per-sensor 1000 --seed 42 --level 1")
    add_table(d,["سطح","ویژگی سناریو","مناسب برای"],[("Level 1","حملات آشکارتر و شدت بالاتر","آموزش مفاهیم و sanity check"),("Level 2","شدت کمتر و نویز طبیعی‌تر","تنظیم baseline و تحلیل خطا"),("Level 3","تغییر ظریف‌تر و دامنه دشوارتر","آزمون حساسیت و generalization؛ نه benchmark میدانی")],[2.5,7.5,7.0],9.2)
    add_heading(d,"۳. شش خانواده حمله",1)
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"six_attack_patterns.png","شکل ۱. الگوهای مصنوعی آموزشی؛ این داده‌ها عملکرد هیچ مدل را نشان نمی‌دهند.")
    add_table(d,["حمله","پارامترهای لازم برای ثبت"],[(a['fa'],"sensor_id، start/end، severity، seed، generator_version، event_id") for a in ATTACKS],[4.3,12.7],9)
    add_heading(d,"۴. کارت مشخصات دیتاست (Dataset Card)",1)
    add_bullets(d,["نام، نسخه، تاریخ ساخت/دریافت و منبع اصلی.","License و محدودیت‌های انتشار و استفاده.","تعداد رکورد، حسگر، بازه زمانی، sampling rate و واحدها.","فهرست ستون‌ها، نوع داده، Missingness و duplicate policy.","تعریف Point-Level و Event-Level labels و روش تولید آن‌ها.","Seed، نسخه Generator، پارامتر سناریو و checksum.","دامنه تعمیم و محدودیت‌هایی که نباید ادعا شوند."])
    add_heading(d,"۵. کنترل کیفیت",1)
    add_table(d,["کنترل","آزمون","خطای ممنوع"],[("Schema","Required columns, type, unit","تبدیل بی‌صدا یا حذف ستون"),("Time","UTC, monotonicity, gaps","ادغام event_time و received_at"),("Labels","point/event consistency","label جعلی یا ناسازگار"),("Leakage","ground-truth column scan","ورود attack_type به X"),("Split","event/device/time grouping","هم‌پوشانی Train/Test"),("Provenance","version/hash/license","انتشار بدون مجوز")],[3,7,7],8.8)
    add_heading(d,"۶. دیتاست‌های عمومی برای بررسی",1)
    add_p(d,"SWaT، WADI، BATADAL، HAI، TON_IoT، Edge-IIoTset و Tennessee Eastman می‌توانند برای تحلیل فرایند، telemetry و رفتار غیرعادی مفید باشند؛ اما تناسب آن‌ها با جعل مستقیم مقادیر حسگر به ساختار برچسب، نوع حمله و License بستگی دارد. دیتاست نفوذ شبکه نباید به‌جای شواهد حمله به مقدار حسگر گزارش شود.")
    add_heading(d,"۷. شواهد رسمی تناسب دیتاست‌ها",1)
    add_table(d,["مجموعه داده","شواهد رسمی منتشرشده","تفسیر و محدودیت برای این پروژه"],[
      ("SWaT / iTrust","SWaT.A1 (Dec 2015): ۱۱ روز کار پیوسته، ۵۱ مقدار حسگر/عملگر و ۴۱ سناریوی حمله در نسخه مشخص‌شده.","داده فرایندی ارزشمند است؛ label کلی abnormal لزوماً label دقیق شش خانواده دستکاری نیست. نسخه و مجوز/terms را جدا ثبت کنید."),
      ("WaDi / iTrust","WaDi.A1: ۱۶ روز عملیات، داده ۱۲۳ حسگر/عملگر و ۱۵ سناریوی حمله در دو روز.","برای روابط چندحسگری و توزیع آب مناسب است؛ تغییرات نسخه‌های داده و بخش‌های ناپایدار باید بررسی شوند."),
      ("HAI / HAIEnd","مجموعه برگرفته از testbed صنعتی با Hardware-in-the-Loop؛ شامل فرآیندهای توربین بخار، بویلر و ذخیره‌سازی آبی.","داده چندمتغیره فرایندی و حملات ICS ارائه می‌کند؛ تعریف label و نسخه HAI باید دقیق ثبت شود."),
      ("Edge-IIoTset","مجموعه جامع IoT/IIoT testbed با داده و حملات مرتبط با پروتکل‌ها و امنیت ارتباطات.","برای network/IoT IDS مناسب‌تر است؛ وجود حسگر در testbed، آن را خودبه‌خود دیتاست FDI/Replay روی historian نمی‌کند."),
      ("ICS-ADD","مقاله ۲۰۲۴، مجموعه‌ای از raw network traffic در محیط ICS به همراه خروجی ابزارهای مانیتورینگ.","برای امنیت شبکه و پایش ترافیک است؛ به‌تنهایی ground truth تغییر مقدار حسگر را فراهم نمی‌کند.")], [3.0,7.0,7.0],8.3)
    add_callout(d,"دسترسی و مجوز","iTrust داده‌ها را با فرآیند درخواست منتشر می‌کند و Terms of Usage دارد؛ دریافت یا انتشار فایل خام باید مطابق نسخه و شرایط رسمی انجام شود. حجم PCAP/ترافیک نیز می‌تواند بسیار بزرگ باشد؛ فقط فایل‌های لازم و مجاز وارد Git شوند.",PALE_AMBER,AMBER)
    add_heading(d,"۸. منابع راستی‌آزمایی‌شده",1)
    add_bullets(d,[
      "iTrust datasets overview: https://www.sutd.edu.sg/itrust/itrust-labs/datasets",
      "SWaT dataset characteristics: https://www.sutd.edu.sg/itrust/itrust-labs/datasets/dataset-characteristics/swat/",
      "WaDi dataset characteristics: https://www.sutd.edu.sg/itrust/itrust-labs/datasets/dataset-characteristics/wadi/",
      "HAI dataset repository: https://github.com/icsdataset/hai",
      "Ferrag et al., Edge-IIoTset, IEEE Access, 2022, DOI: 10.1109/ACCESS.2022.3165809.",
      "ICS-ADD, IEEE Access, 2024, DOI: 10.1109/ACCESS.2024.3395991.",
      "Xing & Shen, Security Control of Cyber–Physical Systems under Cyber Attacks: A Survey, Sensors, 2024, DOI: 10.3390/s24123815."
    ])
    p=out/"IoT_Sensor_Integrity_Dataset_Engineering_Guide_FA_v1.6.docx"; d.save(p); return p

def build_dataset_research_guide(out):
    d=init_doc("راهنمای پژوهش و انتخاب داده")
    cover(d,"راهنمای پژوهش و انتخاب دیتاست","شواهد، تناسب، محدودیت‌ها و انتخاب منصفانه داده‌های IoT/ICS","Research and dataset selection guide")
    add_heading(d,"۱. سؤال اصلی انتخاب داده",1)
    add_p(d,"پیش از دانلود، روشن کنید هدف تشخیص کدام پدیده است: جعل مقدار حسگر، حمله به فرایند فیزیکی، نفوذ شبکه، تغییر firmware یا ناهنجاری عملیاتی. این پدیده‌ها ممکن است هم‌زمان رخ دهند، اما label، واحد تحلیل و ویژگی‌های مشاهده‌شده آن‌ها یکسان نیست.")
    add_table(d,["دسته داده","نمونه شواهد","کاربرد مناسب"],[
      ("Process historian","مقادیر حسگر/عملگر، timestamp و label فرایندی","FDI، drift و ناسازگاری در صورت وجود label و سناریوی متناظر"),
      ("Network traffic","PCAP، flow، protocol و alert","DoS، MITM، scanning و IDS شبکه"),
      ("System telemetry","log، CPU، memory و host events","پایش endpoint و رفتار سامانه"),
      ("Synthetic sensor series","مقدار سالم، تزریق حمله و ground truth معلوم","توسعه detector و آزمون نرم‌افزار؛ نه اثبات تعمیم صنعتی")],[3.3,7.0,6.7],9)
    add_heading(d,"۲. مقایسه مجموعه‌داده‌ها",1)
    add_table(d,["Dataset","ماهیت و شواهد","ریسک استفاده نادرست"],[
      ("SWaT","testbed تصفیه آب؛ نسخه A1 گزارش‌شده: ۱۱ روز، ۵۱ حسگر/عملگر، ۴۱ حمله.","تغییر process variable و حمله به کنترل را بدون نگاشت label به attack family، FDI مستقل ننامید."),
      ("WaDi","testbed توزیع آب؛ A1 گزارش‌شده: ۱۶ روز، ۱۲۳ حسگر/عملگر، ۱۵ حمله.","وابستگی مکانی/فرایندی و اصلاح نسخه‌ها مهم است؛ label نسخه‌ها را با هم ادغام نکنید."),
      ("HAI","testbed مبتنی بر HIL با فرایندهای صنعتی ترکیبی و حملات ICS.","سناریوها محدود به testbed و نسخه مشخص هستند؛ تعمیم به صنعت واقعی نیازمند شواهد دیگر است."),
      ("Edge-IIoTset","testbed IoT/IIoT با داده و سناریوهای حملات امنیت ارتباطات.","برای مدل‌سازی FDI روی historian فقط در صورت وجود متغیر/label مرتبط استفاده شود."),
      ("ICS-ADD","PCAP خام ترافیک ICS و خروجی ابزار امنیتی.","داده شبکه است و نباید به‌عنوان دیتاست مقدار حسگر معرفی شود."),
      ("TON_IoT / BATADAL / TEP","telemetry یا داده فرایندی/امنیتی با تعریف و برچسب وابسته به نسخه.","Data card و label mapping قبل از استفاده الزامی است.")],[2.5,7.6,6.9],8.5)
    add_heading(d,"۳. وضعیت دسترسی و نسخه‌ها",1)
    add_bullets(d,[
      "iTrust داده‌های SWaT و WaDi را از مسیر درخواست و Terms of Usage ارائه می‌کند؛ نسخه‌های موجود باید در لحظه دریافت بررسی شوند.",
      "صفحه رسمی خلاصه مجموعه‌ها، نسخه‌های جدیدتر SWaT را تا A11 (Feb 2026) و یک مجموعه IoT را در A12 (Mar 2026) فهرست می‌کند؛ ویژگی‌های هر نسخه باید از صفحه اختصاصی آن خوانده شود.",
      "در مخزن عمومی فقط metadata، کد و فایل‌های مجاز قرار دهید؛ dataset خام و PCAP حجیم را بدون مجوز منتشر نکنید.",
      "برای هر نسخه، URL، تاریخ دریافت، SHA-256، License و شرایط استفاده را در Dataset Card ثبت کنید."
    ])
    add_heading(d,"۴. طرح benchmark معتبر",1)
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"synthetic_v04_baseline_results.png","نتیجه baseline مصنوعی v0.4؛ اعداد فقط برای همان Generator و split هستند.")
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"evaluation_split_design.png","شکل ۱. انتخاب split باید با ادعای تعمیم سازگار باشد.")
    add_bullets(d,["Baseline را روی همان unit of analysis و split مدل پیشنهادی بسنجید.","اگر هدف دستگاه جدید است، Device Holdout؛ اگر هدف آینده است، Temporal Holdout؛ و برای رخداد جدید، Event Holdout به‌کار ببرید.","Threshold و preprocessing فقط روی Train/Validation تنظیم شوند.","نتایج هر dataset/version جداگانه گزارش شوند؛ ادغام بی‌توجیه می‌تواند تفاوت sampling و label را پنهان کند.","معیارهای network IDS را به‌عنوان معیار sensor-value integrity گزارش نکنید."])
    add_heading(d,"۵. منابع و DOI",1)
    add_bullets(d,[
      "iTrust, Datasets overview: https://www.sutd.edu.sg/itrust/itrust-labs/datasets",
      "iTrust, SWaT characteristics: https://www.sutd.edu.sg/itrust/itrust-labs/datasets/dataset-characteristics/swat/",
      "iTrust, WaDi characteristics: https://www.sutd.edu.sg/itrust/itrust-labs/datasets/dataset-characteristics/wadi/",
      "HAI dataset: https://github.com/icsdataset/hai",
      "Ferrag et al., Edge-IIoTset, IEEE Access, 2022, DOI: 10.1109/ACCESS.2022.3165809.",
      "ICS-ADD, IEEE Access, 2024, DOI: 10.1109/ACCESS.2024.3395991.",
      "Xing and Shen, Sensors, 2024, DOI: 10.3390/s24123815."
    ])
    p=out/"IoT_Sensor_Integrity_Research_and_Dataset_Selection_Guide_FA_v1.6.docx"; d.save(p); return p

def build_experimental_evaluation_guide(out):
    d=init_doc("راهنمای ارزیابی تجربی")
    cover(d,"راهنمای طراحی آزمایش و ارزیابی","پروتکل علمی، معیارهای Point/Event، تحلیل خطا و بازتولیدپذیری","Experimental evaluation guide")
    add_heading(d,"۱. طرح آزمایش پیش از اجرا",1)
    add_bullets(d,["Hypothesis، هدف و واحد تحلیل را پیش از مشاهده نتایج ثبت کنید.","Baseline آماری و مدل پیشنهادی را روی داده و split یکسان مقایسه کنید.","Train/Validation/Test را با ادعای تعمیم سازگار انتخاب کنید.","Preprocessing، feature selection و threshold فقط روی Train/Validation برازش شوند.","چند Seed، بازه عدم‌قطعیت و failure cases را گزارش کنید."])
    add_heading(d,"۲. انتخاب Split",1)
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"evaluation_split_design.png","شکل ۱. Temporal/Device/Event holdout؛ نسبت‌ها شماتیک‌اند.")
    add_table(d,["نوع Split","ادعای مورد آزمون","خطای ممنوع"],[("Temporal","عملکرد روی آینده","استفاده از اطلاعات آینده در feature/threshold"),("Device holdout","تعمیم به حسگر/دستگاه جدید","حضور همان device در Train و Test"),("Event holdout","کشف رخداد جدید","تقسیم پنجره‌های یک event بین دو بخش"),("Cross-domain","تعمیم بین محیط/فرایندها","تطبیق ندادن schema و sampling")],[3.1,6.1,7.8],8.9)
    add_heading(d,"۳. معیارهای Point-Level",1)
    add_table(d,["معیار","تعریف","تفسیر"],[("Precision","TP / (TP + FP)","از هشدارها چه سهمی درست است؟"),("Recall","TP / (TP + FN)","چه سهمی از نمونه‌های حمله کشف شد؟"),("F1","2PR / (P + R)","توازن Precision و Recall"),("FPR","FP / (FP + TN)","چه سهمی از داده سالم اشتباه هشدار خورد؟"),("PR-AUC","مساحت منحنی Precision–Recall","مفید در عدم توازن کلاس‌ها؛ threshold-free summary")],[2.5,4.7,9.8],9)
    add_heading(d,"۴. معیارهای Event-Level",1)
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"event_level_matching.png","شکل ۲. تطبیق بازه هشدار با رخداد و Detection Delay.")
    add_bullets(d,["Event Recall: سهم رخدادهای واقعی که طبق rule از پیش تعریف‌شده کشف شده‌اند.","Event Precision: سهم رخدادهای هشدار که با رخداد ground truth تطبیق دارند.","Detection Delay: زمان اولین هشدار معتبر نسبت به شروع رخداد.","False Alarms per Time: تعداد هشدارهای نامعتبر در ساعت/روز.","Sensor Localization: توان تعیین حسگر یا گروه حسگر متأثر."])
    add_heading(d,"۵. Baseline، Ablation و Robustness",1)
    add_bullets(d,["Baseline ساده و تفسیرپذیر را اول گزارش کنید.","برای هر ویژگی یا بلوک مدل، ablation کنترل‌شده اجرا کنید.","نویز، missingness، sampling jitter، drift طبیعی و تغییر رژیم را آزمایش کنید.","برای cross-domain، dataset/device/time holdout مستقل داشته باشید.","نتایج چند Seed را با mean و dispersion/CI گزارش کنید؛ یک اجرای خوش‌شانس کافی نیست."])
    add_heading(d,"۶. قالب گزارش",1)
    add_table(d,["بخش","اطلاعات الزامی"],[("Dataset","نام، نسخه، License، hash، sample/event count"),("Model","نسخه، hyperparameters، feature list و seed"),("Split","واحد، مرزها، گروه‌ها و leakage checks"),("Metrics","تعریف و implementation دقیق معیار"),("Runtime","hardware، training time، inference latency و memory"),("Errors","FP/FN، missed events و delay"),("Reproduction","command، config، commit، dependencies و output hash")],[3.2,13.8],9)
    p=out/"IoT_Sensor_Integrity_Experimental_Evaluation_Guide_FA_v1.6.docx"; d.save(p); return p

def build_final_report_guide(out):
    d=init_doc("راهنمای گزارش نهایی مسابقه")
    cover(d,"راهنمای نگارش گزارش فنی نهایی","ساختار علمی، شواهد، جداول و پیوند ادعاها به نتایج","Competition final report guide")
    add_heading(d,"۱. ساختار پیشنهادی گزارش",1)
    add_table(d,["بخش","محتوای ضروری","شاهد قابل ارائه"],[("چکیده","مسئله، راهکار، روش ارزیابی، یافته‌های اصلی و محدودیت","یک پاراگراف دقیق"),("مسئله و دامنه","حوزه، ذی‌نفع، تهدید و فرضیات","Problem Charter"),("کارهای مرتبط","روش‌های آماری/ML/DL و شکاف پژوهشی","جدول مقایسه و ارجاع معتبر"),("مدل تهدید","مهاجم، قابلیت، هدف و اثر","Threat Model"),("معماری","بلوک‌ها، جریان و مسئولیت","نمودار معماری"),("داده","منشأ، مجوز، schema، labels و split","Dataset Card"),("روش","ویژگی، detector، threshold و تصمیم","کد/پیکربندی"),("آزمایش","baseline، split، seeds و معیارها","Experiment Protocol"),("نتایج","Point/Event، تحلیل خطا و runtime","جداول/نمودارها/JSON"),("محدودیت","تهدید اعتبار و out-of-scope","Limitations"),("منابع و پیوست","DOI، command، config، commit و checksum","BibTeX و artifacts")],[2.6,8.0,6.4],8.6)
    add_heading(d,"۲. نگاشت گزارش به امتیاز رسمی",1)
    add_table(d,["معیار رسمی","حداکثر","بخش اصلی گزارش"],[("حوزه و طبقه‌بندی حملات","۱۰","مسئله، threat model و attack coverage"),("مطالعه روش‌های موجود","۱۰","Related Work"),("کیفیت طراحی/معماری/منطق","۳۰","Method and Architecture"),("دامنه، قوت و ضعف","۲۰","Scope, Discussion and Limitations"),("محیط آزمایش/نیازسنجی/ارزیابی","۲۰","Testbed and Evaluation Protocol"),("گزارش فنی و منابع","۵","کل متن، reproducibility و References"),("ارائه و تشریح ایده","۵","Competition Presentation"),("امتیاز تشویقی","۴۰","Implementation، quantitative results، attack localization، novelty")],[6.1,1.8,9.1],8.8)
    add_heading(d,"۳. Claim–Evidence Matrix",1)
    add_table(d,["ادعا","چه شاهدی لازم است؟","چه چیزی کافی نیست؟"],[("مدل حمله را کشف می‌کند","Ground truth، prediction، split و confusion matrix","برچسب metadata یا نمودار مصنوعی"),("نوع حمله را مشخص می‌کند","Per-class metrics و event-level class label","یک دمو منتخب"),("حسگر متأثر را پیدا می‌کند","sensor localization metrics و شناسه واقعی","نام sensor از metadata"),("زمان وقوع را تخمین می‌زند","start/end event و delay/tolerance","timestamp کلی فایل"),("به روش baseline بهتر است","same split، same data، repeated seeds و ablation","مقایسه از مقالات با دیتاست دیگر")],[4.3,7.0,5.7],8.6)
    add_heading(d,"۴. فهرست خطاهای رایج در گزارش",1)
    add_bullets(d,["Accuracy را به‌تنهایی معیار کافی معرفی نکنید.","داده مصنوعی را صنعتی/واقعی ننامید.","HMAC را اثبات سلامت فیزیکی حسگر معرفی نکنید.","Dataset شبکه را دیتاست جعل مقدار historian معرفی نکنید.","بدون مجوز و citation از فایل داده منتشرشده استفاده نکنید.","هیچ نتیجه‌ای بدون Seed، config، split و output artifact گزارش نشود."])
    p=out/"IoT_Sensor_Integrity_Competition_Final_Report_Guide_FA_v1.6.docx"; d.save(p); return p

def build_competition_presentation_guide(out):
    d=init_doc("راهنمای ارائه مسابقه")
    cover(d,"راهنمای طراحی ارائه مسابقه","روایت مسئله تا راهکار، شواهد آزمایش و دفاع از نوآوری","Competition presentation guide")
    add_heading(d,"۱. روایت ۱۰ تا ۱۲ دقیقه‌ای",1)
    add_table(d,["بازه","بخش","پیام اصلی"],[("۰:۰۰–۰:۴۵","عنوان و مسئله","چه چیزی را چرا باید تشخیص دهیم؟"),("۰:۴۵–۱:۴۵","حوزه و Threat Model","مهاجم چه توانایی دارد و داده چه اهمیتی دارد؟"),("۱:۴۵–۲:۴۵","شش خانواده حمله","چه الگوهایی در داده ظاهر می‌شوند؟"),("۲:۴۵–۴:۰۰","شکاف روش‌های موجود","چرا baselineها کافی نیستند؟"),("۴:۰۰–۵:۳۰","معماری و راهکار","جریان داده تا تصمیم چگونه است؟"),("۵:۳۰–۷:۰۰","داده و آزمایش","داده، split و معیارها چگونه انتخاب شده‌اند؟"),("۷:۰۰–۸:۳۰","نتایج","کدام شواهد قابل بازبینی وجود دارد؟"),("۸:۳۰–۹:۳۰","تحلیل خطا و محدودیت","چه چیزی کار نکرد و چرا؟"),("۹:۳۰–۱۰:۳۰","نوآوری و امتیاز تشویقی","ارزش افزوده واقعی چیست؟"),("۱۰:۳۰–۱۲:۰۰","جمع‌بندی و پرسش","پیام نهایی و آماده‌سازی دفاع")],[2.5,4.8,10.0],8.8)
    add_heading(d,"۲. اصول طراحی بصری",1)
    add_bullets(d,["هر اسلاید فقط یک پیام اصلی داشته باشد.","عنوان‌ها نتیجه‌محور باشند، نه صرفاً نام فصل.","از نمودار برای نشان‌دادن الگو و از جدول برای مقایسه استفاده کنید.","فونت فارسی خوانا، اندازه بزرگ و کنتراست کافی رعایت شود.","کد کامل را روی اسلاید نریزید؛ فقط بخش کلیدی و لینک به مخزن ارائه شود.","نمودارهای synthetic را با عبارت آموزشی مشخص کنید.","وضعیت implemented، optional و planned را در رنگ/legend جدا کنید."])
    add_heading(d,"۳. استوری‌بورد پیشنهادی",1)
    add_table(d,["شماره","عنوان اسلاید","محتوا/شکل"],[("۱","عنوان مسئله","تصویرسازی برداری از حسگرهای صنعتی؛ بدون پرتره شخصی"),("۲","ماهیت داده حسگر","زنجیره اندازه‌گیری"),("۳","مدل تهدید","Actor–Capability–Impact"),("۴","شش خانواده حمله","نمودارهای نمونه زمانی"),("۵","معماری راهکار","Data→Validation→Detection→Event"),("۶","Feature و Detector","نمونه feature و baseline"),("۷","Sensor Fusion","dependency / residual"),("۸","داده و Split","Dataset Card و holdout"),("۹","نتایج و معیارها","Point/Event metrics"),("۱۰","تحلیل خطا","FP/FN و detection delay"),("۱۱","نوآوری و محدودیت","ablation و gap"),("۱۲","جمع‌بندی","contribution و سوال")],[1.5,5.0,10.8],8.8)
    add_heading(d,"۴. آماده‌سازی دفاع",1)
    add_bullets(d,["پاسخ به تفاوت HMAC و physical integrity را آماده کنید.","تفاوت Replay با retry شبکه را توضیح دهید.","دلیل انتخاب split و جلوگیری از leakage را با یک نمودار نشان دهید.","محدودیت دیتاست، مدل و ذخیره‌سازی را پنهان نکنید.","برای هر عدد نتیجه، فایل artifact و روش محاسبه را باز کنید."])
    p=out/"IoT_Sensor_Integrity_Competition_Presentation_Guide_FA_v1.6.docx"; d.save(p); return p

def build_database_guide(out):
    d=init_doc("راهنمای مدیریت پایگاه داده")
    cover(d,"راهنمای مدیریت پایگاه داده","SQLite و PostgreSQL اختیاری، تراکنش، Schema و مسیر توسعه TimescaleDB","Database administration guide")
    add_heading(d,"۱. مدل داده",1)
    add_figure(d,Path(__file__).resolve().parent/"visuals"/"iot_data_model_er.png","مدل مفهومی موجودیت‌ها؛ شکل به معنای پیاده‌سازی همه جدول‌ها نیست.")
    add_table(d,["جدول/موجودیت","مسئولیت"],[("devices / sensors","هویت دستگاه و نوع/واحد حسگر"),("sensor_measurements","رکورد خام اندازه‌گیری"),("scenarios / datasets","تنظیمات Seed، نسخه و منشأ"),("attack_events / attack_event_sensors","رخداد و حسگرهای متأثر"),("detection_results / alerts","Prediction نقطه‌ای و رخداد تجمیع‌شده"),("model_versions / experiments","نسخه مدل و پیکربندی آزمایش"),("system_logs / sensor_health","ردیابی سامانه و سلامت حسگر"),("model_monitoring_snapshots","تاریخچه PSI، Missing Rate، Anomaly Rate و latency نسخه مدل")],[5.3,11.7],9.4)
    add_heading(d,"۲. راه‌اندازی SQLite",1)
    add_code(d,"python -c \"from iot_sensor_integrity.database import SQLiteStore; s=SQLiteStore(); s.initialize(); print(s.health_check())\"")
    add_heading(d,"۳. ذخیره داده و کنترل تراکنش",1)
    add_code(d,"from iot_sensor_integrity.database import SQLiteStore\nfrom iot_sensor_integrity.simulation import build_synthetic_dataset\n\ndata, metadata = build_synthetic_dataset(seed=42, level=1)\nstore = SQLiteStore('data/iot_integrity.sqlite3')\nstore.initialize()\nrows = store.store_dataframe(data, random_seed=42)\nprint(rows)")
    add_heading(d,"۴. راه‌اندازی PostgreSQL",1)
    add_code(d,"pip install -e \".[database]\"\n# Set IOT_POSTGRES_URL in the environment; never commit credentials.")
    add_code(d,"from iot_sensor_integrity.database import PostgresStore\nfrom iot_sensor_integrity.simulation import build_synthetic_dataset\n\ndata, metadata = build_synthetic_dataset(seed=42, level=1)\nstore = PostgresStore()\nstore.initialize()\nrows = store.store_dataframe(data, generator_version='0.1.0', random_seed=42)\nprint(rows, store.measurement_count())\nstore.close()")
    add_callout(d,"مرز دامنه","PostgreSQL 16 در CI برای schema، درج تراکنشی، حفظ شواهد Replay و rollback تست می‌شود. Alembic Migration، backup/restore عملیاتی، role security و TimescaleDB/Hypertable هنوز تکمیل نشده‌اند.",PALE_AMBER,AMBER)
    add_heading(d,"۵. تاریخچه پایش مدل",1)
    add_code(d,"from iot_sensor_integrity.database import PostgresStore  # یا SQLiteStore\n\nstore = PostgresStore()\nstore.initialize()\nmonitoring_id = store.store_monitoring_report(report)\nhistory_count = store.monitoring_count(\"sensor-detector\", \"1.0.0\")\nprint(monitoring_id, history_count)\nstore.close()")
    add_p(d,"گزارش هر پنجره پایش در model_monitoring_snapshots ذخیره می‌شود: نام/نسخه مدل، زمان UTC، sample count، anomaly rate، p50/p95 latency، نرخ Missing، PSI هر Feature، alerts و معیارهای برچسب‌دار اختیاری.")
    add_callout(d,"مرز عملیات","ثبت و شمارش تاریخچه در SQLite و PostgreSQL پیاده شده است؛ Scheduler، retention policy، تجمیع بازه‌ای، Alert Routing و اتصال Prometheus/OpenTelemetry هنوز باز هستند.",PALE_AMBER,AMBER)
    add_heading(d,"۶. Migration نسخه‌بندی‌شده با Alembic",1)
    add_code(d,"pip install -e \".[database]\"\nalembic upgrade head\nalembic current")
    add_callout(d,"Baseline غیرمخرب","Revision اولیه با CREATE TABLE/INDEX IF NOT EXISTS روی SQLite/PostgreSQL اجرا می‌شود و داده‌های فعلی را حذف نمی‌کند. Downgrade این Baseline عمداً ممنوع است؛ Revisionهای بعدی باید افزایشی و همراه rollback کنترل‌شده باشند.",PALE_BLUE,BLUE)
    add_heading(d,"۷. Backup و Restore",1)
    add_bullets(d,["قبل از Backup، فرایندهای write را کنترل و Snapshot سازگار تهیه کنید.","Backup باید به مسیر جداگانه، با timestamp و checksum ذخیره شود.","Restore را روی دیتابیس آزمایشی انجام دهید و health check و row count را مقایسه کنید.","فایل‌های دیتابیس واقعی و backup حساس نباید وارد Git عمومی شوند."])
    add_heading(d,"۸. طراحی Query و Index",1)
    add_bullets(d,["Index ترکیبی روی sensor_id و event_time برای پرس‌وجوهای زمانی بررسی شود.","از SELECT * روی جدول‌های پرحجم خودداری کنید.","Query پارامتری استفاده کنید؛ SQL string formatting برای مقدار کاربر ممنوع است.","Timestamp به UTC و format ثابت ذخیره شود."])
    add_heading(d,"۹. وضعیت PostgreSQL/TimescaleDB",1)
    add_callout(d,"وضعیت فعلی","PostgresStore، Schema مستقل PostgreSQL و Baseline نسخه‌بندی‌شده Alembic وجود دارند؛ CI روی PostgreSQL 16، Migration دوباره‌پذیر و Store را تست می‌کند. Revisionهای incremental، backup/restore Production، role security، performance benchmark و TimescaleDB/Hypertable باقی‌اند.",PALE_BLUE,BLUE)
    add_heading(d,"۱۰. پذیرش و آزمون",1)
    add_table(d,["آزمون","معیار پذیرش"],[("Initialize","ساخت idempotent جداول و Indexهای SQLite/PG"),("PostgreSQL Integration","ثبت دسته‌ای روی PostgreSQL 16؛ Integration CI"),("Alembic baseline","دو بار Upgrade روی SQLite و PostgreSQL 16 بدون حذف داده موجود"),("Transaction rollback","رد measurement نامعتبر و rollback دستگاه/حسگر/سناریو"),("Replay evidence","حفظ Source ID و Sequence تکراری"),("Monitoring history","ثبت و شمارش Snapshot در SQLite/PostgreSQL؛ اعتبارسنجی JSON/metrics"),("CRUD/Backup","CRUD کامل، backup/restore و checksum هنوز باز"),("Load test","latency/throughput benchmark هنوز باز")],[4.2,12.8],9.2)
    p=out/"IoT_Sensor_Integrity_Database_Administration_Guide_FA_v1.6.docx"; d.save(p); return p

def build_troubleshooting_guide(out):
    d=init_doc("راهنمای رفع اشکال")
    cover(d,"راهنمای عیب‌یابی و رفع خطا","نصب، داده، زمان، مدل، پایگاه داده و تولید مستندات","Troubleshooting handbook")
    issues=[
      ("نصب کتابخانه شکست می‌خورد","نسخه Python یا wheel ناسازگار؛ محیط مجازی فعال نیست","python --version و pip check را اجرا کنید","venv تازه بسازید و نسخه‌های پین‌شده را نصب کنید","requirements را قفل و مرحله نصب CI را اجرا کنید"),
      ("ناسازگاری Python","Interpreter با pyproject سازگار نیست","sys.executable و python --version را ثبت کنید","Python پشتیبانی‌شده نصب و venv را بازسازی کنید","نسخه Python را در CI و Quickstart ثابت کنید"),
      ("SQLite database is locked","چند writer همزمان یا اتصال بسته‌نشده","زمان lock و تعداد connection را ثبت کنید","transaction را کوتاه و connection را context-managed کنید","WAL و backoff فقط با آزمون و سیاست مشخص"),
      ("Encoding یا CSV خراب","BOM/UTF-8 یا separator ناسازگار","head فایل و encoding را بررسی کنید","encoding='utf-8-sig' یا قرارداد delimiter را اعمال کنید","encoding و schema را در Dataset Card ثبت کنید"),
      ("Timestamp جابه‌جا شده","timezone naive/aware یا local time","UTC offset و event_time/received_at را بررسی کنید","همه زمان‌ها را با timezone صریح normalize کنید","UTC و test تغییر ساعت فصلی"),
      ("Missing data","sensor dropout یا parser issue","missingness را بر حسب sensor/time گزارش کنید","حفظ missing flag؛ impute فقط با Train fit","داده خام را حذف نکنید و علت missing را ثبت کنید"),
      ("برچسب حمله ناسازگار","event interval با point labels هماهنگ نیست","event_id، start/end و sample interval را بازبینی کنید","label generation را از model prediction جدا کنید","unit test برای شش attack و boundary"),
      ("عدم توازن کلاس‌ها","حملات کم‌تعداد یا duration متفاوت","class distribution و event count را جدا گزارش کنید","class_weight یا resampling فقط روی Train","split قبل از resampling و گزارش per-class"),
      ("Overfitting","مدل پیچیده یا split آسان","train/validation/test و learning curve را بررسی کنید","regularization، مدل ساده‌تر و split رخدادی","ثبت seed و holdout سخت‌تر"),
      ("Data Leakage","وجود label یا پنجره یک رخداد در Train/Test","feature list و group overlap را ممیزی کنید","حذف ستون حقیقت مبنا و Group/Temporal Split","unit test برای منع ground-truth columns"),
      ("اجرای مدل کند است","ویژگی‌های زیاد، batch کوچک یا pandas loop","profile زمان/حافظه و inference latency","vectorize، batch و کاهش ویژگی با ablation","benchmark با اندازه ثابت و profile ذخیره‌شده"),
      ("بارگذاری مدل شکست می‌خورد","نسخه کتابخانه یا schema ویژگی تفاوت دارد","مدل، feature names و package version را بررسی کنید","محیط سازگار و schema versioned را بازسازی کنید","model card و serialization test"),
      ("PDF فارسی به‌هم‌ریخته","فونت، shaping یا RTL ناقص","PDF را رندر و استخراج متن را مقایسه کنید","فونت‌های سازگار، paragraph bidi و LibreOffice profile","visual regression و inspect همه صفحات"),
      ("فایل یا مسیر پیدا نمی‌شود","مسیر نسبی وابسته به working directory است","cwd و absolute path را ثبت کنید","pathlib و root project مشخص به‌کار ببرید","test از working directory تازه"),
    ]
    add_heading(d,"۱. روال عمومی عیب‌یابی",1)
    add_bullets(d,["خطا را با نسخه Python، dependencyها، command، Seed و traceback ثبت کنید.","حداقل نمونه بازتولیدپذیر بسازید؛ داده واقعی حساس را در Issue قرار ندهید.","مشکل را به ورودی، پردازش، مدل، ذخیره‌سازی یا ارائه محدود کنید.","پس از اصلاح، regression test و مستندات مسیر رفع را اضافه کنید."])
    for i,(title,sign,cause,fix,prevent) in enumerate(issues,1):
        add_heading(d,f"{i:02d}. {title}",2)
        add_table(d,["نشانه","علت محتمل","تشخیص","رفع","پیشگیری"],[(sign,cause,cause,fix,prevent)],[3.2,3.4,3.2,3.6,3.6],8.1)
    p=out/"IoT_Sensor_Integrity_Troubleshooting_Handbook_FA_v1.6.docx"; d.save(p); return p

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

def create_preview_sheets(out):
    """Render every PDF page into QA contact sheets before packaging."""
    import io
    import fitz
    from PIL import Image, ImageDraw, ImageFont
    preview = out / "qa_previews"
    preview.mkdir(parents=True, exist_ok=True)
    label_font = ImageFont.load_default()
    all_items = []
    resample = getattr(Image, "Resampling", Image).LANCZOS

    def render_pdf(path, size=(128,172)):
        doc = fitz.open(str(path))
        items = []
        for number,page in enumerate(doc,1):
            pix = page.get_pixmap(matrix=fitz.Matrix(.38,.38), alpha=False)
            image = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
            image.thumbnail(size,resample)
            items.append((image,f"{path.stem[:18]} | {number:02d}"))
        return items

    def contact(items,path,cols=6,rows=6,cell=(156,202)):
        if not items: return 0
        capacity=cols*rows
        chunks=[items[i:i+capacity] for i in range(0,len(items),capacity)]
        for number,chunk in enumerate(chunks,1):
            sheet=Image.new("RGB",(cols*cell[0],rows*cell[1]),"#EAF0F6")
            draw=ImageDraw.Draw(sheet)
            for i,(thumb,label) in enumerate(chunk):
                row,col=divmod(i,cols); x=col*cell[0]; y=row*cell[1]
                tile=Image.new("RGB",(cell[0]-12,cell[1]-12),"white")
                tile.paste(thumb,((tile.width-thumb.width)//2,4))
                sheet.paste(tile,(x+6,y+4))
                draw.rectangle((x+6,y+4,x+cell[0]-6,y+cell[1]-8),outline="#C8D6E4")
                draw.text((x+10,y+cell[1]-18),label[:26],fill="#233B52",font=label_font)
            target=path if len(chunks)==1 else path.with_name(f"{path.stem}_{number:02d}{path.suffix}")
            sheet.save(target,optimize=True)
        return len(chunks)

    pdfs=sorted(out.rglob("*.pdf"))
    for pdf in pdfs: all_items.extend(render_pdf(pdf))
    count=contact(all_items,preview/"all_pdf_pages_contact.png")
    focused=[
      ("IoT_Sensor_Integrity_Mentor_Handbook_FA_v1.6.pdf","handbook_contact.png",4,5),
      ("IoT_Sensor_Integrity_Mentor_Deck_FA_v1.6.pdf","main_deck_contact.png",4,5),
      ("IoT_Sensor_Integrity_19_Module_Training_Deck_FA_v1.6.pdf","module_overview_contact.png",4,5)
    ]
    for filename,outname,cols,rows in focused:
        path=out/filename
        if path.exists():
            count+=contact(render_pdf(path,(200,270)),preview/outname,cols,rows,(226,306))
    for pdf in sorted((out/"module_decks").glob("*.pdf")):
        count+=contact(render_pdf(pdf,(200,270)),preview/(pdf.stem+"_contact.png"),3,2,(226,306))
    return {"preview_sheet_count":count,"pdf_pages_rendered_for_review":len(all_items),"preview_directory":"qa_previews"}


def qa_and_manifest(out, preview_report=None):
    import fitz
    from PIL import Image
    from pptx import Presentation as _Presentation
    from docx import Document as _Document
    from docx.oxml.ns import qn as _qn
    pdfs=sorted(out.rglob("*.pdf")); report={"version":VERSION,"pdf_count":len(pdfs),"pdf_pages":0,"checks":[]}
    report.update(preview_report or {})
    for f in pdfs:
        doc=fitz.open(f); report['pdf_pages']+=len(doc); bad=[]
        for i,page in enumerate(doc):
            text=page.get_text()
            if "\\ufffd" in text: bad.append(f"replacement glyph page {i+1}")
            rect=page.rect
            # Pixel-based body QA is reliable for selectable text, vector art
            # and rasterized pages alike. Header/footer margins are cropped out.
            # The rendered running header occupies y≈50–69 pt and the
            # footer starts near y≈787 pt on A4. Exclude both completely;
            # otherwise their text makes a truly empty page look populated.
            body_rect=fitz.Rect(0,72,rect.width,rect.height-72)
            pix=page.get_pixmap(
                matrix=fitz.Matrix(1,1),
                clip=body_rect,
                colorspace=fitz.csRGB,
                alpha=False,
            )
            gray=Image.frombytes("RGB",(pix.width,pix.height),pix.samples).convert("L")
            histogram=gray.histogram()
            nonwhite_pixels=sum(histogram[:246])
            min_content_pixels=max(20,int(gray.width*gray.height*0.00002))
            if nonwhite_pixels < min_content_pixels:
                bad.append(
                    f"blank body page {i+1} "
                    f"(non-white pixels={nonwhite_pixels}, threshold={min_content_pixels})"
                )
            for block in page.get_text("dict").get("blocks", []):
                if "bbox" in block:
                    x0,y0,x1,y1=block["bbox"]
                    if x0 < -1 or y0 < -1 or x1 > rect.width+1 or y1 > rect.height+1:
                        bad.append(f"text outside page bounds page {i+1}"); break
        report['checks'].append({"file":str(f.relative_to(out)),"pages":len(doc),"issues":bad})

    docx_files=sorted(out.rglob("*.docx")); pptx_files=sorted(out.rglob("*.pptx"))
    report["docx_count"]=len(docx_files); report["pptx_count"]=len(pptx_files)
    report["module_deck_count"]=len(list((out/"module_decks").glob("*.pptx"))) if (out/"module_decks").exists() else 0
    report["module_deck_pdf_count"]=len(list((out/"module_decks").glob("*.pdf"))) if (out/"module_decks").exists() else 0
    report["module_handout_count"]=len(list((out/"19_modules").glob("*.docx"))) if (out/"19_modules").exists() else 0
    report["attack_guide_count"]=len(list((out/"attack_guides").glob("*.docx"))) if (out/"attack_guides").exists() else 0

    # Verify editable presentation structure and remove the unwanted mentor-guide branding.
    deck_checks=[]; branded=[]
    for f in pptx_files:
        prs=_Presentation(str(f)); texts=[]
        for slide in prs.slides:
            for shape in slide.shapes:
                if getattr(shape,"has_text_frame",False): texts.append(shape.text)
        content=" ".join(texts)
        if "راهنمای منتور" in content: branded.append(str(f.relative_to(out)))
        deck_checks.append({"file":str(f.relative_to(out)),"slides":len(prs.slides)})
    report["deck_checks"]=deck_checks
    report["main_deck_slides"]=next((x["slides"] for x in deck_checks if x["file"].endswith("IoT_Sensor_Integrity_Mentor_Deck_FA_v1.6.pptx")),0)
    report["overview_deck_slides"]=next((x["slides"] for x in deck_checks if x["file"].endswith("IoT_Sensor_Integrity_19_Module_Training_Deck_FA_v1.6.pptx")),0)
    report["module_deck_slides"]=sorted([x["slides"] for x in deck_checks if x["file"].startswith("module_decks/")])
    report["presentation_branding_violations"]=branded
    persian_re=re.compile(r"[\u0600-\u06FF]")
    pptx_persian_paragraphs=0; pptx_rtl_paragraphs=0; pptx_font_violations=[]
    for f in pptx_files:
        prs=_Presentation(str(f))
        for slide in prs.slides:
            for shape in slide.shapes:
                if getattr(shape,"has_text_frame",False):
                    for para in shape.text_frame.paragraphs:
                        if persian_re.search(para.text or ""):
                            pptx_persian_paragraphs += 1
                            ppr=para._p.find(_qn("a:pPr"))
                            if ppr is not None and ppr.get("rtl") in ("1","true"):
                                pptx_rtl_paragraphs += 1
                        for run in para.runs:
                            if persian_re.search(run.text or "") and run.font.name not in (FONT,None):
                                pptx_font_violations.append({"file":str(f.relative_to(out)),"font":run.font.name})
    report["pptx_persian_paragraphs"] = pptx_persian_paragraphs
    report["pptx_rtl_ratio"] = round(pptx_rtl_paragraphs/max(pptx_persian_paragraphs,1),4)
    report["pptx_font_violations"] = pptx_font_violations
    image_files = [f for f in (out/"source_assets").rglob("*") if f.is_file() and f.suffix.lower() in (".png",".svg",".jpg",".jpeg",".webp")]
    report["image_asset_count"] = len(image_files)
    report["personal_photo_files"] = [str(f.relative_to(out)) for f in image_files if f.suffix.lower() in (".jpg",".jpeg") or re.search(r"(portrait|profile|avatar|headshot)",f.name.lower())]

    # Verify that Persian paragraphs in the editable DOCX set are marked RTL.
    rtl_total=0; persian_paragraphs=0; persian_runs=0; rtl_runs=0
    table_count=0; rtl_table_count=0
    def inspect_paragraph(paragraph):
        nonlocal rtl_total,persian_paragraphs,persian_runs,rtl_runs
        if persian_re.search(paragraph.text or ""):
            persian_paragraphs += 1
            ppr=paragraph._p.pPr
            if ppr is not None and ppr.find(_qn("w:bidi")) is not None:
                rtl_total += 1
            for run in paragraph.runs:
                if persian_re.search(run.text or ""):
                    persian_runs += 1
                    rpr = run._element.rPr
                    if rpr is not None and rpr.find(_qn("w:rtl")) is not None:
                        rtl_runs += 1
    for f in docx_files:
        d=_Document(str(f))
        for para in d.paragraphs: inspect_paragraph(para)
        for table in d.tables:
            table_count += 1
            tblPr = table._tbl.tblPr
            if tblPr is not None and tblPr.find(_qn("w:bidiVisual")) is not None:
                rtl_table_count += 1
            for row in table.rows:
                for cell in row.cells:
                    for para in cell.paragraphs: inspect_paragraph(para)
    report["persian_docx_paragraphs"]=persian_paragraphs
    report["rtl_docx_paragraphs"]=rtl_total
    report["rtl_docx_ratio"]=round(rtl_total/max(persian_paragraphs,1),4)
    report["persian_run_count"] = persian_runs
    report["rtl_persian_run_ratio"] = round(rtl_runs/max(persian_runs,1),4)
    report["table_count"] = table_count
    report["rtl_table_count"] = rtl_table_count
    report["rtl_table_ratio"] = round(rtl_table_count/max(table_count,1),4)
    report["font_family"] = FONT

    # Acceptance gates for the requested complete editable artifact set.
    failures=[
        f"{item['file']}: {issue}"
        for item in report['checks']
        for issue in item['issues']
    ]
    if failures:
        detail="\n".join(failures[:120])
        raise RuntimeError("PDF QA checks failed; first issues:\n"+detail)
    if report["pdf_count"] != 59: raise RuntimeError(f"Expected 59 PDF files, found {report['pdf_count']}")
    if report["docx_count"] != 38: raise RuntimeError(f"Expected 38 DOCX files, found {report['docx_count']}")
    if report["pptx_count"] != 21: raise RuntimeError(f"Expected 21 PPTX files, found {report['pptx_count']}")
    if report["module_deck_count"] != 19 or report["module_deck_pdf_count"] != 19: raise RuntimeError("Expected 19 individual editable module decks and 19 PDFs")
    if report["module_handout_count"] != 19: raise RuntimeError(f"Expected 19 module handouts, found {report['module_handout_count']}")
    if report["attack_guide_count"] != 6: raise RuntimeError(f"Expected 6 attack guides, found {report['attack_guide_count']}")
    if report["main_deck_slides"] != 18: raise RuntimeError(f"Main deck must have 18 slides, found {report['main_deck_slides']}")
    if report["overview_deck_slides"] != 20: raise RuntimeError(f"Overview deck must have 20 slides, found {report['overview_deck_slides']}")
    if report["module_deck_slides"] != [6]*19: raise RuntimeError("Every individual module deck must have exactly six slides")
    if branded: raise RuntimeError(f"Unwanted mentor-guide branding found in presentations: {branded}")
    if report["rtl_docx_ratio"] < 0.99: raise RuntimeError(f"Persian DOCX RTL ratio below 99%: {report['rtl_docx_ratio']}")
    if report["rtl_persian_run_ratio"] < 0.98: raise RuntimeError(f"Persian run RTL ratio below 98%: {report['rtl_persian_run_ratio']}")
    if report["rtl_table_ratio"] < 0.98: raise RuntimeError(f"RTL table ratio below 98%: {report['rtl_table_ratio']}")
    if report["pptx_rtl_ratio"] < 0.95: raise RuntimeError(f"PPTX RTL ratio below 95%: {report['pptx_rtl_ratio']}")
    if report["pptx_font_violations"]: raise RuntimeError(f"PPTX font violations: {report['pptx_font_violations'][:10]}")
    if report["personal_photo_files"]: raise RuntimeError(f"Personal photo files included: {report['personal_photo_files']}")
    if report["image_asset_count"] < 24: raise RuntimeError(f"Expected richer visual assets, found {report['image_asset_count']}")
    if report.get("preview_sheet_count",0) < 20: raise RuntimeError(f"Expected at least 20 QA preview sheets, found {report.get('preview_sheet_count',0)}")

    # README with complete contents and measured artifact counts.
    lines=["# بسته تحویل نسخه ۱٫۶ – کشف هوشمند دستکاری و جعل داده حسگرهای IoT","","نسخه فارسی و قابل ویرایش؛ تهیه‌کننده و مدرس اصلی: حمید یارعلی.","","## فایل‌های اصلی","",
      "- `IoT_Sensor_Integrity_Mentor_Handbook_FA_v1.6.docx/.pdf` — کتابچه جامع منتور با بارم‌بندی جزئی و نمودارهای تخصصی.",
      "- `IoT_Sensor_Integrity_Mentor_Deck_FA_v1.6.pptx/.pdf` — ارائه مسئله و راهکار، ۱۸ اسلاید؛ بدون عنوان «راهنمای منتور».",
      "- `IoT_Sensor_Integrity_Mentor_Speaker_Script_FA_v1.6.docx/.pdf` — متن سخنرانی هماهنگ با اسلایدهای اصلی.",
      "- `IoT_Sensor_Integrity_19_Module_Training_Deck_FA_v1.6.pptx/.pdf` — نقشه کلی ۱۹ ماژول.",
      "- `IoT_Sensor_Integrity_Practical_Lab_Manual_FA_v1.6.docx/.pdf` — پروتکل آزمایشگاه و شبیه‌سازی.",
      "- `IoT_Sensor_Integrity_Judging_Handbook_FA_v1.6.docx/.pdf` — راهنمای ارزیابی با حفظ ۱۰۰ امتیاز پایه و ۴۰ تشویقی.",
      "- `IoT_Sensor_Integrity_Complete_Course_Book_FA_v1.6.docx/.pdf` — کتاب جامع ۱۹ فصل.",
      "- `IoT_Sensor_Integrity_Python_Code_Guide_FA_v1.6.docx/.pdf` — راهنمای کد و CLI.",
      "- `IoT_Sensor_Integrity_Dataset_Engineering_Guide_FA_v1.6.docx/.pdf` — راهنمای دیتاست.",
      "- `IoT_Sensor_Integrity_Research_and_Dataset_Selection_Guide_FA_v1.6.docx/.pdf` — راستی‌آزمایی انتخاب دیتاست و منابع پژوهش.",
      "- `IoT_Sensor_Integrity_Database_Administration_Guide_FA_v1.6.docx/.pdf` — راهنمای پایگاه داده.",
      "- `IoT_Sensor_Integrity_Experimental_Evaluation_Guide_FA_v1.6.docx/.pdf` — راهنمای طراحی آزمایش و ارزیابی.",
      "- `IoT_Sensor_Integrity_Competition_Final_Report_Guide_FA_v1.6.docx/.pdf` — راهنمای گزارش فنی نهایی.",
      "- `IoT_Sensor_Integrity_Competition_Presentation_Guide_FA_v1.6.docx/.pdf` — راهنمای ارائه و دفاع.",
      "- `IoT_Sensor_Integrity_Troubleshooting_Handbook_FA_v1.6.docx/.pdf` — راهنمای رفع اشکال.","","## آموزش‌های ماژولی","",
      "- `19_modules/` — نوزده جزوه Word/PDF با مبانی، مثال، کد/قرارداد فنی، تمرین و پاسخ.",
      "- `module_decks/` — نوزده ارائه مستقل PPTX/PDF، هر کدام شش اسلاید و یادداشت مدرس.",
      "- `instructor_notes/` — متن تدریس هر ماژول.",
      "- `exercises/` — تمرین‌های سطح‌بندی‌شده و راهنمای پاسخ.",
      "- `attack_guides/` — شش راهنمای تخصصی حمله در Word/PDF.","","## منابع و قالب‌ها","",
      "- `source_assets/` — تصاویر و نمودارهای منبع PNG/SVG قابل استفاده مجدد.",
      "- `templates/` — score sheet، attack coverage، experiment/report/model/dataset cards و ده پروژه کوچک.","","## کنترل کیفیت","",
      f"- تعداد PDF: {report['pdf_count']}، مجموع صفحات: {report['pdf_pages']}.",
      f"- تعداد Word: {report['docx_count']}؛ تعداد PowerPoint: {report['pptx_count']}.",
      f"- ارائه اصلی: {report['main_deck_slides']} اسلاید؛ نقشه ۱۹ ماژول: {report['overview_deck_slides']} اسلاید؛ ارائه‌های مستقل: ۱۹ × ۶ اسلاید.",
      f"- RTL پاراگراف‌های فارسی Word: {report['rtl_docx_ratio']:.1%}.",
      "- آزمون صفحه خالی، نویسه جایگزین و بیرون‌زدگی متن برای همه PDFها اجرا شده است.",
      "- نمودارهای مصنوعی با برچسب آموزشی مشخص‌اند و نتیجه تجربی مدل تلقی نمی‌شوند.",
      "- نسخه‌های DOCX و PPTX قابل ویرایش همراه PDF قرار دارند.",""]
    (out/"README_FA_v1.6.md").write_text("\n".join(lines),encoding="utf-8")

    (out/"QA_REPORT_FA_v1.6.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    # File-level manifest and checksums; ZIP hash is written separately after archive creation.
    manifest={"version":VERSION,"counts":{k:report[k] for k in ["pdf_count","pdf_pages","docx_count","pptx_count","module_deck_count","module_handout_count","attack_guide_count"]},"files":[]}
    for f in sorted(out.rglob("*")):
        if f.is_file() and f.name not in {"RELEASE_MANIFEST_FA_v1.6.json","SHA256SUMS.txt","ZIP_SHA256.txt"}:
            manifest["files"].append({"path":str(f.relative_to(out)),"bytes":f.stat().st_size,"sha256":hashlib.sha256(f.read_bytes()).hexdigest()})
    (out/"RELEASE_MANIFEST_FA_v1.6.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    sums=[]
    for f in sorted(out.rglob("*")):
        if f.is_file() and f.name not in {"SHA256SUMS.txt","ZIP_SHA256.txt"}:
            sums.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out)}")
    (out/"SHA256SUMS.txt").write_text("\n".join(sums)+"\n",encoding="utf-8")
    return report

def build_release(out):
    out.mkdir(parents=True,exist_ok=True)
    for child in list(out.iterdir()):
        if child.is_dir(): shutil.rmtree(child)
        else: child.unlink()
    visual_script=Path(__file__).resolve().parent/"visuals"/"generate_visuals.py"
    if visual_script.exists():
        run=subprocess.run(["python",str(visual_script)],capture_output=True,text=True,timeout=120)
        if run.returncode!=0: raise RuntimeError(f"Visual generation failed: {run.stderr}")
    moddir=out/"19_modules"; atkdir=out/"attack_guides"; moddir.mkdir(exist_ok=True); atkdir.mkdir(exist_ok=True)
    main_doc=build_handbook(out); speaker=build_speaker(out); main_ppt=make_main_deck(out); mod_ppt=make_module_deck(out)
    lab_doc=build_practical_lab_manual(out); judge_doc=build_judging_handbook(out)
    build_delivery_templates(out)
    course_doc=build_complete_course_book(out)
    code_doc=build_python_code_guide(out)
    data_doc=build_dataset_engineering_guide(out)
    research_doc=build_dataset_research_guide(out)
    db_doc=build_database_guide(out)
    trouble_doc=build_troubleshooting_guide(out)
    eval_doc=build_experimental_evaluation_guide(out)
    final_report_doc=build_final_report_guide(out)
    presentation_doc=build_competition_presentation_guide(out)
    docx_files=[main_doc,speaker,lab_doc,judge_doc,course_doc,code_doc,data_doc,research_doc,db_doc,trouble_doc,eval_doc,final_report_doc,presentation_doc]; pptx_files=[main_ppt,mod_ppt]
    pptx_files.extend(build_individual_module_decks(out))
    for m in MODULES: docx_files.append(build_module_handout(m,moddir))
    for a in ATTACKS: docx_files.append(build_attack_handout(a,atkdir))
    convert_pdfs(docx_files,pptx_files,out)
    # Move the 19 individual presentation PDFs beside their editable PPTX sources.
    deckdir=out/"module_decks"
    for deck in deckdir.glob("*.pptx"):
        generated_pdf=out/(deck.stem+".pdf")
        if generated_pdf.exists(): shutil.move(generated_pdf,deckdir/generated_pdf.name)
    # move modular PDF outputs into subfolders matching DOCX grouping
    for m in MODULES:
        f=moddir/f"Module_{m[0]:02d}_FA_v1.6.pdf"; src=out/f.name
        if src.exists(): shutil.move(src,f)
    for a in ATTACKS:
        stem=f"Attack_{a['id']}_{re.sub(r'[^A-Za-z0-9]+','_',a['en']).strip('_')}_FA_v1.6.pdf"; src=out/stem
        if src.exists(): shutil.move(src,atkdir/stem)
    # Add original visual sources before the manifest and checksums are generated.
    # This ensures every published source image and editable SVG is covered by SHA256SUMS.
    asset_root=Path(__file__).resolve().parent
    for folder in ("visuals",):
        source_dir=asset_root/folder
        target_dir=out/"source_assets"/folder
        if source_dir.exists():
            shutil.copytree(source_dir,target_dir,dirs_exist_ok=True)
    preview_report=create_preview_sheets(out)
    report=qa_and_manifest(out,preview_report)
    # Create one release zip; excludes LO temp/profile
    zip_path=out/"IoT_Sensor_Integrity_Deliverables_FA_v1.6.zip"
    with zipfile.ZipFile(zip_path,"w",zipfile.ZIP_DEFLATED,compresslevel=8) as z:
        for f in sorted(out.rglob('*')):
            if f.is_file() and f!=zip_path and "lo_profile" not in str(f): z.write(f,f.relative_to(out))
    sha=hashlib.sha256(zip_path.read_bytes()).hexdigest()
    (out/"ZIP_SHA256.txt").write_text(f"{sha}  {zip_path.name}\n",encoding="utf-8")
    return report

if __name__ == "__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--out",default="docs/releases/v1.6/files"); args=ap.parse_args()
    rpt=build_release(Path(args.out)); print(json.dumps({"pdf_count":rpt['pdf_count'],"pdf_pages":rpt['pdf_pages']},ensure_ascii=False))