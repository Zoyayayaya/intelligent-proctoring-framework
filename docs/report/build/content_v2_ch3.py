"""Chapter 3: system design and implementation."""

from pathlib import Path

from model import chapter, section, subsection, p, bullet, eq, table, figure, note

BASE = Path(__file__).resolve().parents[1]
FIG = BASE / "figures"
ASSETS = BASE / "assets"

chapter(3, "System Design and Implementation")

section("3.1", "Requirements Summary")
p("Four stakeholders shape the design: the candidate needs a session that starts "
  "quickly and does not accuse; the invigilator needs reviewable evidence rather "
  "than a black-box verdict; the institution needs auditability, data protection "
  "and commodity hardware; and the developer needs independently testable modules. "
  "Table 3.1 condenses the resulting requirements.")
table("Table 3.1: Principal functional and non-functional requirements",
      ["ID", "Requirement", "Target or constraint"],
      [
          ["FR1-2", "Register a student with a photograph and start a session", "Face encoding stored locally"],
          ["FR3", "Verify the live face against the enrolled encoding", "Within a 20 s window"],
          ["FR4-5", "Estimate gaze direction and head orientation from one stream", "One shared FaceMesh pass"],
          ["FR6", "Detect a mobile phone in the frame", "1 s cadence, CPU inference"],
          ["FR7", "Monitor audio and transcribe detected speech", "Not scored"],
          ["FR8-9", "Score behaviour and drive a virtual invigilator", "Every point traceable"],
          ["FR10", "Expose evidence, controls and a downloadable report", "Single dashboard"],
          ["NFR1-2", "Analysis rate and feedback latency", "At least 10 fps; state change within 3 s"],
          ["NFR3-4", "Resource use and explainability", "8 GB RAM, no discrete GPU; named contributions"],
          ["NFR5-7", "Safety, privacy and testability", "No score before verification; local data; camera-free tests"],
      ],
      ["l", "l", "l"])

section("3.2", "System Architecture")
p("The system is a single Python process organised into four layers (Figure 3.1). "
  "The client layer is a browser running the dashboard, the MJPEG stream and the "
  "Three.js avatar. The application layer is Flask: routes, session state, the "
  "scoring engine and the avatar controller. The worker layer contains the "
  "capture, analysis, verification, object, stream and audio threads. The model "
  "and device layer contains the camera, the microphone and the pre-trained "
  "models.")
figure(FIG / "fig-4-1-architecture.png",
       "Figure 3.1: Layered architecture of the framework", width=5.5)
p("The layers communicate through shared memory rather than message queues. The "
  "capture thread publishes the newest frame and a monotonically increasing frame "
  "identifier; consumers read the newest frame and ignore stale ones. Six "
  "background threads run inside the Flask process. Capture runs at the camera "
  "rate and keeps only the latest frame; analysis consumes that frame at a 15 fps "
  "target, performs one FaceMesh pass, runs eye and head analysis, updates the "
  "score once per second and publishes the annotated frame; the stream publisher "
  "encodes JPEG independently of analysis; face verification runs at a 1.5 s "
  "cadence during verification and counts faces every 5 s; object detection runs "
  "once per second; and the audio thread maintains the microphone stream. Request "
  "threads serve status and metrics without holding the analysis lock.")
p("The design has four explicit trade-offs. A single process with shared memory "
  "gives low latency and simple deployment but supports one active session and no "
  "horizontal scaling. Sharing one FaceMesh pass roughly halves landmark cost but "
  "couples gaze and head confidence. Rule-based scoring is auditable but "
  "uncalibrated, and CPU-only models trade accuracy and cadence for portability.")

section("3.3", "End-to-End Workflow")
p("Figure 3.2 traces the candidate journey. Registration stores the encoding; the "
  "session then opens the camera, verifies identity, calibrates both trackers and "
  "enters monitoring. Detector outputs are assembled once per second into one "
  "snapshot, which is the only interface between detection and scoring. The "
  "resulting risk snapshot drives the avatar and is stored in session state for "
  "the dashboard. Ending the session releases the camera and microphone and "
  "restores the registration page.")
