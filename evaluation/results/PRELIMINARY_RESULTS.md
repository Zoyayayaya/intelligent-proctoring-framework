# Preliminary Single-Participant Results

**Date:** 2026-12-09
**Participant:** p01 (one person, one camera, one room, one phone)
**Sessions:** s1 (verbal cues), s2 (target-dot cues, eyes open)
**Classifier:** shipped canonical code; no threshold changes

These are preliminary measurements. They are not a validation study and must
not be generalised beyond this participant and setup.

## Gaze, s1 — 4 classes

The `looking_down` class is excluded: 100/100 frames have closed eyelids, so
they are not eye-gaze observations. Remaining test set: n = 406.

| Metric | Value |
|---|---:|
| Accuracy | 59.9% (95% CI 55.0-64.5) |
| Macro F1 | 54.2% |
| Coverage of original 506 frames | 80.2% |

| Class | Precision | Recall | F1 | n |
|---|---:|---:|---:|---:|
| looking_at_screen | 0.395 | 1.000 | 0.566 | 101 |
| looking_left | 0.944 | 0.657 | 0.775 | 102 |
| looking_right | 0.949 | 0.735 | 0.829 | 102 |
| looking_up | 0.000 | 0.000 | 0.000 | 101 |
| looking_down | excluded (eyes closed) | - | - | 100 |

The classifier never emitted `looking_up` or `looking_down` on this set. It
detects horizontal gaze reasonably and collapses vertical gaze into the centre
class.

## Head, s1 — 5 classes

| Metric | Value |
|---|---:|
| Accuracy | 19.9% (95% CI 16.7-23.6) |
| Macro F1 | 5.3% |
| n | 513 |

Only `head_straight` is recovered (102/102). Every intended turn or tilt has
0% recall: yaw is emitted as `head_tilted_*` or `slight_*`, and pitch is missed.
This confirms the sign/axis defect described in Section 5.5.

## Cross-session check, s2

Recorded after s1 with a target dot and eyes open in every class. The same
classifier predicts `looking_at_screen` for all 615 gaze frames and
`head_straight` for all 615 head frames.

| Modality | n | Accuracy | Macro F1 |
|---|---:|---:|---:|
| Gaze | 615 | 20.0% | 6.7% |
| Head | 615 | 20.0% | 5.8% |

This is chance. The canonical thresholds do not transfer to a new session,
which is why per-session calibration and the pending geometry change matter.

## Phone — sealed test

Stratified by placement. Test: 70 images, 36 positive, 34 negative.

| Metric | Value |
|---|---:|
| Precision | 1.000 (95% CI 0.84-1.00) |
| Recall | 0.556 (95% CI 0.40-0.71) |
| F1 | 0.714 |
| Accuracy | 0.771 |
| Image-level AP | 0.556 |

| Placement | Detected |
|---|---:|
| Chest (held up) | 11/12 |
| Ear | 8/12 |
| Desk (flat) | 1/12 |

Validation (42 images, 21 positive) is consistent: precision 1.000, recall
0.524, F1 0.688.

Image-level only: no bounding boxes were drawn, so **mAP@0.5 is not measured**
and must not be inferred.

## Not measured

- Face FAR/FRR/EER/ROC-AUC (no identity pairs)
- Audio WER/CER (speech deferred)
- Event false alarms versus cheating (no independent ground truth)
- Deterrence (no user study)
- mAP@0.5 for phones (no boxes)

## Interpretation

The integration and the scoring/avatar rules are validated. The detectors are
the weak part: vertical gaze and head orientation are not usable in the shipped
code, and phone recall depends heavily on placement. The s2 result shows that
even horizontal gaze does not survive a new session without recalibration.

## Reproduce

```powershell
& $venv\Scripts\python.exe evaluation\scripts\eval_gaze_head.py `
  --annotations evaluation\shared\gaze_head_s1_nodown_test.csv `
  --out evaluation\results\gaze_head_s1_nodown

& $venv\Scripts\python.exe evaluation\scripts\eval_gaze_head.py `
  --annotations evaluation\shared\gaze_head_s2_test.csv `
  --out evaluation\results\gaze_head_s2_canonical

& $venv\Scripts\python.exe evaluation\scripts\eval_phone_presence.py `
  --manifest evaluation\shared\phone_presence_test.csv `
  --out evaluation\results\phone_presence_test
```
