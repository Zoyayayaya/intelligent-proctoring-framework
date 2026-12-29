"""Post-process the filtered document: repair references and renumber."""

import re

# No text is rewritten for removed visuals in the condensed edition: every
# referenced figure and table is present.
REWRITE = {}

CAP_RE = re.compile(r"^(Figure|Table)\s+([0-9A-D]+\.\d+):")


def _rewrite_text(text):
    for old, new in REWRITE.items():
        text = re.sub(rf"\b{re.escape(old)}\b", new, text)
    return text


def process(DOC):
    DOC[:] = [list(b) for b in DOC]
    for b in DOC:
        if b[0] in ("p", "p0", "bullet", "numbered"):
            b[1] = _rewrite_text(b[1])

    current = "0"
    fig_n = tab_n = 0
    fig_map, tab_map = {}, {}

    for b in DOC:
        if b[0] == "chapter":
            current = b[1]
            fig_n = tab_n = 0
        elif b[0] == "appendix":
            current = b[1]
            fig_n = tab_n = 0
        elif b[0] == "figure":
            m = CAP_RE.match(b[2])
            if m:
                old = m.group(2)
                fig_n += 1
                new = f"{current}.{fig_n}"
                fig_map[old] = new
                b[2] = CAP_RE.sub(f"Figure {new}:", b[2], count=1)
        elif b[0] == "table":
            m = CAP_RE.match(b[1])
            if m:
                old = m.group(2)
                tab_n += 1
                new = f"{current}.{tab_n}"
                tab_map[old] = new
                b[1] = CAP_RE.sub(f"Table {new}:", b[1], count=1)

    def fix(text):
        def repl(m):
            kind, num = m.group(1), m.group(2)
            mapping = fig_map if kind == "Figure" else tab_map
            return f"{kind} {mapping.get(num, num)}"
        return re.sub(r"\b(Figure|Table)\s+([0-9A-D]+\.\d+)", repl, text)

    for b in DOC:
        if b[0] in ("p", "p0", "bullet", "numbered"):
            b[1] = fix(b[1])
    return DOC
