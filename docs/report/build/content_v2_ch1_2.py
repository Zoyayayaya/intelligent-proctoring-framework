"""Chapters 1 and 2: introduction and literature review."""

from model import chapter, section, subsection, p, bullet, numbered, table, note


# --------------------------------------------------------------------------
# Chapter 1
# --------------------------------------------------------------------------

chapter(1, "Introduction")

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
  "attention decays, and reviewing recorded sessions afterwards is slow. Fully "
  "automated systems promise scale, but a system that raises an alarm is not the "
  "same as a system that establishes misconduct. The distinction matters: a false "
  "accusation can fail a student, and a missed one can devalue a qualification.")

section("1.2", "Problem Statement")
p("Integrity monitoring is a detection problem under uncertainty. The observable "
  "signals are behavioural: where the candidate looks, how the head is oriented, "
  "whether another face or a phone is visible, whether speech is present, and "
  "whether the candidate leaves the examination tab. None of these signals is "
  "proof of misconduct. A candidate may look away to think, tilt the head to read "
  "a second screen that is legitimately part of the examination, or speak because "
  "of a disability or an emergency.")
p("A useful system therefore has to do three things that are often conflated: "
  "detect an unusual observation, aggregate observations into a suspicious "
  "episode, and leave the judgement of misconduct to a human or to a separately "
  "validated decision procedure. This project treats the first two as engineering "
  "problems and the third as an evidential problem that the current system does "
  "not solve. The problem addressed here is the design of a deployable, CPU-only "
  "proctoring framework that fuses several weak behavioural signals into a "
  "transparent, temporally smoothed risk index, presents that index through "
  "immediate non-accusatory feedback, and remains honest about what each signal "
  "can establish.")

section("1.3", "Aim and Objectives")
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

section("1.4", "Scope and Delimitations")
p("In scope: a single-machine web application, webcam and microphone capture, the "
  "five detection components listed above, event-based scoring, avatar feedback, "
  "session persistence of identity and report export. Out of scope: browser "
  "lockdown, operating-system monitoring, network or keystroke monitoring, "
  "multi-tenant deployment, liveness and presentation-attack detection, and any "
  "claim that the system can establish misconduct without human review. The "
  "system runs on commodity CPU hardware and is designed for a laboratory "
  "workstation rather than a cloud service.")

section("1.5", "Research Gap and Contributions")
p("The literature contains strong component methods and several end-to-end "
  "systems, but three gaps remain. Most systems optimise detection accuracy and "
  "treat feedback as a dashboard readout, so few combine multimodal detection with "
  "immediate, non-accusatory feedback to the candidate. Systems that do provide "
  "feedback rarely expose the aggregation rule, so the relationship between a "
  "visible message and the underlying evidence cannot be audited. And deployment "
  "constraints are seldom reported, even though CPU-only operation determines "
  "whether a system can be used in an ordinary laboratory. This project addresses "
  "those gaps through integration and transparency rather than a new detector.")
bullet("**C1. Integrated pipeline.** One process shares a single FaceMesh pass "
       "between gaze and head analysis and keeps heavy models off the video "
       "stream, which preserves a usable frame rate on CPU-only hardware.")
bullet("**C2. Event-episode scoring.** Detector outputs become duration-weighted "
       "episodes with half-life decay, group caps and exponential smoothing, so "
       "brief noise does not produce a large score, and every point is traceable.")
bullet("**C3. Avatar feedback.** A deterministic four-state virtual invigilator "
       "selects an expression and a prioritised message with cooldowns and "
       "hysteresis, and has no effect on the score.")
bullet("**C4. Reproducible evaluation.** A harness validates the scoring and "
       "avatar rules, measures runtime, and evaluates the shipped detectors on a "
       "labelled corpus with the coverage stated.")
bullet("**C5. Evidence discipline.** The report separates measured behaviour, "
       "synthetic tests, descriptive logs and unmeasured metrics instead of "
       "presenting illustrative values as results.")


# --------------------------------------------------------------------------
# Chapter 2
# --------------------------------------------------------------------------

chapter(2, "Literature Review")

section("2.1", "Review Approach")
p("Sources were selected from peer-reviewed journals and conferences (IEEE "
  "Transactions on Multimedia, IEEE TPAMI, Springer Education and Information "
  "Technologies, CVPR and its workshops), from arXiv preprints where no archival "
  "version was available, and from the documentation of the libraries used in the "
  "implementation. Priority was given to work that reports an end-to-end "
  "proctoring system, a detection method used by this project, or a design theory "
  "for agent-based feedback. Every citation in the reference list was checked "
  "against a publisher, DOI or preprint record. One frequently cited preprint, "
  "AutoOEP, was withdrawn by arXiv and is treated accordingly in Section 2.6.")

section("2.2", "Identity and Behavioural Monitoring")
p("Face verification is the anchor of a proctoring session: if the person at the "
  "keyboard is not the registered candidate, other behavioural signals lose their "
  "meaning. Modern systems use a deep embedding that maps a face image to a vector "
  "whose distance is small for the same identity and large for different "
  "identities. FaceNet established the triplet-loss formulation that made this "
  "practical at scale (Schroff et al., 2015), and the dlib toolkit provides a "
  "widely used 128-dimensional descriptor (King, 2009). The descriptor is a "
  "similarity representation, not a calibrated probability, so thresholds must be "
  "chosen from genuine and impostor trials. None of the systems reviewed here "
  "includes liveness detection, so a photograph or a replay can defeat an "
  "identity check unless an external control is present.")
