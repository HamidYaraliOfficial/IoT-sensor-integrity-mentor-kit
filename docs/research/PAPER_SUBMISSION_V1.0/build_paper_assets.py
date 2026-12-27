#!/usr/bin/env python3
"""Build publication-style DOCX/PDF from the repository Markdown sources.

The conversion is deliberately implemented with python-docx rather than generic
Markdown-to-DOCX table conversion: explicit cell construction keeps wide result
matrices inside Word/LibreOffice tables instead of allowing table text to detach.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor, Twips


PAGE_WIDTH_TWIPS = 9467


def set_cell_margins(cell, top=35, start=42, bottom=35, end=42):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for key, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{key}"))
        if node is None:
            node = OxmlElement(f"w:{key}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_shading(cell, fill="E9EEF4"):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)
    shd.set(qn("w:val"), "clear")


def set_table_borders(table):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = borders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            borders.append(el)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "AEB8C2")


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def set_no_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    tr_pr.append(cant)


def set_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    display = OxmlElement("w:t")
    display.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instr, separate, display, end])


def style_document(doc: Document, short_title: str):
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.9)
    sec.bottom_margin = Cm(1.9)
    sec.left_margin = Cm(2.15)
    sec.right_margin = Cm(2.15)
    sec.header_distance = Cm(0.85)
    sec.footer_distance = Cm(0.85)

    styles = doc.styles
    normal = styles["Normal"]
    is_supplement = short_title == "Supplementary Information"
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(8.7 if is_supplement else 9.4)
    normal.font.color.rgb = RGBColor(24, 24, 24)
    normal.paragraph_format.space_after = Pt(3.2 if is_supplement else 4.5)
    normal.paragraph_format.line_spacing = 1.02 if is_supplement else 1.08
    normal.paragraph_format.widow_control = True
    if is_supplement:
        sec.top_margin = Cm(1.55)
        sec.bottom_margin = Cm(1.55)
        sec.left_margin = Cm(1.95)
        sec.right_margin = Cm(1.95)

    heading_sizes = (("Title", 15), ("Heading 1", 11.6), ("Heading 2", 9.8), ("Heading 3", 9.0)) if is_supplement else (("Title", 17), ("Heading 1", 13), ("Heading 2", 11), ("Heading 3", 10))
    for name, size in heading_sizes:
        style = styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(28, 48, 69)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.space_before = Pt(9 if name != "Title" else 2)
        style.paragraph_format.space_after = Pt(4)

    for name in ("Caption", "Subtitle"):
        if name in styles:
            style = styles[name]
            style.font.name = "Times New Roman"
            style.font.size = Pt(8.2)
            style.font.italic = name == "Caption"
            style.font.color.rgb = RGBColor(65, 65, 65)

    header = sec.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    h = header.add_run(short_title)
    h.font.name = "Times New Roman"
    h.font.size = Pt(8)
    h.font.italic = True
    set_page_number(sec.footer.paragraphs[0])
    for run in sec.footer.paragraphs[0].runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(8)


def add_inline(paragraph, text: str, base_size: float | None = None):
    """Render simple Markdown emphasis, code and links into Word runs."""
    # Convert Markdown links to readable label (URL) while keeping references visible.
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1 (\2)", text)
    pattern = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+?`)")
    cursor = 0
    for match in pattern.finditer(text):
        if match.start() > cursor:
            run = paragraph.add_run(text[cursor:match.start()])
            if base_size:
                run.font.size = Pt(base_size)
        token = match.group(0)
        if token.startswith("**"):
            run = paragraph.add_run(token[2:-2])
            run.bold = True
        elif token.startswith("*"):
            run = paragraph.add_run(token[1:-1])
            run.italic = True
        else:
            run = paragraph.add_run(token[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt((base_size or 9.4) - 0.3)
        if base_size:
            run.font.size = Pt(base_size)
        cursor = match.end()
    if cursor < len(text):
        run = paragraph.add_run(text[cursor:])
        if base_size:
            run.font.size = Pt(base_size)
    for run in paragraph.runs:
        if not run.font.name:
            run.font.name = "Times New Roman"


def parse_md_row(line: str) -> list[str]:
    content = line.strip().strip("|")
    # The manuscript uses literal vertical bars only as table separators.
    return [cell.strip() for cell in content.split("|")]


def table_widths(ncols: int) -> list[int]:
    if ncols == 10:
        widths = [1400, 730, 730, 850, 850, 730, 650, 1350, 1300, 877]
    elif ncols == 6:
        widths = [2100, 1250, 1500, 1800, 1250, 817]
    elif ncols == 3:
        widths = [1900, 2500, 4317]
    else:
        base = PAGE_WIDTH_TWIPS // ncols
        widths = [base] * ncols
        widths[-1] += PAGE_WIDTH_TWIPS - sum(widths)
    if sum(widths) != PAGE_WIDTH_TWIPS:
        widths[-1] += PAGE_WIDTH_TWIPS - sum(widths)
    return widths


def add_markdown_table(doc: Document, rows: list[list[str]]):
    if not rows:
        return
    ncols = len(rows[0])
    if ncols < 2 or any(len(row) != ncols for row in rows):
        # Fail visibly instead of silently shifting scientific table columns.
        raise ValueError(f"Malformed Markdown table: expected {ncols} columns, got {[len(x) for x in rows]}")
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(PAGE_WIDTH_TWIPS))
    tbl_w.set(qn("w:type"), "dxa")
    layout = tbl_pr.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tbl_pr.append(layout)
    layout.set(qn("w:type"), "fixed")

    widths = table_widths(ncols)
    for idx, grid_col in enumerate(table._tbl.tblGrid.gridCol_lst):
        grid_col.set(qn("w:w"), str(widths[idx]))
    for r_idx, row in enumerate(rows):
        tr = table.rows[r_idx]
        set_no_split(tr)
        if r_idx == 0:
            set_repeat_table_header(tr)
        for c_idx, text in enumerate(row):
            cell = tr.cells[c_idx]
            cell.width = Twips(widths[c_idx])
            tc_pr = cell._tc.get_or_add_tcPr()
            tc_w = tc_pr.find(qn("w:tcW"))
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                tc_pr.append(tc_w)
            tc_w.set(qn("w:w"), str(widths[c_idx]))
            tc_w.set(qn("w:type"), "dxa")
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)
            if r_idx == 0:
                set_cell_shading(cell)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            # First column and verbal headers are left aligned; numeric cells centred.
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 else WD_ALIGN_PARAGRAPH.CENTER
            size = 5.9 if ncols >= 10 else (6.6 if ncols >= 6 else 7.0)
            add_inline(p, text, base_size=size)
            if r_idx == 0:
                for run in p.runs:
                    run.bold = True
                    run.font.color.rgb = RGBColor(25, 45, 65)
    set_table_borders(table)
    # Small space after the complete table, not a trailing extra row.
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.space_before = Pt(0)


def markdown_to_docx(md: Path, output_docx: Path, root: Path, short_title: str):
    doc = Document()
    style_document(doc, short_title)
    lines = md.read_text(encoding="utf-8").splitlines()
    i = 0
    first_heading = True
    page_break_before_next = False
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        if not stripped:
            i += 1
            continue
        if stripped == "<!-- PAGEBREAK -->":
            page_break_before_next = True
            i += 1
            continue
        # GFM pipe table: consume a whole contiguous table block, skip separator row.
        if stripped.startswith("|") and stripped.endswith("|"):
            md_rows = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                cells = parse_md_row(lines[i])
                if cells and all(re.fullmatch(r":?-{2,}:?", x.replace(" ", "")) for x in cells):
                    i += 1
                    continue
                md_rows.append(cells)
                i += 1
            add_markdown_table(doc, md_rows)
            continue
        # Figures: resolve relative to the source package; never leave broken links.
        image_match = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", stripped)
        if image_match:
            image_path = (root / image_match.group(2)).resolve()
            if not image_path.is_file():
                raise FileNotFoundError(f"Referenced manuscript figure is missing: {image_path}")
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(1)
            image_run = p.add_run()
            inline_shape = image_run.add_picture(str(image_path), width=Inches(6.0))
            # Word stores accessible alternative text in wp:docPr/@descr.
            # Use the exact Markdown alt text; never leave inserted figures unnamed.
            alt_text = image_match.group(1).strip() or image_path.stem.replace("_", " ")
            inline_shape._inline.docPr.set("descr", alt_text)
            inline_shape._inline.docPr.set("title", image_path.stem.replace("_", " "))
            if page_break_before_next:
                p.paragraph_format.page_break_before = True
                page_break_before_next = False
            i += 1
            continue
        # Top-level and nested headings.
        heading_match = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            text = heading_match.group(2)
            if level == 1 and first_heading:
                p = doc.add_paragraph(style="Title")
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.keep_with_next = True
                if page_break_before_next:
                    p.paragraph_format.page_break_before = True
                    page_break_before_next = False
                add_inline(p, text, base_size=17)
                first_heading = False
            else:
                style = {1: "Heading 1", 2: "Heading 2", 3: "Heading 3", 4: "Heading 3"}[level]
                p = doc.add_paragraph(style=style)
                p.paragraph_format.keep_with_next = True
                if page_break_before_next:
                    p.paragraph_format.page_break_before = True
                    page_break_before_next = False
                add_inline(p, text)
            i += 1
            continue
        # Horizontal rule.
        if stripped in ("---", "***", "___"):
            p = doc.add_paragraph()
            if page_break_before_next:
                p.paragraph_format.page_break_before = True
                page_break_before_next = False
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(4)
            ppr = p._p.get_or_add_pPr()
            p_bdr = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "4")
            bottom.set(qn("w:space"), "1")
            bottom.set(qn("w:color"), "B8C2CC")
            p_bdr.append(bottom)
            ppr.append(p_bdr)
            i += 1
            continue
        # Bullet or numbered lists.
        bullet_match = re.match(r"^[-*+]\s+(.+)$", stripped)
        number_match = re.match(r"^\d+[.)]\s+(.+)$", stripped)
        if bullet_match or number_match:
            text = (bullet_match or number_match).group(1)
            p = doc.add_paragraph(style="List Bullet" if bullet_match else "List Number")
            if page_break_before_next:
                p.paragraph_format.page_break_before = True
                page_break_before_next = False
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.05
            add_inline(p, text)
            i += 1
            continue
        # Caption paragraphs: keep with the following table or figure/text block.
        if stripped.startswith("**Table ") and stripped.endswith("**"):
            p = doc.add_paragraph()
            if page_break_before_next:
                p.paragraph_format.page_break_before = True
                page_break_before_next = False
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(5)
            p.paragraph_format.space_after = Pt(2)
            add_inline(p, stripped, base_size=8.1)
            i += 1
            continue
        if stripped.startswith("*Figure ") and stripped.endswith("*"):
            p = doc.add_paragraph()
            if page_break_before_next:
                p.paragraph_format.page_break_before = True
                page_break_before_next = False
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(5)
            p.paragraph_format.keep_together = True
            add_inline(p, stripped, base_size=8.1)
            i += 1
            continue
        # Metadata lines just below the main title are compact and centered.
        if first_heading is False and (stripped.startswith("**Manuscript version:**") or stripped.startswith("**Article type:**") or stripped.startswith("**Author:**") or stripped.startswith("**Authors:**") or stripped.startswith("**Affiliation:**") or stripped.startswith("**Affiliations:**") or stripped.startswith("**Corresponding author:**") or stripped.startswith("**Target journal:**")):
            p = doc.add_paragraph()
            if page_break_before_next:
                p.paragraph_format.page_break_before = True
                page_break_before_next = False
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(1)
            add_inline(p, stripped, base_size=8.5)
            i += 1
            continue
        # Ordinary paragraph / blockquote.
        text = stripped[2:].strip() if stripped.startswith("> ") else stripped
        p = doc.add_paragraph()
        if page_break_before_next:
            p.paragraph_format.page_break_before = True
            page_break_before_next = False
        p.paragraph_format.keep_together = False
        p.paragraph_format.widow_control = True
        add_inline(p, text)
        i += 1
    if page_break_before_next:
        p = doc.add_paragraph()
        p.paragraph_format.page_break_before = True

    output_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output_docx)


def run(cmd: list[str], cwd: Path | None = None):
    print("$", " ".join(str(x) for x in cmd))
    subprocess.run(cmd, check=True, cwd=cwd)


def convert_to_pdf(docx: Path, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="lo_profile_paper_") as profile:
        run([
            "soffice", "-env:UserInstallation=" + Path(profile).as_uri(), "--headless",
            "--convert-to", "pdf", "--outdir", str(output_dir), str(docx)
        ])
    pdf = output_dir / (docx.stem + ".pdf")
    if not pdf.exists() or pdf.stat().st_size < 10_000:
        raise RuntimeError(f"PDF conversion failed or produced a suspiciously small file: {pdf}")
    return pdf


def zip_package(root: Path, out: Path):
    include = [
        "MANUSCRIPT_SUBMISSION_V1.0.md", "SUPPLEMENTARY_INFORMATION_V1.0.md",
        "README_SUBMISSION.md", "PAPER_SUBMISSION_V1.0_INDEX.md",
        "COVER_LETTER_TEMPLATE_V1.0.md",
        "AUTHOR_FINALIZATION_CHECKLIST_V1.0.md", "requirements-paper.txt",
        "references.bib", "reproduce_results.py",
        "build_figures.py", "build_paper_assets.py", "validate_submission_package.py",
        "data", "figures", "manifests", "source_artifacts", "submission_assets", "qa"
    ]
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=8) as z:
        for rel in include:
            p = root / rel
            if not p.exists():
                continue
            if p.is_file():
                z.write(p, p.relative_to(root))
            else:
                for item in p.rglob("*"):
                    if item.is_file() and item.name != "contact_sheet.png" and item.resolve() != out.resolve():
                        z.write(item, item.relative_to(root))
    with zipfile.ZipFile(out) as z:
        bad = z.testzip()
        if bad:
            raise RuntimeError(f"ZIP CRC validation failed: {bad}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    root = args.root.resolve()
    assets = root / "submission_assets"
    qa = root / "qa"
    assets.mkdir(exist_ok=True)
    qa.mkdir(exist_ok=True)

    run(["python", str(root / "reproduce_results.py"),
         "--artifacts-root", str(root / "source_artifacts"),
         "--output-dir", str(root / "data")])
    run(["python", str(root / "build_figures.py"),
         "--data-dir", str(root / "data"), "--output-dir", str(root / "figures")])

    manuscript_docx = assets / "Paper_Manuscript_V1.0.docx"
    supplement_docx = assets / "Paper_Supplementary_Information_V1.0.docx"
    markdown_to_docx(root / "MANUSCRIPT_SUBMISSION_V1.0.md", manuscript_docx, root,
                     "Protocol Sensitivity and Event-Level Reliability in Industrial Telemetry")
    markdown_to_docx(root / "SUPPLEMENTARY_INFORMATION_V1.0.md", supplement_docx, root,
                     "Supplementary Information")

    manuscript_pdf = convert_to_pdf(manuscript_docx, assets)
    supplement_pdf = convert_to_pdf(supplement_docx, assets)

    import fitz
    mdoc = fitz.open(manuscript_pdf)
    sdoc = fitz.open(supplement_pdf)
    for label, document in (("manuscript", mdoc), ("supplementary", sdoc)):
        if any(not page.get_text().strip() for page in document):
            raise RuntimeError(f"At least one {label} PDF page has no extractable text")

    manuscript_alt_count = sum(1 for shape in Document(manuscript_docx).inline_shapes if (shape._inline.docPr.get("descr") or "").strip())
    supplement_alt_count = sum(1 for shape in Document(supplement_docx).inline_shapes if (shape._inline.docPr.get("descr") or "").strip())
    if manuscript_alt_count != 5:
        raise RuntimeError(f"Expected alt text for all five main manuscript figures; found {manuscript_alt_count}")
    if supplement_alt_count != 0:
        raise RuntimeError(f"Unexpected embedded figures in supplementary information: {supplement_alt_count}")

    qa_summary = {
        "status": "BUILT_PENDING_VISUAL_QA",
        "manuscript_words": len(re.findall(r"\b[\w.-]+\b", (root / "MANUSCRIPT_SUBMISSION_V1.0.md").read_text(encoding="utf-8"))),
        "supplementary_words": len(re.findall(r"\b[\w.-]+\b", (root / "SUPPLEMENTARY_INFORMATION_V1.0.md").read_text(encoding="utf-8"))),
        "figure_png_count": len(list((root / "figures").glob("Figure_*.png"))),
        "figure_svg_count": len(list((root / "figures").glob("Figure_*.svg"))),
        "manuscript_figure_alt_text_count": sum(1 for shape in Document(manuscript_docx).inline_shapes if (shape._inline.docPr.get("descr") or "").strip()),
        "supplementary_figure_alt_text_count": sum(1 for shape in Document(supplement_docx).inline_shapes if (shape._inline.docPr.get("descr") or "").strip()),
        "derived_csv_count": len(list((root / "data").glob("*.csv"))),
        "manuscript_pdf_pages": len(mdoc),
        "supplementary_pdf_pages": len(sdoc),
        "deliverables": [manuscript_docx.name, manuscript_pdf.name, supplement_docx.name, supplement_pdf.name],
    }
    (qa / "build_qa.json").write_text(json.dumps(qa_summary, indent=2), encoding="utf-8")
    package_zip = assets / "Paper_Submission_Bundle_V1.0.zip"
    if package_zip.exists():
        package_zip.unlink()
    zip_package(root, package_zip)
    print(json.dumps({**qa_summary, "zip": str(package_zip), "zip_bytes": package_zip.stat().st_size}, indent=2))


if __name__ == "__main__":
    main()
