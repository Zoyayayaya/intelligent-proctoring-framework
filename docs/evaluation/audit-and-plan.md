# Experimental Evaluation — Repository Audit and Plan

**Status:** audit complete; evaluation pipeline not implemented.
**Repository:** `C:\Users\hp\Desktop\intelligent-proctoring-framework`
**Audit date:** 2026-12-08
**Scope:** evaluation feasibility only. No detector logic, application code, scoring weights or avatar behaviour will be changed.

---

## 1. Audit summary

The system is not a single classifier. It contains:

- a pretrained face detector and face-embedding verifier;
- a heuristic iris-geometry gaze classifier;
- a landmark-vector head-pose classifier;
- a pretrained YOLOv4-tiny phone detector;
- an ASR-based audio monitor with no acoustic classifier;
- a deterministic event/risk engine;
- a deterministic rule-based avatar state machine;
- a browser dashboard and Three.js renderer.

Accuracy metrics are valid only for the first four groups. The risk and avatar layers can be validated for rule conformance, not for “cheating accuracy.”

### 1.1 Component and prediction format

| Component | Model / algorithm | Output actually exposed | Confidence / score | Valid quantitative evaluation |
|---|---|---|---|---|
| Face detection | dlib HOG + linear SVM | face rectangles, face count | none exposed | precision/recall vs face boxes, if labelled |
| Face verification | 128-D dlib descriptor + Euclidean distance | `(is_match, status, confidence)` | `1 − distance`; mixed 0–1 / 0–100 returns | FAR, FRR, EER, ROC/AUC, PR/AP with identity pairs |
| Eye gaze | MediaPipe FaceMesh iris + eye geometry | status string and hard code (`looking_left`, etc.) | heuristic percentage embedded in string; raw `rel_x/rel_y` not exposed | accuracy, macro P/R/F1, confusion matrix; ROC only with a continuous score |
| Head pose | landmark-derived roll/pitch/yaw | direction code, direction vector, counts, straight-time % | heuristic percentage; angles not exposed by current metrics | accuracy, macro P/R/F1, confusion matrix, angular MAE if reference angles exist |
| Phone/object | YOLOv4-tiny COCO, class 67 only | object name, class score, box, timestamp in `current_detections`; CSV keeps only object/time/confidence | YOLO class score | precision, recall, F1, PR/AP, mAP@0.5 with bbox annotations |
| Face count | dlib HOG at 0.5 scale | integer face count | none | count error / multi-face event detection |
| Audio monitoring | PyAudio + SpeechRecognition | transcript, words, sentences, speech frequency, energy threshold | no acoustic confidence | VAD precision/recall if boundaries labelled; ASR WER/CER |
| Audio classification | none | — | — | **not possible**: no silence/noise/speech classifier exists |
| Event generation | boolean snapshot flags | event episodes, points, active flag, duration | all scored events forced to confidence 1.0 | rule-conformance and temporal validation |
| Risk scoring | duration/decay/caps/EMA | 0–100 heuristic score, category, contributions, history | heuristic, not a probability | score trace vs code-derived expected values |
| Avatar | rule-based state machine | state, label, message, tone, monitoring flag | none | state/message correctness, latency, cooldown compliance |
| 3D avatar | Three.js procedural renderer | visual expression | none | render FPS, CPU, feedback latency; no accuracy metric |

### 1.2 Important validity distinctions

- The risk score is **not** a probability of cheating.
- Gaze/head “confidence” is a threshold-relative heuristic, **not** a calibrated probability.
- YOLO scores are model confidences, not calibrated probabilities.
- Face “confidence” is `1 − descriptor distance`, a similarity score.
- A gaze-away event is **not** evidence of cheating without independent ground truth.
- `looking_away` event detection and `cheating` classification are different targets; this evaluation will not conflate them.

---

## 2. Existing data, logs and prior measurements

### 2.1 Repository data inventory

