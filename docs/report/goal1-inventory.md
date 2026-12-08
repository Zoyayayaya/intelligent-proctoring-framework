# Goal 1 — Repository and Reference Inspection Brief

**Status:** complete for inspection; no report prose written and no application code modified.
**Repository:** `C:\Users\hp\Desktop\intelligent-proctoring-framework`
**Branch / HEAD:** `main` / `536b613`
**Reference PDF:** `C:\Users\hp\Downloads\proctoring\docs\project_report.pdf` (31 pages)

---

## 1. Repository inventory

The repository has **108 tracked files**. The application itself is ten Python
modules (4,849 lines), three Jinja templates, four JavaScript files and the
vendored Three.js component. The rest is tests, benchmarks, documentation,
deployment files and local agent-skill material.

| Module | Lines | Responsibility | Main dependencies |
|---|---:|---|---|
| `app.py` | 1,460 | Flask routes, session lifecycle, worker threads, MJPEG, `/status`, PDF report | Flask, OpenCV, NumPy, ReportLab, PyMongo |
| `config.py` | 106 | `IPF_*` runtime configuration and `.env` loading | `python-dotenv` (optional) |
| `frame_capture.py` | 135 | One camera thread with a latest-frame slot and FPS counter | OpenCV |
| `eye_tracker.py` | 473 | MediaPipe FaceMesh, iris landmarks, gaze calibration/classification, blink and reading metrics | MediaPipe, OpenCV, NumPy |
| `head_detector.py` | 513 | FaceMesh landmarks, head-pose angles, calibration, smoothing, direction metrics | MediaPipe, OpenCV, NumPy |
| `faceverifier.py` | 715 | dlib/face_recognition enrolment, verification, face counting, MongoDB records | dlib, `face_recognition`, PyMongo |
| `object_detector.py` | 409 | YOLOv4-tiny phone detection, NMS, detection history, CSV export | OpenCV DNN |
| `audio_detector.py` | 638 | PyAudio capture, SpeechRecognition transcript, word/sentence metrics, device tests | PyAudio, SpeechRecognition |
| `scoring.py` | 378 | Event episodes, decay, group caps, EMA, risk snapshot | standard library only |
| `avatar.py` | 296 | Four-state rule engine and message prioritisation | standard library only |
| `templates/index.html` | 319 | Dashboard, tabs, cards, controls, report form | Jinja2 |
| `templates/register.html` | 628 | Registration form and existing-student list | Jinja2 |
| `templates/student_register.html` | 78 | Legacy alternate registration page, not routed | Jinja2 |
| `static/script.js` | 1,205 | Polling, status rendering, tab switching, audio/object controls, recording, tab guard | browser APIs |
| `static/style.css` | 1,512 | Dark dashboard theme, monitor panel, tabs, responsive rules | CSS |
| `static/session_state.js` | 204 | Session phase machine and single poll controller | browser APIs |
| `static/avatar3d/*` | ~1,830 + vendor | Procedural Three.js avatar, expressions, idle motion, renderer, dashboard adapter | Three.js r187 (vendored) |

Supporting material: `tests/` (3 files, 31 tests), `benchmarks/` (3 scripts),
`docs/` (architecture, optimisation, handoff), `scripts/` (model download,
MongoDB check), `Dockerfile`, `render.yaml`, `Start Proctoring.bat`.

### Runtime topology

```text
LatestFrameCapture thread (one camera, newest frame only)
        │
        ├──► stream_publisher_thread ──► MJPEG /video_feed
        ├──► face_verification_thread ──► dlib verify + face count → MongoDB
        ├──► object_detection_thread ──► YOLOv4-tiny phone detection
        └──► eye_movement_detection_thread
                 ├── one shared MediaPipe FaceMesh pass
                 ├── EyeTracker (gaze, blink, reading metrics)
                 ├── HeadDetector (roll/pitch/yaw, direction, metrics)
                 └── once per second: ScoringEngine → AvatarController
```

`audio_detector` runs its own PyAudio/SpeechRecognition thread. Flask request
threads only read snapshots. The camera, MediaPipe graphs and session state are
process-local, so the deployment uses **one** Gunicorn worker with eight
threads.

### Routes (28)

