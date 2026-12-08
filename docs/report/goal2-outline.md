# Goal 2 — Approved-Ready Report Structure

**Status:** structure only; no report prose.
**Core target:** 30 pages from Abstract through References.
**Full target:** 35–40 pages including cover, certificate, declaration,
acknowledgements, contents, lists, abbreviations and appendices.
**Primary contribution:** the avatar feedback mechanism (Chapter 6).

---

## 1. Page allocation

### Preliminary pages (outside the 30-page core)

| Item | Pages |
|---|---:|
| Cover page | 1 |
| Certificate | 1 |
| Declaration | 1 |
| Acknowledgements | 1 |
| Table of Contents | 1–2 |
| List of Figures | 1 |
| List of Tables | 1 |
| Abbreviations and Symbols | 1 |
| **Subtotal** | **8–9** |

### Core report (Abstract → References) — 30 pages

| Chapter | Pages | Running total |
|---|---:|---:|
| Abstract | 1.0 | 1.0 |
| Executive Summary | 1.0 | 2.0 |
| 1. Introduction and Problem Definition | 1.5 | 3.5 |
| 2. Literature Review and Research Gap | 2.0 | 5.5 |
| 3. System Requirements and Analysis | 1.5 | 7.0 |
| 4. Proposed System and Architecture | 2.5 | 9.5 |
| 5. Methodology and Technical Implementation | 4.5 | 14.0 |
| 6. Cheating-Risk Scoring and Avatar Feedback Mechanism | 4.0 | 18.0 |
| 7. User Interface and System Workflow | 2.5 | 20.5 |
| 8. Testing, Results and Performance Evaluation | 4.0 | 24.5 |
| 9. Discussion, Limitations and Future Scope | 2.0 | 26.5 |
| 10. Conclusion | 1.0 | 27.5 |
| References | 1.5 | 29.0 |
| Buffer for figures/tables crossing page boundaries | 1.0 | **30.0** |

### Back matter (outside the core)

| Item | Pages |
|---|---:|
| Appendix A — Configuration reference | 1–2 |
| Appendix B — API and data schema | 1–2 |
| Appendix C — Evaluation annotation protocol | 1–2 |
| Appendix D — Additional result tables | 1–2 |
| **Total report** | **35–40 pages** |

---

## 2. Detailed table of contents

### Front matter

- Abstract
- Executive Summary
- Table of Contents
- List of Figures
- List of Tables
- Abbreviations and Symbols

### Chapter 1 — Introduction and Problem Definition (1.5 pages)

1.1 Background and Motivation
1.2 The Online Examination Integrity Problem
1.3 Limitations of Manual and Existing Remote Proctoring
1.4 Problem Statement
1.5 Aim and Objectives
1.6 Scope and Boundaries
1.7 Summary of Contributions
1.8 Organisation of the Report

### Chapter 2 — Literature Review and Research Gap (2 pages)

2.1 Review Method and Source Selection
2.2 Identity Verification in Remote Examinations
2.3 Gaze and Head-Pose-Based Attention Monitoring
2.4 Object and Environment Monitoring
2.5 Audio and Speech Analysis
2.6 Temporal Evidence Aggregation and Risk Scoring
2.7 Virtual Agents and Affective Feedback
2.8 Comparative Analysis of Reviewed Systems
2.9 Research Gap
2.10 Summary

### Chapter 3 — System Requirements and Analysis (1.5 pages)

3.1 Stakeholders and Primary Use Cases
3.2 Functional Requirements
3.3 Non-Functional Requirements
3.4 Hardware, Software and Network Constraints
3.5 Feasibility Analysis
3.6 Assumptions, Dependencies and Risks
3.7 Requirements Traceability
3.8 Summary

### Chapter 4 — Proposed System and Architecture (2.5 pages)

4.1 Design Goals and Architectural Principles
4.2 High-Level System Architecture
4.3 Process, Threading and Concurrency Model
4.4 End-to-End Data Flow
4.5 Session State Model
4.6 Module Decomposition
4.7 Deployment Architecture
4.8 Privacy, Security and Data-Retention Design
4.9 Architectural Trade-offs
4.10 Summary

