"""Chapters 1-3: introduction, literature review, requirements."""

from model import chapter, section, subsection, p, bullet, numbered, table, figure, note


# --------------------------------------------------------------------------
# Chapter 1
# --------------------------------------------------------------------------

chapter(1, "Introduction and Problem Definition")

section("1.1", "Background and Motivation")
p("Online and hybrid examinations are now routine in universities, professional "
  "certification and continuing education. They remove travel and venue costs, "
  "but they also remove the physical conditions under which invigilation "
  "evolved: a proctor who can see the room, hear conversations and notice when a "
  "candidate leaves the frame. Remote examinations replace that room with a "
  "webcam, a microphone and a browser, and the integrity problem moves from the "
  "hall to the network.")
p("Manual remote proctoring is labour intensive and difficult to scale. A human "
  "watching a video wall can supervise only a small number of candidates, "
  "attention decays, and reviewing recorded sessions after the fact is slow. "
  "Fully automated systems promise scale, but a system that raises an alarm is "
  "not the same as a system that establishes misconduct. The distinction matters "
  "because a false accusation can fail a student, and a missed one can devalue a "
  "qualification.")

section("1.2", "The Online Examination Integrity Problem")
p("Integrity monitoring is a detection problem under uncertainty. The observable "
  "signals are behavioural: where the candidate looks, how the head is oriented, "
  "whether another face or a phone is visible, whether speech is present, and "
  "whether the candidate leaves the examination tab. None of these signals is "
  "proof of misconduct. A candidate may look away to think, tilt the head to "
  "read a second screen that is legitimately part of the examination, or speak "
  "because of a disability or an emergency.")
p("A useful system therefore has to do three things that are often conflated. It "
  "must detect an unusual observation (\"the gaze left the screen\"), aggregate "
  "observations into a suspicious episode (\"the gaze left the screen for eight "
  "seconds\"), and leave the judgement of misconduct to a human or to a "
  "separately validated decision procedure. This report treats the first two as "
  "engineering problems and the third as an evidential problem that the current "
  "system does not solve.")

section("1.3", "Limitations of Manual and Existing Remote Proctoring")
p("Manual proctoring scales linearly with cost and is inconsistent between "
  "proctors. Lockdown browsers restrict navigation but not the room, the phone "
  "under the desk or a second person off camera. Commercial proctoring services "
  "combine browser lockdown with video review and machine flags, but their "
  "decision logic is rarely inspectable, and several have been criticised for "
  "intrusive monitoring and unequal treatment of students.")
p("Research systems tend to optimise one component. Face verification, gaze "
  "estimation, head-pose estimation and object detection are each mature in "
  "isolation, but a proctoring decision requires them to be combined over time. "
  "The combination is where false positives multiply: three individually "
  "reasonable detectors can produce a stream of alarms when their outputs are "
  "simply counted. Temporal aggregation, calibration and an explicit separation "
  "between evidence and verdict are therefore central design concerns, not "
  "add-ons.")

section("1.4", "Problem Statement")
p("The problem addressed by this project is the design of a deployable, "
  "CPU-only proctoring framework that fuses several weak behavioural signals "
  "into a transparent, temporally smoothed risk index, presents that index "
  "through immediate non-accusatory feedback, and remains honest about the "
  "limits of what each signal can establish.")

section("1.5", "Aim and Objectives")
p("The aim is to implement and evaluate a multimodal proctoring framework whose "
  "scoring and feedback behaviour can be inspected, reproduced and tested "
  "independently of detector accuracy. The objectives are:")
numbered("O1. Integrate face verification, gaze estimation, head-pose estimation, "
         "phone detection and speech transcription into one session.")
numbered("O2. Convert continuous detector outputs into duration-weighted events "
         "with decay, group caps and smoothing, and expose the contributions.")
numbered("O3. Provide a rule-based virtual invigilator that responds to the risk "
         "state in real time without accusing the candidate.")
numbered("O4. Build a dashboard that exposes the evidence, the score and the "
         "feedback in one screen, with session controls.")
