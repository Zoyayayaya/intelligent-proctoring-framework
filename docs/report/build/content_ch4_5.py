"""Chapters 4-5: architecture and component methodology."""

from pathlib import Path

from model import chapter, section, subsection, p, bullet, eq, table, figure, note

FIG = Path(__file__).resolve().parents[1] / "figures"


# --------------------------------------------------------------------------
# Chapter 4
# --------------------------------------------------------------------------

chapter(4, "Proposed System and Architecture")

section("4.1", "Design Goals and Architectural Principles")
p("The architecture follows four principles. First, one frame should feed many "
  "models: gaze and head analysis share a single FaceMesh inference. Second, "
  "slow work should not block the video: verification, object detection and "
  "stream encoding run on separate threads. Third, every detector output should "
  "reach the score through one explicit snapshot, so that the evidence behind a "
  "score can be inspected. Fourth, the feedback layer should be separable: the "
  "avatar reads the risk snapshot and writes presentation fields only.")

section("4.2", "High-Level System Architecture")
p("The system is a single Python process with four layers (Figure 4.1). The "
  "client layer is a browser running the dashboard, the MJPEG stream and the "
  "Three.js avatar. The application layer is Flask: routes, session state, the "
  "scoring engine and the avatar controller. The worker layer contains the "
  "capture, analysis, verification, object, stream and audio threads. The model "
  "and device layer contains the camera, the microphone and the pre-trained "
  "models.")
figure(FIG / "fig-4-1-architecture.png",
       "Figure 4.1: Layered architecture of the framework")
p("The layers communicate through shared memory rather than message queues. The "
  "capture thread publishes the newest frame and a monotonically increasing "
  "frame identifier; consumers read the newest frame and ignore stale ones. "
  "Session state is a dictionary guarded by short critical sections. This design "
  "is simple and fast, but it couples the components to one process and one "
  "active session, a trade-off discussed in Section 4.9.")

section("4.3", "Process, Threading and Concurrency Model")
p("Six background threads run inside the Flask process, in addition to the " "request threads. The capture thread "
  "reads the camera as fast as the device allows and keeps only the latest "
  "frame. The analysis thread consumes the newest frame at a 15 fps target, "
  "performs one FaceMesh pass, runs eye and head analysis, updates the score "
  "once per second and publishes the annotated frame. The stream publisher "
  "encodes JPEG frames for the MJPEG endpoint independently of analysis. The "
  "face-verification thread runs the dlib encoder at a 1.5 s cadence during "
  "verification and counts faces every 5 s. The object thread runs YOLO once per "
  "second. The audio thread maintains the microphone stream. Flask request "
  "threads serve status and metrics without holding the analysis lock.")
figure(FIG / "fig-4-2-threads.png",
       "Figure 4.2: Worker threads and shared state")
table("Table 4.1: Thread inventory",
      ["Thread", "Cadence", "Responsibility", "Shared state"],
      [
          ["Capture", "Camera rate", "Read frames, keep newest", "Latest frame slot"],
          ["Analysis", "15 fps target", "FaceMesh, gaze, head, score", "current_session, perf"],
          ["Stream publisher", "15 fps", "JPEG encode for MJPEG", "current_frame"],
          ["Face verification", "1.5 s / 5 s", "Verify identity, count faces", "verification fields"],
          ["Object detection", "1.0 s", "YOLO phone inference", "object metrics"],
          ["Audio monitor", "Continuous", "Capture and transcribe", "audio metrics"],
      ],
      ["l", "l", "l", "l"])

section("4.4", "End-to-End Data Flow")
p("Figure 4.3 traces one analysis tick. The frame is mirrored once and converted "
  "to RGB. FaceMesh produces 468 landmarks, which are passed to both the eye and "
  "head trackers so that neither re-runs the mesh. In parallel, the object "
  "worker runs YOLO on its own cadence and the audio worker updates the "
  "transcript. Once per second the application assembles a snapshot of the "
  "detector flags, the verification status and the face count, and passes it to "
  "the scoring engine. The resulting risk snapshot is passed to the avatar "
  "controller and stored in session state for `/status`.")
