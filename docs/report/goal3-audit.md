# Goal 3 — Technical Audit of the Implemented System

**Status:** code-level audit complete. No values are invented; every threshold
below is read from the repository at `main` / `536b613`.
**Scope:** face verification, eye gaze, head pose, object detection, audio,
speech recognition, event generation, risk scoring and avatar feedback.

---

## 1. Technical implementation matrix

| Component | Model / algorithm | Library | Input | Output | Confidence | Primary thresholds |
|---|---|---|---|---|---|---|
| Face detection | HOG + linear SVM, frontal-face detector | dlib | BGR/RGB frame | Face rectangles, count | None exposed | `upsample=0`, detection scale 1.0 |
| Face verification | 128-D ResNet descriptor + Euclidean distance | `face_recognition` / dlib | Frame + enrolled encoding | Match, status text, confidence | `1 − d` (similarity, not probability) | `d ≤ 0.5`; 10 samples; 5 consecutive; 30 s library window; 20 s app timeout |
| Eye gaze | Iris landmarks + eye-corner/eyelid normalisation | MediaPipe FaceMesh, NumPy | RGB frame / shared landmarks | Gaze code, status string, metrics | Ratio of deviation to threshold | Dynamic `T_x`, `T_y`; `T_x,eff = 0.8 T_x`; blink EAR < 0.15 |
| Head pose | Landmark-derived face axes and normal vector | MediaPipe FaceMesh, NumPy | Shared landmarks | Roll, pitch, yaw, direction code, status | Ratio of angular deviation to threshold | Dynamic roll 6–15°, pitch 6–15°, yaw 8–20°; slight = 0.5× |
| Object detection | YOLOv4-tiny, COCO, OpenCV DNN | OpenCV DNN | 416×416 blob | Phone boxes and class scores | YOLO class score | Score > 0.45; NMS IoU 0.4; class 67 only |
| Audio capture | PyAudio stream + energy-based listening | PyAudio, SpeechRecognition | 16 kHz mono PCM | Speech segments, metrics | Energy threshold only | Initial 200; dynamic ratio 1.5; 50–2000 clamp |
| Speech recognition | Google Web Speech; Sphinx fallback | SpeechRecognition | Audio segment | Transcript, words, sentences | None exposed | Timeout 3 s; phrase limit 8 s |
| Event generation | Snapshot flags → episodes | `scoring.py` | `/status`-style snapshot | Event episodes | Forced 1.0 for all scored events | See §7 |
| Risk scoring | Duration-weighted episodes, decay, caps, EMA | `scoring.py` | Events per second | 0–100 score, category, contributions | Event confidence (currently 1.0) | Group caps 45/25/45/30; α = 0.5 |
| Avatar | Rule-based state machine | `avatar.py` | Risk snapshot + monitoring | State, label, message, tone | Not probabilistic | 20/50/80 entry; 17/47/77 exit |

---

## 2. Face detection and verification

### 2.1 Pipeline

1. `face_verifier.preprocess_image(frame, input_bgr=True)` converts BGR to RGB,
   resizes if needed and returns an RGB image.
2. `get_best_face_encoding()` runs HOG face detection at
   `number_of_times_to_upsample=0` and a detection scale of 1.0, then encodes the
   largest/first usable face with dlib’s 128-D ResNet model.
3. The live encoding is compared with the enrolled encoding loaded from MongoDB
   (cached in memory).
4. `verify_face()` keeps the last 10 attempts in a 30 s window. A match requires
   the mean of the last 10 similarities to be at least 0.5 and five consecutive
   successful checks.
5. The app runs verification every 1.5 s while in verification mode, counts faces
   every 5 s, and applies a 20 s verification timeout with a 70% fallback.

### 2.2 Mathematical formulation

For query image \(I_q\) and enrolled image \(I_e\):

\[
\mathbf{f}_q = F(I_q), \qquad \mathbf{f}_e = F(I_e), \qquad
d = \lVert \mathbf{f}_q - \mathbf{f}_e \rVert_2
\]

\[
c = 1 - d
\]

where \(\mathbf{f}\in\mathbb{R}^{128}\), \(d\) is the Euclidean descriptor
distance and \(c\) is a **similarity score**, not a calibrated probability.
The averaged score over the last \(n=10\) attempts is

\[
\bar{c} = \frac{1}{n}\sum_{k=1}^{n} c_k
\]

