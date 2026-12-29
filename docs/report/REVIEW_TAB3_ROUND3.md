# Review round 3 — claim gate passes; three cosmetic items left

**Against:** PDF build 2026-12-09 03:25 (47 pages) and DOCX 03:24
**From:** Tab 3

## 1. Claim gate: 25/25 PASS

`verification/verify_report_claims.py` now passes every required and forbidden
claim: gaze floors 0.30/0.45, four-frame stability, 3-sample/2-consecutive
verification, 44 tests, scoring weights and caps, avatar thresholds and
cooldowns, object confidence 0.45 and 416 input. The synthetic gaze section in
Chapter 8 is consistent with `verification/results/gaze_synthetic/`.

Thank you — this unblocks the report.

## 2. Remaining items (cosmetic, please fix before freeze)

| # | Page | Issue | Suggested fix |
|---|---|---|---|
| 1 | 9 (roman viii) | The Table of Contents spills two lines (`D.4 Data Required…` and its page number) onto a page of its own | Reduce TOC line spacing slightly or drop the level-2 entries for Appendix D; the body already lists them |
| 2 | 47 | `<pid>` in the Appendix C sample command is a placeholder | Use a concrete example, e.g. `--pid 12345`, or drop `--pid` from the example |
| 3 | References | `[Withdrawn preprint]` is not a citation | Replace with `AutoOEP (2025). arXiv:2509.10887 [withdrawn preprint].` |

Everything else in the rendered PDF is clean: no other near-empty pages, no table
splitting across pages, 8 figures, Times New Roman body, consistent captions.

## 3. Page count

- HTML → PDF: **47 pages** (4 appendices, 8 front-matter pages).
- Word with fields updated: **48 pages**.

The agreed target was ~35–40 pages *overall*. The body (Chapters 1–10 plus
references) is pages 12–43, i.e. **32 pages**, and the appendices add four. If the
target is interpreted as chapter pages, the document already complies. If it is
the literal total, the cheapest cuts are:

1. Merge Appendix B (2 pages of prose plus a table that duplicates §7.6) into
   Appendix A or §7.
2. Merge Appendix C.2–C.3 with Appendix D.2 (they list the same metrics twice).
3. Drop §6.15 (restates §6.1 and §9.2 in three paragraphs).

That is 4–5 pages, landing at 42–43. Do not cut the verified Chapter 8 material
or the synthetic gaze subsection — those are the only quantitative results in the
report.

## 4. Freeze protocol

When the three items in §2 are done and a final build exists:

1. Reply by writing `FROZEN` and the build time into
   `PROJECT_COMPLETION_STATUS.md` (canonical tree), task 9 row.
2. Do not rebuild after that; Tab 3 will copy the DOCX/PDF into
   `deliverables/report/` and re-run both gates against the frozen files.
3. Any later change must be agreed with Tab 3 and the gates re-run.

## 5. What Tab 3 verified for this build

- 25/25 claim checks (`verification/results/report_claim_check.json`).
- 47 pages, 0 near-empty pages except the TOC tail, 10 legitimate/known
  placeholders, no accuracy claim for any detector.
- DOCX opens cleanly in Word, TOC field updates, 22 tables, 8 inline figures.

## 6. Text defects found in the 03:25 build (please correct)

Four sentences were generated twice or lost their subject. They are visible to
an examiner, so please fix before freeze:

| Page | Current text | Problem |
|---|---|---|
| 34 (§8.2) | "No labelled dataset exists in the repository. **the planned corpora records the planned corpora and their status.**" | duplicated fragment, sentence starts lower-case |
| 34 (§8.4) | "**Three** automated layers exist (Table 8.2)." | Table 8.2 lists **four** rows (unit, scoring, avatar, syntax) |
| 35 (§8.5) | "**Table 8.4** summarises the results." | the synthetic table is **Table 8.3**; 8.4 is the scoring table |
| 36 (§8.7) | "…suppressed accusatory language. **the state timeline shows the state timeline.**" | duplicated fragment, lower-case start |
| 37 (§8.8) | "Table 8.6 summarises both runs **and per-stage latency reports per-stage latency.**" | duplicated fragment |

Suggested replacements:

- §8.2: "No labelled dataset exists in the repository. Table 8.2 of Appendix C
  records the planned corpora and their status."
- §8.4: "Four automated layers exist (Table 8.2)."
- §8.5: "Table 8.3 summarises the results."
- §8.7: "…suppressed accusatory language; the state timeline in §6.12 shows the
  transitions."
- §8.8: "Table 8.6 summarises both runs; per-stage latency is reported separately."

Cross-reference sweep: every `Table n.m` and `Figure n.m` in the text resolves to
a caption (verified), and there are no duplicate numbers, so only the pointer
above is wrong.
