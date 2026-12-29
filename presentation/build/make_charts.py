"""Presentation charts, drawn from stored results in the deck palette."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parents[1] / "assets"

NAVY = "#17324D"
BLUE = "#2F6690"
LIGHT = "#8FB8D4"
WARM = "#C46A3A"
MUTED = "#5B6672"
GRID = "#E3E8ED"
INK = "#1A1D21"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Calibri", "DejaVu Sans"],
    "font.size": 12,
    "axes.edgecolor": "#C9D1D9",
})


def styl(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#C9D1D9")
        ax.spines[s].set_linewidth(0.9)
    ax.tick_params(colors=MUTED, labelsize=11, length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.9)
    ax.set_axisbelow(True)


def score_chart():
    rows = list(csv.DictReader(open(ROOT / "evaluation" / "results" /
                                    "scoring_traces.csv", encoding="utf-8")))
    data = [r for r in rows if r["scenario"] == "S9_mixed"]
    t = [float(r["t"]) for r in data]
    raw = [float(r["raw_score"]) for r in data]
    ema = [float(r["score"]) for r in data]

    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=260)
    ax.plot(t, raw, color=BLUE, lw=2.4, label="Raw score")
    ax.plot(t, ema, color=WARM, lw=2.4, ls="--", label="Smoothed (EMA)")
    styl(ax)
    ax.set_ylim(0, 80)
    ax.set_xlim(0, 30)
    ax.set_xlabel("Time (s)", color=MUTED, fontsize=11)
    ax.set_ylabel("Risk index (0–100)", color=MUTED, fontsize=11)
    ax.axhline(50, color=NAVY, lw=1.0, ls=":", alpha=0.55)
    ax.text(0.3, 52, "warning boundary", color=NAVY, fontsize=9.5, alpha=0.8)
    ax.legend(frameon=False, fontsize=10.5, loc="upper right")
    ax.text(0.3, 74.5, "Sustained gaze and head (cap 25) + phone (45), then decay",
            color=MUTED, fontsize=9.5)
    ax.set_xlim(0, 31)
    fig.tight_layout(pad=0.4)
    fig.savefig(OUT / "chart-score.png", facecolor="white")
    plt.close(fig)


def fps_chart():
    labels = ["Video capture", "Analysis loop", "Avatar renderer"]
    values = [29.5, 12.7, 29.9]
    colors = [LIGHT, BLUE, NAVY]
    fig, ax = plt.subplots(figsize=(5.6, 2.9), dpi=260)
    y = np.arange(len(labels))[::-1]
    bars = ax.barh(y, values, color=colors, height=0.52)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=12.5, color=INK)
    ax.set_xlim(0, 36)
    ax.set_xlabel("frames per second", color=MUTED, fontsize=11)
    styl(ax)
    ax.xaxis.grid(True, color=GRID, linewidth=0.9)
    ax.yaxis.grid(False)
    for b, v in zip(bars, values):
        ax.text(v + 0.7, b.get_y() + b.get_height() / 2, f"{v:g}",
                va="center", fontsize=13, color=NAVY, fontweight="bold")
    fig.tight_layout(pad=0.4)
    fig.savefig(OUT / "chart-fps.png", facecolor="white")
    plt.close(fig)


def confusion_chart():
    RES = ROOT / "evaluation" / "results" / "gaze_head_s1_test_port"
    gaze = list(csv.DictReader(open(RES / "gaze_predictions.csv", encoding="utf-8")))
    head = list(csv.DictReader(open(RES / "head_predictions.csv", encoding="utf-8")))

    def mat(rows, order):
        idx = {n: i for i, n in enumerate(order)}
        m = np.zeros((len(order), len(order) + 1), dtype=int)
        for r in rows:
            if r["label"] in idx:
                m[idx[r["label"]], idx.get(r["predicted"], len(order))] += 1
        return m

    def draw(ax, m, order, title):
        im = ax.imshow(m, cmap="Blues", aspect="auto", vmin=0)
        labels = [o.replace("_", " ") for o in order] + ["Other"]
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=9)
        ax.set_yticks(range(len(order)))
        ax.set_yticklabels([o.replace("_", " ") for o in order], fontsize=9)
        for i in range(len(order)):
            tot = m[i].sum()
            for j in range(m.shape[1]):
                v = m[i, j]
                ax.text(j, i, f"{v}\n{100*v/tot:.0f}%", ha="center", va="center",
                        fontsize=8.6,
                        color="white" if v > m.max() * 0.55 else INK)
        ax.set_title(title, fontsize=12, color=NAVY, pad=8, fontweight="bold")
        ax.set_xlabel("Predicted", fontsize=10)
        ax.set_ylabel("True", fontsize=10)
        ax.tick_params(length=0)
        return im

    og = ["looking_at_screen", "looking_left", "looking_right", "looking_up"]
    oh = ["head_straight", "looking_left", "looking_right", "looking_up", "looking_down"]
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.3),
                             gridspec_kw={"width_ratios": [1.0, 1.18]})
    draw(axes[0], mat(gaze, og), og, "(a) Gaze — 74.1% (n = 406)")
    draw(axes[1], mat(head, oh), oh, "(b) Head — 19.9% (n = 513)")
    fig.tight_layout(w_pad=2.4)
    fig.savefig(OUT / "chart-confusion.png", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    score_chart()
    fps_chart()
    confusion_chart()
    print("charts written to", OUT)