| Asset | Exists? | Contents | Can support accuracy metrics? |
|---|---|---|---|
| `eye_tracking.log` | Yes | Unlabelled gaze changes, 100% labels, speech transcripts, session events | **No** — no ground-truth labels; useful only as descriptive/qualitative evidence |
| `object_detections.csv` | Yes | 13 positive `cell phone` rows, confidence 0.568–0.973; no negatives, no boxes | **No** — positive-only log, no ground truth; cannot compute precision/recall/mAP |
| `passport_photos/` | Empty | — | No |
| Labelled images/videos | No | — | No |
| `frames.npy` / `webcam_like.jpg` | Absent | — | No |
| Recorded examination sessions | No | — | No |
| MongoDB verification logs | Runtime DB, not repository | Authorized-user verification attempts | No impostor ground truth |
| `tests/` | Yes | 31 unit tests: 25 avatar, 3 gaze, 3 head | Logic regression only, not model accuracy |
| `benchmarks/` | Yes | Component and pipeline timing; requires a face image | Performance only, no accuracy |
| `docs/optimization-report.md` | Yes | Prior performance measurements on Ryzen 7 7735U | Prior evidence only; must be re-run for the report |

### 2.2 What the existing logs can and cannot show

**`eye_tracking.log`** contains many rapid 100%-confidence gaze changes during an unlabelled session (`Looking Right`, `Looking Left`, `Looking Up`, `Looking Down`, `Looking at Screen`). This is useful to illustrate instability and to motivate the gaze audit, but it cannot produce accuracy, precision, recall or F1 because no independent frame-level label exists.

**`object_detections.csv`** confirms that the phone detector fired 13 times with confidences 0.568–0.973 in one session. It contains no true negatives, no bounding boxes and no annotation, so it cannot produce precision, recall or mAP. It can only be reported as an instrumentation smoke test, or used to describe the confidence distribution.

### 2.3 Prior performance evidence available for reproduction

`docs/optimization-report.md` reports, on an AMD Ryzen 7 7735U, CPU-only, 640×480:

- baseline monitoring: 17.15 analysis/s, 28% of one core, ~640 MB RSS;
- optimised monitoring: 15.0 analysis/s, 24–25%, 576–587 MB;
- optimised verification: 14.7–15.0 analysis/s, 58–60%, 604–614 MB;
- verification: 488–620 ms/check;
- YOLOv4-tiny: 97–126 ms;
- HOG upsample 0: 51.9 ms; upsample 1: 200.7 ms;
- one dlib encoding: 431 ms;
- shared FaceMesh: 7.53 ms; eye analysis 0.35 ms; head 0.34 ms.

These are prior measurements, not new results. They will be labelled as prior evidence unless re-run under a recorded configuration.

---

## 3. Evaluability matrix

| Evaluation target | Current data | Quantitative now? | Required data |
|---|---|---|---|
| Gaze 5-class accuracy/F1/confusion | Unlabelled log only | **No** | cue-labelled frames with participant-disjoint split |
| Head 5-class accuracy/F1/confusion | None | **No** | cue-labelled frames |
| Head angular MAE | None | **No** | reference angles from gimbal or calibrated rig |
| Face FAR/FRR/EER/ROC/AUC | No identity pairs | **No** | genuine/impostor pairs, identity-disjoint |
| Face count / multiple faces | None | **No** | annotated face counts |
| Phone precision/recall/F1/mAP | Positive-only CSV, no boxes | **No** | bbox annotations and negatives |
| Other COCO classes | Discarded by detector | **No** | detector does not output them |
| Audio VAD | No labelled boundaries | **No** | segment labels |
| ASR WER/CER | Transcripts in log, no reference | **No** | audio + human transcript |
| Audio 3-class (silence/noise/speech) | No classifier | **Not applicable** | would require a new model, not an evaluation |
| Risk rule conformance | Code + unit-testable | **Yes, after approval** | synthetic timestamped event snapshots |
| Risk false alarms vs cheating | No cheating ground truth | **No** | independent cheating annotations |
| Avatar state/message correctness | Deterministic code + 25 tests | **Yes, mostly** | expected mapping table |
| Avatar latency | No instrumentation | **Yes, after approval** | browser timestamps |
| Avatar deterrence | None | **No** | controlled user study |
| System FPS/latency/CPU/RSS | `/perf_metrics`, benchmarks | **Yes, after approval** | recorded hardware/config |
| Event detection latency | No event timestamp export | **Partial** | harness/browser instrumentation |

---

## 4. Dataset and annotation plan

All counts are **planned targets**, not collected samples.

### D1 — Gaze and head pose

