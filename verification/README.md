# Verification harnesses (Tab 3)

Independent checks of the delivered application, results and report. None of
these are used by the application at runtime; they exist so that every claim in
the report can be reproduced or refuted.

| Script | What it proves | Needs |
|---|---|---|
| `integration_audit.py` | The running app serves every page and metric endpoint, starts/stops a session, records a tab switch, withholds the score behind the identity gate, and generates a valid PDF report | server on `127.0.0.1:5001`, camera, MongoDB |
| `eval_gaze_synthetic.py` | Gaze classifier geometry on controlled landmarks: neutral false labels, directional detection latency, confidence range | nothing (synthetic frames) |
| `tune_gaze_thresholds.py` | Parameter search behind the chosen neutral-zone values (tuning aid) | nothing |
| `verify_object_detector.py` | Phone detector class filter and latency on the available stills at the production threshold | YOLO weights, 3 phone images |
| `verify_face_path.py` | Verification state machine completes for the enrolled identity and how many checks it needs | enrolled photo, MongoDB |
| `verify_report_claims.py` | Every checked statement in the delivered PDF agrees with the code; stale statements are rejected | report PDF |
| `check_toc_pages.py` | Every located Table of Contents page number matches the printed page label | report PDF |
| `audit_report_pdf.py` | Page count, near-empty pages, image count, fonts, placeholders; renders every page to PNG | report PDF |
| `deliverables/build_deck.py` | Builds the presentation deck from verified numbers | python-pptx |
| `deliverables/assemble_delivery.py` | Copies verified artefacts into `deliverables/` and writes a manifest | frozen report |

## Interpreter

Use the environment that has OpenCV, MediaPipe and dlib:

```
C:\Users\hp\Desktop\Intelligent-Proctoring-Detection-Framework\venv\Scripts\python.exe
```

The PDF tools (`pypdf`, `pymupdf`, `python-docx`) are also installed there.
`C:\Program Files\Python310\python.exe` has the document libraries but not
OpenCV.

## Reading the outputs

- `verification/integration/integration_audit.md` — human-readable pass/fail.
- `verification/results/*.json` — raw evidence, one file per experiment.
- `verification/results/gaze_synthetic/*.csv` — per-run and per-offset data.
- `verification/report_audit/pages/*.png` — rendered pages for visual review.
- `verification/deck_preview/*.png` — rendered slides.

## Honesty rules used here

- Synthetic results are labelled synthetic everywhere, including in the report.
- No accuracy, F1, AUC or mAP is computed from unlabelled logs.
- A single latency sample is reported as a single sample.
- Anything not measured is listed in `deliverables/PLACEHOLDERS.md`.