Session/UI: `/`, `/register` (GET/POST), `/start_verification/<user_id>`,
`/select_user/<user_id>`, `/end_session`, `/tab_switch`, `/calibrate`.
Media/state: `/video_feed`, `/status`, `/reading_metrics`, `/head_metrics`,
`/verification_metrics`, `/audio_metrics`, `/object_metrics`,
`/object_detections`, `/perf_metrics`.
Controls/exports: `/delete_user/<user_id>`, `/check_headphones`,
`/test_microphone`, `/start_audio_monitoring`, `/stop_audio_monitoring`,
`/spoken_content`, `/save_spoken_content`, `/debug_audio_levels`,
`/save_object_detections`, `/toggle_object_detection`, `/generate_report`.

### Storage and artefacts

- MongoDB database `face_verification`, collection `users`: name, email, phone,
  `student_id`, `photo_path`, 128-D `face_encoding` (`Binary`), encoding version,
  registration date, verification logs.
- `passport_photos/` registration images (ignored by Git).
- `eye_tracking.log` runtime log (ignored).
- `spoken_content.json` and `object_detections.csv` export targets.
- No committed model weights; `yolov4-tiny.weights` is downloaded at runtime and
  ignored. `yolov4-tiny.cfg` and `coco_names.txt` are committed.
- No committed student photos, databases or report outputs.

---

## 2. Initial data flow

1. `LatestFrameCapture` opens the webcam once at 640×480 and continuously
   overwrites one frame slot with an increasing `frame_id`.
2. The analysis thread reads the newest frame, flips it once horizontally, and
   converts it to RGB.
3. One MediaPipe FaceMesh pass (`refine_landmarks=True`, one face) produces the
   landmark set. `EyeTracker.process_frame` and `HeadDetector.process_frame`
   consume the same landmarks, avoiding two graph runs.
4. `EyeTracker` computes iris normalisation, smoothing, calibration, gaze code
   and status string. `HeadDetector` computes roll/pitch/yaw, smooths them,
   calibrates, classifies direction and updates straight-time metrics.
5. The object worker runs YOLOv4-tiny approximately every second and keeps only
   `cell phone` detections. The face worker verifies identity and counts faces
   every 1.5 s / 5 s respectively.
6. Once per second, `_risk_snapshot()` packages verification status, face count,
   no-face flag, gaze-away flag, head-away flag and phone presence.
7. `ScoringEngine.update()` maintains event episodes, decays evidence, applies
   group caps and EMA, then returns score, category, contributions and history.
8. `AvatarController.update()` consumes that snapshot and produces
   `state`, `label`, `message`, `tone` and `monitoring`.
9. `/status` returns detector metrics plus risk and avatar snapshots. The browser
   polls it every 1.5 s, renders the cards and sets `data-state`/`data-tone` on
   the avatar card.
10. `dashboard-avatar.js` maps those attributes to the Three.js expression. The
    avatar never computes risk or classification.

---

## 3. Implemented vs incomplete features

| Feature | Status | Evidence / limitation |
|---|---|---|
| Student registration with photo and MongoDB record | Implemented | `app.py` `/register`; `faceverifier.register_user` |
| Face verification and face counting | Implemented | dlib HOG + 128-D descriptor; 10-sample buffer, 5 consecutive matches, 0.5 threshold |
| Eye-gaze estimation | Implemented, accuracy limited | Iris geometry and calibration exist; neutral gaze still produces false left/right/down labels (measured in `docs/handoff.md`) |
| Blink detection and reading metrics | Implemented | EAR < 0.15; on-screen percentage and reading sessions |
| Head-pose estimation | Implemented, labels need verification | Roll/pitch/yaw from landmarks; left/right status strings appear inverted relative to code comments |
| Phone / object detection | Implemented, phone-only | YOLOv4-tiny, COCO class `cell phone`, confidence 0.45, NMS IoU 0.4 |
| Audio capture and speech transcription | Implemented | PyAudio 16 kHz mono; Google recogniser with Sphinx fallback; word/sentence counts |
| Audio risk scoring | Not implemented | Speech is deliberately not scored; only displayed |
| Event aggregation and risk scoring | Implemented | `scoring.py`; continuous episodes, pulses, decay, caps, EMA |
| Avatar state and messages | Implemented | `avatar.py`; four states, priority, cooldowns |
| 3D avatar rendering | Implemented | Three.js procedural model, three expressions, idle motion, disposal |
| Full-width detection tabs and scrollable results | Implemented | `templates/index.html`, `static/style.css` |
| MJPEG live stream | Implemented | Shared cached JPEG per frame version |
| Session lifecycle and camera release | Implemented | `start_proctoring_session` / `end_proctoring_session` |
| Tab-switch detection and termination | Implemented | Browser blur/focus, `/tab_switch`, third switch terminates |
| Client-side WebM recording | Implemented, fragile | Canvas capture of the MJPEG image; blob link is lost on normal End Session navigation |
| PDF report | Partial | ReportLab summary; `duration` argument only appears in the title, it does not filter data |
| Post-verification face monitoring | Implemented but disabled | `IPF_FACE_MONITORING_ENABLED=false` by default |
| Face symmetry / landmark verification helpers | Experimental / unused | `verify_face_symmetry`, `verify_facial_landmarks` are not called by routes |
| Head slight-movement scoring | Not implemented | `slight_*` codes are displayed but excluded from `head_away` |
| Multi-user / proctor review console | Not implemented | Single active session per process |
| Liveness / anti-spoofing | Not implemented | No depth, challenge-response or presentation-attack check |
| Model calibration / probability output | Not implemented | Scores are heuristic; no calibrated probabilities |

