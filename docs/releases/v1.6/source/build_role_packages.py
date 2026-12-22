#!/usr/bin/env python3
"""Build auditable mentor and participant ZIPs from the v1.6 release files."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import fitz
from docx import Document
from docx.oxml.ns import qn
from pptx import Presentation

MASTER_ZIP = "IoT_Sensor_Integrity_Deliverables_FA_v1.6.zip"
MENTOR_ZIP = "01_MENTOR_PACKAGE_FA_v1.6.zip"
PARTICIPANT_ZIP = "02_PARTICIPANT_PACKAGE_FA_v1.6.zip"
PACKAGE_MANIFEST = "ROLE_PACKAGE_MANIFEST_FA_v1.6.json"
PACKAGE_SHA = "ROLE_PACKAGE_SHA256.txt"
MENTOR_README = "README_MENTOR_PACKAGE_FA_v1.6.md"

ROOT_DOC_PREFIXES = (
    "IoT_Sensor_Integrity_19_Module_Training_Deck",
    "IoT_Sensor_Integrity_Complete_Course_Book",
    "IoT_Sensor_Integrity_Database_Administration_Guide",
    "IoT_Sensor_Integrity_Dataset_Engineering_Guide",
    "IoT_Sensor_Integrity_Experimental_Evaluation_Guide",
    "IoT_Sensor_Integrity_Practical_Lab_Manual",
    "IoT_Sensor_Integrity_Python_Code_Guide",
    "IoT_Sensor_Integrity_Research_and_Dataset_Selection_Guide",
    "IoT_Sensor_Integrity_Competition_Final_Report_Guide",
    "IoT_Sensor_Integrity_Competition_Presentation_Guide",
)
SENSITIVE_TEXT = (
    "پاسخ راهبردی:",
    "پاسخ تشریحی",
    "پاسخ‌نامه و راهنمای ارزیابی",
)
SENSITIVE_PATH_PARTS = (
    "instructor_notes/",
    "mentor_handbook",
    "mentor_deck",
    "mentor_speaker_script",
    "judging_handbook",
    "troubleshooting_handbook",
    "official_score_sheet",
    "qa_previews/",
    "source_assets/",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def set_paragraph_text(paragraph, text: str) -> None:
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(text)


def sanitize_docx(source: Path, destination: Path, course_book: bool = False) -> None:
    document = Document(str(source))
    for paragraph in list(document.paragraphs):
        label = paragraph.text.strip()
        if course_book and label == "تمرین و پاسخ راهبردی":
            set_paragraph_text(paragraph, "تمرین پایان فصل")
        if "پاسخ راهبردی:" in label:
            # The DOCX builder stores this cue after a literal bullet character.
            paragraph._p.getparent().remove(paragraph._p)
            continue
        if not course_book and label == "۱۰. آزمون پایان جلسه و پاسخ تشریحی":
            set_paragraph_text(paragraph, "۱۰. پرسش‌های پایان جلسه")
            answer_table = next(
                (node for node in paragraph._p.itersiblings() if node.tag == qn("w:tbl")),
                None,
            )
            if answer_table is None:
                raise RuntimeError(f"Could not locate Q&A table after heading in {source}")
            for row in answer_table.findall(qn("w:tr")):
                cells = row.findall(qn("w:tc"))
                for cell in cells[1:]:
                    row.remove(cell)
            grid = answer_table.find(qn("w:tblGrid"))
            if grid is not None:
                columns = grid.findall(qn("w:gridCol"))
                for column in columns[1:]:
                    grid.remove(column)
    destination.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(destination))


def sanitize_pptx(source: Path, destination: Path) -> None:
    presentation = Presentation(str(source))
    for slide in presentation.slides:
        for shape in list(slide.shapes):
            if getattr(shape, "has_text_frame", False) and "پاسخ راهبردی:" in shape.text:
                shape._element.getparent().remove(shape._element)
        try:
            slide.notes_slide.notes_text_frame.text = ""
        except Exception:
            pass
    destination.parent.mkdir(parents=True, exist_ok=True)
    presentation.save(str(destination))


def sanitize_exercise_markdown(source: Path, destination: Path) -> None:
    content = source.read_text(encoding="utf-8")
    marker = "\n## پاسخ‌نامه و راهنمای ارزیابی\n"
    if marker in content:
        before, after = content.split(marker, 1)
        keep_at = after.rfind("\n\nخروجی مورد انتظار:")
        expected = after[keep_at + 2:] if keep_at >= 0 else ""
        content = before.rstrip() + "\n\n" + expected.lstrip()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content.rstrip() + "\n", encoding="utf-8")


def convert_office_to_pdf(source: Path, destination: Path, temp_root: Path) -> None:
    temp_out = temp_root / (source.stem + "_pdf")
    temp_out.mkdir(parents=True, exist_ok=True)
    profile = temp_root / (source.stem + "_lo_profile")
    file_uri = profile.resolve().as_uri()
    filter_name = "impress_pdf_Export" if source.suffix.lower() == ".pptx" else "writer_pdf_Export"
    command = [
        "libreoffice",
        f"-env:UserInstallation={file_uri}",
        "--headless",
        "--convert-to",
        f"pdf:{filter_name}",
        "--outdir",
        str(temp_out),
        str(source),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=180)
    generated = temp_out / (source.stem + ".pdf")
    if result.returncode != 0 or not generated.exists():
        raise RuntimeError(
            f"LibreOffice conversion failed for {source}\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(generated, destination)


def write_zip(source_root: Path, archive: Path, archive_prefix: str) -> list[str]:
    if archive.exists():
        archive.unlink()
    members: list[str] = []
    with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=9) as output:
        for path in sorted(p for p in source_root.rglob("*") if p.is_file()):
            relative = path.relative_to(source_root).as_posix()
            arcname = f"{archive_prefix}/{relative}"
            output.write(path, arcname)
            members.append(arcname)
    return members


def text_of_docx(path: Path) -> str:
    document = Document(str(path))
    chunks = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            chunks.extend(cell.text for cell in row.cells)
    return "\n".join(chunks)


def text_of_pptx(path: Path) -> str:
    presentation = Presentation(str(path))
    chunks = []
    for slide in presentation.slides:
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False):
                chunks.append(shape.text)
        try:
            chunks.append(slide.notes_slide.notes_text_frame.text)
        except Exception:
            pass
    return "\n".join(chunks)


def verify_participant_stage(stage: Path) -> dict:
    files = [path for path in stage.rglob("*") if path.is_file()]
    paths = [path.relative_to(stage).as_posix().lower() for path in files]
    for path in paths:
        if any(bad in path for bad in SENSITIVE_PATH_PARTS):
            raise RuntimeError(f"Mentor-only path leaked into participant package: {path}")
    if len([p for p in files if p.suffix.lower() == ".docx" and p.parent.name == "19_modules"]) != 19:
        raise RuntimeError("Participant package must contain 19 sanitized module DOCX handouts.")
    if len([p for p in files if p.suffix.lower() == ".pptx" and p.parent.name == "module_decks"]) != 19:
        raise RuntimeError("Participant package must contain 19 sanitized module decks.")
    if len([p for p in files if p.suffix.lower() == ".pdf" and p.parent.name == "19_modules"]) != 19:
        raise RuntimeError("Participant package must contain 19 regenerated module PDFs.")
    if len([p for p in files if p.suffix.lower() == ".pdf" and p.parent.name == "module_decks"]) != 19:
        raise RuntimeError("Participant package must contain 19 regenerated module-deck PDFs.")

    leaks = []
    for path in files:
        suffix = path.suffix.lower()
        extracted = ""
        if suffix == ".docx":
            extracted = text_of_docx(path)
        elif suffix == ".pptx":
            extracted = text_of_pptx(path)
        elif suffix == ".pdf":
            with fitz.open(path) as pdf:
                extracted = "\n".join(page.get_text() for page in pdf)
        elif suffix == ".md":
            extracted = path.read_text(encoding="utf-8")
        for phrase in SENSITIVE_TEXT:
            if phrase in extracted:
                leaks.append((path.relative_to(stage).as_posix(), phrase))
    if leaks:
        raise RuntimeError(f"Participant answer leakage detected: {leaks[:10]}")
    return {
        "file_count": len(files),
        "pdf_count": sum(path.suffix.lower() == ".pdf" for path in files),
        "docx_count": sum(path.suffix.lower() == ".docx" for path in files),
        "pptx_count": sum(path.suffix.lower() == ".pptx" for path in files),
        "module_handouts": 19,
        "module_decks": 19,
        "answer_leak_scan": "PASS",
        "mentor_path_scan": "PASS",
    }


def build_participant_package(root: Path, temp_root: Path) -> tuple[Path, list[str], dict]:
    archive = root / PARTICIPANT_ZIP
    with tempfile.TemporaryDirectory(prefix="iot-participant-v16-") as temporary:
        stage = Path(temporary) / "Participant_Package"
        stage.mkdir(parents=True, exist_ok=True)
        readme = """# بسته شرکت‌کنندگان — نسخه فارسی ۱٫۶

