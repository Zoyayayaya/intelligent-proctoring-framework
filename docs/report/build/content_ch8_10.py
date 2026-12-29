"""Chapters 8-10: evaluation, discussion and conclusion."""

from pathlib import Path

from model import chapter, section, p, bullet, table, figure, note, references

FIG = Path(__file__).resolve().parents[1] / "figures"
EVAL = Path(__file__).resolve().parents[3] / "evaluation" / "results" / "figures"


# --------------------------------------------------------------------------
# Chapter 8
# --------------------------------------------------------------------------

chapter(8, "Testing, Results and Performance Evaluation")

section("8.1", "Evaluation Objectives and Research Questions")
p("The evaluation is organised around five questions, mapped to their evidence "
  "below. RQ1 to RQ4 are answered from executed measurements. RQ5 is partly "
  "answered: gaze, head and phone have preliminary single-participant results in "
  "Section 8.6, while face and audio remain unmeasured and are carried to "
  "Appendix D.")
table("Table 8.1: Research questions and evidence",
      ["Question", "Subject", "Evidence", "Status"],
      [
          ["RQ1", "Do the scoring rules produce the documented contributions, caps and decay?", "Deterministic sequences (8.7)", "Answered"],
          ["RQ2", "Does the avatar select the documented state, expression and message?", "Boundary and message scenarios (8.8)", "Answered"],
          ["RQ3", "What feedback latency does the dashboard add end to end?", "Browser event-to-DOM sample (8.6)", "Answered, one sample"],
          ["RQ4", "What throughput, CPU and memory does the system consume?", "Two 60 s runs (8.9)", "Answered, one machine"],
          ["RQ5", "What is the detector-level accuracy of gaze, head, face, object and audio?", "Labelled data (8.6, Appendix D)", "Partly: gaze, head and phone preliminary"],
      ],
      ["l", "l", "l", "l"])
p("Separating these questions matters. A correct implementation of a scoring "
  "rule is not evidence that the rule detects cheating, and a stable frame rate "
  "is not evidence of detection accuracy.")

section("8.2", "Datasets, Ground Truth and Annotation Protocol")
p("A small single-participant dataset now exists; the planned corpora are larger. "
  "The table below records the planned sets and their status. The protocol is "
  "specified in Appendix C and in `evaluation/annotations/README.md`; it is "
  "reported here so that the preliminary results in Section 8.6 and the remaining "
  "gaps have a defined path.")
table("Table 8.2: Planned datasets and current status",
      ["Set", "Content", "Target", "Status"],
      [
          ["D1", "Gaze and head, five classes, participant-disjoint", "15-20 participants, 22,500 frames", "Collected: p01, s1 and s2"],
          ["D2", "Face verification, genuine and impostor pairs", "30 identities, identity-disjoint", "Not collected"],
          ["D3", "Phone detection with bounding boxes", "300 positive, 200 negative", "Collected: 57 positive, 55 negative"],
          ["D4", "Audio with transcripts", "15 speakers, 45 minutes", "Deferred"],
          ["D5", "Scripted event sequences", "10 scenarios, 3 repeats", "Collected synthetically"],
          ["D6", "Avatar scenarios", "20 scenarios, 3 repeats", "Collected synthetically"],
      ],
      ["l", "l", "l", "l"])

section("8.3", "Experimental Setup and Reproducibility")
p("All measurements were collected on one machine with no discrete GPU, using "
  "the integrated webcam at 640 by 480 pixels and a 15 fps analysis target. "
  "Table 8.3 records the environment; the same values are stored with the raw "
  "results so that a run can be repeated.")
table("Table 8.3: Experimental environment",
      ["Item", "Value"],
      [
          ["Processor", "AMD Ryzen 7 7735U, 8 cores / 16 threads"],
          ["Memory", "15.3 GB"],
          ["Operating system", "Windows 11 Pro, build 10.0.26100"],
          ["Python / OpenCV / MediaPipe", "3.10.11 / 4.11.0 / 0.10.9"],
          ["NumPy / Matplotlib / psutil", "1.26.4 / 3.10.9 / 7.2.2"],
          ["Camera", "640 × 480, analysis target 15 fps"],
          ["Repository commit", "62f6e71"],
      ],
      ["l", "l"])
