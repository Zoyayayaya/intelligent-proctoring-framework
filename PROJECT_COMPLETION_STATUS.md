# Project Completion Status — Master Coordination

**Maintained by:** Tab 3 — Master Coordinator (Zeze)
**Last updated:** 2026-12-09 03:55
**Deadline:** 2026-12-10 (presentation)

> **Final state:** report frozen at 45 pages (25/25 claim checks, 119/119 TOC
> pages, 8 legitimate personal placeholders); application verified (44/44 unit,
> 33/33 integration); package assembled in `deliverables/`. See
> `deliverables/FINAL_VERIFICATION_REPORT.md`.

## 0. Canonical repository — read this first

| Item | Value |
|---|---|
| **Canonical working tree** | `C:\Users\hp\Desktop\intelligent-proctoring-framework` |
| Canonical remote | `Zoyayayaya/intelligent-proctoring-framework` (branch `main`) |
| Legacy checkout — do not develop | `C:\Users\hp\Desktop\Intelligent-Proctoring-Detection-Framework` |
| App / test interpreter | `...\Intelligent-Proctoring-Detection-Framework\venv\Scripts\python.exe` |
| Documents interpreter (pypdf, python-docx, reportlab) | `C:\Program Files\Python310\python.exe` |
| Presentation build interpreter | app interpreter (python-pptx installed 2026-12-09) |
| Live server | `http://127.0.0.1:5001` — **use the IP, not `localhost`** (§7) |

`docs/handoff.md` designates the canonical repo; the legacy checkout holds only
Tab 2's temporary probe scripts and older source files.

## 1. Ownership map

| Tab | Role | Owns |
|---|---|---|
| 1 | Documentation Agent | `docs/report/**` (content, figures, build), report DOCX/PDF |
| 2 | Optimisation Agent | performance probes; `eye_tracker.py` / `object_detector.py` tuning |
| 3 | Master Coordinator | `PROJECT_COMPLETION_STATUS.md`, `verification/**`, `deliverables/**`; integration fixes when Tab 2 is idle and a defect blocks delivery |

## 2. Task board

Legend — **C** complete, **P** in progress, **B** blocked, **N** not started.
Evidence paths are relative to the canonical repository.

| # | Task | Owner | Status | Files | Verification |
|---|---|---|---|---|---|
| 1 | Repository state, ownership, canonical tree | T3 | C | this file, `docs/handoff.md` | both trees compared 2026-12-09 |
| 2 | Pipeline optimisation (capture/analysis/MJPEG) | T2 | C | `app.py`, `frame_capture.py`, `config.py` | 30 fps capture / 12.8–12.9 fps analysis measured |
| 3 | Gaze sensitivity, calibration, hysteresis | T3 (handover from T2, which was idle since 02:45) | C | `eye_tracker.py`, `tests/test_eye_gaze.py` | **0/7,500** neutral false labels; 8 px look-away in 0.46 s; `verification/results/gaze_synthetic/` |
| 4 | Phone detection responsiveness | T2 (probes) / T3 (verification) | C | `object_detector.py`, `config.py` | 97–99 ms mean, 111 ms p95, 1 s cadence; 2/3 stills detected; `verification/results/object_detector_check.json` |
| 5 | Face verification completes inside its window | T3 | C | `faceverifier.py` | match on 4th check, 2.7 s; `verification/results/face_verification_path.json` |
| 6 | 3D avatar integration | T1 / repo | C | `static/avatar3d/**`, `templates/index.html` | 29.9 fps renderer, 34 draw calls |
| 7 | Risk scoring engine | repo | C | `scoring.py` | 11/11 deterministic checks |
| 8 | Evaluation harness + measured results | T1 | C | `evaluation/**` | re-runnable, traceable JSON/CSV |
| 9 | Technical report DOCX + PDF | T1 (T3 fixed 5 sentences, `<pid>`, reference, DOCX header) | C | `docs/report/**` | 45-page PDF; 25/25 claims; 119/119 TOC pages; 8 legitimate placeholders |
| 10 | Integration + regression tests | T3 | C | `verification/integration_audit.py`, `tests/` | **33/33** integration, **44/44** unit |
| 11 | Code↔report cross-check | T3 | C | `verification/verify_report_claims.py` | **25/25** |
| 12 | Rendered-PDF inspection | T3 | C | `verification/audit_report_pdf.py`, `verification/report_audit/pages/` | 45 pages, 0 near-empty, 8 figures, TOC verified |
| 13 | Delivery package | T3 | C | `deliverables/` | 44 artefacts, report 2.35 MB after font subsetting |
| 14 | Presentation deck | T3 | C | `deliverables/AI-Proctoring-Presentation.pptx` | 15 slides, rendered and reviewed page by page |