figure(FIG / "fig-4-3-dataflow.png",
       "Figure 4.3: End-to-end data flow for one analysis cycle")

section("4.5", "Session State Model")
p("The browser treats the session as a finite state machine rather than a set of "
  "booleans (Figure 4.4). The phase is derived from the latest status payload: "
  "verifying while verification is in progress, verified when the identity check "
  "succeeds, unverified otherwise, and ending or terminated when the session "
  "closes. Polling is owned by one controller and stops at a terminal phase, "
  "which prevents requests from outliving the session and updating a page that "
  "is navigating away.")
figure(FIG / "fig-4-4-session-state.png",
       "Figure 4.4: Client session state machine")

section("4.6", "Module Decomposition")
table("Table 4.2: Module inventory",
      ["Module", "Responsibility", "Key output"],
      [
          ["`app.py`", "Flask routes, session lifecycle, workers, snapshot assembly", "HTTP API and MJPEG"],
          ["`frame_capture.py`", "Latest-frame capture thread", "Frame and frame id"],
          ["`eye_tracker.py`", "Iris geometry, quality gating, tracker wrapper", "Gaze measurement and status"],
          ["`gaze.py`", "Calibration, dead zone, hysteresis, confidence", "Stable gaze code"],
          ["`head_detector.py`", "Landmark pose, calibration, direction class", "Head code and angles"],
          ["`faceverifier.py`", "Enrolment, encoding, verification, face count", "Match and similarity"],
          ["`object_detector.py`", "YOLOv4-tiny phone detection", "Boxes and confidence"],
          ["`audio_detector.py`", "Microphone capture and transcription", "Words and sentences"],
          ["`scoring.py`", "Event episodes, caps, decay, EMA", "Risk score and contributions"],
          ["`avatar.py`", "State, message and cooldown rules", "Avatar snapshot"],
          ["`static/avatar3d/`", "Three.js character and expression blending", "Rendered avatar"],
      ],
      ["l", "l", "l"])

section("4.7", "Deployment Architecture")
p("The application runs as a single Flask process with an attached MongoDB "
  "instance. A Dockerfile and a Render manifest are included for convenience, "
  "but the reference deployment is a laboratory workstation: the camera and "
  "microphone must be physically attached, and the browser must be on the same "
  "machine. MongoDB stores user records, the 128-dimensional encoding and "
  "verification logs. Object detections and transcripts are exported to CSV and "
  "JSON on demand. There is no authentication on the local MongoDB instance and "
  "no transport security on the default Flask server; both must be added before "
  "any network deployment.")

section("4.8", "Privacy, Security and Data-Retention Design")
p("The system processes biometric data (face images and encodings), audio and "
  "behavioural telemetry. The design minimises retention: the live video is not "
  "written to disk, the report screenshots suppress the camera feed, and object "
  "and transcript exports are optional. Face photographs and encodings persist "
  "in MongoDB and in the `passport_photos` directory until an administrator "
  "deletes the user. There is no automatic retention schedule, no encryption at "
  "rest and no consent record beyond the registration form; these are material "
  "gaps for any real deployment and are listed again in Chapter 9.")

section("4.9", "Architectural Trade-offs")
p("The main trade-off is simplicity against scale. A single process with shared "
  "memory gives low latency and simple deployment, but supports one active "
  "session and no horizontal scaling. Sharing one FaceMesh pass halves landmark "
  "cost but couples gaze and head detection confidence. Rule-based scoring is "
  "auditable, but its weights are not empirically calibrated. CPU-only models "
  "run on ordinary hardware at lower accuracy and cadence than GPU systems. The "
  "client-side avatar avoids server rendering cost but requires WebGL.")
