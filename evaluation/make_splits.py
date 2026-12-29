"""Create validation/test splits from the collected labelled data.

Threshold calibration and final reporting must not use the same frames. This
script splits each class chronologically (frames were captured in order):

* validation: first 40 percent of each class - for threshold tuning;
* test: remaining 60 percent - for the reported matrix.

Calibration frames are duplicated into both splits because calibration is
per-session personalisation, not a scored label.

Run:
    python evaluation/make_splits.py
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANN = ROOT / "evaluation" / "annotations"
SHARED = ROOT / "evaluation" / "shared"


def read(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def split_gaze_head(manifest=None, prefix="gaze_head"):
    rows = read(Path(manifest) if manifest else ANN / "gaze_head.csv")
    fields = list(rows[0].keys())
    groups = defaultdict(list)
    for row in rows:
        if row["phase"] == "calibration":
            continue
        groups[(row["modality"], row["label"])].append(row)

    calibration = [row for row in rows if row["phase"] == "calibration"]
    validation = [{**row, "split": "validation"} for row in calibration]
    test = [{**row, "split": "test"} for row in calibration]

    for key, items in groups.items():
        cut = max(1, int(len(items) * 0.4))
        for row in items[:cut]:
            validation.append({**row, "split": "validation"})
        for row in items[cut:]:
            test.append({**row, "split": "test"})

    write(SHARED / f"{prefix}_validation.csv", validation, fields)
    write(SHARED / f"{prefix}_test.csv", test, fields)
    print(f"gaze/head: validation={len(validation)} test={len(test)} "
          f"(calibration duplicated in both)")


def phone_condition(path):
    parts = Path(path).name.split("_")
    if len(parts) > 3 and parts[2] in ("desk", "face") and parts[3] in ("clear", "only"):
        return f"{parts[2]}_{parts[3]}"
    return parts[2] if len(parts) > 2 else "unknown"


def split_phone():
    path = ANN / "phone_presence.csv"
    if not path.exists():
        print("phone manifest missing; skipped")
        return
    rows = read(path)
    fields = list(rows[0].keys())
    groups = defaultdict(list)
    for row in rows:
        groups[(row["label"], phone_condition(row["image"]))].append(row)

    validation, test = [], []
    for key, items in groups.items():
        cut = max(1, int(len(items) * 0.4))
        validation += [{**row, "split": "validation"} for row in items[:cut]]
        test += [{**row, "split": "test"} for row in items[cut:]]

    write(SHARED / "phone_presence_validation.csv", validation, fields)
    write(SHARED / "phone_presence_test.csv", test, fields)
    pos_val = sum(1 for row in validation if row["label"] == "1")
    pos_test = sum(1 for row in test if row["label"] == "1")
    print(f"phone: validation={len(validation)} ({pos_val} positive) "
          f"test={len(test)} ({pos_test} positive), stratified by condition")


def split_audio():
    path = ANN / "audio.csv"
    if not path.exists():
        print("audio manifest missing; skipped")
        return
    rows = read(path)
    fields = list(rows[0].keys())
    cut = max(1, int(len(rows) * 0.4))
    write(SHARED / "audio_validation.csv",
          [{**row, "split": "validation"} for row in rows[:cut]], fields)
    write(SHARED / "audio_test.csv",
          [{**row, "split": "test"} for row in rows[cut:]], fields)
    print(f"audio: validation={cut} test={len(rows) - cut}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", help="gaze/head manifest; if set, only this is split")
    parser.add_argument("--prefix", default="gaze_head_s2")
    args = parser.parse_args()
    SHARED.mkdir(parents=True, exist_ok=True)
    if args.manifest:
        split_gaze_head(args.manifest, args.prefix)
    else:
        split_gaze_head()
        split_phone()
        split_audio()