این بسته برای شرکت‌کنندگان دوره/مسابقه تهیه شده است و شامل محتوای آموزشی، تمرین‌ها و قالب‌های قابل تحویل است؛ پاسخ‌نامه مدرس، یادداشت‌های داخلی، اسناد داوری و فایل امتیازدهی در آن قرار ندارند.

## مسیر پیشنهادی مطالعه
۱. کتاب جامع و نقشه ۱۹ ماژول را مرور کنید.
۲. جزوه و ارائه هر ماژول را به‌ترتیب از ۰۰ تا ۱۸ مطالعه کنید.
۳. آزمایش‌ها را با داده مصنوعی یا داده‌ای که مجوز استفاده از آن را دارید اجرا کنید.
۴. برای هر اجرا Seed، نسخه داده، تنظیمات، checksum و خطاها را ثبت کنید.
۵. گزارش نهایی و ارائه را با قالب‌های موجود آماده کنید.

## محتویات
- 19_modules/: نوزده جزوه Word/PDF؛ نسخه تمرین و پرسش‌های پایانی.
- module_decks/: نوزده ارائه مستقل PPTX/PDF؛ نسخه ارائه برای شرکت‌کننده.
- attack_guides/: شش راهنمای مستقل خانواده‌های دستکاری.
- exercises/: تمرین‌های نوزده ماژول برای انجام و تحویل.
- templates/: قالب‌های گزارش، آزمایش، دیتاست، مدل و پوشش حملات.
- راهنماهای کتاب جامع، آزمایشگاه، کدنویسی، داده، پایگاه داده و گزارش مسابقه.

