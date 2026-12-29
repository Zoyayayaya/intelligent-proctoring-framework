"""Two-panel confusion-matrix figure for the results chapter."""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "evaluation" / "results" / "gaze_head_s1_test_port"
OUT = ROOT / "docs" / "report" / "figures" / "fig-v2-confusion.png"

NAVY = "#17324D"
INK = "#1B1F24"

plt.rcParams.update({"font.family": "serif",
                     "font.serif": ["Times New Roman", "DejaVu Serif"]})

gaze_rows = list(csv.DictReader(open(RES / "gaze_predictions.csv", encoding="utf-8")))
head_rows = list(csv.DictReader(open(RES / "head_predictions.csv", encoding="utf-8")))


def matrix(rows, order, other="Other"):
    index = {name: i for i, name in enumerate(order)}
    m = np.zeros((len(order), len(order) + 1), dtype=int)
    for row in rows:
        if row["label"] not in index:
            continue
        j = index.get(row["predicted"], len(order))
        m[index[row["label"]], j] += 1
    return m


def draw(ax, m, order, title):
    im = ax.imshow(m, cmap="Blues", aspect="auto", vmin=0)
    labels = [o.replace("_", " ") for o in order] + ["Other"]
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=32, ha="right", fontsize=6.2)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([o.replace("_", " ") for o in order], fontsize=6.2)
    for i in range(len(order)):
        total = m[i].sum()
        for j in range(m.shape[1]):
            v = m[i, j]
            pct = 100 * v / total if total else 0
            ax.text(j, i, f"{v}\n{pct:.0f}%", ha="center", va="center",
                    fontsize=6.0,
                    color="white" if v > m.max() * 0.55 else INK)
    ax.set_title(title, fontsize=8.2, color=NAVY, pad=6)
    ax.set_xlabel("Predicted", fontsize=7)
    ax.set_ylabel("True", fontsize=7)
    return im


order_g = ["looking_at_screen", "looking_left", "looking_right", "looking_up"]
order_h = ["head_straight", "looking_left", "looking_right", "looking_up", "looking_down"]

fig, axes = plt.subplots(1, 2, figsize=(5.6, 2.9),
                         gridspec_kw={"width_ratios": [1.0, 1.15]})
draw(axes[0], matrix(gaze_rows, order_g), order_g,
     "(a) Gaze, n = 406, 74.1%")
draw(axes[1], matrix(head_rows, order_h), order_h,
     "(b) Head, n = 513, 19.9%")
fig.tight_layout(w_pad=2.2)
fig.savefig(OUT, dpi=240, bbox_inches="tight", facecolor="white")
print("wrote", OUT)
