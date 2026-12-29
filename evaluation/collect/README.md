# Labelled Data Collection

Three small collectors produce the manifests required by the evaluation scripts.
They are for **preliminary, single-participant** results, not a validation study.

## Before you start

1. Obtain consent from the participant and explain that the frames and audio stay
   on this machine.
2. Stop the proctoring application so it releases the camera and microphone.
3. Close any other application that uses the camera.

Media is written under `evaluation/datasets/` and must not be committed. Only the
CSV manifests in `evaluation/annotations/` are committed, and they contain
absolute local paths, so review them before sharing.

## 1. Gaze and head

```powershell
& $venv\Scripts\python.exe evaluation\collect\collect_gaze_head.py --participant p01 --session s1
```

Follow the fullscreen cues: one 8 s calibration block, then five gaze directions
and five head directions, five seconds each. Total about three minutes.

Output:

```text
evaluation/datasets/gaze_head/p01_s1/*.jpg
evaluation/annotations/gaze_head.csv
```

Evaluate:

```powershell
& $venv\Scripts\python.exe evaluation\scripts\eval_gaze_head.py --annotations evaluation\annotations\gaze_head.csv
```

## 2. Phone presence

```powershell
& $venv\Scripts\python.exe evaluation\collect\collect_phone.py --participant p01 --session s1
```

Three positive rounds (chest, ear, desk) and two negative rounds, about two
minutes. Output:

```text
evaluation/datasets/phone/images/p01_s1/*.jpg
evaluation/annotations/phone_presence.csv
```

Evaluate:

```powershell
& $venv\Scripts\python.exe evaluation\scripts\eval_phone_presence.py --manifest evaluation\annotations\phone_presence.csv
```

This is image-level presence, **not mAP**: no bounding boxes are drawn.

## 3. Speech

```powershell
& $venv\Scripts\python.exe evaluation\collect\collect_audio.py --participant p01 --session s1
```

Twelve sentences are shown one at a time and recorded for six seconds each.
Output:

```text
evaluation/datasets/audio/p01_s1/*.wav
evaluation/annotations/audio.csv
```

Evaluate (requires network access for Google Web Speech):

```powershell
& $venv\Scripts\python.exe evaluation\scripts\eval_audio.py --manifest evaluation\annotations\audio.csv
```

## What the results mean

With one participant these are **preliminary** numbers:

- gaze and head accuracy describe this face, this camera and this lighting;
- phone precision/recall describe this phone, these placements and this room;
- WER describes this speaker and this microphone.

They are reported as preliminary and do not replace the participant-disjoint
protocol in Appendix C.