p("The deterministic scripts depend only on the listed versions and can be "
  "regenerated on any machine with the same environment. The runtime "
  "measurements depend on background load and camera behaviour and characterise "
  "this machine only. They were taken at the recorded snapshot; the gaze "
  "neutral-zone refinement described in Section 5.4 is a later change that does "
  "not alter the capture or analysis architecture.")

section("8.4", "Unit, Regression and Integration Testing")
p("Four automated layers exist (the table below). The unit suite covers logic that "
  "does not require a camera: the avatar controller, iris measurement, the gaze "
  "classifier, gaze helpers and the head-metric helpers. Two deterministic "
  "harnesses drive the scoring engine and the avatar controller with synthetic "
  "input. A syntax check compiles the application and evaluation modules.")
table("Table 8.4: Automated test layers",
      ["Layer", "Scope", "Result"],
      [
          ["Unit tests", "Avatar, iris measurement, gaze classifier, head metrics", "69 / 69 pass"],
          ["Scoring validation", "Eleven deterministic sequences", "11 / 11 pass"],
          ["Avatar validation", "Thirteen state and message scenarios", "13 / 13 pass"],
          ["Syntax check", "Application and evaluation modules", "pass"],
      ],
      ["l", "l", "r"])
p("The unit suite executes in under one second. It does not exercise the "
  "detectors, the database or the browser, so a passing suite is a regression "
  "guard rather than a performance claim.")

section("8.5", "Synthetic Classifier Validation")
p("Before any human-labelled corpus existed, the gaze geometry was tested on "
  "synthetic landmarks. Twenty-five runs of 300 frames held the iris at its "
  "calibrated centre with one-pixel jitter and a 30 by 12 pixel eye; the "
  "classifier produced no false direction label in 7,500 frames. A second sweep "
  "displaced the iris by 3 to 12 pixels and measured the frames to a stable "
  "label. Table 8.10 summarises the results for the classifier that ships.")
table("Table 8.10: Synthetic gaze classifier validation",
      ["Measure", "Result"],
      [
          ["Neutral frames tested", "7,500 (25 runs x 300)"],
          ["False direction labels", "0 (0.0 per minute at 13 fps)"],
          ["Mean calibrated dead zone", "0.125 horizontal, 0.315 vertical"],
          ["Detection at 4 px, 4 directions", "50-88 percent"],
          ["Detection at 6 px, 4 directions", "100 percent in 0.58-0.62 s"],
          ["Detection at 12 px", "100 percent in 0.46-0.50 s"],
          ["Confidence at full scale", "95 percent (never 100)"],
      ],
      ["l", "l"])
note("This is classifier validation on controlled landmarks. It includes no face "
     "detection, no camera noise and no human participants; it is not an accuracy "
     "result and does not replace the labelled evaluation in Section 8.6.")
p("The values describe the decision geometry, not human gaze. They are useful "
  "because they isolate the classifier from the detector: if the geometry "
  "produces false labels on a stationary synthetic iris, no amount of downstream "
  "scoring can repair it. The zero-false-label result, at a dead zone calibrated "
  "from the jitter itself, supports the adaptive dead zone described in Section "
  "5.4. The same harness confirms that four pixels of iris travel is marginal "
  "and that eight is reliable, which matches the vertical failures seen on real "
  "frames.")

section("8.6", "Preliminary Single-Participant Results")
p("A small labelled corpus was collected to move beyond conformance checks: one "
  "participant (p01), one camera and one room, in two sessions. Session s1 used "
  "verbal cues; session s2 used an on-screen target dot and eyes-open "
  "instructions. Table 8.11 reports the shipped classifier on these sets. One "
  "caveat applies to s1 before the numbers are read: the dead-zone defaults were "
  "chosen from the s1 audit, using its measured noise and signal amplitudes. The "
  "s1 test split is therefore a held-out partition of the session that informed "
  "the constants, not an independent session, and the figures below are an "
  "upper bound on what a new participant would produce.")
