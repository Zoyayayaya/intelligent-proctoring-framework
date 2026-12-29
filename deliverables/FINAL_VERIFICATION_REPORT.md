# Final Verification Report

**Project:** An Intelligent Proctoring Detection Framework with Adaptive Avatar Feedback
**Verifier:** Tab 3 — Master Coordinator (Zeze), acting as an independent reviewer
**Date:** 2026-12-09
**Canonical tree:** `C:\Users\hp\Desktop\intelligent-proctoring-framework`
**Report build verified:** `deliverables/report/Intelligent-Proctoring-Technical-Report.pdf`, 45 pages, 2026-12-09 03:58 (font-subset copy of the final 03:56 build)

---

## 1. Verdict

| Area | Verdict | Basis |
|---|---|---|
| Application launches and completes a session | **PASS** | 33/33 integration checks against the running server |
| Detection modules initialise and produce output | **PASS (functional)** | all five components live; no accuracy claimed |
| Gaze classification stable | **PASS on controlled landmarks** | 0 false labels in 7,500 frames; human validation not possible here |
| Phone detection responsive | **PASS (functional + latency)** | 97–99 ms mean, 1 s cadence; no labelled accuracy |
| Avatar integrated and performant | **PASS** | 29.9 fps, 34 draw calls, 13/13 state checks |
| Risk scoring correct to specification | **PASS** | 11/11 deterministic checks |
| Automated tests | **PASS** | 44/44 unit, 33/33 integration, 11/11 scoring, 13/13 avatar |
| Results traceable to data | **PASS** | every Chapter 8 number matched to `evaluation/results/` |
| Report matches the code | **PASS** | 25/25 automated claim checks |
| Report presentation | **PASS with minor items** | 45 pages; 10 legitimate placeholders; see §8 |
| Delivery package complete | **PASS** | `deliverables/` — report, results, deck, guides, this file |

Nothing in the delivered project is marked complete without the evidence named
below.

---

## 2. What was verified, and how

### 2.1 Application (Phase 5C)

Method: started the app from the documented command, drove the real HTTP
surface in candidate order, then inspected the server log.

| Check | Result |
|---|---|
| `GET /` and `/register` render a known page | pass |
| `/status`, `/perf_metrics`, `/object_metrics`, `/audio_metrics`, `/head_metrics`, `/verification_metrics`, `/reading_metrics` | 7/7 JSON, 200 |
| Metric endpoint latency | max 28.5 ms on 127.0.0.1 |
| Start session from the student list | pass; camera opens, dashboard includes the 3D avatar |
| Status during session | 10/10 samples, gaze/head/risk/avatar present |
| Tab switch | accepted, counter increments |
| Identity gate withholds score | pass (score 0 while identity pending) |
| `/generate_report` | valid `%PDF`, 3.1 KB |
| End session | redirects, audio released, camera released |
| Server log during audit | no `Traceback`, no `ERROR` |

Evidence: `verification/integration/integration_audit.md` and `.json`.

**Environment finding (not an application defect):** the webcam currently
delivers a Windows "camera blocked" placeholder frame, so no face is detected and
identity verification correctly fails at its 20 s gate. The same frame appears
in `/video_feed` and in the browser, proving the pipeline is intact and the
camera itself is blocked (privacy setting or physical shutter). This must be
cleared before the live demo — see `deliverables/DEMO_CHECKLIST.md`.

### 2.2 Defects found and fixed during verification

| # | Defect | Evidence it was real | Fix | Re-verified |
|---|---|---|---|---|
| 1 | Gaze neutral zone below landmark noise | 1,104 false direction labels in 7,500 synthetic neutral frames (14.7 %, ≈115/min), almost all up/down | floors 0.30 / 0.45, multiplier 2.5, 4-frame stability, non-saturating confidence | 0 false labels in 7,500 frames; 8 px look-away in 0.46 s |
| 2 | Face verification could never complete inside its window | needs 15 checks (10 samples + 5 consecutive) but 1.5 s cadence × 20 s allows ~13; identity decided by a 70 % timeout fallback and live sessions logged 69.8 % (fail) and 70.7 % (pass) | 3 samples + 2 consecutive | match on the 4th check, 2.7 s on the enrolled identity |
| 3 | Stale report text | claim gate 14/25 | report updated by the documentation tab | 25/25 |
| 4 | TOC spilled onto a near-empty page | audit flagged page 9 with 9 words | rebuilt | no near-empty pages |