| Item | Plan |
|---|---|
| Source | Consent-verified adults in a controlled room; 640×480 webcam at 30 fps; same lighting as deployment |
| Participants | 20 target, minimum 15; varied glasses, skin tone, hair, facial hair |
| Sessions | 3 per participant (different distance/lighting) |
| Classes | Gaze: centre, left, right, up, down. Head: straight, left, right, up, down |
| Capture | 5 s per class after a 1 s settle; 15 analysed fps → ~375 frames/session → ~22,500 frames total at 20 participants |
| Annotation | On-screen cue is the label; discard 0.5 s around cue transitions, blinks and no-face frames; two reviewers audit 10%; adjudicate disagreements |
| Distribution | Balanced by design; report actual counts and exclusions |
| Split | Participant-disjoint 60/20/20; no participant or near-duplicate session in two splits |
| Extra for angles | Gimbal at 0°, ±10°, ±20° for angular MAE; otherwise no angular claim |

### D2 — Face verification

| Item | Plan |
|---|---|
| Source | Consent-verified volunteers; enrolment photo + live clips |
| Identities | 30 target |
| Samples | 5 enrolment images and 3 live clips (10 s) per identity |
| Conditions | Authorized, unauthorized, no-face, blurred, dark, partial occlusion |
| Pairs | Genuine and impostor pairs generated by identity-disjoint protocol |
| Annotation | Known identity + quality label |
| Split | Identity-disjoint; no identity in both enrolment and test; threshold chosen on validation only |

### D3 — Phone object detection

| Item | Plan |
|---|---|
| Source | Custom phone clips, plus COCO 2017 val subset if licence permits |
| Samples | 300 positive phone images/clips, 300 negatives, 100 other-object images (target) |
| Annotation | COCO-format bounding boxes; phone class only |
| Distribution | Vary scale, angle, occlusion, lighting; report actual counts |
| Split | Image/session-level 70/15/15; no near-duplicate frames across splits |
| Scope | Evaluate only `cell phone`; other COCO classes are not scored by the application |

### D4 — Audio

| Item | Plan |
|---|---|
| Source | 15 consenting speakers, 16 kHz mono |
| Conditions | Silence, environmental noise, speech |
| Samples | 60 s per condition per speaker (45 min target) |
| Annotation | VAD boundaries and human transcript |
| Split | Speaker-disjoint |
| Scope | VAD and ASR; **no** 3-class acoustic classifier exists |

### D5 — Event and risk sequences

| Item | Plan |
|---|---|
| Source | Synthetic timestamped snapshots, no camera |
| Scenarios | neutral; brief gaze; sustained gaze; head; phone; multiple faces; face absent; identity failure; tab switches; mixed; decay; flicker |
| Repeats | 3 deterministic runs per scenario |
| Ground truth | Event timeline and code-derived expected points/caps/EMA, not cheating labels |
| Purpose | Rule conformance, monotonicity, decay, cap and transition validation |

### D6 — Avatar

| Item | Plan |
|---|---|
| Source | Synthetic risk snapshots + browser session |
| Scenarios | 0/19/20/49/50/79/80/100; every message priority; camera off; identity pending/failed; cooldown; repeated event |
| Samples | 20 scenarios × 3 repeats |
| Annotation | Expected state, label, message, expression, max latency |
| Raters | Two raters for message appropriateness (1–5 rubric), optional |
| Scope | Correctness and latency; **no deterrence claim** |

### D7 — System performance

| Item | Plan |
|---|---|
| Hardware | Current Ryzen 7 7735U first; additional profiles only if available |
| Runs | 10 runs × 5 min per condition where practical |
| Conditions | monitoring; verification; object on/off; avatar on/off; analysis 15 fps/uncapped |
| Metrics | capture/analysis FPS, dropped frames, stage latency p50/p95, CPU %, RSS, event latency |
| Source | `/perf_metrics`, OS counters, browser trace |

---

## 5. Metric-selection matrix

