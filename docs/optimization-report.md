# Intelligent Proctoring Detection Framework — Performance Audit & Optimisation

**Scope:** CPU-only local deployment (AMD Ryzen 7 7735U, 16 logical cores, no
NVIDIA GPU), 640×480 webcam, MongoDB on localhost. All numbers below were
measured on this machine; absolute values will vary with CPU load, camera and
model versions.

**Deliverables:** optimised code in the repository, `config.py`,
`frame_capture.py`, reproducible benchmarks in `benchmarks/`, and this report.
No detection feature was removed. Behavioural changes and unmeasured accuracy
risks are listed in §6.

---

## 1. Architecture

### Request/UI layer

- Flask app (`app.py`) on port 5001 (`gunicorn` on 8000 in Docker).
- Routes: `/`, `/register`, `/verify`, `/status`, `/video_feed`,
  `/object_metrics`, `/object_detections`, `/audio_metrics`,
  `/toggle_object_detection`, `/save_object_detections`, `/perf_metrics`,
  `/generate_report`.
- `templates/index.html` + `static/script.js` poll `/status` every 1.5 s and
  object/audio metrics every 2–3 s; the video is an MJPEG stream.
- MongoDB database `face_verification`, collection `users`, stores the 128-D
  dlib encoding, registration metadata and verification logs.

### Detection components

| Component | Technology | Main cost |
|---|---|---|
| Eye/gaze | MediaPipe FaceMesh + iris landmarks | FaceMesh graph, landmark math |
| Head pose | MediaPipe FaceMesh + solvePnP | FaceMesh graph, solvePnP |
| Face verification | dlib HOG detector + 128-D ResNet descriptor | HOG detection + encoder |
| Object detection | YOLOv4-tiny (OpenCV DNN, CPU) | one forward pass |
| Audio | Vosk speech recognition + PyAudio | separate audio thread |

### Original per-iteration flow (baseline)

1. Main loop calls `cap.read()`.
2. `EyeTracker.process_frame()` calls `cap.read()` **again** (same
   `VideoCapture` object) and runs its own FaceMesh graph.
3. `HeadDetector.process_frame(frame.copy())` runs a **second** FaceMesh graph.
4. `ObjectDetector.process_frame(frame.copy())` runs YOLO every 10th processed
   frame and annotates a copy.
5. Every 5th processed frame, face verification runs (5 HOG detections + 5
   encoder passes, ~2.3 s).
6. `current_frame = display_frame.copy()` and the MJPEG generator copies and
   JPEG-encodes every 30 ms **per connected client**.

Cadences were frame-count based, so slower inference automatically made every
feature less frequent.

### Optimised flow

```
camera thread (30 fps) ──► latest-frame slot (drops stale frames)
                                   │
analysis thread (target 15 fps) ───┼─► flip once
                                   ├─► one shared FaceMesh pass
                                   ├─► EyeTracker (shared landmarks)
                                   ├─► HeadDetector (shared landmarks)
                                   ├─► YOLO if OBJECT_INTERVAL elapsed
                                   ├─► face verification if interval elapsed
                                   └─► publish frame + version
                                                │
MJPEG generators ◄── one JPEG per new version, shared by all clients
```

- Camera is opened once, in a dedicated capture thread.
- One MediaPipe graph is shared by eye and head detectors.
- Object and face verification are time-gated, not frame-count gated.
- Streaming re-encodes only when a new frame version is published; all clients
  reuse the cached JPEG.
- `/perf_metrics` exposes capture/analysis FPS, dropped frames, stage latency
  (EMA), and object/verification counts.

---

## 2. Baseline profile

### Method

- 120-frame clip captured at 640×480 (`frames.npy`).
- `webcam_like.jpg` derived from a passport photo for face-verification tests.
- Baseline harness exercised the original modules with the same clip/image.
- CPU from `time.process_time()` divided by wall time (percent of one logical
  core). RSS via `K32GetProcessMemoryInfo` (no `psutil` dependency).

### Baseline results

