"""Rendering-independent document model for the report.

Content modules append blocks to ``DOC``; the DOCX and HTML renderers walk the
same list, so the editable document and the PDF cannot drift apart.
"""

DOC = []


def chapter(number, title):
    DOC.append(("chapter", str(number), title))


def appendix(letter, title):
    DOC.append(("appendix", letter, title))


def section(number, title):
    DOC.append(("section", f"{number}  {title}"))


def subsection(number, title):
    DOC.append(("subsection", f"{number}  {title}"))


def p(text):
    DOC.append(("p", text))


def p0(text):
    DOC.append(("p0", text))


def bullet(text):
    DOC.append(("bullet", text))


def numbered(text):
    DOC.append(("numbered", text))


def eq(text, number):
    DOC.append(("eq", text, number))


def table(caption, headers, rows, aligns=None, size=8.0, widths=None):
    DOC.append(("table", caption, headers, rows, aligns or ["l"] * len(headers),
                size, widths))


def figure(path, caption, width=6.0):
    DOC.append(("figure", path, caption, width))


def note(text, label="Note"):
    DOC.append(("note", label, text))


def cards(items, per_row=3):
    """Metric cards: a grid of (value, label, note) triples."""
    DOC.append(("cards", items, per_row))


def placeholder(text):
    DOC.append(("placeholder", text))


def pagebreak():
    DOC.append(("pagebreak",))


def front(kind, **kw):
    DOC.append(("front", kind, kw))


def references():
    DOC.append(("references",))