and a successful verification requires \(\bar{c}\ge 0.5\) and five consecutive
successes. The successful branch returns \(\bar{c}\times100\), while incomplete
branches return \(c\) on a 0–1 scale. This mixed-scale return is a known defect:
`app.py` later compares `confidence < 60` and `max_confidence >= 70`, so a
0–100 value such as 90 passes immediately while a 0–1 value such as 0.9 fails
the 70-point fallback.

### 2.3 Thresholds and conditions

| Parameter | Value | Source |
|---|---|---|
| Descriptor length | 128 | dlib / `face_recognition` |
| HOG upsample | 0 | `config.FACE_DETECT_UPSAMPLE` |
| Detection scale | 1.0 | `config.FACE_DETECT_SCALE` |
| Minimum similarity | 0.5 | `min_confidence_threshold` |
| Live samples required | 10 | `live_samples_required` |
| Consecutive matches | 5 | `consecutive_matches_required` |
| Library window | 30 s | `verification_window` |
| App verification timeout | 20 s | `current_session['verification_timeout']` |
| Timeout fallback | max confidence ≥ 70% | `app.py` |
| Face count cadence | 5 s, scale 0.5 | `face_verification_thread` |

### 2.4 Limitations

- The similarity is uncalibrated; no ROC/EER or identity-disjoint threshold
  study exists.
- Single encoding per check is noisier than a multi-crop average.
- HOG at upsample 0 can miss small or distant faces.
- Mixed 0–1 / 0–100 confidence scales make the app’s 60/70 checks unreliable.
- No liveness or presentation-attack detection: a printed photo or replay can be
  enrolled or verified.
- Post-verification monitoring is disabled by default.
- MongoDB is unauthenticated in the default local configuration.

---

## 3. Eye-gaze estimation

### 3.1 Pipeline

1. MediaPipe FaceMesh with `refine_landmarks=True` supplies 16 eye-contour
   landmarks and five iris landmarks per eye.
2. Eye corners, eyelid extremes and eye centre are computed.
3. Iris offset is normalised by eye width and height.
4. A weighted moving average smooths each eye independently.
5. Both eyes are averaged and compared with the calibrated neutral reference.
6. The direction is classified and a confidence string is produced.
7. During the first 60 valid frames, samples are collected and calibration is
   solved; classification begins only after calibration completes.

### 3.2 Iris normalisation

Let the iris centre be \((x_i,y_i)\), the eye bounding box width
\(w=\max(x)-\min(x)\), the eye centre \((x_c,y_c)\), and the eyelid-based height
\(h=y_{\text{bottom 20\%}}-y_{\text{top 20\%}}\). The implementation uses

\[
r_x = 2.5\,\frac{x_i-x_c}{w}, \qquad
r_y = 2.0\,\frac{y_i-y_c}{h}
\]

The factors 2.5 and 2.0 amplify horizontal and vertical displacement; they are
fixed heuristics, not learned parameters.

### 3.3 Smoothing

For a history of \(n\le 8\) samples, weights are

\[
w_k = \frac{\lambda_k}{\sum_{j=1}^{n}\lambda_j}, \qquad
\lambda_k \in \operatorname{linspace}(0.5,1.0,n)
\]

and the smoothed value is \(\bar r = \sum_k w_k r_k\). Smoothing is applied per
eye before the two eyes are averaged.

### 3.4 Calibration

From 60 samples, the code removes values farther than two standard deviations
from the median, then computes

\[
\bar r_x = \operatorname{mean}(r_x^{\text{filtered}}), \qquad
\bar r_y = \operatorname{mean}(r_y^{\text{filtered}})
\]

\[
T_x = \max(0.05,\ \sigma_x), \qquad
T_y = \max(0.10,\ 1.1\sigma_y)
\]

where \(T_x,T_y\) are the neutral-zone half-widths. A separate vertical-range
variable is computed but both branches of the `if` return the same multipliers,
so the adaptive branch is currently dead code.

### 3.5 Classification

Let \(d_x = \bar r_x - \bar r_x^{\text{ref}}\),
\(d_y = \bar r_y - \bar r_y^{\text{ref}}\), and
\(T_{x,\text{eff}} = 0.8T_x\). The decision order is

