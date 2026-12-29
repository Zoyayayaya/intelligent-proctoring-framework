# Outstanding Information and Experiments

This file is the actionable companion to the first draft. Everything here is a
placeholder or an unmeasured claim in `Intelligent-Proctoring-Technical-Report.docx`.

## 1. Identity and front matter

| Item | Placeholder used | Action |
|---|---|---|
| Institution | `[Institution Name]` | Insert registered name |
| Department | `[Department of Computer Science and Engineering]` | Confirm exact department |
| Degree | `[Degree Programme]` | Insert degree and branch |
| Candidate | `Zoya [Surname]` | Insert full name |
| Roll number | `[Roll / Registration Number]` | Insert number |
| Supervisor | `[Supervisor Name]` | Insert name and designation |
| Examiner | `[External Examiner]` | Insert at submission |
| Certificate / declaration | Unsigned text | Print on letterhead, obtain signatures |
| Date on cover | 9 December 2026 | Update on submission |

## 2. Screenshots still required

The report contains the dashboard and the three avatar expressions. These are
optional additions:

1. Registration form with a test account (no real face).
2. A verified session with a non-zero risk score (simulated events are fine).
3. The tab-warning modal and the terminated state.
4. The generated PDF report page.

Capture them with the camera feed suppressed, as in Figure 7.1.

## 3. Detector evaluation (highest priority)

No accuracy metric in Chapter 8 or Appendix D is filled. Each requires a
labelled manifest described in Appendix C.

**Update:** gaze, head and phone now have preliminary single-participant results
in Section 8.6 and `evaluation/results/PRELIMINARY_RESULTS.md`. The table below
records what a full, participant-disjoint evaluation still requires.

| Metric | Experiment | Minimum data |
|---|---|---|
| Gaze accuracy / macro F1 / confusion | Participant-disjoint cue protocol | 15-20 participants, 5 classes, 5 s each |
| Head accuracy / macro F1 / confusion | Same protocol, head classes | As above |
| Head angular MAE / RMSE | Gimbal or ArUco reference angles | 0, ±10, ±20 degrees per axis |
| Face FAR / FRR / EER / ROC-AUC | Identity-disjoint genuine and impostor pairs | 30 identities, 3 clips each |
| Phone precision / recall / F1 / mAP@0.5 | Bounding-box annotation | 300 positive, 200 negative frames |
| Audio WER / CER | Read known passages | 15 speakers, transcripts |
| Event false alarms vs cheating | Independent cheating ground truth | Scripted or observed sessions |

Speech collection was deferred for this iteration; the WER/CER row therefore
remains unmeasured, and the audio evaluation script is not run.

Run:

```powershell
& $py evaluation\scripts\eval_gaze_head.py --annotations <gaze_head.csv>
& $py evaluation\scripts\eval_face.py --pairs <face_pairs.csv>
& $py evaluation\scripts\eval_object.py --annotations <phone_boxes.csv>
& $py evaluation\scripts\eval_audio.py --manifest <audio.csv>
```

## 4. Implementation work before any real deployment

1. **Liveness / presentation-attack detection.** Currently a photograph or
   replay can pass verification.
2. **Normalise the face similarity scale.** Some branches return 0-1 and the
   successful branch returns 0-100; the 60/70 checks assume 0-100.
3. **Validate and fix head left/right sign conventions** against labelled
   trials. The code and comments currently disagree.
4. **Add temporal hysteresis before event creation.** The score has duration
   weighting, but a single misclassified frame can still start an episode.
5. **Authentication and TLS.** The local MongoDB instance is unauthenticated.
6. **Retention and consent records.** No automatic deletion or consent log.
7. **Multi-session isolation.** One process serves one active session.
8. **Apply the duration filter in the PDF report.** The control currently has no
   effect on the data.
9. **Add scoring and API unit tests.** The suite covers avatar, gaze helpers and
   head metrics only.

## 5. Open decisions

- Confirm the primary visual reference: the 31-page report or the Khalik paper.
  The draft uses Times New Roman body text and the approved monochrome palette.
- Confirm whether the core page target (30 pages) or the overall target
  (35-40 pages) is the binding constraint. The current draft is 45 pages:
  11 front matter, 30 pages of chapters and references, 4 appendices.
- Decide whether the withdrawn AutoOEP preprint should remain in the literature
  review. It is currently marked as withdrawn and its numbers are not treated as
  evidence.

## 6. Final QA checklist

- [ ] Replace every `[placeholder]` in the front matter.
- [ ] Update the Word table of contents (select it, press F9).
- [ ] Check that all figures and tables are cited in the text.
- [ ] Re-run the evaluation scripts after adding data and replace Appendix D.
- [ ] Re-check every reference against its DOI at submission.
- [ ] Export the final PDF from Word for consistent pagination.
