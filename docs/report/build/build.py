"""Build the DOCX and the PDF from the shared content model."""

import re
import shutil
import subprocess
import sys
from io import BytesIO
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import model  # noqa: E402

# Import order defines document order.
import content_v2_front  # noqa: F401,E402
import content_v2_ch1_2  # noqa: F401,E402
import content_v2_ch3  # noqa: F401,E402
import content_v2_ch4  # noqa: F401,E402
import content_v2_ch5_7  # noqa: F401,E402
import content_v2_back  # noqa: E402

import render_docx  # noqa: E402
import render_html  # noqa: E402

from pypdf import PdfReader, PdfWriter  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
DOCX = ROOT / "docs" / "report" / "Intelligent-Proctoring-Technical-Report.docx"
PDF = ROOT / "docs" / "report" / "Intelligent-Proctoring-Technical-Report.pdf"
HTML = ROOT / "docs" / "report" / "build" / "report.html"


def norm(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def print_pdf(html_path, pdf_path):
    if pdf_path.exists():
        pdf_path.unlink()
    url = "file:///" + str(html_path).replace("\\", "/")
    cmd = [str(EDGE), "--headless", "--disable-gpu", "--no-sandbox",
           "--no-pdf-header-footer", f"--print-to-pdf={pdf_path}", url]
    subprocess.run(cmd, check=False, capture_output=True, timeout=180)
    for _ in range(60):
        if pdf_path.exists() and pdf_path.stat().st_size > 1000:
            return pdf_path
        import time
        time.sleep(0.5)
    raise RuntimeError("PDF was not produced")


def page_texts(pdf_path):
    reader = PdfReader(str(pdf_path))
    raw = [page.extract_text() or "" for page in reader.pages]
    return [norm(t) for t in raw], raw


def target_list():
    """(key, needle, mode) in document order, excluding front matter."""
    items = []
    for b in model.DOC:
        if b[0] == "chapter":
            items.append((f"ch{b[1]}", f"CHAPTER {b[1]}", "start"))
        elif b[0] == "appendix":
            items.append((f"app{b[1]}", f"APPENDIX {b[1]}", "start"))
        elif b[0] == "section":
            items.append((f"sec{b[1].split()[0]}", b[1], "contains"))
        elif b[0] == "figure":
            items.append(("fig" + b[2].split(":")[0].split()[-1], b[2], "contains"))
        elif b[0] == "table":
            items.append(("tab" + b[1].split(":")[0].split()[-1], b[1], "contains"))
        elif b[0] == "references":
            items.append(("refs", "REFERENCES", "start"))
    return items


def roman(n):
    vals = [(10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    out = ""
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


def build_page_map(pdf_path):
    texts, raw = page_texts(pdf_path)
    body_start = next(
        i for i, t in enumerate(raw)
        if t.strip().startswith("CHAPTER 1"))

    pages = {}
    front = [("fm_cert", "CERTIFICATE"), ("fm_decl", "DECLARATION"),
             ("fm_ack", "ACKNOWLEDGEMENTS"), ("fm_abs", "ABSTRACT"),
             ("fm_toc", "TABLE OF CONTENTS"),
             ("fm_lof", "LIST OF FIGURES"), ("fm_lot", "LIST OF TABLES"),
             ("fm_abbr", "ABBREVIATIONS AND SYMBOLS")]
    for key, needle in front:
        for i, t in enumerate(raw):
            if t.strip().upper().startswith(needle.upper()):
                pages[key] = roman(i) if i > 0 else "\u2014"
                break

    cursor = body_start
    for key, needle, mode in target_list():
        n = norm(needle)
        for i in range(cursor, len(texts)):
            hit = (raw[i].strip().startswith(needle) if mode == "start"
                   else n in texts[i])
            if hit:
                pages[key] = str(i - body_start + 1)
                cursor = i
                break
    return pages, body_start, len(texts)


def stamp(pdf_in, pdf_out, body_start):
    reader = PdfReader(str(pdf_in))
    writer = PdfWriter()
    total = len(reader.pages)
    for i, page in enumerate(reader.pages):
        if i == 0:
            writer.add_page(page)
            continue
        if i < body_start:
            label = roman(i)
        else:
            label = str(i - body_start + 1)
        buf = BytesIO()
        c = canvas.Canvas(buf, pagesize=A4)
        c.setFont("Times-Roman", 10)
        c.drawCentredString(A4[0] / 2, 14 * mm, label)
        c.save()
        buf.seek(0)
        overlay = PdfReader(buf).pages[0]
        writer.add_page(page)
        writer.pages[-1].merge_page(overlay)
    # preserve document info
    if reader.metadata:
        writer.add_metadata(reader.metadata)
    with open(pdf_out, "wb") as fh:
        writer.write(fh)
    return total


def main():
    # The condensed edition has no content filter: every block in the content
    # modules is part of the intended document.
    drop_tables = set()
    drop_figures = set()

    def keep(b):
        if b[0] == "table" and any(b[1].startswith(t) for t in drop_tables):
            return False
        if b[0] == "figure" and Path(b[1]).stem in drop_figures:
            return False
        return True

    model.DOC[:] = [b for b in model.DOC if keep(b)]
    import postprocess
    postprocess.process(model.DOC)

    render_docx.build(DOCX)
    print("docx:", DOCX.name, DOCX.stat().st_size, "bytes")

    HTML.write_text(render_html.build_html(), encoding="utf-8")
    draft_pdf = PDF.with_name("_pass1.pdf")
    pages = {}
    body_start = 0
    for _ in range(4):
        HTML.write_text(render_html.build_html(pages), encoding="utf-8")
        print_pdf(HTML, draft_pdf)
        new_pages, body_start, total = build_page_map(draft_pdf)
        if new_pages == pages:
            break
        pages = new_pages
    print(f"pages: {total}, body starts at index {body_start}")

    stamp(draft_pdf, PDF, body_start)
    draft_pdf.unlink(missing_ok=True)
    print("pdf:", PDF.name, PDF.stat().st_size, "bytes", total, "pages")


if __name__ == "__main__":
    main()