table("Table 8.11: Preliminary detector results",
      ["Modality", "Set", "n", "Accuracy", "Macro F1"],
      [
          ["Gaze (4 classes)", "s1", "406", "74.1%", "62.2%"],
          ["Head (5 classes)", "s1", "513", "19.9%", "5.3%"],
          ["Gaze (5 classes)", "s2", "615", "19.5%", "5.6%"],
          ["Head (5 classes)", "s2", "615", "20.0%", "5.8%"],
      ],
      ["l", "l", "r", "r", "r"])
p("Gaze is reported over four classes. The fifth class, looking_down, was "
  "excluded because all 100 frames in s1 had closed eyelids and therefore carry "
  "no iris observation; scoring them as misses would measure the label, not the "
  "classifier. Coverage is 406 of the original 506 frames, or 80.2 percent, and "
  "the 95 percent confidence interval on 74.1 percent is 69.7 to 78.2. A further "
  "33 frames, 8.1 percent, were reported as blinking; those are scored as "
  "misses. Table 8.12 gives the per-class figures.")
table("Table 8.12: Gaze per-class results on s1 (four classes)",
      ["Class", "Precision", "Recall", "F1", "n"],
      [
          ["looking_at_screen", "0.600", "0.950", "0.736", "101"],
          ["looking_left", "0.944", "0.667", "0.782", "102"],
          ["looking_right", "0.940", "0.618", "0.746", "102"],
          ["looking_up", "1.000", "0.733", "0.846", "101"],
          ["looking_down", "excluded (eyes closed)", "-", "-", "100"],
      ],
      ["l", "r", "r", "r", "r"])
p("All four reported classes are now predicted, including up, which the earlier "
  "classifier never emitted. Left, right and up are precise (0.94 to 1.00), but "
  "recall is 0.62 to 0.73 because a sustained direction sometimes returns to "
  "centre early. The centre class has high recall and lower precision because it "
  "absorbs those returns. Figure 8.11 shows the matrix. An earlier classifier "
  "scored 59.9 percent on the same split; because both runs come from the "
  "session that informed the defaults, that difference is not a generalisation "
  "gain and is not used as one.")
figure(FIG / "gaze_confusion_protocol.png",
       "Figure 8.11: Gaze confusion matrix on s1 (four classes; down excluded)",
       width=5.0)
p("Head pose is unchanged and remains weak. Only head_straight is recovered (102 "
  "of 102); every intended turn or tilt has zero recall, because yaw is emitted "
  "as head_tilted_* or slight_* and pitch is missed. This is the sign and axis "
  "defect recorded in Section 5.5, and the gaze work does not touch it. Figure "
  "8.12 collapses those codes into a single Other column.")
figure(FIG / "head_confusion_protocol.png",
       "Figure 8.12: Head confusion matrix on s1, with tilt and slight codes collapsed",
       width=5.0)
p("The second session is the only independent one, and it cannot test transfer. "
  "It was recorded with an on-screen target dot, 615 gaze and 615 head frames, "
  "balanced over five classes with eyes open. On it the shipped classifier "
  "scores 19.5 percent for gaze and 20.0 percent for head, which is chance. The "
  "cause is the recording geometry rather than the decision rule: the targets "
  "sat only 200 pixels from the centre of a 640-pixel canvas, so a directional "
  "frame moved the iris by about 0.06 normalised units while the centre itself "
  "moved by up to 0.084. No dead zone that suppresses ordinary saccades can "
  "separate those classes, and lowering it to 0.035 would relabel normal eye "
  "movement as a direction. The s2 test split was also examined once before the "
  "port and once after it to verify the port, so it is no longer a virgin "
  "holdout. It therefore supports no generalisation claim in either direction, "
  "and a re-recording with edge targets is required before cross-session "
  "transfer can be measured.")
table("Table 8.13: Phone presence on the sealed test split",
      ["Placement", "Detected", "Share"],
      [
          ["Chest, phone held up", "11 / 12", "92%"],
          ["Ear", "8 / 12", "67%"],
          ["Desk, phone flat", "1 / 12", "8%"],
          ["Overall", "20 / 36", "56%"],
      ],
      ["l", "r", "r"])