numbered("O5. Evaluate the deterministic layers and the runtime behaviour with "
         "reproducible scripts, and specify the labelled experiments required for "
         "detector accuracy.")

section("1.6", "Scope and Boundaries")
p("In scope: a single-machine web application, webcam and microphone capture, "
  "the five detection components listed above, event-based scoring, avatar "
  "feedback, session persistence of identity and report export. Out of scope: "
  "browser lockdown, operating-system monitoring, network or keystroke "
  "monitoring, multi-tenant deployment, liveness and presentation-attack "
  "detection, and any claim that the system can establish misconduct without "
  "human review.")

section("1.7", "Summary of Contributions")
bullet("**C1. Integrated pipeline.** One process shares a single FaceMesh pass "
       "between gaze and head analysis and keeps heavy models off the video "
       "stream, which preserves a usable frame rate on CPU-only hardware.")
bullet("**C2. Event-episode scoring.** Detector outputs become duration-weighted "
       "episodes with half-life decay, group caps and exponential smoothing, so "
       "brief noise does not produce a large score.")
bullet("**C3. Avatar feedback.** A deterministic four-state virtual invigilator "
       "selects an expression and a prioritised message, with cooldowns and "
       "hysteresis, and has no effect on the score.")
bullet("**C4. Reproducible evaluation.** A harness validates scoring and avatar "
       "rules, measures runtime, and defines the manifests required for detector "
       "evaluation.")
bullet("**C5. Evidence discipline.** The report separates measured behaviour, "
       "descriptive logs and unmeasured metrics instead of presenting "
       "illustrative values as results.")

section("1.8", "Organisation of the Report")
p("Chapter 2 reviews related work and states the gap. Chapter 3 derives "
  "requirements and constraints. Chapter 4 describes the architecture and "
  "runtime model. Chapter 5 documents each detection component and its "
  "equations. Chapter 6 derives the scoring and avatar mechanisms. Chapter 7 "
  "covers the user interface and workflow. Chapter 8 reports testing and "
  "measurements, with explicit placeholders for unavailable evidence. Chapter 9 "
  "discusses limitations, ethics and future work, and Chapter 10 concludes.")


# --------------------------------------------------------------------------
# Chapter 2
# --------------------------------------------------------------------------

chapter(2, "Literature Review and Research Gap")

section("2.1", "Review Method and Source Selection")
p("Sources were selected from peer-reviewed journals and conferences (IEEE "
  "Transactions on Multimedia, IEEE TPAMI, Springer Education and Information "
  "Technologies, CVPR and its workshops), from arXiv preprints where no archival "
  "version was available, and from the official documentation of the libraries "
  "used in the implementation. Priority was given to work that reports an "
  "end-to-end proctoring system, a detection method used by this project, or a "
  "design theory for agent-based feedback. Every citation in the reference list "
  "was checked against a publisher, DOI or preprint record. One frequently cited "
  "preprint, AutoOEP, was found to have been withdrawn for licensing reasons and "
  "is treated accordingly in Section 2.8.")

section("2.2", "Identity Verification in Remote Examinations")
p("Face verification is the anchor of any proctoring session: if the person at "
  "the keyboard is not the registered candidate, other behavioural signals lose "
  "their meaning. Modern systems use a deep embedding, mapping a face image to a "
  "vector whose Euclidean distance is small for the same identity and large for "
  "different identities. FaceNet established the triplet-loss formulation that "
  "made this practical at scale (Schroff et al., 2015), and the dlib toolkit "
  "provides a widely used 128-dimensional descriptor with a HOG or CNN detector "
  "(King, 2009). The descriptor is a similarity representation, not a calibrated "
  "probability; thresholds must be chosen from genuine and impostor trials.")
p("Proctoring systems typically verify at enrolment and then either trust the "
  "session or re-verify periodically. Re-verification is more secure but costs "
  "inference time and can fail under lighting changes. None of the systems "
  "reviewed here includes liveness detection, so a photograph or a replay can "
  "defeat identity checks unless an external control is present.")

