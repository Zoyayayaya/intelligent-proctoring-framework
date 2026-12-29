"""Parameter search for the gaze neutral zone (tuning aid, not a deliverable).

Runs the same synthetic neutral hold as `eval_gaze_synthetic.py` for a grid of
(threshold multiplier, floor) combinations and reports false labels per minute.
Also measures how far the iris must move before a direction is detected, so the
neutral zone cannot be widened into uselessness.

This script never edits `eye_tracker.py`; it wraps `calibrate_gaze` for the
duration of the search.
"""

from __future__ import annotations

import itertools
import statistics
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "verification"))

import eval_gaze_synthetic as syn  # noqa: E402
from eye_tracker import EyeTracker  # noqa: E402


def make_calibrate(factor_x, factor_y, floor_x, floor_y, stab):
    def calibrate_gaze(self, calibration_data):
        if len(calibration_data) < self.CALIBRATION_FRAMES * 0.8:
            return None, None, self.SCREEN_THRESHOLD_X, self.SCREEN_THRESHOLD_Y
        xs = [d[0] for d in calibration_data]
        ys = [d[1] for d in calibration_data]
        x_med = np.median(xs)
        y_med = np.median(ys)
        x_std = np.std(xs)
        y_std = np.std(ys)
        fx = [x for x in xs if abs(x - x_med) < 2 * x_std]
        fy = [y for y in ys if abs(y - y_med) < 2 * y_std]
        ref_x = np.mean(fx)
        ref_y = np.mean(fy)
        std_x = np.std(fx)
        std_y = np.std(fy)
        return ref_x, ref_y, max(floor_x, std_x * factor_x), max(floor_y, std_y * factor_y)
    return calibrate_gaze


def neutral_trial(h, rng, frames=300):
    h.reset()
    h.calibrate(syn.SIGMA_PX, rng)
    labels = [h.feed((0.0, 0.0), syn.SIGMA_PX, rng)[0] for _ in range(frames)]
    wrong = [l for l in labels if l not in ("looking_at_screen", "uninitialized", "no_face", "blinking")]
    return len(wrong), wrong


def detect_latency(h, rng, direction, px, max_frames=40):
    axis = 0 if direction in ("left", "right") else 1
    sign = -1.0 if direction in ("left", "up") else 1.0
    offset = (sign * px, 0.0) if axis == 0 else (0.0, sign * px)
    h.reset()
    h.calibrate(syn.SIGMA_PX, rng)
    for i in range(max_frames):
        code, _ = h.feed(offset, syn.SIGMA_PX, rng)
        if code.startswith(f"looking_{direction}"):
            return i + 1
    return None


def main() -> int:
    h = syn.Harness()
    grid = list(itertools.product((1.6, 2.5, 3.0, 3.5), (0.10, 0.18, 0.24, 0.30), (3, 6)))
    print(f"{'fac':>5} {'floor':>6} {'stab':>4} {'false/min':>10} {'runs_fp':>8} "
          f"{'L6':>5} {'R6':>5} {'U6':>5} {'D6':>5}")
    results = []
    for factor, floor, stab in grid:
        EyeTracker.calibrate_gaze = make_calibrate(
            factor, factor, max(0.08, floor * 0.8), floor, stab)
        h.tracker.STABILITY_FRAMES = stab
        total = 0
        runs_fp = 0
        for r in range(8):
            rng = np.random.default_rng(2000 + r)
            n, _ = neutral_trial(h, rng)
            total += n
            runs_fp += 1 if n else 0
        per_min = total / (8 * 300) * syn.FPS * 60
        lat = {}
        for d in ("left", "right", "up", "down"):
            rng = np.random.default_rng(900)
            lat[d] = detect_latency(h, rng, d, 6)
        results.append((factor, floor, stab, per_min, runs_fp, lat))
        print(f"{factor:5.1f} {floor:6.2f} {stab:4d} {per_min:10.1f} {runs_fp:8d} "
              f"{str(lat['left']):>5} {str(lat['right']):>5} {str(lat['up']):>5} {str(lat['down']):>5}")

    best = [r for r in results if r[3] < 2.0 and all(v is not None for v in r[5].values())]
    if best:
        best.sort(key=lambda r: (r[3], sum(r[5].values())))
        print("\nrecommended:", best[0][:3], "false/min", round(best[0][3], 2))
    else:
        print("\nno parameter set met false/min < 2 with 6 px detection on all axes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
