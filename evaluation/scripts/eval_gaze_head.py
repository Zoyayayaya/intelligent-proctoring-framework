"""Evaluate eye-gaze and head-pose classification on labelled frames.

Annotation CSV schema (one row per frame):
    modality,frame_path,label,participant,session,split,phase

- modality: gaze | head
- phase: calibration | test
- label: the ground-truth app code, e.g. looking_at_screen / looking_left /
  head_straight / looking_up
- split: train | validation | test (only test is reported by default)

The script requires a calibration phase for each participant/session. It feeds
calibration frames first, then evaluates the test frames. This avoids tuning a
model on test data: the calibration is per-session personalisation, not a
classifier fit. If calibration does not complete, the session is skipped and
reported.

Run:
    python evaluation/scripts/eval_gaze_head.py \
        --annotations evaluation/annotations/gaze_head.csv \
        --out evaluation/results/gaze_head
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from eval_common import (  # noqa: E402
    REPO_ROOT,
    classification_report,
    confusion_figure,
    bar_metrics_figure,
    require_file,
    read_csv,
    write_csv,
    write_json,
)

sys.path.insert(0, str(REPO_ROOT))

import cv2  # noqa: E402

from eye_tracker import EyeTracker  # noqa: E402
from head_detector import HeadDetector  # noqa: E402


def parse_confidence(status: str) -> float | None:
    match = re.search(r"\((\d+)%", status or "")
    return float(match.group(1)) if match else None


def group_key(row):
    return (row["modality"], row["participant"], row["session"])


def load_rows(path: Path, split: str):
    rows = read_csv(path)
    required = {"modality", "frame_path", "label", "participant", "session", "split", "phase"}
    missing = required - set(rows[0].keys() if rows else [])
    if missing:
        raise SystemExit(f"Annotation CSV is missing columns: {sorted(missing)}")
    rows = [row for row in rows if row["split"] == split]
    if not rows:
        raise SystemExit(f"No rows for split={split!r} in {path}")
    groups = defaultdict(list)
    for row in rows:
        groups[group_key(row)].append(row)
    return groups


def run_gaze(rows, flip: bool):
    tracker = EyeTracker(process_every_n_frames=1)
    calibration = [row for row in rows if row["phase"] == "calibration"]
    test = [row for row in rows if row["phase"] == "test"]
    if len(calibration) < 60:
        return [], {"error": f"need at least 60 calibration frames, got {len(calibration)}"}

    # Calibration frames populate the tracker; no labels are scored here.
    for row in calibration:
        frame = cv2.imread(row["frame_path"])
        if frame is None:
            continue
        if flip:
            frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        landmarks = tracker.detect_face(rgb).multi_face_landmarks
        tracker.process_frame(frame, face_landmarks=landmarks)

    if not tracker.calibration_complete:
        return [], {"error": "gaze calibration did not complete"}

    predictions = []
    for row in test:
        frame = cv2.imread(row["frame_path"])
        if frame is None:
            predictions.append({**row, "predicted": "missing_frame", "confidence": "", "dx": "", "dy": ""})
            continue
        if flip:
            frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        landmarks = tracker.detect_face(rgb).multi_face_landmarks
        tracker.process_frame(frame, face_landmarks=landmarks)

        left = tracker.left_gaze_history[-1] if tracker.left_gaze_history else (0.0, 0.0)
        right = tracker.right_gaze_history[-1] if tracker.right_gaze_history else (0.0, 0.0)
        avg_x = (left[0] + right[0]) / 2.0
        avg_y = (left[1] + right[1]) / 2.0
        dx = avg_x - tracker.reference_x
        dy = avg_y - tracker.reference_y
        predictions.append({
            **row,
            "predicted": tracker.get_current_gaze_code(),
            "confidence": parse_confidence(tracker.get_current_gaze_status()),
            "dx": round(dx, 6),
            "dy": round(dy, 6),
        })

    return predictions, {"calibration_frames": len(calibration), "test_frames": len(test)}


def run_head(rows, flip: bool):
    eye = EyeTracker(process_every_n_frames=1)
    head = HeadDetector(face_mesh=eye.face_mesh)
    calibration = [row for row in rows if row["phase"] == "calibration"]
    test = [row for row in rows if row["phase"] == "test"]
    if len(calibration) < 90:
        return [], {"error": f"need at least 90 calibration frames, got {len(calibration)}"}

    for row in calibration:
        frame = cv2.imread(row["frame_path"])
        if frame is None:
            continue
        if flip:
            frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        landmarks = eye.detect_face(rgb).multi_face_landmarks
        head.process_frame(frame, face_landmarks=landmarks)

    if not head.calibration_complete:
        return [], {"error": "head calibration did not complete"}

    predictions = []
    for row in test:
        frame = cv2.imread(row["frame_path"])
        if frame is None:
            predictions.append({**row, "predicted": "missing_frame", "confidence": "", "roll": "", "pitch": "", "yaw": ""})
            continue
        if flip:
            frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        landmarks = eye.detect_face(rgb).multi_face_landmarks
        height, width = frame.shape[:2]
        roll = pitch = yaw = ""
        if landmarks:
            roll, pitch, yaw, _ = head.estimate_head_pose(landmarks[0].landmark, width, height)
        head.process_frame(frame, face_landmarks=landmarks)
        predictions.append({
            **row,
            "predicted": head.head_tracking_stats["head_direction"],
            "confidence": parse_confidence(head.get_current_head_status()),
            "roll": round(float(roll), 4) if roll != "" else "",
            "pitch": round(float(pitch), 4) if pitch != "" else "",
            "yaw": round(float(yaw), 4) if yaw != "" else "",
        })

    return predictions, {"calibration_frames": len(calibration), "test_frames": len(test)}


def evaluate(predictions, modality, split, output_dir):
    usable = [row for row in predictions if row["predicted"] not in {"missing_frame", ""}]
    y_true = [row["label"] for row in usable]
    y_pred = [row["predicted"] for row in usable]
    labels = sorted(set(y_true) | set(y_pred))
    report = classification_report(y_true, y_pred, labels)

    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / f"{modality}_predictions.csv", predictions)
    write_json(output_dir / f"{modality}_metrics.json", {
        "status": "run",
        "modality": modality,
        "split": split,
        "n_predictions": len(predictions),
        "n_scored": len(usable),
        "labels": labels,
        "report": report,
        "confidence_type": "heuristic threshold-relative percentage, not a probability",
        "roc_auc": "not computed: only hard labels and heuristic confidence are exposed",
    })

    confusion_figure(
        report["confusion_matrix"],
        report["labels"],
        f"{modality.title()} confusion matrix ({split})",
        f"{modality}_confusion_matrix",
    )
    bar_metrics_figure(
        report,
        f"{modality.title()} per-class precision, recall and F1 ({split})",
        f"{modality}_class_metrics",
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "evaluation" / "results" / "gaze_head")
    parser.add_argument("--split", default="test")
    parser.add_argument("--flip", action="store_true", help="Use the same horizontal mirroring as app.py.")
    args = parser.parse_args()

    path = require_file(args.annotations, "gaze/head annotation CSV")
    groups = load_rows(path, args.split)

    per_group = {}
    all_predictions = []
    for key, rows in groups.items():
        modality, participant, session = key
        if modality == "gaze":
            predictions, info = run_gaze(rows, args.flip)
        elif modality == "head":
            predictions, info = run_head(rows, args.flip)
        else:
            predictions, info = [], {"error": f"unknown modality {modality}"}
        per_group[f"{modality}/{participant}/{session}"] = info
        all_predictions.extend(predictions)

    by_modality = defaultdict(list)
    for row in all_predictions:
        by_modality[row["modality"]].append(row)

    summaries = {}
    for modality, predictions in by_modality.items():
        summaries[modality] = evaluate(predictions, modality, args.split, args.out)

    write_json(args.out / "session_status.json", {
        "status": "run",
        "split": args.split,
        "sessions": per_group,
        "summaries": summaries,
    })

    for modality, report in summaries.items():
        print(f"{modality}: n={report['n']} accuracy={report['accuracy']:.4f} "
              f"macro_f1={report['macro']['f1']:.4f}")


if __name__ == "__main__":
    main()
