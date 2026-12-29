# Source register — facts used in the deck

All numbers come from the project's own report and stored evaluation outputs.
No external or generated statistics are used.

| Claim on slide | Value | Source file |
|---|---|---|
| Unit suite | 69/69, camera-free | report Ch. 5 §5.3; `tests/` |
| Scoring checks | 11/11 | evaluation/results/scoring_checks.json (simulate_scoring.py) |
| Avatar scenarios | 13/13 | evaluation/scripts/simulate_avatar.py outputs |
| Synthetic gaze | 0 false direction labels in 7,500 neutral frames | verification/results/gaze_synthetic/ |
| Gaze s1 (4 classes) | 74.1% accuracy, 62.2% macro F1, n=406, CI 69.7–78.2 | evaluation/results/gaze_head_s1_test_port/gaze_metrics.json |
| Gaze coverage | 406/506 = 80.2%; 33 blink predictions | same; derived |
| Head s1 (5 classes) | 19.9% accuracy, 5.3% macro F1, n=513 | evaluation/results/gaze_head_s1_test_port/head_metrics.json |
| s2 cross-session | gaze 19.5% / 5.6%; head 20.0% / 5.8%, n=615 | evaluation/results/gaze_head_s2_canonical/ |
| Phone sealed test | P 1.000, R 0.556, F1 0.714, AP 0.556; 70 images, 36 positive | evaluation/results/phone_presence_test/; report Table 5.5 |
| Phone placement | chest 11/12, ear 8/12, desk 1/12 | report Table 5.5 |
| Runtime (60 s idle/active) | capture 30.02/29.46 fps; analysis 12.92/12.68 fps; CPU 34.22/42.81%; memory 460.20/571.54 MB; object runs 0/57 | report Table 5.6 |
| Avatar renderer | 29.9 fps, 34 draw calls, 40,304 triangles | report Table 5.7 / §5.7 |
| Feedback latency | 2206.5 ms, one sample | report §5.7 |
| Scoring weights/caps/half-lives | see Appendix A3 | `scoring.py` (GROUP_CAPS, event constructors, durations) |
| Avatar thresholds/timing | enter 20/50/80, exit 17/47/77, persistence 3 s / 10 s, cooldown 10 s, min display 8 s | `avatar.py` |
| Sealed manifest hashes | F313B4C0B7EEE924… (1,303 rows); AF563D973635EBDF… (1,616 rows) | evaluation/shared/ manifests, SHA-256 computed |
| Dashboard screenshot | camera suppressed | docs/report/assets/dashboard-cropped.png |
| Avatar renders | neutral, concerned, angry | docs/report/assets/avatar-*.png |
| JMI crest | from report cover | docs/report/assets/jmi-logo.png |

## Generated in the project folder

- Artwork: `presentation/build/make_artwork.py` → `assets/gen-cover.png`, `gen-divider-system.png`, `gen-divider-evidence.png` (programmatic, not AI image generation).
- Charts: `presentation/build/make_charts.py` → `assets/chart-score.png` (from scoring_traces.csv), `chart-fps.png` (runtime table), `chart-confusion.png` (sealed predictions).
- Deck: `presentation/build/build_deck.py` → `out/*.pptx`, rendered/exported with the presentation-art-director scripts.
