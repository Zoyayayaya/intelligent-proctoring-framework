"""Generate the redesigned report's infographics.

All diagrams are drawn from facts in the source code and the measured results;
none of them contains invented data.
"""

import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
import matplotlib.image as mpimg

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs" / "report" / "figures"
ASSETS = ROOT / "docs" / "report" / "assets"

NAVY = "#17324D"
BLUE = "#2F6690"
TEAL = "#1F6F78"
GREY = "#5A6B7B"
LIGHT = "#EEF3F7"
BORDER = "#C9D3DD"
INK = "#1B1F24"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "text.color": INK,
})


def box(ax, x, y, w, h, title, sub=None, fill=LIGHT, edge=BORDER, tsize=9,
        ssize=7.4, bold=True):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.012,rounding_size=0.02",
                                linewidth=0.9, edgecolor=edge, facecolor=fill))
    cx = x + w / 2
    if sub:
        ax.text(cx, y + h * 0.62, title, ha="center", va="center",
                fontsize=tsize, color=NAVY, fontweight="bold" if bold else "normal")
        ax.text(cx, y + h * 0.28, sub, ha="center", va="center",
                fontsize=ssize, color=GREY)
    else:
        ax.text(cx, y + h / 2, title, ha="center", va="center",
                fontsize=tsize, color=NAVY, fontweight="bold" if bold else "normal")


def arrow(ax, x1, y1, x2, y2, style="-|>", color=BLUE, lw=1.0, ls="-"):
    """A connector line with a clear triangular head at the target end."""
    ax.plot([x1, x2], [y1, y2], color=color, linewidth=lw, linestyle=ls,
            solid_capstyle="butt", zorder=2)
    if abs(y2 - y1) < 1e-6:
        marker = ">" if x2 > x1 else "<"
    else:
        marker = "^" if y2 > y1 else "v"
    ax.plot([x2], [y2], marker=marker, markersize=4.2, color=color,
            markeredgewidth=0, zorder=3)