section("2.3", "Gaze and Head-Pose Monitoring")
p("Gaze estimation divides into model-based and appearance-based approaches. "
  "Model-based methods fit an eye model to iris or pupil landmarks; "
  "appearance-based methods regress gaze from the whole face and are more robust "
  "to head movement but require training data (Zhang et al., 2017). This project "
  "uses a lightweight model-based variant: MediaPipe FaceMesh supplies iris and "
  "eyelid landmarks (Kartynnik et al., 2019), and the iris offset is normalised "
  "by eye width and height. The eye aspect ratio of Soukupova and Cech (2016) is "
  "used to detect blinks and avoid classifying gaze through a closed eyelid.")
p("Head pose is a complementary signal. Murphy-Chutorian and Trivedi (2009) "
  "classify pose estimation into appearance templates, detector arrays, "
  "nonlinear regression and geometric methods. This project uses a geometric "
  "method: face axes are derived from eye, forehead and chin landmarks, and "
  "roll, pitch and yaw are computed from those axes. The approach is inexpensive "
  "and needs no training, but it is sensitive to landmark noise and to the "
  "mirroring convention of the video frame.")

section("2.4", "Object and Environment Monitoring")
p("Phone detection is a single-class object-detection problem. The YOLO family "
  "formulates detection as a single regression over a grid, trading some "
  "localisation precision for speed (Redmon and Farhadi, 2018). YOLOv4 added "
  "architectural and training improvements that improved the accuracy-speed "
  "trade-off (Bochkovskiy et al., 2020), and its tiny variant is suitable for "
  "CPU inference through OpenCV's DNN module. Proctoring systems use such "
  "detectors to flag phones, notes and additional people. Detection is only one "
  "part of the problem: a phone that appears for half a second between inference "
  "ticks can be missed, and a phone-shaped object can produce a false positive.")

section("2.5", "Audio and Speech Analysis")
p("Audio monitoring in proctoring ranges from simple energy-based voice activity "
  "detection to full automatic speech recognition. Energy thresholding is cheap "
  "and privacy-preserving but cannot distinguish speech from a door or a chair. "
  "Cloud speech recognition produces transcripts that can be searched, at the "
  "cost of network dependency and the retention of sensitive audio. The present "
  "system uses the SpeechRecognition library with Google Web Speech and a "
  "Sphinx fallback, exposes word and sentence counts, and deliberately does not "
  "score speech.")

section("2.6", "Temporal Aggregation and Risk Scoring")
p("Single-frame detections are noisy; proctoring decisions are temporal. Atoum "
  "et al. (2017) combine six cues (user verification, text detection, speech, "
  "active window, gaze and phone) over a sliding window and classify cheating "
  "with a multi-class SVM. Their segment-based detection rate is reported as "
  "0.87 at a false-alarm rate of 0.02, and their instance-based rate as 0.85 at "
  "0.42 false alarms per minute, on a corpus of 24 participants. The result is "
  "important because it shows that temporal features, not individual frames, "
  "carry most of the signal.")
p("Two design choices recur. The first is whether to learn the aggregation or to "
  "specify it. A learned classifier can capture interactions but needs labelled "
  "cheating data and is hard to audit. A rule-based aggregator is transparent and "
  "testable but its weights are design decisions, not estimated parameters. The "
  "second is whether the output is a probability. A score produced by summing "
  "heuristic weights is an index; presenting it as a probability overstates its "
  "meaning.")

section("2.7", "Affective Agents and Avatar-Based Feedback")
p("Affective computing argues that interfaces can and should respond to the "
  "user's state (Picard, 1997). Embodied conversational agents add a face, "
  "gaze and gesture to that response, and Cassell (2000) shows that users read "
  "such agents socially even when they know they are synthetic. In tutoring and "
  "health interfaces, a visible agent can make feedback feel directed and "
  "immediate rather than bureaucratic.")
p("Proctoring feedback is a narrower case. The agent is not a tutor and must not "
  "humiliate or accuse. Its useful role is to make the candidate aware of a "
  "monitored condition (\"please return your attention to the examination\") "
  "before a minor deviation becomes a pattern. Whether this changes behaviour is "
  "an empirical question about deterrence, not a property that follows from "
  "rendering a face.")

