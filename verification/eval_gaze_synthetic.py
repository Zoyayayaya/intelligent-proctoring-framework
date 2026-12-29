"""Synthetic, ground-truth gaze evaluation for the classifier geometry.

What this measures
------------------
The MediaPipe FaceMesh front-end cannot be fed labelled human data here (no
labelled corpus, no human subject). But the part that decides
*left / right / up / down* consumes landmark coordinates and nothing else, so
it can be exercised end-to-end on synthetic landmarks with a known answer.

A synthetic face is built with:
  * a 16-point eye ellipse of width 30 px and height 12 px (typical for a
    640x480 face at normal seating distance),
  * MediaPipe iris landmarks (5 points) placed at a controlled offset,
  * Gaussian iris jitter whose sigma is calibrated to the neutral jitter
    measured on a live session (rel_x std = 0.0814 in docs/handoff.md), which
    corresponds to about 1 px of iris-centre landmark noise.

The real `EyeTracker.process_frame` is driven frame by frame, so the measured
behaviour includes smoothing, two-eye combination, calibration, thresholds and
the stability gate. Only face detection is simulated.

Results are **synthetic classifier validation**, not camera accuracy on human
subjects, and must never be quoted as real-world accuracy.

Run:
  python verification/eval_gaze_synthetic.py
"""

from __future__ import annotations

import csv
import json
import math
import statistics
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from eye_tracker import EyeTracker, measure_gaze  # noqa: E402

OUT = ROOT / "verification" / "results" / "gaze_synthetic"
FPS = 13.0
EYE_W, EYE_H = 30.0, 12.0
FRAME_W, FRAME_H = 640, 480
SIGMA_PX = 1.0
N_LANDMARK = 478


class Point:
    __slots__ = ("x", "y", "z")

    def __init__(self, x, y, z=0.0):
        self.x = x / FRAME_W
        self.y = y / FRAME_H
        self.z = z


def eye_ellipse(cx, cy):
    pts = []
    for k in range(16):
        theta = 2.0 * math.pi * k / 16.0
        pts.append((cx + (EYE_W / 2.0) * math.cos(theta),
                    cy + (EYE_H / 2.0) * math.sin(theta)))
    return pts


LEFT_CENTER = (300.0, 240.0)
RIGHT_CENTER = (340.0, 240.0)

# Filled from the tracker instance (the index lists are instance attributes).
LEFT_EYE_IDX: list[int] = []
RIGHT_EYE_IDX: list[int] = []
LEFT_IRIS_IDX: list[int] = []
RIGHT_IRIS_IDX: list[int] = []


def build_face(offset_x_px=0.0, offset_y_px=0.0, jitter_px=0.0, rng=None):
    coords = [(0.0, 0.0)] * N_LANDMARK
    for idx, (x, y) in zip(LEFT_EYE_IDX, eye_ellipse(*LEFT_CENTER)):
        coords[idx] = (x, y)
    for idx, (x, y) in zip(RIGHT_EYE_IDX, eye_ellipse(*RIGHT_CENTER)):
        coords[idx] = (x, y)

    jx = jy = 0.0
    if jitter_px and rng is not None:
        jx, jy = rng.normal(0.0, jitter_px, 2)

    for idx in LEFT_IRIS_IDX:
        coords[idx] = (LEFT_CENTER[0] + offset_x_px + jx,
                       LEFT_CENTER[1] + offset_y_px + jy)
    for idx in RIGHT_IRIS_IDX:
        coords[idx] = (RIGHT_CENTER[0] + offset_x_px + jx,
                       RIGHT_CENTER[1] + offset_y_px + jy)
    return SimpleNamespace(landmark=[Point(x, y) for x, y in coords])


FRAME = np.zeros((FRAME_H, FRAME_W, 3), dtype=np.uint8)


