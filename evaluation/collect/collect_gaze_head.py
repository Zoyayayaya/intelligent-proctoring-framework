"""Collect labelled gaze and head frames with on-screen cues.

The script mirrors the camera exactly as the application does, saves JPEG frames,
and writes the manifest expected by ``evaluation/scripts/eval_gaze_head.py``:

    modality,frame_path,label,participant,session,split,phase

Protocol per session:

* one neutral calibration block (8 s) used for both modalities;
* gaze: centre, left, right, up, down (5 s each, first 0.8 s discarded);
* head: straight, left, right, up, down (5 s each, first 0.8 s discarded).

Run with the application stopped so it does not hold the camera:

    python evaluation/collect/collect_gaze_head.py --participant p01 --session s1
"""

from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path

import cv2

FONT = cv2.FONT_HERSHEY_SIMPLEX
WHITE = (245, 245, 245)
GREY = (150, 160, 170)
ACCENT = (120, 200, 255)
BLACK = (18, 20, 24)

GAZE_BLOCKS = [
    ("looking_at_screen", "CENTRE", "Look straight at the camera"),
    ("looking_left", "LOOK LEFT", "Move only your eyes, keep the head still"),
    ("looking_right", "LOOK RIGHT", "Move only your eyes, keep the head still"),
    ("looking_up", "LOOK UP", "Move only your eyes, keep the head still"),
    ("looking_down", "LOOK DOWN", "Move only your eyes, keep the head still"),
]

HEAD_BLOCKS = [
    ("head_straight", "STRAIGHT", "Face the camera directly"),
    ("looking_left", "TURN LEFT", "Turn your head to your left"),
    ("looking_right", "TURN RIGHT", "Turn your head to your right"),
    ("looking_up", "TILT UP", "Lift your chin slightly"),
    ("looking_down", "TILT DOWN", "Lower your chin slightly"),
]


