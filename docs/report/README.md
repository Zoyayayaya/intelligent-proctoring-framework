# Report Work Package — Status Index

| Goal | Deliverable | Status |
|---|---|---|
| 1 | Repository and reference inspection brief | Complete: `goal1-inventory.md` |
| 2 | Ten-chapter structure, page allocation, figure/table lists | Complete: `goal2-outline.md` |
| 3 | Technical audit, equations, scoring example, avatar mapping | Complete: `goal3-audit.md` |
| 4 | Evaluation plan, datasets, metrics, implementation requirements | Complete: `goal4-evaluation-plan.md` |
| 5 | Visual specification and rendered A4 sample | Complete: `goal5-visual-spec.md`, `sample/visual-sample.pdf` |
| 6 | Full report | **Blocked** — needs design approval and genuine labelled experimental results |
| 7 | Final QA and editable/PDF report | **Blocked** — depends on Goal 6 |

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

No experimental accuracy, precision, recall, F1, AUC, mAP, latency or
score-validation value appears in these documents. The only executed evidence
is the 31-test unit suite (31/31 passing) and the syntax check. The dashboard
measurements are layout measurements, not model performance. The sample
screenshot is a labelled placeholder, not a real de-identified capture.