| Scenario | Iterations/s | Analysis/s | CPU (% one core) | RSS |
|---|---:|---:|---:|---:|
| Monitoring (`verification_mode=None`) | 34.3 | 17.15 | 28% | ~640 MB |
| Verification mode | 8.7 | 4.35 | 79–81% | ~640 MB |

- Initialisation: ~1.7–1.85 s; RSS after init 518–522 MB; peak ~660 MB.
- Verification: `verify_face` mean **2328 ms**; 8 calls consumed 18.9 s of a
  25.3 s run.
- Streaming: JPEG encode 1.39 ms at ~33 fps ≈ 4.4–4.6% of one core **per
  client**.

### Baseline component costs

| Component | Mean |
|---|---:|
| MediaPipe FaceMesh | 4.38 ms |
| HeadDetector (own mesh + logic) | 4.74–5.8 ms |
| EyeTracker (own mesh + logic) | 3.2–3.4 ms |
| YOLOv4-tiny inference | 131 ms |
| HOG `face_locations`, upsample=1 | 200 ms |
| HOG `face_locations`, upsample=0 | 48 ms |
| One dlib encoding pass | 413 ms |
| Five-crop encoding | 2041 ms |
| `preprocess_image` (PIL round-trip) | 3.43 ms |
| JPEG encode 640×480 | 1.39 ms |

Other baseline experiments: single-vs-average-of-5 distance 0.35–0.37;
single-vs-single under JPEG/blur/brightness 0.017–0.036; RGB-vs-BGR encoding
distance 0.137; detection at 320×240 with upsample=0 still found the face in
13 ms; parallel dlib encodings gave no speedup (GIL is not released).

---

## 3. Problems found

### Wasteful computation

1. **Two camera reads per iteration.** The main loop and `EyeTracker` both read
   the same `VideoCapture`; they could analyse different frames, and OpenCV's
   buffer accumulated stale frames when inference was slow.
2. **Two MediaPipe FaceMesh graphs** (eye and head) for the same face.
3. **Face verification was the dominant cost:** HOG at upsample=1 (200 ms),
   five shifted crops per encoding (2.0 s), 25 encoder passes per registration,
   a PIL round-trip, and a colour conversion that cancelled itself.
4. **Object detection every 10 processed frames** with an annotated copy and a
   duplicate `putText` call; annotations were built even when not displayed.
5. **Redundant frame copies:** head input, object input, published frame, and
   another copy inside the MJPEG generator.
6. **MJPEG re-encoded every 30 ms per client** (~33 fps) although analysis
   published only 8.7–17 fps; every additional viewer repeated the work.
7. **Frame-count cadences** coupled feature frequency to inference speed:
   verification every 5 processed frames meant checks were seconds apart, and a
   slow check made the next one even later.
8. **Verbose logging:** DEBUG level, per-30-frame metric f-strings, gaze changes
   logged whenever the confidence text changed, repeated audio device lists and
   “waiting for speech” messages.
9. **Service startup at import:** the audio thread started on import; camera and
   model errors were not isolated; the Docker image ran **4 Gunicorn workers**,
   each opening the camera and running an independent analysis loop.

### Correctness bugs fixed

- Gaze classifier: `dx > -adjusted_threshold_x` made almost every non-vertical
  gaze “Looking Right”. Fixed to `dx > adjusted_threshold_x`.
- Face colour pipeline: two BGR↔RGB conversions cancelled, leaving the encoder
  working in BGR. Replaced with one correct RGB conversion.
- Duplicate object label `putText`; NMS index flattening made robust.
- Stale audio “waiting” messages moved to DEBUG.

### Known issue deliberately not changed

`FaceVerifier.verify_face` returns confidence on mixed scales (0–1 in some
branches, 0–100 in others). `app.py` compares `confidence >= 0.85` and
`>= 0.70`, so a 0–100 value almost always passes the “high confidence” check.
This is pre-existing; changing it would alter verification semantics and
security behaviour, so it is documented in §6/§8 instead.

---

## 4. Changes implemented