---

## 4. Technology stack

### Actually imported at runtime

| Layer | Technology |
|---|---|
| Web | Flask 3, Jinja2, Werkzeug |
| Video | OpenCV (`opencv-contrib-python`) |
| Face mesh / pose | MediaPipe FaceMesh with iris refinement |
| Face recognition | dlib HOG detector, `face_recognition`, 128-D ResNet descriptor |
| Object detection | OpenCV DNN, YOLOv4-tiny, COCO labels |
| Audio | PyAudio, SpeechRecognition (Google Web Speech, Sphinx fallback) |
| Storage | MongoDB via PyMongo |
| Reporting | ReportLab |
| Configuration | `python-dotenv`, `IPF_*` environment variables |
| Frontend | Vanilla JavaScript, CSS, Three.js r187 (vendored) |

### Declared but not used by application code

`requirements.txt` is a broad environment dump: Django, Django REST framework,
MySQL connectors, TensorFlow, Torch, torchvision, Streamlit, Prophet,
scikit-learn, pandas, matplotlib, seaborn, Plotly, Ultralytics and others are
listed but not imported by the proctoring modules. This inflates installation
time and attack surface; a runtime-only requirements file is recommended.

### Deployment

Docker multi-stage build on Python 3.9, dlib compiled in the builder, one
Gunicorn worker with eight `gthread` threads on port 8000. `render.yaml` deploys
the Dockerfile. Local development uses Python 3.10 and port 5001.

---

## 5. Reference document design specification

The supplied reference is the 31-page B.E. report **“Online Exam Proctoring
System”** by Bhumit Malvi, Sanket Suhagiya and Rithwik Vedpathak. It is not the
12-page conference paper and not Khalik’s RAG paper.

### Exact identity details in the reference

| Field | Value |
|---|---|
| Project title | Online Exam Proctoring System |
| Degree | Bachelor of Engineering |
| Branch | Computer Engineering |
| Students | Bhumit Malvi (Roll No. 62), Sanket Suhagiya (76), Rithwik Vedpathak (82) |
| Guide / supervisor | Prof. Smita Jawale |
| Head of Department | Dr. Megha Trivedi |
| Principal | Dr. Harish Vankudre |
| Institution | Vidyavardhini’s College of Engineering and Technology |
| Address | K. T. Marg, Vasai Road (W.), Dist-Thane, PIN 401202 |
| Affiliation | University of Mumbai |
| Academic year | 2021–22 |

These are **reference-document details only**. The new report must use Zoya’s
real institution, supervisor, programme and academic year; none of the above may
be copied unless it is factually correct for this project.

### Page and text geometry

| Property | Measured value |
|---|---|
| Paper | A4, 595.6 × 842.0 pt (210 × 297 mm) |
| Left margin | 72 pt (1 inch); chapter pages use ~97 pt for body text |
| Right text edge | ~523–532 pt (approximately 1-inch right margin) |
| Top text start | 58–72 pt; chapter headings often begin lower on the page |
| Bottom page number | 11 pt, centred, baseline around 797 pt |
| Body font | Times New Roman 12 pt |
| Body spacing | 20.7 pt baseline-to-baseline = 1.5 line spacing |
| Paragraph | Justified; 36 pt first-line indent where used |
| Chapter number/title | Times New Roman Bold 18 pt, centred |
| Section heading | Times New Roman Bold 16 pt |
| Subsection heading | Times New Roman Bold 14 pt |
| Sub-subsection | Times New Roman Bold 12 pt |
| Preliminary headings | Times New Roman Bold 20 pt, centred |
| Captions | Times New Roman Italic 10 pt, centred |
| Code | Calibri 11 pt (pasted syntax-highlighted images) |
| Cover title | Times New Roman Bold 22 pt |
| Cover degree | Times New Roman Bold 21 pt |
| Cover names/guide | Times New Roman Bold 15 pt |
| Cover institution | Times New Roman Bold 16 pt |
| Cover logo | 141.8 × 141.7 pt, centred at y ≈ 369–511 pt |

