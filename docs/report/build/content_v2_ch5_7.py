"""Chapters 5 to 7: results, discussion and conclusion."""

from pathlib import Path

from model import (chapter, section, subsection, p, bullet, eq, table, figure,
                   note, cards)

BASE = Path(__file__).resolve().parents[1]
FIG = BASE / "figures"
EVAL = BASE.parents[1] / "evaluation" / "results" / "figures"

chapter(5, "Experimental Setup and Results")

section("5.1", "Results at a Glance")
p("The evidence in this chapter falls into four kinds, and they should not be "
  "read as one number. Software conformance shows that the implemented rules match "
  "their specification. The synthetic test shows that the gaze geometry does not "
  "invent directions from a stationary iris. Runtime measurements characterise "
  "this machine. The detector results are preliminary, from one participant, and "
  "are reported with their coverage. Figure-free summaries of the strongest "
  "verified values are given below; each is expanded in the section that follows.")
cards([
    ("69/69", "Unit tests", "camera-free regression suite"),
    ("11/11", "Scoring checks", "rules match specification"),
    ("13/13", "Avatar checks", "states and messages"),
    ("0", "False gaze labels", "in 7,500 neutral frames"),
    ("74.1%", "Gaze accuracy", "4 classes, n = 406, one session"),
    ("12.7", "Analysed fps", "60 s active session"),
])

section("5.2", "Experimental Setup")
p("All measurements were collected on one machine with no discrete GPU, using the "
  "integrated webcam at 640 by 480 pixels and a 15 fps analysis target. The "
  "deterministic scripts depend only on the versions in Table 5.1 and can be "
  "regenerated on any machine with the same environment; the runtime measurements "
  "characterise this machine only.")
table("Table 5.1: Experimental environment",
      ["Item", "Value"],
      [
          ["Processor", "AMD Ryzen 7 7735U, 8 cores / 16 threads"],
          ["Memory", "15.3 GB"],
          ["Operating system", "Windows 11 Pro, build 10.0.26100"],
          ["Python / OpenCV / MediaPipe", "3.10.11 / 4.11.0 / 0.10.9"],
          ["NumPy / Matplotlib / psutil", "1.26.4 / 3.10.9 / 7.2.2"],
          ["Camera", "640 × 480, analysis target 15 fps"],
      ],
      ["l", "l"])

section("5.3", "Software Conformance")
p("Four automated layers exist (Table 5.2). The unit suite covers logic that does not require "
  "a camera: the avatar controller, iris measurement, the gaze classifier, gaze "
  "helpers and head-metric helpers. Two deterministic harnesses drive the scoring "
  "engine and the avatar controller with synthetic input, and a syntax check "
  "compiles the application and evaluation modules.")
table("Table 5.2: Automated test layers",
      ["Layer", "Scope", "Result"],
      [
          ["Unit tests", "Avatar, iris measurement, gaze classifier, head metrics", "69 / 69 pass"],
          ["Scoring validation", "Eleven deterministic sequences", "11 / 11 pass"],
          ["Avatar validation", "Thirteen state and message scenarios", "13 / 13 pass"],
          ["Syntax check", "Application and evaluation modules", "pass"],
      ],
      ["l", "l", "r"])
p("The scoring harness confirmed the rules rather than the weights. A neutral "
  "session stayed at zero; a brief gaze produced no duration factor; a sustained "
  "gaze reached its 15-point weight and the attention group capped at 25; a phone "
  "reached 45; three tab switches produced 30 points and a count of three; a "
  "decaying score fell from 14 to 9; the identity gate withheld the score while "
  "verification was pending; and the categories fell inside their defined bands. "
  "The avatar harness confirmed the boundaries exactly: 19 remains neutral and 20 "
  "becomes alert, 49 and 50 separate alert from warning, and 79 and 80 separate "
  "warning from critical. It also confirmed the phone priority, the combined "
  "attention message, the cooldown, the delayed downgrade, and the muted "
  "monitoring states for a closed camera and a pending identity check.")
figure(FIG / "fig-v2-scores.png",
       "Figure 5.1: Raw and smoothed score for four controlled sequences",
       width=5.4)
p("Figure 5.1 plots the corresponding trace. These checks confirm internal "
  "consistency only: the rules match their own specification, not observed "
  "misconduct, and the score remains a heuristic index rather than a probability.")

