# Report — open items

## 0. The DOCX is now a hand-edited derivative (2026-12-11)
The cover page and the undertaking were rewritten directly in the personalised
DOCX with docs/report/scripts/rewrite_cover_undertaking.py. The PDF was
exported from Word, not from the HTML pipeline. Running uild.py again would
regenerate the old cover, restore the placeholder declaration and drop the
personal details, so **do not rebuild** unless the script is re-applied.
The running header now reads "Intelligent Proctoring Avatar" on every page.
The certificate still quotes the report title "Intelligent Proctoring Detection
Framework" and still has [Degree Programme] and the three signature
placeholders; decide whether to rename it globally.


**Date:** 2026-12-11  
**State:** the condensed 30-page edition is built and copied to the desktop,
`Downloads` and `deliverables/report/`. The items below are cosmetic or
packaging tasks, not content defects.

## 1. Word table of contents
The DOCX contents page is a Word field. It is set to update on open
(`updateFields`), but if Word opens it showing the placeholder sentence, select
the contents and press **F9**. The PDF contents page is already correct.

## 2. Desktop DOCX was locked
`C:\Users\hp\Desktop\Intelligent-Proctoring-Technical-Report.docx` was open in
Word during the final copy, so the new build could not overwrite it. The new file
is on the desktop as:

```
Intelligent-Proctoring-Technical-Report-condensed.docx
```

Once Word is closed, the condensed file can replace the old one or simply be kept
under the new name. `Downloads` and `deliverables/report/` already hold the new
file under the original name.

## 3. Small type in Figure 5.2
The two-panel confusion matrix is at the maximum printable width (5.6 in), so its
tick labels are about 5.5 pt. They are legible in print but tight. If a slightly
longer report is acceptable, splitting gaze and head into two full-width figures
would make them comfortable. This was not done because it adds roughly one page.

## 4. Stale figures folder in the package
`deliverables/report/figures/` still contains the previous edition's figure set.
The report files in that folder are current; the folder is packaging material
owned by the coordinator and was not pruned.

## 5. Not committed
All changes under `docs/report/` and the build system are uncommitted. Commit only
when asked.

## 6. Content still waiting on data (already stated in the report)
- Participant-disjoint gaze and head data, with edge targets for s2.
- Bounding-box annotations for phone mAP.
- Face FAR / FRR / EER and audio WER.
- A deterrence study for the avatar.

These are reported as limitations, not as results; nothing in the condensed
edition claims otherwise.