### Chapter 5 — Methodology and Technical Implementation (4.5 pages)

5.1 Development and Integration Methodology
5.2 Camera Capture and Frame Management
5.3 Face Detection and Verification
5.4 Eye-Gaze Estimation
5.5 Head-Pose Estimation
5.6 Phone and Object Detection
5.7 Audio Monitoring and Speech Recognition
5.8 Calibration Procedure
5.9 Event Snapshot Construction
5.10 Session Lifecycle and API Layer
5.11 Dashboard Polling and Rendering
5.12 Configuration and Runtime Tuning
5.13 Summary

### Chapter 6 — Cheating-Risk Scoring and Avatar Feedback Mechanism (4 pages)

6.1 Rationale for Event-Based Scoring
6.2 Event Model and Episode Lifecycle
6.3 Continuous-Event Accumulation and Duration Weighting
6.4 Pulse Events and Repeated-Event Penalties
6.5 Temporal Decay
6.6 Group Caps and Raw-Score Normalisation
6.7 EMA Smoothing and Risk Categories
6.8 Identity Gate and Pending/Failed States
6.9 Worked Scoring Example
6.10 Avatar State Machine
6.11 Message Selection and Priority
6.12 Hysteresis, Cooldowns and Recovery
6.13 Three-Dimensional Expression Mapping
6.14 Why the Avatar Is Presentation-Only
6.15 Summary

### Chapter 7 — User Interface and System Workflow (2.5 pages)

7.1 Registration and Student Selection
7.2 Face-Verification Workflow
7.3 Live Monitoring Dashboard
7.4 Detection Tab Navigation and Results Panel
7.5 Risk and Avatar Presentation
7.6 Session Controls, Tab Guard and Termination
7.7 Recording and PDF Reporting
7.8 Empty, Pending and Error States
7.9 Responsiveness and Accessibility
7.10 Summary

### Chapter 8 — Testing, Results and Performance Evaluation (4 pages)

8.1 Evaluation Objectives and Research Questions
8.2 Datasets, Ground Truth and Annotation Protocol
8.3 Experimental Setup and Reproducibility
8.4 Unit, Regression and Integration Testing
8.5 Face Verification Evaluation
8.6 Eye-Gaze Evaluation
8.7 Head-Pose Evaluation
8.8 Object-Detection Evaluation
8.9 Audio-Monitoring Evaluation
8.10 Event-Processing and Scoring Validation
8.11 Avatar Trigger and Latency Evaluation
8.12 System Performance and Ablation Study
8.13 Threats to Validity
8.14 Summary

### Chapter 9 — Discussion, Limitations and Future Scope (2 pages)

9.1 Interpretation of Findings
9.2 Technical Strengths
9.3 Limitations of the Current Implementation
9.4 Ethical, Legal and Privacy Considerations
9.5 Comparison with Reviewed Systems
9.6 Future Scope
9.7 Summary

### Chapter 10 — Conclusion (1 page)

10.1 Summary of the Work
10.2 Objectives Revisited
10.3 Principal Contributions
10.4 Concluding Remarks

### Back matter

- References
- Appendix A — Configuration Reference
- Appendix B — API and Data Schema
- Appendix C — Evaluation Annotation Protocol
- Appendix D — Additional Result Tables

---

## 3. Proposed list of figures

Page numbers are assigned after typesetting; the planned chapter location is
shown. All figures are original diagrams, screenshots or plots produced for this
report unless a source is cited.