figure(FIG / "fig-v2-workflow.png",
       "Figure 3.2: End-to-end candidate and data workflow", width=5.3)
p("The session is a finite state machine rather than a set of booleans: the phase "
  "is derived from the latest status payload, and one controller owns polling and "
  "stops at a terminal phase, so requests cannot outlive the session.")

section("3.4", "Detection Modules")
p("Table 3.2 lists the modules and the output each one contributes to a "
  "session.")
table("Table 3.2: Module inventory",
      ["Module", "Responsibility", "Key output"],
      [
          ["`app.py`", "Routes, session lifecycle, workers, snapshot assembly", "HTTP API and MJPEG"],
          ["`frame_capture.py`", "Latest-frame capture thread", "Frame and frame id"],
          ["`faceverifier.py`", "Enrolment, encoding, verification, face count", "Match and similarity"],
          ["`eye_tracker.py`, `gaze.py`", "Iris geometry, calibration, gaze class", "Gaze code and status"],
          ["`head_detector.py`", "Landmark pose, calibration, direction class", "Head code and angles"],
          ["`object_detector.py`", "YOLOv4-tiny phone detection", "Boxes and confidence"],
          ["`audio_detector.py`", "Microphone capture and transcription", "Words and sentences"],
          ["`scoring.py`, `avatar.py`", "Episode scoring; state and message rules", "Risk and avatar snapshots"],
      ],
      ["l", "l", "l"])

subsection("3.4.1", "Face Verification")
p("Enrolment and verification share one pipeline. The frame is converted to RGB "
  "and passed to dlib's histogram-of-oriented-gradients detector with zero "
  "upsampling. The largest usable face is cropped, aligned and encoded by dlib's "
  "ResNet into a 128-dimensional descriptor, and verification compares the live "
  "descriptor with the enrolled one by Euclidean distance:")
eq("d = ||f_{q} - f_{e}||_{2}        c = 1 - d", "3.1")
p("The similarity c is not a calibrated probability. The verifier keeps the last "
  "three similarities in a 30 s window; their mean must reach 0.5 and two "
  "consecutive checks must succeed. A 20 s application window bounds the process: "
  "if it expires with a maximum similarity of at least 70 percent the session is "
  "marked verified, otherwise it is marked failed and the behavioural score is "
  "withheld. There is no liveness detection, so a photograph or a replay can pass "
  "the check.")

subsection("3.4.2", "Eye-Gaze Estimation")
p("Gaze is estimated from iris position relative to the eye opening. FaceMesh with "
  "refined landmarks supplies sixteen eye-contour points and five iris points per "
  "eye. The iris centre is compared with the eye centre and projected onto that "
  "eye's own axes, so a rolled head does not shift the reading. The horizontal "
  "offset is divided by eye width; the vertical offset is divided by lid height, "
  "floored at 22 percent of the eye width so that a narrowed eye cannot amplify a "
  "two-pixel wobble into a glance:")
eq("r_{x} = (x_{i} - x_{c}) / w        r_{y} = (y_{i} - y_{c}) / max(h, 0.22w)", "3.2")
p("Each eye is scored for quality from its width, the iris position inside the eye "
  "box and its eye-aspect ratio; the two eyes are combined as a quality-weighted "
  "average, and a large disagreement halves the quality instead of letting one bad "
  "landmark pull the estimate. A closed eye is reported as a blink, and a frame "
  "whose quality falls below 0.30 is reported as uncertain.")
p("Calibration collects 45 usable frames. The reference is the median of each axis "
  "and the spread is the median absolute deviation scaled to a standard deviation, "
  "both of which resist blinks and saccades. The horizontal dead zone is")
eq("D_{x} = clip(max(0.09, 4 x 1.4826 x MAD_{x}), 0.09, 0.30)", "3.3")
p("and the vertical dead zone uses a 0.12 floor and a 0.42 ceiling. The excursion "
  "is mapped onto a full-scale point at 0.20 horizontally and 0.18 vertically. A "
  "direction is entered when the normalised excursion exceeds 1.0 and dominates "
  "the other axis, and left only when it falls below 0.65 of the dead zone. It "
  "must persist for 0.35 s, and the return to centre for 0.20 s. Measurements are "
  "smoothed exponentially at alpha 0.35, and a gap longer than 0.6 s re-seeds the "
  "filter. Beyond 12 degrees of head yaw or pitch the head detector owns the "
  "signal and gaze becomes uncertain. Confidence is a bounded heuristic: 52 to 95 "
  "percent for a direction, never 100.")

