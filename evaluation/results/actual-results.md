# Actual Evaluation Results

**Run date:** 2026-12-08
**Repository:** `C:\Users\hp\Desktop\intelligent-proctoring-framework`
**Hardware:** AMD Ryzen 7 7735U, 8 cores / 16 logical processors, 15.3 GB RAM, Windows 11 Pro 10.0.26100
**Python:** 3.10.11
**Libraries:** OpenCV 4.11.0, MediaPipe 0.10.9, NumPy 1.26.4, Matplotlib 3.10.9, psutil 7.2.2
**Camera:** 640×480, analysis target 15 fps

These are measured values from this machine. They are not universal performance
claims, and they are not accuracy results for the detectors.

**Preliminary labelled results** from one participant are recorded separately in
`PRELIMINARY_RESULTS.md`. They are not validation results and do not replace the
participant-disjoint protocol in Appendix C.

---

## 1. Scoring rule validation

**Status: run — 11/11 checks passed.** Source: `results/scoring_checks.json`,
`results/scoring_traces.csv`.

| Check | Expected | Observed | Result |
|---|---:|---:|---|
| Neutral session stays at zero | 0 | 0 | pass |
| Brief gaze has no duration factor | 0 | 0.0 | pass |
| Sustained gaze reaches weight | 15 | 15.0 | pass |
| Attention group cap | 25 | 25.0 | pass |
| Phone reaches weight | 45 | 45.0 | pass |
| Mixed attention + phone | raw > 50 | attention 18.8, objects 33.2, raw 52 | pass |
| Three tab switches | context ≤ 30, count 3 | 30.0, 3 | pass |
| Score decays after gaze ends | later lower | 14 → 9 | pass |
| Identity gate withholds score | pending=1, identity_ok=0 | 1, 0 | pass |
| Identity-failure pulse exists | ≥1 pulse | 10 decaying pulse samples | pass |
| Categories in defined bands | valid bands | Normal/Low/Moderate | pass |

Interpretation: the implementation follows its documented event rules. This is
**not** a measurement of cheating accuracy, and it does not prove the weights are
psychometrically correct.

Figure: `results/figures/scoring_progression.png` and `.pdf`.

---

## 2. Avatar state/message validation

**Status: run — 13/13 checks passed.** Source: `results/avatar_checks.json`,
`results/avatar_timeline.csv`.

| Check | Observed | Result |
|---|---|---|
| Score 19 → neutral | neutral | pass |
| Score 20 → alert | alert | pass |
| Score 49 → alert | alert | pass |
| Score 50 → warning | warning | pass |
| Score 79 → warning | warning | pass |
| Score 80 → critical | critical | pass |
| Score 100 → critical | critical | pass |
| Phone priority | “Please put your phone away.” | pass |
| Multiple attention indicators | combined posture message | pass |
| Duplicate message cooldown | revision unchanged | pass |
| Warning downgrade persistence | warning, warning, warning, alert, alert | pass |
| Camera off | muted monitoring, no accusation | pass |
| Identity pending | muted identity-check message | pass |

Figure: `results/figures/avatar_state_timeline.png` and `.pdf`.

This validates deterministic state/message logic. It does **not** measure
rendering latency, user comprehension or behavioural deterrence.

---

## 3. System performance

Two 60 s runs were collected with `/perf_metrics`. The first was idle monitoring
(no selected user); the second was an active student session with object
detection enabled.

| Metric | Idle monitoring | Active session |
|---|---:|---:|
| Samples | 20 | 20 |
| Capture FPS mean | 30.02 | 29.46 |
| Analysis FPS mean | 12.92 | 12.68 |
| CPU mean (% of one core) | 34.22 | 42.81 |
| RSS mean | 460.20 MB | 571.54 MB |
| Dropped frames (delta over run) | 997 | 998 |
| Object inference runs | 0 | 57 |
| Verification runs | 0 | 0 |

Per-component EMAs in the active run:

| Stage | Mean EMA (ms) |
|---|---:|
| Shared FaceMesh | 10.00 |
| Eye analysis | 0.904 |
| Head analysis | 0.468 |
| YOLO object inference | 125.63 |
| Face verification | 518.56 |