table("Table 4.3: Architectural trade-offs",
      ["Decision", "Benefit", "Cost"],
      [
          ["Single process, shared memory", "Low latency, simple deployment", "One active session; no horizontal scaling"],
          ["Shared FaceMesh", "Roughly halves landmark cost", "Eye and head share detection confidence"],
          ["Worker threads for heavy models", "Video stream stays responsive", "More shared mutable state"],
          ["Rule-based scoring", "Auditable and testable", "Weights are not empirically calibrated"],
          ["CPU-only models", "Runs on ordinary hardware", "Lower accuracy and cadence than GPU systems"],
          ["Client-side avatar", "No server rendering cost", "Requires WebGL; degrades to a static card"],
      ],
      ["l", "l", "l"])

section("4.10", "Summary")
p("The architecture is a pragmatic single-process design that keeps the video "
  "stream responsive while running several models on CPU. Its simplicity is also "
  "its limitation: one session per process, shared mutable state and no "
  "authentication. The next chapter documents the detection components that run "
  "inside this structure.")


# --------------------------------------------------------------------------
# Chapter 5
# --------------------------------------------------------------------------

chapter(5, "Methodology and Technical Implementation")

section("5.1", "Development and Integration Methodology")
p("The system was developed incrementally around a working session: first "
  "camera capture and face landmarking, then gaze and head classification, then "
  "verification, object detection, audio, scoring and finally the avatar and "
  "dashboard. Each detector was kept behind a narrow interface (a code, a status "
  "string and a metrics dictionary) so that it could be replaced or tested "
  "without changing the session. Evaluation was added after the interface "
  "stabilised, which is why the deterministic rules have tests while the "
  "detectors do not yet have labelled accuracy results.")

section("5.2", "Camera Capture and Frame Management")
p("Capture is isolated in `LatestFrameCapture`. A background thread stores the "
  "newest frame with an incrementing identifier and discards older ones; "
  "consumers skip a frame whose identifier has not changed. The analysis loop "
  "therefore never builds a backlog, and drops are exposed in `/perf_metrics`. "
  "The frame is mirrored once before display and before the models, so the "
  "candidate sees a mirror image and the gaze sign convention is consistent.")

section("5.3", "Face Detection and Verification")
p("Enrolment and verification share one pipeline (Figure 5.1). The frame is "
  "converted to RGB and passed to dlib's histogram-of-oriented-gradients face "
  "detector with zero upsampling. The largest usable face is cropped, aligned "
  "and encoded by dlib's ResNet into a 128-dimensional descriptor. Verification "
  "compares the live descriptor with the enrolled descriptor using Euclidean "
  "distance.")
figure(FIG / "fig-5-1-face-pipeline.png",
       "Figure 5.1: Face enrolment and verification pipeline")
p("Let f_q be the live descriptor and f_e the enrolled descriptor. The distance "
  "and similarity are")
eq("d = ‖f_q − f_e‖₂        c = 1 − d", "5.1")
p("where c is a similarity score, not a calibrated probability. The verifier "
  "keeps the last three similarities in a thirty-second window; their mean must "
  "reach 0.5 and two consecutive checks must succeed, which completes after "
  "five checks, about 7.5 seconds at the dashboard cadence. The application "
  "additionally applies a twenty-second verification window; if it expires with "
  "a maximum similarity of at least 70 percent, the session is marked verified, "
  "otherwise it is marked failed.")
table("Table 5.1: Face verification parameters",
      ["Parameter", "Value", "Source"],
      [
          ["Detector", "HOG, upsample 0", "`FaceVerifier`"],
          ["Descriptor", "128-D ResNet", "dlib / face_recognition"],
          ["Minimum mean similarity", "0.5", "`min_confidence_threshold`"],
          ["Samples required", "3 in a 30 s window", "`live_samples_required`"],
          ["Consecutive matches", "2", "`consecutive_matches_required`"],
          ["Application timeout", "20 s", "`verification_timeout`"],
          ["Timeout fallback", "max similarity ≥ 70%", "`app.py`"],
      ],
      ["l", "l", "l"])
