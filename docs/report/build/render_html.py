"""Render the document model to print-ready HTML (source for the PDF)."""

import base64
import html
import re
from pathlib import Path

from model import DOC
from refs import REFERENCES, ABBREVIATIONS

CSS = """
@page { size: A4; margin: 25.4mm 25.4mm 25.4mm 25.4mm; }
* { box-sizing: border-box; }
body { font-family: "Times New Roman", "Liberation Serif", serif;
       font-size: 11pt; line-height: 1.16; color: #1B1F24; margin: 0; }
p { margin: 0 0 2.5pt 0; text-align: justify; text-indent: 1cm; }
p.noindent, li p { text-indent: 0; }
h1.chapter { font-size: 18pt; text-align: center; color: #17324D;
             margin: 0 0 14pt 0; page-break-before: auto; }
h1.chapter.break { page-break-before: always; }
.label { text-align: center; font-size: 18pt; font-weight: bold;
         color: #17324D; margin: 0 0 3pt 0; page-break-before: always;
         page-break-after: avoid; }
h2 { font-size: 13pt; color: #17324D; margin: 14pt 0 5pt 0;
     page-break-after: avoid; }
h3 { font-size: 12pt; color: #17324D; margin: 9pt 0 3pt 0;
     page-break-after: avoid; }
ul { margin: 0 0 6pt 0; padding-left: 18pt; }
li { margin-bottom: 2pt; text-align: justify; }
.sheet { page-break-after: always; }
.sheet.last { page-break-after: auto; }
.cover { text-align: center; padding-top: 32mm; }
.cover .inst { font-size: 16pt; font-weight: bold; color: #17324D; }
.cover .dept { font-size: 12pt; color: #5A6B7B; margin-top: 4pt; }
.cover .title { font-size: 26pt; font-weight: bold; color: #17324D;
                margin: 34mm 0 8pt 0; line-height: 1.2; }
.cover .sub { font-size: 13pt; font-style: italic; margin: 0 18mm; }
.cover .meta { margin-top: 30mm; font-size: 11pt; line-height: 1.9; }
.cover .year { margin-top: 26mm; font-size: 13pt; font-weight: bold; color: #17324D; }
.cover .draft { font-size: 9pt; font-style: italic; color: #5A6B7B; margin-top: 6pt; }
.front-title { text-align: center; font-size: 16pt; font-weight: bold;
               color: #17324D; margin: 10mm 0 14pt 0; }
.sig { width: 100%; margin-top: 26mm; border-collapse: collapse; }
.sig td { text-align: center; font-size: 9.5pt; padding-top: 26pt;
          border-top: 0.5pt solid #9FB0C0; width: 33%; }
.sig .role { font-style: italic; color: #5A6B7B; font-size: 9pt; }
.toc-row { display: flex; align-items: baseline; margin: 0.1pt 0; font-size: 8.5pt; }
.toc-row .t { max-width: 88%; }
.toc-row .d { flex: 1; border-bottom: 1px dotted #9FB0C0;
              margin: 0 4pt; transform: translateY(-3pt); }
.toc-row .p { font-variant-numeric: tabular-nums; }
.toc-row.sec { margin-left: 10pt; font-size: 8.3pt; }
.toc-row.app { margin-left: 0; }
.tbl-wrap { margin: 8pt 0 10pt 0; break-inside: avoid; page-break-inside: avoid; }
.cap { text-align: center; font-size: 9.5pt; font-style: italic; margin: 3pt 0; }
table.tbl { width: 100%; border-collapse: collapse; font-size: 8.5pt;
            line-height: 1.15; }
table.tbl th { background: #E8EEF3; color: #17324D; font-weight: bold;
               text-align: left; }
table.tbl th, table.tbl td { padding: 1.4pt 3pt;
               border-top: 0.5pt solid #C9D3DD;
               border-bottom: 0.5pt solid #C9D3DD; vertical-align: top; }
table.tbl tr { page-break-inside: avoid; }
.num { text-align: right; }
.ctr { text-align: center; }
figure { margin: 8pt 0 10pt 0; text-align: center; page-break-inside: avoid; }
figure img { max-width: 100%; }
.eq { display: flex; align-items: baseline; margin: 5pt 0;
      font-family: "Cambria Math", serif; font-size: 11.5pt; color: #17324D; }
.eq .body { flex: 1; text-align: center; }
.eq .no { width: 12%; text-align: right; color: #1B1F24; font-size: 10.5pt; }
.note { background: #F4F6F8; border-left: 2pt solid #1F6F78;
        padding: 5pt 8pt; margin: 6pt 0 8pt 0; font-size: 9.5pt;
        font-style: italic; text-align: justify; }
.note b { color: #17324D; font-style: normal; }
.ph { background: #FFF4D6; border-left: 2pt solid #B7791F;
      padding: 5pt 8pt; margin: 6pt 0 8pt 0; font-size: 9.5pt;
      font-style: italic; }
.ref { padding-left: 9mm; text-indent: -9mm; font-size: 9.5pt;
       margin-bottom: 4pt; line-height: 1.15; text-align: left; }
.mgrid { display: grid; gap: 6pt; margin: 10pt 0 12pt 0;
         break-inside: avoid; page-break-inside: avoid; }
.mcard { background: #EEF3F7; border: 0.5pt solid #D5DEE7;
         padding: 7pt 6pt 8pt 6pt; text-align: center; }
.mval { font-size: 21pt; font-weight: bold; color: #17324D; line-height: 1.05; }
.mlab { font-size: 8.5pt; font-weight: bold; color: #1B1F24; margin-top: 3pt;
        line-height: 1.15; }
.msub { font-size: 7.5pt; font-style: italic; color: #5A6B7B; margin-top: 2pt;
        line-height: 1.15; }
code { font-family: Consolas, monospace; font-size: 10pt; }
"""


