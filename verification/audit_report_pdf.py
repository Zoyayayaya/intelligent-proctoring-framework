"""Independent audit of the rendered technical report (Phase 5D).

Checks the PDF that will actually be delivered, not the source model:
page count, empty/near-empty pages, placeholder tokens, image count, fonts,
text overflow markers, and per-page word density. Renders page images so a
human/agent can eyeball layout.

Run:
  python verification/audit_report_pdf.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "docs" / "report" / "Intelligent-Proctoring-Technical-Report.pdf"
OUT_DIR = ROOT / "verification" / "report_audit"
PLACEHOLDER_PATTERNS = [
    r"\[[A-Za-z][^\]]{2,40}\]",      # [Institution Name]
    r"<[A-Za-z][^>]{2,40}>",          # <placeholder>
    r"\bTODO\b", r"\bTBD\b", r"\bFIXME\b",
    r"\bXXX\b", r"lorem ipsum",
]
TARGET_PAGES = (35, 42)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(PDF)
    pages = []
    fonts = {}
    images = 0
    for i, page in enumerate(doc):
        text = page.get_text("text")
        words = len(text.split())
        pix_count = len(page.get_images(full=True))
        images += pix_count
        for f in page.get_fonts(full=True):
            fonts[f[3]] = fonts.get(f[3], 0) + 1
        pages.append({
            "page": i + 1,
            "words": words,
            "images": pix_count,
            "first_line": " ".join(text.split()[:12]),
        })

    all_text = "\n".join(p.get_text("text") for p in doc)
    placeholders = []
    for pat in PLACEHOLDER_PATTERNS:
        for m in re.finditer(pat, all_text, flags=re.IGNORECASE):
            token = m.group(0).strip()
            if token.lower() in {"[1]", "[2]", "[3]", "[4]", "[5]", "[6]"}:
                continue  # reference callouts
            placeholders.append(token)

    body_pages = [p for p in pages if p["words"] > 0]
    near_empty = [p for p in pages if p["words"] < 40 and p["images"] == 0]
    density = [p for p in pages if p["words"] > 850]

    result = {
        "pdf": str(PDF),
        "size_bytes": PDF.stat().st_size,
        "page_count": len(pages),
        "target_pages": TARGET_PAGES,
        "page_count_in_target": TARGET_PAGES[0] <= len(pages) <= TARGET_PAGES[1],
        "total_words": sum(p["words"] for p in pages),
        "mean_words_per_page": round(sum(p["words"] for p in pages) / max(1, len(pages)), 1),
        "images": images,
        "fonts": fonts,
        "near_empty_pages": near_empty,
        "high_density_pages": density,
        "placeholders": sorted(set(placeholders)),
        "placeholder_count": len(set(placeholders)),
        "pages": pages,
    }

    # Render every page at 90 dpi for visual review.
    rendered = OUT_DIR / "pages"
    rendered.mkdir(exist_ok=True)
    for i, page in enumerate(doc):
        pix = page.get_pixmap(dpi=90)
        pix.save(rendered / f"page-{i + 1:03d}.png")

    (OUT_DIR / "pdf_audit.json").write_text(json.dumps(result, indent=2), encoding="utf-8")

    print(f"pages: {result['page_count']} (target {TARGET_PAGES})")
    print(f"words: {result['total_words']} mean/page {result['mean_words_per_page']}")
    print(f"images: {images}")
    print(f"near-empty pages: {[(p['page'], p['words']) for p in near_empty]}")
    print(f"high-density pages (>850 words): {[(p['page'], p['words']) for p in density]}")
    print(f"placeholders ({result['placeholder_count']}): {result['placeholders']}")
    print(f"fonts used: {sorted(fonts)}")
    print(f"rendered pages -> {rendered}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