\[
\begin{aligned}
d_y < -0.9T_y &\Rightarrow \text{looking\_up}\\
d_y > 1.0T_y &\Rightarrow \text{looking\_down}\\
d_x < -T_{x,\text{eff}} &\Rightarrow \text{looking\_left}\\
d_x > T_{x,\text{eff}} &\Rightarrow \text{looking\_right}\\
\text{otherwise} &\Rightarrow \text{looking\_at\_screen}
\end{aligned}
\]

Confidence for an off-screen label is

\[
C = \min\left(100,\ \left\lfloor 100\frac{|d|}{T}\right\rfloor\right)
\]

and on-screen confidence is

\[
C_{\text{screen}} = 100 - 100\max\left(
\frac{|d_x|}{T_x},\
\frac{|d_y|}{0.9T_y}\ \text{or}\ \frac{|d_y|}{1.0T_y}
\right)
\]

This is a threshold-relative heuristic, not a model probability. It reaches 100%
as soon as the deviation crosses the threshold.

### 3.6 Blink handling

Eye aspect ratio is

\[
\mathrm{EAR} = \frac{v_1+v_2}{2h}
\]

and a frame is labelled `blinking` when either eye has EAR < 0.15. Gaze is not
classified during a blink.

### 3.7 Event condition

`app.py` sets `gaze_away = True` when the gaze code is any of `looking_up`,
`looking_down`, `looking_left`, `looking_right`. Blinks and `looking_at_screen`
do not create a gaze event.

### 3.8 Limitations

- The two eyes are averaged without outlier rejection; one bad iris landmark can
  dominate the result.
- Calibration uses mean/standard deviation and produces a dead zone smaller than
  the measured neutral spread; live testing found 11 left, 3 right and 14 down
  labels in 215 neutral frames (`docs/handoff.md`).
- There is no temporal hysteresis before an event is scored; a single deviating
  frame can start an episode.
- Confidence saturates at the threshold.
- The calibration prompt is automatic; the student is not asked to look at a
  target.
- Gaze labels are not calibrated against angular ground truth.

---

## 4. Head-pose estimation

### 4.1 Pipeline

1. FaceMesh landmarks are converted to pixel coordinates using image width and
   height; the z coordinate remains MediaPipe-normalised.
2. Eye centres, face centre, horizontal axis and vertical axis are computed.
3. The face normal is the cross product of the horizontal and vertical axes.
4. Roll, pitch and yaw are derived from those vectors.
5. Angles are smoothed over ten samples.
6. The first 90 frames are used for calibration.
7. Direction is classified by comparing deviations with dynamic thresholds.

This is **landmark-vector geometry**, not `solvePnP`, although the README and the
reference paper describe a PnP approach.

### 4.2 Equations

Let the left and right eye centres be \(E_L,E_R\), the forehead and chin
\(F,C\), and the nose tip \(N\). Define

\[
\mathbf{h} = \frac{E_R-E_L}{\lVert E_R-E_L\rVert}, \qquad
\mathbf{v} = \frac{C-F}{\lVert C-F\rVert}, \qquad
\mathbf{n} = \frac{\mathbf{h}\times\mathbf{v}}{\lVert\mathbf{h}\times\mathbf{v}\rVert}
\]

Then

\[
\text{roll} = \deg\left(\arctan_2(h_y,h_x)\right)
\]

\[
\text{pitch} = \deg\left(\arcsin(n_y)\right)
\]

\[
\text{yaw} = -\deg\left(\arctan_2(n_x,n_z)\right)
\]

The gaze vector is \(\mathbf{g}=(N-\bar{P})/\lVert N-\bar{P}\rVert\) with
\(\bar P\) the mean of nose tip, chin and both eye centres; its x component is
negated to compensate for the mirror flip.

### 4.3 Calibration and smoothing

Calibration uses the median and median absolute deviation (MAD):

\[
\mathrm{MAD}_a = \operatorname{median}(|a_i-\operatorname{median}(a)|)
\]

Samples with \(|a_i-\operatorname{median}(a)|\ge 2.5\,\mathrm{MAD}_a\) are
discarded; the reference is the mean of the inliers. Thresholds are

\[
T_{\text{roll}} = \operatorname{clip}(2\sigma_{\text{roll}},6,15)
\]

\[
T_{\text{pitch}} = \operatorname{clip}(2\sigma_{\text{pitch}},6,15)
\]

\[
T_{\text{yaw}} = \operatorname{clip}(2\sigma_{\text{yaw}},8,20)
\]

