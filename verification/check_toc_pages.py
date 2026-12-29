"""Check that Table of Contents page numbers match the printed page labels.

Parses heading/number pairs from the TOC, locates each heading as a standalone
line in the body, reads that page's printed footer label and compares. Headings
that cannot be located unambiguously (wrapped chapter titles) are reported as
skipped rather than guessed.

Run:
  python verification/check_toc_pages.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "docs" / "report" / "Intelligent-Proctoring-Technical-Report.pdf"
OUT = ROOT / "verification" / "results"


def footer_label(page):
    words = page.get_text().split()
    return words[-1] if words else None


def main() -> int:
    doc = pymupdf.open(PDF)
    texts = [p.get_text() for p in doc]
    lines_by_page = [[ln.strip() for ln in t.splitlines()] for t in texts]

    toc_start = next(i for i, t in enumerate(texts) if "TABLE OF CONTENTS" in t)
    toc_end = next(i for i, t in enumerate(texts)
                   if i > toc_start and "LIST OF FIGURES" in t)
    toc_lines = []
    for i in range(toc_start, toc_end):
        toc_lines.extend(lines_by_page[i])

    # Pair a heading line with the following pure-number line.
    pairs = []
    for i in range(len(toc_lines) - 1):
        head, nxt = toc_lines[i], toc_lines[i + 1]
        if nxt.isdigit() and len(head) > 6:
            pairs.append((head, int(nxt)))

    # Body starts at the page carrying the "CHAPTER 1" banner; searching from
    # page 0 would match the TOC page itself.
    body_start = next(i for i, lines in enumerate(lines_by_page) if "CHAPTER 1" in lines)

    results = []
    for head, number in pairs:
        target = head
        candidates = {target, target.upper()}
        m = re.match(r"^(\d+)\.\s+(.*)$", target)
        if m:
            candidates.add(f"CHAPTER {m.group(1)} {m.group(2)}".upper())
            candidates.add(f"CHAPTER {m.group(1)}")
        found = None
        for i in range(body_start, len(lines_by_page)):
            if any(c in lines_by_page[i] for c in candidates):
                found = i
                break
        if found is None:
            results.append({"heading": head, "toc": number, "actual": None,
                            "ok": None, "note": "not located unambiguously"})
            continue
        actual = footer_label(doc[found])
        try:
            actual_int = int(actual)
        except (TypeError, ValueError):
            results.append({"heading": head, "toc": number, "actual": actual,
                            "ok": None, "note": "non-numeric footer"})
            continue
        results.append({"heading": head, "toc": number, "actual": actual_int,
                        "ok": actual_int == number})

    checked = [r for r in results if r["ok"] is not None]
    bad = [r for r in checked if not r["ok"]]
    payload = {"pdf": str(PDF), "pairs": len(pairs), "checked": len(checked),
               "mismatches": len(bad), "skipped": len(results) - len(checked),
               "results": results}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "toc_page_check.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"TOC pairs found: {len(pairs)}; checked: {len(checked)}; "
          f"skipped: {len(results) - len(checked)}")
    for r in bad:
        print(f"MISMATCH  toc={r['toc']:>3}  actual={r['actual']:>3}  {r['heading']}")
    if not bad:
        print("all located TOC page numbers match the printed pages")
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
