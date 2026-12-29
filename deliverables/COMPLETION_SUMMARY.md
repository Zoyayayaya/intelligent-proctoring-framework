# Project completion summary

**Date:** 2026-12-09 · **Owner:** Zoya · **Coordinator:** Zeze (Tab 3)

## 1. What this project is

A single-process, CPU-only proctoring prototype. It verifies the candidate's
identity, monitors gaze, head pose, phone presence, speech and tab focus, turns
those signals into a decaying 0–100 risk score, and expresses that score through
a 3D virtual invigilator that gives immediate, non-accusatory guidance. The
distinctive contribution is the feedback layer and the transparency of the
scoring, not a new detector.

## 2. What works, with evidence

| Capability | State | Evidence |
|---|---|---|
| Launch and session lifecycle | working | 33/33 integration checks, `verification/integration/` |
| Registration and identity verification | working | verification completes in 4 checks / 2.7 s on the enrolled identity |
| Face presence / multiple faces | working | face-count worker at 5 s cadence; reports in `/status` |
| Eye-gaze classification | fixed and validated | 0 false direction labels in 7,500 synthetic neutral frames; 8 px look-away in 0.46 s |
| Head-pose estimation | working | status, direction vector and metrics exposed; 3 unit tests on straight-time maths |
| Phone detection | working | YOLOv4-tiny, 97–99 ms mean, 111 ms p95, 1 s cadence; 2/3 stills detected |
| Audio / speech monitoring | working | Vosk transcript, energy threshold, device handling; not scored by design |
| Risk scoring | working | 11/11 deterministic rule checks |
| Avatar feedback | working | 13/13 state/message checks; 29.9 fps renderer |
| Dashboard and results | working | live MJPEG, `/status`, `/perf_metrics`, PDF session report |
| Unit/regression tests | 44/44 | `tests/` |
| Report | complete, 45 pages | `deliverables/report/` |

## 3. What changed in the final 24 hours

1. **Gaze neutral zone rebuilt.** The old thresholds (0.08 / 0.10 normalised
   units ≈ 1.0 px and 0.6 px) sat below iris-landmark noise, producing 14.7 %
   false direction labels on a stationary synthetic eye. New floors are 0.30 /
   0.45 (≈3.6 px / 2.6 px), a label must persist 4 frames, and confidence is
   non-saturating (50 % at the boundary → 100 % at 3×). 13 regression tests added.
2. **Face verification made completable.** 10 samples + 5 consecutive matches
   needed 15 checks but the 20 s window at 1.5 s cadence allowed ~13, so identity
   was decided only by a 70 % timeout fallback that sat inside the observed
   69.8–70.7 % match range. Now 3 + 2, completing in 4–5 checks.
3. **Report aligned to the code.** 25/25 automatic claim checks pass; the
   synthetic gaze results appear in Chapter 8 with their limitation stated.
4. **Independent verification built**: integration audit, gaze synthetic
   evaluation, phone latency check, face-path check, PDF audit, claim gate,
   rendered-PDF review, 15-slide deck.

## 4. Honest limits

- No labelled human corpus: no accuracy, F1, AUC, mAP or WER is claimed for any
  detector. The report says so repeatedly and lists the data each metric needs.
- One machine, one camera, 60-second runs; performance numbers are descriptive.
- No liveness/anti-spoofing: a photo or replay can pass verification.
- One active session per process; MongoDB is unauthenticated.
- Gaze, head and object confidence values are heuristics, not probabilities.

## 5. Where everything is

```
deliverables/
├── AI-Proctoring-Presentation.pptx / .pdf     15-slide deck
├── report/                                    final DOCX + PDF
├── evaluation/                                results, data, figures
├── verification/                              audits and JSON evidence
├── LAUNCH.md                                  how to run
├── DEMO_CHECKLIST.md                          pre-demo and demo script
├── PLACEHOLDERS.md                            what must still be filled
├── FINAL_VERIFICATION_REPORT.md               independent audit
└── README.md                                  index
```

Source of truth for code: `C:\Users\hp\Desktop\intelligent-proctoring-framework`.