and the slight-movement thresholds are
\(\max(3,0.5T_{\text{roll}})\), \(\max(3,0.5T_{\text{pitch}})\) and
\(\max(4,0.5T_{\text{yaw}})\).

Smoothing uses the same `linspace(0.5,1.0)` weighted average as gaze, applied
once at least five samples exist.

### 4.4 Direction classification

The classifier tests, in order: significant pitch, significant yaw, slight yaw,
slight pitch, significant roll, slight roll, then straight. A significant axis
requires both an angle threshold and dominance over the competing axis
(0.8 factor for significant, 0.7 for slight). Confidence is

\[
C = \min\left(100,\ \left\lfloor 100\max\left(
\frac{|\Delta a|}{T_a},\ |\text{component}|\times3\ \text{or}\ 4
\right)\right\rfloor\right)
\]

Straight confidence uses

\[
C_{\text{straight}} = 100\left(1-\max\left(
\frac{|\Delta\text{roll}|}{T_r},
\frac{|\Delta\text{pitch}|}{T_p},
\frac{|\Delta\text{yaw}|}{T_y},
\frac{\sqrt{g_x^2+g_y^2}}{0.3}
\right)\right)
\]

clipped to 0–100.

### 4.5 Event condition

`head_away` is true for `looking_up`, `looking_down`, `looking_left`,
`looking_right`, `head_tilted_left` and `head_tilted_right`. The `slight_*` and
`slight_movement` codes are displayed but **not scored**.

### 4.6 Limitations and flagged defects

- `yaw_diff < 0` returns the code `looking_right` with the string “Head Right”;
  `yaw_diff > 0` returns `looking_left` with “Head Left”. The sign is the
  opposite of the intuitive mirrored-frame interpretation and must be verified
  against labelled left/right trials.
- Roll has the same inversion pattern: `roll_diff < 0` returns
  `head_tilted_Left` while the comment says “tilted right”.
- If the MAD is zero, the inlier filter can produce an empty list and
  `np.mean([])` produces `nan`; there is no guard.
- The classifier is heuristic, not a trained pose regressor; no angular MAE has
  been measured.
- Head pose and gaze are independent; a straight head does not override a
  deviating gaze.

---

## 5. Object detection

### 5.1 Pipeline

1. Frame → 416×416 blob, scale 1/255, RGB swap, no crop.
2. YOLOv4-tiny forward pass produces class scores and box offsets.
3. For each detection, the class with the highest score is selected; detections
   with score ≤ 0.45 are discarded.
4. Boxes are converted from normalised centre/width/height to pixel coordinates.
5. Non-maximum suppression suppresses boxes with IoU > 0.4.
6. Only COCO class 67 (`cell phone`) is retained; all other classes are dropped.
7. The object worker runs approximately once per second and stores recent
   detections.

### 5.2 Equations

For a detection with normalised centre \((c_x,c_y)\), width \(w\), height \(h\)
and image size \(W\times H\):

\[
\text{box} = \left(c_xW-\frac{wW}{2},\ c_yH-\frac{hH}{2},\ wW,\ hH\right)
\]

The retained score is \(s=\max_k p_k\), the largest class score. NMS keeps the
highest-scoring box and suppresses a lower box \(B\) when

\[
\mathrm{IoU}(A,B)=\frac{|A\cap B|}{|A\cup B|}>0.4
\]

The score \(s\) is a model confidence, not a calibrated probability.

### 5.3 Event condition

`phone_visible` is true if any current detection has object `cell phone`.
Scoring treats it as a continuous event of weight 45, minimum duration 1 s, full
duration 5 s, hold 2 s and half-life 45 s. The detector confidence is stored in
the snapshot but **not propagated** into the score; `_risk_snapshot` computes
`phone_confidence` and `scoring.py` ignores it.

### 5.4 Limitations

- Only phones are scored; other COCO classes are discarded even though the model
  can detect them.
- No mAP, precision, recall or IoU evaluation exists in the repository.
- A phone appearing and disappearing within the 1 s cadence can be missed.
- The optional motion gate is off by default and can miss slowly introduced
  objects.
- No temporal association or tracking; each frame is independent.

---

## 6. Audio monitoring and speech recognition

### 6.1 Pipeline

1. PyAudio opens a 16 kHz, mono, 16-bit stream with 1024-sample chunks.
2. `SpeechRecognition.Recognizer.listen()` waits up to 3 s for a phrase and
   limits a phrase to 8 s.
