"""Render the document model to DOCX."""

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

from model import DOC

BODY = "Times New Roman"
MONO = "Consolas"
MATH = "Cambria Math"
INK = RGBColor(0x1B, 0x1F, 0x24)
NAVY = RGBColor(0x17, 0x32, 0x4D)
GREY = RGBColor(0x5A, 0x6B, 0x7B)
TEXT_W = 15.92  # cm


# --------------------------------------------------------------------------
# low-level helpers
# --------------------------------------------------------------------------

def _font(run, size=12, bold=False, italic=False, color=INK, name=BODY):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), name)


def inline(paragraph, text, size=12, color=INK, base_bold=False):
    """Render **bold** and `mono` spans."""
    for token in re.split(r"(\*\*.*?\*\*|`[^`]*`)", text):
        if not token:
            continue
        if token.startswith("**") and token.endswith("**") and len(token) > 4:
            _font(paragraph.add_run(token[2:-2]), size=size, bold=True, color=color)
        elif token.startswith("`") and token.endswith("`") and len(token) > 2:
            _font(paragraph.add_run(token[1:-1]), size=size - 1.2, name=MONO,
                  color=color, bold=base_bold)
        else:
            _font(paragraph.add_run(token), size=size, bold=base_bold, color=color)


def shade_par(paragraph, fill="F4F6F8"):
    ppr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    ppr.append(shd)


def shade_cell(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def table_borders(table, color="C9D3DD"):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        if edge in ("left", "right", "insideV"):
            el.set(qn("w:val"), "nil")
        else:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "4")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        borders.append(el)
    tbl_pr.insert_element_before(
        borders, "w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook",
        "w:tblCaption", "w:tblDescription")


def cant_split(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    trpr.append(el)


def add_field(paragraph, instr):
    r1 = paragraph.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    r1._r.append(b)

    r2 = paragraph.add_run()
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr
    r2._r.append(it)

    r3 = paragraph.add_run()
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate")
    r3._r.append(s)

    paragraph.add_run("1")

    r5 = paragraph.add_run()
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    r5._r.append(e)


def page_numbering(section, fmt, start=1):
    sect_pr = section._sectPr
    pg = sect_pr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        sect_pr.append(pg)
    pg.set(qn("w:fmt"), fmt)
    pg.set(qn("w:start"), str(start))


def header_footer(section, header_text=None):
    section.footer.is_linked_to_previous = False
    section.header.is_linked_to_previous = False
    fp = section.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(fp, "PAGE")
    for r in fp.runs:
        _font(r, size=10)

    hp = section.header.paragraphs[0]
    hp.paragraph_format.tab_stops.clear_all()
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(TEXT_W), WD_TAB_ALIGNMENT.RIGHT)
    if header_text:
        _font(hp.add_run(header_text.upper()), size=8.5, color=GREY)
        _font(hp.add_run("   \u00b7   "), size=8.5, color=GREY)
        _font(hp.add_run("Technical Report"), size=8.5, color=GREY)


# --------------------------------------------------------------------------
# document setup
# --------------------------------------------------------------------------

def setup():
    doc = Document()
    s = doc.sections[0]
    s.page_width = Cm(21)
    s.page_height = Cm(29.7)
    for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(s, m, Cm(2.54))
    s.header_distance = Cm(1.2)
    s.footer_distance = Cm(1.0)
    s.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    normal.font.name = BODY
    normal.font.size = Pt(11)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name, size in (("Heading 1", 18), ("Heading 2", 14), ("Heading 3", 12)):
        st = doc.styles[name]
        st.font.name = BODY
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = NAVY
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.line_spacing = 1.15

    settings = doc.settings.element
    uf = OxmlElement("w:updateFields")
    uf.set(qn("w:val"), "true")
    settings.append(uf)
    return doc


# --------------------------------------------------------------------------
# front matter
# --------------------------------------------------------------------------

