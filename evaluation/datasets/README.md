# Evaluation Datasets

Raw evaluation media must not be committed.

Suggested external layout:

```text
D:\proctoring-eval\
  gaze_head\
    p01\s1\calibration\...
    p01\s1\test\...
  face\
    p01\enrolment\...
    p01\live\...
  phone\
    images\
    annotations.csv
  audio\
    p01_silence.wav
    p01_speech.wav
```

The scripts accept absolute paths in the manifests, so the media can live
outside the repository. Only manifests, scripts, aggregate metrics and figures
belong in Git.

## Collection summary

| Dataset | Target | Split |
|---|---|---|
| Gaze/head | 20 participants × 3 sessions × 5 classes × 5 s | participant-disjoint 60/20/20 |
| Face | 30 identities × 5 enrolment images + 3 live clips | identity-disjoint |
| Phone | 300 positive, 300 negative, 100 other-object images | image/session-disjoint 70/15/15 |
| Audio | 15 speakers × 3 conditions × 60 s | speaker-disjoint |
| Scoring | synthetic timestamps | deterministic |
| Avatar | synthetic risk snapshots | deterministic |

These are targets, not collected counts. Record actual counts and exclusions in
the results metadata.
