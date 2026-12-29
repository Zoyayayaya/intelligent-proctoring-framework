"""Target-based gaze and head capture (post-fix session).

The first session used verbal cues. Two problems appeared: eye-only up/down
movement rarely crossed the vertical threshold, and "turn left" produced roll
rather than yaw. This collector uses a visible target dot so the movement is
larger and unambiguous, and keeps a small camera preview for framing.

Output schema matches eval_gaze_head.py. Use a new session id (default s2) so
this set is independent of any frames used for threshold tuning.

Run:
    python evaluation/collect/collect_gaze_head_targets.py --participant p01 --session s2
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
DOT = (80, 120, 255)
BLACK = (16, 18, 22)

TARGETS = {
    "centre": (320, 240),
    "left": (120, 240),
    "right": (520, 240),
    "up": (320, 80),
    "down": (320, 400),
}

GAZE_BLOCKS = [
    ("looking_at_screen", "centre", "Follow the dot with your eyes only"),
    ("looking_left", "left", "Follow the dot with your eyes only"),
    ("looking_right", "right", "Follow the dot with your eyes only"),
    ("looking_up", "up", "Follow the dot with your eyes only"),
    ("looking_down", "down", "Follow the dot with your eyes only"),
]

HEAD_BLOCKS = [
    ("head_straight", "centre", "Face the dot, head level"),
    ("looking_left", "left", "Turn your head toward the dot"),
    ("looking_right", "right", "Turn your head toward the dot"),
    ("looking_up", "up", "Tilt your head toward the dot"),
    ("looking_down", "down", "Tilt your head toward the dot"),
]


def compose(frame, title, subtitle, target, footer):
    canvas = frame.copy()
    canvas[:] = BLACK
    h, w = canvas.shape[:2]

    # target dot and ring
    x, y = TARGETS[target]
    cv2.circle(canvas, (x, y), 18, (60, 70, 90), 2, cv2.LINE_AA)
    cv2.circle(canvas, (x, y), 9, DOT, -1, cv2.LINE_AA)

    # mirrored preview, bottom-left
    preview = cv2.flip(frame, 1)
    preview = cv2.resize(preview, (200, 150))
    canvas[300:450, 10:210] = preview
    cv2.rectangle(canvas, (10, 300), (210, 450), GREY, 1)

    size = cv2.getTextSize(title, FONT, 1.1, 2)[0]
    cv2.putText(canvas, title, ((w - size[0]) // 2, 35),
                FONT, 1.1, ACCENT, 2, cv2.LINE_AA)
    size = cv2.getTextSize(subtitle, FONT, 0.55, 1)[0]
    cv2.putText(canvas, subtitle, ((w - size[0]) // 2, 65),
                FONT, 0.55, WHITE, 1, cv2.LINE_AA)
    if footer:
        cv2.putText(canvas, footer, (230, 470), FONT, 0.5, GREY, 1, cv2.LINE_AA)
    return canvas


def wait(cap, seconds, title, subtitle, target, footer):
    end = time.time() + seconds
    while time.time() < end:
        ok, frame = cap.read()
        if not ok:
            continue
        canvas = compose(frame, title, subtitle, target,
                         f"{footer}  {max(0.0, end - time.time()):0.1f}s")
        cv2.imshow("Target capture", canvas)
        cv2.waitKey(10)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--participant", default="p01")
    parser.add_argument("--session", default="s2")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--calibration-seconds", type=float, default=8.0)
    parser.add_argument("--block-seconds", type=float, default=5.0)
    parser.add_argument("--settle-seconds", type=float, default=0.8)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--out", type=Path, default=Path("evaluation/datasets/gaze_head"))
    parser.add_argument("--manifest", type=Path,
                        default=Path("evaluation/annotations/gaze_head_s2.csv"))
    args = parser.parse_args()

    frame_dir = (args.out / f"{args.participant}_{args.session}").resolve()
    frame_dir.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        raise SystemExit("Camera did not open. Close the proctoring app and retry.")

    cv2.namedWindow("Target capture", cv2.WINDOW_NORMAL)
    cv2.setWindowProperty("Target capture", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

    rows = []

    def capture(label, modality, seconds, title, subtitle, target):
        saved = []
        start = time.time()
        while time.time() - start < seconds:
            ok, frame = cap.read()
            if not ok:
                continue
            elapsed = time.time() - start
            canvas = compose(frame, title, subtitle, target,
                             "hold still" if elapsed < args.settle_seconds else "recording")
            cv2.imshow("Target capture", canvas)
            cv2.waitKey(1)
            if elapsed >= args.settle_seconds:
                saved.append(cv2.flip(frame, 1))
            time.sleep(1.0 / 30.0)
        for index, image in enumerate(saved):
            name = f"{args.participant}_{args.session}_{modality}_{label}_{index:05d}.jpg"
            path = frame_dir / name
            cv2.imwrite(str(path), image, [cv2.IMWRITE_JPEG_QUALITY, 92])
            rows.append([modality, str(path), label, args.participant,
                         args.session, "test", "test"])
        return len(saved)

    # wait for the participant, then a short countdown
    ok, frame = cap.read()
    if ok:
        cv2.imshow("Target capture", compose(
            frame, "TARGET CAPTURE",
            "Sit in frame, keep your eyes open",
            "centre", "Press any key when ready  ·  ESC to cancel"))
        key = cv2.waitKey(0) & 0xFF
        if key == 27:
            cap.release()
            cv2.destroyAllWindows()
            raise SystemExit("Cancelled before start")
        for remaining in range(3, 0, -1):
            cv2.imshow("Target capture", compose(
                frame, "TARGET CAPTURE", "Look at the dot, keep your face in frame",
                "centre", f"starting in {remaining}s"))
            cv2.waitKey(1000)

    # calibration
    wait(cap, 3.0, "CALIBRATION", "Look at the centre dot", "centre", "")
    calibration = []
    start = time.time()
    while time.time() - start < args.calibration_seconds:
        ok, frame = cap.read()
        if not ok:
            continue
        cv2.imshow("Target capture", compose(
            frame, "CALIBRATION", "Keep looking at the centre dot", "centre",
            f"{args.calibration_seconds - (time.time() - start):0.1f}s"))
        cv2.waitKey(1)
        calibration.append(cv2.flip(frame, 1))
        time.sleep(1.0 / 30.0)

    for index, image in enumerate(calibration):
        for modality, label in (("gaze", "looking_at_screen"), ("head", "head_straight")):
            name = f"{args.participant}_{args.session}_{modality}_calibration_{index:05d}.jpg"
            path = frame_dir / name
            cv2.imwrite(str(path), image, [cv2.IMWRITE_JPEG_QUALITY, 92])
            rows.append([modality, str(path), label, args.participant,
                         args.session, "test", "calibration"])

    for modality, blocks in (("gaze", GAZE_BLOCKS), ("head", HEAD_BLOCKS)):
        for repeat in range(args.repeats):
            for label, target, subtitle in blocks:
                wait(cap, 2.0, f"{modality.upper()}  {'EYES' if modality == 'gaze' else 'HEAD'}",
                     subtitle, target, f"repeat {repeat + 1}/{args.repeats}")
                count = capture(label, modality, args.block_seconds,
                                label.replace("_", " ").upper(), subtitle, target)
                print(f"{modality:4} {label:18} repeat {repeat + 1}  saved {count}")

    cap.release()
    cv2.destroyAllWindows()

    with open(args.manifest, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["modality", "frame_path", "label", "participant",
                         "session", "split", "phase"])
        writer.writerows(rows)

    print(f"\nmanifest: {args.manifest}")
    print(f"frames:   {frame_dir}")


if __name__ == "__main__":
    main()