section("2.8", "Comparative Analysis")
p("Table 2.1 compares the two end-to-end systems discussed above with the "
  "present work. The comparison is qualitative; the reported metrics are those "
  "of the original authors and were not re-run.")
table("Table 2.1: Comparison of end-to-end proctoring systems",
      ["Dimension", "Atoum et al. (2017)", "AutoOEP (2025 preprint)", "This work"],
      [
          ["Sensors", "Webcam, wearcam, microphone", "Dual camera", "Webcam, microphone"],
          ["Signals", "Verification, text, speech, window, gaze, phone",
           "Face, head, gaze, mouth, hands, objects", "Verification, gaze, head, phone, speech"],
          ["Temporal model", "5 s sliding window, multi-class SVM",
           "LSTM over fused features", "Duration-weighted episodes, decay, caps, EMA"],
          ["Feedback", "None (offline decision)", "Risk score", "Four-state 3D avatar with messages"],
          ["Deployment", "Research prototype", "CPU, ~2.4 fps reported", "Single CPU process, ~13 analysed fps"],
          ["Reported evidence", "0.87 TDR at 0.02 FAR (segment)",
           "90.7% accuracy, mAP@0.5 0.57 (withdrawn)", "Rule conformance and runtime only"],
      ],
      ["l", "l", "l", "l"])

note("AutoOEP was posted as arXiv:2509.10887 in September 2025 and subsequently "
     "withdrawn by arXiv administrators for licensing reasons. Its architecture "
     "and reported numbers are cited here as an unverified preprint claim, not "
     "as established evidence.")

section("2.9", "Research Gap")
p("The literature contains strong component methods and several end-to-end "
  "systems, but three gaps remain. First, most systems optimise detection "
  "accuracy and treat feedback as a dashboard readout; few combine multimodal "
  "detection with immediate, non-accusatory feedback to the candidate. Second, "
  "systems that do provide feedback rarely expose the aggregation rule, so the "
  "relationship between a visible message and the underlying evidence cannot be "
  "audited. Third, deployment constraints are seldom reported, even though "
  "CPU-only operation determines whether a system can be used in a normal "
  "laboratory.")
p("The gap addressed here is therefore a unified, inspectable framework that "
  "combines multimodal detection, explicit temporal reasoning and real-time "
  "affective feedback, runs on commodity CPU hardware, and states its evidential "
  "limits. The contribution is the integration and the transparency, not a new "
  "detector.")

section("2.10", "Summary")
p("Identity, gaze, head pose, objects and audio are individually mature. The "
  "difficulty is temporal aggregation, calibration and feedback design. The next "
  "chapter turns these observations into requirements and constraints.")


# --------------------------------------------------------------------------
# Chapter 3
# --------------------------------------------------------------------------

chapter(3, "System Requirements and Analysis")

section("3.1", "Stakeholders and Primary Use Cases")
p("Four stakeholders shape the requirements. The candidate needs a session that "
  "starts quickly, gives clear instructions and does not accuse. The invigilator "
  "needs evidence that can be reviewed, not a black-box verdict. The institution "
  "needs auditability, data protection and a deployment that fits existing "
  "laboratory hardware. The developer needs components that can be tested "
  "independently and replaced without rewriting the session.")
table("Table 3.1: Stakeholders and use cases",
      ["Stakeholder", "Primary use case", "Success condition"],
      [
          ["Candidate", "Register, verify identity, sit the examination",
           "Session starts without specialist hardware; feedback is clear"],
          ["Invigilator", "Monitor a session and review evidence",
           "Score contributions and event history are visible"],
          ["Institution", "Deploy and audit the system", "Local data, reproducible evaluation, documented limits"],
          ["Developer", "Maintain and extend the system", "Modules testable in isolation; configuration externalised"],
      ],
      ["l", "l", "l"])

