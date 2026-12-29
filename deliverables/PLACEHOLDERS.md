# Remaining placeholders and unmeasured items

Everything below is deliberately unfinished because the information does not
exist on this machine. Nothing in this list is required for the application to
run or for the report to be read; the bracketed fields must be filled before
submission.

## 1. Personal and institutional details (report front matter)

| Placeholder | Where | What is needed |
|---|---|---|
| `[Institution Name]` | cover, certificate | registered institution name |
| `[Department Name]` | cover | exact department name |
| `[Degree Programme]` | cover | degree and branch |
| `[Surname]` | cover, declaration | candidate's full name |
| `[Roll / Registration Number]` | cover | university roll number |
| `[Supervisor Name]` | cover, acknowledgements | supervisor name and designation |
| `[External Examiner]` | certificate | examiner name |
| `[Head of Department]` | certificate | HoD name |
| Unsigned certificate/declaration | pages ii–iii | print on letterhead and sign |
| Cover date `9 December 2026` | cover | update on submission |

## 2. Text placeholders inside the report

None remain. The sample command in Appendix C now uses a concrete `--pid 12345`,
and reference [3] reads "(arXiv:2509.10887; withdrawn preprint)".

## 3. Unmeasured metrics (no data exists)

The report already lists these in Chapter 8 and Appendix D. They must **not** be
filled with estimates.

| Metric | Missing input |
|---|---|
| Gaze accuracy, macro F1, confusion matrix on humans | participant-disjoint labelled cue protocol (15–20 participants, 5 classes) |
| Head-pose accuracy / angular MAE | labelled head classes and gimbal or ArUco reference angles |
| Face FAR / FRR / EER / ROC-AUC | identity-disjoint genuine and impostor pairs (≈30 identities) |
| Phone precision / recall / F1 / mAP@0.5 | bounding-box annotations plus negative frames (≈300/200) |
| Audio WER / CER | recorded passages with transcripts (≈15 speakers) |
| Event false-alarm rate vs actual cheating | independent cheating ground truth |
| Avatar deterrence effect | controlled user study |
| Avatar latency distribution (p50/p95) | repeated event-to-DOM samples (only one 2,206.5 ms sample exists) |

The synthetic gaze validation in Chapter 8 (§8.5) is **not** a substitute for any
of the above; it validates classifier geometry on controlled landmarks only.

## 4. Optional screenshots

Appendix/report figures currently include the dashboard (camera suppressed) and
the three avatar expressions. Optional additions: registration form, a session
with a non-zero risk score, the tab-warning modal, the generated PDF report.
Capture them with the feed suppressed as in Figure 7.1.

## 5. Environment prerequisites (not placeholders, but needed at demo time)

- Camera must not be privacy-blocked by Windows (see `DEMO_CHECKLIST.md`).
- MongoDB must be running.
- One server process only; port 5001 free before launch.