section("5.4", "Synthetic Gaze Validation")
p("Before a labelled corpus existed, the gaze geometry was tested on synthetic "
  "landmarks. Twenty-five runs of 300 frames held the iris at its calibrated "
  "centre with one-pixel jitter on a 30 by 12 pixel eye. The classifier produced no "
  "false direction label in 7,500 frames. A second sweep displaced the iris by 3 "
  "to 12 pixels and measured the frames to a stable label (Table 5.3).")
table("Table 5.3: Synthetic gaze classifier validation",
      ["Measure", "Result"],
      [
          ["Neutral frames tested", "7,500 (25 runs × 300)"],
          ["False direction labels", "0 (0.0 per minute at 13 fps)"],
          ["Mean calibrated dead zone", "0.125 horizontal, 0.315 vertical"],
          ["Detection at 4 px", "50–88 percent across four directions"],
          ["Detection at 6 px", "100 percent in 0.58–0.62 s"],
          ["Detection at 12 px", "100 percent in 0.46–0.50 s"],
          ["Confidence at full scale", "95 percent (never 100)"],
      ],
      ["l", "l"])
p("This is classifier validation on controlled landmarks, not human accuracy: it "
  "contains no face detection and no camera noise. Its value is isolation. If the "
  "geometry produced false labels on a stationary synthetic iris, no downstream "
  "scoring could repair it. The zero-false-label result supports the adaptive dead "
  "zone, and the 4-pixel result explains why small vertical movements are the "
  "fragile case on real frames.")

section("5.5", "Preliminary Detector Results")
p("A small labelled corpus was collected to move beyond conformance checks: one "
  "participant, one camera and one room. Table 5.4 reports the shipped classifier "
  "on the sealed s1 test split. One caveat applies before the numbers are read: "
  "the gaze dead-zone defaults were chosen from the same session's measured noise "
  "and signal amplitudes. The split is therefore a held-out partition of the "
  "session that informed the constants, not an independent session, and the "
  "figures are an upper bound on what a new participant would produce.")
table("Table 5.4: Preliminary detector results on the sealed test split",
      ["Modality", "Set", "n", "Accuracy", "Macro F1"],
      [
          ["Gaze (4 classes)", "s1", "406", "74.1%", "62.2%"],
          ["Head (5 classes)", "s1", "513", "19.9%", "5.3%"],
          ["Gaze (5 classes)", "s2", "615", "19.5%", "5.6%"],
          ["Head (5 classes)", "s2", "615", "20.0%", "5.8%"],
      ],
      ["l", "l", "r", "r", "r"])
p("Gaze is reported over four classes. The fifth class, looking down, was excluded "
  "because all 100 of its frames had closed eyelids and therefore carry no iris "
  "observation; scoring them as misses would measure the label, not the classifier. "
  "Coverage is 406 of 506 frames, or 80.2 percent, and the 95 percent confidence "
  "interval on 74.1 percent is 69.7 to 78.2. A further 33 frames were reported as "
  "blinking and are scored as misses. Per class, left, right and up are precise at "
  "0.94 to 1.00, with recall between 0.62 and 0.73; the centre class has high "
  "recall and lower precision because it absorbs early returns to centre.")
p("Figure 5.2 shows both matrices; the pattern is a working horizontal classifier "
  "and a head classifier that never emits a turn.")
figure(FIG / "fig-v2-confusion.png",
       "Figure 5.2: Confusion matrices for (a) gaze and (b) head on the s1 test split. "
       "In (a) the Other column is a blink abstention; in (b) it collapses the tilt "
       "and slight codes.",
       width=5.6)
p("Head pose is unchanged and remains weak. Only head_straight is recovered, and "
  "every intended turn or tilt has zero recall, because yaw is emitted as a tilt "
  "code or a slight code and pitch is largely missed. This is the classifier order "
  "described in Section 3.4.3, and the gaze work does not touch it.")
p("The second session is the only independent one, and it cannot test transfer. "
  "It was recorded with an on-screen target dot, 615 gaze and 615 head frames, "
  "balanced over five classes with eyes open. On it the shipped classifier scores "
  "19.5 and 20.0 percent, which is chance. The cause is the recording geometry "
  "rather than the decision rule: the targets sat only 200 pixels from the centre "
  "of a 640-pixel canvas, so a directional frame moved the iris by about 0.06 "
  "normalised units while the centre itself moved by up to 0.084. No dead zone "
  "that suppresses ordinary saccades can separate those classes. The s2 test split "
  "was also examined once before and once after the classifier port, so it is no "
  "longer a virgin holdout and supports no generalisation claim in either "
  "direction. A re-recording with edge targets is required before cross-session "
  "transfer can be measured.")

