"""End-to-end analysis-loop benchmark without a live camera.

Simulates the exact work done per tick by ``app.eye_movement_detection_thread``:
one shared MediaPipe FaceMesh pass, eye + head analysis, time-gated YOLO and
face verification, and one JPEG encode per published frame.

Examples (Windows):
    .\\venv\\Scripts\\python.exe benchmarks\\bench_pipeline.py --face passport_photos\\me.jpg
    .\\venv\\Scripts\\python.exe benchmarks\\bench_pipeline.py --clip frames.npy --seconds 25 --mode verify
    set IPF_ANALYSIS_FPS=0
    .\\venv\\Scripts\\python.exe benchmarks\\bench_pipeline.py --face passport_photos\\me.jpg

Use ``--json`` to capture machine-readable results.
"""

import argparse
import json
import logging
import os
import shutil
import statistics
import sys
import tempfile
import time

import cv2
import numpy as np

from common import load_frames, rss_mb

from config import config
from eye_tracker import EyeTracker
from head_detector import HeadDetector
from faceverifier import FaceVerifier
from object_detector import ObjectDetector

logging.disable(logging.CRITICAL)


def run_scenario(label, frames, seconds, verify, verifier, user_id, probe, draw=False):
    eye = EyeTracker(process_every_n_frames=config.EYE_PROCESS_EVERY_N_FRAMES)
    head = HeadDetector(face_mesh=eye.face_mesh)
    detector = ObjectDetector(
        input_size=config.OBJECT_INPUT_SIZE,
        confidence_threshold=config.OBJECT_CONFIDENCE,
        draw_annotations=draw,
    )
    detector.process_every_n_frames = 1

    period = (1.0 / config.ANALYSIS_FPS) if config.ANALYSIS_FPS > 0 else 0.0
    stage = {"mesh": [], "eye": [], "head": [], "object": [], "verify": [], "jpeg": []}
    last_object = 0.0
    last_verify = 0.0
    index = 0
    ticks = 0
    cpu0 = time.process_time()
    wall0 = time.perf_counter()
    deadline = wall0 + seconds

    while time.perf_counter() < deadline:
        frame = cv2.flip(frames[index % len(frames)], 1)
        index += 1
        now = time.time()

        started = time.perf_counter()
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        landmarks = eye.detect_face(rgb).multi_face_landmarks
        stage["mesh"].append((time.perf_counter() - started) * 1000)

        started = time.perf_counter()
        eye.process_frame(frame, face_landmarks=landmarks)
        stage["eye"].append((time.perf_counter() - started) * 1000)

        started = time.perf_counter()
        head.process_frame(frame, face_landmarks=landmarks)
        stage["head"].append((time.perf_counter() - started) * 1000)

        if now - last_object >= config.OBJECT_INTERVAL:
            last_object = now
            started = time.perf_counter()
            detector.process_frame(frame)
            stage["object"].append((time.perf_counter() - started) * 1000)

        if verify and verifier is not None and now - last_verify >= config.FACE_VERIFY_INTERVAL:
            started = time.perf_counter()
            verifier.verify_face(probe, user_id)
            stage["verify"].append((time.perf_counter() - started) * 1000)
            last_verify = time.time()

        started = time.perf_counter()
        cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), int(config.JPEG_QUALITY)])
        stage["jpeg"].append((time.perf_counter() - started) * 1000)

        ticks += 1
        if period:
            elapsed = time.perf_counter() - wall0 - (ticks - 1) * period
            if elapsed < period:
                time.sleep(period - elapsed)

    wall = time.perf_counter() - wall0
    cpu = time.process_time() - cpu0
    rss, peak = rss_mb()
    result = {
        "scenario": label,
        "ticks": ticks,
        "wall_s": round(wall, 3),
        "analysis_fps": round(ticks / wall, 2),
        "cpu_s": round(cpu, 3),
        "cpu_percent_one_core": round(100 * cpu / wall, 1),
        "rss_mb": round(rss),
        "peak_rss_mb": round(peak),
        "stages": {
            name: {
                "calls": len(values),
                "mean_ms": round(statistics.mean(values), 2),
                "p95_ms": round(float(np.percentile(values, 95)), 2),
            }
            for name, values in stage.items() if values
        },
    }
    print(f"\n[{label}] {ticks} ticks in {wall:.2f}s = {ticks/wall:.2f} analysis/s")
    print(f"  CPU {cpu:.2f}s ({100*cpu/wall:.1f}% of one core)  RSS {rss:.0f}MB peak {peak:.0f}MB")
    for name, values in stage.items():
        if values:
            print(f"  {name:6s} n={len(values):4d} mean={statistics.mean(values):7.2f}ms "
                  f"p95={np.percentile(values, 95):7.2f}ms")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clip", help=".npy array of BGR frames")
    parser.add_argument("--face", help="face image used for synthetic frames / verification")
    parser.add_argument("--probe", help="probe image for verification (default: --face)")
    parser.add_argument("--seconds", type=float, default=15.0)
    parser.add_argument("--mode", choices=("monitor", "verify", "both"), default="both")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args()

    frames, source = load_frames(args.clip, args.face)
    probe_path = args.probe or args.face
    probe = None
    verifier = None
    user_id = None
    temp_dir = None
    if args.mode in ("verify", "both"):
        if not probe_path:
            parser.error("--face or --probe is required for verification mode")
        probe = np.ascontiguousarray(cv2.imread(probe_path))
        if probe is None:
            parser.error(f"Could not read probe image: {probe_path}")
        verifier = FaceVerifier(
            detection_upsample=config.FACE_DETECT_UPSAMPLE,
            detection_scale=config.FACE_DETECT_SCALE,
            live_encoding_samples=config.FACE_LIVE_SAMPLES,
            registration_encoding_samples=config.FACE_REGISTRATION_SAMPLES,
        )
        # delete_user() removes the photo stored in photo_path, so register a
        # disposable copy instead of the caller's file.
        temp_dir = tempfile.mkdtemp(prefix="ipf-bench-")
        registration_photo = os.path.join(temp_dir, "registration.jpg")
        shutil.copy2(probe_path, registration_photo)
        user_id = verifier.register_user(
            "Benchmark User", f"bench-{int(time.time())}@example.invalid", "000", registration_photo)
        if user_id is None:
            raise SystemExit("Could not register the benchmark face")

    init_rss, init_peak = rss_mb()
    print(f"source: {source}  analysis target: {config.ANALYSIS_FPS} fps  "
          f"RSS after init: {init_rss:.0f}MB")
    results = []
    try:
        if args.mode in ("monitor", "both"):
            results.append(run_scenario("monitor", frames, args.seconds, False, None, None, None))
        if args.mode in ("verify", "both"):
            results.append(run_scenario("verify", frames, args.seconds, True, verifier, user_id, probe))
    finally:
        if verifier is not None and user_id is not None:
            verifier.delete_user(user_id)
        if temp_dir is not None:
            shutil.rmtree(temp_dir, ignore_errors=True)

    if args.json:
        print(json.dumps({"source": source, "results": results}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