p("Three limitations follow. The similarity is uncalibrated, so the 0.5 threshold "
  "is a design choice rather than an equal-error point. One encoding per check "
  "is noisier than a multi-crop average. There is no liveness or "
  "presentation-attack detection, so a photograph or a replay can pass the "
  "check. A fourth, implementation-level limitation is that some branches return "
  "similarity on a 0-1 scale and the successful branch returns it on a 0-100 "
  "scale; the application compares it with 60 and 70, which is only meaningful "
  "on the 0-100 scale.")

section("5.4", "Eye-Gaze Estimation")
p("Gaze is estimated from iris position relative to the eye opening. MediaPipe "
  "FaceMesh with refined landmarks supplies sixteen eye-contour points and five "
  "iris points per eye. For each eye, the iris centre is compared with the eye "
  "centre and the offset is projected onto that eye's own horizontal and "
  "vertical axes, so a rolled head does not shift the reading. The horizontal "
  "offset is divided by eye width; the vertical offset is divided by lid height, "
  "floored at 22 percent of the eye width, because a narrowed eye would "
  "otherwise turn a two-pixel wobble into a large apparent glance.")
figure(FIG / "fig-5-2-gaze-geometry.png",
       "Figure 5.2: Iris normalisation used for gaze estimation")
eq("r_x = (x_i - x_c) / w        r_y = (y_i - y_c) / max(h, 0.22w)", "5.2")
p("Each eye is also scored for quality from its width, from whether the iris "
  "lies inside a slightly expanded eye box, and from its eye-aspect ratio. The "
  "two eyes are combined as a quality-weighted average. A large disagreement "
  "between them - more than 0.30 horizontally or 0.55 vertically - halves the "
  "quality instead of letting one bad landmark pull the estimate. A frame whose "
  "combined quality falls below 0.30 is reported as uncertain rather than forced "
  "into a direction, and a closed eye is reported as a blink.")
p("Calibration collects 45 usable frames while the candidate looks at the "
  "screen. The reference is the median of each axis and the spread is the "
  "median absolute deviation scaled to a standard deviation, both of which "
  "resist the blinks and saccades that would inflate a mean. The horizontal "
  "dead zone is")
eq("D_x = clip(max(0.09, 4 x 1.4826 x MAD_x), 0.09, 0.30)", "5.3")
p("and the vertical dead zone is the same expression with a 0.12 floor and a "
  "0.42 ceiling. The floor holds the zone above landmark noise; the ceiling "
  "stops a restless calibration from producing a classifier that never fires. "
  "The excursion is mapped onto a full-scale point at 0.20 horizontally and "
  "0.18 vertically, which sets the slope of the confidence score.")
p("Classification uses entry and exit thresholds. A direction is entered when "
  "its normalised excursion exceeds 1.0 and dominates the other axis, and left "
  "only when it falls below 0.65 of the dead zone, so boundary noise cannot "
  "flicker the label. A new direction must persist for 0.35 s - six frames at "
  "15 fps - and the return to centre for 0.20 s. Measurements are smoothed "
  "exponentially at alpha 0.35; a gap longer than 0.6 s re-seeds the filter and "
  "discards the next two candidates. While gaze is clearly centred the reference "
  "drifts towards the measurement at 0.002 per frame, so shifting in the chair "
  "does not leave a permanent offset. Head yaw or pitch beyond 12 degrees makes "
  "gaze uncertain, because the head detector owns that signal.")
eq("enter: |d| > 1.0 D        exit: |d| < 0.65 D", "5.4")
p("Confidence is a bounded heuristic, not a probability: a direction starts at "
  "52 percent at the dead-zone boundary and rises to 95 percent at full scale, "
  "never 100, while on-screen confidence falls from 99 to 55 percent across the "
  "zone. A candidate label that has not persisted does not replace the current "
  "one, so the display never reports a direction the classifier has not "
  "sustained.")
