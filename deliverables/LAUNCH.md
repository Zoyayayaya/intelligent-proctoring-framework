# Launch instructions — Intelligent Proctoring Detection Framework

Verified on 2026-12-09 on Windows 11 (Ryzen 7 7735U, 16 logical cores, 640×480
webcam, MongoDB on localhost).

## 1. Prerequisites

| Requirement | Notes |
|---|---|
| Python 3.10 | The project was developed and verified on 3.10.11 |
| MongoDB | Running on `localhost:27017`; database `face_verification` |
| Webcam | Index 0 by default (`IPF_CAMERA_INDEX` to change) |
| Microphone | Optional; audio monitoring degrades gracefully without one |
| YOLO files | `yolov4-tiny.cfg`, `yolov4-tiny.weights`, `coco_names.txt` in the project root |

The YOLO weights are 24 MB and are already in the repository. If they are
missing, the detector downloads them on first start.

## 2. Install (once)

```powershell
cd C:\Users\hp\Desktop\intelligent-proctoring-framework
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env      # set FLASK_SECRET_KEY and MONGODB_URI
```

The verified machine already has a working environment at
`C:\Users\hp\Desktop\Intelligent-Proctoring-Detection-Framework\venv`; either
use that interpreter or create a fresh one as above.

## 3. Start

```powershell
# from the project root
.\venv\Scripts\python.exe app.py
```

or double-click `Start Proctoring.bat`. The launcher uses `.\venv\Scripts\python.exe`
if it exists, then the verified environment at
`..\Intelligent-Proctoring-Detection-Framework\venv\Scripts\python.exe`, then
`python` on PATH; it starts MongoDB if the service is stopped and opens
`http://127.0.0.1:5001/`.

Open **http://127.0.0.1:5001** (not `localhost` — see §7).

On startup the app opens the camera, starts audio monitoring and loads the
models. First load takes 3–6 s because MediaPipe, dlib and YOLO initialise.

## 4. First run

1. Open `/register`.
2. Register a student: name, email, phone, student ID, passport photo (JPG/PNG).
   The photo is encoded to a 128-D dlib descriptor and stored in MongoDB.
3. The student appears under **Continue as Existing Student**; choose
   **Start Session**.
4. Keep the face centred and well lit. Verification needs 4–5 consistent checks
   (about 6–8 s). The avatar shows *Identity check* while this runs.
5. The dashboard then monitors: gaze, head pose, phone detection, speech and tab
   focus. The score updates once per second and the avatar reacts.
6. **End Session** releases camera and microphone and returns to registration.

## 5. Useful endpoints

| Endpoint | Purpose |
|---|---|
| `/` | Dashboard (redirects to registration with no session) |
| `/register` | Registration and existing-student list |
| `/start_verification/<user_id>` | Start a proctoring session |
| `/status` | Single JSON snapshot: gaze, head, audio, objects, risk, avatar |
| `/perf_metrics` | Capture/analysis FPS, dropped frames, stage latencies |
| `/object_metrics`, `/audio_metrics`, `/head_metrics` | Component detail |
| `/video_feed` | MJPEG stream |
| `/tab_switch` (POST) | Record a browser tab switch |
| `/generate_report` | Download a PDF session summary |
| `/end_session` (POST) | Stop the session and release hardware |

## 6. Configuration

All settings are environment variables read by `config.py`; invalid values fall
back to the default. The ones that matter in a demo:

```powershell
$env:IPF_ANALYSIS_FPS   = "15"     # 0 = unconstrained
$env:IPF_OBJECT_INTERVAL= "1.0"    # seconds between YOLO runs
$env:IPF_OBJECT_CONFIDENCE = "0.45"
$env:IPF_OBJECT_INPUT_SIZE = "416"
$env:IPF_FACE_VERIFY_INTERVAL = "1.5"
$env:IPF_STREAM_FPS     = "15"
$env:IPF_LOG_LEVEL      = "INFO"
```

Profiles from the optimisation report:

- **Low CPU:** `IPF_ANALYSIS_FPS=10`, `IPF_OBJECT_INTERVAL=2.0`, `IPF_STREAM_FPS=10`.
- **Max sensitivity:** `IPF_ANALYSIS_FPS=0`, `IPF_OBJECT_INTERVAL=0.5`,
  `IPF_FACE_DETECT_UPSAMPLE=1`.

## 7. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Every request takes ~2 s | You used `localhost`; on this machine it resolves to IPv6 first and the Flask dev server binds IPv4 only. Use `127.0.0.1`. Browsers are unaffected. |
| "Camera is unavailable" | Another process holds the camera (close Teams/Zoom, or a second `python app.py`). Only one server may run. |
| Video shows a dark frame with a crossed-out camera icon | Windows camera privacy block or a physical shutter. Settings → Privacy & security → Camera → allow desktop apps, or press the camera privacy key. Every detector reports "No Face" until this is fixed. |
| Identity verification fails | Face must be centred, lit and unobstructed; two consecutive consistent matches are required. Check `verification_confidence` in `/status`. |
| Phone not detected | Phone must be clearly visible, not occluded. Lower `IPF_OBJECT_INTERVAL` to 0.5 for faster scanning. |
| Audio thread errors | No microphone or PortAudio missing; the rest of the app still runs. |
| MongoDB errors on registration | `MongoDB` service not running. Start it, or point `MONGODB_URI` at a reachable instance. |

## 8. Test

```powershell
# unit tests (44)
.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"

# integration audit against the running server (33 checks)
.\venv\Scripts\python.exe verification\integration_audit.py --settle 10

# synthetic gaze validation (no camera needed)
.\venv\Scripts\python.exe verification\eval_gaze_synthetic.py

# phone-detector latency on the available stills
.\venv\Scripts\python.exe verification\verify_object_detector.py
```

## 9. Stop

`Ctrl+C` in the console, or close the `Start Proctoring` window. The app
releases the camera and microphone on exit.
