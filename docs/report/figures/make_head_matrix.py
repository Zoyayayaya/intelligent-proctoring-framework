"""Build a report-friendly head confusion matrix (5 protocol classes + Other)."""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
rows = list(csv.DictReader(open(
    ROOT / "evaluation" / "results" / "gaze_head_s1_test_port" / "head_predictions.csv",
    encoding="utf-8")))

order = ["head_straight", "looking_left", "looking_right", "looking_up", "looking_down"]
cols = order + ["Other (tilt / slight)"]
index = {name: i for i, name in enumerate(order)}
matrix = np.zeros((len(order), len(cols)), dtype=int)

for row in rows:
    true = row["label"]
    pred = row["predicted"]
    if true not in index:
        continue
    j = index.get(pred, len(order))
    matrix[index[true], j] += 1

fig, ax = plt.subplots(figsize=(6.4, 3.6))
im = ax.imshow(matrix, cmap="Blues", aspect="auto")
ax.set_xticks(range(len(cols)))
ax.set_xticklabels([c.replace("_", " ") for c in cols], rotation=30, ha="right", fontsize=7)
ax.set_yticks(range(len(order)))
ax.set_yticklabels([o.replace("_", " ") for o in order], fontsize=7)
for i in range(len(order)):
    total = matrix[i].sum()
    for j in range(len(cols)):
        value = matrix[i, j]
        if value:
            pct = 100 * value / total if total else 0
            ax.text(j, i, f"{value}\n({pct:.0f}%)", ha="center", va="center",
                    fontsize=6.5, color="white" if value > matrix.max() * 0.55 else "#1B1F24")
ax.set_xlabel("Predicted", fontsize=8)
ax.set_ylabel("True", fontsize=8)
ax.set_title("Head confusion matrix (s1, five protocol classes)", fontsize=9)
fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02).ax.tick_params(labelsize=7)
fig.tight_layout()
out = ROOT / "docs" / "report" / "figures" / "head_confusion_protocol.png"
fig.savefig(out, dpi=220, bbox_inches="tight", facecolor="white")
print("wrote", out)