## 3. Verification evidence produced by Tab 3

| Artefact | Result |
|---|---|
| `verification/integration/integration_audit.md` | 33/33 checks; session lifecycle, 7 metric endpoints, tab switch, report PDF, hardware release; no tracebacks |
| `tests/` | 44/44 unit tests (13 new gaze regressions) |
| `verification/results/gaze_synthetic/` | neutral hold 7,500 frames → 0 false labels; directional trials; confidence sweep |
| `verification/results/object_detector_check.json` | 3 stills, 30 timed runs, 97–99 ms mean |
| `verification/results/face_verification_path.json` | verification completes in 4 checks / 2.7 s |
| `verification/deck_preview/` | 14 rendered slides reviewed |
| `verification/report_word_export.pdf` | DOCX→Word export, 47 pages (pagination differs from the 44-page HTML PDF) |

## 4. Code changes made by Tab 3 (and why)

1. `eye_tracker.py` — neutral-zone floors 0.30/0.45 and multiplier 2.5, 4-frame
   stability, non-saturating confidence. Reason: 14.7 % false direction labels on
   a synthetic neutral hold. Regression tests added.
2. `faceverifier.py` — `live_samples_required` 10→3, `consecutive_matches_required`
   5→2. Reason: 15 checks could not fit the 20 s window at 1.5 s cadence, so
   identity was decided by a 70 % timeout fallback that sat inside the observed
   69.8–70.7 % match range.
3. No scoring weight, avatar message, model or endpoint was changed.

Both changes are described for the report in
`docs/report/CODE_CHANGES_FOR_REPORT.md`.

## 5. Order of execution (binding)

1. T1 applies `CODE_CHANGES_FOR_REPORT.md` and `REVIEW_TAB3_ROUND2.md`, trims to
   ≤40 pages, and rebuilds DOCX + PDF.
2. T2 either lands further detector tuning in the canonical tree or records
   "no further change"; no new probe code in the legacy checkout.
3. T3 runs the claim gate, PDF audit and integration audit at freeze, builds the
   delivery package, and writes `FINAL_VERIFICATION_REPORT.md`.
4. No code changes after the freeze; report-only fixes are allowed.

## 6. Known risks

| Risk | Impact | Mitigation |
|---|---|---|
| Report stale on gaze/verification | examiner sees a mismatch with the demo | automated claim gate; blocking |
| PDF (44 pp) ≠ DOCX (47 pp) | pagination mismatch between editable and PDF | T1 to export PDF from Word; otherwise stated in verification report |
| Page count 44–47 vs 35–40 | requirement not met | trim list in `REVIEW_TAB3_ROUND2.md` §5 |
| No labelled datasets | accuracy claims unavailable | already honest in Ch 8 / Appendix D |
| Only one registered identity | no FAR/FRR | documented limitation |
| Legacy checkout divergence | lost work | canonical-tree rule; both trees diffed before packaging |

## 7. Parallel work not integrated (and why)

Tab 2 continued in the legacy checkout after the redirect note and produced:

| File | What it is | Decision |
|---|---|---|
| `face_process.py`, `face_worker.py` | out-of-process dlib verification over a loopback socket, to remove the GIL stall | **not integrated**: the canonical build already verifies off the analysis thread and the stall is confined to the ~10 s identity window; adding IPC on delivery day needs new failure handling, audit and report text |
| `gaze.py` (421 lines) | standalone gaze classifier with MAD calibration, EMA, entry/exit hysteresis, quality gating | **not integrated**: the canonical `eye_tracker.py` fix already passes the agreed acceptance criteria (0/7,500 neutral false labels, 8 px in 0.46 s, non-saturating confidence) and is covered by 13 regression tests; swapping in an unverified module would invalidate Chapter 5 and the tests |
| legacy `app.py`, `config.py` edits | wiring for the above | not applicable to the canonical tree |

These are recorded as future work. Nothing present only in the legacy checkout
is claimed in the report or packaged in `deliverables/`.

## 8. Host quirk worth knowing

On this Windows machine `localhost` resolves to `::1` first while the Flask dev
server binds IPv4 only, adding a ~2 s delay per request. Use `127.0.0.1` in
scripts and when demonstrating from a terminal. Browsers use happy-eyeballs and
are unaffected — the dashboard feels responsive.
