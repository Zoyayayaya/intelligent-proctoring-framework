# 3D virtual invigilator avatar

A reusable Three.js character for the examination dashboard. One procedural
upper-body model supports three expression states, smooth transitions and
independent idle motion. It is a browser-side presentation component: no
backend, webcam or proctoring logic lives here.

Three.js r187 is vendored under `vendor/` (MIT), so there is **no build step and
no CDN dependency**.

---

## Quick start

Run the demo from the repository root:

```powershell
.\venv\Scripts\python.exe app.py
```

Open <http://localhost:5001/static/avatar3d/demo.html>. The demo has three state
buttons, a cycle control, keyboard shortcuts (`1`, `2`, `3`) and live renderer
statistics.

`embed-example.html` shows the component mounted on an unrelated light page with
no demo UI.

---

## Dashboard integration

`dashboard-avatar.js` is loaded by `templates/index.html` and watches the
attributes that the existing dashboard already sets from `/status`:

| Server state | 3D expression | Avatar box |
| --- | --- | --- |
| `neutral` | `neutral` | green |
| `alert` | `concerned` | amber |
| `warning` | `angry` | red |
| `critical` | `angry` | red |
| `tone="muted"` (camera/identity monitoring) | `neutral` | gray |

The card label and message remain server-driven. If WebGL is unavailable, the
adapter logs the error and shows an unavailable notice; no 2D avatar is rendered.
The 3D context is disposed on `pagehide`, including the End Session redirect.

No scoring, polling or avatar-message logic is changed by the adapter.

---

## Public API

```js
const avatar = createAvatar({
  container,                 // required HTMLElement with a non-zero size
  initialExpression: "neutral",
  fps: 30,                   // 1..60
  transparent: true,
});

avatar.setExpression("concerned"); // true if changed, false if already there
avatar.getExpression();
avatar.getStats();
avatar.dispose();
```

Supported expressions: `neutral`, `concerned`, `angry`.

- Invalid values throw `RangeError`.
- Repeated state requests are no-ops.
- New requests interrupt an in-flight transition without resetting idle
  animation.
- `dispose()` cancels the loop, disconnects observers, releases geometries,
  materials and the WebGL context, and removes the canvas.
- Calling `setExpression()` after disposal throws; `getStats()` and
  `getExpression()` remain safe.

---

## Expressions and animation

One parameter set drives every state: brow raise/inner tilt/angle, eyelid
openness, mouth curve/open, cheek volume, head pose, torso lean and shoulder
offset. Parameters are damped at different rates, producing overlapping facial
motion.

| State | Face | Body |
| --- | --- | --- |
| `neutral` | Relaxed brows, open eyes, slight smile | Upright, relaxed |
| `concerned` | Inner brows raised, eyes slightly wider | Small forward lean |
| `angry` | Brows lowered/inward, eyes narrowed, firm frown | Firmer head angle |

A separate idle controller adds random blinks (including occasional double
blinks), breathing, head sway, eye saccades and subtle shoulder motion. It never
restarts or overrides an expression transition.

---

## Rendering and performance

Measured in Chrome (headless, hardware ANGLE, 484×563 stage, DPR 1):

| Metric | Value |
| --- | --- |
| Triangles | ~40,300 |
| Draw calls | 34 |
| Materials | 15 |
| Geometries | 26 |
| Measured frame rate | 30.0 fps at a 30 fps cap |
| Software SwiftShader | ~17 fps |

The renderer:

- caps device pixel ratio at **1.5**;
- uses a transparent canvas, no shadow maps and no post-processing;
- runs one `requestAnimationFrame` loop with a configurable frame limiter;
- pauses when `document.hidden` is true or the container is outside the
  viewport;
- allocates no new vectors/objects in the render loop;
- never rebuilds geometry per frame.

---

## Files

```text
index.js            public API, lifecycle, one animation loop
character.js        procedural head/face/hair/body geometry and rig
expressions.js      state targets and expression controller
idle.js             blinking, breathing, sway and saccades
stage.js            renderer, camera fit, lights, stats, disposal
dashboard-avatar.js dashboard state mapping only
demo.html/.css/.js  standalone demo
embed-example.html  independent host-page example
vendor/             Three.js r187 module + MIT licence
```

No package manager is required at runtime. `vendor/three.module.js` imports
`vendor/three.core.js`; keep both files together.

---

## Known limitations

- Stylised procedural face: no skin textures, teeth, tongue or wrinkle maps. The
  mouth opens only slightly by design.
- Idle motion is tuned for a calm interface character; there is no full-body rig
  or inverse kinematics.
- WebGL is required; the dashboard shows an unavailable notice if it fails.
- The standalone component throws if WebGL is unavailable; the dashboard adapter
  catches it.
- The demo’s FPS counter is a rolling half-second measurement and starts low
  during the first half second.
- `warning` and `critical` share the angry face; the server still has four
  distinct labels/messages.
