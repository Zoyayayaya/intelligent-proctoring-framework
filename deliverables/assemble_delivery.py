"""Assemble the final delivery package from verified artefacts.

Copies only what is needed to inspect, reproduce and present the project:
the report (DOCX + PDF), evaluation results and figures, verification evidence,
and the documents already written in deliverables/. It never deletes or moves
anything in the source tree and skips caches, virtual environments and model
weights.

Run at freeze, after both report gates pass:
  python deliverables/assemble_delivery.py
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DELIV = ROOT / "deliverables"

COPY = [
    # (source, destination relative to deliverables/, glob?)
    ("docs/report/Intelligent-Proctoring-Technical-Report.docx", "report/", False),
    ("docs/report/Intelligent-Proctoring-Technical-Report.pdf", "report/", False),
    ("evaluation/results/actual-results.md", "evaluation/", False),
    ("evaluation/results/STATUS.md", "evaluation/", False),
    ("evaluation/results/scoring_checks.json", "evaluation/data/", False),
    ("evaluation/results/avatar_checks.json", "evaluation/data/", False),
    ("evaluation/results/avatar_render.json", "evaluation/data/", False),
    ("evaluation/results/avatar_latency.json", "evaluation/data/", False),
    ("evaluation/results/scoring_traces.csv", "evaluation/data/", False),
    ("evaluation/results/avatar_timeline.csv", "evaluation/data/", False),
    ("evaluation/results/system/perf_summary.json", "evaluation/data/", False),
    ("evaluation/results/system/perf_timeseries.csv", "evaluation/data/", False),
    ("evaluation/results/system_active_session/perf_summary.json", "evaluation/data/", False),
    ("evaluation/results/system_active_session/perf_timeseries.csv", "evaluation/data/", False),
    ("verification/integration/integration_audit.json", "verification/data/", False),
    ("verification/integration/integration_audit.md", "verification/", False),
    ("verification/results/gaze_synthetic/gaze_synthetic.json", "verification/data/", False),
    ("verification/results/gaze_synthetic/neutral_runs.csv", "verification/data/", False),
    ("verification/results/gaze_synthetic/directional_trials.csv", "verification/data/", False),
    ("verification/results/object_detector_check.json", "verification/data/", False),
    ("verification/results/face_verification_path.json", "verification/data/", False),
    ("verification/results/report_claim_check.json", "verification/data/", False),
    ("verification/results/toc_page_check.json", "verification/data/", False),
    ("verification/report_audit/pdf_audit.json", "verification/data/", False),
]

FIGURE_DIRS = [
    ("evaluation/results/figures", "evaluation/figures"),
    ("docs/report/figures", "report/figures"),
]

SKIP_SUFFIXES = {".pyc", ".pyo", ".log", ".tmp"}


def copy_file(src: Path, dst_dir: Path):
    if not src.exists():
        print(f"  missing (skipped): {src.relative_to(ROOT)}")
        return 0
    dst_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst_dir / src.name)
    return 1


def optimise_pdf(path: Path) -> None:
    """Subset fonts and garbage-collect the copied report PDF.

    The HTML-to-PDF renderer embeds a large font program on every page; after
    subsetting, the same 45 pages drop from ~25 MB to ~2.4 MB with identical
    text and rendering. Only the delivered copy is touched; the build output in
    docs/report/ is left as produced by the documentation toolchain.
    """
    try:
        import pymupdf
    except ImportError:
        print("  pymupdf not available; PDF left as-is")
        return
    before = path.stat().st_size
    doc = pymupdf.open(path)
    doc.subset_fonts()
    tmp = path.with_suffix(".optimised.pdf")
    doc.save(tmp, garbage=4, deflate=True, deflate_images=True,
             deflate_fonts=True, clean=True)
    doc.close()
    if tmp.stat().st_size < before:
        tmp.replace(path)
        print(f"  optimised {path.name}: {before / 1e6:.2f} MB -> "
              f"{path.stat().st_size / 1e6:.2f} MB")
    else:
        tmp.unlink(missing_ok=True)


def main() -> int:
    copied = 0
    print("report and data:")
    for rel, dest, _ in COPY:
        copied += copy_file(ROOT / rel, DELIV / dest)

    optimise_pdf(DELIV / "report" / "Intelligent-Proctoring-Technical-Report.pdf")

    print("figures:")
    for rel, dest in FIGURE_DIRS:
        src = ROOT / rel
        if not src.exists():
            print(f"  missing (skipped): {rel}")
            continue
        for f in sorted(src.glob("*.png")):
            copied += copy_file(f, DELIV / dest)

    # The deck PDF is optional; regenerate it in PowerPoint if absent.
    deck = DELIV / "AI-Proctoring-Presentation.pptx"
    deck_pdf = DELIV / "AI-Proctoring-Presentation.pdf"

    manifest = {
        "generated_by": "deliverables/assemble_delivery.py",
        "files_copied": copied,
        "report_docx": (DELIV / "report" / "Intelligent-Proctoring-Technical-Report.docx").exists(),
        "report_pdf": (DELIV / "report" / "Intelligent-Proctoring-Technical-Report.pdf").exists(),
        "deck_pptx": deck.exists(),
        "deck_pdf": deck_pdf.exists(),
    }
    (DELIV / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print(f"\n{copied} files copied into {DELIV}")
    print("report:", manifest["report_docx"], manifest["report_pdf"])
    print("deck:", manifest["deck_pptx"], manifest["deck_pdf"])

    # Sanity: no accidental large or cache files inside the package.
    biggest = sorted(
        ((f.stat().st_size, f) for f in DELIV.rglob("*") if f.is_file()),
        reverse=True,
    )[:5]
    print("largest files:")
    for size, f in biggest:
        print(f"  {size / 1e6:7.2f} MB  {f.relative_to(DELIV)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