| File | Change |
|---|---|
| `config.py` (new) | All tunables via `IPF_*` env vars: camera, analysis FPS, object cadence/input/confidence/annotations/motion gate, HOG upsample/scale, encoding samples, verification interval, stream FPS/quality/width, logging, audio autostart. |
| `frame_capture.py` (new) | `LatestFrameCapture`: one capture thread, bounded latest-frame slot, capture FPS, graceful stop. Slow analysis drops frames instead of queuing them. |
| `app.py` | Rewritten analysis loop; single capture source; shared FaceMesh; time-based object/verification; optional motion gate; one flip per frame; no per-frame copies; cached MJPEG encode shared across clients; `/perf_metrics`; idempotent `start_background_services()`; logging level from config; audio thread no longer starts at import; gaze log debounce; Docker-safe single-worker startup. |
| `eye_tracker.py` | `detect_face()` + `process_frame(frame, face_landmarks=...)`; no internal camera read when a frame is supplied; no extra copies; gaze `dx` fix; stable gaze code getter. |
| `head_detector.py` | Optional shared `face_mesh`; `process_frame(frame, face_landmarks=...)`; removed unused frame copy; lazy mesh creation for standalone use. |
| `faceverifier.py` | One preprocessing pass with correct RGB; HOG `upsample`/detection scale configurable; single-pass registration; `live_encoding_samples`/`registration_encoding_samples`; cached enrolled encoding with lock; detection downscale support; cache invalidation on delete; `get_best_face_encoding(..., preprocessed/input_bgr)`; legacy-encoding warning. |
| `object_detector.py` | Configurable input size and annotation flag; colours built once; no stored frame copy; no result-frame copy/annotations when disabled; per-object de-duplication; duplicate label fix; robust NMS indexing. |
| `audio_detector.py` | Recurring device/speech messages moved from INFO to DEBUG; less log I/O. |
| `Dockerfile` | One Gunicorn worker with 8 threads (camera/global state are process-local); healthcheck no longer depends on missing `curl`. |
| `README.md` | Performance-tuning section and Docker warning. |
| `benchmarks/` (new) | `bench_components.py`, `bench_pipeline.py`, `common.py`, `README.md`; camera-free and config-aware. |

---

## 5. Before/after measurements

### End-to-end pipeline

Measured with `benchmarks/bench_pipeline.py` on the same machine, 640×480,
default `IPF_*` values, one shared FaceMesh, HOG upsample 0, one encoding
sample, YOLO every 1 s, JPEG q80 once per published frame.

| Scenario | Analysis/s | CPU (% one core) | RSS / peak | Verification |
|---|---:|---:|---:|---|
| Baseline monitoring | 17.15 | 28% | 640 MB / 660 MB | — |
| **Optimised monitoring (no face)** | **15.0** | **24%** | **587 / 590 MB** | — |
| **Optimised monitoring (face present)** | **15.0** | **25%** | **576 / 580 MB** | — |
| Baseline verification | 4.35 | 79–81% | 640 MB / 660 MB | 2328 ms/check, 8 checks/25 s |
| **Optimised verification (no face)** | **15.0** | **58%** | **614 / 618 MB** | **620 ms/check, 12 checks/20 s** |
| **Optimised verification (face present)** | **14.7** | **60%** | **604 / 608 MB** | **488 ms/check, 10 checks/15 s** |

Key outcomes:

- **Analysis throughput during verification: 4.35 → 14.7–15.0/s (≈3.4×).**
- **Verification check latency: 2328 → 488–620 ms (≈3.8–4.8× faster).**
- **CPU during verification: 79–81% → 58–60% of one core**, despite roughly
  3–4× more checks per second.
- **Peak RSS: ~660 → ~610 MB (≈8% lower).**
- Monitoring throughput is deliberately capped at 15 fps (baseline was
  uncapped 17.15 fps) to save CPU; set `IPF_ANALYSIS_FPS=0` for maximum
  throughput.
- Init time remained in the same range (~1.7–3.0 s depending on disk/model
  warm-up); RSS after init ~482–492 MB vs 518–522 MB.

### Component measurements (optimised)

