"""Face-verification path test on a known identity (same photo as enrolment).

There is no human subject available, so this uses the enrolled passport photo as
the "live" frame. That validates the verification state machine (samples,
consecutive matches, thresholds, return contract) but it is **not** a
false-accept/false-reject measurement on different people.

Run:
  python verification/verify_face_path.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from faceverifier import FaceVerifier  # noqa: E402

OUT = ROOT / "verification" / "results"
PHOTO = ROOT / "passport_photos" / "student_071_Portrait2.jpeg"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    frame = cv2.imread(str(PHOTO))
    if frame is None:
        print("missing photo", PHOTO)
        return 1

    fv = FaceVerifier()
    fv.reset_verification_session()
    rows = []
    start = time.time()
    for i in range(12):
        is_match, result, confidence = fv.verify_face(frame)
        rows.append({
            "call": i + 1,
            "elapsed_s": round(time.time() - start, 2),
            "is_match": bool(is_match),
            "result": result if isinstance(result, str) else str(result),
            "confidence": round(float(confidence), 2),
            "consecutive_matches": fv.consecutive_matches,
            "buffer": len(fv.verification_buffer),
        })
        if is_match:
            break

    verified = any(r["is_match"] for r in rows)
    summary = {
        "photo": str(PHOTO),
        "calls": len(rows),
        "verified": verified,
        "calls_to_verify": next((r["call"] for r in rows if r["is_match"]), None),
        "seconds_to_verify": rows[-1]["elapsed_s"] if verified else None,
        "max_confidence": max(r["confidence"] for r in rows),
        "criteria": {
            "live_samples_required": fv.live_samples_required,
            "consecutive_matches_required": fv.consecutive_matches_required,
            "min_confidence_threshold": fv.min_confidence_threshold,
            "verification_window_s": fv.verification_window,
            "live_encoding_samples": fv.live_encoding_samples,
        },
        "rows": rows,
    }
    (OUT / "face_verification_path.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")
    for r in rows:
        print(r)
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"}, indent=2))
    return 0 if verified else 2


if __name__ == "__main__":
    raise SystemExit(main())
