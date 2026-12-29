# Presentation blueprint — Intelligent Proctoring Avatar

**Status:** draft for approval
**Date:** 2026-12-16
**Purpose:** final minor-project defence to faculty examiners
**Length:** 14 main slides + 3 appendix slides · 16:9 · live delivery with speaker notes

---

## 1. Brief

| Item | Decision |
|---|---|
| Subject | Intelligent Proctoring Avatar — a multimodal proctoring prototype whose distinctive contribution is transparent event scoring plus real-time, non-accusatory avatar feedback |
| Objective | Convince examiners that the system is a coherent, working and honestly evaluated contribution, with the avatar feedback loop as the distinctive idea |
| Audience | Supervisor and faculty examiners, moderately technical, familiar with ML/CV basics; they will probe evidence and limitations |
| Central message | The project shows that monitoring can be made *inspecting-first and non-accusatory*: detector outputs become transparent, capped, decaying evidence, and a presentation-only avatar turns that evidence into calm, prioritised feedback — validated where validation is possible and openly limited where it is not. |
| Desired response | Examiners see a defensible design contribution, trust the reported evidence, and accept the stated limits as rigour rather than gaps |
| Visual direction | Academic / research, editorially polished |
| Format | 16:9 editable PPTX + matching PDF, speaker notes, references slide, appendix |
| Sources | 30-page technical report (`docs/report/`), evaluated outputs in `evaluation/`, source in repo root |

## 2. Narrative architecture

**Problem → gap → design → proof → limits → contribution**

1. **Problem (2–3):** online exams replace the invigilated room with a webcam; observable signals are behavioural and never proof of misconduct.
2. **Gap (3):** existing monitoring mostly reports numbers to an invigilator; the candidate rarely gets timely, non-accusatory feedback, and the aggregation rule is hidden.
3. **Design (4–9):** the system: one session, five detectors, one explicit snapshot; event-based scoring (duration, decay, caps, EMA); the avatar state machine, messages and renders; the dashboard in context.
4. **Proof (10–11):** deterministic conformance (69/69, 11/11, 13/13, 0/7,500 synthetic false labels) and runtime/feedback performance.
5. **Limits (12):** what the evidence does not show — preliminary single-participant detectors (details in appendix), head-pose failure, no liveness, no deterrence study, heuristic index not a probability.
6. **Contribution (13–14):** an inspectable aggregation rule, a presentation-only feedback layer, a reproducible evaluation harness; close with questions.

Detector accuracy is deliberately **not** on the main path (per interview decision); it appears in Appendix A1 with full caveats.

## 3. Slide-by-slide outline

