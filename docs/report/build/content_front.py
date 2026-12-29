"""Front matter: cover, certificate, declaration, acknowledgements, abstracts."""

from model import front, p0

TITLE = "Intelligent Proctoring Detection Framework"
SUBTITLE = ("A Multimodal System for Behavioural Risk Assessment and "
            "Avatar-Based Feedback in Online Examinations")

front("cover",
      institution="[Institution Name]",
      department="[Department of Computer Science and Engineering]",
      title=TITLE,
      subtitle=SUBTITLE,
      degree="[Degree Programme]",
      author="Zoya [Surname]",
      roll="[Roll / Registration Number]",
      supervisor="[Supervisor Name]",
      year="2026",
      draft="First complete draft  ·  9 December 2026")

front("page", title="Certificate",
      body=[
          "This is to certify that the project report entitled "
          f"\u201c{TITLE}\u201d, submitted by Zoya [Surname] "
          "([Roll / Registration Number]) in partial fulfilment of the "
          "requirements for the award of the degree of [Degree Programme], is a "
          "record of bona fide work carried out by the candidate under my "
          "supervision and guidance.",
          "The work has not been submitted elsewhere for the award of any other "
          "degree or diploma. The report has been checked for plagiarism and is "
          "found to be within the permitted limits.",
      ],
      signatures=[
          ("[Supervisor Name]", "Project Supervisor"),
          ("[Head of Department]", "Head of the Department"),
          ("[External Examiner]", "External Examiner"),
      ])

front("page", title="Declaration",
      body=[
          "I declare that this report is my own work and that all sources of "
          "information, code, data and prior research used in its preparation "
          "have been acknowledged. No part of this report has been copied from "
          "any other report or publication without attribution.",
          "The evaluation results reported in Chapter 8 were produced by the "
          "scripts described in this report and in the accompanying repository. "
          "Where a result could not be measured, it is labelled as not measured "
          "rather than estimated.",
      ],
      signatures=[
          ("Zoya [Surname]", "Candidate"),
      ])

front("page", title="Acknowledgements",
      body=[
          "I thank my supervisor, [Supervisor Name], for guidance on scope, "
          "evaluation design and the decision to separate demonstrated behaviour "
          "from inferred misconduct.",
          "I thank the faculty and staff of [Department Name], [Institution "
          "Name], for access to laboratory equipment and for feedback on the "
          "dashboard design.",
          "I thank the participants who took part in informal usability checks of "
          "the avatar feedback. No participant data is included in this report; "
          "all screenshots use a suppressed camera feed.",
      ])

front("abstract", title="Abstract",
      body=[
          "Online examinations remove the physical examination room but not the "
          "integrity problem that the room was designed to manage. Manual "
          "invigilation does not scale, while many automated systems either "
          "monitor a single signal or produce a single opaque verdict. This "
          "report documents the design, implementation and evaluation of the "
          "Intelligent Proctoring Detection Framework, a single-process "
          "application that combines face verification, iris-based gaze "
          "estimation, landmark-based head-pose estimation, phone detection, "
          "speech transcription and rule-based behavioural risk scoring, and "
          "presents the result through a three-dimensional virtual invigilator.",
          "The system is built from accessible, CPU-only components: MediaPipe "
          "FaceMesh for facial landmarks, dlib for 128-dimensional face "
          "descriptors, YOLOv4-tiny through OpenCV DNN for phone detection, and "
          "the SpeechRecognition library for transcription. Detector outputs are "
          "converted into duration-weighted event episodes, capped by evidence "
          "group, decayed over time and smoothed before display. The avatar is a "
          "presentation layer: it maps the risk state to one of four server "
          "states and three facial expressions and never modifies the score.",
          "Evaluation is deliberately componentised. Deterministic harnesses "
          "confirm that the scoring rules and the avatar state machine behave as "
          "specified (11/11 and 13/13 checks), and the unit suite passes 69/69. A "
          "synthetic landmark test produced no false gaze direction in 7,500 "
          "neutral frames; this tests the classifier geometry, not human "
          "accuracy. The assembled system is measured at approximately 30 "
          "captured and 13 analysed frames per second on the test machine, with a "
          "single end-to-end feedback sample of 2206.5 ms. A small "
          "single-participant corpus was then collected. On it, gaze reaches 74.1 "
          "percent over the four measurable classes within the session that set "
          "the thresholds, head orientation remains at chance, and phone recall "
          "falls from 92 percent when the phone is held up to 8 percent when it "
          "lies flat. An independent second session could not test transfer: its "
          "target dots were too close to the centre to separate a direction from "
          "noise. These results are preliminary and are reported with coverage "
          "and caveats; every remaining unmeasured metric is listed with the data "
          "it requires.",
      ])

front("execsum", title="Executive Summary",
      body=[
          "This report presents a working multimodal proctoring prototype and an "
          "honest account of what has and has not been demonstrated. The "
          "contribution is not a new detector; it is the integration of existing "
          "detectors into an event-based risk model with a real-time, "
          "non-accusatory feedback channel.",
          "**What is implemented.** A student registers with a photograph and "
          "details; the face is encoded and stored. During a session the system "
          "verifies identity, estimates gaze and head pose from one shared "
          "FaceMesh pass, scans for phones once per second, transcribes speech, "
          "and computes a 0-100 risk score once per second. A rule-based avatar "
          "selects a state, an expression and a short message, with priority, "
          "cooldowns and hysteresis. A dashboard exposes five detection tabs, "
          "the risk card and the avatar, and can export a PDF report.",
          "**What is demonstrated.** Scoring rules match their specification "
          "across eleven controlled sequences; avatar state and message selection "
          "match across thirteen scenarios; the unit suite passes 69/69; and a "
          "synthetic landmark test produced no false gaze direction in 7,500 "
          "neutral frames. Runtime "
          "measurements characterise this machine: about 30 captured and 13 "
          "analysed frames per second, 34-43 percent of one core, and 460-572 MB "
          "resident memory. The avatar renders at 29.9 fps with 34 draw calls, "
          "and a single feedback sample measured 2206.5 ms.",
          "**What is not demonstrated.** The detector results are preliminary: "
          "one participant, one camera and one room. Face verification accuracy, "
          "ROC-AUC, phone mAP and word error rate remain unmeasured, and "
          "deterrence is not measured. The score is a heuristic index, not a "
          "probability of misconduct. Appendix D lists every remaining metric and "
          "the input required to produce it.",
          "**Recommendation.** The prototype is suitable for controlled "
          "demonstration and for use as an evaluation platform. It is not "
          "suitable for high-stakes invigilation until the labelled evaluation "
          "in Appendix D is completed, liveness detection is added and the "
          "identity gate is reviewed.",
      ])
