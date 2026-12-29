# Experimental Evaluation Harness

**Status:** harness implemented; no accuracy metrics have been run because the
labelled datasets do not exist yet and the current shell cannot execute Python.
No result file contains invented values.

This directory is separate from the application. The scripts import the existing
detectors and read their outputs; they do not change detector logic, thresholds,
scoring weights or avatar behaviour.

---

## 1. Current evidence

| Item | Status |
|---|---|
| Repository audit | Complete: `docs/evaluation/audit-and-plan.md` |
| Labelled gaze/head data | Missing |
| Face genuine/impostor pairs | Missing |
| Phone bounding-box annotations | Missing |
| Audio recordings + transcripts | Missing |
| Scoring rule conformance | **Run: 11/11 checks pass** |
| Avatar state/message checks | **Run: 13/13 checks pass** |
| System FPS/latency/CPU/RSS | **Run: idle + active session, 60 s each** |
| 3D avatar rendering | **Run: 29.9 fps, 34 draw calls** |
| Unit tests | 31/31 pass (existing suite) |
| Existing phone log | 13 positive detections, conf mean 0.8569; no negatives or boxes |
| Existing gaze log | Unlabelled; descriptive only |

No accuracy, precision, recall, F1, FAR, FRR, AUC, AP, mAP or WER value has
been produced. See `results/actual-results.md` for the measured values and
`results/STATUS.md` for what remains blocked.

---

## 2. Directory layout

```text
evaluation/
  README.md
  configs/
    eval.example.json
  annotations/
    README.md
  datasets/
    README.md
  scripts/
    eval_common.py
    simulate_scoring.py
    simulate_avatar.py
    eval_gaze_head.py
    eval_face.py
    eval_object.py
    eval_audio.py
    eval_system.py
  results/
    STATUS.md
    figures/          # created by scripts
```

Raw images, video frames, audio and face photos must not be committed. Keep them
in a consent-controlled location outside Git and pass absolute paths.

---

## 3. Commands

Run from the repository root with the project virtual environment.

### Scoring rule validation

```powershell
.\venv\Scripts\python.exe evaluation\scripts\simulate_scoring.py
```

Writes `evaluation/results/scoring_traces.csv`, `scoring_checks.json`, and
`figures/scoring_progression.png/.pdf`. This is **rule conformance**, not
cheating accuracy.

### Avatar state/message validation

```powershell
.\venv\Scripts\python.exe evaluation\scripts\simulate_avatar.py
```

Writes `avatar_checks.json`, `avatar_timeline.csv`, and
`figures/avatar_state_timeline.png/.pdf`. It does not measure rendering latency
or deterrence.

### Gaze and head pose

```powershell
.\venv\Scripts\python.exe evaluation\scripts\eval_gaze_head.py `
  --annotations evaluation\annotations\gaze_head.csv `
  --out evaluation\results\gaze_head
```

Use `--flip` if the saved frames are raw camera frames that the app mirrors.
Only the `test` split is reported by default.

### Face verification

```powershell
.\venv\Scripts\python.exe evaluation\scripts\eval_face.py `
  --pairs evaluation\annotations\face_pairs.csv `
  --out evaluation\results\face
```

The threshold is selected on the `validation` split. If no validation pairs
exist, the script uses 0.5 and marks the source as fixed.

### Phone detection

```powershell
.\venv\Scripts\python.exe evaluation\scripts\eval_object.py `
  --annotations evaluation\annotations\phone_boxes.csv `
  --images evaluation\datasets\phone\images `
  --out evaluation\results\object
```

Only `cell phone` is evaluated; other COCO classes are discarded by the app.

### Audio / ASR

```powershell
.\venv\Scripts\python.exe evaluation\scripts\eval_audio.py `
  --manifest evaluation\annotations\audio.csv `
  --out evaluation\results\audio
```

WER/CER only. VAD and silence/noise/speech classification are **not**
implemented by the application and are not approximated.

### Live system performance

With the app running:

```powershell
.\venv\Scripts\python.exe evaluation\scripts\eval_system.py `
  --seconds 60 --out evaluation\results\system
```

