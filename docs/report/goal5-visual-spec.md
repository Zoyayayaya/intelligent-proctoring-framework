# Goal 5 — Visual Design Specification

**Reference base:** the 31-page classmate report *Online Exam Proctoring System*
(A4, Times New Roman 12 pt body, 1.5 line spacing, centred chapter titles,
captions 10 pt italic).

**Body-typeface note:** the supplied Khalik paper
(`Khalik_Paper_IAJSE_Formatted.pdf`) is typeset in **Liberation Serif 10 pt**
(embedded font name `LiberationSerif`), a metric-compatible substitute for Times
New Roman. The 31-page report uses **Times New Roman 12 pt**. To reproduce
Khalik’s typeface and remain consistent with the report, use **Liberation Serif
12 pt** for body text, falling back to **Times New Roman 12 pt** where
Liberation Serif is unavailable. Headings remain Times New Roman Bold as
requested.

---

## 1. Page setup

| Property | Specification |
|---|---|
| Paper | A4, 210 × 297 mm |
| Left margin | 25.4 mm (1 inch); 30 mm for printed/bound copies |
| Right margin | 25.4 mm |
| Top margin | 25.4 mm |
| Bottom margin | 25.4 mm |
| Header distance | 12 mm from top edge |
| Footer distance | 10 mm from bottom edge |
| Text width | 159.2 mm |
| Text height | 246.2 mm |
| Column | Single column |
| Binding | Left gutter +5 mm if hard-bound |

## 2. Typography

| Element | Typeface | Size | Weight / style | Spacing |
|---|---|---:|---|---|
| Chapter number | Times New Roman | 18 pt | Bold, centred | 6 pt before |
| Chapter title | Times New Roman | 18 pt | Bold, centred | 12 pt after |
| Section heading (6.1) | Times New Roman | 16 pt | Bold, left | 12 pt before / 6 pt after |
| Subsection (6.1.1) | Times New Roman | 14 pt | Bold, left | 10 pt before / 4 pt after |
| Sub-subsection | Times New Roman | 12 pt | Bold, left | 8 pt before / 3 pt after |
| Body | Liberation Serif / Times New Roman | 12 pt | Regular, justified | 1.5 Word spacing (≈20.7 pt baseline), 6 pt after |
| First paragraph after heading | Same | 12 pt | No first-line indent | 0 |
| Other paragraphs | Same | 12 pt | 0.5-inch first-line indent | 6 pt after |
| Caption | Times New Roman | 10 pt | Italic, centred | 4 pt above/below |
| Table text | Liberation Serif / Times New Roman | 10 pt | Regular; header bold | 1.15 spacing |
| Equation | Cambria Math / Times New Roman | 12 pt | Italic variables, roman units | 6 pt before/after |
| Code | Consolas | 9 pt | Regular | 1.15 spacing |
| Footnote | Times New Roman | 9 pt | Regular | 1.0 spacing |
| Page number | Times New Roman | 10 pt | Regular, centred | — |
| Running header | Times New Roman | 8.5 pt | Small caps, grey | — |

### Heading hierarchy

```text
CHAPTER 6                                 18 pt bold, centred, caps label
Cheating-Risk Scoring and Avatar Feedback 18 pt bold, centred
6.1  Rationale for Event-Based Scoring    16 pt bold, left
6.1.1 Why per-frame scoring fails         14 pt bold, left
6.1.1.1 Episode definition                12 pt bold, left
```

Numbering is decimal, maximum four levels in the body. Do not number the
Abstract, Executive Summary, References or Appendices as chapters; use
`Appendix A`, `Table A.1`, `Figure A.1`.

## 3. Header and footer

- Header left: report short title, `INTELLIGENT PROCTORING DETECTION FRAMEWORK`,
  8.5 pt, small caps, `#5A6B7B`.
- Header right: `Chapter 6 · Scoring and Avatar`, 8.5 pt, `#5A6B7B`.
- Header rule: 0.5 pt `#C9D3DD`, 2 mm below text.
- Footer left: `Design sample — placeholder content labelled`, 8 pt, `#7A8896`.
- Footer centre: `18`, 10 pt, `#1B1F24`.
- Footer right: `A4 · 1-inch margins`, 8 pt, `#7A8896`.
- No header/footer on the cover. Preliminary pages use Roman numerals; the body
  restarts at Arabic 1.

## 4. Page numbering

| Section | Style | Start |
|---|---|---|
| Cover | None | — |
| Certificate, declaration, acknowledgements | Lower-case Roman | i |
| Contents, List of Figures, List of Tables, Abbreviations | Lower-case Roman | continue |
| Chapter 1 → References | Arabic | 1 |
| Appendices | Arabic | continue |

Do not repeat the reference document’s `2 → iii` inconsistency.

## 5. Paragraph and table rules

- Body: justified, hyphenation off, widow/orphan control on, keep-with-next on
  all headings.
- No blank lines between paragraphs; use 6 pt space after.
- Tables: caption **above** the table, 10 pt italic, `Table 6.1: ...`.
- Figures: caption **below** the figure, 10 pt italic, `Figure 6.1: ...`.
- Table style: header row `#E8EEF3`, 0.5 pt horizontal rules, no heavy vertical
  grid; numeric columns right-aligned, text left-aligned.
- Figure width: full text width 159 mm; half-width 77 mm; maximum height 110 mm.
- Screenshots: 300 dpi or vector, 1 pt `#C9D3DD` border, no browser chrome unless
  relevant.
- Equations: centred, number right-aligned in parentheses, all symbols defined
  immediately below or in a symbol table.

## 6. Colour palette

| Role | Hex | Use |
|---|---|---|
| Primary navy | `#17324D` | Chapter labels, headings, table header text |
| Accent teal | `#1F6F78` | Rules, callout border, diagram highlights |
| Warning amber | `#B7791F` | Alert state, caution notes |
| Critical red | `#B23A48` | Critical state, errors |
| Neutral grey | `#5A6B7B` | Header/footer, secondary labels |
| Light fill | `#F4F6F8` | Table alternate rows, callout background |
| Border | `#C9D3DD` | Rules, figure borders |
| Text | `#1B1F24` | Body text |
| Success green | `#2F6B4F` | Neutral/verified state |

Use colour as a secondary cue only; every state also has a text label. Maintain
WCAG AA contrast for body text and captions.

## 7. Figure style

- Architecture and flow diagrams: vector, 2 px strokes, rounded 4 px corners,
  navy/teal fills at 8–12% tint, arrows labelled with data or cadence.
- Timeline/decay charts: 1.5 px line, markers at event boundaries, axis labels
  10 pt, grid `#E8EEF3`.
- Confusion matrices: sequential teal scale, counts in every cell, row-normalised
  percentages in parentheses.
- ROC/PR curves: diagonal reference for ROC, AUC in legend, no smoothing that
  hides points.
- Screenshots: dark dashboard theme, annotate with numbered callouts.
- Avatar states: show all three expressions (`neutral`, `concerned`, `angry`) and
  all four server states; use the same camera angle and crop.

## 8. Sample deliverable

`docs/report/sample/visual-sample.html` is the editable source;
`docs/report/sample/visual-sample.pdf` is the rendered A4 proof. The sample
demonstrates a chapter opening, three heading levels, justified body text,
numbered equations, a table, two diagrams, a labelled screenshot placeholder,
captions, running header/footer and the List of Figures/Tables style.

All sample numbers are real code-derived values from the audit. The dashboard
image is a labelled placeholder; the final report must use an approved,
de-identified screenshot.