table("Table 5.2: Gaze parameters",
      ["Parameter", "Value"],
      [
          ["Calibration frames", "45 (20 minimum)"],
          ["Horizontal dead zone", "0.09, widened to 4 MAD (max 0.30)"],
          ["Vertical dead zone", "0.12, widened to 4 MAD (max 0.42)"],
          ["Full-scale excursion", "0.20 horizontal, 0.18 vertical"],
          ["Direction persistence", "0.35 s (6 frames)"],
          ["Return-to-centre persistence", "0.20 s (3 frames)"],
          ["Smoothing", "Exponential, alpha 0.35"],
          ["Exit ratio", "0.65"],
          ["Head gate", "12 degrees yaw or pitch"],
          ["Quality floor", "0.30"],
          ["Confidence range", "52-95 percent"],
      ],
      ["l", "l"])
p("Limitations: the iris offset is not an angle, so there is no angular error "
  "metric; calibration does not ask the candidate to fixate a target; glasses "
  "and extreme head angles degrade the landmarks; and a deliberate glance is "
  "indistinguishable from a brief misclassification at the frame level. Duration "
  "weighting cannot recover a label that is systematically wrong.")

section("5.5", "Head-Pose Estimation")
p("Head pose is derived geometrically from landmarks rather than by fitting a "
  "3D model. Eye centres E_L and E_R define a horizontal axis, forehead F and "
  "chin C define a vertical axis, and their cross product gives the face normal.")
figure(FIG / "fig-5-3-head-axes.png",
       "Figure 5.3: Face axes used for head-pose estimation")
eq("h = (E_R − E_L)/‖E_R − E_L‖,  v = (C − F)/‖C − F‖,  n = h × v", "5.5")
eq("roll = atan2(h_y, h_x),  pitch = asin(n_y),  yaw = −atan2(n_x, n_z)", "5.6")
p("Angles are smoothed over ten samples. Calibration uses the median and the "
  "median absolute deviation: samples beyond 2.5 MAD are discarded, and the "
  "reference is the mean of the inliers. Thresholds adapt to the calibration "
  "spread and are clipped to sensible ranges.")
eq("T_roll, T_pitch = clip(2σ, 6, 15);  T_yaw = clip(2σ, 8, 20)", "5.7")
p("The classifier tests significant pitch, significant yaw, slight yaw, slight "
  "pitch, significant roll, slight roll, and finally straight. A significant "
  "axis must exceed its threshold and dominate the competing axis. The returned "
  "codes for up, down, left, right and tilt feed the `head_away` event; the "
  "`slight_*` codes are displayed but not scored.")
table("Table 5.3: Head-pose parameters",
      ["Parameter", "Value"],
      [
          ["Calibration frames", "90"],
          ["Base thresholds", "roll 6°, pitch 6°, yaw 8°"],
          ["Dynamic thresholds", "clipped to roll 6-15°, pitch 6-15°, yaw 8-20°"],
          ["Slight thresholds", "roll 3°, pitch 3°, yaw 4°"],
          ["Smoothing window", "10 frames"],
          ["Scored codes", "up, down, left, right, tilt left, tilt right"],
      ],
      ["l", "l"])
p("Two limitations are recorded rather than hidden. The yaw sign convention "
  "returns `looking_right` when the yaw difference is negative and "
  "`looking_left` when it is positive, the opposite of the intuitive "
  "mirrored-frame reading, and roll shows the same inversion; neither has been "
  "validated against labelled trials. If the calibration MAD is zero, the inlier "
  "filter can produce an empty list and an undefined mean. Both defects must be "
  "resolved before head direction is used as evidence.")

section("5.6", "Phone and Object Detection")
p("Phone detection uses YOLOv4-tiny through OpenCV's DNN module. The frame is "
  "converted to a 416x416 blob with 1/255 scaling and RGB swap. The network "
  "returns class scores and box offsets. For each detection the highest-scoring "
  "class is selected; detections at or below 0.45 are discarded; non-maximum "
  "suppression with an IoU threshold of 0.4 removes duplicates; and only the "
  "COCO class `cell phone` (class 67) is retained. Every other class is dropped "
  "so that the history, the user interface and the CSV stay focused.")