def cover(doc, kw):
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(p.add_run(kw["institution"]), size=16, bold=True, color=NAVY)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(p.add_run(kw["department"]), size=12, color=GREY)

    for _ in range(3):
        doc.add_paragraph()

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(p.add_run(kw["title"]), size=26, bold=True, color=NAVY)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    _font(p.add_run(kw["subtitle"]), size=13, italic=True, color=INK)

    for _ in range(3):
        doc.add_paragraph()

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(p.add_run("A technical report submitted in partial fulfilment of the "
                    "requirements for the degree of"), size=11, color=INK)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(p.add_run(kw["degree"]), size=12, bold=True, color=NAVY)

    for _ in range(3):
        doc.add_paragraph()

    for label, value in (("Submitted by", kw["author"]),
                         ("Roll number", kw["roll"]),
                         ("Supervisor", kw["supervisor"])):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        _font(p.add_run(f"{label}: "), size=11, color=GREY)
        _font(p.add_run(value), size=11, bold=True, color=INK)

    for _ in range(2):
        doc.add_paragraph()

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(p.add_run(kw["year"]), size=13, bold=True, color=NAVY)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(p.add_run(kw["draft"]), size=9, italic=True, color=GREY)


def front_page(doc, kw):
    doc.add_page_break()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(24)
    p.paragraph_format.space_after = Pt(18)
    _font(p.add_run(kw["title"].upper()), size=16, bold=True, color=NAVY)

    for text in kw["body"]:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        inline(p, text, size=12)

    for _ in range(2):
        doc.add_paragraph()

    sigs = kw.get("signatures") or []
    if sigs:
        table = doc.add_table(rows=2, cols=len(sigs))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True
        for i, (name, role) in enumerate(sigs):
            top = table.cell(0, i).paragraphs[0]
            top.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _font(top.add_run("____________________"), size=10, color=GREY)
            low = table.cell(1, i).paragraphs[0]
            low.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _font(low.add_run(name), size=9.5, bold=True)
            low.add_run().add_break()
            _font(low.add_run(role), size=9, italic=True, color=GREY)


def text_page(doc, kw):
    doc.add_page_break()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(14)
    _font(p.add_run(kw["title"].upper()), size=16, bold=True, color=NAVY)
    for text in kw["body"]:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        inline(p, text, size=12)


def toc_page(doc):
    doc.add_page_break()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    _font(p.add_run("TABLE OF CONTENTS"), size=16, bold=True, color=NAVY)

    p = doc.add_paragraph()
    add_field_paragraph = p
    run = add_field_paragraph.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve")
    it.text = 'TOC \\o "1-2" \\h \\z \\u'
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = "The table of contents is generated by Word. Select it and press F9 to update."
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    for el in (b, it, s, t, e):
        run._r.append(el)
    _font(run, size=10, italic=True, color=GREY)


def list_page(doc, title, items):
    doc.add_page_break()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    _font(p.add_run(title), size=16, bold=True, color=NAVY)
    for label, caption in items:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.6)
        p.paragraph_format.first_line_indent = Cm(-0.6)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        _font(p.add_run(f"{label}   "), size=9.5, bold=True, color=NAVY)
        _font(p.add_run(caption), size=9.5, color=INK)


from refs import ABBREVIATIONS  # noqa: E402


def abbrev_page(doc):
    doc.add_page_break()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    _font(p.add_run("ABBREVIATIONS AND SYMBOLS"), size=16, bold=True, color=NAVY)
    table = doc.add_table(rows=0, cols=2)
    table_borders(table)
    for a, b in ABBREVIATIONS:
        cells = table.add_row().cells
        _font(cells[0].paragraphs[0].add_run(a), size=10, bold=True, color=NAVY)
        _font(cells[1].paragraphs[0].add_run(b), size=10)
    for row in table.rows:
        cant_split(row)


# --------------------------------------------------------------------------
# body
# --------------------------------------------------------------------------

