# Development Handoff

**To:** Zoya / `amm4r03`
**From:** Zeze
**Date:** 2026-12-08
**Repository:** `Zoyayayaya/intelligent-proctoring-framework` (private)
**Branch:** `main`
**HEAD at handoff:** `1184887 feat(dashboard): combine live feed, avatar and score in monitor panel`
**State:** working tree clean, 31/31 tests passing, server stopped, camera released

This note records where the project actually stands, what was changed most
recently, and what is still open. `README.md` covers setup and
`docs/architecture.md` covers the runtime design; this file is the short
status handoff.

---

## 1. What was done recently

### Dashboard: one monitoring panel

The dashboard is now a single monitoring panel plus a separate detection panel:

- large live MJPEG feed on the left;
- 3D proctor avatar in the top right;
- avatar name/state/message directly below the avatar;
- cheating score directly below the message;
- a full-width detection tab bar below the session banner;
- detection results in a separate right-hand panel that scrolls on its own.

Measured at **1440×900**:

| Element | Size |
| --- | --- |
| Detection tab bar | full width (1358 px), single row |
| Live video | 702 × 531 px |
| 3D avatar card | 250 × 283 px |
| Risk / score panel | 250 × 142 px, content-sized |
| Detection panel | 380 px wide, internal scroll |

Verified that scrolling the detection panel does not move the video, avatar or
score. The page container was widened from 1100 px to 1400 px.

Narrow panes (for example the ~800 px in-app browser) fall back to a 272 × 347
video with a 150 px side column; the tab bar scrolls horizontally when it does
not fit. A "focus video" toggle is not implemented.

### 3D avatar only

- The old 2D avatar was removed completely: `static/avatar/` SVGs, the fallback
  image, related CSS and the `asset` metadata are gone.
- `static/avatar3d/dashboard-avatar.js` is the only avatar renderer.
- If WebGL is unavailable the stage shows an unavailable notice; there is no
  second 2D character.
- The 3D context is disposed on `pagehide`.

Relevant commits:

```text
1184887 feat(dashboard): combine live feed, avatar and score in monitor panel
9bc7ab1 fix(avatar): remove legacy 2D avatar and SVG fallback
9d033f4 fix(dashboard): keep live video and tabs in desktop viewport
```

---

## 2. Open issue: gaze classification (not fixed yet)

This is the main known defect. A person looking normally at the screen is still
classified as looking left/right/down too often, and the confidence value is not
meaningful.

Measured on a live neutral session (215 screen-facing frames):

```text
threshold_x          = 0.10013
effective threshold  = 0.0801   (threshold_x * 0.8)
rel_x std            = 0.0814
neutral frames       = 11 left, 3 right, 14 down
```

### Root causes identified

1. **Threshold is below natural noise.** `calibrate_gaze()` sets
   `threshold_x = max(0.05, std_x)` and `classify_gaze()` then multiplies it by
   `0.8`, so the effective dead zone is smaller than the measured neutral
   spread.
2. **One eye dominates the average.** Raw samples showed one eye at about
   `-1.35` while the other was about `+0.3`; `(left + right) / 2` lets a bad
   landmark pull the result across the threshold.
3. **No temporal hysteresis.** Leaning in/out or blinking can flip a single
   frame straight into a scored event.
4. **Confidence saturates.** `abs(dx / threshold) * 100` is already 100% at the
   first pixel past the threshold, so "confidence" does not distinguish a
   marginal glance from a clear look-away.

### Proposed fix (needs approval before editing `eye_tracker.py`)

- Widen the neutral zone: `threshold_x = max(0.06, std_x * 1.5)` and remove
  the `0.8` sensitivity multiplier.
- Require both-eye agreement for horizontal direction; ignore an eye whose
  `rel_x` is a landmark outlier (for example `|rel_x| > 0.6`) or whose EAR
  indicates a blink.
- Add temporal hysteresis: require N consecutive deviating frames (about 0.5 s)
  to leave `looking_at_screen`, and fewer centered frames to return.
- Replace saturating confidence with a non-saturating score, e.g.
  `50 + 50 * min(1, (|dx| - threshold) / threshold)`, so the value starts at
  50% at the boundary and only reaches 100% on a strong deviation.
- Optionally add a neutral-gaze calibration prompt ("look at the centre of the
  screen") and use median/MAD instead of mean/std for robustness.

### Constraints

- Do **not** change scoring weights or event caps (`scoring.py`).
- Keep head-pose and gaze separation; head orientation must not drive gaze.
- Keep the existing mirroring contract: `app.py` flips frames once for the
  models and once for the MJPEG stream; `EyeTracker` must not flip again.
- Preserve registration, face verification, audio, object detection, scoring
  and avatar behavior.

### Acceptance criteria

- 60 s of normal screen-facing behavior produces **zero** left/right/down
  events.
- A deliberate look left/right is detected within about 0.5 s.
- A one-eye outlier or blink does not flip the horizontal direction.
- Webcam FPS does not regress.
- Existing 31 tests still pass, plus new regression tests for neutral gaze,
  one-eye outliers, mirroring consistency and sustained deviations.

---

## 3. How to pick this up

```powershell
# from a fresh clone
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env        # set FLASK_SECRET_KEY and MONGODB_URI

# optional but recommended for deterministic YOLO weights
.\venv\Scripts\python.exe scripts\download_models.py

# run
.\venv\Scripts\python.exe app.py    # http://localhost:5001
```

Verification before every push:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"
.\venv\Scripts\python.exe -m py_compile app.py avatar.py scoring.py config.py
git diff --check
```

The suite currently reports **31 tests, OK**, and needs no webcam.

### Where the gaze code lives

| File | Purpose |
| --- | --- |
| `eye_tracker.py` | Relative iris position, calibration, `classify_gaze()`, smoothing, metrics |
| `app.py` | Analysis loop, frame mirroring, `/status` gaze snapshot |
| `scoring.py` | Gaze event episodes and caps (do not change weights) |
| `tests/test_eye_gaze.py` | Current gaze regression tests (vertical direction only) |
| `docs/architecture.md` | Data flow and dashboard/avatar notes |

---

## 4. Repository hygiene and limits

- Use `Zoyayayaya/intelligent-proctoring-framework` only.
- Do not use the unrelated `Zoyayayaya/ai-proctor` repository.
- `C:\Users\hp\Desktop\Intelligent-Proctoring-Detection-Framework` is the old
  messy checkout kept only for historical comparison; do not develop there.
- Never commit `.env`, `venv/`, `passport_photos/`, reports, logs, model weights
  or real student data. All of these are already in `.gitignore`.
- The app is single-process by design: one camera, one analysis loop, one
  Gunicorn worker with threads. Multiple workers are unsupported.
- Runtime data is not seeded; MongoDB is required for registration and
  verification.

---

## 5. Outstanding items

| Item | Status |
| --- | --- |
| Gaze accuracy fix in `eye_tracker.py` | Not started; design above, awaiting approval |
| New gaze regression tests | Not started |
| Add `amm4r03` as collaborator with Write access | Not done; requires repository admin |
| Focus-video / fullscreen toggle for narrow panes | Optional, not implemented |
| Live re-measurement after the gaze fix | Not done |

At handoff the server is stopped, port `5001` is closed and the camera is
released. Start a fresh session from `http://localhost:5001/register` when you
need the hardware again.
