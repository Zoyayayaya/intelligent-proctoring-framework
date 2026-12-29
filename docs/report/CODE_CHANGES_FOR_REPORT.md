# Code changes since the last report build — required report updates

**From:** Tab 3 (Master Coordinator) · **For:** Tab 1 (Documentation Agent)
**Time:** 2026-12-09 03:20 · **Applies to:** report built before 03:15

Two runtime defects were found during integration verification and fixed in the
canonical tree. The report currently describes the old behaviour in four places;
the replacement text is given below so it can be applied without re-deriving it.
Everything else in Chapters 3–7 still matches the code.

## 1. Gaze neutral zone and confidence (`eye_tracker.py`)

### What was wrong

The synthetic neutral hold (`verification/eval_gaze_synthetic.py`, 25 runs × 300
frames, 1 px iris jitter, 30×12 px eye) produced **1,104 false direction labels
in 7,500 frames (14.7 %, ≈115 labels/min)**, almost all *up* (634) and *down*
(413). The floors were below landmark noise: T_x = 0.08 is 0.96 px and
T_y = 0.10 is 0.57 px of iris movement at the measured gain (0.083 and 0.176
normalised units per pixel). Confidence also reached 100 % one pixel past the
threshold.

### What changed

```
threshold_x = max(0.30, std_x * 2.5)
threshold_y = max(0.45, std_y * 2.5)
```

* 0.30 units ≈ 3.6 px horizontal, 0.45 units ≈ 2.6 px vertical.
* Label must persist for **4** consecutive frames (was 3).
* Off-screen confidence is **50 % at the edge of the neutral zone and 100 % at
  three times the threshold**; on-screen confidence runs 100 % at centre down to
  50 % at the edge. Still a heuristic, not a probability.

### Replacement evidence (verified, 2026-12-09)

| Check | Before | After |
|---|---:|---:|
| Neutral false direction labels (7,500 frames) | 1,104 | **0** |
| False labels per minute at 13 fps | 114.8 | **0.0** |
| Detect 4 px look-away | 0.31 s | 0.58–0.88 s |
| Detect 8 px look-away | 0.08 s | **0.46 s** |
| Detect 12 px look-away | 0.08 s | 0.38 s |
| Confidence at 1.2× threshold | 100 % | 55 % |
| Confidence at 4× threshold | 100 % | 100 % |

Source: `verification/results/gaze_synthetic/{gaze_synthetic.json,
neutral_runs.csv, directional_trials.csv}`. This is **synthetic classifier
validation on controlled landmarks, not camera accuracy on human subjects** — it
must be labelled as such in Chapter 8 and listed under limitations.

### Text to replace

**Equation 5.3 block** — currently `T_x = max(0.08, 1.6 σ_x)` /
`T_y = max(0.10, 1.1 σ_y)`. Replace with the two lines above and add: "The floor
is deliberately larger than one iris-landmark pixel: the geometry maps 1 px to
0.083 σ-units horizontally and 0.176 vertically, so the floors correspond to
about 3.6 px and 2.6 px of iris travel. A synthetic neutral hold of 7,500 frames
at that jitter crossed the old floors in 14.7 % of frames and the current floors
in none."

**Confidence paragraph** — replace "Off-screen confidence is the ratio of
deviation to threshold, clipped to 100 percent; on-screen confidence is 100 minus
the largest normalised deviation, clipped to the range 0–100." with "Off-screen
confidence begins at 50 % when the deviation just exceeds the threshold and
rises linearly to 100 % at three times the threshold; on-screen confidence falls
from 100 % at the centre to 50 % at the edge. Both are threshold-relative
heuristics, not probabilities."

**Stability sentence** — "three consecutive frames" → "four consecutive frames
(about 0.3 s at 13 analysed fps)".

## 2. Face-verification criteria (`faceverifier.py`)

### What was wrong

`live_samples_required = 10` and `consecutive_matches_required = 5` need **15
successful checks**. The dashboard runs a check every 1.5 s inside a 20 s window,
so at most ~13 were possible: normal verification could never complete and
identity was decided only by the timeout fallback at 70 %, which sat either side
of the observed 69.8–70.7 % matches (one pass, one fail on consecutive sessions).

### What changed

`live_samples_required = 3`, `consecutive_matches_required = 2`. Verified on the
enrolled identity photo: match returned on the **4th check, 2.7 s** (100 %
similarity, same image; live camera matches measured 65–75 %). The 0.5 mean
similarity threshold, 30 s buffer window and 20 s app timeout are unchanged.

### Text to replace

Chapter 5 currently says "the last ten similarities in a thirty-second window and
requires the mean of the last ten to be at least 0.5, with five consecutive
successful checks". Replace with "the last three similarities in a thirty-second
window; their mean must reach 0.5 and two consecutive checks must succeed, which
completes after five checks (about 7.5 s at the dashboard cadence)."

## 3. Test count

Unit suite is now **44 tests** (was 31: 13 gaze regression tests were added for
neutral jitter, directional detection, confidence range, calibration floors and
two-eye agreement). Replace "31/31" with "44/44" where it appears (abstract,
executive summary, Chapter 8, Chapter 10).

## 4. Optional: new Chapter 8 subsection

The gaze table above is the only detector-level quantitative result available
without a labelled human corpus. It is legitimate if titled "Synthetic
classifier validation (gaze geometry)" and accompanied by the statement that it
measures the classifier on controlled landmarks, includes no face-detection
error, and is not a substitute for labelled human evaluation.

## 5. Layout defects observed in the 03:00 build (please fix before freeze)

| Page | Issue |
|---|---|
| 12 | List of Tables spills four entries onto an almost empty page |
| 41–42 (03:00 build) | `APPENDIX D` heading orphaned at the top of a page, with one stray code bullet above it and ~90 % blank; the appendix body starts on the next page |
| 53 (03:00 build) | same orphan pattern at the end of Appendix C |

Fix by keeping `page-break-before` for chapter/appendix headings but preventing a
break between the heading and its first block, and by tightening the List of
Figures/Tables so they do not spill.

Current build is **46 pages** (was 60). The agreed target is ~35–40 pages, so
roughly 6 more pages of trimming are still needed; the appendices are the
cheapest place to cut.

## 6. What Tab 3 has already verified, so it need not be repeated

- App launches, all pages and seven metric endpoints return 200; 33/33
  integration checks pass (`verification/integration/integration_audit.md`).
- Session lifecycle: select → camera start → status → tab switch → report PDF →
  end session → audio released.
- 44/44 unit tests.
- No tracebacks or `ERROR` lines in the server log during the audit.
