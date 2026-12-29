"""Independent check of the phone detector on the available still images.

Measures what is actually observable without a labelled video corpus:
  * whether a phone is found in each available phone photograph,
  * confidence and class filtering (only `cell phone` is kept),
  * inference latency distribution on this CPU at the configured input size.

This is a functional and latency check on three stills; it is **not** a
precision/recall/mAP measurement (no negatives and no bounding-box labels).

Run:
  python verification/verify_object_detector.py
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from object_detector import ObjectDetector  # noqa: E402
from config import config  # noqa: E402

OUT = ROOT / "verification" / "results"
IMAGES = [
    Path(r"C:\Users\hp\AppData\Local\Temp\opencode\phone1.jpg"),
    Path(r"C:\Users\hp\AppData\Local\Temp\opencode\phone2.jpg"),
    Path(r"C:\Users\hp\AppData\Local\Temp\opencode\phone_test.jpg"),
]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    # Match the production construction in app.py so the threshold and input
    # size are the ones the dashboard actually uses.
    detector = ObjectDetector(
        video_source=None,
        confidence_threshold=config.OBJECT_CONFIDENCE,
        input_size=config.OBJECT_INPUT_SIZE,
        draw_annotations=False,
    )
    detector.process_every_n_frames = 1
    results = []
    latencies = []

    for image_path in IMAGES:
        if not image_path.exists():
            results.append({"image": str(image_path), "status": "missing"})
            continue
        image = cv2.imread(str(image_path))
        frame = cv2.resize(image, (640, 480))
        # warm-up
        detector.process_frame(frame.copy(), draw=False)
        detector.process_frame(frame.copy(), draw=False)
        detections = detector.get_current_detections() or []
        runs = []
        for _ in range(10):
            t0 = time.perf_counter()
            detector.process_frame(frame.copy(), draw=False)
            runs.append((time.perf_counter() - t0) * 1000.0)
        latencies.extend(runs)
        results.append({
            "image": image_path.name,
            "status": "ok",
            "detections": detections,
            "classes": sorted({d.get("object") for d in (detections or [])}),
            "cell_phone_found": any(
                d.get("object") == "cell phone" for d in (detections or [])),
            "max_confidence": round(max(
                [d.get("confidence", 0) for d in (detections or [])] or [0]), 3),
            "latency_ms_mean": round(statistics.mean(runs), 1),
            "latency_ms_p95": round(float(np.percentile(runs, 95)), 1),
        })

    summary = {
        "images": len(IMAGES),
        "images_found": sum(1 for r in results if r.get("status") == "ok"),
        "images_with_cell_phone": sum(1 for r in results if r.get("cell_phone_found")),
        "latency_ms": {
            "n": len(latencies),
            "mean": round(statistics.mean(latencies), 1) if latencies else None,
            "median": round(statistics.median(latencies), 1) if latencies else None,
            "p95": round(float(np.percentile(latencies, 95)), 1) if latencies else None,
            "min": round(min(latencies), 1) if latencies else None,
            "max": round(max(latencies), 1) if latencies else None,
        },
        "config": {
            "input_size": getattr(detector, "input_size", None),
            "confidence_threshold": getattr(detector, "confidence_threshold", None),
            "allowed_classes": sorted(getattr(detector, "allowed_classes", []) or []),
        },
        "note": ("Functional/latency check on still images only. No negatives and "
                 "no bounding boxes were available, so precision, recall, F1 and "
                 "mAP are not computed."),
        "results": results,
    }
    (OUT / "object_detector_check.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
