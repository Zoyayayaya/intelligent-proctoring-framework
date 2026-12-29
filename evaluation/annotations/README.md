# Annotation Manifests

These files contain labels and paths only. They do not contain image or audio
bytes. Keep the actual media outside Git.

## gaze_head.csv

```csv
modality,frame_path,label,participant,session,split,phase
```

| Column | Values / rule |
|---|---|
| modality | `gaze` or `head` |
| frame_path | absolute path to a frame; frames must be saved in the same orientation the app analyses (use `--flip` if raw camera frames) |
| label | app code: `looking_at_screen`, `looking_left`, `looking_right`, `looking_up`, `looking_down`, `head_straight` |
| participant | pseudonymous ID, e.g. `p01` |
| session | session ID, e.g. `s1` |
| split | `train`, `validation`, `test`; participant-disjoint |
| phase | `calibration` or `test` |

Calibration requirements per participant/session:

- gaze: at least 60 valid calibration frames;
- head: at least 90 valid calibration frames.

Frames with no face, blinks or cue-transition ambiguity must be excluded from
the manifest. The calibration phase is personalisation; test labels are never
used to tune the classifier.

## face_pairs.csv

```csv
image_a,image_b,label,identity_a,identity_b,split,quality
```

| Column | Rule |
|---|---|
| image_a / image_b | absolute image paths |
| label | `1` genuine, `0` impostor |
| identity_a / identity_b | pseudonymous identity IDs |
| split | `validation` for threshold selection, `test` for reporting |
| quality | optional: `clear`, `blurred`, `dark`, `occluded`, `glasses` |

An identity may not appear in more than one split. The evaluation script checks
this and refuses to run if leakage is detected.

## phone_boxes.csv

```csv
image,class,x1,y1,x2,y2,split
```

- `image` is relative to the image directory or absolute.
- `class` is `cell phone` for a positive box.
- Every negative image needs a `background` row with blank coordinates so that
  it is included in the evaluation.
- Other COCO classes may be listed but are ignored because the app scores only
  `cell phone`.
- Split by image/session; near-duplicate frames must not cross splits.

## audio.csv

```csv
audio,transcript,split
```

- `audio` is a WAV path relative to `evaluation/datasets/audio/` or absolute.
- `transcript` is the human reference, empty only for silence/noise if the
  script is later extended for VAD. Current ASR evaluation requires text.
- Split by speaker.

## Privacy rules

1. Do not commit raw faces, audio, video or full frame paths that reveal
   participant identities.
2. Use pseudonymous participant IDs in committed manifests.
3. Keep the mapping from pseudonym to person outside Git.
4. Record consent and deletion dates in a separate access-controlled log.
5. Report only aggregate metrics in the thesis.
