# Delivery package — Intelligent Proctoring Detection Framework

Prepared for Zoya · 2026-12-09 · Coordinator: Zeze (Tab 3)

## Start here

| If you want to… | Open |
|---|---|
| Run the application | `LAUNCH.md` |
| Prepare for the presentation | `DEMO_CHECKLIST.md` |
| Present | `AI-Proctoring-Presentation.pptx` (or the PDF version) |
| Read or submit the report | `report/Intelligent-Proctoring-Technical-Report.pdf` (editable: `.docx`) |
| See what was measured | `evaluation/actual-results.md` and `evaluation/figures/` |
| See how it was verified | `FINAL_VERIFICATION_REPORT.md` |
| Know what is still missing | `PLACEHOLDERS.md` |
| Get the one-page summary | `COMPLETION_SUMMARY.md` |

## Contents

```
deliverables/
├── AI-Proctoring-Presentation.pptx     15 slides, editable
├── AI-Proctoring-Presentation.pdf      same deck, rendered
├── report/
│   ├── Intelligent-Proctoring-Technical-Report.docx
│   ├── Intelligent-Proctoring-Technical-Report.pdf   (45 pages, 2.4 MB)
│   └── figures/                        report figures as PNG
├── evaluation/
│   ├── actual-results.md               measured results, honest scope
│   ├── figures/                        scoring, avatar, performance charts
│   └── data/                           raw JSON/CSV behind every number
├── verification/
│   ├── FINAL_VERIFICATION_REPORT.md    independent audit
│   ├── integration_audit.md            live application checks
│   └── data/                           gaze, phone, face-path, claim, PDF evidence
├── LAUNCH.md
├── DEMO_CHECKLIST.md
├── PLACEHOLDERS.md
├── COMPLETION_SUMMARY.md
└── manifest.json                       what was copied, and whether report/deck exist
```

## The three numbers to remember

- **44/44** unit tests, **33/33** integration checks.
- **0** false gaze direction labels in 7,500 controlled neutral frames.
- **30 fps** capture, **~13 fps** analysis, **97–99 ms** per phone scan on CPU.

## What this package deliberately does not contain

- Virtual environments, caches, logs, model weights or duplicated assets.
- Any accuracy, F1, AUC or mAP figure for a detector: no labelled corpus exists,
  and `PLACEHOLDERS.md` lists the data each metric needs.
