"""Evaluate the phone detector with COCO-style bounding-box annotations.

Annotation CSV schema:
    image,class,x1,y1,x2,y2,split

- One row per ground-truth box.
- class must be `cell phone` for positives; negatives are images with no rows
  (or explicit `background` rows with blank coordinates).
- split: train | validation | test.
- image is relative to --images or an absolute path.

Only the phone class is evaluated because the application discards every other
COCO class. mAP@0.5 is therefore single-class AP at IoU 0.5.

Run:
    python evaluation/scripts/eval_object.py \
        --annotations evaluation/annotations/phone_boxes.csv \
        --images evaluation/datasets/phone/images \
        --out evaluation/results/object
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from eval_common import (  # noqa: E402
    REPO_ROOT,
    pr_curve_figure,
    require_file,
    read_csv,
    save_figure,
    write_csv,
    write_json,
    write_status,
)

sys.path.insert(0, str(REPO_ROOT))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from object_detector import ObjectDetector  # noqa: E402


def iou(box_a, box_b) -> float:
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)
    inter = max(0.0, inter_x2 - inter_x1) * max(0.0, inter_y2 - inter_y1)
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union else 0.0


def load_ground_truth(path, images_root, split):
    rows = read_csv(path)
    by_image = defaultdict(list)
    image_paths = {}
    for row in rows:
        if row["split"] != split:
            continue
        name = row["image"]
        image_path = Path(name)
        if not image_path.is_absolute():
            image_path = images_root / image_path
        image_paths.setdefault(name, str(image_path))
        cls = row["class"].strip().lower()
        if cls in {"", "background", "none", "negative"}:
            by_image[name]  # create the negative entry
            continue
        if cls != "cell phone":
            continue
        by_image[name].append({
            "image_path": str(image_path),
            "box": (float(row["x1"]), float(row["y1"]), float(row["x2"]), float(row["y2"])),
        })
    return by_image, image_paths


def run_detector(images, image_paths, detector):
    predictions = []
    visuals = []
    for name, gt_rows in images.items():
        image_path = image_paths.get(name)
        if image_path is None:
            predictions.append({
                "image": name, "predicted": 0, "score": 0.0,
                "box": "", "gt_boxes": len(gt_rows), "match": 0, "error": "image_path_missing",
            })
            continue
        image = cv2.imread(image_path)
        if image is None:
            predictions.append({
                "image": name, "predicted": 0, "score": 0.0,
                "box": "", "gt_boxes": len(gt_rows), "match": 0, "error": "image_unreadable",
            })
            continue
        detector.process_frame(image)
        detections = detector.get_current_detections()
        if gt_rows:
            visuals.append((name, image, gt_rows, detections))
        for detection in detections:
            if detection.get("object") != "cell phone":
                continue
            x, y, w, h = detection["box"]
            predictions.append({
                "image": name,
                "predicted": 1,
                "score": float(detection["confidence"]),
                "box": [x, y, x + w, y + h],
                "gt_boxes": len(gt_rows),
                "match": 0,
                "error": "",
            })
        if not detections:
            predictions.append({
                "image": name, "predicted": 0, "score": 0.0,
                "box": "", "gt_boxes": len(gt_rows), "match": 0, "error": "",
            })
    return predictions, visuals


def evaluate(images, predictions):
    # Match predictions to GT per image at IoU 0.5, highest score first.
    detections = [p for p in predictions if p["predicted"]]
    detections.sort(key=lambda p: p["score"], reverse=True)
    matched = set()
    for pred in detections:
        candidates = images.get(pred["image"], [])
        best_iou = 0.0
        best_index = None
        for index, gt in enumerate(candidates):
            key = (pred["image"], index)
            if key in matched:
                continue
            value = iou(pred["box"], gt["box"])
            if value > best_iou:
                best_iou = value
                best_index = index
        if best_iou >= 0.5 and best_index is not None:
            matched.add((pred["image"], best_index))
            pred["match"] = 1
            pred["iou"] = round(best_iou, 6)
        else:
            pred["match"] = 0
            pred["iou"] = round(best_iou, 6)

    total_gt = sum(len(rows) for rows in images.values())
    tp = sum(1 for pred in detections if pred["match"])
    fp = len(detections) - tp
    fn = total_gt - tp
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0

    # All-point AP from confidence-ranked TP/FP sequence.
    ap = 0.0
    if detections and total_gt:
        running_tp = 0
        running_fp = 0
        previous_recall = 0.0
        for prediction in detections:
            if prediction["match"]:
                running_tp += 1
            else:
                running_fp += 1
            recall_point = running_tp / total_gt
            precision_point = running_tp / (running_tp + running_fp)
            ap += max(0.0, recall_point - previous_recall) * precision_point
            previous_recall = max(previous_recall, recall_point)

    return {
        "total_gt": total_gt,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
        "ap_all_point": round(ap, 6),
        "map_50": round(ap, 6),
        "n_images": len(images),
        "n_detections": len(detections),
    }, detections


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", required=True, type=Path)
    parser.add_argument("--images", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "evaluation" / "results" / "object")
    parser.add_argument("--split", default="test")
    parser.add_argument("--conf", type=float, default=0.45)
    args = parser.parse_args()

    annotation_path = require_file(args.annotations, "phone box annotation CSV")
    if not args.images.exists():
        raise SystemExit(f"Missing image directory: {args.images}")

    images, image_paths = load_ground_truth(annotation_path, args.images, args.split)

    detector = ObjectDetector(
        video_source=None,
        confidence_threshold=args.conf,
        input_size=416,
        draw_annotations=False,
    )
    detector.process_every_n_frames = 1

    predictions, visuals = run_detector(images, image_paths, detector)
    metrics, detections = evaluate(images, predictions)

    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "object_predictions.csv", predictions)
    write_json(args.out / "object_metrics.json", {
        "status": "run",
        "split": args.split,
        "confidence_threshold": args.conf,
        "iou_threshold": 0.5,
        "metrics": metrics,
        "confidence_type": "YOLO class score; not a calibrated probability",
    })

    pr_curve_figure(
        [int(pred["match"]) for pred in detections],
        [pred["score"] for pred in detections],
        "Phone detection precision–recall (IoU 0.5)",
        "phone_precision_recall",
    ) if detections else None

    if visuals:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, axes = plt.subplots(1, min(3, len(visuals)), figsize=(5.0 * min(3, len(visuals)), 4.2))
        if not hasattr(axes, "__len__"):
            axes = [axes]
        for ax, (name, image, gt_rows, detections_for_image) in zip(axes, visuals[:3]):
            ax.imshow(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            for gt in gt_rows:
                x1, y1, x2, y2 = gt["box"]
                ax.add_patch(plt.Rectangle((x1, y1), x2 - x1, y2 - y1,
                                           fill=False, edgecolor="#2F6B4F", linewidth=2, label="GT"))
            for detection in detections_for_image:
                x, y, w, h = detection["box"]
                ax.add_patch(plt.Rectangle((x, y), w, h,
                                           fill=False, edgecolor="#B23A48", linewidth=2, label="Prediction"))
            ax.set_title(name, fontsize=8)
            ax.axis("off")
        fig.suptitle("Phone detections vs annotated boxes")
        save_figure(fig, "phone_detection_examples")
        plt.close(fig)

    write_status("object_status.json", {"status": "run", "split": args.split, **metrics})
    print(f"phone: n_images={metrics['n_images']} TP={metrics['tp']} FP={metrics['fp']} "
          f"FN={metrics['fn']} P={metrics['precision']:.4f} R={metrics['recall']:.4f} "
          f"F1={metrics['f1']:.4f} AP={metrics['ap_all_point']:.4f}")


if __name__ == "__main__":
    main()