| Component | Primary metrics | Secondary metrics | ROC/PR valid? |
|---|---|---|---|
| Gaze 5-class | accuracy, macro P/R/F1, confusion matrix | per-class recall, confidence calibration | ROC only with a continuous per-class decision score; current hard labels are insufficient |
| Head 5-class | accuracy, macro P/R/F1, confusion matrix | left/right error analysis | ROC only with continuous scores; angles can support angular MAE |
| Head angles | MAE, RMSE per axis | Bland–Altman | not applicable |
| Face verification | FAR, FRR, EER, accuracy | ROC/AUC, PR/AP, threshold sweep | yes, using distance/similarity scores and identity pairs |
| Face detection/count | precision, recall, F1 | IoU, count error | PR if boxes available |
| Phone detection | precision, recall, F1 at 0.45 | PR/AP, mAP@0.5, IoU | yes, with bbox annotations; ROC not appropriate for detection |
| Audio VAD | precision, recall, F1 | latency | only with segment labels |
| ASR | WER, CER | sentence accuracy | not applicable |
| Audio 3-class | — | — | **not applicable** (no classifier) |
| Event/risk | exact point/cap/EMA conformance, score MAE vs code-derived expected, monotonicity | transition timing | not applicable; no cheating ground truth |
| Avatar | state/message accuracy, cooldown compliance | latency p50/p95, trigger frequency | not applicable |
| System | FPS, dropped frames, CPU %, RSS | p95 latency, ablation deltas | not applicable |

### 5.1 Rules for valid metrics

1. Do not compute ROC/AUC from hard labels. Export distances or continuous scores first.
2. Do not call a heuristic score a probability.
3. Do not use test data to tune thresholds.
4. Do not treat detector output as ground truth.
5. Do not call gaze-away “cheating.”
6. Do not claim avatar deterrence without a user study.

---

## 6. Experimental plan after approval

### 6.1 Component accuracy

1. **Face verification:** build identity-disjoint genuine/impostor pairs; compute dlib distances; sweep threshold on validation; report FAR/FRR/EER, ROC/AUC, PR/AP, accuracy with confidence intervals.
2. **Gaze:** replay labelled frames; call `EyeTracker.detect_face` and `process_frame`; export hard code plus raw normalised offsets/thresholds needed for a continuous score; report confusion matrix, accuracy, macro P/R/F1, per-class errors; optional one-vs-rest ROC explicitly labelled heuristic.
3. **Head:** replay labelled frames; call `HeadDetector.process_frame`; export code and angles; report confusion matrix/F1; angular MAE only if gimbal ground truth exists.
4. **Object:** replay annotated images; call `ObjectDetector.process_frame`; read `current_detections` boxes/scores; match at IoU 0.5; report precision/recall/F1, PR/AP, mAP@0.5.
5. **Audio:** evaluate VAD boundaries and ASR WER/CER only if labelled audio exists; otherwise mark not conducted.

### 6.2 Risk scoring — controlled sequences

Use `ScoringEngine` directly with synthetic timestamps and event flags. Export per second:

```text
t, event, present, duration_s, points, group, raw_score, ema_score, category
```

Scenarios:

- S0 neutral 60 s;
- S1 brief gaze (< min duration);
- S2 sustained gaze;
- S3 head away;
- S4 phone;
- S5 multiple faces;
- S6 face absent;
- S7 identity failure / pending gate;
- S8 repeated tab switches;
- S9 mixed events;
- S10 decay after events end;
- S11 boundary flicker around 20/50/80.

Compare observed points, caps and EMA against values computed independently from the code. Report error, not accuracy.

### 6.3 Avatar feedback

- Unit-test every state/message at 0/19/20/49/50/79/80/100.
- Test cooldown, minimum display, downgrade persistence and neutral recovery.
- Test repeated events and priority collisions.
- Measure browser latency from `/status` response to `data-state` and Three.js expression change.
- Measure trigger frequency under scripted sequences.
- Run dashboard with avatar canvas enabled/disabled and compare FPS/CPU.

### 6.4 System performance

- Use `/perf_metrics` for capture/analysis FPS, dropped frames and stage EMAs.
- Use OS counters for CPU and RSS; reuse `benchmarks/common.rss_mb`.
- Use `benchmarks/bench_pipeline.py` with a recorded clip or a consented face image; no synthetic face should be treated as accuracy data.
- Use Playwright/Puppeteer for browser latency and avatar on/off tests.
- Record hardware, OS, Python/package versions, config values and commit hash.

### 6.5 Statistics

- Report mean, standard deviation and 95% confidence intervals.
- For proportions, use Wilson intervals.
- For paired ablations, use paired bootstrap or a paired test; do not compare single runs.
- Report class support and exclusions with every metric.

---

## 7. Planned visualisations

Only generated from actual results; no illustrative values.