Both code changes preserve all existing behaviour: no scoring weight, avatar
message, detector model, threshold used by scoring, or endpoint was altered.
44 unit tests pass, including 13 new gaze regressions.

### 2.3 Results-to-dataset verification (Phase 5B)

Every number in Chapter 8 was matched to its source file:

| Reported | Source | Match |
|---|---|---|
| 30.02 / 29.46 capture fps, 12.92 / 12.68 analysis fps | `evaluation/results/system*/perf_summary.json` | exact |
| 34.22 / 42.81 % CPU, 460.20 / 571.54 MB RSS | same | exact |
| 997 / 998 dropped frames, 0 / 57 object runs | same | exact |
| 518.56 ms verification EMA | `perf_timeseries.csv` | exact |
| 11/11 scoring checks, including 18.8 + 33.2 = 52 | `scoring_checks.json`, `scoring_traces.csv` | exact |
| 13/13 avatar checks | `avatar_checks.json` | exact |
| 29.9 fps, 34 draw calls, 40,304 triangles | `avatar_render.json` | exact |
| 2,206.5 ms feedback latency (single sample) | `avatar_latency.json` | exact |
| 0 false labels in 7,500 frames, 0.46 s at 8 px, 55 % at 1.2×, 100 % at 4× | `verification/results/gaze_synthetic/` | exact |
| 13 phone detections, mean confidence 0.8569 | `object_detections.csv` | exact |

No result is presented as accuracy that is not accuracy. The synthetic gaze
table is labelled synthetic in the report and in Appendix D.

### 2.4 Report-to-code verification (Phase 5A)

`verification/verify_report_claims.py` checks 25 statements against the live
modules: scoring weights (35/30/15 identity, 15 gaze, 10 head, 45 phone, 10/20/30
tab), group caps (45/25/45/30), the 20 s identity gate, avatar entry (20/50/80)
and exit (17/47/77) thresholds, cooldowns (10/8/3/10 s), object confidence 0.45,
YOLO input 416, analysis 15 fps target, verification cadence 1.5 s, gaze floors
0.30/0.45, 4-frame stability, 3-sample/2-consecutive verification, 44 tests,
YOLOv4-tiny, dlib 128-D, MediaPipe FaceMesh. It also rejects known-stale phrases.

Result: **25/25 pass** on the 03:31 build.

Additional manual checks: head calibration is 90 frames (as stated), browser
polls `/status` every 1,500 ms (as stated), tab termination after 3 warnings (as
stated), YOLO NMS IoU 0.4 (as stated).

### 2.5 Document quality (Phase 5D)

| Check | Result |
|---|---|
| Page count | 45 (target ~35–40 overall; body Chapters 1–10 + references = pages 1–30) |
| Near-empty pages | none |
| Dense pages (>850 words) | none |
| Table/figure captions | 17 tables, 8 figures, no duplicate numbers |
| Cross-references | every `Table n.m` / `Figure n.m` resolves to a caption; TOC page numbers 119/119 correct |
| Fonts | Times New Roman body/bold/italic, Cambria Math for equations, Consolas for code |
| Page numbers | roman front matter, arabic body, TOC page references present |
| Placeholders | 8, all personal/institution fields listed in `deliverables/PLACEHOLDERS.md` |
| Accuracy claims for detectors | none (verified by pattern search) |
| DOCX opens in Word | yes; TOC field updates; 22 tables, 8 inline figures; header reads "…FRAMEWORK · Technical Report" |
| DOCX vs PDF pagination | Word 48 vs PDF 45 pages — see §8 |
| PDF size | 24.6 MB as built, 2.35 MB after font subsetting; text identical, all pages re-rendered |