figure(FIG / "fig-5-4-yolo-pipeline.png",
       "Figure 5.4: Phone detection pipeline")
eq("box = (c_xW − wW/2, c_yH − hH/2, wW, hH)", "5.8")
eq("IoU(A,B) = |A ∩ B| / |A ∪ B|,  suppress if IoU > 0.4", "5.9")
p("The object worker runs once per second, independently of the video stream. A "
  "phone becomes a scored event when at least one current detection has the "
  "class `cell phone`. The detector's confidence is stored in the snapshot but "
  "is not propagated into the score. An optional motion gate can skip inference "
  "when the scene is unchanged; it is disabled by default because a slowly "
  "introduced object could otherwise be missed.")
table("Table 5.4: Object detection parameters",
      ["Parameter", "Value"],
      [
          ["Model", "YOLOv4-tiny (COCO)"],
          ["Input size", "416 × 416"],
          ["Confidence threshold", "0.45"],
          ["NMS IoU", "0.4"],
          ["Retained class", "cell phone (67)"],
          ["Cadence", "1.0 s"],
          ["Motion gate", "off by default"],
      ],
      ["l", "l"])
p("Limitations: only phones are scored, although the model can detect other "
  "classes; a phone that appears between inference ticks can be missed; there is "
  "no tracking across frames; and no box-level precision, recall or mAP exists. "
  "A preliminary image-level presence result is reported in Section 8.6. A "
  "single stock-image check confirmed that the detection path works (0.603 "
  "confidence on a clear phone photograph at the 0.45 threshold), but that is a "
  "qualitative check, not a recall measurement.")

section("5.7", "Audio Monitoring and Speech Recognition")
p("Audio is captured at 16 kHz, mono, 16-bit with 1024-sample chunks. The "
  "SpeechRecognition recogniser performs energy-based voice activity detection "
  "with a pause threshold of 0.5 s, a phrase threshold of 0.3 s and a "
  "non-speaking duration of 0.3 s. The ambient energy threshold starts at 200 "
  "and adapts dynamically with a ratio of 1.5. Detected phrases are sent to "
  "Google Web Speech, with a Sphinx fallback on request errors, and the "
  "transcript is split into words and sentences.")
figure(FIG / "fig-5-5-audio-pipeline.png",
       "Figure 5.5: Audio capture and transcription pipeline")
table("Table 5.5: Audio parameters",
      ["Parameter", "Value"],
      [
          ["Sample rate", "16,000 Hz"],
          ["Channels / format", "1 / 16-bit PCM"],
          ["Chunk", "1,024 samples"],
          ["Initial energy threshold", "200"],
          ["Dynamic adjustment ratio", "1.5"],
          ["Pause / phrase / non-speaking", "0.5 / 0.3 / 0.3 s"],
          ["Listen timeout / phrase limit", "3 s / 8 s"],
      ],
      ["l", "l"])
p("Speech is displayed and logged but deliberately not scored: a transcript "
  "without semantic analysis cannot distinguish a question to the invigilator "
  "from a conversation with a helper. Recognition depends on network access, the "
  "fallback is less accurate, and the noise metric is an energy threshold rather "
  "than a calibrated sound level.")

section("5.8", "Calibration Procedure")
p("Gaze and head calibration are automatic. When a session starts, both trackers "
  "collect forty-five and ninety usable frames while the candidate looks at the "
  "screen. Gaze calibration takes the median and the median absolute deviation "
  "of each axis and sets the reference and dead zone from them, so a blink or a "
  "saccade during calibration does not drag the baseline. Head calibration does "
  "the same, discards samples beyond 2.5 MAD and clips the thresholds. "
  "Recalibration resets both trackers, and calibration restarts at the beginning "
  "of every student session.")

section("5.9", "Event Snapshot Construction")
p("Every second the analysis loop assembles one snapshot from the detector state; "
  "it is the only interface between detection and scoring, which is what makes "
  "the score inspectable.")
