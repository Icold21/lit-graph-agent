"""Build the KP3 final report (DOCX + PDF) from Markdown.

Reuses the Markdown renderer from the handbook builder so tables, formulas,
code blocks and images keep the same visual language.

Run from the repository root::

    python docs/kp3/make_report_pdf.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
ROOT = DOCS.parent
sys.path.insert(0, str(DOCS))

import make_handbook_pdf as hb  # noqa: E402

REPORT = HERE / "KP3_REPORT.md"
DOCX = HERE / "KP3_REPORT.docx"
PDF = HERE / "KP3_REPORT.pdf"


def add_cover(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = hb.Cm(21)
    section.page_height = hb.Cm(29.7)
    section.top_margin = hb.Cm(2.0)
    section.bottom_margin = hb.Cm(2.0)
    section.left_margin = hb.Cm(2.2)
    section.right_margin = hb.Cm(2.2)
    section.different_first_page_header_footer = True

    for _ in range(4):
        doc.add_paragraph()

    label = doc.add_paragraph()
    run = label.add_run("ИТОГОВЫЙ ОТЧЁТ · КП3")
    run.font.name = hb.HEAD_FONT
    run.font.size = Pt(11)
    run.font.bold = True
    run.font.color.rgb = hb.TEAL

    title = doc.add_paragraph()
    run = title.add_run("LitGraphAgent")
    run.font.name = hb.HEAD_FONT
    run.font.size = Pt(42)
    run.font.bold = True
    run.font.color.rgb = hb.INK

    subtitle = doc.add_paragraph()
    run = subtitle.add_run(
        "Автономный агент для сбора и фильтрации научной литературы\n"
        "и построения графов знаний в Obsidian"
    )
    run.font.name = hb.HEAD_FONT
    run.font.size = Pt(17)
    run.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    line = doc.add_paragraph()
    run = line.add_run("─" * 58)
    run.font.color.rgb = hb.TEAL
    run.font.size = Pt(11)

    intro = doc.add_paragraph()
    run = intro.add_run(
        "Дорожная карта и её статус · что реализовано · архитектура\n"
        "метрики и воспроизводимость · риски и отклонения · вклад участников"
    )
    run.font.size = Pt(11.5)
    run.font.color.rgb = hb.MUTED
    intro.paragraph_format.space_after = Pt(26)

    box = doc.add_table(rows=1, cols=1)
    cell = box.cell(0, 0)
    hb.shade(cell, hb.PALE)
    hb.set_cell_margins(cell, top=170, bottom=170, left=220, right=220)
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.space_after = Pt(0)
    run = paragraph.add_run(
        "Команда №9 AI-RIdium  |  15 декабря 2026\n"
        "github.com/Icold21/LitGraphAgent  |  MIT License\n"
        "Защита: 15 декабря 2026 · 5 минут доклада + 1 минута вопросов"
    )
    run.font.size = Pt(10)
    run.font.color.rgb = hb.INK

    for _ in range(5):
        doc.add_paragraph()
    note = doc.add_paragraph()
    run = note.add_run(
        "Документ фиксирует не только результат, но и границы его применимости:\n"
        "что измерено, чем подтверждено, что осталось за рамками КП3."
    )
    run.font.size = Pt(9.5)
    run.font.color.rgb = hb.MUTED
    run.italic = True
    doc.add_page_break()


def add_header_footer(doc: Document) -> None:
    section = doc.sections[0]
    paragraph = section.header.paragraphs[0]
    run = paragraph.add_run("LitGraphAgent · итоговый отчёт КП3 · декабрь 2026")
    run.font.name = hb.FONT
    run.font.size = Pt(8)
    run.font.color.rgb = hb.MUTED
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hb.add_page_number(section.footer.paragraphs[0])


def build() -> tuple[Path, Path]:
    doc = Document()
    hb.configure_styles(doc)
    add_cover(doc)
    add_header_footer(doc)
    hb.parse_markdown(doc, REPORT, first_h1=True)

    doc.core_properties.title = "LitGraphAgent — итоговый отчёт КП3"
    doc.core_properties.author = "AI-RIdium"
    doc.core_properties.subject = "Дорожная карта, архитектура, метрики и вклад участников"
    doc.save(DOCX)

    soffice = Path(r"C:\Program Files\LibreOffice\program\soffice.exe")
    subprocess.run(
        [str(soffice), "--headless", "--convert-to", "pdf", "--outdir", str(HERE), str(DOCX)],
        check=True,
    )
    return DOCX, PDF


if __name__ == "__main__":
    docx_path, pdf_path = build()
    print(f"Wrote {docx_path}")
    print(f"Wrote {pdf_path}")
