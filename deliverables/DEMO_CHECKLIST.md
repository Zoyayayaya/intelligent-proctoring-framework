# Presentation demonstration checklist

Use this on the presentation machine. The timings assume the verified build
(44 unit tests, 33/33 integration checks).

## 30 minutes before

- [ ] MongoDB service is running (`Get-Service MongoDB` or `mongod --version`).
- [ ] **Camera is not privacy-blocked.** Open the app and look at the video
      panel: if it shows a dark frame with a crossed-out camera icon, Windows is
      blocking the camera. Fix it in Settings → Privacy & security → Camera
      (allow desktop apps) or release the physical privacy shutter/key
      (commonly Fn+F4, F8 or a slider above the screen). A blocked camera
      delivers a placeholder image, so every detector reports "No Face".
- [ ] No other application is using the webcam (Teams, Zoom, browser tabs).
- [ ] Only **one** `python app.py` is running; port 5001 is free before launch.
- [ ] `yolov4-tiny.weights`, `yolov4-tiny.cfg`, `coco_names.txt` are present.
- [ ] Launch the app and open `http://127.0.0.1:5001/register`.
- [ ] Run `python -m unittest discover -s tests -p "test_*.py"` → 44 OK.
- [ ] Start a session once and confirm identity verifies in ~6–8 s.
- [ ] Check `/perf_metrics` shows analysis ≈ 12–15 fps and capture ≈ 30 fps.
- [ ] Open the deck and the PDF report in advance (no live building).

## Demo sequence (8–10 minutes)

1. **Registration page** — show the existing student list and the registration
   form. Mention the 128-D encoding stored in MongoDB. (1 min)
2. **Start session** — the avatar shows *Identity check* with a muted style; no
   accusation. Verification completes in ~6–8 s. (1 min)
3. **Normal behaviour** — point at the score staying at 0 and the avatar
   "All good". Explain that a face looking at the screen does not score. (1 min)
4. **Look away** — turn the head/look aside steadily. Gaze rises after ~2 s and
   reaches 15 points at 10 s; the avatar switches to alert/concerned with a
   specific message. (2 min)
5. **Phone** — hold a phone clearly in frame. YOLO scans once per second; the
   object group ramps to 45 points over ~5 s and the avatar says
   "Please put your phone away." (2 min)
6. **Tab switch** — switch tabs twice; the context group adds 10 then 20 points
   and the avatar asks the candidate to return to the examination tab. (1 min)
7. **End session** — show the PDF session report (`/generate_report`) and the
   released camera. (1 min)

## Recovery if something fails

| Failure | What to say / do |
|---|---|
| Camera busy | Close the other app, press End Session, restart the app. |
| Verification slow | Face the camera, remove glasses glare, keep still. The gate is 20 s. |
| Gaze does not trigger | Deliberately look to the side for 2–3 s (not a glance); 8 px ≈ 0.5 s. |
| Phone missed | Hold it fully visible at chest height; lower `IPF_OBJECT_INTERVAL` to 0.5 and restart. |
| Server unresponsive | Check you used `127.0.0.1`, not `localhost`. |
| Complete failure | Show the recorded results: `deliverables/evaluation/` figures and `FINAL_VERIFICATION_REPORT.md`. |

## Numbers to have ready

- 44/44 unit tests, 33/33 integration checks.
- Capture 30 fps, analysis 12.7–12.9 fps, CPU 34 % idle / 43 % active, RSS 460–572 MB.
- YOLO 97–125 ms per run at 1 s cadence; face check ~519 ms.
- Gaze synthetic neutral hold: 0 false labels in 7,500 frames; 8 px detected in 0.46 s.
- Avatar renderer 29.9 fps, 34 draw calls, 40,304 triangles; feedback 2.2 s end to end.
- Scoring 11/11 checks, avatar 13/13 checks.

## Questions to expect

- *"How accurate is it?"* — Detector accuracy is not measured; no labelled
  corpus. Gaze has synthetic validation only. Do not quote an accuracy figure.
- *"Why 45 points for a phone?"* — A design choice, documented and inspectable,
  not a calibrated probability.
- *"Can a student cheat it?"* — Yes: no liveness/anti-spoofing. State it as the
  first limitation and the next step.
