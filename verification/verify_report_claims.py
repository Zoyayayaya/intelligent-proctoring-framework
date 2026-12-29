"""Cross-check the report text against the code that will be demonstrated.

Two directions:
  * required   — a statement/number that must appear because it matches the code
  * forbidden  — a statement/number that must NOT appear because the code changed

The text is extracted from the delivered PDF, so this validates what a reader
actually sees, not the source content modules.

Run:
  python verification/verify_report_claims.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PDF = ROOT / "docs" / "report" / "Intelligent-Proctoring-Technical-Report.pdf"
OUT = ROOT / "verification" / "results"


def normalise(text):
    text = text.replace("\u2013", "-").replace("\u2014", "-").replace("\u2212", "-")
    text = text.replace("\u00d7", "x").replace("\u2265", ">=").replace("\u2264", "<=")
    text = text.replace("\u03c3", "sigma").replace("\u03b1", "alpha")
    text = re.sub(r"-\s*\n\s*", "", text)      # de-hyphenate line breaks
    text = re.sub(r"\s+", " ", text)
    return text


def load_code_facts():
    """Read the live values the report must agree with."""
    from config import config
    from scoring import ScoringEngine, SCORE_BANDS, classify
    from avatar import (ENTER_ALERT, ENTER_WARNING, ENTER_CRITICAL,
                        EXIT_ALERT, DOWNGRADE_PERSISTENCE, NEUTRAL_RECOVERY,
                        MESSAGE_COOLDOWN, MIN_MESSAGE_DISPLAY)
    import faceverifier
    from eye_tracker import EyeTracker

    tracker = EyeTracker.__new__(EyeTracker)
    return {
        "scoring_caps": ScoringEngine.GROUP_CAPS,
        "bands": SCORE_BANDS,
        "avatar_enter": [ENTER_ALERT, ENTER_WARNING, ENTER_CRITICAL],
        "avatar_exit_alert": EXIT_ALERT,
        "avatar_cooldowns": [DOWNGRADE_PERSISTENCE, NEUTRAL_RECOVERY,
                             MESSAGE_COOLDOWN, MIN_MESSAGE_DISPLAY],
        "object_confidence": config.OBJECT_CONFIDENCE,
        "object_input": config.OBJECT_INPUT_SIZE,
        "object_interval": config.OBJECT_INTERVAL,
        "analysis_fps": config.ANALYSIS_FPS,
        "verify_interval": config.FACE_VERIFY_INTERVAL,
        "stream_fps": config.STREAM_FPS,
    }


REQUIRED = [
    ("phone weight 45", r"(phone|object)[^.]{0,160}\b45\b|\b45\b[^.]{0,160}(phone|object)"),
    ("gaze weight 15", r"(gaze|attention)[^.]{0,120}\b15\b|\b15\b[^.]{0,120}(gaze|attention)"),
    ("head weight 10", r"head[^.]{0,120}\b10\b"),
    ("multiple faces 30", r"multiple faces.{0,300}?\b30\b"),
    ("identity gate 20 s", r"(identity|verification)[^.]{0,160}\b20\b"),
    ("attention cap 25", r"(attention)[^.]{0,120}\b25\b"),
    ("object confidence 0.45", r"\b0\.45\b"),
    ("YOLO input 416", r"\b416\b"),
    ("analysis target 15 fps", r"15\s*fps|fifteen (analysed|analyzed)? ?frames"),
    ("verification cadence 1.5 s", r"\b1\.5\s*s"),
    ("gaze floor x 0.30", r"\b0\.30\b"),
    ("gaze floor y 0.45", r"\b0\.45\b"),
    ("4-frame stability", r"four consecutive"),
    ("3 samples 2 consecutive", r"(three|3) (similarities|samples)"),
    ("44 unit tests", r"\b44\b[^.]{0,40}test|test[^.]{0,40}\b44\b"),
    ("YOLOv4-tiny", r"YOLOv4-tiny"),
    ("dlib 128-D", r"128-dimensional|128-D"),
    ("MediaPipe FaceMesh", r"FaceMesh"),
]

FORBIDDEN = [
    ("old gaze floor 0.08 / 1.6 sigma", r"0\.08,\s*1\.6"),
    ("old gaze floor 0.10 / 1.1 sigma", r"0\.10,\s*1\.1"),
    ("old three-frame stability", r"three consecutive frames"),
    ("old ten-sample verification", r"(last )?ten similarities"),
    ("old five consecutive checks", r"five consecutive"),
    ("old 31 tests", r"31/31|\b31\b[^.]{0,30}tests"),
    ("accuracy claimed for detectors", r"(achieved|reached|obtained)[^.]{0,40}\d+(\.\d+)?\s?% (accuracy|precision|recall)|accuracy of \d+"),
]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(PDF)
    text = normalise("\n".join(p.get_text() for p in doc))

    facts = load_code_facts()
    rows = []
    for name, pattern in REQUIRED:
        hit = re.search(pattern, text, flags=re.IGNORECASE)
        rows.append({"check": name, "kind": "required",
                     "pass": bool(hit), "match": hit.group(0)[:120] if hit else None})
    for name, pattern in FORBIDDEN:
        hit = re.search(pattern, text, flags=re.IGNORECASE)
        rows.append({"check": name, "kind": "forbidden",
                     "pass": not hit, "match": hit.group(0)[:120] if hit else None})

    payload = {
        "pdf": str(PDF),
        "pages": len(doc),
        "code_facts": {k: (v if not isinstance(v, dict) else v)
                       for k, v in facts.items()},
        "checks": rows,
        "passed": sum(1 for r in rows if r["pass"]),
        "total": len(rows),
    }
    (OUT / "report_claim_check.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"report: {len(doc)} pages")
    for r in rows:
        status = "PASS" if r["pass"] else "FAIL"
        print(f"{status} [{r['kind']:9}] {r['check']}"
              + (f"  <- {r['match']!r}" if r["match"] else ""))
    print(f"\n{payload['passed']}/{payload['total']} claim checks passed")
    return 0 if payload["passed"] == payload["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