| No. | Figure | Chapter |
|---|---|---|
| 1.1 | Manual versus automated remote proctoring workflow | 1 |
| 1.2 | Scope of the implemented multimodal proctoring system | 1 |
| 2.1 | Taxonomy of remote-proctoring signals and feedback approaches | 2 |
| 3.1 | Stakeholder and use-case diagram | 3 |
| 3.2 | Requirements traceability map | 3 |
| 4.1 | High-level system architecture | 4 |
| 4.2 | Thread and process model | 4 |
| 4.3 | End-to-end data-flow diagram | 4 |
| 4.4 | Session state machine | 4 |
| 4.5 | Deployment topology | 4 |
| 5.1 | Camera capture and latest-frame slot | 5 |
| 5.2 | Face enrollment and verification pipeline | 5 |
| 5.3 | Iris-landmark geometry used for gaze normalisation | 5 |
| 5.4 | Head-pose axes and landmark set | 5 |
| 5.5 | YOLOv4-tiny phone-detection pipeline | 5 |
| 5.6 | Audio capture and speech-recognition pipeline | 5 |
| 5.7 | Calibration timing for eye and head trackers | 5 |
| 6.1 | Event-episode lifecycle | 6 |
| 6.2 | Exponential decay of a single episode | 6 |
| 6.3 | Duration weighting for continuous events | 6 |
| 6.4 | Group-cap and raw-score composition | 6 |
| 6.5 | EMA response to a step change in raw score | 6 |
| 6.6 | Avatar state machine with hysteresis | 6 |
| 6.7 | Message-priority decision tree | 6 |
| 6.8 | Avatar state, expression and message mapping | 6 |
| 6.9 | Worked-example timeline and score trace | 6 |
| 7.1 | Registration and verification workflow | 7 |
| 7.2 | Dashboard layout and information hierarchy | 7 |
| 7.3 | Detection tab navigation and results panel | 7 |
| 7.4 | Risk card and avatar feedback in the live dashboard | 7 |
| 7.5 | Tab-guard warning and termination flow | 7 |
| 7.6 | PDF report structure | 7 |
| 8.1 | Evaluation pipeline and data splits | 8 |
| 8.2 | Gaze confusion matrix | 8 |
| 8.3 | Head-pose confusion matrix | 8 |
| 8.4 | Face-verification ROC curve | 8 |
| 8.5 | Face-verification precision–recall curve | 8 |
| 8.6 | Phone-detection precision–recall curve | 8 |
| 8.7 | Predicted versus annotated bounding boxes | 8 |
| 8.8 | Score trace for controlled event sequences | 8 |
| 8.9 | Avatar state-selection accuracy | 8 |
| 8.10 | Feedback latency distribution | 8 |
| 8.11 | FPS, CPU and memory during monitoring and verification | 8 |
| 8.12 | Ablation: with and without avatar rendering | 8 |

---

## 4. Proposed list of tables

| No. | Table | Chapter |
|---|---|---|
| 2.1 | Comparison of reviewed proctoring systems | 2 |
| 2.2 | Research gap mapped to project objectives | 2 |
| 3.1 | Functional requirements | 3 |
| 3.2 | Non-functional requirements | 3 |
| 3.3 | Hardware and software constraints | 3 |
| 3.4 | Requirements traceability matrix | 3 |
| 4.1 | Module inventory and responsibilities | 4 |
| 4.2 | Thread inventory and cadence | 4 |
| 4.3 | Technology stack | 4 |
| 5.1 | Face-verification parameters | 5 |
| 5.2 | Gaze-classification thresholds | 5 |
| 5.3 | Head-pose thresholds | 5 |
| 5.4 | Object-detection parameters | 5 |
| 5.5 | Audio parameters | 5 |
| 5.6 | Runtime configuration variables | 5 |
| 6.1 | Event definitions, weights and durations | 6 |
| 6.2 | Group caps | 6 |
| 6.3 | Risk categories | 6 |
| 6.4 | Avatar states, labels and thresholds | 6 |
| 6.5 | Avatar message priority | 6 |
| 6.6 | Avatar timing constants | 6 |
| 6.7 | Worked scoring example | 6 |
| 7.1 | Dashboard regions and data sources | 7 |
| 7.2 | Detection tabs and displayed metrics | 7 |
| 7.3 | Session states and controls | 7 |
| 8.1 | Dataset summary | 8 |
| 8.2 | Annotation protocol and label definitions | 8 |
| 8.3 | Test-case matrix | 8 |
| 8.4 | Metric-selection matrix | 8 |
| 8.5 | Unit and regression test results | 8 |
| 8.6 | Gaze per-class results | 8 |
| 8.7 | Head-pose per-class results | 8 |
| 8.8 | Face-verification results | 8 |
| 8.9 | Object-detection results | 8 |
| 8.10 | Audio results | 8 |
| 8.11 | Scoring validation results | 8 |
| 8.12 | Avatar validation results | 8 |
| 8.13 | Performance and ablation results | 8 |
| 9.1 | Comparison with literature | 9 |
| 9.2 | Limitations and mitigation | 9 |

