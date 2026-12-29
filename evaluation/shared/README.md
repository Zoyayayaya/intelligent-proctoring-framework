# Shared Labelled Data

This folder holds split manifests for cross-tab work. Media stays in
`evaluation/datasets/`.

| File | Rows | Purpose |
|---|---:|---|
| `gaze_head_validation.csv` | 786 | threshold tuning |
| `gaze_head_test.csv` | 1001 | held-out reporting |
| `phone_presence_validation.csv` | 42 (21 pos) | threshold tuning, stratified by placement |
| `phone_presence_test.csv` | 70 (36 pos) | held-out reporting, stratified by placement |
| `gaze_head_s2_validation.csv` | 1200 | port check / tuning |
| `gaze_head_s2_test.csv` | 1616 | sealed s2 reporting |

Speech (WER/CER) was deferred for this iteration; no audio manifest exists.

Rules:

1. Tune only on `*_validation.csv`.
2. Do not edit, relabel or re-split `*_test.csv`.
3. Frames are already mirrored; evaluate without `--flip`.
4. Calibration rows appear in both splits and are never scored.
5. Report changes in `OPTIMISATION_DONE.md`.

Regenerate the splits with:

```powershell
python evaluation/make_splits.py
```