| Component | Mean |
|---|---:|
| Shared FaceMesh (face present) | 7.53 ms |
| Eye analysis with shared landmarks | 0.35 ms |
| Head analysis with shared landmarks | 0.34 ms |
| YOLOv4-tiny inference | 97–126 ms |
| HOG `face_locations`, upsample=0 | 51.9 ms |
| HOG `face_locations`, upsample=1 | 200.7 ms |
| One dlib encoding pass | 431 ms |
| `get_best_face_encoding`, 1 sample | 535 ms |
| `preprocess_image` (BGR input) | 0.59 ms |
| JPEG encode q80 | 1.0 ms |

- HOG upsample 0 is **3.9× faster** than upsample 1 (51.9 vs 200.7 ms).
- Registration: **12.10 s → 0.50 s (≈24×)**; 25 encoder passes became one.
- JPEG: 1.0 ms at 15 fps ≈ 1.5% of one core, encoded once for all clients,
  versus 1.39 ms at 33 fps ≈ 4.6% **per client**.
- YOLO inference itself is unchanged; the CPU reduction comes from the 1 s
  cadence, no annotation copy by default, and no per-frame result copies.
  Amortised object cost is roughly 10–13% of one core vs ~22% in the baseline
  monitoring loop.
- The shared FaceMesh removes a second graph invocation; the measured net
  per-tick saving is modest (~1–2 ms) because the eye/head logic itself is
  cheap. The larger win is that both detectors now see the same frame and
  landmarks.

### Validation of detection behaviour

| Check | Result |
|---|---|
| Head pose, legacy vs optimised | Identical status on clean, bright, dark, blurred, shifted and full-frame images; both “No Face Detected” on an empty frame. |
| Eye gaze, legacy vs optimised | Legacy returned “Looking Right” for near-centre gaze (the bug); optimised returns “Looking at Screen”. Unit checks: `dx>0 → right`, `dx<0 → left`, `dy>0 → up`, `dy<0 → down` (vertical labels keep the original swapped mapping). |
| Object detector | Identical classes/counts on two positive images (`person`, `tie`) and on a no-face clip (none). |
| Face verification, same identity | Clean: old distance 0.099 (90.1%) vs new 0.022 (97.8%). Mirrored: 0.130 (87.0%) vs 0.086 (91.4%). Old stored encoding vs new live encoding: 0.013–0.021. |
| Stored encodings | Old-vs-new stored distance 0.023 (128-D dlib distance); old enrolments remain compatible, but re-registration is recommended (see §6). |
| App integration | `/perf_metrics`, `/status`, `/object_metrics`, `/audio_metrics`, `/video_feed` return 200; MJPEG chunk contains a valid JPEG; capture 29.7 fps, analysis 12.4 fps with object inference every 1 s in the live smoke test. |

---

## 6. Detection trade-offs and unmeasured risks

1. **Single encoding instead of a 5-crop average.**
   - Registration and live verification now use one canonical dlib descriptor
     (`IPF_FACE_LIVE_SAMPLES=1`, `IPF_FACE_REGISTRATION_SAMPLES=1`).
   - Same-identity distances under JPEG/blur/brightness were 0.017–0.036 in
     earlier experiments, well below dlib's typical 0.6 threshold, and the
     single-encoding path measured *better* than the old path because the old
     path mixed RGB/BGR.
   - However, a single descriptor is noisier than an average. **False-accept /
     false-reject rates with multiple identities were not measured** (only one
     identity was available locally). For higher assurance, set both sample
     counts to 3; each extra sample costs ~0.43 s per check/registration.

2. **HOG upsample=0.**
   - ~3.9× faster and detected the test face down to 320×240, but small or
     distant faces in a 640×480 frame may be missed.
   - Use `IPF_FACE_DETECT_UPSAMPLE=1` if the subject can be far from the camera;
     expect ~200 ms per detection instead of ~52 ms.
   - `IPF_FACE_DETECT_SCALE < 1.0` speeds detection further but has the same
     small-face risk; default is 1.0.

