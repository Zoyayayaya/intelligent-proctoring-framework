"""Shared utilities for the offline proctoring evaluation harness.

Nothing in this module imports or modifies the running application state.
Evaluation scripts import the existing detector classes and read their outputs.
"""

from __future__ import annotations

import csv
import json
import math
import os
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parents[2]
EVAL_ROOT = REPO_ROOT / "evaluation"
RESULTS_ROOT = EVAL_ROOT / "results"
FIGURES_ROOT = RESULTS_ROOT / "figures"
ANNOTATIONS_ROOT = EVAL_ROOT / "annotations"

# Keep these paths explicit so a result file can always be traced to its run.
assert REPO_ROOT.name == "intelligent-proctoring-framework"


def ensure_dirs() -> None:
    for path in (RESULTS_ROOT, FIGURES_ROOT):
        path.mkdir(parents=True, exist_ok=True)


def load_json(path: str | os.PathLike[str]) -> Any:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: str | os.PathLike[str], payload: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True, default=str)
        handle.write("\n")


def read_csv(path: str | os.PathLike[str]) -> list[dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: str | os.PathLike[str], rows: Iterable[dict[str, Any]], fields: list[str] | None = None) -> None:
    rows = list(rows)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0].keys()) if rows else []
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def require_file(path: str | os.PathLike[str], label: str) -> Path:
    path = Path(path)
    if not path.exists():
        raise SystemExit(
            f"Missing {label}: {path}\n"
            "This evaluation cannot run without the labelled input described in "
            "evaluation/README.md. No metric will be invented."
        )
    return path


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson interval for a binomial proportion."""
    if total <= 0:
        return 0.0, 0.0
    p = successes / total
    denominator = 1.0 + z * z / total
    centre = (p + z * z / (2.0 * total)) / denominator
    margin = z * math.sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total)) / denominator
    return max(0.0, centre - margin), min(1.0, centre + margin)


def safe_div(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def classification_report(y_true: list[str], y_pred: list[str], labels: list[str]) -> dict[str, Any]:
    """Accuracy, macro/weighted P/R/F1 and confusion matrix without requiring sklearn."""
    label_set = list(labels)
    for value in y_true + y_pred:
        if value not in label_set:
            label_set.append(value)

    n = len(y_true)
    confusion = [[0 for _ in label_set] for _ in label_set]
    index = {label: i for i, label in enumerate(label_set)}
    for truth, prediction in zip(y_true, y_pred):
        confusion[index[truth]][index[prediction]] += 1

    per_class: dict[str, dict[str, float]] = {}
    for label in label_set:
        i = index[label]
        tp = confusion[i][i]
        fp = sum(confusion[r][i] for r in range(len(label_set)) if r != i)
        fn = sum(confusion[i][c] for c in range(len(label_set)) if c != i)
        precision = safe_div(tp, tp + fp)
        recall = safe_div(tp, tp + fn)
        f1 = safe_div(2 * precision * recall, precision + recall)
        support = sum(confusion[i])
        per_class[label] = {
            "precision": round(precision, 6),
            "recall": round(recall, 6),
            "f1": round(f1, 6),
            "support": support,
        }

    accuracy = safe_div(sum(confusion[i][i] for i in range(len(label_set))), n)
    macro = {
        key: round(sum(per_class[label][key] for label in label_set) / len(label_set), 6)
        for key in ("precision", "recall", "f1")
    }
    weighted = {
        key: round(
            sum(per_class[label][key] * per_class[label]["support"] for label in label_set) / n,
            6,
        )
        for key in ("precision", "recall", "f1")
    } if n else {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    return {
        "n": n,
        "labels": label_set,
        "accuracy": round(accuracy, 6),
        "macro": macro,
        "weighted": weighted,
        "per_class": per_class,
        "confusion_matrix": confusion,
        "accuracy_ci95": [round(v, 6) for v in wilson_interval(
            sum(confusion[i][i] for i in range(len(label_set))), n)],
    }


def save_figure(fig, name: str, dpi: int = 300) -> None:
    """Save a matplotlib figure as PNG and PDF, with no display backend."""
    import matplotlib
    matplotlib.use("Agg")
    ensure_dirs()
    png = FIGURES_ROOT / f"{name}.png"
    pdf = FIGURES_ROOT / f"{name}.pdf"
    fig.savefig(png, dpi=dpi, bbox_inches="tight", facecolor="white")
    fig.savefig(pdf, bbox_inches="tight", facecolor="white")
    print(f"saved {png}")
    print(f"saved {pdf}")


def confusion_figure(matrix: list[list[int]], labels: list[str], title: str, name: str) -> None:
    import matplotlib.pyplot as plt
    import numpy as np

    array = np.asarray(matrix, dtype=float)
    row_sums = array.sum(axis=1, keepdims=True)
    normalised = np.divide(array, row_sums, out=np.zeros_like(array), where=row_sums != 0)

    fig, ax = plt.subplots(figsize=(7.2, 6.0))
    image = ax.imshow(normalised, cmap="Blues", vmin=0.0, vmax=1.0)
    ax.set_xticks(range(len(labels)), labels, rotation=35, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("Predicted label")
    ax.set_ylabel("True label")
    ax.set_title(title)
    for i in range(len(labels)):
        for j in range(len(labels)):
            colour = "white" if normalised[i, j] > 0.55 else "#111111"
            ax.text(j, i, f"{int(array[i, j])}\n({normalised[i, j] * 100:.0f}%)",
                    ha="center", va="center", color=colour, fontsize=8)
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04, label="Row-normalised rate")
    save_figure(fig, name)
    plt.close(fig)


def pr_curve_figure(y_true: list[int], scores: list[float], title: str, name: str) -> dict[str, float]:
    """Precision-recall curve and all-point average precision. Labels must be 0/1.

    Implemented without sklearn so the harness runs in the project environment.
    """
    import matplotlib.pyplot as plt

    if not y_true:
        raise SystemExit("Cannot draw a PR curve without labelled scores")
    positives = sum(1 for value in y_true if value == 1)
    if positives == 0:
        raise SystemExit("Cannot compute AP without positive examples")

    ranked = sorted(zip(scores, y_true), key=lambda pair: pair[0], reverse=True)
    tp = fp = 0
    points = [(0.0, 1.0)]
    for _, label in ranked:
        if label == 1:
            tp += 1
        else:
            fp += 1
        points.append((tp / positives, tp / (tp + fp)))

    ap = 0.0
    previous_recall = 0.0
    for recall, precision in points:
        ap += max(0.0, recall - previous_recall) * precision
        previous_recall = max(previous_recall, recall)

    fig, ax = plt.subplots(figsize=(6.4, 5.0))
    ax.plot([point[0] for point in points], [point[1] for point in points],
            label=f"AP = {ap:.3f}", color="#1F4E79", drawstyle="steps-post")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.02)
    ax.set_title(title)
    ax.grid(alpha=0.25)
    ax.legend(loc="lower left")
    save_figure(fig, name)
    plt.close(fig)
    return {"average_precision": round(ap, 6)}


def roc_curve_figure(y_true: list[int], scores: list[float], title: str, name: str) -> dict[str, float]:
    """ROC/AUC from a continuous decision score, never from hard labels."""
    import matplotlib.pyplot as plt

    if not y_true:
        raise SystemExit("Cannot draw an ROC curve without labelled scores")
    positives = sum(1 for value in y_true if value == 1)
    negatives = len(y_true) - positives
    if positives == 0 or negatives == 0:
        raise SystemExit("ROC requires both positive and negative examples")

    ranked = sorted(zip(scores, y_true), key=lambda pair: pair[0], reverse=True)
    tp = fp = 0
    points = [(0.0, 0.0)]
    for _, label in ranked:
        if label == 1:
            tp += 1
        else:
            fp += 1
        points.append((fp / negatives, tp / positives))
    points.append((1.0, 1.0))

    auc_value = 0.0
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        auc_value += (x1 - x0) * (y0 + y1) / 2.0

    fig, ax = plt.subplots(figsize=(6.0, 5.4))
    ax.plot([point[0] for point in points], [point[1] for point in points],
            label=f"AUC = {auc_value:.3f}", color="#1F4E79", drawstyle="steps-post")
    ax.plot([0, 1], [0, 1], linestyle="--", color="#888888", linewidth=1)
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.02)
    ax.set_title(title)
    ax.grid(alpha=0.25)
    ax.legend(loc="lower right")
    save_figure(fig, name)
    plt.close(fig)
    return {"roc_auc": round(auc_value, 6)}


def bar_metrics_figure(report: dict[str, Any], title: str, name: str) -> None:
    import matplotlib.pyplot as plt
    import numpy as np

    labels = report["labels"]
    metrics = ("precision", "recall", "f1")
    x = np.arange(len(labels))
    width = 0.25
    fig, ax = plt.subplots(figsize=(max(7.0, len(labels) * 1.3), 5.0))
    for offset, metric in enumerate(metrics):
        values = [report["per_class"][label][metric] for label in labels]
        ax.bar(x + (offset - 1) * width, values, width, label=metric.title())
    ax.set_xticks(x, labels, rotation=25, ha="right")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score")
    ax.set_title(title)
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    save_figure(fig, name)
    plt.close(fig)


def write_status(name: str, payload: dict[str, Any]) -> None:
    write_json(RESULTS_ROOT / name, payload)
