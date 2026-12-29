"""Generate the report diagrams with matplotlib.

All diagrams are drawn from the implementation described in the source code;
none are decorative stock images.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Ellipse, Circle, Polygon

OUT = Path(__file__).resolve().parent
NAVY = "#17324D"
TEAL = "#1F6F78"
GREY = "#5A6B7B"
EDGE = "#9FB0C0"
FILL = "#F4F6F8"
FILL2 = "#E4EDF2"
INK = "#1B1F24"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "savefig.dpi": 220,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.06,
})


def canvas(w=7.4, h=3.5):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fs=8.2, fill=FILL, edge=EDGE, color=INK,
        bold=False, r=1.4, lw=0.9):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0,rounding_size={r}",
        linewidth=lw, edgecolor=edge, facecolor=fill, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=color,
            fontweight="bold" if bold else "normal", zorder=3,
            linespacing=1.25)


def arrow(ax, p1, p2, color=GREY, lw=1.0, style="-|>", ls="-", rad=0.0):
    ax.add_patch(FancyArrowPatch(
        p1, p2, arrowstyle=style, mutation_scale=9,
        linewidth=lw, color=color, linestyle=ls,
        connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2, zorder=4))


def label(ax, x, y, text, fs=7.4, color=GREY, ha="center", va="center", style="italic"):
    ax.text(x, y, text, fontsize=fs, color=color, ha=ha, va=va,
            style=style, zorder=5)


def save(fig, name):
    path = OUT / name
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    print("wrote", path.name)


# --------------------------------------------------------------------------
# Chapter 4 — architecture and runtime
# --------------------------------------------------------------------------

def fig_architecture():
    fig, ax = canvas(7.4, 4.2)
    bands = [
        (81, 13, "Client layer", "Browser · dashboard polling · MJPEG image · Three.js avatar · tab guard"),
        (59, 14, "Application layer", "Flask routes · session state · risk scoring · avatar controller"),
        (37, 14, "Worker layer", "Analysis · face verification · object detection · stream publisher · audio"),
        (15, 14, "Model and device layer", "Webcam · microphone · MediaPipe FaceMesh · dlib · YOLOv4-tiny"),
    ]
    for y, h, title, desc in bands:
        ax.add_patch(FancyBboxPatch((2, y), 96, h, boxstyle="round,pad=0,rounding_size=1.6",
                                    linewidth=1.0, edgecolor=EDGE, facecolor=FILL, zorder=1))
        ax.text(5, y + h - 2.6, title, fontsize=9, fontweight="bold", color=NAVY,
                ha="left", va="top")
        ax.text(5, y + 3.8, desc, fontsize=7.6, color=GREY, ha="left", va="center")

    ax.text(5, 77.5, "HTTP / JSON  ·  MJPEG  ·  polling",
            fontsize=7.0, color=TEAL, ha="left", va="center", style="italic")
    arrow(ax, (50, 81), (50, 73), color=NAVY)
    arrow(ax, (50, 59), (50, 51), color=NAVY)
    arrow(ax, (50, 37), (50, 29), color=NAVY)
    ax.text(52, 55, "snapshots / commands", fontsize=6.8, color=GREY, ha="left", va="center")
    ax.text(52, 33, "frames / detections", fontsize=6.8, color=GREY, ha="left", va="center")
    ax.text(50, 7, "one process · threads share the newest frame and the session dict",
            fontsize=7.0, color=TEAL, ha="center", style="italic")
    save(fig, "fig-4-1-architecture.png")


def fig_threads():
    fig, ax = canvas(7.4, 4.4)
    box(ax, 2, 44, 22, 14, "LatestFrameCapture\ncapture thread", fill=FILL2, bold=True)
    box(ax, 32, 74, 26, 13, "Analysis thread\n15 fps target")
    box(ax, 32, 55, 26, 13, "Stream publisher\n15 fps MJPEG")
    box(ax, 32, 36, 26, 13, "Face verification\n1.5 s cadence")
    box(ax, 32, 17, 26, 13, "Object detection\n1.0 s cadence")
    box(ax, 66, 55, 30, 13, "Shared frame slot\ncurrent_frame + version", fill=FILL2)
    box(ax, 66, 31, 30, 16, "Session state\ncurrent_session · perf", fill=FILL2)
    box(ax, 66, 9, 30, 14, "Audio monitor\n16 kHz stream")

    for y in (80, 61, 42, 23):
        arrow(ax, (24, 51), (32, y))
    arrow(ax, (58, 80), (66, 61))
    arrow(ax, (58, 61), (66, 61))
    arrow(ax, (58, 42), (66, 39))
    arrow(ax, (58, 23), (66, 37))
    label(ax, 50, 88, "one camera read per frame; consumers share the newest frame", fs=7.2)
    save(fig, "fig-4-2-threads.png")


def fig_dataflow():
    fig, ax = canvas(7.4, 4.2)
    box(ax, 2, 42, 17, 16, "Webcam\n640x480")
    box(ax, 23, 42, 17, 16, "Mirror +\ncolour convert")
    box(ax, 44, 62, 20, 15, "FaceMesh\n468 landmarks")
    box(ax, 44, 39, 20, 15, "YOLOv4-tiny\nphone only")
    box(ax, 44, 16, 20, 15, "Microphone\nspeech")
    box(ax, 69, 47, 13, 16, "Snapshot\n1 Hz", fill=FILL2, bold=True)
    box(ax, 85, 47, 13, 16, "Scoring\n+ avatar", fill=FILL2, bold=True)

    arrow(ax, (19, 50), (23, 50))
    arrow(ax, (40, 52), (44, 69))
    arrow(ax, (40, 50), (44, 47))
    arrow(ax, (40, 46), (44, 24))
    arrow(ax, (64, 69), (69, 58))
    arrow(ax, (64, 47), (69, 53))
    arrow(ax, (64, 24), (69, 49))
    arrow(ax, (82, 55), (85, 55))
    label(ax, 50, 83, "eye + head share one FaceMesh inference pass", fs=7.2)
    label(ax, 76, 37, "only phones are scored", fs=7.0)
    save(fig, "fig-4-3-dataflow.png")


def fig_session_state():
    fig, ax = canvas(7.4, 2.9)
    states = [(4, "boot"), (24, "verifying"), (47, "verified"), (70, "unverified"), (88, "ending")]
    for x, name in states:
        box(ax, x, 42, 14, 16, name, bold=True)
    arrow(ax, (18, 50), (24, 50), rad=0)
    arrow(ax, (38, 50), (47, 50))
    arrow(ax, (38, 46), (70, 46), rad=-0.12)
    label(ax, 54, 39, "timeout / mismatch", fs=6.8)
    arrow(ax, (61, 50), (70, 50))
    arrow(ax, (84, 50), (88, 50))
    arrow(ax, (61, 42), (88, 42), rad=-0.15)
    label(ax, 75, 34, "end session", fs=6.8)
    ax.text(4, 24, "terminal: ending → terminated\n(hardware released)", fontsize=7,
            color=TEAL, ha="left", va="center")
    save(fig, "fig-4-4-session-state.png")


# --------------------------------------------------------------------------
# Chapter 5 — component pipelines
# --------------------------------------------------------------------------

def fig_face_pipeline():
    fig, ax = canvas(7.4, 2.6)
    steps = ["Frame", "RGB +\nresize", "HOG face\ndetector", "128-D\ndescriptor",
             "Distance to\nenrolled", "Buffer\n10 / 30 s", "5 consecutive\nmatches", "Verified"]
    w, gap = 10.4, 2.0
    x = 1.0
    for i, s in enumerate(steps):
        box(ax, x, 38, w, 24, s, fs=7.3, bold=(i in (0, 7)))
        if i < len(steps) - 1:
            arrow(ax, (x + w, 50), (x + w + gap, 50))
        x += w + gap
    ax.text(50, 22, r"$d=\Vert f_q-f_e\Vert_2$,  $c=1-d$,  accept if $\bar c\geq 0.5$",
            fontsize=8.4, color=NAVY, ha="center")
    ax.text(50, 10, "similarity is not a calibrated probability", fontsize=7.2,
            color=GREY, ha="center", style="italic")
    save(fig, "fig-5-1-face-pipeline.png")


def fig_gaze_geometry():
    fig, ax = canvas(4.6, 2.8)
    ax.set_xlim(0, 100); ax.set_ylim(0, 100)
    eye = Ellipse((50, 56), 66, 28, facecolor="white", edgecolor=NAVY, lw=1.4)
    ax.add_patch(eye)
    ax.plot([17, 83], [56, 56], color=GREY, lw=0.8, ls=":")
    for x in (17, 83):
        ax.plot(x, 56, "o", color=GREY, ms=3.5)
    ax.add_patch(Circle((60, 56), 8.5, facecolor=FILL2, edgecolor=TEAL, lw=1.3))
    ax.plot(60, 56, "o", color=TEAL, ms=3)
    ax.plot(50, 56, "+", color=NAVY, ms=10, mew=1.4)
    ax.annotate("", xy=(50, 69), xytext=(60, 69),
                arrowprops=dict(arrowstyle="<->", color=INK, lw=0.9))
    ax.text(55, 72, r"$x_i-x_c$", fontsize=8, ha="center", color=INK)
    ax.annotate("", xy=(50, 28), xytext=(60, 28),
                arrowprops=dict(arrowstyle="<->", color=INK, lw=0.9))
    ax.text(55, 22, r"$y_i-y_c$", fontsize=8, ha="center", color=INK)
    ax.annotate("", xy=(17, 90), xytext=(83, 90),
                arrowprops=dict(arrowstyle="<->", color=GREY, lw=0.9))
    ax.text(50, 94, r"eye width $w$", fontsize=8, ha="center", color=GREY)
    ax.text(34, 36, "eye centre", fontsize=7, color=NAVY, ha="center")
    ax.text(66, 36, "iris centre", fontsize=7, color=TEAL, ha="center")
    save(fig, "fig-5-2-gaze-geometry.png")


def fig_head_axes():
    fig, ax = canvas(4.6, 3.4)
    ax.set_xlim(0, 100); ax.set_ylim(0, 100)
    ax.add_patch(Ellipse((50, 50), 44, 62, facecolor="white", edgecolor=NAVY, lw=1.4))
    # eyes
    ax.plot([34, 66], [62, 62], "o", color=TEAL, ms=5)
    ax.text(34, 67, r"$E_L$", fontsize=8, ha="center", color=TEAL)
    ax.text(66, 67, r"$E_R$", fontsize=8, ha="center", color=TEAL)
    # forehead / chin
    ax.plot(50, 81, "o", color=GREY, ms=4)
    ax.plot(50, 19, "o", color=GREY, ms=4)
    ax.text(50, 85, r"$F$", fontsize=8, ha="center", color=GREY)
    ax.text(50, 14, r"$C$", fontsize=8, ha="center", color=GREY)
    ax.plot(50, 47, "o", color=INK, ms=4)
    ax.text(55, 47, r"$N$", fontsize=8, color=INK)
    # axes
    ax.annotate("", xy=(66, 62), xytext=(34, 62),
                arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=1.2))
    ax.text(50, 58, r"$\mathbf{h}$", fontsize=8, color=TEAL, ha="center")
    ax.annotate("", xy=(50, 19), xytext=(50, 81),
                arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=1.2))
    ax.text(54, 50, r"$\mathbf{v}$", fontsize=8, color=TEAL)
    # normal out of page
    ax.annotate("", xy=(72, 35), xytext=(50, 47),
                arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=1.2))
    ax.text(74, 33, r"$\mathbf{n}=\mathbf{h}\times\mathbf{v}$", fontsize=7.6, color=NAVY)
    ax.text(50, 2, r"roll, pitch, yaw derived from $\mathbf{h},\mathbf{v},\mathbf{n}$",
            fontsize=7.6, ha="center", color=GREY)
    save(fig, "fig-5-3-head-axes.png")


def fig_yolo_pipeline():
    fig, ax = canvas(7.4, 2.5)
    steps = ["Frame", "416x416\nblob", "YOLOv4-tiny\nforward", "Score > 0.45\nper class",
             "NMS\nIoU > 0.4", "Class 67\ncell phone", "Phone event"]
    w, gap = 12.0, 2.2
    x = 0.8
    for i, s in enumerate(steps):
        box(ax, x, 38, w, 24, s, fs=7.2, bold=(i in (0, 6)))
        if i < len(steps) - 1:
            arrow(ax, (x + w, 50), (x + w + gap, 50))
        x += w + gap
    ax.text(50, 22, "other COCO classes are discarded at the filter stage",
            fontsize=7.4, color=GREY, ha="center", style="italic")
    save(fig, "fig-5-4-yolo-pipeline.png")


def fig_audio_pipeline():
    fig, ax = canvas(7.4, 2.3)
    steps = ["Microphone", "16 kHz mono\nPCM", "Energy VAD\n0.5 s pause",
             "Google Web\nSpeech", "Sphinx\nfallback", "Transcript\nand metrics"]
    w, gap = 13.6, 3.0
    x = 1.0
    for i, s in enumerate(steps):
        box(ax, x, 38, w, 24, s, fs=7.2, bold=(i in (0, 5)))
        if i < len(steps) - 1:
            arrow(ax, (x + w, 50), (x + w + gap, 50))
        x += w + gap
    ax.text(50, 20, "audio is displayed and logged but deliberately not scored",
            fontsize=7.4, color=GREY, ha="center", style="italic")
    save(fig, "fig-5-5-audio-pipeline.png")


# --------------------------------------------------------------------------
# Chapter 6 — scoring and avatar
# --------------------------------------------------------------------------

def fig_event_lifecycle():
    fig, ax = canvas(7.4, 2.9)
    box(ax, 2, 44, 15, 15, "idle")
    box(ax, 24, 44, 18, 15, "active\npoints rise")
    box(ax, 49, 44, 18, 15, "inactive\nhold")
    box(ax, 74, 44, 20, 15, "decaying\nhalf-life")
    arrow(ax, (17, 51.5), (24, 51.5))
    label(ax, 20.5, 58, "signal", fs=6.6)
    arrow(ax, (42, 51.5), (49, 51.5))
    label(ax, 45.5, 58, "ends", fs=6.6)
    arrow(ax, (67, 51.5), (74, 51.5))
    arrow(ax, (84, 44), (33, 44), rad=-0.25)
    label(ax, 58, 31, "returns before points reach zero", fs=6.6)
    arrow(ax, (94, 51.5), (97, 51.5))
    label(ax, 95, 58, "expire", fs=6.6)
    ax.text(50, 20, r"$p(t)=p_0\,2^{-(t-t_0)/T_{1/2}}$", fontsize=9.0,
            ha="center", color=NAVY)
    save(fig, "fig-6-1-lifecycle.png")


def fig_decay():
    fig, ax = plt.subplots(figsize=(6.2, 2.9))
    t = np.linspace(0, 300, 400)
    for hl, label_ in [(30, "gaze / head 30 s"), (45, "phone 45 s"),
                       (60, "multiple faces 60 s"), (120, "absence 120 s"),
                       (300, "tab switch 300 s")]:
        ax.plot(t, 100 * 0.5 ** (t / hl), lw=1.4, label=label_)
    ax.set_xlabel("time since episode end (s)", fontsize=8)
    ax.set_ylabel("points remaining (%)", fontsize=8)
    ax.set_xlim(0, 300); ax.set_ylim(0, 102)
    ax.grid(color="#E8EEF3", lw=0.8)
    ax.legend(fontsize=7, frameon=False, ncol=2)
    ax.tick_params(labelsize=7)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    save(fig, "fig-6-2-decay.png")


def fig_duration():
    fig, ax = plt.subplots(figsize=(5.6, 2.7))
    t = np.linspace(0, 16, 400)
    def factor(t, mn, full):
        return np.clip((t - mn) / (full - mn), 0, 1)
    ax.plot(t, factor(t, 2, 10), lw=1.5, label="gaze / head (2 → 10 s)")
    ax.plot(t, factor(t, 1, 5), lw=1.5, label="phone (1 → 5 s)")
    ax.plot(t, factor(t, 5, 15), lw=1.5, label="face absent (5 → 15 s)")
    ax.set_xlabel("episode duration (s)", fontsize=8)
    ax.set_ylabel("duration factor", fontsize=8)
    ax.set_ylim(-0.02, 1.05)
    ax.grid(color="#E8EEF3", lw=0.8)
    ax.legend(fontsize=7, frameon=False)
    ax.tick_params(labelsize=7)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    save(fig, "fig-6-3-duration.png")


def fig_group_caps():
    fig, ax = plt.subplots(figsize=(5.6, 2.4))
    groups = ["identity", "attention", "objects", "context"]
    caps = [45, 25, 45, 30]
    colors = [NAVY, TEAL, GREY, "#8FA3B8"]
    bars = ax.barh(groups, caps, color=colors, height=0.55)
    for bar, cap in zip(bars, caps):
        ax.text(cap + 1, bar.get_y() + bar.get_height() / 2, str(cap),
                va="center", fontsize=8, color=INK)
    ax.set_xlim(0, 55)
    ax.set_xlabel("maximum group contribution (points)", fontsize=8)
    ax.tick_params(labelsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", color="#E8EEF3", lw=0.8)
    save(fig, "fig-6-4-group-caps.png")


def fig_ema():
    fig, ax = plt.subplots(figsize=(5.6, 2.5))
    n = 20
    raw = np.array([0] * 5 + [60] * 15)
    ema = np.zeros(n)
    ema[0] = raw[0]
    for i in range(1, n):
        ema[i] = 0.5 * raw[i] + 0.5 * ema[i - 1]
    ax.step(range(n), raw, where="post", lw=1.2, ls="--", label="raw score")
    ax.plot(range(n), ema, lw=1.6, marker="o", ms=3, label="displayed (EMA, α = 0.5)")
    ax.set_xlabel("1 s scoring ticks", fontsize=8)
    ax.set_ylabel("score", fontsize=8)
    ax.set_ylim(0, 70)
    ax.grid(color="#E8EEF3", lw=0.8)
    ax.legend(fontsize=7, frameon=False)
    ax.tick_params(labelsize=7)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    save(fig, "fig-6-5-ema.png")


def fig_avatar_state():
    fig, ax = canvas(7.4, 3.2)
    ys = [74, 52, 30, 8]
    names = ["neutral", "alert", "warning", "critical"]
    entries = ["< 20", "≥ 20", "≥ 50", "≥ 80"]
    exits = ["→ alert at ≥ 20", "→ neutral < 17", "→ alert < 47", "→ warning < 77"]
    for y, n, e, x in zip(ys, names, entries, exits):
        box(ax, 30, y, 24, 15, n, bold=True,
            fill=FILL2 if n in ("warning", "critical") else FILL)
        label(ax, 24, y + 10, e, fs=7, ha="right", style="normal")
        label(ax, 58, y + 7.5, x, fs=6.8, ha="left")
    for i in range(3):
        arrow(ax, (42, ys[i]), (42, ys[i + 1] + 15), color=NAVY, lw=1.2)
        arrow(ax, (44, ys[i + 1] + 15), (44, ys[i]), color=TEAL, lw=1.0, ls="--")
    ax.text(12, 96, "entry is immediate", fontsize=7.4, color=NAVY, ha="left")
    ax.text(66, 96, "downgrade requires persistence\n3 s, or 10 s to neutral",
            fontsize=7.4, color=TEAL, ha="left", va="top")
    save(fig, "fig-6-6-avatar-state.png")


def fig_event_to_avatar():
    fig, ax = canvas(7.4, 3.6)
    boxes = [
        (1.5, "Detector\nsnapshot"),
        (18.0, "Scoring\nengine"),
        (34.5, "Risk snapshot\nscore + active"),
        (51.0, "Avatar\ncontroller"),
        (67.5, "/status\nJSON"),
        (84.0, "Dashboard\n+ 3D avatar"),
    ]
    w = 14.0
    for x, text in boxes:
        box(ax, x, 66, w, 15, text, fs=7.4, bold=(x in (1.5, 84.0)))
    for x, _ in boxes[:-1]:
        arrow(ax, (x + w, 73.5), (x + w + 2.5, 73.5))

    box(ax, 51.0, 26, 30, 24,
        "identity / monitoring gate\nstate: 20 / 50 / 80\nmessage priority\ncooldown + min display",
        fs=7.0, fill=FILL2)
    arrow(ax, (58, 66), (58, 50), color=NAVY)
    arrow(ax, (66, 50), (66, 66), color=NAVY, style="-|>", ls=":")
    ax.text(51.5, 51.5, "internal steps", fontsize=6.6, color=TEAL, ha="left")

    ax.text(50, 12, "the avatar consumes the score; it never computes or modifies it",
            fontsize=7.4, color=GREY, ha="center", style="italic")
    save(fig, "fig-6-7-event-to-avatar.png")


# --------------------------------------------------------------------------
# Chapter 7 — workflow
# --------------------------------------------------------------------------

def fig_registration():
    fig, ax = canvas(7.4, 3.4)
    row1 = ["Open\nregistration", "Enter student\ndetails", "Upload\nphotograph",
            "Quality and\nface check", "Encode and\nstore"]
    row2 = ["Select\nstudent", "Verify face\n20 s window", "Calibrate\ngaze / head",
            "Live\nsession", "End and\nreport"]
    w, gap = 15.2, 3.4
    x = 1.0
    for i, s in enumerate(row1):
        box(ax, x, 62, w, 18, s, fs=7.3, bold=(i in (0, 4)))
        if i < len(row1) - 1:
            arrow(ax, (x + w, 71), (x + w + gap, 71))
        x += w + gap
    x = 1.0
    for i, s in enumerate(row2):
        box(ax, x, 24, w, 18, s, fs=7.3, bold=(i in (0, 4)))
        if i < len(row2) - 1:
            arrow(ax, (x + w, 33), (x + w + gap, 33))
        x += w + gap
    arrow(ax, (86, 62), (86, 42), color=NAVY, lw=1.2)
    label(ax, 88, 52, "stored profile", fs=6.8, ha="left")
    ax.text(50, 8, "MongoDB stores identity and the 128-D encoding; the live frame stays in memory",
            fontsize=7.2, color=GREY, ha="center", style="italic")
    save(fig, "fig-7-1-registration.png")


if __name__ == "__main__":
    fig_architecture()
    fig_threads()
    fig_dataflow()
    fig_session_state()
    fig_face_pipeline()
    fig_gaze_geometry()
    fig_head_axes()
    fig_yolo_pipeline()
    fig_audio_pipeline()
    fig_event_lifecycle()
    fig_decay()
    fig_duration()
    fig_group_caps()
    fig_ema()
    fig_avatar_state()
    fig_event_to_avatar()
    fig_registration()