3. **Object cadence 1 s.**
   - Baseline ran YOLO every 10 processed frames: ~0.6 s in monitoring, ~1.15 s
     during verification (and worse when verification slowed the loop).
   - New fixed 1 s is more frequent than baseline during verification, slightly
     less frequent in the best-case monitoring loop. An object appearing and
     disappearing within 1 s can be missed. Lower `IPF_OBJECT_INTERVAL` to
     reduce this at extra CPU cost.
   - The optional motion gate (`IPF_OBJECT_MOTION_GATE=true`) skips YOLO on a
     static scene, with a 5 s heartbeat. It is **off by default** because a
     slowly introduced object might not trigger enough motion.

4. **Analysis cap 15 fps.**
   - Reduces CPU versus the baseline's 17.15 fps monitoring loop, but events
     shorter than ~66 ms may be missed. Set `IPF_ANALYSIS_FPS=0` for maximum
     sensitivity; measured unconstrained throughput was not re-benchmarked
     after all changes, so treat 0 as “model-bound” rather than a fixed number.

5. **Streaming 15 fps / q80.**
   - Smoother than needed for the 8.7 fps baseline verification loop, less
     smooth than the old 33 fps stream. Lower `IPF_STREAM_FPS` or
     `IPF_JPEG_QUALITY` on slow networks; raise them for smoother video.
   - One encode is shared by all clients; per-client cost is now only the
     socket write.

6. **Face colour fix and legacy enrolments.**
   - The old pipeline effectively encoded in BGR; the new pipeline encodes in
     RGB. Old stored encodings and new live encodings measured 0.013–0.021
     apart, so they are compatible in this test. `_get_user_encoding()` logs a
     warning for documents without `encoding_version`; **re-register legacy
     users** to remove the ambiguity and get the corrected colour path.

7. **Gaze classifier fix.**
   - Near-centre gaze now reports “Looking at Screen” instead of “Looking
     Right”. This is a correction, but downstream rules/logs that expected the
     old (wrong) label will see different event counts. Vertical labels retain
     the original swapped mapping; it was not changed.

8. **Post-verification face monitoring remains off by default.**
   - The original code left `verification_mode=True` after registration, so the
     periodic re-check branch never ran. `IPF_FACE_MONITORING_ENABLED=false`
     preserves that. Enabling it adds one encoding (~0.5 s) per
     `IPF_FACE_MONITOR_INTERVAL` and can detect a swapped person later.

9. **Mixed confidence scales (pre-existing).**
   - `verify_face` returns 0–1 in some branches and 0–100 in others; the app
     compares against 0.85/0.70. In practice a 0–100 value such as 90 passes the
     “0.85” check immediately. This audit did not change the semantics because
     doing so would make verification stricter and could break existing
     sessions. It should be normalised in a follow-up (e.g. always 0–1, with
     thresholds re-tuned).

10. **Verification still blocks the analysis thread.**
    - A check takes ~0.5 s; during that time eye/head/object analysis pauses.
    - The “interval measured after completion” rule caps the duty cycle, but a
      separate verification worker with a frame queue would keep analysis at
      15 fps. Not implemented here to avoid adding cross-thread state.

---

## 7. Configuration guide

All settings live in `config.py` and can be overridden with environment
variables. Invalid values fall back to defaults.

