# Intelligent Proctoring Framework

A Flask-based exam-proctoring prototype with computer-vision checks, an
event-based risk engine, session lifecycle management, and a Three.js virtual
invigilator in the dashboard.

This repository is a **private code-review and development handoff**. It is not
an open-source release. Runtime data (student photos, databases, reports and
logs) is intentionally excluded.

For current status, open issues and the next steps, start with
[`docs/handoff.md`](docs/handoff.md).

---

## What is in the project

- **Session lifecycle** — one camera capture source, session start/end,
  hardware release, and a frontend session state machine.
- **Vision checks** — MediaPipe FaceMesh eye/head tracking, dlib face
  verification and face counting, and YOLOv4-tiny phone detection.
- **Risk scoring** — event episodes with deduplication, decay, group caps and
  EMA smoothing in `scoring.py`.
- **Virtual invigilator** — server-side four-state message controller
  (`avatar.py`) plus a reusable Three.js 3D avatar with three expressions.
- **Dashboard** — Flask/Jinja templates and vanilla JavaScript with MJPEG video,
  polling, metrics and PDF reporting.
- **Operations** — tuning via `IPF_*` environment variables, benchmark scripts,
  Docker and Render configuration.

---

## Quick start

### 1. Prerequisites

- Python 3.10 (the local development environment uses 3.10)
- MongoDB running locally on port `27017`
- A webcam and microphone for a real session
- Network access on first run if the YOLO weights are not present

### 2. Install

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

`requirements.txt` is kept as the project’s existing full dependency list.
On Linux, dlib is installed separately by the Dockerfile.

### 3. Configure

```powershell
Copy-Item .env.example .env
```

Set at least:

| Variable | Purpose | Default |
| --- | --- | --- |
| `FLASK_SECRET_KEY` | Flask flash/session signing key | development placeholder |
| `MONGODB_URI` | MongoDB connection string | `mongodb://localhost:27017/` |

`.env` is loaded by `config.py` through `python-dotenv` and is ignored by Git.
See `config.py` for optional `IPF_*` tuning variables.

### 4. Model files

The YOLO weights are not committed. Download and verify them with:

```powershell
.\venv\Scripts\python.exe scripts\download_models.py
```

The object detector also has a runtime download fallback, but the script is the
reproducible path. `yolov4-tiny.cfg` and `coco_names.txt` are included.

### 5. Run

```powershell
.\venv\Scripts\python.exe app.py
```

Open <http://localhost:5001>. On Windows, `Start Proctoring.bat` launches the
server with the same virtual environment and starts MongoDB if needed.

The 3D avatar demo can be opened independently at:

```text
http://localhost:5001/static/avatar3d/demo.html
```

---

## Architecture

The full data flow is documented in [`docs/architecture.md`](docs/architecture.md).
At a high level:

```text
camera thread ──► latest-frame slot ──► eye/head analysis thread
                        │
                        ├──► MJPEG publisher
                        ├──► face verification worker (dlib + MongoDB)
                        └──► object detection worker (YOLOv4-tiny, phone only)

detectors ──► /status ──► risk scoring ──► avatar state controller
                                      └──► dashboard (3D avatar)
```

The 3D dashboard adapter (`static/avatar3d/dashboard-avatar.js`) maps the
server’s four avatar states to three expressions:

| Server state | 3D expression | Card background |
| --- | --- | --- |
| `neutral` | neutral | green |
| `alert` | concerned | amber |
| `warning` | angry | red |
| `critical` | angry | red |
| monitoring (`tone="muted"`) | neutral | gray |

The avatar is presentation-only. It never computes risk and never replaces the
server’s labels or messages.

---

## Project map

```text
app.py                  Flask routes, session lifecycle, workers, reporting
config.py               environment/tuning configuration
frame_capture.py        newest-frame camera capture thread
eye_tracker.py          MediaPipe eye/gaze/calibration
head_detector.py        MediaPipe head pose and metrics
faceverifier.py         dlib/face_recognition verification + MongoDB
object_detector.py      YOLOv4-tiny phone detection
audio_detector.py       microphone monitoring and speech capture
scoring.py              event-based risk engine
avatar.py               server-side four-state avatar messages
templates/              dashboard, registration, alternate registration
static/                 dashboard JS/CSS and the 3D avatar component
tests/                  avatar, gaze and head-metric regression tests
benchmarks/             component and pipeline benchmarks
docs/                   handoff status, architecture and optimization notes
scripts/                model download and MongoDB setup check
```

`templates/student_register.html` is retained as an alternate/legacy
registration page; current routes render `register.html`.

---

## 3D invigilator component

The browser-side component is self-contained under `static/avatar3d/`, with
Three.js vendored locally (r187, MIT). It has no build step and no CDN
dependency.

```js
const avatar = createAvatar({
  container: document.getElementById("avatar-container"),
  initialExpression: "neutral",
  fps: 30,
  transparent: true,
});

avatar.setExpression("concerned");
avatar.dispose();
```

Supported expressions are `neutral`, `concerned` and `angry`. See
[`static/avatar3d/README.md`](static/avatar3d/README.md) for the API,
performance notes, disposal behavior and the standalone demo.

The dashboard uses only the 3D avatar. If WebGL is unavailable, the avatar
stage shows an unavailable notice instead of a second 2D character. The 3D
context is disposed on `pagehide`, including End Session navigation.

---

## Tests and benchmarks

```powershell
# Regression tests (no webcam required)
.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"

# Python syntax check
.\venv\Scripts\python.exe -m py_compile app.py avatar.py scoring.py config.py

# MongoDB setup check
.\venv\Scripts\python.exe scripts\test_mongodb.py

# Benchmarks (see benchmarks/README.md)
.\venv\Scripts\python.exe benchmarks\bench_components.py
.\venv\Scripts\python.exe benchmarks\bench_pipeline.py
```

The current suite contains 31 tests.

---

## Configuration and runtime data

- Runtime tuning lives in `config.py` and uses `IPF_*` variables.
- Student photos are written to `passport_photos/` at runtime; the directory is
  ignored and created automatically.
- MongoDB stores verification records. There is no seeded database in Git.
- Local databases, reports, logs, screenshots and downloaded weights are
  ignored.
- The application is single-process by design: the camera, MediaPipe graphs and
  session state are process-local. The Dockerfile uses one Gunicorn worker and
  multiple threads.

---

## Known limitations

- Face verification and gaze calibration still need live tuning; identity
  checks can fail on poor camera angles or lighting.
- Phone detection uses COCO YOLOv4-tiny and may miss phones at some angles.
- Speech is recorded but not scored.
- The dashboard is desktop-first; the right-hand panel scrolls at smaller
  heights.
- The 3D avatar is stylised procedural geometry, not a scanned/photoreal face.
- This is a prototype, not a production invigilation or identity system.

---

## Collaborator workflow

- Default branch: `main`.
- Create feature branches and open pull requests for review.
- Run the regression tests before pushing.
- Do not commit `.env`, runtime data, model weights or screenshots.
- Never commit real student photos or verification records.

The repository is private and does not grant redistribution rights.