---

## 5. Chapter organisation and anti-repetition rules

- **Chapter 1** states the problem and objectives only; it does not describe the
  implementation.
- **Chapter 2** reviews prior work and ends with the gap; it does not repeat the
  project architecture.
- **Chapter 3** defines requirements and constraints; implementation choices
  belong to Chapters 4–6.
- **Chapter 4** explains structure, threads, data flow and deployment; detailed
  algorithms belong to Chapter 5.
- **Chapter 5** explains each detector once: model, input/output, pipeline,
  equation, threshold and limitation. Chapter 8 evaluates them but does not
  re-derive the equations.
- **Chapter 6** is the only place where scoring and avatar rules are derived in
  full. Earlier chapters may reference the mechanism but must not duplicate it.
- **Chapter 7** covers the user-facing workflow and interface; it does not repeat
  detector internals.
- **Chapter 8** presents datasets, protocol, results and interpretation. Raw
  numbers appear here; limitations are summarised in Chapter 9.
- **Chapter 9** discusses meaning, limitations, ethics and future work without
  re-listing results.
- **Chapter 10** closes the argument in one page.

Cross-reference rule: every figure and table is cited in the text before or at
first appearance; every equation is numbered and every symbol defined once.

---

## 6. Additional sections that should be added

| Recommendation | Why it is needed | Placement |
|---|---|---|
| Ethics, consent and privacy | Webcam, face embeddings, audio transcripts and minors are sensitive; the report must state consent, retention and access controls | 3.6 / 9.4 |
| Reproducibility package | Exact versions, config values, seeds, hardware and commands are needed to defend results | 8.3 + Appendix A |
| Annotation protocol | Labels are the weakest point in gaze/head/event evaluation; a written protocol prevents post-hoc labelling | Appendix C |
| Instrumentation and logging schema | The code has snapshots but no persistent event log; the report must be explicit about what can and cannot be measured | 8.2 + Appendix B |
| Failure-mode analysis | Camera loss, MongoDB loss, missing YOLO weights, no WebGL and microphone failure are real operational states | 4.9 / 9.3 |
| Cost and resource analysis | CPU-only deployment and the 15 fps cap are design constraints, not incidental details | 8.12 / 9.5 |
| Comparison with commercial proctoring | Positions the contribution without unsupported superiority claims | 2.8 / 9.5 |
| Limitations of the avatar as a persuasive agent | The avatar is rule-based, not affective computing or an LLM; overclaiming would be academically unsafe | 6.14 / 9.3 |

---

## 7. Figure and table production notes

- Architecture, thread, data-flow, state-machine and workflow figures should be
  vector diagrams generated from the source code, not generic stock diagrams.
- Confusion matrices, ROC/PR curves and performance charts must be generated from
  the evaluation CSV, with the script and data hash recorded.
- Application screenshots must use a test account and blurred or synthetic video
  content; no real student face should appear in the report.
- Avatar illustrations should show the three actual expressions (`neutral`,
  `concerned`, `angry`) and the four server states
  (`neutral`, `alert`, `warning`, `critical`).
- Tables should use chapter-based numbering and be referenced in the text.
- Placeholder figures are permitted only while the evaluation is pending and must
  be labelled “placeholder — result not yet measured”.