تمام نمودارهای داده مصنوعی، آموزشی و شماتیک‌اند؛ آن‌ها را به‌عنوان نتیجه تجربی یا عملکرد صنعتی گزارش نکنید. داده‌های عمومی نیز فقط پس از بررسی مجوز و تناسب برچسب قابل استفاده‌اند.
"""
        (stage / "PARTICIPANT_START_HERE_FA_v1.6.md").write_text(readme, encoding="utf-8")

        for source in sorted(root.iterdir()):
            if not source.is_file() or source.suffix.lower() not in {".docx", ".pdf", ".pptx"}:
                continue
            if not source.name.startswith(ROOT_DOC_PREFIXES):
                continue
            target = stage / source.name
            if source.suffix.lower() == ".docx":
                if source.name.startswith("IoT_Sensor_Integrity_Complete_Course_Book"):
                    sanitize_docx(source, target, course_book=True)
                    convert_office_to_pdf(target, target.with_suffix(".pdf"), temp_root)
                else:
                    shutil.copy2(source, target)
            elif source.suffix.lower() == ".pdf":
                if source.name.startswith("IoT_Sensor_Integrity_Complete_Course_Book"):
                    continue
                shutil.copy2(source, target)
            else:
                shutil.copy2(source, target)

        handout_src = root / "19_modules"
        handout_dst = stage / "19_modules"
        for source in sorted(handout_src.glob("*.docx")):
            target = handout_dst / source.name
            sanitize_docx(source, target, course_book=False)
            convert_office_to_pdf(target, target.with_suffix(".pdf"), temp_root)

        deck_src = root / "module_decks"
        deck_dst = stage / "module_decks"
        for source in sorted(deck_src.glob("*.pptx")):
            target = deck_dst / source.name
            sanitize_pptx(source, target)
            convert_office_to_pdf(target, target.with_suffix(".pdf"), temp_root)

        for source in sorted((root / "attack_guides").glob("*")):
            if source.is_file():
                target = stage / "attack_guides" / source.name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)

        for source in sorted((root / "exercises").glob("*.md")):
            sanitize_exercise_markdown(source, stage / "exercises" / source.name)

        for source in sorted((root / "templates").glob("*")):
            if not source.is_file() or "official_score_sheet" in source.name.lower():
                continue
            target = stage / "templates" / source.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)

        metrics = verify_participant_stage(stage)
        members = write_zip(stage, archive, "Participant_Package")
    return archive, members, metrics


def build_mentor_package(root: Path) -> tuple[Path, list[str]]:
    readme = """# بسته منتور — نسخه فارسی ۱٫۶

این بسته نسخه کامل داخلی برای مدرس/منتور و داور است. علاوه بر مستندات آموزشی و فنی، یادداشت تدریس ۱۹ ماژول، پاسخ‌های تشریحی، متن سخنرانی، کتابچه و ارائه منتور، راهنمای داوری، امتیازدهی و QA را در بر می‌گیرد.