# --------------------------------------------------------------------------
# 1. Candidate journey
# --------------------------------------------------------------------------
def workflow():
    fig, ax = plt.subplots(figsize=(5.6, 1.95))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    steps = [
        ("1", "Registration", "photo + details"),
        ("2", "Identity check", "3 samples, 2 matches"),
        ("3", "Calibration", "gaze and head"),
        ("4", "Monitoring", "15 fps analysis"),
        ("5", "Event engine", "1 Hz snapshot"),
        ("6", "Risk score", "caps, decay, EMA"),
        ("7", "Avatar feedback", "state + message"),
        ("8", "Session end", "report export"),
    ]
    w, h = 0.205, 0.27
    xs = [0.02, 0.27, 0.52, 0.77]
    top, bottom = 0.63, 0.22
    for i, (num, title, sub) in enumerate(steps):
        row = 0 if i < 4 else 1
        col = i if row == 0 else 3 - (i - 4)
        x, y = xs[col], top if row == 0 else bottom
        box(ax, x, y, w, h, title, sub, tsize=8.4, ssize=6.8)
        ax.text(x + 0.018, y + h - 0.036, num, ha="left", va="center",
                fontsize=7.2, color=TEAL, fontweight="bold")
        if row == 0 and col < 3:
            arrow(ax, x + w + 0.006, y + h / 2, x + 0.27 - 0.004, y + h / 2)
        if row == 1 and col > 0:
            arrow(ax, x - 0.006, y + h / 2, xs[col - 1] + w + 0.004, y + h / 2)
    arrow(ax, xs[3] + w / 2, top - 0.006, xs[3] + w / 2, bottom + h + 0.006,
          ls="--")

    ax.text(0.5, 0.06, "One process · shared frame slot · one active session",
            ha="center", va="center", fontsize=7.6, color=GREY, style="italic")
    fig.tight_layout(pad=0.15)
    fig.savefig(OUT / "fig-v2-workflow.png", dpi=240, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------
# 2. Risk-scoring pipeline
# --------------------------------------------------------------------------
def scoring_pipeline():
    fig, ax = plt.subplots(figsize=(5.6, 2.0))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    stages = [
        ("Detectors", "gaze · head · phone\nfaces · speech · tab"),
        ("Events", "duration-weighted\nepisodes"),
        ("Decay + caps", "half-life decay\nidentity 45 · attention 25\nobjects 45 · context 30"),
        ("Raw score", "0–100 index"),
        ("EMA", "alpha 0.5, 1 Hz"),
        ("Category", "normal → critical\n+ avatar state"),
    ]
    w, gap = 0.138, 0.032
    y, h = 0.34, 0.42
    for i, (title, sub) in enumerate(stages):
        x = 0.008 + i * (w + gap)
        fill = "#DCE7EF" if i in (2, 4) else LIGHT
        box(ax, x, y, w, h, title, sub, fill=fill, tsize=7.8, ssize=6.0)
        if i < len(stages) - 1:
            arrow(ax, x + w + 0.002, y + h / 2, x + w + gap - 0.002, y + h / 2)

    ax.text(0.008, 0.91, "Evidence enters once per second as a named event",
            ha="left", va="center", fontsize=8.2, color=NAVY, fontweight="bold")
    ax.text(0.008, 0.10, "Points are earned by duration, decayed, capped per group, "
                         "then smoothed before display",
            ha="left", va="center", fontsize=7.2, color=GREY, style="italic")
    fig.tight_layout(pad=0.2)
    fig.savefig(OUT / "fig-v2-scoring.png", dpi=240, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------
# 3. Avatar response storyboard
# --------------------------------------------------------------------------
def storyboard():
    rows = [
        ("Normal monitoring", "no active event", "neutral", "All good",
         "score < 20", "avatar-neutral.png"),
        ("Sustained attention", "gaze and head away 10 s", "alert",
         "Please maintain an appropriate examination posture and keep your attention on the screen.",
         "25 points · attention cap reached", "avatar-concerned.png"),
        ("Phone detected", "phone visible 5 s", "alert",
         "Please put your phone away.",
         "45 points · objects group", "avatar-angry.png"),
        ("Recovery", "event decayed below 17", "neutral", "All good",
         "points halve every 30 s", "avatar-neutral.png"),
    ]
    FIW, FIH = 5.6, 3.25
    fig = plt.figure(figsize=(FIW, FIH))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.02, 0.955, "One event, one response", ha="left", va="center",
            fontsize=10.5, color=NAVY, fontweight="bold")
    ax.text(0.02, 0.912, "Trigger  →  event  →  contribution  →  state and message",
            ha="left", va="center", fontsize=7.6, color=GREY, style="italic")

    top, rh = 0.87, 0.195
    for i, (scenario, trigger, state, message, points, img_name) in enumerate(rows):
        y = top - i * rh
        ax.add_patch(Rectangle((0.02, y - rh + 0.02), 0.96, rh - 0.02,
                               facecolor="#FAFBFC" if i % 2 else LIGHT,
                               edgecolor=BORDER, linewidth=0.6))

        image = mpimg.imread(ASSETS / img_name)
        ih, iw = image.shape[:2]
        h_frac = rh - 0.055
        w_frac = h_frac * (FIH / FIW) * (iw / ih)
        ax.imshow(image, extent=(0.038, 0.038 + w_frac,
                                 y - rh + 0.047, y - 0.008),
                  aspect="auto", zorder=3)

        tx = 0.038 + w_frac + 0.022
        ax.text(tx, y - 0.048, scenario, ha="left", va="center",
                fontsize=8.8, color=NAVY, fontweight="bold")
        ax.text(tx, y - 0.090, trigger, ha="left", va="center",
                fontsize=7.0, color=GREY, style="italic")

        chip_w = 0.085
        ax.add_patch(FancyBboxPatch((tx, y - rh + 0.040), chip_w, 0.032,
                                    boxstyle="round,pad=0.004,rounding_size=0.010",
                                    facecolor="#DCE7EF", edgecolor="none", zorder=2))
        ax.text(tx + chip_w / 2, y - rh + 0.056, state, ha="center",
                va="center", fontsize=6.8, color=NAVY, fontweight="bold")

        mx = 0.445
        wrapped = textwrap.fill(message, 62)
        ax.text(mx, y - 0.040, f"\u201c{wrapped}\u201d", ha="left", va="top",
                fontsize=8.2, color=INK, style="italic", linespacing=1.25)
        py = y - (0.118 if len(message) <= 62 else 0.148)
        ax.text(mx, py, points, ha="left", va="center",
                fontsize=7.2, color=TEAL)

    fig.savefig(OUT / "fig-v2-storyboard.png", dpi=240, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    workflow()
    scoring_pipeline()
    storyboard()
    print("wrote workflow, scoring pipeline and storyboard")