Optionally add `--pid <server-pid>` and install `psutil` for CPU/RSS. Without it,
those fields are reported as unavailable.

---

## 4. Annotation schemas

### `gaze_head.csv`

```csv
modality,frame_path,label,participant,session,split,phase
gaze,C:\data\p01_s1_centre_001.jpg,looking_at_screen,p01,s1,test,calibration
gaze,C:\data\p01_s1_left_001.jpg,looking_left,p01,s1,test,test
head,C:\data\p01_s1_straight_001.jpg,head_straight,p01,s1,test,calibration
head,C:\data\p01_s1_left_001.jpg,looking_left,p01,s1,test,test
```

- `phase=calibration`: at least 60 frames per session for gaze, 90 for head.
- `phase=test`: frames used for metrics.
- A session with incomplete calibration is skipped and reported.
- Participant/session-disjoint splits are required.

### `face_pairs.csv`

```csv
image_a,image_b,label,identity_a,identity_b,split,quality
C:\data\p01_a.jpg,C:\data\p01_b.jpg,1,p01,p01,validation,clear
C:\data\p01_a.jpg,C:\data\p02_a.jpg,0,p01,p02,test,clear
```

`label=1` is genuine, `label=0` is impostor. The script refuses to run if an
identity appears in more than one split.

### `phone_boxes.csv`

```csv
image,class,x1,y1,x2,y2,split
img_001.jpg,cell phone,120,80,260,300,test
img_002.jpg,background,,,,,test
```

Every negative image must have a `background` row so the image is included in
the evaluation. Only `cell phone` is scored.

### `audio.csv`

```csv
audio,transcript,split
p01_silence.wav,,validation
p01_speech.wav,the quick brown fox jumps over the lazy dog,test
```

Audio paths are relative to `evaluation/datasets/audio/` unless absolute.

---

## 5. Metrics and validity rules

| Component | Metrics | Notes |
|---|---|---|
| Gaze/head | accuracy, macro/weighted P/R/F1, confusion matrix, per-class support | ROC/AUC is not computed from hard labels |
| Face | FAR, FRR, accuracy, ROC/AUC, PR/AP, threshold sweep | threshold fit on validation only |
| Phone | precision, recall, F1, AP, mAP@0.5, IoU matching | single-class AP, not multi-class mAP |
| Audio | WER, CER | VAD/3-class not supported |
| Scoring | point/cap/decay/EMA conformance, category checks | not cheating accuracy |
| Avatar | state/message correctness, cooldown | latency needs browser |
| System | FPS, dropped frames, stage p50/p95, CPU, RSS | recorded hardware required |

Do not call a heuristic score a probability. Do not treat a phone detection as
cheating. Do not use test data to select a threshold. Do not invent a label for
an unannotated image.

---

## 6. Data collection prerequisites

1. Written consent and a retention/deletion plan for face/audio data.
2. Participant/session IDs separated from names in the evaluation manifest.
3. Cue protocol for gaze/head: 1 s settle, 5 s hold, discard 0.5 s at transitions.
4. Two annotators for 10% of frames; report disagreements and adjudication.
5. Identity-disjoint face split; image/session-disjoint phone split; speaker-disjoint audio split.
6. Store raw data outside Git; commit only manifests, scripts and aggregate metrics.

---

## 7. Reproduction record

Every run should write:

```text
results/<component>/<component>_metrics.json
results/<component>/<component>_predictions.csv
results/figures/<figure>.png/.pdf
```

The run record must include git commit, Python/package versions, thresholds,
hardware, config values and dataset manifest hash. The scripts print the output
paths; they never write a metric for a split that has no labelled data.

---

## 8. Current blockers

1. **Shell unavailable:** `pwsh.exe` spawn returns `Access is denied`, so the
   scripts cannot be executed from this session.
2. **No labelled data:** accuracy metrics cannot be computed until the datasets
   in `annotations/README.md` exist.
3. **No face image/clip:** the existing benchmarks cannot run without `--face`
   or `--clip`.
4. **No browser latency probe:** avatar latency needs a running app plus browser
   instrumentation; this is not yet automated.

The harness is ready; the next action is either to restore the shell and collect
data, or to run the scripts in a working Python environment with the labelled
manifests.