section("5.6", "Phone Detection")
p("Phone detection is evaluated at image level on a sealed test set of 70 images, "
  "36 of them positive. Precision is 1.000, recall 0.556, F1 0.714 and image-level "
  "AP 0.556. The aggregate hides a placement effect that the table makes explicit: "
  "the detector finds a phone that is held up and almost never finds one lying "
  "flat (Table 5.5). No bounding boxes were drawn for the test set, so mAP is not "
  "measured.")
table("Table 5.5: Phone presence on the sealed test split, by placement",
      ["Placement", "Detected", "Share"],
      [
          ["Chest, phone held up", "11 / 12", "92%"],
          ["Ear", "8 / 12", "67%"],
          ["Desk, phone flat", "1 / 12", "8%"],
          ["Overall", "20 / 36", "56%"],
      ],
      ["l", "r", "r"])

section("5.7", "Runtime and Feedback Performance")
p("Two 60-second runs were recorded through the performance endpoint: idle "
  "monitoring with no selected student, and an active session with object "
  "detection enabled. Table 5.6 summarises both; per-stage latency is reported "
  "separately.")
table("Table 5.6: Runtime performance over 60 s",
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
p("Figure 5.3 plots the capture and analysis rates across the active run.")
figure(EVAL / "system_performance.png",
       "Figure 5.3: Capture and analysis frame rate during the active session",
       width=5.0)
p("The analysis loop is capped at 15 fps but achieved 12.7 to 12.9 fps because "
  "MediaPipe and the gated models consume part of the tick budget. Dropped frames "
  "are the difference between captured and analysed frames, because the capture "
  "thread deliberately keeps only the newest frame. CPU is process CPU as a "
  "percentage of one core. Mean per-stage latency in the active run was 10.0 ms "
  "for the shared FaceMesh, 0.9 ms for eye analysis, 0.5 ms for head analysis, "
  "125.6 ms for object inference and 518.6 ms for face verification.")
p("The avatar renderer sustained 29.9 frames per second against a 30 frame target, "
  "with 34 draw calls and 40,304 triangles, and the page requestAnimationFrame rate "
  "was 59.96 fps with the renderer active against 60.14 fps after disposal. One "
  "end-to-end latency sample, taken by posting three tab-switch events and "
  "observing the avatar card, measured 2206.5 ms from request to the first state "
  "change. That interval includes the one-second server update and the 1.5 s "
  "browser poll, so it measures feedback latency rather than render time; a single "
  "sample is not a distribution.")

section("5.8", "Threats to Validity")
bullet("**Sample size.** One participant, one machine and 60-second windows. The "
       "runtime figures have no confidence intervals because runs were not repeated.")
bullet("**Threshold-informed split.** The gaze defaults were derived from the s1 "
       "corpus, so the s1 test result is an upper bound, and the only independent "
       "session was recorded with targets too close to the centre to test transfer.")
bullet("**Self-referential conformance.** The scoring rules were tested against "
       "their own specification, not against observed misconduct.")
bullet("**Heuristic confidence.** Gaze percentages, head percentages and object "
       "scores are not calibrated probabilities, and no deterrence study was run.")


# --------------------------------------------------------------------------
# Chapter 6
# --------------------------------------------------------------------------

chapter(6, "Discussion")

section("6.1", "Interpretation")
p("The results support a narrow but useful conclusion: the integration works. A "
  "single CPU process can capture, analyse and score a session while keeping the "
  "video responsive and the feedback deterministic. The scoring engine and the "
  "avatar behave as specified; those are claims about software behaviour, and they "
  "are the claims the evidence can carry.")
p("The detector results are more mixed, and the mix is informative. Horizontal gaze "
  "is usable within a session once the dead zone is calibrated from that session's "
  "own noise; vertical gaze is usable at the amplitudes the s1 protocol produced "
  "but not at the compressed amplitudes of s2. Head orientation is not usable at "
  "all, because the classifier reads yaw as roll and largely misses pitch. Phone "
  "recall is dominated by placement rather than by model capacity. The most useful "
  "finding is negative: a threshold set on one session does not transfer to "
  "another when the recording geometry differs, which is the strongest argument "
  "for the per-session calibration the design already performs.")

section("6.2", "Technical Strengths")
bullet("**Shared inference.** One FaceMesh pass serves gaze and head, which is the "
       "main reason the analysis loop remains usable on CPU.")
bullet("**Separation of concerns.** Detectors, scoring, avatar and interface have "
       "narrow interfaces and can be tested independently.")
bullet("**Transparent aggregation.** Every displayed point traces to a named "
       "episode, its duration, its group cap and its decay state.")
bullet("**Restrained, honest feedback.** The avatar cannot change the score and "
       "uses directive language, while camera loss or a pending identity produce "
       "explicit states instead of stale values.")

section("6.3", "Limitations and Ethical Considerations")
p("The system processes biometric data, audio and behavioural telemetry. The design "
  "minimises retention: live video is not written to disk and the report "
  "screenshots suppress the camera feed. Face photographs and encodings persist in "
  "MongoDB and in the passport-photo directory until an administrator deletes the "
  "user, and there is no automatic retention schedule, no encryption at rest and "
  "no consent record beyond the registration form. Those are material gaps for any "
  "real deployment.")
p("Three limitations bound the claims. There is no liveness detection, so a "
  "photograph or a replay can pass the identity check. The score is a heuristic "
  "index, and presenting it as a probability of misconduct would be wrong. And the "
  "evaluation covers one participant, so the detector numbers describe this setup "
  "rather than a population. A proctoring system also distributes power unevenly: "
  "false positives fall on the candidate while the institution controls the "
  "evidence, so human review must remain final.")

section("6.4", "Future Work")
bullet("**Detector evaluation and head repair.** Collect participant-disjoint data "
       "with edge targets for gaze and box annotations for phones, correct the yaw "
       "and pitch axes, and report accuracy, mAP, FAR and FRR.")
bullet("**Feedback study.** Measure whether the avatar changes behaviour, which is "
       "the deterrence question this report does not answer.")
bullet("**Liveness and deployment hardening.** Add presentation-attack detection, "
       "authentication, transport security and a retention policy before any "
       "high-stakes or networked use.")


# --------------------------------------------------------------------------
# Chapter 7
# --------------------------------------------------------------------------

chapter(7, "Conclusion")

section("7.1", "Summary of the Work")
p("This project built a working multimodal proctoring prototype and evaluated the "
  "parts that can be evaluated honestly. Five detectors feed one session: face "
  "verification, iris-based gaze estimation, landmark-based head pose, phone "
  "detection and speech transcription. Their outputs are converted into "
  "duration-weighted events, decayed, capped by evidence group and smoothed into a "
  "0-100 risk index whose every point is traceable. That index drives a "
  "deterministic four-state virtual invigilator which selects an expression and a "
  "prioritised message and never modifies the score.")

section("7.2", "Contributions")
p("The contribution is not a new detector. It is the integration of existing "
  "detectors into an event-based risk model with a real-time, non-accusatory "
  "feedback channel, and the discipline of evaluating that integration separately "
  "from detector accuracy. The project contributes an inspectable aggregation rule, "
  "a presentation-only avatar with documented state, message and cooldown logic, a "
  "reproducible harness for the deterministic layers and runtime, and a labelled "
  "evaluation that states its coverage and its limits.")
p("The avatar matters beyond decoration. Immediate, calm feedback is the point at "
  "which a monitoring system becomes a conversation rather than a silent record: "
  "it gives the candidate a chance to correct a minor deviation before it becomes "
  "a pattern, and it gives the invigilator a visible, timestamped trace of what the "
  "system noticed. That design choice, rather than any single detector, is what "
  "distinguishes this framework from a dashboard that only reports a number.")

section("7.3", "Concluding Remarks")
p("The system that was built meets its engineering objectives. The deterministic "
  "layers pass their checks, the runtime is usable on commodity hardware, and the "
  "gaze classifier no longer manufactures directions from noise. The detector "
  "results are preliminary, and the report says so: gaze works within a calibrated "
  "session, head orientation does not, phone detection depends on placement, and "
  "cross-session transfer remains unmeasured because the independent recording was "
  "geometrically inadequate. Those are honest limits, not failures of the method.")
p("The next step is data, not architecture. With participant-disjoint recordings, "
  "box annotations and a repaired head classifier, the same pipeline can be "
  "evaluated as a detector system rather than as a software system. Until then the "
  "prototype is suitable for controlled demonstration and as an evaluation "
  "platform, and it is explicitly not suitable for high-stakes invigilation. That "
  "conclusion is the intended outcome of a project whose central claim is that "
  "evidence and verdict must be kept apart.")
