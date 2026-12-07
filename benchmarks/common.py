"""Shared helpers for the benchmark scripts (no extra dependencies)."""

import ctypes
import ctypes.wintypes as wt
import os
import sys

import cv2
import numpy as np

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


class _MemStats(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD),
        ("PageFaultCount", wt.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def rss_mb():
    """Resident set size in MiB (current, peak)."""
    if os.name == "nt":
        stats = _MemStats()
        stats.cb = ctypes.sizeof(stats)
        k32 = ctypes.windll.kernel32
        k32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(_MemStats), wt.DWORD]
        if not k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(stats), stats.cb):
            raise ctypes.WinError()
        return stats.WorkingSetSize / 2**20, stats.PeakWorkingSetSize / 2**20

    current = peak = 0
    with open("/proc/self/status", "r", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("VmRSS:"):
                current = int(line.split()[1]) / 1024
            elif line.startswith("VmHWM:"):
                peak = int(line.split()[1]) / 1024
    return current, peak


def load_frames(clip_path=None, face_path=None, size=(640, 480), count=120):
    """Load a .npy clip or synthesise one from a face image.

    Returns (frames, source_label).  The synthetic clip varies brightness and
    blur so the detectors do real work without requiring a camera.
    """
    if clip_path:
        frames = np.load(clip_path)
        label = os.path.basename(clip_path)
    elif face_path:
        image = cv2.imread(face_path)
        if image is None:
            raise SystemExit(f"Could not read image: {face_path}")
        base = cv2.resize(image, size)
        frames = []
        for i in range(count):
            frame = base.copy()
            if i % 3 == 1:
                frame = cv2.convertScaleAbs(frame, alpha=1.0, beta=12)
            elif i % 3 == 2:
                frame = cv2.GaussianBlur(frame, (3, 3), 0)
            frames.append(frame)
        frames = np.stack(frames)
        label = f"synthetic from {os.path.basename(face_path)}"
    else:
        raise SystemExit("Provide --clip (a .npy frame stack) or --face (an image).")

    prepared = []
    for frame in frames:
        if frame.shape[1] != size[0] or frame.shape[0] != size[1]:
            frame = cv2.resize(frame, size)
        prepared.append(np.ascontiguousarray(frame))
    return prepared, label