table("Table 5.6: Snapshot fields passed to the scoring engine",
      ["Field", "Source", "Condition"],
      [
          ["`verification_status`", "Session", "Verified, Failed, or none"],
          ["`verification_elapsed`", "Session timer", "Seconds since verification began"],
          ["`face_count`", "Face worker", "dlib count, updated every 5 s"],
          ["`no_face`", "Gaze or head code", "Either tracker reports no face"],
          ["`gaze_away`", "Gaze code", "Up, down, left or right"],
          ["`head_away`", "Head code", "Up, down, left, right or tilt"],
          ["`phone_visible`", "Object detector", "Any cell-phone detection"],
      ],
      ["l", "l", "l"])

section("5.10", "Session Lifecycle and API Layer")
p("A session begins when a registered student is selected: the application opens "
  "the camera, starts the workers and resets the trackers and scoring engine. It "
  "ends on End Session or after the third tab switch; stopping clears the event, "
  "stops audio, releases the camera and resets state.")
table("Table 5.7: Principal HTTP endpoints",
      ["Endpoint", "Method", "Purpose"],
      [
          ["`/register`", "GET, POST", "Student registration and photo upload"],
          ["`/select_user/<id>`", "GET", "Open a session for a student"],
          ["`/status`", "GET", "Combined detector, risk and avatar snapshot"],
          ["`/video_feed`", "GET", "MJPEG stream"],
          ["`/calibrate`", "GET", "Restart gaze and head calibration"],
          ["`/tab_switch`", "POST", "Record a browser tab switch"],
          ["`/perf_metrics`", "GET", "Capture, analysis and stage timings"],
          ["`/generate_report`", "GET", "Download a PDF session report"],
          ["`/end_session`", "POST", "Release hardware and reset state"],
      ],
      ["l", "l", "l"])

section("5.11", "Dashboard Polling and Rendering")
p("The browser polls `/status` every 1.5 s through a single controller. Each "
  "poll updates the phase, the risk card, the avatar, the tabs and the controls. "
  "Polling pauses while the document is hidden. The avatar is synchronised "
  "through a `data-state` attribute: Python writes the state and the DOM adapter "
  "blends the matching Three.js expression.")

section("5.12", "Configuration and Runtime Tuning")
p("Runtime behaviour is controlled by environment variables rather than code "
  "changes. The most important are the analysis cadence (15 fps), the object "
  "interval and threshold (1.0 s, 0.45), the face verification interval (1.5 s), "
  "the MJPEG rate (15 fps) and JPEG quality (80). Periodic re-verification and "
  "the object motion gate are disabled by default. Appendix A lists the full set.")
table("Table 5.8: Main runtime configuration variables",
      ["Variable", "Default", "Effect"],
      [
          ["`IPF_ANALYSIS_FPS`", "15.0", "Analysis cadence; 0 removes the cap"],
          ["`IPF_OBJECT_INTERVAL`", "1.0", "Seconds between YOLO runs"],
          ["`IPF_OBJECT_CONFIDENCE`", "0.45", "Phone detection threshold"],
          ["`IPF_FACE_VERIFY_INTERVAL`", "1.5", "Seconds between verification checks"],
          ["`IPF_FACE_MONITORING_ENABLED`", "False", "Periodic re-verification after enrolment"],
          ["`IPF_STREAM_FPS`", "15.0", "MJPEG publish rate"],
          ["`IPF_JPEG_QUALITY`", "80", "JPEG quality for the stream"],
          ["`IPF_OBJECT_MOTION_GATE`", "False", "Skip YOLO when the scene is static"],
      ],
      ["l", "l", "l"])

section("5.13", "Summary")
p("Each component is deliberately simple and replaceable: landmark geometry, a "
  "descriptor distance, a small object detector and an energy-based speech "
  "pipeline. This keeps the system runnable on CPU and explains the limitations "
  "that reappear in Chapter 9. The next chapter aggregates these outputs into a "
  "score and translates it into feedback.")