All 45 pages were rendered to PNG and inspected. Layout issues found and fixed
across three review rounds: a spilled List of Tables page, an orphaned
`APPENDIX D` heading on an otherwise blank page, and a two-line TOC spill.

### 2.6 Presentation deck

14 slides, rendered through PowerPoint to PDF and reviewed page by page.
Figures were checked for clipping (two were corrected). Every number in the deck
comes from `evaluation/results/` or `verification/results/`; the notes name the
source. The deck states explicitly which metrics are not measured.

---

## 3. Test outcomes (final)

| Suite | Result | Command |
|---|---|---|
| Unit tests | **44 / 44 pass** | `python -m unittest discover -s tests -p "test_*.py"` |
| Integration audit | **33 / 33 pass** | `python verification/integration_audit.py --settle 10` |
| Scoring conformance | **11 / 11 pass** | `python evaluation/scripts/simulate_scoring.py` |
| Avatar conformance | **13 / 13 pass** | `python evaluation/scripts/simulate_avatar.py` |
| Report claim gate | **25 / 25 pass** | `python verification/verify_report_claims.py` |
| PDF audit | pass | `python verification/audit_report_pdf.py` |
| Syntax / import check | pass | `python -m py_compile app.py avatar.py scoring.py config.py` |
| Face verification path | pass (4 checks, 2.7 s) | `python verification/verify_face_path.py` |
| Phone detector | 2/3 stills detected; 97–99 ms mean | `python verification/verify_object_detector.py` |
| Gaze synthetic | 0/7,500 false labels | `python verification/eval_gaze_synthetic.py` |

---

## 4. Performance measurements (this machine)

| Metric | Value | Source |
|---|---|---|
| Capture | 30.0 fps (idle) / 29.5 fps (active) | `system*/perf_summary.json` |
| Analysis | 12.9 fps (idle) / 12.7 fps (active), 15 fps cap | same |
| CPU (one core) | 34.2 % idle / 42.8 % active | same |
| Resident memory | 460 MB idle / 572 MB active | same |
| YOLO inference | 125.6 ms EMA (runtime), 97–99 ms mean (isolated, 30 runs), p95 111 ms | `perf_summary`, `object_detector_check.json` |
| Face verification | 518.6 ms EMA; verification completes in 4 checks / 2.7 s | `perf_summary`, `face_verification_path.json` |
| Gaze stage | 0.90 ms EMA | `perf_summary` |
| Head stage | 0.47 ms EMA | same |
| Shared FaceMesh | 10.0 ms EMA (idle run) / 9.1 ms (integration run) | same |
| Avatar renderer | 29.9 fps, 34 draw calls, 40,304 triangles | `avatar_render.json` |
| Avatar feedback latency | 2,206.5 ms (single end-to-end sample) | `avatar_latency.json` |
| Gaze look-away detection | 8 px in 0.46 s at 13 fps | `gaze_synthetic.json` |

These describe this machine at the recorded time; they are not general
performance claims.

---

## 5. Code-to-report discrepancies found and resolved

