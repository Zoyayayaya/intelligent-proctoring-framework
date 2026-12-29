"""Image-level phone-presence evaluation without bounding boxes.

Schema:
    image,label,split        (1 = phone visible, 0 = no phone)

This measures whether the detector finds a phone anywhere in the image. It is
not mAP: no IoU is computed, so it cannot replace the box-based evaluation in
Appendix D. It is the appropriate metric for a small presence/absence set.

Run:
    python evaluation/scripts/eval_phone_presence.py \
        --manifest evaluation/annotations/phone_presence.csv \
        --out evaluation/results/phone_presence
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from eval_common import REPO_ROOT, require_file, read_csv, write_csv, write_json, write_status  # noqa: E402

sys.path.insert(0, str(REPO_ROOT))

import cv2  # noqa: E402

from object_detector import ObjectDetector  # noqa: E402


def average_precision(scored, total_pos):
    """All-point AP from (label, score) pairs, highest score first."""
    scored = sorted(scored, key=lambda item: item[1], reverse=True)

    if not total_pos:
        return None
    running_tp = running_fp = 0
    previous_recall = 0.0
    ap = 0.0
    for label, _ in scored:
        if label:
            running_tp += 1
        else:
            running_fp += 1
        recall = running_tp / total_pos
        precision = running_tp / (running_tp + running_fp)
        ap += max(0.0, recall - previous_recall) * precision
        previous_recall = max(previous_recall, recall)
    return ap


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--out", type=Path,
                        default=REPO_ROOT / "evaluation" / "results" / "phone_presence")
    parser.add_argument("--split", default="test")
    parser.add_argument("--conf", type=float, default=0.45)
    args = parser.parse_args()

    path = require_file(args.manifest, "phone presence manifest")
    rows = [row for row in read_csv(path) if row.get("split") == args.split]
    if not rows:
        raise SystemExit(f"No rows for split={args.split!r}")

    detector = ObjectDetector(video_source=None, confidence_threshold=args.conf,
                              input_size=416, draw_annotations=False)
    detector.process_every_n_frames = 1

    results = []
    for row in rows:
        image_path = Path(row["image"])
        image = cv2.imread(str(image_path))
        if image is None:
            results.append({**row, "score": "", "predicted": "", "error": "image_unreadable"})
            continue
        detector.process_frame(image)
        scores = [float(item["confidence"]) for item in detector.get_current_detections()
                  if item.get("object") == "cell phone"]
        score = max(scores) if scores else 0.0
        predicted = 1 if scores else 0
        results.append({**row, "score": round(score, 6),
                        "predicted": predicted, "error": ""})

    usable = [row for row in results if row.get("predicted") in (0, 1)]
    tp = sum(1 for row in usable if row["label"] == "1" and row["predicted"] == 1)
    fp = sum(1 for row in usable if row["label"] == "0" and row["predicted"] == 1)
    tn = sum(1 for row in usable if row["label"] == "0" and row["predicted"] == 0)
    fn = sum(1 for row in usable if row["label"] == "1" and row["predicted"] == 0)

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / len(usable) if usable else 0.0
    total_positives = sum(1 for row in usable if row["label"] == "1")
    ap = average_precision([(1 if row["label"] == "1" else 0, float(row["score"]))
                            for row in usable
                            if row.get("score") not in ("", None) and float(row["score"]) > 0],
                           total_positives)

    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "presence_predictions.csv", results)
    write_json(args.out / "presence_metrics.json", {
        "status": "run",
        "split": args.split,
        "confidence_threshold": args.conf,
        "metric_level": "image-level presence; no IoU, so not mAP",
        "n_images": len(usable),
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
        "accuracy": round(accuracy, 6),
        "image_level_ap": round(ap, 6) if ap is not None else None,
        "confidence_type": "YOLO class score; not a calibrated probability",
    })
    write_status("phone_presence_status.json", {
        "status": "run", "n_images": len(usable),
        "precision": round(precision, 4), "recall": round(recall, 4),
        "f1": round(f1, 4),
    })

    print(f"images={len(usable)} TP={tp} FP={fp} TN={tn} FN={fn}")
    print(f"precision={precision:.3f} recall={recall:.3f} f1={f1:.3f} "
          f"accuracy={accuracy:.3f}")
    if ap is not None:
        print(f"image-level AP={ap:.3f} (not mAP@0.5)")


if __name__ == "__main__":
    main()