3. Ambient noise is re-estimated periodically with a 0.3 s calibration and the
   energy threshold is clamped to 50–2000.
4. Audio is sent to Google Web Speech; on `RequestError` the code falls back to
   Sphinx.
5. Transcripts are split into words, counted, timed and displayed.

### 6.2 Features and thresholds

| Parameter | Value |
|---|---|
| Sample rate | 16,000 Hz |
| Channels | 1 |
| Sample format | 16-bit PCM |
| Chunk | 1,024 |
| Initial energy threshold | 200 |
| Dynamic energy adjustment | 1.5 |
| Pause threshold | 0.5 s |
| Phrase threshold | 0.3 s |
| Non-speaking duration | 0.3 s |
| Listen timeout | 3 s |
| Phrase limit | 8 s |
| Noise-level metric | Current energy threshold |
| Speech frequency | detections / elapsed seconds |

No acoustic confidence, pitch, MFCC, voice-stress or speaker-identification
model is implemented. Speech is intentionally not scored.

### 6.3 Limitations

- Recognition depends on network access to Google; Sphinx fallback is less
  accurate.
- Transcript errors propagate into word/sentence metrics.
- `background_noise_level` is an energy threshold, not a calibrated dB SPL.
- No labelled audio evaluation exists.
- Audio is recorded and transcribed, which raises consent and retention issues.

---

## 7. Suspicious-event generation and aggregation

`_risk_snapshot()` builds one dictionary per second:

| Snapshot field | Source | Condition |
|---|---|---|
| `verification_status` | session | `Verified`, `Failed`, `None` |
| `verification_elapsed` | session start time | seconds since verification began |
| `face_count` | face worker | dlib count, updated every 5 s |
| `no_face` | eye or head code | `gaze_code == no_face` or `head_code == no_face` |
| `gaze_away` | eye code | up/down/left/right |
| `head_away` | head code | up/down/left/right or head tilt |
| `phone_visible` | object detector | any `cell phone` detection |

The snapshot is reconciled once per second in the analysis loop and again by
`/status` if the last risk update is older than 2 s.

### 7.1 Continuous episodes

For a continuous event, the episode starts when the signal becomes present and
is retained while present. Its points are

\[
p(t) = w \cdot f(\Delta t) \cdot c
\]

with

\[
f(\Delta t)=
\begin{cases}
0, & \Delta t \le t_{\min}\\
1, & t_{\text{full}}\le t_{\min}\\
\operatorname{clip}\left(\frac{\Delta t-t_{\min}}{t_{\text{full}}-t_{\min}},0,1\right), & \text{otherwise}
\end{cases}
\]

where \(\Delta t=t-t_{\text{start}}\), \(w\) is the event weight, \(c\) is the
event confidence (forced to 1.0 for all scored events) and \(t_{\min}\),
\(t_{\text{full}}\) control how quickly the event reaches full weight. When the
signal disappears, the episode is marked inactive after the hold time but its
points continue to decay and remain in the group sum until they fall below the
retention threshold.

### 7.2 Pulse episodes

Tab switches and identity failures create a pulse:

\[
p_0 = w \cdot c, \qquad p(t)=p_0 e^{-\ln(2)(t-t_0)/T_{1/2}}
\]

A pulse starts inactive but contributes its points immediately.

### 7.3 Event table

| Event | Group | Weight | Type | Min / full | Half-life | Hold |
|---|---|---:|---|---:|---:|---:|
| `identity_failure` | identity | 35 | pulse | — | 120 s | — |
| `multiple_faces` | identity | 30 | continuous | 1 / 5 s | 60 s | 2 s |
| `face_absent` | identity | 15 | continuous | 5 / 15 s | 120 s | 2 s |
| `gaze_away` | attention | 15 | continuous | 2 / 10 s | 30 s | 2 s |
| `head_away` | attention | 10 | continuous | 2 / 10 s | 30 s | 2 s |
| `phone` | objects | 45 | continuous | 1 / 5 s | 45 s | 2 s |
| `tab_switch` | context | 10 / 20 / 30 | pulse | — | 300 s | — |

Identity failure requires two consecutive `Failed` statuses and at least 120 s
since the previous identity pulse. Tab points are applied once per switch, in the
order 10, 20, 30; the third switch also terminates the browser session.

---

