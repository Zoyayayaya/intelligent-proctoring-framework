"""Redesign the cover page and replace the declaration with an undertaking.

Operates on the personalised DOCX (the one with Adiba's details already filled in)
so that every other page is left byte-for-byte as it was.
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

NAVY = RGBColor(0x17, 0x32, 0x4D)
INK = RGBColor(0x1B, 0x1F, 0x24)
GREY = RGBColor(0x5A, 0x6B, 0x7B)
BODY = "Times New Roman"

NAME = "Adiba Ansari"
ROLL = "25MCT002"
COURSE = "M.Tech (Computational Mathematics), 3rd semester"
DEPT = "Department of Computational Mathematics"
FACULTY = "Faculty of Engineering and Technology"
UNIVERSITY = "Jamia Millia Islamia, New Delhi \u2013 110025"
SUPERVISOR = "Dr. Shahzad Alam"
PROJECT = "Intelligent Proctoring Avatar"
SUBTITLE = ("A Multimodal System for Behavioural Risk Assessment and "
            "Avatar-Based Feedback in Online Examinations")

PPR_SUCCESSORS = (
    "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap",
    "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN",
    "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
    "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
    "w:textDirection", "w:textAlignment", "w:textboxTightWrap",
    "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr",
    "w:pPrChange",
)
AFTER_SHD = tuple(x for x in PPR_SUCCESSORS if x != "w:shd")


def _run(p, text, size=11, bold=False, italic=False, color=INK, caps=False,
         spacing=None):
    r = p.add_run(text)
    r.font.name = BODY
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    r.font.color.rgb = color
    r.font.all_caps = caps
    if spacing:
        rPr = r._r.get_or_add_rPr()
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:val"), str(spacing))
        rPr.insert_element_before(sp, "w:w", "w:kern", "w:position", "w:sz",
                                  "w:szCs", "w:highlight", "w:u")
    return r


def _para_before(doc, anchor, align=WD_ALIGN_PARAGRAPH.CENTER, before=0,
                 after=0, line=1.0):
    p = doc.add_paragraph()
    anchor._p.addprevious(p._p)
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.first_line_indent = Cm(0)
    return p


def _shade(p, fill="EEF3F7"):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.insert_element_before(shd, *AFTER_SHD)


def _border(p, edges=("bottom",), color="17324D", sz=8, space=4):
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    for edge in edges:
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), str(space))
        el.set(qn("w:color"), color)
        pBdr.append(el)
    pPr.insert_element_before(pBdr, *PPR_SUCCESSORS)


def _rule(doc, anchor, width_cm=4.0, color="17324D", before=4, after=4):
    p = _para_before(doc, anchor, before=before, after=after)
    p.paragraph_format.left_indent = Cm(width_cm)
    p.paragraph_format.right_indent = Cm(width_cm)
    _border(p, ("bottom",), color=color, sz=8, space=1)
    return p


def _remove_between(doc, start_el, stop_el):
    """Remove body children strictly between two elements."""
    body = doc.element.body
    removing = False
    for child in list(body.iterchildren()):
        if child is start_el:
            removing = True
            continue
        if child is stop_el:
            break
        if removing:
            body.remove(child)


def _page_break_paragraph(doc, from_index):
    for p in doc.paragraphs[from_index:]:
        if p._p.findall(".//" + qn("w:br")):
            for br in p._p.findall(".//" + qn("w:br")):
                if br.get(qn("w:type")) == "page":
                    return p
    raise RuntimeError("page break not found")


def build_cover(doc, logo: Path):
    paras = doc.paragraphs
    first = paras[0]._p
    anchor = _page_break_paragraph(doc, 0)._p
    _remove_between(doc, first, anchor)
    doc.element.body.remove(first)
    # the anchor paragraph itself currently holds the old trailing blank text
    anchor_p = next(p for p in doc.paragraphs if p._p is anchor)

    def line(text, size=10, bold=False, italic=False, color=INK, caps=False,
             spacing=None, before=0, after=0, line=1.0):
        p = _para_before(doc, anchor_p, before=before, after=after, line=line)
        _run(p, text, size=size, bold=bold, italic=italic, color=color,
             caps=caps, spacing=spacing)
        return p

    line("", size=10, before=30)
    line("Minor Project Presentation", size=10.5, color=GREY, caps=True,
         spacing=60, after=2)
    line("on", size=9.5, italic=True, color=GREY, after=6)
    line(PROJECT, size=27, bold=True, color=NAVY, line=1.05, after=6)
    sub = _para_before(doc, anchor_p, before=0, after=2, line=1.2)
    _run(sub, "A Multimodal System for Behavioural Risk Assessment", size=10.5,
         italic=True, color=GREY)
    sub.runs[-1].add_break()
    _run(sub, "and Avatar-Based Feedback in Online Examinations", size=10.5,
         italic=True, color=GREY)
    _rule(doc, anchor_p, width_cm=5.2, before=10, after=8)

    # logo
    p = _para_before(doc, anchor_p, before=4, after=4)
    p.add_run().add_picture(str(logo), width=Cm(3.4))

    line(DEPT, size=10.5, before=8, after=0, line=1.1)
    line(FACULTY, size=10.5, after=0, line=1.1)
    line(UNIVERSITY, size=10.5, after=2, line=1.1)

    # supervisor band: one shaded block, label above the highlighted name
    band = _para_before(doc, anchor_p, before=24, after=10, line=1.1)
    band.paragraph_format.left_indent = Cm(3.2)
    band.paragraph_format.right_indent = Cm(3.2)
    band.paragraph_format.space_before = Pt(9)
    band.paragraph_format.space_after = Pt(11)
    _shade(band)
    _border(band, ("top", "bottom"), color="17324D", sz=6, space=5)
    r = _run(band, "Under the supervision of", size=9, color=GREY, caps=True,
             spacing=40)
    r.add_break()
    _run(band, SUPERVISOR, size=16, bold=True, color=NAVY)

    line("Presented by", size=9, color=GREY, caps=True, spacing=40, before=14,
         after=2)
    line(NAME, size=12.5, bold=True, color=INK, after=1)
    line(f"Course: {COURSE}", size=10, color=INK, after=0)
    line(f"Roll No.: {ROLL}", size=10, color=INK, after=0)

    line("December 2026", size=10, color=GREY, before=108)


def build_undertaking(doc):
    paras = doc.paragraphs
    heading = next(p for p in paras if p.text.strip() == "DECLARATION")
    anchor = _page_break_paragraph(doc, paras.index(heading))._p
    _remove_between(doc, heading._p, anchor)
    doc.element.body.remove(heading._p)

    anchor_p = next(p for p in doc.paragraphs if p._p is anchor)

    def para(text_parts, size=11, before=0, after=4, line=1.25, indent=0.0,
             hanging=0.0, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
        p = _para_before(doc, anchor_p, align=align, before=before, after=after,
                         line=line)
        p.paragraph_format.left_indent = Cm(indent)
        if hanging:
            p.paragraph_format.first_line_indent = Cm(-hanging)
        for part in text_parts:
            if isinstance(part, tuple):
                text, bold = part
            else:
                text, bold = part, False
            _run(p, text, size=size, bold=bold)
        return p

    h = _para_before(doc, anchor_p, align=WD_ALIGN_PARAGRAPH.LEFT, after=10)
    _run(h, "Undertaking", size=17, bold=True, color=NAVY)
    _border(h, ("bottom",), color="17324D", sz=10, space=2)

    para([("I, ", False), (NAME, True), (", a student of M.Tech (Computational "
          "Mathematics), 3rd semester, Roll No. ", False), (ROLL, True),
          (", Department of Computational Mathematics, Faculty of Engineering "
           "and Technology, Jamia Millia Islamia, New Delhi \u2013 110025, "
           "hereby undertake that:", False)],
         before=4, after=10)

    clauses = [
        [("The minor project report titled \u201c", False), (PROJECT, True),
         ("\u201d has been prepared by me under the supervision of ", False),
         (SUPERVISOR, True), (".", False)],
        [("The experimental results reported in this report are those of the "
          "preliminary evaluation described in Chapter 5. No experiments, "
          "results, data or citations have been fabricated, and proposed or "
          "future work has not been presented as completed work.", False)],
        [("Ideas, text, data and figures taken from other sources have been "
          "acknowledged through citations and the list of references.", False)],
        [("This report has not been submitted, in part or in full, to any "
          "other university or institution for the award of any degree, "
          "diploma or certificate.", False)],
        [("I shall abide by the academic-integrity regulations of the "
          "University and accept responsibility for the content of this "
          "report.", False)],
    ]
    for i, parts in enumerate(clauses, 1):
        cp = para([(f"{i}.", False), ("\t", False)] + parts, indent=1.0,
                  hanging=1.0, after=8)
        cp.paragraph_format.tab_stops.add_tab_stop(Cm(1.0))

    # signature block: date / place on the left, candidate on the right
    para([("", False)], after=18)
    tbl = doc.add_table(rows=1, cols=2)
    anchor_p._p.addprevious(tbl._tbl)
    tbl.alignment = WD_TABLE_ALIGNMENT.LEFT
    tbl.autofit = False
    left, right = tbl.rows[0].cells
    left.width = Cm(7.6)
    right.width = Cm(8.0)

    lp = left.paragraphs[0]
    lp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    lp.paragraph_format.space_after = Pt(26)
    _run(lp, "Date: ______________________", size=11)
    lp2 = left.add_paragraph()
    lp2.alignment = WD_ALIGN_PARAGRAPH.LEFT
    _run(lp2, "Place: ______________________", size=11)

    rp = right.paragraphs[0]
    rp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    rp.paragraph_format.space_after = Pt(6)
    _run(rp, "____________________________", size=11)
    rp2 = right.add_paragraph()
    rp2.alignment = WD_ALIGN_PARAGRAPH.LEFT
    rp2.paragraph_format.space_after = Pt(0)
    _run(rp2, NAME, size=11, bold=True)
    rp3 = right.add_paragraph()
    rp3.alignment = WD_ALIGN_PARAGRAPH.LEFT
    rp3.paragraph_format.space_after = Pt(0)
    _run(rp3, COURSE, size=10.5)
    rp4 = right.add_paragraph()
    rp4.alignment = WD_ALIGN_PARAGRAPH.LEFT
    _run(rp4, f"Roll No.: {ROLL}", size=10.5)

    # countersignature block
    para([("", False)], after=30)
    tbl2 = doc.add_table(rows=1, cols=2)
    anchor_p._p.addprevious(tbl2._tbl)
    tbl2.alignment = WD_TABLE_ALIGNMENT.LEFT
    tbl2.autofit = False
    c1, c2 = tbl2.rows[0].cells
    c1.width = Cm(7.6)
    c2.width = Cm(8.0)

    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p1.paragraph_format.space_before = Pt(18)
    _run(p1, "Countersigned by the supervisor", size=11)

    q1 = c2.paragraphs[0]
    q1.paragraph_format.space_after = Pt(6)
    _run(q1, "____________________________", size=11)
    q2 = c2.add_paragraph()
    q2.alignment = WD_ALIGN_PARAGRAPH.LEFT
    q2.paragraph_format.space_after = Pt(0)
    _run(q2, SUPERVISOR, size=11, bold=True)
    for text in ("Supervisor", DEPT, f"{FACULTY}, Jamia Millia Islamia"):
        q = c2.add_paragraph()
        q.alignment = WD_ALIGN_PARAGRAPH.LEFT
        q.paragraph_format.space_after = Pt(0)
        _run(q, text, size=10.5)


def rename_running_header(doc):
    for section in doc.sections:
        for part in (section.header, section.first_page_header):
            for para in part.paragraphs:
                for run in para.runs:
                    if "DETECTION FRAMEWORK" in run.text:
                        run.text = run.text.replace("INTELLIGENT PROCTORING DETECTION "
                                                    "FRAMEWORK",
                                                    "INTELLIGENT PROCTORING AVATAR")
                        run.text = run.text.replace("DETECTION FRAMEWORK",
                                                    "INTELLIGENT PROCTORING AVATAR")


def hide_cover_header(doc):
    section = doc.sections[0]
    section.different_first_page_header_footer = True
    for part in (section.first_page_header, section.first_page_footer):
        for para in list(part.paragraphs):
            para.text = ""
        for table in list(part.tables):
            table._tbl.getparent().remove(table._tbl)


def main() -> int:
    src = Path(sys.argv[1])
    out = Path(sys.argv[2])
    logo = Path(sys.argv[3])
    doc = Document(str(src))
    rename_running_header(doc)
    hide_cover_header(doc)
    build_cover(doc, logo)
    build_undertaking(doc)
    doc.save(str(out))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