section("3.2", "Functional Requirements")
table("Table 3.2: Functional requirements",
      ["ID", "Requirement"],
      [
          ["FR1", "Register a student with identity details and a photograph; store a face encoding."],
          ["FR2", "Select a registered student and open a proctoring session."],
          ["FR3", "Verify the live face against the enrolled encoding within a bounded time."],
          ["FR4", "Estimate gaze direction and blink state from the video stream."],
          ["FR5", "Estimate head orientation and movement from the same video stream."],
          ["FR6", "Detect a mobile phone in the frame at a bounded cadence."],
          ["FR7", "Monitor audio and transcribe detected speech."],
          ["FR8", "Convert detector outputs into a risk score with visible contributions."],
          ["FR9", "Present a state, expression and message through a virtual invigilator."],
          ["FR10", "Expose detection tabs, session controls and a downloadable report."],
      ],
      ["l", "l"])

section("3.3", "Non-Functional Requirements")
p("The non-functional requirements constrain latency, resource use, explainability, "
  "safety, privacy and testability. The system targets at least ten analysed "
  "frames per second on the reference machine, a state change within three "
  "seconds of the causing event, and operation within 8 GB of RAM without a "
  "discrete GPU. Every score point must be traceable to a named contribution, "
  "and no score may be reported before identity verification.")
table("Table 3.3: Non-functional requirements",
      ["ID", "Requirement", "Target"],
      [
          ["NFR1", "Frame rate", "At least 10 analysed frames per second on the test machine"],
          ["NFR2", "Feedback latency", "State change within 3 s of the causing event"],
          ["NFR3", "Resource use", "Runs on 8 GB RAM without a discrete GPU"],
          ["NFR4", "Explainability", "Every score point traceable to a named contribution"],
          ["NFR5", "Safety", "No score before identity verification; no accusatory language"],
          ["NFR6", "Privacy", "Face encodings and transcripts stored locally; no cloud storage"],
          ["NFR7", "Testability", "Detectors and rules testable without a camera"],
          ["NFR8", "Portability", "Python 3.10 on Windows and Linux"],
      ],
      ["l", "l", "l"])

section("3.4", "Hardware, Software and Network Constraints")
table("Table 3.4: Constraints",
      ["Constraint", "Implication"],
      [
          ["CPU-only inference", "Model size and cadence must be bounded; heavy models run on worker threads"],
          ["Single webcam and microphone", "No side view; occlusion and blind spots remain"],
          ["640x480 capture", "Small faces and distant phones are harder to detect"],
          ["Local MongoDB", "No multi-tenant isolation; one active session per process"],
          ["Optional network", "Cloud speech recognition degrades gracefully to a local fallback"],
      ],
      ["l", "l"])

section("3.5", "Feasibility Analysis")
p("Technical feasibility follows from the availability of pre-trained models that "
  "run on CPU: MediaPipe FaceMesh, dlib's face descriptor, YOLOv4-tiny and "
  "SpeechRecognition. Economic feasibility follows from using commodity hardware "
  "and open-source libraries. Operational feasibility depends on the institution "
  "accepting a single-session-per-process design and on network access for cloud "
  "speech recognition. Ethical feasibility depends on consent, retention policy "
  "and the explicit statement that the score is not a verdict.")

section("3.6", "Assumptions, Dependencies and Risks")
p("The design assumes a single, adequately lit face, a working camera and "
  "microphone, and network access for the preferred speech service. The main "
  "risks are loss of the camera, absence of the YOLO weights, an unavailable "
  "database, and a candidate defeating a browser-level tab guard with a second "
  "device. Each risk degrades to an explicit pending or error state rather than "
  "a silent stale value.")

section("3.7", "Requirements Traceability")
p("Each functional requirement maps to an implementation chapter and an "
  "evaluation path. Registration and session control are implemented in Chapters "
  "5 and 7; verification in Section 5.3; gaze, head and object detection in "
  "Sections 5.4 to 5.6; audio in 5.7; scoring in 6.2 to 6.9; the avatar in 6.10 "
  "to 6.14; and the dashboard in 7.3 to 7.6. Deterministic rules are evaluated "
  "in Chapter 8, and detector accuracy is specified in Appendix D.")

section("3.8", "Summary")
p("The requirements define a session-centric system with five detection "
  "components, an explainable score and a restrained feedback channel. The "
  "architecture in the next chapter is organised to satisfy them on commodity "
  "hardware.")