| # | Title (draft) | Purpose | Key message | Content | Visual / layout | Source |
|---|---|---|---|---|---|---|
| 01 | Intelligent Proctoring Avatar | Open the defence | This is a working system with a clear design idea | Project title; Minor Project Presentation; Adiba Ansari; M.Tech (Computational Mathematics); Roll 25MCT002; under the supervision of Dr. Shahzad Alam; JMI; December 2026 | Dark cover; crest; generated atmospheric background (navy, abstract feedback motif) | Institutional details |
| 02 | A webcam sees behaviour, not intent | Frame the problem | Signals are weak and ambiguous; accusation carries cost | Gaze, head, phone, faces, speech, tab — each a behavioural signal; none is proof; false accusation harms, missed one devalues | Statement-style title + 6 signal chips + one pull-quote panel | Report Ch. 1 |
| 03 | Monitoring that only watches leaves the candidate guessing | State the gap | Existing systems report numbers; few give timely, restrained feedback; aggregation is opaque | Two-column contrast: "typical loop" (detect → score → invigilator) vs "this project" (detect → explainable score → candidate-facing avatar); gap statement | Split layout with native flow strip | Report Ch. 2 §2.7 |
| 04 | Inside the system | Section divider | Shift from problem to design | Section number 01, three-word framing | Dark full-bleed; generated feedback-loop illustration; no data | — |
| 05 | One session, five signals, one explicit snapshot | Explain the end-to-end flow | Every detector reaches the score through one inspectable interface | Register → verify identity → calibrate → monitor → 1 Hz snapshot → score → avatar → report | Native horizontal workflow diagram (6–7 nodes) with one highlighted path | Report Ch. 3, Fig 3.2 |
| 06 | Behaviour becomes evidence through events, not frames | Explain the scoring model | Duration weighting, decay, caps and EMA turn noisy detections into a stable 0–100 index | Event episode lifecycle; duration factor; half-life decay; group caps (identity 45, attention 25, objects 45, context 30); EMA α=0.5; categories; worked micro-example (gaze 15 + head 10 → capped 25; phone 45) | Native pipeline strip + small worked-example card | `scoring.py`, report Ch. 4 §4.1–4.4 |
| 07 | Four states, three expressions, one calm channel | Explain the avatar mechanism | Entry is immediate; exit is deliberately slow; face shows concern, not accusation | State thresholds 20/50/80 and exits 17/47/77; persistence 3 s / 10 s neutral; expressions neutral/concerned/angry; real renders | State diagram (native) + three real avatar renders row | `avatar.py`, report Ch. 4 §4.5–4.7 |
| 08 | The dashboard shows the evidence and the agent in one view | Show the product in context | Candidate and invigilator see score, reasons and feedback together | Real dashboard screenshot (camera suppressed); callouts: session banner, risk card, avatar card/message, detection tabs | Screenshot-led layout with 3–4 numbered annotations | `docs/report/assets/dashboard-cropped.png` |
| 09 | Message priority keeps feedback specific and restrained | Show behaviour rules | Phone outranks attention; combined conditions get one sentence; cooldown prevents nagging | Priority table (phone 100, combined 90, gaze 80, head 70, tab 60, faces 50, absent 40, identity 35); 10 s cooldown, 8 s min display; storyboard: normal / sustained attention / phone / recovery with real renders + actual messages | Storyboard strip (4 rows) + small timing chips | `avatar.py`, report Ch. 4 §4.6–4.8 |
| 10 | Proof: the deterministic layers behave exactly as specified | Present conformance evidence | Rules are tested, not asserted | Metric cards 69/69 unit, 11/11 scoring, 13/13 avatar, 0/7,500 synthetic false directions; small score-progression chart (stored trace) | 4 metric cards + compact chart | `verification/results`, `evaluation/results/scoring_traces.csv` |
| 11 | Proof: the system holds a usable frame rate on ordinary hardware | Present runtime evidence | CPU-only operation is viable; feedback arrives within seconds | 30 captured / 12.7 analysed fps; CPU 34–43% of one core; memory 460–572 MB; avatar 29.9 fps, 34 draw calls; feedback latency 2206.5 ms (single sample, caveat) | Metric row + small performance chart | Report Ch. 5 Table 5.6, Figure 5.3 |
| 12 | What the evidence does not show | State limits candidly | The system is a prototype; detector accuracy is preliminary and some metrics are unmeasured | One participant, one camera; gaze 74.1% / head 19.9% only as preliminary (refer to appendix); s2 geometry too compressed; head classifier defect; no liveness; no deterrence study; score is heuristic not probability | Quiet light layout; four short limit blocks with a single accent; no dense text | Report Ch. 5 §5.8, Ch. 6 |
| 13 | The contribution is an inspectable, restrained feedback loop | Land the argument | Three things are new together: transparent aggregation, presentation-only avatar, reproducible harness | (1) Every point traceable to episode/duration/cap; (2) avatar cannot alter score; directive messages, no accusation; (3) camera-free tests + sealed evaluation; "why it matters" line | Three-column editorial layout; simple loop diagram behind | Report Ch. 7 |
| 14 | Questions | Close | Invite discussion with the author details visible | "Thank you" / "Questions"; author, supervisor, institution; small crest | Dark close, generated background variant; no clutter | — |
| A1 | Appendix — detector results | Examined only if asked | Numbers with coverage and caveats | Gaze 74.1% / 62.2% F1 (n=406, 80.2% coverage, CI 69.7–78.2); head 19.9% / 5.3%; s2 19.5% / 20.0% chance; phone P 1.000 R 0.556 F1 0.714 AP 0.556; placement 11/12, 8/12, 1/12; two confusion matrices | Tables + two-panel confusion figure | Report Ch. 5 §5.5–5.6 |
| A2 | Appendix — scoring parameters | Reference | Weights and caps are design decisions, stated openly | Event weights, group caps, half-lives, duration thresholds, EMA, categories, avatar thresholds | Table | `scoring.py`, `avatar.py` |
| A3 | Appendix — reproducibility & references | Reference | Results come from rerunnable scripts | Test/evaluation commands, sealed manifest hashes, selected references | Two short columns | Report Appendix A, References |

