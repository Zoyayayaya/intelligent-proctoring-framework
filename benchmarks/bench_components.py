"""Per-component timings for the proctoring pipeline.

Measures the costs that drove the optimisation: shared MediaPipe FaceMesh,
eye/head analysis, YOLOv4-tiny inference, HOG face detection, dlib encoding,
verification, image preprocessing and JPEG encoding.

Example:
    .\\venv\\Scripts\\python.exe benchmarks\\bench_components.py --face passport_photos\\me.jpg
"""

import argparse
import statistics
import sys
import time

import cv2
import face_recognition
import numpy as np

from common import load_frames, rss_mb

from config import config
from eye_tracker import EyeTracker
from head_detector import HeadDetector
from faceverifier import FaceVerifier
from object_detector import ObjectDetector


def measure(label, fn, repeat=20, warmup=2):
    for _ in range(warmup):
        fn()
    samples = []
    for _ in range(repeat):
        started = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - started) * 1000)
    print(f"{label:46s} mean={statistics.mean(samples):8.2f}ms "
          f"p95={np.percentile(samples, 95):8.2f}ms max={max(samples):8.2f}ms")
    return statistics.mean(samples)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--face", required=True, help="image containing one face")
    parser.add_argument("--clip", help="optional .npy clip for object detection")
    parser.add_argument("--repeat", type=int, default=20)
    args = parser.parse_args()

    frames, source = load_frames(args.clip, args.face)
    face = frames[0]
    rgb = cv2.cvtColor(face, cv2.COLOR_BGR2RGB)
    rgb = np.ascontiguousarray(rgb)

    started = time.perf_counter()
    eye = EyeTracker(process_every_n_frames=1)
    head = HeadDetector(face_mesh=eye.face_mesh)
    detector = ObjectDetector(
        input_size=config.OBJECT_INPUT_SIZE,
        confidence_threshold=config.OBJECT_CONFIDENCE,
        draw_annotations=False,
    )
    detector.process_every_n_frames = 1
    verifier = FaceVerifier(
        detection_upsample=config.FACE_DETECT_UPSAMPLE,
        detection_scale=config.FACE_DETECT_SCALE,
        live_encoding_samples=config.FACE_LIVE_SAMPLES,
        registration_encoding_samples=config.FACE_REGISTRATION_SAMPLES,
    )
    init_time = time.perf_counter() - started
    rss, peak = rss_mb()
    print(f"source: {source}")
    print(f"init: {init_time:.2f}s  RSS {rss:.0f}MB  peak {peak:.0f}MB\n")

    landmarks = eye.detect_face(rgb).multi_face_landmarks
    if landmarks is None:
        print("WARNING: no face found in --face image; eye/head timings are trivial")

    measure("cvtColor BGR->RGB", lambda: cv2.cvtColor(face, cv2.COLOR_BGR2RGB), args.repeat)
    measure("shared FaceMesh (detect_face)", lambda: eye.detect_face(rgb), args.repeat)
    measure("eye analysis (shared landmarks)",
            lambda: eye.process_frame(face, face_landmarks=landmarks), args.repeat)
    measure("head analysis (shared landmarks)",
            lambda: head.process_frame(face, face_landmarks=landmarks), args.repeat)
    measure("YOLOv4-tiny inference",
            lambda: detector.process_frame(face), max(5, args.repeat // 4))
    measure("HOG face_locations upsample=0",
            lambda: face_recognition.face_locations(rgb, number_of_times_to_upsample=0),
            max(5, args.repeat // 4))
    measure("HOG face_locations upsample=1",
            lambda: face_recognition.face_locations(rgb, number_of_times_to_upsample=1),
            max(3, args.repeat // 8))
    locations = face_recognition.face_locations(rgb, number_of_times_to_upsample=0)
    if locations:
        measure("dlib face_encodings (one pass)",
                lambda: face_recognition.face_encodings(rgb, known_face_locations=locations,
                                                        num_jitters=1), max(5, args.repeat // 4))
    measure("preprocess_image (BGR input)",
            lambda: verifier.preprocess_image(face, input_bgr=True), args.repeat)
    measure("JPEG encode q=%d" % config.JPEG_QUALITY,
            lambda: cv2.imencode(".jpg", face, [int(cv2.IMWRITE_JPEG_QUALITY), int(config.JPEG_QUALITY)]),
            args.repeat)
    measure("get_best_face_encoding (%d sample)" % config.FACE_LIVE_SAMPLES,
            lambda: verifier.get_best_face_encoding(face, num_samples=config.FACE_LIVE_SAMPLES,
                                                    input_bgr=True),
            max(3, args.repeat // 4))

    final_rss, final_peak = rss_mb()
    print(f"\nfinal RSS {final_rss:.0f}MB peak {final_peak:.0f}MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