p("Phone precision is 1.000, recall 0.556, F1 0.714 and image-level AP 0.556 on "
  "70 test images (36 positive). Table 8.13 breaks the result down by placement: "
  "the phone is found when held up and almost never when it lies flat on the "
  "desk. No bounding boxes were drawn, so mAP is not measured.")
note("These results are preliminary. One participant, one camera, one phone and "
     "one room cannot support a general accuracy claim, and s1 calibration and "
     "test come from the same session. They show what the shipped code does, not "
     "what a validated detector would achieve.")

section("8.7", "Event-Processing and Scoring Validation")
p("The scoring engine was driven by deterministic timestamped events with no "
  "camera involved. After each step the engine emitted its raw score, smoothed "
  "score and category, and the trace was written to CSV. Table 8.5 compares the "
  "observed values with those derived from the documented rules.")
table("Table 8.5: Scoring rule conformance (11 checks)",
      ["Check", "Expected", "Observed", "Result"],
      [
          ["Neutral session stays at zero", "0", "0", "pass"],
          ["Brief gaze has no duration factor", "0", "0.0", "pass"],
          ["Sustained gaze reaches weight", "15", "15.0", "pass"],
          ["Attention group cap", "25", "25.0", "pass"],
          ["Phone reaches weight", "45", "45.0", "pass"],
          ["Mixed attention and phone", "raw > 50", "18.8 + 33.2 = 52", "pass"],
          ["Three tab switches", "context ≤ 30, count 3", "30.0, 3", "pass"],
          ["Score decays after gaze ends", "later lower", "14 to 9", "pass"],
          ["Identity gate withholds score", "pending = 1, identity_ok = 0", "1, 0", "pass"],
          ["Identity-failure pulse", "at least one pulse", "10 decaying samples", "pass"],
          ["Categories in defined bands", "valid bands", "Normal / Low / Moderate", "pass"],
      ],
      ["l", "l", "l", "l"])
figure(EVAL / "scoring_progression.png",
       "Figure 8.1: Raw and smoothed score trace for the controlled sequence",
       width=5.0)
p("All eleven checks matched the specification; Figure 8.1 plots the "
  "corresponding trace. The checks confirm internal consistency only. They do "
  "not establish that the weights correspond to real misconduct, and the score "
  "remains a heuristic index rather than a probability.")

section("8.8", "Avatar Feedback Validation and Latency")
p("The avatar controller was driven by synthetic risk snapshots at each band "
  "boundary and at each message condition. Table 8.6 lists the thirteen "
  "scenarios and the observed output.")
table("Table 8.6: Avatar state and message conformance (13 checks)",
      ["Scenario", "Observed", "Result"],
      [
          ["Score 19 / 20", "neutral / alert", "pass"],
          ["Score 49 / 50", "alert / warning", "pass"],
          ["Score 79 / 80", "warning / critical", "pass"],
          ["Score 100", "critical", "pass"],
          ["Phone present", "\u201cPlease put your phone away.\u201d", "pass"],
          ["Multiple attention indicators", "combined posture message", "pass"],
          ["Duplicate message inside cooldown", "revision unchanged", "pass"],
          ["Warning downgrade persistence", "warning, warning, warning, alert, alert", "pass"],
          ["Camera off", "muted monitoring, no accusation", "pass"],
          ["Identity pending", "muted identity-check message", "pass"],
      ],
      ["l", "l", "l"])
p("State selection followed the thresholds exactly: 19 remains neutral, 20 "
  "becomes alert, 50 becomes warning and 80 becomes critical. Message priority "
  "placed the phone instruction above attention messages, duplicate messages "
  "respected the cooldown, and the camera-off and identity-pending states "
  "suppressed accusatory language. The figure below shows the state timeline.")
figure(EVAL / "avatar_state_timeline.png",
       "Figure 8.2: Avatar state and expression timeline across the risk bands")
p("The Three.js renderer sustains 29.9 frames per second against a 30 frame "
  "target, with 34 draw calls and 40,304 triangles. One end-to-end latency "
  "sample was taken by posting three tab-switch events and observing the avatar "
  "card attribute; the first state change occurred 2206.5 ms after the first "
  "request. The interval includes the one-second server update and the 1.5 s "
  "browser poll, so it measures feedback latency rather than render time. A "
  "single sample is not a distribution.")
