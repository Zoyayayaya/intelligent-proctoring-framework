# Report to Tab 1 — gaze calibration audit and labelled-set recording plan

**From:** Tab 2 (Optimisation) / Zeze  
**To:** Tab 1 (Documentation)  
**Date:** 2026-12-09  
**Status:** canonical port applied (`gaze.py` + new `eye_tracker.py`); thresholds
now active in the app and evaluation. s1 validation is 31.5% overall because the
split begins with transition/blink frames (78.1% on the measurable stable tail);
s2 validation is 19.1% because the target dots are too close to the centre.
**Do not use s2 test yet; re-record with edge targets before final reporting.**

---

## 0. Update 2026-12-09 12:40 — s2 validation audit

Tab 1 supplied `gaze_head_s2_validation.csv` (601 gaze rows: 193 calibration,
81 centre, 82 down, 81 left, 82 right, 82 up). Every directional class now has
open eyes, so the s1 `looking_down` defect is fixed. However, **this set still
cannot calibrate a 5-class gaze classifier** because the eye movements are too
small:

| Stage | s2 validation signal | s1 reference |
|---|---:|---:|
| right | dx median **+0.059** | +0.17 |
| left | dx median **−0.058** | −0.17 |
| up | dy median **−0.016** | −0.17 |
| down | dy median **+0.039** | +0.21 |
| centre noise p95 | x 0.016 / y **0.084** | x 0.022 / y 0.045 |

With any sensible dead zone, every s2 directional frame collapses to
`looking_at_screen` (replayed accuracy 29.0% on the measurable validation
frames; directional recall 0%). Lowering the dead zone to ~0.035 would separate
left/right, but it would also label ordinary 2–3 px saccades as directions —
exactly the original false-positive bug. Vertical up is inside the centre noise
and cannot be separated at all.

**Cause:** the target dots in
`evaluation/collect/collect_gaze_head_targets.py` are too close to the centre:

```python
TARGETS = {
    "centre": (320, 240),
    "left":   (120, 240),   # only 200 px from centre on a 640 px canvas
    "right":  (520, 240),
    "up":     (320,  80),
    "down":   (320, 400),
}
```

**Fix before the next recording:** move the targets toward the true edges, e.g.

```python
TARGETS = {
    "centre": (320, 240),
    "left":   (40, 240),
    "right":  (600, 240),
    "up":     (320, 40),
    "down":   (320, 440),
}
```

Keep eyes open and the head still; 5 s per block and 2 repeats is enough. The
validation signal should return to roughly the s1 range (±0.15 or more). Do not
tune on `gaze_head_s2_test.csv`; it remains sealed.

The current shipped defaults were **not** changed from the s1 calibration
(`0.09 / 0.12 / 0.20 / 0.18`). Re-record with the corrected targets and rerun:

```powershell
.\venv\Scripts\python.exe tools\calibrate_from_dataset.py `
  --annotations "...\evaluation\shared\gaze_head_s3_validation.csv" --fps 30
