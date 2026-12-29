"""Replot the stored scoring traces at report size and font scale."""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "evaluation" / "results" / "scoring_traces.csv"
OUT = ROOT / "docs" / "report" / "figures" / "fig-v2-scores.png"

NAVY = "#1F4E79"
ACCENT = "#B23A48"

plt.rcParams.update({"font.family": "serif",
                     "font.serif": ["Times New Roman", "DejaVu Serif"],
                     "font.size": 8})

rows = list(csv.DictReader(open(SRC, encoding="utf-8")))
by_name = {}
for row in rows:
    by_name.setdefault(row["scenario"], []).append(row)

selected = [
    ("S2_sustained_gaze", "Sustained gaze"),
    ("S4_phone", "Phone detected"),
    ("S9_mixed", "Mixed attention and phone"),
    ("S10_decay", "Decay after events stop"),
]

fig, axes = plt.subplots(2, 2, figsize=(5.6, 3.5), sharey=True)
for ax, (key, title) in zip(axes.flat, selected):
    data = by_name[key]
    ax.plot([float(r["t"]) for r in data], [float(r["raw_score"]) for r in data],
            label="Raw", color=NAVY, linewidth=1.2)
    ax.plot([float(r["t"]) for r in data], [float(r["score"]) for r in data],
            label="EMA", color=ACCENT, linestyle="--", linewidth=1.2)
    ax.set_title(title, fontsize=8, color="#17324D", pad=3)
    ax.set_ylim(0, 100)
    ax.set_xlabel("Time (s)", fontsize=7)
    ax.grid(alpha=0.25, linewidth=0.5)
    ax.tick_params(labelsize=6.5)
axes[0, 0].set_ylabel("Score", fontsize=7)
axes[0, 1].legend(fontsize=6.2, frameon=False, loc="lower right")
fig.tight_layout(pad=0.4)
fig.savefig(OUT, dpi=240, bbox_inches="tight", facecolor="white")
print("wrote", OUT)