table("Table 8.7: Avatar rendering and feedback latency",
      ["Metric", "Value"],
      [
          ["Renderer frame rate / target", "29.9 / 30 fps"],
          ["Draw calls / triangles", "34 / 40,304"],
          ["Materials / geometries", "15 / 26"],
          ["Canvas", "184 × 133 px"],
          ["Page rAF with / after avatar", "59.96 / 60.14 fps"],
          ["Event to state change", "2206.5 ms (one sample)"],
      ],
      ["l", "r"])

section("8.9", "System Performance and Ablation")
p("Two 60-second runs were recorded through the performance endpoint: idle "
  "monitoring with no selected student, and an active session with object "
  "detection enabled. The table below summarises both runs; per-stage latency "
  "is reported separately.")
table("Table 8.8: Runtime performance over 60 s",
      ["Metric", "Idle", "Active"],
      [
          ["Samples", "20", "20"],
          ["Capture FPS, mean", "30.02", "29.46"],
          ["Analysis FPS, mean", "12.92", "12.68"],
          ["CPU, mean (% of one core)", "34.22", "42.81"],
          ["Resident memory, mean", "460.20 MB", "571.54 MB"],
          ["Dropped frames over run", "997", "998"],
          ["Object inference runs", "0", "57"],
      ],
      ["l", "r", "r"])
table("Table 8.9: Per-stage latency in the active run",
      ["Stage", "Mean EMA (ms)"],
      [
          ["Shared FaceMesh", "10.00"],
          ["Eye analysis", "0.904"],
          ["Head analysis", "0.468"],
          ["Object inference", "125.63"],
          ["Face verification", "518.56"],
      ],
      ["l", "r"])
figure(EVAL / "system_performance.png",
       "Figure 8.3: Capture and analysis frame rate during the active session")
p("The analysis loop is capped at 15 fps but achieved 12.7-12.9 fps because "
  "MediaPipe and the gated models consume part of the tick budget. Dropped "
  "frames are the difference between captured and analysed frames; the capture "
  "thread deliberately keeps only the newest frame. CPU is process CPU as a "
  "percentage of one core. Verification runs were zero during the sampled window "
  "because verification had completed before the first sample, although the "
  "verification EMA still recorded 518.56 ms.")
p("The avatar ablation compared the page requestAnimationFrame rate with the "
  "renderer active and after disposal: 59.96 and 60.14 fps, a difference of 0.18 "
  "fps over three seconds. Within this short test the avatar imposed no "
  "measurable page-level cost. The remaining planned ablations (shared versus "
  "separate FaceMesh, analysis cadence, object cadence, motion gate) were not "
  "executed and are not reported.")

section("8.10", "Threats to Validity")
bullet("**Hardware and sample size.** One machine, one camera and 60-second "
       "windows; no confidence intervals because runs were not repeated.")
bullet("**Small labelled set.** One participant and one session per protocol, "
       "with no participant-disjoint split, so the numbers in Section 8.6 do not "
       "generalise. Face, audio and box-level phone metrics remain unmeasured.")
bullet("**Heuristic confidence.** Gaze percentages, head percentages and object "
       "scores are not calibrated probabilities.")
bullet("**Self-referential scoring validation.** The rules were tested against "
       "their own specification, not against observed misconduct.")
bullet("**Unmeasured deterrence.** No user study was run.")
bullet("**Short latency sample.** The 2206.5 ms figure is a single observation "
       "dominated by polling.")
bullet("**Effective frame coverage.** Analysis ran below the 15 fps cap, so "
       "analysed coverage is lower than the capture rate suggests.")

section("8.11", "Summary")
p("The chapter shows that the scoring and avatar rules behave as specified, that "
  "the gaze geometry does not fabricate direction labels from a stationary "
  "synthetic iris, and characterises the runtime envelope. It also reports a "
  "preliminary single-participant evaluation: horizontal and upward gaze are "
  "usable within the session whose statistics set the thresholds, head "
  "orientation is not, and phone recall depends on placement. The independent "
  "second session could not test transfer because its targets lay too close to "
  "the centre. Appendix D lists every metric that remains unmeasured.")