def chapter_heading(doc, number, title):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    _font(p.add_run(f"CHAPTER {number}"), size=18, bold=True, color=NAVY)

    h = doc.add_heading(level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h.paragraph_format.space_before = Pt(0)
    h.paragraph_format.space_after = Pt(14)
    _font(h.add_run(title), size=18, bold=True, color=NAVY)


def appendix_heading(doc, letter, title):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    _font(p.add_run(f"APPENDIX {letter}"), size=18, bold=True, color=NAVY)
    h = doc.add_heading(level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h.paragraph_format.space_before = Pt(0)
    h.paragraph_format.space_after = Pt(14)
    _font(h.add_run(title), size=18, bold=True, color=NAVY)


def section_heading(doc, text):
    h = doc.add_heading(level=2)
    h.paragraph_format.space_before = Pt(12)
    h.paragraph_format.space_after = Pt(4)
    _font(h.add_run(text), size=14, bold=True, color=NAVY)


def subsection_heading(doc, text):
    h = doc.add_heading(level=3)
    h.paragraph_format.space_before = Pt(8)
    h.paragraph_format.space_after = Pt(3)
    _font(h.add_run(text), size=12, bold=True, color=NAVY)


def body_paragraph(doc, text, first=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0 if first else 1.0)
    inline(p, text, size=11)


def bullet_paragraph(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(4)
    inline(p, text, size=11)


def numbered_paragraph(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Cm(1.0)
    p.paragraph_format.first_line_indent = Cm(-0.7)
    p.paragraph_format.space_after = Pt(3)
    inline(p, text, size=11)


def _scripted_runs(paragraph, text, size=11.5):
    """Add text as runs, honouring _{sub} and ^{sup} markers."""
    pattern = re.compile(r"([_^])\{([^}]*)\}")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            _font(paragraph.add_run(text[pos:m.start()]), size=size,
                  name=MATH, color=NAVY)
        run = paragraph.add_run(m.group(2))
        if m.group(1) == "_":
            run.font.subscript = True
        else:
            run.font.superscript = True
        _font(run, size=size, name=MATH, color=NAVY)
        pos = m.end()
    if pos < len(text):
        _font(paragraph.add_run(text[pos:]), size=size, name=MATH, color=NAVY)


def equation(doc, text, number):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.tab_stops.add_tab_stop(Cm(TEXT_W / 2), WD_TAB_ALIGNMENT.CENTER)
    p.paragraph_format.tab_stops.add_tab_stop(Cm(TEXT_W), WD_TAB_ALIGNMENT.RIGHT)
    _font(p.add_run("\t"), size=11)
    _scripted_runs(p, text)
    _font(p.add_run(f"\t({number})"), size=10.5, color=INK)


def add_table(doc, caption, headers, rows, aligns, size, widths):
    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_before = Pt(8)
    cp.paragraph_format.space_after = Pt(3)
    cp.paragraph_format.first_line_indent = Cm(0)
    cp.paragraph_format.keep_with_next = True
    _font(cp.add_run(caption), size=9.5, italic=True)

    if widths:
        total = sum(widths)
        cols = [TEXT_W * w / total for w in widths]
    else:
        cols = [TEXT_W / len(headers)] * len(headers)

    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table_borders(table)

    amap = {"l": WD_ALIGN_PARAGRAPH.LEFT, "r": WD_ALIGN_PARAGRAPH.RIGHT,
            "c": WD_ALIGN_PARAGRAPH.CENTER}

    for i, head in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.width = Cm(cols[i])
        p = cell.paragraphs[0]
        p.alignment = amap[aligns[i]]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
        _font(p.add_run(head), size=size, bold=True, color=NAVY)
        shade_cell(cell, "E8EEF3")
    cant_split(table.rows[0])

    for row in rows:
        cells = table.add_row().cells
        cant_split(table.rows[-1])
        for i, value in enumerate(row):
            cells[i].width = Cm(cols[i])
            p = cells[i].paragraphs[0]
            p.alignment = amap[aligns[i]]
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(1.5)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.keep_with_next = True
            inline(p, str(value), size=size)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = Pt(4)


def add_cards(doc, items, per_row=3):
    """Metric cards: shaded cells with a large value and a short label."""
    for start in range(0, len(items), per_row):
        chunk = items[start:start + per_row]
        table = doc.add_table(rows=1, cols=len(chunk))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        table_borders(table, color="D5DEE7")
        row = table.rows[0]
        cant_split(row)
        for cell, (value, label, sub) in zip(row.cells, chunk):
            cell.width = Cm(TEXT_W / len(chunk))
            shade_cell(cell, "EEF3F7")
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(7)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            _font(p.add_run(str(value)), size=20, bold=True, color=NAVY)
            q = cell.add_paragraph()
            q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            q.paragraph_format.space_before = Pt(2)
            q.paragraph_format.space_after = Pt(0)
            q.paragraph_format.line_spacing = 1.0
            _font(q.add_run(label), size=8.5, bold=True, color=INK)
            if sub:
                r = cell.add_paragraph()
                r.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r.paragraph_format.space_before = Pt(1)
                r.paragraph_format.space_after = Pt(7)
                r.paragraph_format.line_spacing = 1.0
                _font(r.add_run(sub), size=7.5, italic=True, color=GREY)
        sp = doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(0)
        sp.paragraph_format.line_spacing = Pt(4)


def add_figure(doc, path, caption, width):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Inches(min(width, 5.6)))

    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_after = Pt(8)
    cp.paragraph_format.first_line_indent = Cm(0)
    _font(cp.add_run(caption), size=9.5, italic=True)


def note_block(doc, label, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.right_indent = Cm(0.5)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    shade_par(p, "F4F6F8")
    _font(p.add_run(f"{label}. "), size=9.5, bold=True, color=NAVY)
    _font(p.add_run(text), size=9.5, italic=True, color=INK)


def placeholder_block(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.right_indent = Cm(0.5)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    shade_par(p, "FFF4D6")
    _font(p.add_run("[PLACEHOLDER] "), size=9.5, bold=True, color=RGBColor(0x8A, 0x5A, 0x00))
    _font(p.add_run(text), size=9.5, italic=True)


def render_references(doc):
    doc.add_page_break()
    h = doc.add_heading(level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h.paragraph_format.space_after = Pt(14)
    _font(h.add_run("REFERENCES"), size=16, bold=True, color=NAVY)

    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    _font(p.add_run("All references were checked against a publisher, DOI or "
                    "preprint record in December 2026. Reference [3] is a "
                    "withdrawn preprint and is marked accordingly."),
          size=9.5, italic=True, color=GREY)

    for _, num, ref in [b for b in DOC if b[0] == "reference"]:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        _font(p.add_run(f"[{num}]  "), size=9.5, bold=True, color=NAVY)
        _font(p.add_run(ref), size=9.5)


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def build(out_path: Path):
    doc = setup()

    # --- cover (section 1) ---
    cover_block = next(b for b in DOC if b[0] == "front" and b[1] == "cover")
    cover(doc, cover_block[2])

    # --- front matter (section 2) ---
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec2.different_first_page_header_footer = False
    page_numbering(sec2, "lowerRoman", 1)
    header_footer(sec2, "Intelligent Proctoring Detection Framework")

    for block in DOC:
        if block[0] != "front":
            continue
        if block[1] == "page":
            front_page(doc, block[2])
        elif block[1] == "abstract":
            text_page(doc, block[2])
        elif block[1] == "execsum":
            text_page(doc, block[2])

    toc_page(doc)

    figures = [(b[2].split(":")[0], b[2].split(":", 1)[1].strip())
               for b in DOC if b[0] == "figure"]
    tables = [(b[1].split(":")[0], b[1].split(":", 1)[1].strip())
              for b in DOC if b[0] == "table"]
    list_page(doc, "LIST OF FIGURES", figures)
    list_page(doc, "LIST OF TABLES", tables)
    abbrev_page(doc)

    # --- body (section 3) ---
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec3.different_first_page_header_footer = False
    page_numbering(sec3, "decimal", 1)
    header_footer(sec3, "Intelligent Proctoring Detection Framework")

    first_after_heading = False
    for block in DOC:
        kind = block[0]
        if kind == "front":
            continue
        if kind == "chapter":
            chapter_heading(doc, block[1], block[2])
            first_after_heading = True
        elif kind == "appendix":
            appendix_heading(doc, block[1], block[2])
            first_after_heading = True
        elif kind == "section":
            section_heading(doc, block[1])
            first_after_heading = True
        elif kind == "subsection":
            subsection_heading(doc, block[1])
            first_after_heading = True
        elif kind in ("p", "p0"):
            body_paragraph(doc, block[1], first=first_after_heading)
            first_after_heading = False
        elif kind == "bullet":
            bullet_paragraph(doc, block[1])
            first_after_heading = False
        elif kind == "numbered":
            numbered_paragraph(doc, block[1])
            first_after_heading = False
        elif kind == "eq":
            equation(doc, block[1], block[2])
            first_after_heading = False
        elif kind == "table":
            add_table(doc, block[1], block[2], block[3], block[4], block[5], block[6])
            first_after_heading = True
        elif kind == "cards":
            add_cards(doc, block[1], block[2])
            first_after_heading = True
        elif kind == "figure":
            add_figure(doc, block[1], block[2], block[3])
            first_after_heading = True
        elif kind == "note":
            note_block(doc, block[1], block[2])
        elif kind == "placeholder":
            placeholder_block(doc, block[1])
        elif kind == "pagebreak":
            doc.add_page_break()
        elif kind == "references":
            render_references(doc)

    doc.save(out_path)
    return out_path


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "Intelligent-Proctoring-Technical-Report.docx"
    build(out)
    print("wrote", out)
