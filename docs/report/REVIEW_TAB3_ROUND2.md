# Review round 2 — document quality findings (Tab 3)

**Against:** PDF build of 2026-12-09 03:16 (44 pages) and its DOCX
**Status:** blocking for final delivery until items 1 and 2 are resolved

## 1. Blocking: the report still describes the old gaze and verification code

Automated check: `verification/verify_report_claims.py` → **14/25** claim checks
pass; every failure is one of the items already listed in
`CODE_CHANGES_FOR_REPORT.md`. Current stale text in the 03:16 build:

| Location | Stale text | Correct value |
|---|---|---|
| §5.4, Eq. 5.3 | `T_x = max(0.08, 1.6 σ_x)`, `T_y = max(0.10, 1.1 σ_y)` | `T_x = max(0.30, 2.5 σ_x)`, `T_y = max(0.45, 2.5 σ_y)` |
| §5.4 | "three consecutive frames" | four consecutive frames |
| §5.4 | "confidence is the ratio … clipped to 100 percent" | 50 % at the boundary → 100 % at 3× threshold |
| §5.3 | "last ten similarities … five consecutive successful checks" | last three similarities; two consecutive successes |
| Abstract / exec summary / Ch 8 / Ch 10 | "31/31" tests | 44/44 |

Chapter 8 has no gaze result. The synthetic table in
`CODE_CHANGES_FOR_REPORT.md` §1 is measured, reproducible and traceable — use it,
labelled as synthetic classifier validation, and list the limitation.

## 2. Blocking: PDF and DOCX are different documents

- PDF is produced from the HTML renderer: **44 pages**.
- The DOCX, opened in Word with fields updated, is **47 pages** and its TOC
  recomputes to different numbers.
- An examiner who opens the editable file sees different pagination from the PDF.

Recommendation: make the **Word export the official PDF** (File → Export →
Create PDF after updating fields), then re-run
`verification/audit_report_pdf.py`. If you keep the HTML PDF, the DOCX must be
frozen at the same content and the difference stated — but that is weaker.

## 3. DOCX header bug

`word/header1.xml` and `header2.xml` read:

```
INTELLIGENT PROCTORING DETECTION FRAMEWORKTechnical Report
```

The running title and "Technical Report" run together — visible in Word on every
page. Insert a separator, e.g. `… FRAMEWORK · Technical Report`.

## 4. List of Figures / List of Tables

In the DOCX they have no page numbers (static text, no `SEQ` fields, no Caption
style). The HTML PDF version does have dotted leaders and page numbers, so this
is a regression in the editable file. Either:

- add `SEQ Figure` / `SEQ Table` fields and insert a Table of Figures field, or
- after final pagination, append the page number to each static entry.

## 5. Page count: 44 (HTML PDF) / 47 (Word) vs target 35–40

Cheapest reductions, in order:

1. **Appendix B (pages 42–43)** is a third of a page of prose plus one table;
   Table B.1 duplicates the Chapter 7 status description. Merge into Appendix A
   or drop it: −2 pages.
2. Appendix C and D overlap: C.2 "Splits and leakage" and C.3 "Metrics by
   component" restate D.2. Merge: −1 to −2 pages.
3. §6.15 "Why the avatar is presentation-only" repeats §6.1 and §9.2; keep one
   paragraph: −0.5 page.
4. The List of Tables and List of Figures each end on their own page (page 9 is
   26 % full); tighten spacing to fit both lists on one page: −1 page.
5. Chapter-end short pages (p16, p18, p30, p38) are natural; do not chase them.

That is ~5–6 pages, bringing the body to roughly 38–41.

## 6. Placeholders

| Placeholder | Verdict |
|---|---|
| `[Institution Name]`, `[Department Name]`, `[Degree Programme]`, `[Roll / Registration Number]`, `[Supervisor Name]`, `[External Examiner]`, `[Head of Department]`, `[Surname]` | legitimate — student/supervisor must fill |
| `<pid>` in Appendix C sample command | replace with a real example, e.g. `--pid 12345` or drop `--pid` |
| `[Withdrawn preprint]` in the reference list | replace with the full citation: AutoOEP (2025). arXiv:2509.10887 (withdrawn). Cite as unverified preprint, as the body already does |

## 7. What is already good (do not change)

- Chapter 8's evidence discipline: measured vs unmeasured is explicit and every
  missing metric names its required input.
- The scoring and avatar chapters match `scoring.py` and `avatar.py` exactly
  (weights, caps, bands, cooldowns, priority order).
- The literature table correctly flags the withdrawn preprint.
- Fonts, margins and captions in the HTML PDF are consistent; tables do not split
  awkwardly.

## 8. Re-check command

```powershell
python verification\verify_report_claims.py      # must reach 25/25
python verification\audit_report_pdf.py          # pages, blanks, placeholders
```

Tab 3 will run both at freeze and will not package a report that fails them.