## 4. Design direction

**Palette (report identity)**

| Token | Value | Use |
|---|---|---|
| Ink | `#1A1D21` | Body text |
| Deep navy | `#17324D` | Dark slides, titles, KPI values, key blocks |
| Accent blue | `#2F6690` | One structural highlight per slide (bars, arrows, focal series) |
| Tint | `#E8F0F6` | Panels, callouts |
| Muted | `#5B6672` | Captions, footer, secondary labels |
| Hairline | `#D8DEE4` | Rules, table lines |
| Warm | `#C46A3A` | Reserved for one emphasis across the deck (e.g. phone/limit marker) |
| Paper | `#FFFFFF` | Light slides |

**Typography:** Georgia for titles, KPI values and pull-quotes; Calibri for body,
labels, tables, footers. Title 27–30 pt; body 16–18 pt; footer 9.5 pt; kicker
11 pt caps with tracking.

**Grid:** 13.333 × 7.5 in; margins 0.6 in sides, 0.5 in top, 0.45 in bottom;
12-column logic; title band to 1.5 in; footer at 6.95 in.

**Layout families:** dark cover/divider; statement; split (7/5 or 5/7);
native diagram; metric cards; screenshot with annotations; storyboard; quiet
limits; three-column contribution; dark close. No family repeated twice in a row.

**Generated imagery:** two images only — cover atmosphere and divider (plus a
close variant if it reads well). Abstract navy/blue, feedback-loop or camera-eye
motif, no text, no people, no fake UI. Everything evidential is real.

**Charts/diagrams:** all diagrams native shapes (editable). Charts redrawn from
stored CSV with matplotlib in the deck palette at 300 dpi. Confusion matrices in
appendix directly from stored predictions.

## 5. Asset plan

Existing (verified):
- `docs/report/assets/dashboard-cropped.png` — dashboard with camera suppressed
- `docs/report/assets/avatar-neutral.png`, `avatar-concerned.png`, `avatar-angry.png`
- `docs/report/assets/jmi-logo.png` — crest from the report cover
- `evaluation/results/scoring_traces.csv` — score-progression trace
- evaluation runtime results (60 s idle/active, per-stage latency, avatar render)
- confusion-matrix predictions in `evaluation/results/gaze_head_s1_test_port/` (appendix only)

To produce:
- Generated cover/divider/close artwork (art-directed prompts, navy/blue).
- Redrawn charts: score progression, runtime capture/analysis, appendix confusion matrices.
- Native PPTX diagrams: workflow, scoring pipeline, state machine, contribution loop.

## 6. Delivery

- `presentation/out/Intelligent-Proctoring-Avatar-Presentation.pptx` (editable, notes)
- `presentation/out/Intelligent-Proctoring-Avatar-Presentation.pdf` (exported from the PPTX)
- QA artifacts in `presentation/render/` (per-slide PNGs, contact sheet)
- Copies to `deliverables/presentation/` and the Desktop on request

---

## Final state (built 2026-12-16)

- 15 main slides + 4 appendix slides = 19 total. A second dark divider
  ("02 Evidence") was added before the proof slides, as approved.
- Appendix A1 was split into A1 (tables and reading notes) and A2 (full-size
  confusion matrices) after the first render showed the matrices were too small
  to read; parameters and reproducibility became A3 and A4.
- Image generation was unavailable on this machine (credential error), so the
  cover and divider artwork is programmatic (matplotlib) in the same art
  direction.
- QA: all 19 slides rendered via PowerPoint -> PDF -> PNG; contact sheet and
  full-size inspection; `check_layout.py` reports 0 findings; speaker notes on
  every slide.
- Outputs: `presentation/out/Intelligent-Proctoring-Avatar-Presentation.pptx`
  and `.pdf`.