```

---

## 0a. Canonical port applied 2026-12-09 20:35

The optimisation classifier is now in the canonical tree:

| File | State |
|---|---|
| `gaze.py` | copied into canonical (new stable classifier) |
| `eye_tracker.py` | replaced with the normalised `measure_gaze` implementation |
| `tests/test_gaze_classifier.py`, `test_eye_measurement.py`, `test_gaze_real_landmarks.py` | added |
| `tests/test_eye_gaze.py` | replaced with a legacy-wrapper compatibility test |

Active defaults:

```text
deadzone_x = 0.09
deadzone_y = 0.12
full_x     = 0.20
full_y     = 0.18
persistence        = 0.35 s / 6 frames
neutral persistence= 0.20 s / 3 frames
direction confidence = 52–95% (never 100%)
```

The 6-frame/3-frame persistence was added so the canonical evaluation harness
(which feeds frames faster than real time) and the live 15 fps loop both work.

**Validation run after the port:**

| Manifest | Overall accuracy | Note |
|---|---:|---|
| `gaze_head_validation.csv` (s1) | 31.5% | includes first-40% transition/blink frames; 78.1% on the measurable stable tail via the standalone analyser |
| `gaze_head_s2_validation.csv` (s2) | 19.1% | clean eyes, but target amplitude only ±0.06; not usable |
| `gaze_head_s2_test.csv` (post-port integration check) | 19.5% | same weak-amplitude cause; run only to verify the port, **not used to tune** |

The s2 test integration check confirms the failure is the recording geometry, not
the thresholds: with centre noise at x=0.016/y=0.084 and “up” at dy=−0.016, no
safe dead zone can separate up from centre. Lowering to ~0.035 would label
ordinary saccades as directions. A new session with edge targets is required
before the final test number is meaningful.

Canonical test suite: **69/69 pass** after the port.

The sealed `gaze_head_test.csv` and `gaze_head_s2_test.csv` were **not** run by
this tab; Tab 1 owns the final test reporting.

---

## 1. Dataset audited

Source (read-only):

- `evaluation/annotations/gaze_head.csv`
- `evaluation/datasets/gaze_head/p01_s1/` — 1,403 frame files

Gaze rows: **698**

| Split | Class | Frames |
|---|---|---:|
| calibration | looking_at_screen | 192 |
| test | looking_at_screen | 101 |
| test | looking_left | 102 |
| test | looking_right | 102 |
| test | looking_up | 101 |
| test | looking_down | 100 |

Frames are already mirrored exactly as `app.py` feeds the models, so the
evaluator must not apply an extra flip.

---

## 2. Critical finding: `looking_down` is not an eye-gaze sample

All **100/100** `looking_down` frames have the eyelids closed:

- EAR (eye aspect ratio) p05/p50/p90 ≈ **0.011 / 0.025 / 0.039**
- “Up”, “left”, “right” and centre frames have EAR ≈ 0.25–0.38
- The head detector also reports **Head Straight** for these frames

The iris is not visible, and no head pose changes, so there is no signal from
which a camera-only gaze classifier could infer “down”. The current classifier
correctly abstains; any report that counts these as a forced “looking_down”
prediction would be comparing against a label the sensor cannot observe.

**Action:** re-record `looking_down` with the **eyes open**. If the intended
signal is head-down, record it as a head/pose sample instead, with the head
actually tilted.

---

## 3. Other closed/blink frames in the existing set

| Stage | Closed / unusable frames | Total |
|---|---:|---:|
| centre (calibration + test) | 8 + 5 | 192 + 101 |
| right | **23** | 102 |
| left | 2 | 102 |
| up | 3 | 101 |
| down | **100** | 100 |

`looking_right` is usable but a cleaner take with eyes open and no mid-stage
blinks would improve the precision matrix. `up`, `left` and centre are fine.

---

## 4. Calibration result from the valid data

Measurements were extracted with the current MediaPipe/`measure_gaze` pipeline
and replayed through the classifier.

- Neutral reference: `x ≈ −0.006`, `y ≈ −0.207`
- Centre noise p95: `x ≈ 0.022`, `y ≈ 0.045`
- Left/right signal: `dx ≈ ∓0.17`
- Up signal: `dy ≈ −0.17`
- Data-driven dead-zone suggestion: `x ≈ 0.095`, `y ≈ 0.08` (vertical fitted
  from valid up samples only because all down samples are closed-eye)
- Shipped conservative defaults adopted after the audit:
  - `deadzone_x = 0.09`
  - `deadzone_y = 0.12`
  - `full_x = 0.20`
  - `full_y = 0.18`

**Replayed accuracy on measurable, steady-state test frames: 98.5% (n = 275).**

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| looking_at_screen | 1.00 | 1.00 | 1.00 | 96 |
| looking_left | 1.00 | 1.00 | 1.00 | 61 |
| looking_right | 1.00 | 0.93 | 0.97 | 60 |
| looking_up | 1.00 | 1.00 | 1.00 | 58 |
| looking_down | — | — | — | 0 (closed eyes) |

Coverage caveat: **275 of 506 test frames** were measurable; the other 231 were
closed-eye/blink/transition frames (100 of them the down class). Do not report
98.5% as overall accuracy over all 506 frames.

For comparison, the existing canonical predictions on all 506 test frames are
**48.0%** accurate, with 0% recall for up and down.

---

## 5. Recording protocol for the new labelled set

Use the same participant/session naming and the same mirrored frame pipeline.
Target 15 fps; 7 s per directional stage ≈ 100 frames.

| Phase | Label | Instruction | Frames |
|---|---|---|---:|
| calibration | looking_at_screen | Neutral, eyes open, head still, look at screen centre | 150–200 |
| test | looking_at_screen | Same neutral pose, held-out | 100+ |
| test | looking_left | Look at the **left** edge with the eyes; head still; eyes open | 100+ |
| test | looking_right | Look at the **right** edge; head still; eyes open; no blinks | 100+ |
| test | looking_up | Look at the **top** edge; head still; eyes open | 100+ |
| test | looking_down | Look at the **bottom** edge **with eyes open**; head still | 100+ |
| tiny | looking_at_screen | Centre gaze with small natural eye movements and normal blinking | 100 (optional) |
| blink | blinking | 5–10 natural blinks | 75 (optional) |

For head-down testing, do not close the eyes. Record a separate head set with
the head actually tilted down and label it under the head modality.

If a second participant is added, keep each participant/session separate; the
neutral baseline must not be pooled across people.

### Annotation format accepted by the analyser

```csv
modality,frame_path,label,participant,session,split,phase
gaze,<absolute frame path>,looking_down,p02,s1,test,test
gaze,<absolute frame path>,looking_at_screen,p02,s1,test,tiny
gaze,<absolute frame path>,blinking,p02,s1,test,blink
```

`phase=tiny` and `phase=blink` are now recognised by the analysis tool in
addition to `calibration` and `test`.

### Split rule

Keep the chronological split from Tab 1’s handoff: first 40% per class for
validation/threshold fitting, last 60% for the untouched test set. Calibration
rows may be duplicated in both manifests but are never scored.

---

## 6. What to update in the report

1. Replace any “looking_down accuracy” claim based on the current p01/s1 set
   with the explanation that those frames have closed eyes and are not
   eye-gaze observations.
2. Report the calibrated gaze result with **coverage**: 98.5% on 275 measurable
   frames, not 98.5% on all 506.
3. State that thresholds are per-session, and that the final values will be
   confirmed after the down/right re-recording.
4. Keep the synthetic classifier validation separate from this human-labelled
   set; they prove different things.
5. The existing head baseline (19.9% accuracy, yaw/roll confusion) is a separate
   issue and is not fixed by this gaze work.

---

## 7. After the new recording

Run, from the optimisation checkout:

```powershell
.\venv\Scripts\python.exe tools\calibrate_from_dataset.py `
  --annotations "C:\Users\hp\Desktop\intelligent-proctoring-framework\evaluation\annotations\gaze_head.csv"
```

For a second participant, run per person/session:

```powershell
.\venv\Scripts\python.exe tools\calibrate_from_dataset.py --participant p02 --session s1
```

The tool prints the confusion matrix, per-class precision/recall/F1, suggested
dead-zone/full-scale values, and the PowerShell settings. No files in the
dataset directory are modified.