def draw(frame, title, subtitle="", footer=""):
    canvas = cv2.flip(frame, 1)  # mirror preview
    h, w = canvas.shape[:2]
    overlay = canvas.copy()
    cv2.rectangle(overlay, (0, 0), (w, 120), BLACK, -1)
    cv2.rectangle(overlay, (0, h - 58), (w, h), BLACK, -1)
    canvas = cv2.addWeighted(overlay, 0.72, canvas, 0.28, 0)
    size = cv2.getTextSize(title, FONT, 1.35, 3)[0]
    cv2.putText(canvas, title, ((w - size[0]) // 2, 58),
                FONT, 1.35, ACCENT, 3, cv2.LINE_AA)
    if subtitle:
        size = cv2.getTextSize(subtitle, FONT, 0.58, 2)[0]
        cv2.putText(canvas, subtitle, ((w - size[0]) // 2, 96),
                    FONT, 0.58, WHITE, 2, cv2.LINE_AA)
    if footer:
        cv2.putText(canvas, footer, (24, h - 20), FONT, 0.55, WHITE, 1, cv2.LINE_AA)
    return canvas


def wait_seconds(cap, seconds, title, subtitle="", footer=""):
    """Show a static cue for a number of seconds. Returns False on ESC."""
    end = time.time() + seconds
    while time.time() < end:
        ok, frame = cap.read()
        if not ok:
            continue
        remaining = max(0.0, end - time.time())
        canvas = draw(frame, title, subtitle, footer)
        cv2.putText(canvas, f"{remaining:0.1f}s", (canvas.shape[1] - 130, 60),
                    FONT, 0.8, GREY, 2, cv2.LINE_AA)
        cv2.imshow("Labelled capture", canvas)
        if cv2.waitKey(15) & 0xFF == 27:
            return False
    return True


def capture_block(cap, seconds, settle, title, subtitle, save, row_factory):
    """Capture at camera rate, discarding the settle period."""
    start = time.time()
    saved = 0
    while time.time() - start < seconds:
        ok, frame = cap.read()
        if not ok:
            continue
        elapsed = time.time() - start
        canvas = draw(frame, title, subtitle,
                      "recording" if elapsed >= settle else "hold still")
        cv2.imshow("Labelled capture", canvas)
        if cv2.waitKey(1) & 0xFF == 27:
            return saved, False
        if elapsed >= settle:
            mirrored = cv2.flip(frame, 1)
            save(mirrored, saved)
            saved += 1
        time.sleep(1.0 / 30.0)
    return saved, True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--participant", default="p01")
    parser.add_argument("--session", default="s1")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--calibration-seconds", type=float, default=8.0)
    parser.add_argument("--block-seconds", type=float, default=5.0)
    parser.add_argument("--settle-seconds", type=float, default=0.8)
    parser.add_argument("--out", type=Path, default=Path("evaluation/datasets/gaze_head"))
    parser.add_argument("--manifest", type=Path,
                        default=Path("evaluation/annotations/gaze_head.csv"))
    args = parser.parse_args()

    manifest_path = args.manifest.resolve()
    frame_dir = (args.out / f"{args.participant}_{args.session}").resolve()
    frame_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        raise SystemExit("Camera did not open. Close the proctoring app and retry.")

    cv2.namedWindow("Labelled capture", cv2.WINDOW_NORMAL)
    cv2.setWindowProperty("Labelled capture", cv2.WND_PROP_FULLSCREEN,
                          cv2.WINDOW_FULLSCREEN)

    rows = []
    counts = {"calibration": 0, "gaze": 0, "head": 0}

    def save_frame(modality, phase, label, index):
        name = f"{args.participant}_{args.session}_{modality}_{phase}_{label}_{index:05d}.jpg"
        path = frame_dir / name
        return path

    # Intro
    ok, frame = cap.read()
    if ok:
        cv2.imshow("Labelled capture", draw(
            frame, "LABELLED CAPTURE",
            "Sit about 60 cm from the screen, face fully visible",
            "SPACE or any key to start  ·  ESC to cancel"))
        cv2.waitKey(0)

    # Calibration
    if not wait_seconds(cap, 3.0, "CALIBRATION", "Look at the centre of the screen"):
        raise SystemExit("Cancelled")
    cal_start = time.time()
    cal_frames = []
    while time.time() - cal_start < args.calibration_seconds:
        ok, frame = cap.read()
        if not ok:
            continue
        cv2.imshow("Labelled capture", draw(
            frame, "CALIBRATION", "Keep looking at the centre",
            f"{args.calibration_seconds - (time.time() - cal_start):0.1f}s remaining"))
        if cv2.waitKey(1) & 0xFF == 27:
            raise SystemExit("Cancelled")
        cal_frames.append(cv2.flip(frame, 1))
        time.sleep(1.0 / 30.0)

    for index, frame in enumerate(cal_frames):
        path = save_frame("gaze", "calibration", "looking_at_screen", index)
        cv2.imwrite(str(path), frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
        rows.append(["gaze", str(path), "looking_at_screen",
                     args.participant, args.session, "test", "calibration"])
    for index, frame in enumerate(cal_frames):
        path = save_frame("head", "calibration", "head_straight", index)
        cv2.imwrite(str(path), frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
        rows.append(["head", str(path), "head_straight",
                     args.participant, args.session, "test", "calibration"])
    counts["calibration"] = len(cal_frames)

    # Test blocks
    for modality, blocks in (("gaze", GAZE_BLOCKS), ("head", HEAD_BLOCKS)):
        for label, title, subtitle in blocks:
            if not wait_seconds(cap, 2.0, title, subtitle,
                                f"{modality} block: {label}"):
                raise SystemExit("Cancelled")
            saved = []
            start = time.time()
            while time.time() - start < args.block_seconds:
                ok, frame = cap.read()
                if not ok:
                    continue
                elapsed = time.time() - start
                cv2.imshow("Labelled capture", draw(
                    frame, title, subtitle,
                    "recording" if elapsed >= args.settle_seconds else "hold still"))
                if cv2.waitKey(1) & 0xFF == 27:
                    raise SystemExit("Cancelled")
                if elapsed >= args.settle_seconds:
                    saved.append(cv2.flip(frame, 1))
                time.sleep(1.0 / 30.0)
            for index, frame in enumerate(saved):
                path = save_frame(modality, "test", label, index)
                cv2.imwrite(str(path), frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
                rows.append([modality, str(path), label,
                             args.participant, args.session, "test", "test"])
            counts[modality] += len(saved)
            print(f"{modality:4} {label:18} saved {len(saved)} frames")

    cap.release()
    cv2.destroyAllWindows()

    with open(manifest_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["modality", "frame_path", "label", "participant",
                         "session", "split", "phase"])
        writer.writerows(rows)

    print(f"\nmanifest: {manifest_path}")
    print(f"frames:   {frame_dir}")
    print(f"counts:   {counts}")
    print("Next: python evaluation/scripts/eval_gaze_head.py "
          f"--annotations {manifest_path}")


if __name__ == "__main__":
    main()