| Variable | Default | Meaning / trade-off |
|---|---:|---|
| `IPF_CAMERA_INDEX` | `0` | Camera device index. |
| `IPF_FRAME_WIDTH` / `IPF_FRAME_HEIGHT` | `640` / `480` | Capture resolution. |
| `IPF_CAMERA_BUFFERSIZE` | `1` | Requested driver buffer; the app also keeps only the newest frame. |
| `IPF_ANALYSIS_FPS` | `15.0` | Analysis cap; `0` = unconstrained. |
| `IPF_EYE_PROCESS_EVERY_N_FRAMES` | `1` | Eye analysis cadence inside the loop (usually leave at 1). |
| `IPF_GAZE_LOG_DEBOUNCE` | `0.5` | Seconds a gaze label must persist before it is logged. |
| `IPF_METRICS_LOG_INTERVAL` | `60.0` | Seconds between metric log lines. |
| `IPF_OBJECT_DETECTION_ACTIVE` | `true` | Initial object-detection state. |
| `IPF_OBJECT_INTERVAL` | `1.0` | Seconds between YOLO runs. |
| `IPF_OBJECT_INPUT_SIZE` | `416` | YOLO input; 320 is faster, less accurate for small objects. |
| `IPF_OBJECT_CONFIDENCE` | `0.45` | YOLO confidence threshold. |
| `IPF_OBJECT_DRAW` | `false` | Draw boxes/labels; adds a copy and drawing cost. |
| `IPF_OBJECT_MOTION_GATE` | `false` | Skip YOLO on a static scene (blind-spot risk). |
| `IPF_OBJECT_MOTION_THRESHOLD` | `2.0` | Mean absolute grayscale difference to count as motion. |
| `IPF_OBJECT_MOTION_HEARTBEAT` | `5.0` | Force a YOLO run after this many seconds without motion. |
| `IPF_FACE_DETECT_UPSAMPLE` | `0` | HOG upsample; 1 for small faces (~4× slower). |
| `IPF_FACE_DETECT_SCALE` | `1.0` | Downscale before HOG detection; <1 faster, small-face risk. |
| `IPF_FACE_LIVE_SAMPLES` | `1` | Encodings per live check (~0.43 s each). |
| `IPF_FACE_REGISTRATION_SAMPLES` | `1` | Encodings per registration (~0.43 s each). |
| `IPF_FACE_VERIFY_INTERVAL` | `1.0` | Minimum gap after a check completes. |
| `IPF_FACE_MONITORING_ENABLED` | `false` | Periodic re-verification after success. |
| `IPF_FACE_MONITOR_INTERVAL` | `5.0` | Gap for re-verification when enabled. |
| `IPF_STREAM_FPS` | `15.0` | MJPEG cap. |
| `IPF_JPEG_QUALITY` | `80` | MJPEG quality. |
| `IPF_STREAM_WIDTH` | `640` | Downscale stream; `0` = native. |
| `IPF_LOG_LEVEL` | `INFO` | `DEBUG` is very verbose. |
| `IPF_LOG_FILE` | `eye_tracking.log` | Log path. |
| `IPF_AUDIO_AUTOSTART` | `true` | Start audio monitoring automatically. |

### Suggested profiles

- **Balanced (default):** 15 fps analysis, YOLO 1 s, HOG upsample 0, one
  encoding sample, 15 fps MJPEG.
- **Low CPU / older laptop:** `IPF_ANALYSIS_FPS=10`,
  `IPF_OBJECT_INTERVAL=2.0`, `IPF_STREAM_FPS=10`,
  `IPF_OBJECT_MOTION_GATE=true`, `IPF_FACE_VERIFY_INTERVAL=2.0`.
- **Maximum detection sensitivity:** `IPF_ANALYSIS_FPS=0`,
  `IPF_OBJECT_INTERVAL=0.5`, `IPF_FACE_DETECT_UPSAMPLE=1`,
  `IPF_FACE_LIVE_SAMPLES=3`, `IPF_FACE_REGISTRATION_SAMPLES=3`,
  `IPF_STREAM_FPS=20`.
- **Low bandwidth:** `IPF_STREAM_WIDTH=480`, `IPF_STREAM_FPS=10`,
  `IPF_JPEG_QUALITY=70`.

PowerShell:

```powershell
$env:IPF_ANALYSIS_FPS = "10"
$env:IPF_OBJECT_INTERVAL = "2.0"
$env:IPF_LOG_LEVEL = "INFO"
python app.py
```

---

## 8. Remaining bottlenecks

1. **dlib encoding (~431 ms) + HOG detection (~52 ms)** dominate verification.
   One check is ~0.5 s; dlib does not release the GIL for parallel encoding, so
   threads do not help. Options: GPU dlib/CUDA, a lighter embedding model,
   fewer checks, or detection-scale reduction (with the small-face trade-off).
2. **YOLOv4-tiny on CPU (~97–126 ms per run).** At 1 s cadence it is ~10–13% of
   one core. Options: 320×320 input, ONNX/OpenVINO, motion gate, longer
   interval.
