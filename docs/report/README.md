# Report Work Package — Status Index

| Goal | Deliverable | Status |
|---|---|---|
| 1 | Repository and reference inspection brief | Complete: `goal1-inventory.md` |
| 2 | Ten-chapter structure, page allocation, figure/table lists | Complete: `goal2-outline.md` |
| 3 | Technical audit, equations, scoring example, avatar mapping | Complete: `goal3-audit.md` |
| 4 | Evaluation plan, datasets, metrics, implementation requirements | Complete: `goal4-evaluation-plan.md` |
| 5 | Visual specification and rendered A4 sample | Complete: `goal5-visual-spec.md`, `sample/visual-sample.pdf` |
| 6a | Chapter 8 — Testing, Results and Performance Evaluation | Complete draft: `chapter8/chapter8-results.docx` and `.md` |
| 6b | Full first draft, 10 chapters + front matter + references + appendices | Complete: `Intelligent-Proctoring-Technical-Report.docx` and `.pdf` |
| 6 | Full report | **In progress** — first draft complete; placeholders listed in `OUTSTANDING.md` |
| 7 | Final QA and editable/PDF report | **Blocked** — depends on identity details and labelled experiments |

## Approval gates

1. Approve the ten-chapter structure and page allocation in `goal2-outline.md`.
2. Approve the technical interpretation in `goal3-audit.md`, especially the
   flagged gaze/head sign issues and the “heuristic, not probability” wording.
3. Approve the visual sample in `sample/visual-sample.pdf`.
4. Approve the dataset and annotation plan in `goal4-evaluation-plan.md`, then
   collect the labelled data and run the experiments. No accuracy, AUC, mAP or
   latency result may be written before that.

## Reference ambiguity to resolve

- The 31-page `proctoring/docs/project_report.pdf` has the cover, certificate,
  declaration, TOC and chapter structure requested in Goal 1. Its body is Times
  New Roman 12 pt.
- Khalik’s paper (`Khalik_Paper_IAJSE_Formatted.pdf`) is typeset in Liberation
  Serif 10 pt, a Times-compatible face. Goal 5 asked for “Khalik’s body font”.
- The visual specification therefore uses Liberation Serif 12 pt for body text
  with Times New Roman 12 pt fallback, while headings remain Times New Roman
  Bold. Confirm whether the 31-page report or Khalik’s paper is the primary
  visual reference.

## What is deliberately absent

Chapter 8 reports only measured values: the deterministic scoring and avatar
checks, the runtime performance runs, the renderer measurement and the single
feedback-latency sample. It does not report detector accuracy, because no
labelled dataset exists. Every unmeasured metric is listed in Appendix D of the
chapter with the input it requires.

Elsewhere in the report, no accuracy, precision, recall, F1, AUC, mAP or WER
value is claimed. The dashboard measurements are layout measurements, not model
performance. The sample screenshot is a labelled placeholder, not a real
de-identified capture.
