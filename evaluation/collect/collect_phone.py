"""Collect phone-presence frames for image-level detection evaluation.

Three positive rounds at different placements and two negative rounds produce a
balanced set. Frames are mirrored like the application. The manifest is:

    image,label,split        (1 = phone visible, 0 = no phone)

Run with the application stopped:

    python evaluation/collect/collect_phone.py --participant p01 --session s1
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
GOOD = (140, 220, 160)
BLACK = (18, 20, 24)

POSITIVE_ROUNDS = [
    ("chest", "Hold the phone in front of your chest, screen facing the camera"),
    ("ear", "Hold the phone near your ear, screen toward the camera"),
    ("desk", "Place the phone on the desk, screen toward the camera"),
]

NEGATIVE_ROUNDS = [
    ("desk_clear", "Phone away. Normal desk, hands visible"),
    ("face_only", "Phone away. Face the camera normally"),
]


def draw(frame, title, subtitle, footer, colour=ACCENT):
    canvas = cv2.flip(frame, 1)  # mirror preview so framing is intuitive
    h, w = canvas.shape[:2]
    overlay = canvas.copy()
    cv2.rectangle(overlay, (0, 0), (w, 120), BLACK, -1)
    cv2.rectangle(overlay, (0, h - 58), (w, h), BLACK, -1)
    canvas = cv2.addWeighted(overlay, 0.72, canvas, 0.28, 0)
    size = cv2.getTextSize(title, FONT, 1.3, 3)[0]
    cv2.putText(canvas, title, ((w - size[0]) // 2, 52),
                FONT, 1.3, colour, 3, cv2.LINE_AA)
    if subtitle:
        size = cv2.getTextSize(subtitle, FONT, 0.58, 2)[0]
        cv2.putText(canvas, subtitle, ((w - size[0]) // 2, 92),
                    FONT, 0.58, WHITE, 2, cv2.LINE_AA)
    if footer:
        cv2.putText(canvas, footer, (24, h - 20), FONT, 0.55, WHITE, 1, cv2.LINE_AA)
    return canvas


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--participant", default="p01")
    parser.add_argument("--session", default="s1")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--positive-seconds", type=float, default=15.0)
    parser.add_argument("--negative-seconds", type=float, default=22.0)
    parser.add_argument("--interval", type=float, default=0.8)
    parser.add_argument("--out", type=Path, default=Path("evaluation/datasets/phone/images"))
    parser.add_argument("--manifest", type=Path,
                        default=Path("evaluation/annotations/phone_presence.csv"))
    args = parser.parse_args()

    image_dir = (args.out / f"{args.participant}_{args.session}")
    image_dir.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        raise SystemExit("Camera did not open. Close the proctoring app and retry.")

    cv2.namedWindow("Phone capture", cv2.WINDOW_NORMAL)
    cv2.setWindowProperty("Phone capture", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

    rows = []

    def write_manifest():
        with open(args.manifest, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["image", "label", "split"])
            writer.writerows(rows)

    ok, frame = cap.read()
    if ok:
        for remaining in range(8, 0, -1):
            cv2.imshow("Phone capture", draw(
                frame, "PHONE PRESENCE CAPTURE",
                "You will hold a phone, then put it away",
                f"Starting in {remaining}s"))
            cv2.waitKey(1000)

    def run_round(label, title, subtitle, seconds, colour):
        end = time.time() + seconds
        next_save = 0.0
        saved = 0
        while time.time() < end:
            ok, frame = cap.read()
            if not ok:
                continue
            remaining = max(0.0, end - time.time())
            cv2.imshow("Phone capture", draw(
                frame, title, subtitle,
                f"{remaining:0.1f}s remaining  ·  saved {saved}", colour))
            cv2.waitKey(1)
            now = time.time()
            if now >= next_save:
                next_save = now + args.interval
                mirrored = cv2.flip(frame, 1)
                name = f"{args.participant}_{args.session}_{label}_{saved:04d}.jpg"
                path = image_dir / name
                cv2.imwrite(str(path), mirrored, [cv2.IMWRITE_JPEG_QUALITY, 92])
                rows.append([str(path.resolve()), 1 if colour == ACCENT else 0, "test"])
                saved += 1
        return saved

    for label, subtitle in POSITIVE_ROUNDS:
        run_round(label, "PHONE VISIBLE", subtitle,
                  args.positive_seconds, ACCENT)
        write_manifest()
        print(f"positive {label:12} saved")
    for label, subtitle in NEGATIVE_ROUNDS:
        run_round(label, "PHONE AWAY", subtitle, args.negative_seconds, GOOD)
        write_manifest()
        print(f"negative {label:12} saved")

    cap.release()
    cv2.destroyAllWindows()
    write_manifest()

    pos = sum(1 for row in rows if row[1] == 1)
    print(f"\nmanifest: {args.manifest}")
    print(f"images:   {image_dir}")
    print(f"positives: {pos}  negatives: {len(rows) - pos}")
    print("Next: python evaluation/scripts/eval_phone_presence.py "
          f"--manifest {args.manifest}")


if __name__ == "__main__":
    main()