## 8. Cheating-risk scoring

### 8.1 Equations

Each episode decays independently:

\[
p_i(t)=p_i(t_0)\,e^{-\ln(2)(t-t_0)/T_{1/2,i}}
\]

Group scores are capped and summed:

\[
G_g = \min\left(C_g,\ \sum_{i\in g} p_i\right)
\]

\[
R = \min\left(100,\ \sum_{g\in\{\text{identity, attention, objects, context}\}} G_g\right)
\]

The displayed score is EMA-smoothed:

\[
S_t = \alpha R_t + (1-\alpha)S_{t-1}, \qquad \alpha=0.5
\]

with \(S_0=R_0\). The peak is \(\max_t R_t\). Categories are

| Score | Category |
|---:|---|
| 0–19 | Normal |
| 20–39 | Low |
| 40–59 | Moderate |
| 60–79 | High |
| 80–100 | Critical |

Group caps are identity 45, attention 25, objects 45 and context 30.

### 8.2 Identity gate

No behavioural score is reported until the verifier returns `Verified`. If 20 s
elapse without verification, `identity_failed` becomes true and the UI shows
“Human review required; no behavioural score is reported.” This is a product
safety decision, not a probability.

### 8.3 Worked example

Assume verification has completed and the following events are present at
\(t=10\) s:

- gaze away since \(t=0\): \(w=15\), \(t_{\min}=2\), \(t_{\text{full}}=10\);
- head away since \(t=0\): \(w=10\), \(t_{\min}=2\), \(t_{\text{full}}=10\);
- phone since \(t=8\): \(w=45\), \(t_{\min}=1\), \(t_{\text{full}}=5\).

Then

\[
p_{\text{gaze}}=15\cdot1\cdot1=15
\]

\[
p_{\text{head}}=10\cdot1\cdot1=10
\]

\[
f_{\text{phone}}=\frac{2-1}{5-1}=0.25,\qquad
p_{\text{phone}}=45\cdot0.25=11.25
\]

\[
G_{\text{attention}}=\min(25,15+10)=25
\]

\[
G_{\text{objects}}=\min(45,11.25)=11.25
\]

\[
R=\min(100,0+25+11.25+0)=36.25
\]

If this is the first score, \(S=36.25\), displayed as 36 and classified **Low**.
If the previous smoothed score was 10, then
\(S=0.5(36.25)+0.5(10)=23.1\), also **Low**.

After the gaze event ends, its points decay with a 30 s half-life:
after 30 s, \(p=15\cdot0.5=7.5\); after 60 s, \(p=3.75\). The episode is marked
inactive after the 2 s hold, but its decaying points still contribute to the
group sum until they fall below the retention threshold. This distinction
between “active” (used for avatar messages) and “still decaying” (used for the
score) is easy to misread.

### 8.4 Limitations

- Every scored event uses confidence 1.0; the gaze/head status confidence and
  phone model score are not propagated.
- A single event can be started by a brief misclassification; there is no
  temporal hysteresis at the detector-to-event boundary.
- Category boundaries and weights are product decisions, not empirically
  calibrated risk probabilities.
- `history` is in memory only; the last 20 points are returned by `/status`, and
  no durable event log exists.
- The score is explicitly **not** a probability of cheating.

---

## 9. Avatar state selection and feedback

### 9.1 State machine

The avatar is a presentation layer. It consumes `risk.score`, the identity flags
and active contributions. It never computes risk.

| State | Score entry | Score exit | Label | Expression | Card colour |
|---|---:|---:|---|---|---|
| `neutral` | < 20 | ≥ 17 to leave alert | All good | neutral | green |
| `alert` | ≥ 20 | < 17 | Please stay focused | concerned | amber |
| `warning` | ≥ 50 | < 47 | Please follow the guidelines | angry | red |
| `critical` | ≥ 80 | < 77 | Please correct your behaviour | angry | red |
| monitoring | camera off / pending / failed | — | Identity check or Monitoring paused | neutral | gray |

Entry is immediate. Downgrades require persistence: 3 s for alert/warning and
10 s to return to neutral. This prevents flicker on score boundaries.

### 9.2 Message priority

Only contributions with `active == true` are considered.