### Structure and presentation

- Cover page (unnumbered): centred title, submission statement, degree, “By”,
  three names with roll numbers, “Under the guidance of”, guide, college logo,
  department, college, address, affiliation, academic year.
- Certificate page: `CERTIFICATE` heading, justified certification paragraph,
  guide signature line, HOD and Principal signature blocks.
- Project approval page: `Project Report Approval for B.E`, examiner lines,
  date and place blanks.
- Declaration: centred heading, justified declaration, three signature blocks
  on the right, date blank.
- Acknowledgements: centred heading, five paragraphs, signatures, date blank.
- Abstract: centred heading, two paragraphs.
- Table of Contents: three-column table (Chapter No., Title, Pg. No.); chapter
  titles bold, subsections regular, no dot leaders.
- List of Figures and List of Tables: three-column tables (number, description,
  page).
- Chapters: “Chapter N” then title, both centred bold 18 pt; numbered sections
  and subsections; body justified 12 pt/1.5.
- Captions: table captions **above** the table; figure captions **below** the
  figure; both centred italic 10 pt. Table 2.1 uses a full grid; figure 3.1 is a
  full-width process diagram.
- Page numbering: bottom centre, 11 pt. Cover unnumbered; certificate shows
  Arabic “2”; approval onward uses Roman `iii`, `iv`, …; TOC `vii`; List of
  Figures `viii`; List of Tables `ix`; chapters restart at Arabic 10.
- References: numbered `[0]`–`[4]`, hanging indent, journal titles italic.
- Final page: Publications and Competitions, 14 pt, not a chapter.

### Reference defects to avoid

1. Inconsistent preliminary numbering (`2`, then `iii`, then `vi`).
2. Chapter 1 body has a different left indent from later chapters.
3. Chapter 4 begins mid-page after code, with a large blank area.
4. Code is inserted as syntax-highlighted screenshots rather than editable text.
5. Figure 4.2 extends past the right text margin.
6. Table 2.1 uses oversized 14 pt header text.
7. Wide gaps and inconsistent vertical rhythm on title and declaration pages.

---

## 6. Information still requiring verification

| Item | Why it matters | Current evidence |
|---|---|---|
| Zoya’s exact degree, branch, roll number, institution, supervisor and academic year | Cover/certificate must be factual | Not present in the repository; do not reuse the reference’s details |
| Approved report template or department format | May override margins/fonts | None supplied |
| Whether the report must follow Mumbai University or Jamia Millia Islamia format | Changes preliminary pages and declaration wording | Repository docs mention neither |
| Exact project title for the report | Cover and abstract | Working title only: “Intelligent Proctoring Detection Framework” |
| Team members and contribution split | Certificate/declaration | Not stated |
| Ethical approval / consent for webcam data | Needed for experiments and screenshots | No approval document found |
| Dataset availability and labelling budget | Determines whether accuracy/AUC can be reported | No labelled dataset in the repository |
| Whether Khalik’s paper or the 31-page proctoring report is the primary visual reference | Body font and cover structure differ | Goal 1 evidence points to the 31-page report; Goal 5 explicitly mentions Khalik’s body font |
| Production deployment target and expected concurrency | Architecture/performance claims | Local single-process only |
| MongoDB authentication/security requirements | Privacy and deployment chapter | Local unauthenticated URI |
| Whether speech should be scored | Feature matrix and evaluation | Code intentionally excludes it |
| Exact calibration protocol used for gaze/head | Reproducibility | Automatic 60/90-frame capture, no guided prompt |

---

## 7. Verification performed

```text
$ python -m unittest discover -s tests -p "test_*.py" -v
Ran 31 tests in 0.007s
OK

$ python -m py_compile app.py avatar.py scoring.py config.py eye_tracker.py \
    head_detector.py faceverifier.py object_detector.py audio_detector.py frame_capture.py
(no output; exit 0)
```

Reference PDF: 31 pages, A4, Microsoft Word 2016, author metadata
“Sanket Suhagiya”; fonts and geometry extracted with PyMuPDF and pages 1–31
rendered for visual inspection.
