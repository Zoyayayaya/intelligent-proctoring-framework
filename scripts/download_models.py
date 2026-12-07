#!/usr/bin/env python3
"""Download the YOLOv4-tiny model files used by object_detector.py.

The weights are intentionally not committed to Git. Run this after cloning:

    python scripts/download_models.py

The script verifies SHA-256 checksums and is safe to run repeatedly.
"""

from __future__ import annotations

import hashlib
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FILES = {
    "yolov4-tiny.weights": {
        "url": "https://github.com/AlexeyAB/darknet/releases/download/darknet_yolo_v4_pre/yolov4-tiny.weights",
        "sha256": "cf9fbfd0f6d4869b35762f56100f50ed05268084078805f0e7989efe5bb8ca87",
    },
    "yolov4-tiny.cfg": {
        "url": "https://raw.githubusercontent.com/AlexeyAB/darknet/master/cfg/yolov4-tiny.cfg",
        "sha256": "a6415c2e303f7b3647913a7bb3675f0fe7234049d8875ae7d75c01b8e4dcb854",
    },
}

CHUNK = 1024 * 1024


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(name: str, url: str, expected: str) -> None:
    destination = ROOT / name

    if destination.exists() and sha256(destination) == expected:
        print(f"{name}: already present and verified")
        return

    if destination.exists():
        print(f"{name}: checksum mismatch, re-downloading")

    print(f"{name}: downloading...")
    request = urllib.request.Request(url, headers={"User-Agent": "intelligent-proctoring-framework"})
    with urllib.request.urlopen(request, timeout=120) as response:
        with tempfile.NamedTemporaryFile(delete=False, dir=ROOT) as temp:
            temp_path = Path(temp.name)
            while True:
                chunk = response.read(CHUNK)
                if not chunk:
                    break
                temp.write(chunk)

    actual = sha256(temp_path)
    if actual != expected:
        temp_path.unlink(missing_ok=True)
        raise SystemExit(f"{name}: checksum mismatch (expected {expected}, got {actual})")

    temp_path.replace(destination)
    print(f"{name}: downloaded and verified")


def main() -> int:
    for name, spec in FILES.items():
        fetch(name, spec["url"], spec["sha256"])
    print("Model files are ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