| Priority | Condition | Message |
|---:|---|---|
| 100 | `phone` | Please put your phone away. |
| 90 | at least two of gaze, head, tab | Please maintain an appropriate examination posture and keep your attention on the screen. |
| 80 | `gaze_away` in warning/critical | Please return your attention to the examination. |
| 80 | `gaze_away` otherwise | Please look towards your screen. |
| 70 | `head_away` | Please keep your attention on the examination. |
| 60 | `tab_switch` | Please remain on the examination tab. |
| 50 | `multiple_faces` | Please make sure only the registered student is visible. |
| 40 | `face_absent` | Please keep your face clearly visible to the camera. |
| 35 | `identity_failure` | Please keep your face clearly visible so identity verification can continue. |
| 10 | critical fallback | Repeated unusual activity has been noticed. Please follow the examination guidelines. |
| 10 | warning fallback | Please continue to follow the examination guidelines. |
| 0 | neutral | empty bubble |

### 9.3 Timing constants

| Constant | Value | Effect |
|---|---:|---|
| `MESSAGE_COOLDOWN` | 10 s | A message cannot replace a higher-priority message within 10 s |
| `MIN_MESSAGE_DISPLAY` | 8 s | A bubble stays visible for at least 8 s |
| `DOWNGRADE_PERSISTENCE` | 3 s | Warning/alert must stay lower for 3 s before downgrade |
| `NEUTRAL_RECOVERY` | 10 s | Neutral requires 10 s of low score |
| Risk update | 1 s | Analysis loop |
| `/status` poll | 1.5 s | Browser |
| Worst-case feedback delay | ~2.5 s + render | 1 s update + 1.5 s poll |

### 9.4 Scoring effect

The avatar has **no scoring effect**. It does not add, remove or modify points.
`avatar.py` reads the risk snapshot and writes presentation fields only. The 3D
adapter maps four server states to three expressions; `warning` and `critical`
share the angry face but keep distinct labels and messages.

### 9.5 Limitations

- No avatar event log or measured response-time instrumentation exists.
- The message is rule-based, not generated or emotionally inferred.
- The avatar can only be as correct as the upstream score and event flags.
- `warning` and `critical` are visually identical in the 3D face.
- No user study has tested whether the feedback improves behaviour.

---

## 10. Implementation gaps and missing instrumentation

| Gap | Consequence | Evidence |
|---|---|---|
| No labelled dataset or annotation files | Accuracy, ROC, AUC, mAP cannot be reported | repository contains no dataset |
| No calibration/probability layer | Scores are heuristic, not probabilities | `scoring.py` comments and formulas |
| Detector confidence not propagated | Weight 15/10/45 is independent of certainty | `scoring.py` uses `confidence=1.0` |
| Gaze neutral-zone misclassification | False attention events | `docs/handoff.md` live measurement |
| Head left/right sign ambiguity | Direction labels may be inverted | `head_detector.py` lines 303–308, 330–335 |
| Face confidence mixed scales | App thresholds 60/70 are unreliable | `faceverifier.py`, `app.py` |
| No persistent event log | Cannot reconstruct a session or audit scoring | only in-memory `history` and CSV exports |
| No avatar latency metric | Cannot substantiate feedback-latency claims | no timestamps in avatar snapshot |
| No scoring unit tests | Regressions in weights/caps are undetected | `tests/` has avatar, gaze, head only |
| Audio transcripts not scored | Audio cannot affect risk | `scoring.py` docstring |
| Phone-only object scoring | Other objects are ignored | `object_detector.py` class filter |
| PDF duration parameter ignored | Report title says “last N minutes” but data is not filtered | `app.py` `generate_report` |
| Requirements file bloated | Slow, fragile installation | `requirements.txt` includes unused frameworks |
| No liveness detection | Replay/photo spoof possible | no anti-spoof module |
| No multi-user isolation | One process serves one active session | global `current_session` |
| No model/dataset version pinning | Results are not reproducible across environments | no model hashes or dataset manifest |

---

## 11. Verification evidence

```text
python -m unittest discover -s tests -p "test_*.py" -v
Ran 31 tests in 0.007s
OK

python -m py_compile app.py avatar.py scoring.py config.py eye_tracker.py \
  head_detector.py faceverifier.py object_detector.py audio_detector.py frame_capture.py
(exit 0)
```

All thresholds and equations above were read directly from the source files
listed in the module inventory. Where the code and the documentation disagree
(PnP, Vosk, mixed confidence, separate verification worker), the code is treated
as authoritative and the discrepancy is recorded rather than hidden.