# --------------------------------------------------------------------------
# Chapter 9
# --------------------------------------------------------------------------

chapter(9, "Discussion, Limitations and Future Scope")

section("9.1", "Interpretation of Findings")
p("The results support a narrow but useful conclusion: the integration works. A "
  "single CPU process can capture, analyse and score a session while keeping the "
  "video responsive and the feedback deterministic. The scoring engine behaves "
  "as specified across controlled sequences, and the avatar responds to the "
  "documented conditions with the documented messages. These are claims about "
  "software behaviour, and they are the claims the evidence can carry.")
p("The results do not support a claim about detection quality in general. A "
  "single-participant corpus was collected, so the report can state preliminary "
  "accuracy for this person and setup, but not a population estimate. On that "
  "corpus, horizontal and upward gaze are usable within the session whose "
  "statistics set the thresholds, head orientation is not, and phone recall "
  "falls from 92 percent when the phone is held up to 8 percent when it lies on "
  "the desk. The independent second session could not test transfer: its target "
  "dots were too close to the centre for any safe dead zone to separate a "
  "direction from noise. The synthetic gaze check in Section 8.5 shows that the "
  "classifier does not manufacture direction labels from a stationary iris; it "
  "says nothing about camera noise, face detection or human gaze. A reader "
  "should treat the score as a structured summary of detector output, not as a "
  "measurement of cheating.")

section("9.2", "Technical Strengths")
bullet("**Shared inference.** One FaceMesh pass serves gaze and head, which is "
       "the main reason the analysis loop remains usable on CPU.")
bullet("**Separation of concerns.** Detectors, scoring, avatar and interface have "
       "narrow interfaces and can be tested independently.")
bullet("**Transparent aggregation.** The score exposes its contributions, group "
       "caps and history rather than returning a single opaque number.")
bullet("**Restrained feedback.** The avatar prioritises phone and posture "
       "messages, suppresses duplicates and avoids accusatory language.")
bullet("**Evidence discipline.** The evaluation separates measured values, "
       "descriptive logs and unmeasured metrics.")

section("9.3", "Limitations of the Current Implementation")
table("Table 9.1: Limitations and their consequences",
      ["Limitation", "Consequence", "Mitigation"],
      [
          ["Single-participant labelled set", "Results do not generalise; head orientation fails", "Collect participant-disjoint data; re-record s2 with edge targets"],
          ["Uncalibrated similarity", "Face threshold is a design choice", "ROC/EER study on identity-disjoint pairs"],
          ["No liveness detection", "Photo or replay can pass", "Add presentation-attack detection"],
          ["Head sign ambiguity", "Left/right labels may invert", "Validate on labelled trials; fix signs"],
          ["Mixed confidence scales", "60/70 checks unreliable", "Normalise to 0-100"],
          ["No temporal hysteresis at detector boundary", "Brief misclassification starts an episode", "Add debounce before event creation"],
          ["Single session per process", "No multi-tenant deployment", "Move state to a store; add worker isolation"],
          ["No authentication", "Local MongoDB is open", "Add auth and TLS before network use"],
          ["Report duration ignored", "PDF always covers the whole session", "Filter events by timestamp"],
          ["No avatar user study", "Deterrence unmeasured", "Controlled study with consent"],
      ],
      ["l", "l", "l"])

section("9.4", "Ethical, Legal and Privacy Considerations")
p("The system processes biometric identifiers, audio and behavioural telemetry, "
  "and it may be used on students in a position of unequal power. Consent must "
  "be informed and revocable where the law allows; retention must be bounded; "
  "access must be role-based; and the candidate must be told that a score is "
  "not a verdict. The present implementation stores face photographs and "
  "encodings locally, keeps no automatic retention schedule and has no "
  "authentication, so it is a laboratory prototype rather than a compliant "
  "deployment.")
p("There is also a fairness risk. Face detection and landmark accuracy vary with "
  "skin tone, glasses, facial hair, lighting and camera quality. Without "
  "disaggregated evaluation, a system can impose a higher false-alarm burden on "
  "some groups. The evaluation protocol in Appendix C therefore requires "
  "balanced participation and reports exclusions.")

