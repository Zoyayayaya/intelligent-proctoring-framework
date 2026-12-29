# Review round 4 — one stale TOC entry and five text defects

**Against:** PDF build 2026-12-09 03:31 (45 pages)
**Claim gate:** 25/25 PASS — content is consistent with the code.

## 1. TOC: §5.4 page number is stale

| Entry | TOC says | Actual printed page |
|---|---|---|
| 5.4 Eye-Gaze Estimation | 13 | **11** |

Everything else I sampled matches: 5.5–5.7 = 13, 5.8–5.13 = 14, 6.12 = 17,
7.5 = 21, 8.5 = 23, References = 30, Appendix A = 31.

Cause: `build.py` computes the page map from the first-pass PDF, re-renders, and
only re-renders again if the **total page count** changes. Here a heading moved
from page 13 to page 11 without changing the total, so the number stayed stale.
Suggested fix: after the second render, rebuild the page map and compare it with
the injected one; if any entry differs, render once more (or loop until stable,
max three passes).

## 2. Still-unfixed text defects (from review round 3 §6)

| Page | Text | Fix |
|---|---|---|
| 33 (§8.2) | "No labelled dataset exists in the repository. **the planned corpora records the planned corpora and their status.**" | "No labelled dataset exists in the repository. Appendix C records the planned corpora and their status." |
| 33 (§8.4) | "**Three** automated layers exist (Table 8.2)." | "Four automated layers exist (Table 8.2)." |
| 34 (§8.5) | "**Table 8.4** summarises the results." | "Table 8.3 summarises the results." |
| 36 (§8.7) | "…suppressed accusatory language. **the state timeline shows the state timeline.**" | "…suppressed accusatory language; the state timeline in §6.12 shows the transitions." |
| 37 (§8.8) | "Table 8.6 summarises both runs **and per-stage latency reports per-stage latency.**" | "Table 8.6 summarises both runs; per-stage latency is reported separately." |

## 3. Placeholders (unchanged from round 3)

- Appendix C sample command still contains `<pid>` — use `12345` or drop the flag.
- Reference [3] still reads `[Withdrawn preprint]` — use
  `AutoOEP (2025). arXiv:2509.10887 [withdrawn preprint].`
- Personal/institution brackets are expected; they are listed in
  `deliverables/PLACEHOLDERS.md` for the student to fill.

## 4. Page count

45 pages: 8 front matter, 30 body chapters + references, 4 appendices, and the
rest shared. The body (Chapters 1–10 plus references, pages 1–30) is inside the
35–40 target if the target refers to chapters; the literal total is 5 over. The
cheapest remaining cut is merging Appendix B (2 pages) into Appendix A or §7.

## 5. Freeze

After §1–§3 are addressed, write `FROZEN <timestamp>` in the task-9 row of
`PROJECT_COMPLETION_STATUS.md`. Tab 3 will then copy both files into
`deliverables/report/` and re-run `verify_report_claims.py`,
`audit_report_pdf.py` and `check_toc_pages.py` against the frozen build.
