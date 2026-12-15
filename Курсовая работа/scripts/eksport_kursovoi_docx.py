import os
import re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MD_PATH = os.path.join(BASE_DIR, "docs", "COURSEWORK_TEXT.md")
DOCX_PATH = os.path.join(BASE_DIR, "docs", "COURSEWORK_VEYRA.docx")

MAJOR_HEADINGS = (
    "СОДЕРЖАНИЕ",
    "ВВЕДЕНИЕ",
    "З А Д А Н И Е",
    "ЛИСТ НОРМОКОНТРОЛЕРА",
    "ЗАКЛЮЧЕНИЕ",
    "СПИСОК ЛИТЕРАТУРЫ",
)


def is_chapter_heading(line: str) -> bool:
    return bool(re.match(r"^[1-6]\.\s+[А-ЯЁA-Z0-9«»\"/.,\-\s]+$", line))


def is_subchapter_heading(line: str) -> bool:
    return bool(re.match(r"^[1-6]\.[1-9]\.\s+.+$", line))


def add_formatted_runs(paragraph, text: str, font_size: int = 14, base_bold: bool = False):
    """Parse **bold** and `code` inline markdown into docx runs."""
    tokens = re.split(r"(\*\*.*?\*\*|`[^`]+`)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            r = paragraph.add_run(tok[2:-2])
            r.bold = True
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)
        elif tok.startswith("`") and tok.endswith("`"):
            r = paragraph.add_run(tok[1:-1])
            r.bold = base_bold
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)
        else:
            r = paragraph.add_run(tok)
            r.bold = base_bold
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)


def add_plain_table(doc: Document, rows: list[list[str]]):
    if not rows:
        return
    num_cols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=num_cols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for r_idx, row in enumerate(rows):
        for c_idx in range(num_cols):
            cell_text = row[c_idx] if c_idx < len(row) else ""
            cell = table.cell(r_idx, c_idx)
            # Explicitly no shading/fill
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.first_line_indent = Cm(0)
            is_header = r_idx == 0
            add_formatted_runs(p, cell_text, font_size=12, base_bold=is_header)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(6)


def build_docx():
    with open(MD_PATH, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()

    doc = Document()

    # Page setup: A4, GOST-style margins
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(1.5)

    # Default Normal style
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(14)
    normal_style.font.color.rgb = RGBColor(0, 0, 0)

    # Find where СОДЕРЖАНИЕ starts to keep title page compact
    toc_index = next((i for i, l in enumerate(lines) if l.strip() == "СОДЕРЖАНИЕ"), 0)

    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()

        # Title page lines (before СОДЕРЖАНИЕ)
        if i < toc_index:
            if line:
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(3)
                p.paragraph_format.line_spacing = 1.15
                if any(k in line for k in ("МИНОБРНАУКИ", "федеральное", "образовательное", "«Казанский", "(ФГБОУ", "КУРСОВАЯ РАБОТА", "Казань, 2026")):
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                is_bold = line in ("МИНОБРНАУКИ РОССИИ", "КУРСОВАЯ РАБОТА")
                add_formatted_runs(p, line, font_size=13, base_bold=is_bold)
            i += 1
            continue

        if not line or line == "---":
            i += 1
            continue

        # Fenced code block (Листинг)
        if line.startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            table = doc.add_table(rows=1, cols=1)
            table.style = "Table Grid"
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            cell = table.cell(0, 0)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.05
            p.paragraph_format.first_line_indent = Cm(0)
            r = p.add_run("\n".join(code_lines))
            r.font.name = "Courier New"
            r.font.size = Pt(10)
            spacer = doc.add_paragraph()
            spacer.paragraph_format.space_before = Pt(0)
            spacer.paragraph_format.space_after = Pt(6)
            continue

        # Markdown table block
        if line.startswith("|") and line.endswith("|"):
            table_rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tline = lines[i].strip()
                tline_safe = tline.replace(r"\|", "\x00")
                cells = [c.strip().replace("\x00", "|") for c in tline_safe.strip("|").split("|")]
                # Skip markdown separator row like | --- | --- |, keep empty rows (e.g. Лист нормоконтролера)
                is_separator = any(c for c in cells) and all(
                    (re.match(r"^:?-{2,}:?$", c) or c == "") for c in cells
                )
                if not is_separator:
                    table_rows.append(cells)
                i += 1
            add_plain_table(doc, table_rows)
            continue

        # Major headings -> page break before
        if line in MAJOR_HEADINGS or is_chapter_heading(line):
            doc.add_page_break()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if line in MAJOR_HEADINGS else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(12)
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, line, font_size=14, base_bold=True)
            i += 1
            continue

        # Subchapter headings
        if is_subchapter_heading(line):
            p = doc.add_paragraph()
            p.paragraph_format.first_line_indent = Cm(1.25)
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, line, font_size=14, base_bold=True)
            i += 1
            continue

        # Table and Listing captions: "Таблица X – ..." / "Листинг X – ..."
        if line.startswith("Таблица ") or line.startswith("Листинг "):
            p = doc.add_paragraph()
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, line, font_size=14, base_bold=False)
            i += 1
            continue

        # Normal body / list paragraph
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.5
        add_formatted_runs(p, line, font_size=14, base_bold=False)
        i += 1

    doc.save(DOCX_PATH)
    print(f"Saved DOCX: {DOCX_PATH} ({os.path.getsize(DOCX_PATH)} bytes)")


if __name__ == "__main__":
    build_docx()