## اقلام ویژه منتور
- کتابچه و ارائه منتور و متن کامل سخنرانی.
- instructor_notes/: یادداشت تدریس هر ۱۹ ماژول.
- exercises/: تمرین‌ها به‌همراه پاسخ‌نامه و راهنمای ارزیابی.
- 19_modules/: نسخه کامل جزوه‌ها، شامل پرسش و پاسخ تشریحی.
- راهنمای داوری و الگوی امتیازدهی رسمی ۱۰۰ امتیاز پایه + ۴۰ امتیاز تشویقی.
- راهنمای رفع اشکال، گزارش QA، Manifest، Checksum، پیش‌نمایش‌ها و نمودارهای منبع.

این بسته برای توزیع عمومی شرکت‌کنندگان نیست؛ برای آن‌ها از 02_PARTICIPANT_PACKAGE_FA_v1.6.zip استفاده شود.
"""
    (root / MENTOR_README).write_text(readme, encoding="utf-8")
    archive = root / MENTOR_ZIP
    if archive.exists():
        archive.unlink()
    excluded = {MASTER_ZIP, MENTOR_ZIP, PARTICIPANT_ZIP, PACKAGE_MANIFEST, PACKAGE_SHA}
    members: list[str] = []
    with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=9) as output:
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            relative = path.relative_to(root).as_posix()
            if path.name in excluded or path.suffix.lower() == ".zip":
                continue
            if relative.startswith("tmp_") or "/.lo_profile" in relative:
                continue
            arcname = f"Mentor_Package/{relative}"
            output.write(path, arcname)
            members.append(arcname)
    return archive, members


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        raise SystemExit(f"Release directory does not exist: {root}")
    master = root / MASTER_ZIP
    if not master.exists():
        raise SystemExit(f"Master release ZIP is missing: {master}")

    with tempfile.TemporaryDirectory(prefix="iot-role-packages-v16-") as temporary:
        temp_root = Path(temporary)
        participant_archive, participant_members, participant_metrics = build_participant_package(root, temp_root)
        mentor_archive, mentor_members = build_mentor_package(root)

    archives = {}
    for path in (master, mentor_archive, participant_archive):
        with ZipFile(path) as archive:
            bad = archive.testzip()
            if bad:
                raise RuntimeError(f"ZIP CRC failure in {path.name}: {bad}")
            archives[path.name] = {
                "sha256": sha256(path),
                "size_bytes": path.stat().st_size,
                "member_count": len(archive.namelist()),
            }

    with ZipFile(mentor_archive) as archive:
        names = archive.namelist()
        if not any("/instructor_notes/" in name for name in names):
            raise RuntimeError("Mentor package is missing instructor notes.")
        if not any("Judging_Handbook" in name for name in names):
            raise RuntimeError("Mentor package is missing the judging handbook.")
        if not any("official_score_sheet" in name.lower() for name in names):
            raise RuntimeError("Mentor package is missing the official score sheet.")
    with ZipFile(participant_archive) as archive:
        names = [name.lower() for name in archive.namelist()]
        if any(any(bad in name for bad in SENSITIVE_PATH_PARTS) for name in names):
            raise RuntimeError("Mentor-only content is present in participant ZIP.")
        if not any("participant_start_here" in name for name in names):
            raise RuntimeError("Participant package is missing its start-here guide.")

    manifest = {
        "version": "1.6",
        "language": "fa",
        "build_script": "build_role_packages.py",
        "created_from": "docs/releases/v1.6/files",
        "archives": archives,
        "mentor_package": {
            "file": MENTOR_ZIP,
            "member_count": len(mentor_members),
            "contains_instructor_notes": True,
            "contains_answer_keys": True,
            "contains_judging_material": True,
        },
        "participant_package": {
            "file": PARTICIPANT_ZIP,
            "member_count": len(participant_members),
            **participant_metrics,
        },
        "all_in_one_package": {
            "file": MASTER_ZIP,
            "description": "Existing complete release archive; includes the full mentor and participant source material.",
        },
        "quality": {
            "all_zip_crc_checks": "PASS",
            "participant_answer_leak_scan": "PASS",
            "participant_mentor_path_scan": "PASS",
            "module_handouts_in_participant_package": 19,
            "module_decks_in_participant_package": 19,
            "participant_pdf_regenerated_from_sanitized_office_sources": True,
        },
    }
    (root / PACKAGE_MANIFEST).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (root / PACKAGE_SHA).write_text(
        "".join(f"{item['sha256']}  {name}\n" for name, item in archives.items()),
        encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