subsection("3.4.3", "Head-Pose Estimation")
p("Head pose is derived geometrically rather than by fitting a 3D model. Eye "
  "centres define a horizontal axis, forehead and chin define a vertical axis, and "
  "their cross product gives the face normal:")
eq("h = (E_{R} - E_{L})/||E_{R} - E_{L}||,  v = (C - F)/||C - F||,  n = h x v", "3.4")
eq("roll = atan2(h_{y}, h_{x}),  pitch = asin(n_{y}),  yaw = -atan2(n_{x}, n_{z})", "3.5")
p("Angles are smoothed over ten samples and calibrated with a median and median "
  "absolute deviation, discarding samples beyond 2.5 MAD. Thresholds adapt to the "
  "calibration spread and are clipped: 6 to 15 degrees for roll and pitch, 8 to 20 "
  "for yaw. The classifier tests significant pitch, significant yaw, slight yaw, "
  "slight pitch, significant roll, slight roll, and finally straight; a "
  "significant axis must also dominate the competing axis. This ordering is the "
  "source of the yaw-as-tilt confusion reported in Chapter 5.")

subsection("3.4.4", "Phone and Object Detection")
p("Phone detection uses YOLOv4-tiny through OpenCV's DNN module at 416-pixel "
  "input, run once per second on its own thread. All COCO classes except cell "
  "phone are discarded, non-maximum suppression is applied, and detections at or "
  "below 0.45 confidence are dropped. The detector is deliberately narrow: a "
  "phone that appears between inference ticks can be missed, and there is no "
  "tracking across frames.")

subsection("3.4.5", "Audio and Speech Recognition")
p("The microphone runs through an energy-based voice activity detector with a "
  "dynamic ambient floor, a 0.3 s speech threshold and a 0.3 s non-speaking "
  "duration. Detected phrases are sent to Google Web Speech, with a Sphinx "
  "fallback on request errors. Speech is displayed and logged but not scored: a "
  "transcript without semantic analysis cannot distinguish a question to the "
  "invigilator from a conversation with a helper.")

section("3.5", "Calibration and Session Workflow")
p("Calibration is automatic. When a session starts, the gaze tracker collects 45 "
  "usable frames and the head tracker 90 while the candidate looks at the screen. "
  "Both use robust statistics, and recalibration resets both trackers. Identity is "
  "checked before any behavioural score is reported: while verification is in "
  "progress the risk card shows a pending state, and if it fails the interface "
  "asks for human review and continues to withhold the score. This is a safety "
  "decision, because without a verified identity a gaze or phone event cannot be "
  "attributed to the registered candidate.")

section("3.6", "Dashboard and Interface")
p("The dashboard is a three-column layout under a session banner (Figure 3.3). "
  "The left column carries the video feed and the recalibration control; the "
  "centre column carries the virtual invigilator and the risk card; the right "
  "column carries the five detection tabs. A status strip summarises the session, "
  "the identity state and the tab-lock timer, and the End Session control is "
  "always visible.")
figure(ASSETS / "dashboard-cropped.png",
       "Figure 3.3: Live dashboard with the camera feed suppressed for publication",
       width=3.9)
p("Five tabs expose the evidence behind the score: gaze direction and confidence, "
  "blink rate and reading time; head direction, movement count and straight-time; "
  "verification state, checks and time remaining; speech activity and the last "
  "transcript; and recent phone detections. The interface degrades to explicit "
  "states rather than stale values: no camera shows muted monitoring, identity "
  "pending withholds the score, and a missing face or inactive detector is shown "
  "with a recovery action, each labelled in text. Tab switches are warned, "
  "scored as a pulse and, at the third, terminate the session.")
