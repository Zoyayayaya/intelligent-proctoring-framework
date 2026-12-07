# Architecture

This document describes the current runtime design of the Intelligent
Proctoring Framework. It is a private handoff note, not a public API contract.

## 1. Process model

The app is a single Flask process with shared in-memory session state:

```text
app.py
├── LatestFrameCapture          one camera, newest-frame slot
├── eye_movement_detection_thread
├── face_verification_thread
├── object_detection_thread
├── stream_publisher_thread
├── audio monitor / recognition threads
└── Flask routes + /status polling
```

The camera, MediaPipe graphs and session state are process-local. Do not run
multiple Gunicorn workers: each worker would open its own camera and start an
independent analysis loop. The Dockerfile therefore uses one worker and multiple
threads.

## 2. Data flow

```text
Camera
  │  (LatestFrameCapture, one writer)
  ▼
latest frame slot ──────────────► MJPEG /video_feed
  │
  ├─► eye + head analysis (shared FaceMesh pass)
  │
  ├─► face verification worker (dlib, 1.5 s cadence)
  │      └─► MongoDB face records
  │
  └─► object detection worker (YOLOv4-tiny, 1 s cadence, phone only)

detectors + browser events
  │
  ▼
ScoringEngine (event episodes, caps, decay, EMA)
  │
  ├─► /status JSON
  │      ├─► dashboard metrics
  │      └─► AvatarController (four presentation states)
  │               └─► card label/message
  └─► risk panel / PDF report
```

The MJPEG publisher reads the latest captured frame independently of analysis,
so slow inference does not freeze the video.

## 3. Detection modules

### `eye_tracker.py`

- MediaPipe FaceMesh iris and eye landmarks.
- Horizontal/vertical gaze classification with calibration.
- Blink detection and reading metrics.
- The analysis loop can pass a shared FaceMesh result to avoid a second
  inference pass.

### `head_detector.py`

- Head pose from FaceMesh landmarks.
- Roll/pitch/yaw calibration and smoothing.
- Slight tilts are classified separately from significant head-away events.
- Straight-time metrics are accumulated once per update and capped at 100%.

### `faceverifier.py`

- dlib/`face_recognition` encodings.
- Enrolment and verification records in MongoDB (`face_verification`).
- Photos are written under `passport_photos/` at runtime.
- Verification uses consecutive match logic; confidence values are not treated
  as a 0–1 scale by the caller.

### `object_detector.py`

- OpenCV DNN with YOLOv4-tiny.
- All COCO classes except `cell phone` are discarded.
- Weights are downloaded at runtime if missing; the preferred setup path is
  `scripts/download_models.py`.

### `audio_detector.py`

- PyAudio capture plus SpeechRecognition transcription.
- Speech is recorded and shown but intentionally not scored.
- Audio starts on session start and is released on End Session.

## 4. Risk scoring (`scoring.py`)

Risk is event-based, not a per-frame classifier. Events have an episode,
deduplication window, decay and group caps. The final score is smoothed with an
EMA (`alpha = 0.5` by default).

Current groups and weights:

| Group | Events | Cap |
| --- | --- | --- |
| Identity | verification failure 35, multiple faces 30, face absent 15 | 45 |
| Attention | gaze 15, head 10 | 25 |
| Objects | phone 45 | 45 |
| Context | tab switch 10/20/30 | 30 |

`/status.risk.contributions` exposes active and decaying events. The dashboard
and avatar use only `active === true` contributions for current messages.

The scoring formula, weights and thresholds are intentional product decisions;
do not change them without approval.

## 5. Avatar state and messages (`avatar.py`)

The server-side controller is a presentation layer. It consumes the risk
snapshot and produces four states:

- `neutral` — 0–19
- `alert` — 20–49
- `warning` — 50–79
- `critical` — 80–100

Monitoring conditions (camera unavailable, identity pending, identity failed)
are exposed as a muted/monitoring state with an explanatory message, not as an
accusation.

Message priority is:

```text
phone > multiple indicators > gaze > head > tab > multiple faces
      > face absent > identity follow-up > generic
```

The controller has a 10 s message cooldown, 8 s minimum bubble display, 3 s
downgrade persistence and 10 s neutral recovery.

## 6. Dashboard and 3D avatar

The dashboard polls `/status` every 1.5 s. `renderAvatar()` sets:

```text
#avatar-card[data-state] = neutral | alert | warning | critical
#avatar-card[data-tone]  = state | muted
```

`static/avatar3d/dashboard-avatar.js` observes those attributes and maps them to
the 3D expressions:

```text
neutral  -> neutral  (green card)
alert    -> concerned (amber card)
warning  -> angry     (red card)
critical -> angry     (red card)
muted    -> neutral   (gray card)
```

The 3D avatar is a separate ES module with:

- one procedural upper-body character;
- three expression targets and staggered damping;
- an independent idle controller (blink, breathing, sway, saccades);
- a transparent canvas, DPR cap 1.5, 30 fps target;
- a `MutationObserver` adapter in the dashboard;
- an SVG fallback when WebGL is unavailable;
- disposal on `pagehide`.

No 3D frame data is sent to the backend.

## 7. Session lifecycle

`start_proctoring_session()` opens the camera and starts the background
services. `end_proctoring_session()` clears the session, stops audio, releases
the camera, resets detection state and stops the scoring session.

The frontend uses one `PollController` from `static/session_state.js`. It stops
on terminal phases and while the tab is hidden, then resumes with a fresh status
read. End Session is guarded against double submission; the tab guard posts
`/end_session` when the session is terminated.

## 8. Configuration and deployment

Runtime parameters live in `config.py` and can be overridden with `IPF_*`
environment variables. Application secrets and the MongoDB URI use:

- `FLASK_SECRET_KEY`
- `MONGODB_URI`

`.env` is loaded by `python-dotenv` and is ignored by Git. See `.env.example`.

Deployment files:

- `Dockerfile` — multi-stage build, one Gunicorn worker, 8 threads.
- `render.yaml` — Render Docker service definition.
- `build.sh` — Linux build helper.
- `Start Proctoring.bat` — Windows local launcher.

## 9. Failure modes and constraints

- No camera: session start fails cleanly; the dashboard uses monitoring states.
- No MongoDB: registration/verification fails; the rest of the UI may still
  load.
- Missing YOLO weights: the detector attempts a runtime download; use the setup
  script for a deterministic install.
- No WebGL: the 3D adapter logs the failure and leaves the SVG fallback visible.
- Hidden tab: polling and 3D rendering pause to avoid background CPU use.
- Multiple workers: unsupported because of process-local camera/session state.