section("9.5", "Comparison with Reviewed Systems")
table("Table 9.2: Positioning against related systems",
      ["Aspect", "Atoum et al. (2017)", "AutoOEP (withdrawn preprint)", "This work"],
      [
          ["Sensors", "Three devices", "Dual camera", "Webcam and microphone"],
          ["Temporal model", "Sliding window + SVM", "LSTM", "Episodes + decay + caps"],
          ["Feedback", "None", "Risk score", "3D avatar with messages"],
          ["Deployment", "Research prototype", "CPU, low frame rate", "CPU, ~13 analysed fps"],
          ["Evidence", "Detection rates reported", "Accuracy and mAP reported", "Rules and runtime only"],
      ],
      ["l", "l", "l", "l"])
p("The comparison is not a ranking. Atoum et al. and AutoOEP report detection "
  "performance on collected data; this work does not. The contribution here is "
  "the inspectable aggregation and feedback layer, which those systems do not "
  "provide in the same form.")

section("9.6", "Future Scope")
bullet("**Labelled evaluation.** Collect D1-D4, run the supplied scripts and "
       "replace every placeholder in Appendix D with a measured value.")
bullet("**Liveness.** Add blink, depth or challenge-response liveness before any "
       "high-stakes use.")
bullet("**Calibration.** Replace threshold-relative confidence with calibrated "
       "scores and report reliability diagrams.")
bullet("**Deterrence study.** Run a controlled, consented study comparing "
       "sessions with and without the avatar, measuring return-to-screen latency "
       "and false alarms.")
bullet("**Multi-session architecture.** Move session state out of process memory "
       "and add authentication, audit logging and retention controls.")
bullet("**Audio semantics.** If speech is to be scored, add a validated "
       "keyword or intent model rather than counting words.")

section("9.7", "Summary")
p("The prototype demonstrates a credible integration and a transparent scoring "
  "and feedback design. Its limitations are those of an unevaluated research "
  "system: a preliminary single-participant evaluation only, no liveness, no "
  "user study and no production hardening. These are addressable, and the "
  "evaluation harness is the starting point.")


# --------------------------------------------------------------------------
# Chapter 10
# --------------------------------------------------------------------------

chapter(10, "Conclusion")

section("10.1", "Summary of the Work")
p("This report documented the design, implementation and evaluation of a "
  "multimodal proctoring framework. The system captures a webcam and microphone "
  "stream, verifies identity with a 128-dimensional face descriptor, estimates "
  "gaze from iris geometry and head pose from facial axes, detects phones with "
  "YOLOv4-tiny, transcribes speech, aggregates detector outputs into "
  "duration-weighted episodes, and presents the resulting risk through a "
  "four-state virtual invigilator.")

section("10.2", "Objectives Revisited")
table("Table 10.1: Objectives and status",
      ["Objective", "Status", "Evidence"],
      [
          ["O1. Integrate five detection components", "Achieved", "Chapters 4-5"],
          ["O2. Event-based scoring with decay and caps", "Achieved", "Chapter 6; 11/11 checks"],
          ["O3. Rule-based avatar feedback", "Achieved", "Chapter 6; 13/13 checks"],
          ["O4. Unified dashboard and session controls", "Achieved", "Chapter 7"],
          ["O5. Reproducible evaluation", "Partly achieved", "Chapter 8; detector accuracy pending"],
      ],
      ["l", "l", "l"])

section("10.3", "Principal Contributions")
p("The contribution is not a new detector. It is an inspectable integration: a "
  "single Process that fuses weak signals into a transparent index, a scoring "
  "model that separates duration, decay and evidence group, a restrained "
  "feedback agent that is explicitly presentation-only, and an evaluation "
  "harness that states what is known and what is not.")

section("10.4", "Concluding Remarks")
p("Automated proctoring is an evidential technology, not only a computer-vision "
  "one. A system that reports a number without exposing its evidence invites "
  "misuse, and a system that claims accuracy without labelled evaluation invites "
  "false confidence. This prototype takes the opposite position: it shows its "
  "work, limits its claims, and defines the experiments that would justify "
  "stronger ones. That is the appropriate starting point for a system that will "
  "be used to judge people.")

references()