Notes:

1. `verification_runs` was zero during the sampled window because verification
   had already run before the first sample; the verify EMA still records 518.56 ms.
2. The analysis loop is capped at 15 fps but measured **12.7–12.9 fps** because
   MediaPipe and the gated heavy models consume the tick budget.
3. Dropped frames are the difference between capture and analysed frames; the
   capture thread deliberately keeps only the newest frame.
4. CPU is `psutil` process CPU as a percentage of one core, not machine-wide CPU.

Figure: `results/figures/system_performance.png` and `.pdf` (active session).

---

## 4. 3D avatar rendering

Measured in the in-app browser with the actual dashboard:

| Metric | Value |
|---|---:|
| Avatar renderer FPS | 29.9 |
| Target FPS | 30 |
| Draw calls | 34 |
| Triangles | 40,304 |
| Materials | 15 |
| Geometries | 26 |
| Canvas size | 184 × 133 |
| Page rAF FPS with avatar | 59.96 |
| Page rAF FPS after avatar disposal | 60.14 |

The avatar renderer holds its 30 fps target. Disposing it changed the page rAF
sample by only 0.18 fps in this short test. This is a rendering measurement, not
a user-engagement or deterrence result.

Source: `results/avatar_render.json`.

### Avatar response latency

A single live event-to-DOM measurement was taken with three `/tab_switch`
requests, a MutationObserver on `#avatar-card`, and the normal 1 s risk update
plus 1.5 s browser polling:

| Measurement | Value |
|---|---:|
| Start state | alert |
| First state change | warning |
| Event start → state change | **2206.5 ms** |
| Final state | warning |

This is one sample, not a latency distribution. It includes server polling and
the browser poll interval, so it is an end-to-end feedback latency measurement,
not the Three.js frame time.

Source: `results/avatar_latency.json`.

---

## 5. Existing descriptive logs — not accuracy

### Phone detection log

`object_detections.csv` contains **13 positive phone detections** only:

| Statistic | Confidence |
|---|---:|
| Mean | 0.8569 |
| Median | 0.9097 |
| Minimum | 0.5684 |
| Maximum | 0.9734 |

There are no true negatives, no bounding boxes and no annotations, so precision,
recall, F1 and mAP **cannot** be calculated from this file.

### Gaze log

`eye_tracking.log` contains unlabelled gaze changes, many at 100% heuristic
confidence. There is no independent frame-level label, so accuracy, precision,
recall, F1 or ROC-AUC **cannot** be calculated from it.

---

## 6. Metrics that remain unavailable

| Metric | Status | Missing input |
|---|---|---|
| Gaze accuracy / F1 / confusion | preliminary, n = 1 | participant-disjoint gaze frames |
| Head accuracy / F1 / confusion | preliminary, n = 1 | participant-disjoint head frames |
| Head angular MAE | not run | reference angles |
| Face FAR / FRR / EER / ROC-AUC | not run | genuine/impostor pairs |
| Phone precision / recall / F1 | preliminary, n = 1 | participant-disjoint images |
| Phone mAP@0.5 | not run | bounding boxes + negatives |
| Audio WER / CER | not run | audio + transcripts |
| VAD / 3-class audio | not applicable | no classifier / no segment labels |
| Event false alarms vs cheating | not run | independent cheating ground truth |
| Avatar latency distribution (p50/p95) | not run | repeated event-to-DOM samples; only one sample taken |
| Avatar deterrence | not run | controlled user study |

---

## 7. Reproducibility

```powershell
$py = "C:\Users\hp\Desktop\Intelligent-Proctoring-Detection-Framework\venv\Scripts\python.exe"
& $py evaluation\scripts\simulate_scoring.py
& $py evaluation\scripts\simulate_avatar.py
& $py -m unittest discover -s tests -p "test_*.py"

# with the app running
& $py evaluation\scripts\eval_system.py --seconds 60 --interval 1.0 --pid <server-pid> --out evaluation\results\system_active_session
```

Scoring and avatar checks are deterministic. System measurements depend on
hardware, camera, background load and whether a student session is active.