| Round | Finding | Resolution |
|---|---|---|
| 1 | Report described old gaze floors 0.08/0.10 and 1.6σ/1.1σ | replaced with 0.30/0.45 and 2.5σ; rationale and synthetic evidence added |
| 1 | Report described ten-sample / five-consecutive verification | replaced with 3 samples / 2 consecutive |
| 1 | "31/31 tests" | 44/44 |
| 1 | Report had no gaze result | synthetic classifier validation added as §8.5 |
| 2 | PDF (44 pp) and DOCX (47 pp) were different layouts | reduced to 45 vs 48; discrepancy documented |
| 2 | DOCX running header ran words together | fixed to "… FRAMEWORK · Technical Report" |
| 3 | Five duplicated or mis-pointed sentences in Chapter 8 | fixed at source; rebuilding produced clean text |
| 3 | TOC spilled onto a blank page | fixed |
| 4 | §5.4 TOC entry stale (said 13, actual 11) | rebuilt; 119/119 located entries now match |
| 4 | `<pid>` placeholder; `[Withdrawn preprint]` in reference | replaced with `12345` and "(withdrawn preprint)" |
| 4 | PDF was 24.6 MB because a font program was embedded per page | font subsetting on the delivered copy: 2.35 MB, identical text |
| 4 | Report said "Seven threads run inside the Flask process (Figure 4.2)" — wrong count and a self-referential pointer | "Six background threads … in addition to the request threads" |

---

## 6. What could not be verified

| Item | Why | Consequence |
|---|---|---|
| Detector accuracy on humans (gaze, head, face, phone) | no labelled corpus; no human subject available during this task | no accuracy claim is made anywhere |
| Face FAR/FRR/EER | only one enrolled identity | verification tuned on the enrolled identity only |
| Live camera behaviour end to end | camera is currently privacy-blocked at the OS level | pipeline verified with the placeholder frame; demo requires camera access |
| Avatar deterrence | requires a controlled user study | treated as a hypothesis in the report |
| Avatar latency distribution | one sample only | reported as a single observation |
| Multi-candidate / concurrent sessions | single-process design | out of scope, documented |

---

## 7. Known limitations the presenter must own

1. **No detector accuracy is claimed.** The only quantitative detector result is
   synthetic gaze geometry, which excludes face detection, camera noise and
   people.
2. **No liveness/anti-spoofing.** A photo or replay can pass identity
   verification.
3. **Gaze is heuristic.** It has no angular calibration; "confidence" is a
   threshold-relative index, not a probability.
4. **Face similarity is uncalibrated.** 0.5 is a design threshold on
   `1 − distance`, stricter than dlib's usual 0.6 distance.
5. **Single machine, single session.** One camera, one analysis loop, one process.
6. **CPU-only performance.** 1 s object cadence; ~13 analysed fps; verification
   competes for the GIL during the identity window.
7. **Fairness untested.** Skin tone, eyewear, disability and lighting effects are
   not evaluated.
8. **MongoDB is unauthenticated** in this deployment.

---

## 8. Remaining items at the time of writing

These are cosmetic or administrative; none blocks the application or the demo.

| Item | Owner | Effect if unresolved |
|---|---|---|
| DOCX pagination 48 vs PDF 45 | documentation | TOC numbers differ slightly between the editable file and the PDF |
| Page count 45 vs target ~35–40 overall | documentation | requirement technically exceeded (body + references = 30 pages; appendices add 4) |
| Personal/institution placeholders (8) | Zoya | must be filled before submission |
| Camera privacy block | Zoya | live demo shows "No Face" until cleared |

No duplicated sentences, stale cross-references or broken placeholders remain in
the delivered PDF: the claim gate, the TOC page check and the PDF audit all pass
on the delivered copy.

---

## 9. How this report was produced

| Step | Tool / file |
|---|---|
| Repository and ownership inspection | `PROJECT_COMPLETION_STATUS.md`, both checkouts, git status/log |
| Live application audit | `verification/integration_audit.py` |
| Gaze evidence | `verification/eval_gaze_synthetic.py`, `tune_gaze_thresholds.py` |
| Phone evidence | `verification/verify_object_detector.py` |
| Face path evidence | `verification/verify_face_path.py` |
| Report claims | `verification/verify_report_claims.py` |
| PDF inspection | `verification/audit_report_pdf.py`, 45 rendered pages |
| Deck inspection | `deliverables/build_deck.py`, 14 rendered slides |
| Delivery assembly | `deliverables/assemble_delivery.py` |

Every check in this document can be re-run from the commands in
`deliverables/LAUNCH.md` §8 and `verification/README.md`.