def inline_html(text):
    out = []
    for token in re.split(r"(\*\*.*?\*\*|`[^`]*`)", text):
        if not token:
            continue
        if token.startswith("**") and token.endswith("**") and len(token) > 4:
            out.append(f"<strong>{html.escape(token[2:-2])}</strong>")
        elif token.startswith("`") and token.endswith("`") and len(token) > 2:
            out.append(f"<code>{html.escape(token[1:-1])}</code>")
        else:
            out.append(html.escape(token))
    return "".join(out)


def img_uri(path):
    data = base64.b64encode(Path(path).read_bytes()).decode("ascii")
    return f"data:image/png;base64,{data}"


def toc_row(title, key, pages, cls=""):
    page = pages.get(key, "\u2014") if pages else "\u2014"
    return (f'<div class="toc-row {cls}"><span class="t">{html.escape(title)}</span>'
            f'<span class="d"></span><span class="p">{page}</span></div>')


def build_html(pages=None):
    parts = [f"<!doctype html><html><head><meta charset='utf-8'>"
             f"<title>Intelligent Proctoring Detection Framework</title>"
             f"<style>{CSS}</style></head><body>"]

    for block in DOC:
        if block[0] != "front":
            continue
        kind, kw = block[1], block[2]
        if kind == "cover":
            parts.append(
                '<section class="sheet cover">'
                f'<div class="inst">{html.escape(kw["institution"])}</div>'
                f'<div class="dept">{html.escape(kw["department"])}</div>'
                f'<div class="title">{html.escape(kw["title"])}</div>'
                f'<div class="sub">{html.escape(kw["subtitle"])}</div>'
                '<div class="meta">'
                f'<div>Submitted by <b>{html.escape(kw["author"])}</b></div>'
                f'<div>Roll number: <b>{html.escape(kw["roll"])}</b></div>'
                f'<div>Supervisor: <b>{html.escape(kw["supervisor"])}</b></div>'
                '</div>'
                f'<div class="year">{html.escape(kw["year"])}</div>'
                f'<div class="draft">{html.escape(kw["draft"])}</div>'
                '</section>')
        elif kind == "page":
            sig = ""
            if kw.get("signatures"):
                cells = "".join(
                    f'<td>{html.escape(n)}<br><span class="role">{html.escape(r)}</span></td>'
                    for n, r in kw["signatures"])
                sig = f'<table class="sig"><tr>{cells}</tr></table>'
            body = "".join(f"<p>{inline_html(t)}</p>" for t in kw["body"])
            parts.append(f'<section class="sheet"><div class="front-title">'
                         f'{html.escape(kw["title"].upper())}</div>{body}{sig}</section>')
        elif kind in ("abstract", "execsum"):
            body = "".join(f"<p>{inline_html(t)}</p>" for t in kw["body"])
            parts.append(f'<section class="sheet"><div class="front-title">'
                         f'{html.escape(kw["title"].upper())}</div>{body}</section>')

    # TOC
    rows = []
    fm = [("Certificate", "fm_cert"), ("Declaration", "fm_decl"),
          ("Acknowledgements", "fm_ack"), ("Abstract", "fm_abs"),
          ("Table of Contents", "fm_toc"),
          ("List of Figures", "fm_lof"), ("List of Tables", "fm_lot"),
          ("Abbreviations and Symbols", "fm_abbr")]
    for title, key in fm:
        rows.append(toc_row(title, key, pages))
    for b in DOC:
        if b[0] == "chapter":
            rows.append(toc_row(f"{b[1]}.  {b[2]}", f"ch{b[1]}", pages))
        elif b[0] == "appendix":
            rows.append(toc_row(f"Appendix {b[1]}.  {b[2]}", f"app{b[1]}", pages))
        elif b[0] == "section":
            rows.append(toc_row(b[1], f"sec{b[1].split()[0]}", pages, "sec"))
        elif b[0] == "references":
            rows.append(toc_row("References", "refs", pages))
    parts.append('<section class="sheet"><div class="front-title">TABLE OF CONTENTS</div>'
                 + "".join(rows) + "</section>")

    # List of figures / tables
    figs = [(b[2].split(":")[0], b[2].split(":", 1)[1].strip(),
             "fig" + b[2].split(":")[0].split()[-1])
            for b in DOC if b[0] == "figure"]
    tabs = [(b[1].split(":")[0], b[1].split(":", 1)[1].strip(),
             "tab" + b[1].split(":")[0].split()[-1])
            for b in DOC if b[0] == "table"]
    for title, items in (("LIST OF FIGURES", figs), ("LIST OF TABLES", tabs)):
        rows = [toc_row(f"{label}  {cap}", key, pages) for label, cap, key in items]
        parts.append(f'<section class="sheet"><div class="front-title">{title}</div>'
                     + "".join(rows) + "</section>")

    # Abbreviations
    rows = "".join(f"<tr><td style='width:28%'><b>{html.escape(a)}</b></td>"
                   f"<td>{html.escape(b)}</td></tr>" for a, b in ABBREVIATIONS)
    parts.append('<section class="sheet last"><div class="front-title">'
                 'ABBREVIATIONS AND SYMBOLS</div>'
                 f'<table class="tbl">{rows}</table></section>')

    # Body
    first = True
    for block in DOC:
        kind = block[0]
        if kind == "front":
            continue
        if kind == "chapter":
            parts.append(f'<div class="label">CHAPTER {block[1]}</div>'
                         f'<h1 class="chapter">{html.escape(block[2])}</h1>')
            first = True
        elif kind == "appendix":
            parts.append(f'<div class="label">APPENDIX {block[1]}</div>'
                         f'<h1 class="chapter">{html.escape(block[2])}</h1>')
            first = True
        elif kind == "section":
            parts.append(f"<h2>{html.escape(block[1])}</h2>")
            first = True
        elif kind == "subsection":
            parts.append(f"<h3>{html.escape(block[1])}</h3>")
            first = True
        elif kind in ("p", "p0"):
            cls = ' class="noindent"' if first else ""
            parts.append(f"<p{cls}>{inline_html(block[1])}</p>")
            first = False
        elif kind == "bullet":
            parts.append(f"<ul><li>{inline_html(block[1])}</li></ul>")
            first = False
        elif kind == "numbered":
            parts.append(f"<p style='margin-left:10mm;text-indent:-7mm'>"
                         f"{inline_html(block[1])}</p>")
            first = False
        elif kind == "eq":
            body = re.sub(r"([_^])\{([^}]*)\}",
                          lambda m: (f"<sub>{m.group(2)}</sub>" if m.group(1) == "_"
                                     else f"<sup>{m.group(2)}</sup>"),
                          html.escape(block[1]))
            parts.append(f'<div class="eq"><span class="body">{body}</span>'
                         f'<span class="no">({block[2]})</span></div>')
            first = False
        elif kind == "table":
            cap, headers, rows, aligns, size, widths = block[1:]
            head = "".join(
                f'<th class="{_cls(aligns[i])}">{inline_html(h)}</th>'
                for i, h in enumerate(headers))
            body = "".join(
                "<tr>" + "".join(
                    f'<td class="{_cls(aligns[i])}">{inline_html(str(v))}</td>'
                    for i, v in enumerate(r)) + "</tr>" for r in rows)
            style = f' style="font-size:{size}pt"' if size else ""
            parts.append(f'<div class="tbl-wrap"><div class="cap">{html.escape(cap)}</div>'
                         f'<table class="tbl"{style}><thead><tr>{head}</tr></thead>'
                         f'<tbody>{body}</tbody></table></div>')
            first = True
        elif kind == "cards":
            items, per_row = block[1], block[2]
            cells = "".join(
                '<div class="mcard">'
                f'<div class="mval">{html.escape(str(v))}</div>'
                f'<div class="mlab">{html.escape(lab)}</div>'
                + (f'<div class="msub">{html.escape(sub)}</div>' if sub else "")
                + "</div>"
                for v, lab, sub in items)
            parts.append(f'<div class="mgrid" style="grid-template-columns:repeat({per_row},1fr)">'
                         f"{cells}</div>")
            first = True
        elif kind == "figure":
            path, cap, width = block[1], block[2], block[3]
            parts.append(f'<figure><img src="{img_uri(path)}" style="width:{min(width, 5.6)}in">'
                         f'<div class="cap">{html.escape(cap)}</div></figure>')
            first = True
        elif kind == "note":
            parts.append(f'<div class="note"><b>{html.escape(block[1])}.</b> '
                         f'{inline_html(block[2])}</div>')
        elif kind == "placeholder":
            parts.append(f'<div class="ph"><b>[PLACEHOLDER]</b> '
                         f'{html.escape(block[1])}</div>')
        elif kind == "pagebreak":
            parts.append('<div style="page-break-after:always"></div>')
        elif kind == "references":
            parts.append("<h1 class='chapter break'>REFERENCES</h1>")
            parts.append("<p class='noindent' style='font-size:9.5pt;font-style:italic;color:#5A6B7B'>"
                         "All references were checked against a publisher, DOI or preprint "
                         "record in December 2026. Reference [3] is a withdrawn preprint and "
                         "is marked accordingly.</p>")
            for i, ref in enumerate(REFERENCES, 1):
                parts.append(f'<div class="ref"><b>[{i}]</b>  {html.escape(ref)}</div>')

    parts.append("</body></html>")
    return "".join(parts)


def _cls(align):
    return {"l": "", "r": "num", "c": "ctr"}[align]


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "report.html"
    out.write_text(build_html(), encoding="utf-8")
    print("wrote", out)
