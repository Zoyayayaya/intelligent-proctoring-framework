# Report redesign — change summary

**Document:** `Intelligent-Proctoring-Technical-Report.docx` / `.pdf`  
**Edition:** condensed seven-chapter technical report, December 2026  
**Length:** 30 pages including front matter, references and one appendix  
(previously 49 pages in ten chapters); 10 figures and 15 tables

---

## 1. Structure

| New chapter | Built from | What changed |
|---|---|---|
| 1. Introduction | Old Ch. 1 + scope/fgap material from old Ch. 3 | Background, problem, aim, scope, gap and contributions merged. The "organisation of the report" section was removed because the contents page now carries that role. |
| 2. Literature Review | Old Ch. 2 | Component technologies condensed into three thematic sections. The comparative table and gap statement were retained. |
| 3. System Design and Implementation | Old Ch. 3 + 4 + 5 + 7 | Requirements, architecture, workflow, modules, detectors, calibration and dashboard merged. The standalone requirements, architecture, implementation and user-interface chapters no longer exist. |
| 4. Risk Scoring and Avatar-Based Feedback | Old Ch. 6 | Retained in detail as the project's distinctive contribution, with a new scoring infographic and a rendered storyboard. |
| 5. Experimental Setup and Results | Old Ch. 8 | Rewritten around a results-at-a-glance panel, combined confusion matrices and compact tables. |
| 6. Discussion | Old Ch. 9 | Condensed to interpretation, strengths, limitations/ethics and future work. |
| 7. Conclusion | Old Ch. 10 | Short synthesis; no repetition of the introduction or the results. |

The separate chapter summaries (old 2.10, 3.8, 4.10, 5.13, 6.16, 7.10, 8.11, 9.7)
were deleted, not replaced.

## 2. Removed or consolidated

- **Executive Summary** removed; the Abstract carries the same content in one
  page.
- **Old sections removed as redundant:** 1.8 (report organisation), 3.5–3.7
  (feasibility, assumptions, traceability), 4.3/4.5/4.7/4.8 (thread inventory,
  client state machine, deployment, privacy — the substance survives as prose),
  6.14 (16-row avatar inventory, replaced by the state, message and storyboard
  visuals), 7.7–7.9 (report export, empty states, accessibility — condensed into
  one paragraph).
- **Appendices B, C and D removed.** The environment-variable catalogue, API
  payload schemas and the exhaustive "metrics not measured" catalogue were
  developer-facing or redundant. One appendix remains: **A. Reproducibility**
  (run commands, evaluation commands and the sealed-split fingerprints).
- The step-by-step "every unmeasured metric" discussion was removed from the body;
  the concise threats-to-validity section and the limitations section now carry
  the scientific caveats.

## 3. Retained technical material

- All equations, with proper subscripts: face distance/similarity, iris
  normalisation, adaptive gaze dead zone, head axes and angles, duration
  weighting, half-life decay, group caps and EMA.
- Every implemented parameter that the report explains: 45/90 calibration frames,
  0.09/0.12 dead zones, 0.35 s and 0.20 s persistence, 12° head gate, 3 samples /
  2 consecutive matches, 20 s verification window, 10/20/30 tab pulses.
- All measured results and their coverage, including the preliminary
  single-participant matrix, the s2 recording-geometry caveat, and the phone
  breakdown by placement.
- The full reference list, unchanged and still cited in the text.

## 4. New or improved visuals

| Visual | Type | Source |
|---|---|---|
| Figure 3.2 End-to-end workflow | New infographic | Implemented session flow |
| Figure 4.1 Detector-to-category pipeline | New infographic | `scoring.py` rules |
| Figure 4.5 Trigger-to-response storyboard | New composite | Real avatar renders + implemented messages |
| Figure 5.2 Gaze and head confusion matrices | New two-panel figure | `evaluation/results/gaze_head_s1_test_port/` predictions |
| Results-at-a-glance metric cards | New layout element | Verified values only |
| Figures 3.1, 3.3, 4.2, 4.3, 5.3 | Reused | Existing project figures and screenshots |

No chart in the report is illustrative: every plotted value comes from a stored
result file. The storyboard demonstrates the implemented mapping and is labelled
as such, not as a measured outcome.

## 5. Formatting

- Times New Roman body at 11 pt, 1.15 line spacing, justified, A4 with 2.54 cm
  margins.
- Restrained navy/blue/grey palette; section headings in navy, tables with a
  single light header fill, figures with captions below.
- Consistent numbering: figures and tables are renumbered per chapter from the
  document model, the contents/figures/tables lists are regenerated on every
  build, and both DOCX and PDF come from one content model.

## 6. Known placeholders

Institution, department, degree, author surname, roll number, supervisor and
department head names remain marked with square brackets because they were not
supplied. No participant image appears in the report; the dashboard screenshot
uses a suppressed camera feed.
