# Evaluation Results — Status

**Last update:** 2026-12-08

## Completed

| Result | Values | Source |
|---|---|---|
| Scoring rule conformance | **11/11 checks pass** | `scoring_checks.json`, `scoring_traces.csv` |
| Avatar state/message checks | **13/13 checks pass** | `avatar_checks.json`, `avatar_timeline.csv` |
| System performance, idle monitoring | 30.02 capture fps, 12.92 analysis fps, 34.22% CPU, 460.20 MB RSS | `system/perf_summary.json` |
| System performance, active session | 29.46 capture fps, 12.68 analysis fps, 42.81% CPU, 571.54 MB RSS, 57 object runs | `system_active_session/perf_summary.json` |
| 3D avatar rendering | 29.9 fps, 34 draw calls, 40,304 triangles | `avatar_render.json` |
| Avatar response latency | 2206.5 ms single live sample | `avatar_latency.json` |
| Unit tests | 31/31 pass | `tests/` |
| Syntax check | pass | `py_compile` |

Figures:

- `figures/scoring_progression.png/.pdf`
- `figures/avatar_state_timeline.png/.pdf`
- `figures/system_performance.png/.pdf` (active session)

## Not run — missing labelled data

| Metric | Status | Blocker |
|---|---|---|
| Gaze accuracy/F1/confusion | NOT RUN | no labelled frames |
| Head accuracy/F1/confusion | NOT RUN | no labelled frames |
| Head angular MAE | NOT RUN | no reference angles |
| Face FAR/FRR/EER/ROC/AUC | NOT RUN | no genuine/impostor pairs |
| Phone precision/recall/F1/mAP | NOT RUN | no bbox annotations or negatives |
| Audio WER/CER | NOT RUN | no audio + transcripts |
| VAD / 3-class audio | NOT APPLICABLE | no classifier / no segment labels |
| Avatar deterrence | NOT RUN | no user study |

## Descriptive only — not accuracy

- `object_detections.csv`: 13 positive phone detections; confidence mean 0.8569,
  median 0.9097, min 0.5684, max 0.9734; no negatives or boxes.
- `eye_tracking.log`: unlabelled gaze changes; descriptive only.

## Next commands

```powershell
& $py evaluation\scripts\eval_gaze_head.py --annotations <gaze_head.csv>
& $py evaluation\scripts\eval_face.py --pairs <face_pairs.csv>
& $py evaluation\scripts\eval_object.py --annotations <phone_boxes.csv> --images <images>
& $py evaluation\scripts\eval_audio.py --manifest <audio.csv>
```

Do not run these until the labelled manifests exist.

## Preliminary labelled results (2026-12-09)

One participant (p01), one camera, one room. These are preliminary and do not
generalise.

| Result | Value | Source |
|---|---|---|
| Gaze, s1, 4 classes (down excluded) | 59.9% accuracy, 54.2% macro F1, n=406 | `gaze_head_s1_nodown/` |
| Head, s1, 5 classes | 19.9% accuracy, 5.3% macro F1, n=513 | `gaze_head_s1_nodown/` |
| Gaze, s2 cross-session | 20.0% accuracy, n=615 | `gaze_head_s2_canonical/` |
| Head, s2 cross-session | 20.0% accuracy, n=615 | `gaze_head_s2_canonical/` |
| Phone, sealed test | P 1.000, R 0.556, F1 0.714, image AP 0.556, n=70 | `phone_presence_test/` |

The s1 `looking_down` class is invalid: all 100 frames have closed eyelids.

Full detail: `PRELIMINARY_RESULTS.md`.
