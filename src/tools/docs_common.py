# -*- coding: utf-8 -*-
"""Word 文档排版公共函数。"""
from __future__ import annotations

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

INK = RGBColor(0x1B, 0x1F, 0x1E)
GRAY = RGBColor(0x5B, 0x66, 0x63)
ACCENT = RGBColor(0xAA, 0x34, 0x2A)


def base_document() -> Document:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.6)
    sec.right_margin = Cm(2.6)
    sec.top_margin = Cm(2.4)
    sec.bottom_margin = Cm(2.3)
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(10.5)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    pf = style.paragraph_format
    pf.line_spacing = 1.45
    pf.space_after = Pt(4)
    return doc


def cn(run, font="宋体", size=10.5, bold=False, color=None):
    run.font.name = "Times New Roman"
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), font)
    run.font.size = Pt(size)
    run.bold = bold
    if color is not None:
        run.font.color.rgb = color


def p(doc, text="", size=10.5, font="宋体", bold=False, color=None,
      indent=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=4, line=1.45):
    par = doc.add_paragraph()
    par.paragraph_format.first_line_indent = Cm(0.74) if indent else Cm(0)
    par.paragraph_format.space_after = Pt(space_after)
    par.paragraph_format.line_spacing = line
    par.alignment = align
    run = par.add_run(text)
    cn(run, font, size, bold, color)
    return par


def h(doc, text, level=1, page_break_before=False):
    par = doc.add_paragraph()
    if page_break_before:
        par.paragraph_format.page_break_before = True
    sizes = {0: 26, 1: 16, 2: 13, 3: 11.5}
    par.paragraph_format.space_before = Pt({0: 0, 1: 14, 2: 10, 3: 8}[level])
    par.paragraph_format.space_after = Pt({0: 10, 1: 8, 2: 5, 3: 4}[level])
    par.paragraph_format.keep_with_next = True
    run = par.add_run(text)
    cn(run, "黑体", sizes[level], bold=(level <= 2), color=INK)
    if level == 1:
        pPr = par._p.get_or_add_pPr()
        borders = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "8")
        bottom.set(qn("w:space"), "4")
        bottom.set(qn("w:color"), "AA342A")
        borders.append(bottom)
        pPr.append(borders)
    return par


def shade(cell, hex_color: str):
    tcPr = cell._tc.get_or_add_tcPr()
    el = OxmlElement("w:shd")
    el.set(qn("w:val"), "clear")
    el.set(qn("w:color"), "auto")
    el.set(qn("w:fill"), hex_color)
    tcPr.append(el)


def table(doc, rows, widths=None, header=True, size=9, caption=None, align_center=True):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    t.alignment = 1
    t.autofit = False
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
    if header:
        trPr = t.rows[0]._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:tblHeader"))
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.text = ""
            par = cell.paragraphs[0]
            par.paragraph_format.space_after = Pt(1)
            par.paragraph_format.line_spacing = 1.15
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER if (i == 0 or align_center) else WD_ALIGN_PARAGRAPH.LEFT
            run = par.add_run(str(val))
            cn(run, "黑体" if i == 0 else "宋体", size, bold=(i == 0))
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if i == 0 and header:
                shade(cell, "2B5668")
                run.font.color.rgb = RGBColor(0xF4, 0xEF, 0xE4)
            elif i % 2 == 0:
                shade(cell, "F2EEE3")
            if widths:
                cell.width = Cm(widths[j])
    if caption:
        cap(doc, caption)
    return t


def cap(doc, text):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(2)
    par.paragraph_format.space_after = Pt(8)
    run = par.add_run(text)
    cn(run, "宋体", 8.5, color=GRAY)


def pic(doc, path, width_cm, caption=None):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(4)
    par.paragraph_format.space_after = Pt(2)
    par.add_run().add_picture(path, width=Cm(width_cm))
    if caption:
        cap(doc, caption)


def bullet(doc, text, size=10.5):
    par = doc.add_paragraph()
    par.paragraph_format.left_indent = Cm(0.9)
    par.paragraph_format.first_line_indent = Cm(-0.45)
    par.paragraph_format.space_after = Pt(2)
    par.paragraph_format.line_spacing = 1.4
    run = par.add_run("· ")
    cn(run, "宋体", size, color=ACCENT, bold=True)
    run2 = par.add_run(text)
    cn(run2, "宋体", size)
    return par


def code_block(doc, text, size=8.5):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    cell = t.cell(0, 0)
    shade(cell, "F4F1E8")
    cell.text = ""
    for i, line in enumerate(text.split("\n")):
        par = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        par.paragraph_format.space_after = Pt(0)
        par.paragraph_format.line_spacing = 1.05
        run = par.add_run(line)
        run.font.name = "Consolas"
        run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")
        run.font.size = Pt(size)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def header_footer(doc, header_text):
    sec = doc.sections[0]
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = hp.add_run(header_text)
    cn(run, "宋体", 8.5, color=GRAY)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = fp.add_run("— ")
    cn(r1, "宋体", 9, color=GRAY)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "1"
    r.append(t)
    fld.append(r)
    fp._p.append(fld)
    r2 = fp.add_run(" —")
    cn(r2, "宋体", 9, color=GRAY)


def hr(doc):
    par = doc.add_paragraph()
    pPr = par._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "C9C2B0")
    borders.append(bottom)
    pPr.append(borders)