3. **MediaPipe FaceMesh (~5.6–8.4 ms per tick)** is now run once per tick
   (~8–12% of one core at 15 fps). It is shared by eye and head, so further
   reduction requires fewer ticks or a lighter landmark model.
4. **Verification blocks the analysis thread.** A separate verification worker
   with a bounded frame queue would preserve 15 fps eye/head/object analysis
   during checks. This is the highest-value next change.
5. **Audio/Vosk** runs on its own thread and was not included in the pipeline
   CPU numbers; speech recognition can add significant CPU and latency spikes.
   Measure it separately if audio is enabled.
6. **Flask development server.** `app.run()` is single-process and not intended
   for production. Use one Gunicorn worker with threads (as in the Dockerfile)
   or Waitress; multiple workers would duplicate the camera and models.
7. **Mixed confidence scales** (see §6) mean the current thresholds are
   permissive. Normalising to 0–1 and re-tuning thresholds is a security fix,
   not a performance fix, but it should be scheduled.
8. **Legacy enrolments** without `encoding_version` still work but log a
   warning and may have been produced by the old colour path; re-register.

---

## 9. How to run and verify

### Prerequisites

- Python 3.10 virtual environment (`venv/` in this checkout).
- MongoDB running on `localhost:27017`.
- Webcam available at index 0 (or set `IPF_CAMERA_INDEX`).
- YOLO files (`yolov4-tiny.cfg`, `yolov4-tiny.weights`, `coco_names.txt`) in
  the repository root; the detector downloads them if missing.

### Start the app

```powershell
cd path\to\intelligent-proctoring-framework
.\venv\Scripts\python.exe app.py
```

Open `http://localhost:5001`. Register a user, then start the session. Runtime
counters: `http://localhost:5001/perf_metrics`.

### Configuration check

```powershell
$env:IPF_ANALYSIS_FPS = "10"
$env:IPF_OBJECT_INTERVAL = "2.5"
.\venv\Scripts\python.exe -c "from config import config; print(config.ANALYSIS_FPS, config.OBJECT_INTERVAL)"
```

### Reproduce the benchmarks

```powershell
$env:PYTHONPATH = (Get-Location).Path
.\venv\Scripts\python.exe benchmarks\bench_components.py --face passport_photos\your_photo.jpg
.\venv\Scripts\python.exe benchmarks\bench_pipeline.py --face passport_photos\your_photo.jpg --seconds 15
.\venv\Scripts\python.exe benchmarks\bench_pipeline.py --clip frames.npy --face passport_photos\your_photo.jpg --seconds 25
```

See `benchmarks/README.md` for details. The pipeline benchmark copies the
registration image to a temporary directory before registering, so it does not
delete your source file.

### Docker

The provided `Dockerfile` runs **one** Gunicorn worker with 8 threads. Give the
container access to the camera, for example:

```bash
docker run --device /dev/video0 -p 8000:8000 <image>
```

Do not increase `--workers`: each worker would open its own camera and run an
independent analysis loop with separate session state.

### Validation performed

- `py_compile` on all modified modules and benchmark scripts.
- Live app smoke test: camera capture, analysis loop, MJPEG stream,
  `/perf_metrics`, `/status`, `/object_metrics`, `/audio_metrics`.
- Legacy-vs-optimised comparisons on identical frames for head pose, eye gaze,
  object detection and face distances (results in §5).
- Temporary Mongo users were created and deleted; no test users remain.
- Configuration env overrides verified.

### After deploying

1. Call `/perf_metrics` during a session; expect `analysis_fps` near
   `IPF_ANALYSIS_FPS` and `dropped_frames` increasing when analysis is slower
   than capture (that is the intended latest-frame behaviour).
2. If verification latency is too high, raise `IPF_FACE_VERIFY_INTERVAL` or
   lower `IPF_FACE_DETECT_SCALE`; if small faces are missed, set
   `IPF_FACE_DETECT_UPSAMPLE=1`.
3. Re-register users created before this change (legacy `encoding_version`).
4. Keep `IPF_LOG_LEVEL=INFO` in production; DEBUG writes per-frame detail.