p("Gaze estimation divides into model-based and appearance-based approaches. "
  "Model-based methods fit an eye model to iris or pupil landmarks; "
  "appearance-based methods regress gaze from the whole face and are more robust "
  "to head movement but require training data (Zhang et al., 2017). This project "
  "uses a lightweight model-based variant in which MediaPipe FaceMesh supplies "
  "iris and eyelid landmarks (Kartynnik et al., 2019) and the iris offset is "
  "normalised by eye geometry. The eye aspect ratio of Soukupova and Cech (2016) "
  "is used to detect blinks and avoid classifying gaze through a closed eyelid. "
  "Head pose is complementary: Murphy-Chutorian and Trivedi (2009) group the "
  "methods into appearance templates, detector arrays, nonlinear regression and "
  "geometric approaches. This project uses the last, deriving face axes from eye, "
  "forehead and chin landmarks. It is inexpensive and needs no training, but it "
  "is sensitive to landmark noise and to the mirroring convention of the frame.")

section("2.3", "Object, Environment and Audio Monitoring")
p("Phone detection is a single-class object-detection problem. The YOLO family "
  "formulates detection as one regression over a grid, trading some localisation "
  "precision for speed (Redmon and Farhadi, 2018); YOLOv4 improved the "
  "accuracy-speed trade-off (Bochkovskiy et al., 2020), and its tiny variant is "
  "suitable for CPU inference through OpenCV's DNN module. Detection is only part "
  "of the problem: a phone that appears between inference ticks can be missed, "
  "and a phone-shaped object can produce a false positive. Audio monitoring ranges "
  "from energy-based voice activity detection to full speech recognition. Energy "
  "thresholding is cheap and privacy-preserving but cannot distinguish speech from "
  "a door; cloud recognition produces searchable transcripts at the cost of network "
  "dependency and the retention of sensitive audio.")

section("2.4", "Temporal Aggregation and Risk Indices")
p("Single-frame detections are noisy; proctoring decisions are temporal. Atoum et "
  "al. (2017) combine six cues, including verification, speech, active window, "
  "gaze and phone, over a sliding window and classify cheating with a multi-class "
  "SVM. They report a segment-based detection rate of 0.87 at a false-alarm rate "
  "of 0.02, and an instance-based rate of 0.85 at 0.42 false alarms per minute on "
  "a corpus of 24 participants. The result matters because it shows that temporal "
  "features, not individual frames, carry most of the signal.")
p("Two design choices recur. The first is whether to learn the aggregation or to "
  "specify it. A learned classifier can capture interactions but needs labelled "
  "cheating data and is hard to audit; a rule-based aggregator is transparent and "
  "testable, but its weights are design decisions rather than estimated "
  "parameters. The second is whether the output is a probability. A score produced "
  "by summing heuristic weights is an index, and presenting it as a probability "
  "overstates its meaning. This project chooses a specified aggregator and an "
  "explicit index.")

section("2.5", "Affective Agents and Avatar-Based Feedback")
p("Affective computing argues that interfaces can and should respond to the "
  "user's state (Picard, 1997). Embodied conversational agents add a face, gaze "
  "and gesture to that response, and Cassell (2000) shows that users read such "
  "agents socially even when they know they are synthetic. In tutoring and health "
  "interfaces, a visible agent can make feedback feel directed and immediate "
  "rather than bureaucratic. Proctoring feedback is a narrower case: the agent is "
  "not a tutor and must not humiliate or accuse. Its useful role is to make the "
  "candidate aware of a monitored condition before a minor deviation becomes a "
  "pattern. Whether this changes behaviour is an empirical question about "
  "deterrence, not a property that follows from rendering a face, and this report "
  "does not claim it.")

section("2.6", "Comparative Analysis")
p("Table 2.1 compares the two end-to-end systems discussed above with the present "
  "work. The comparison is qualitative, and the metrics in it are those reported "
  "by the original authors; they were not re-run.")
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
           "90.7% accuracy, mAP@0.5 0.57 (withdrawn)", "Rule conformance, runtime, preliminary detectors"],
      ],
      ["l", "l", "l", "l"])
note("AutoOEP was posted as arXiv:2509.10887 in September 2025 and subsequently "
     "withdrawn by arXiv administrators for licensing reasons. Its architecture "
     "and reported numbers are cited as an unverified preprint claim, not as "
     "established evidence.")

section("2.7", "Research Gap")
p("Identity, gaze, head pose, objects and audio are individually mature, and "
  "temporal aggregation is understood. What is missing is a unified, inspectable "
  "framework that combines multimodal detection, explicit temporal reasoning and "
  "real-time affective feedback, runs on commodity CPU hardware, and states its "
  "evidential limits. The contribution of this work is therefore the integration, "
  "the transparency of the aggregation rule and the design of the feedback layer, "
  "not a new detector. The next chapter turns these observations into a concrete "
  "design.")