| Figure | Source | Status |
|---|---|---|
| Gaze confusion matrix | D1 test split | pending data |
| Head-pose confusion matrix | D1 test split | pending data |
| Per-class precision/recall/F1 bars | D1/D2/D3 test results | pending data |
| Face ROC with AUC | D2 distance scores | pending data |
| Face precision–recall with AP | D2 | pending data |
| Phone precision–recall / mAP | D3 | pending data |
| Predicted vs annotated boxes | D3 | pending data |
| Score trace for S0–S11 | D5 | pending approval |
| Avatar state timeline | D6 | pending approval |
| Avatar latency distribution | browser run | pending approval |
| FPS / CPU / RSS bars | D7 | pending approval |
| Avatar on/off ablation | D7 | pending approval |

All figures: 300 dpi PNG, PDF/SVG where appropriate, titled axes, legend, source note, chapter-based numbering.

---

## 8. Evaluation directory and scripts (to create after approval)

```text
evaluation/
  README.md
  configs/
    eval.yaml
  annotations/
    gaze_head.csv
    face_pairs.csv
    phone_boxes.csv
    audio_segments.csv
  datasets/
    raw/            # not committed; consent-controlled
    processed/      # derived features/CSV; no raw faces if avoidable
  scripts/
    replay_gaze_head.py
    eval_gaze.py
    eval_head.py
    eval_face.py
    eval_object.py
    eval_audio.py
    simulate_scoring.py
    simulate_avatar.py
    eval_system.py
    make_figures.py
  results/
    metrics.json
    metrics.csv
    splits.json
    figures/
  logs/
```

No application module will be modified. Evaluation scripts will import the existing classes and read their outputs. If a continuous score is not exposed, the harness will replicate the documented formula from the same inputs; it will not change the detector.

---

## 9. Actual results available today

| Check | Result | Type |
|---|---|---|
| Unit tests | 31/31 pass | actual |
| `py_compile` | pass | actual |
| Avatar state mapping unit tests | 25 pass | actual |
| Gaze vertical-label unit tests | 3 pass | actual |
| Head-straight-time unit tests | 3 pass | actual |
| Object detections CSV | 13 positive phone rows, conf 0.568–0.973 | descriptive only |
| Gaze log | unlabelled 100%-confidence gaze events | descriptive only |
| Accuracy / F1 / FAR / FRR / mAP / WER | not measured | missing data |
| ROC/AUC / PR/AP | not measured | missing continuous scores and labels |
| Risk score conformance | not yet run | awaiting approval |
| Avatar latency | not yet measured | awaiting approval |
| FPS/CPU/RSS | prior report only; not re-run | prior evidence |
| Deterrence | not measured | requires user study |

---

## 10. Limitations and risks

1. No labelled data exists in the repository.
2. No face images or video clips exist; benchmark scripts cannot run without a face image or clip.
3. Gaze/head confidence is heuristic; calibration and neutral-zone error remain.
4. Head left/right and roll labels have sign inconsistencies; evaluation must test them explicitly.
5. Face verification confidence has mixed scales; normalise before threshold sweeps.
6. Phone CSV lacks boxes and negatives; it cannot support precision/recall.
7. Audio has no acoustic classifier; only VAD and ASR can be evaluated.
8. Risk score is deterministic but not a probability; no cheating labels exist.
9. Avatar feedback has no user study; deterrence must not be claimed.
10. Performance is machine-specific; results must state hardware and configuration.
11. Data collection requires consent, secure storage and retention rules.
12. Public datasets may not match the deployment camera, lighting or MediaPipe pipeline; report domain shift.

---

## 11. Approval gates

Before implementation, confirm:

1. **Data collection:** approve the D1/D2/D3/D4 protocols, consent and target counts.
2. **Evaluation harness:** approve read-only scripts that import existing modules and add no detector logic.
3. **Performance tests:** approve live webcam/benchmark runs on this machine and browser-based avatar latency tests.
4. **Unlabelled logs:** approve using `eye_tracking.log` and `object_detections.csv` only as descriptive evidence, never as accuracy ground truth.
5. **Scope:** confirm phone-only object evaluation and no 3-class audio claims.
6. **Public data:** confirm whether to add COCO val / LFW-style public data or use custom data only.

Until approval, no evaluation code, dataset or result file will be created.