class Harness:
    """One real EyeTracker reused between runs; start_calibration() resets it."""

    def __init__(self):
        self.tracker = EyeTracker(video_source=None)
        global LEFT_EYE_IDX, RIGHT_EYE_IDX, LEFT_IRIS_IDX, RIGHT_IRIS_IDX
        LEFT_EYE_IDX = self.tracker.LEFT_EYE
        RIGHT_EYE_IDX = self.tracker.RIGHT_EYE
        LEFT_IRIS_IDX = self.tracker.LEFT_IRIS
        RIGHT_IRIS_IDX = self.tracker.RIGHT_IRIS

    def reset(self):
        self.tracker.start_calibration()

    def feed(self, offset=(0.0, 0.0), jitter=0.0, rng=None):
        self.tracker.process_frame(FRAME, face_landmarks=[build_face(
            offset[0], offset[1], jitter, rng)])
        return self.tracker.current_gaze_code, self.tracker.current_gaze_status

    def calibrate(self, jitter=SIGMA_PX, rng=None):
        for _ in range(self.tracker.CALIBRATION_FRAMES):
            self.feed((0.0, 0.0), jitter, rng)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    h = Harness()
    rng = np.random.default_rng(20261209)
    summary = {}

    # --- 1. Single-eye geometry gain ------------------------------------
    def measure(offset_x_px=0.0, offset_y_px=0.0):
        return measure_gaze(build_face(offset_x_px, offset_y_px).landmark,
                            FRAME_W, FRAME_H)

    gains = {}
    for dx in (0.0, 1.0, 2.0, 3.0):
        m = measure(dx, 0.0)
        rel_x = m.rel_x if m else 0.0
        gains[dx] = {"rel_x": round(rel_x, 4), "rel_y": round(m.rel_y, 4) if m else 0.0,
                     "pixels_for_one_rel_unit": round(dx / rel_x, 2) if rel_x else None}
    up = measure(0.0, 1.0)
    summary["geometry"] = {
        "eye_px": [EYE_W, EYE_H],
        "gain_table": gains,
        "rel_x_per_px": round(gains[1.0]["rel_x"], 4),
        "rel_y_per_px": round(up.rel_y, 4) if up else 0.0,
    }

    # --- 2. Neutral false-positive rate ---------------------------------
    runs, per_run = 25, 300
    neutral = []
    for r in range(runs):
        rng_r = np.random.default_rng(1000 + r)
        h.reset()
        h.calibrate(SIGMA_PX, rng_r)
        tx, ty = h.tracker.SCREEN_THRESHOLD_X, h.tracker.SCREEN_THRESHOLD_Y
        labels = [h.feed((0.0, 0.0), SIGMA_PX, rng_r)[0] for _ in range(per_run)]
        wrong = [lab for lab in labels if lab not in
                 ("looking_at_screen", "uninitialized", "no_face", "blinking")]
        neutral.append({
            "run": r,
            "threshold_x": round(tx, 4), "threshold_y": round(ty, 4),
            "ref_x": round(h.tracker.reference_x, 4),
            "ref_y": round(h.tracker.reference_y, 4),
            "frames": per_run, "wrong": len(wrong),
            "wrong_rate": round(len(wrong) / per_run, 4),
            "left": wrong.count("looking_left"),
            "right": wrong.count("looking_right"),
            "up": wrong.count("looking_up"),
            "down": wrong.count("looking_down"),
        })

    total_wrong = sum(n["wrong"] for n in neutral)
    total_frames = runs * per_run
    summary["neutral"] = {
        "runs": runs, "frames_per_run": per_run, "total_frames": total_frames,
        "false_labels": total_wrong,
        "false_rate": round(total_wrong / total_frames, 4),
        "false_labels_per_minute_at_13fps": round(total_wrong / total_frames * FPS * 60.0, 1),
        "mean_threshold_x": round(statistics.mean(n["threshold_x"] for n in neutral), 4),
        "mean_threshold_y": round(statistics.mean(n["threshold_y"] for n in neutral), 4),
        "runs_with_false_label": sum(1 for n in neutral if n["wrong"]),
        "direction_totals": {
            "left": sum(n["left"] for n in neutral),
            "right": sum(n["right"] for n in neutral),
            "up": sum(n["up"] for n in neutral),
            "down": sum(n["down"] for n in neutral),
        },
        "median_wrong_rate": round(statistics.median(n["wrong_rate"] for n in neutral), 4),
    }

    with open(OUT / "neutral_runs.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(neutral[0]))
        writer.writeheader()
        writer.writerows(neutral)

    # --- 3. Directional detection at known offsets ----------------------
    trials = []
    # Sign convention of `measure_gaze`: a positive pixel offset moves the
    # reported rel_x/rel_y in the opposite direction to the raw image offset.
    for direction, axis, sign in (("left", 0, 1.0), ("right", 0, -1.0),
                                  ("up", 1, 1.0), ("down", 1, -1.0)):
        for px in (0, 1, 2, 3, 4, 6, 8, 10, 12):
            offsets = []
            latencies = []
            hits = 0
            repeats = 8
            offset = (sign * px, 0.0) if axis == 0 else (0.0, sign * px)
            for k in range(repeats):
                rng_d = np.random.default_rng(5000 + k + px * 17 + axis * 101)
                h.reset()
                h.calibrate(SIGMA_PX, rng_d)
                detected_at = None
                for i in range(40):
                    code, _ = h.feed(offset, SIGMA_PX, rng_d)
                    if code.startswith(f"looking_{direction}"):
                        detected_at = i + 1
                        break
                if detected_at:
                    hits += 1
                    latencies.append(detected_at)
                offsets.append(detected_at)
            trials.append({
                "direction": direction, "offset_px": px,
                "detection_rate": round(hits / repeats, 3),
                "median_frames_to_detect": round(statistics.median(latencies), 1) if latencies else None,
                "median_seconds_to_detect": round(statistics.median(latencies) / FPS, 2) if latencies else None,
            })

    with open(OUT / "directional_trials.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(trials[0]))
        writer.writeheader()
        writer.writerows(trials)

    # --- 4. Confidence saturation ---------------------------------------
    rng_c = np.random.default_rng(77)
    h.reset()
    h.calibrate(SIGMA_PX, rng_c)
    tx = h.tracker.SCREEN_THRESHOLD_X
    conf_rows = []
    for mult in (0.0, 0.5, 1.0, 1.2, 2.0, 4.0, 8.0):
        px = mult * tx * (EYE_W / 2.5)
        status = None
        for _ in range(6):
            _, status = h.feed((px, 0.0), 0.0, rng_c)
        conf_rows.append({"multiple_of_threshold": mult,
                          "offset_px": round(px, 2),
                          "status": status})
    summary["confidence_sweep"] = conf_rows

    summary["verdict"] = {
        "neutral_false_labels": total_wrong,
        "neutral_false_rate": round(total_wrong / total_frames, 4),
        "false_per_minute": round(total_wrong / total_frames * FPS * 60.0, 1),
        "saturation_100_at_or_below_1_2x": any(
            r["status"] and "100%" in r["status"]
            and r["multiple_of_threshold"] <= 1.2 for r in conf_rows),
    }

    (OUT / "gaze_synthetic.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("== geometry ==")
    print(json.dumps(summary["geometry"], indent=2))
    print("\n== neutral hold ==")
    print(json.dumps(summary["neutral"], indent=2))
    print("\n== directional detection ==")
    for t in trials:
        print(t)
    print("\n== confidence sweep ==")
    for r in conf_rows:
        print(r)
    print("\nwrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
