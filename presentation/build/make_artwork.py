"""Programmatic cover and divider artwork for the deck.

Generates three 16:9 navy illustrations (3200 x 1800) with matplotlib:
  gen-cover.png, gen-divider-system.png, gen-divider-evidence.png
All art sits on the right half; the left half stays calm for text.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc, Circle

OUT = Path(__file__).resolve().parents[1] / "assets"
W, H = 16, 9
NAVY = "#17324D"
DEEP = "#0F2233"
BLUE = "#2F6690"
LIGHT = "#8FB8D4"
PALE = "#D6E4EF"

plt.rcParams.update({"font.family": "serif"})


def background(ax, glow_xy=(0.76, 0.52), glow_r=0.55, glow_strength=0.55):
    # base gradient
    g = np.linspace(0, 1, 512).reshape(-1, 1)
    g = np.repeat(g, 512, axis=1)
    # horizontal + vertical blend
    base = 0.55 * g + 0.45 * g.T
    ax.imshow(base, extent=(0, W, 0, H), origin="lower", cmap="Blues_r",
              vmin=-1, vmax=2, alpha=0.0)
    ax.set_facecolor(DEEP)
    # radial glow
    yy, xx = np.mgrid[0:400, 0:711]
    cx, cy = glow_xy[0] * 711, (1 - glow_xy[1]) * 400
    d = np.sqrt(((xx - cx) / (glow_r * 711)) ** 2 +
                ((yy - cy) / (glow_r * 400)) ** 2)
    alpha = np.clip(1 - d, 0, 1) ** 2.2 * glow_strength
    rgba = np.zeros((400, 711, 4), dtype=float)
    rgba[..., 0] = 0.31
    rgba[..., 1] = 0.52
    rgba[..., 2] = 0.70
    rgba[..., 3] = alpha
    ax.imshow(rgba, extent=(0, W, 0, H), origin="upper", aspect="auto",
              zorder=1)


def canvas():
    fig = plt.figure(figsize=(W, H), dpi=200, facecolor=DEEP)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    background(ax)
    return fig, ax


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=200, facecolor=DEEP)
    plt.close(fig)
    print("wrote", OUT / name)


def cover():
    fig, ax = canvas()
    # subtle grid dots in the right field
    xs = np.linspace(8.9, 15.4, 14)
    ys = np.linspace(0.7, 8.3, 12)
    for x in xs:
        for y in ys:
            ax.plot([x], [y], marker="o", ms=1.1, color=LIGHT, alpha=0.18,
                    zorder=2)
    # concentric broken arcs (aperture / feedback loop)
    cx, cy = 12.35, 4.5
    for i, r in enumerate((1.15, 1.75, 2.35, 2.95)):
        for t1, t2 in ((12, 128), (150, 250), (272, 348)):
            a = Arc((cx, cy), 2 * r, 2 * r, theta1=t1 + i * 7,
                    theta2=t2 + i * 7, color=BLUE if i % 2 else LIGHT,
                    lw=1.0 if i else 1.6, alpha=0.35 + 0.09 * (3 - i),
                    zorder=3)
            ax.add_patch(a)
    # small nodes on a ring
    for k in range(9):
        ang = np.deg2rad(12 + k * 41)
        r = 2.35
        ax.plot([cx + r * np.cos(ang)], [cy + r * np.sin(0.62 * r) * 0],
                marker="o", ms=0, zorder=4)
    for ang_deg, r in ((28, 2.95), (112, 1.75), (203, 2.35), (294, 2.95),
                       (330, 1.15)):
        ang = np.deg2rad(ang_deg)
        ax.plot([cx + r * np.cos(ang)], [cy + r * np.sin(ang)], marker="o",
                ms=4.5, color=PALE, alpha=0.85, zorder=5,
                markeredgecolor=DEEP, markeredgewidth=0.8)
    # horizon hairline
    ax.plot([8.4, 16.0], [0.95, 0.95], color=BLUE, lw=0.7, alpha=0.35,
            zorder=2)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    save(fig, "gen-cover.png")


def divider_system():
    fig, ax = canvas()
    cx, cy = 12.2, 4.5
    r = 1.72
    off = 0.78
    # orbit ticks around the left ring
    for k in range(36):
        ang = np.deg2rad(k * 10)
        x1 = cx - off + (r + 0.22) * np.cos(ang)
        y1 = cy + (r + 0.22) * np.sin(ang)
        x2 = cx - off + (r + 0.34) * np.cos(ang)
        y2 = cy + (r + 0.34) * np.sin(ang)
        ax.plot([x1, x2], [y1, y2], color=BLUE, lw=0.55, alpha=0.26, zorder=2)
    # two interlocking rings
    ax.add_patch(Circle((cx - off, cy), r, fill=False, ec=BLUE, lw=1.3,
                        alpha=0.78, zorder=3))
    ax.add_patch(Circle((cx + off, cy), r, fill=False, ec=LIGHT, lw=0.9,
                        alpha=0.5, zorder=3))
    # inner broken arcs for depth
    for t1, t2 in ((200, 320), (20, 150)):
        ax.add_patch(Arc((cx - off, cy), 2 * (r - 0.42), 2 * (r - 0.42),
                         theta1=t1, theta2=t2, color=LIGHT, lw=0.8,
                         alpha=0.35, zorder=3))
    for t1, t2 in ((235, 320), (55, 125)):
        ax.add_patch(Arc((cx + off, cy), 2 * (r - 0.42), 2 * (r - 0.42),
                         theta1=t1, theta2=t2, color=BLUE, lw=0.8,
                         alpha=0.45, zorder=3))
    # nodes at the two intersections
    dy = np.sqrt(r * r - off * off)
    for y in (cy + dy, cy - dy):
        ax.plot([cx], [y], marker="o", ms=5.0, color=PALE, zorder=5,
                markeredgecolor=DEEP, markeredgewidth=0.8)
    # faint dotted open orbit
    for rr in (2.65, 3.15):
        ax.add_patch(Arc((cx, cy), 2 * rr, 2 * rr, theta1=205, theta2=335,
                         color=LIGHT, lw=0.6, alpha=0.22,
                         linestyle=(0, (1, 5)), zorder=2))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    save(fig, "gen-divider-system.png")


def divider_evidence():
    fig, ax = canvas()
    # dot lattice
    xs = np.linspace(8.6, 15.6, 22)
    ys = np.linspace(1.0, 8.0, 14)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            base = 0.10 + 0.10 * (0.5 + 0.5 * np.sin(i * 0.55 + j * 0.4))
            ax.plot([x], [y], marker="o", ms=1.2, color=LIGHT, alpha=base,
                    zorder=2)
    # measured signal line
    t = np.linspace(8.9, 15.4, 260)
    env = 0.9 * np.exp(-((t - 11.2) ** 2) / 2.6) + 0.55 * np.exp(-((t - 13.8) ** 2) / 1.8)
    y = 4.5 + env * (np.sin((t - 8.9) * 5.2) * 0.55 + 0.35 * np.sin((t - 8.9) * 9.1 + 1.2))
    ax.plot(t, y, color=PALE, lw=1.25, alpha=0.75, zorder=4)
    ax.plot(t, 4.5 + 0.0 * t, color=BLUE, lw=0.6, alpha=0.45, zorder=3)
    # vertical markers
    for xm in (11.2, 13.8):
        ax.plot([xm, xm], [2.6, 6.4], color=BLUE, lw=0.7, alpha=0.35,
                linestyle=(0, (1, 4)), zorder=3)
        ax.plot([xm], [4.5], marker="o", ms=4.5, color=PALE, zorder=5,
                markeredgecolor=DEEP, markeredgewidth=0.8)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    save(fig, "gen-divider-evidence.png")


if __name__ == "__main__":
    cover()
    divider_system()
    divider_evidence()
