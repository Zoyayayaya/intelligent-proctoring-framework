"""Evaluate face verification with identity-disjoint genuine/impostor pairs.

Annotation CSV schema:
    image_a,image_b,label,identity_a,identity_b,split,quality

- label: 1 = genuine pair, 0 = impostor pair
- split: train | validation | test
- identity_a / identity_b: required for leakage checks
- quality: optional label (clear, blurred, dark, occluded)

The script encodes each image with the same dlib/face_recognition path used by
FaceVerifier, computes Euclidean distance, and sweeps the threshold. Threshold
selection uses validation only; the test split is never used for tuning.

Run:
    python evaluation/scripts/eval_face.py \
        --pairs evaluation/annotations/face_pairs.csv \
        --out evaluation/results/face
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from eval_common import (  # noqa: E402
    REPO_ROOT,
    classification_report,
    pr_curve_figure,
    require_file,
    read_csv,
    roc_curve_figure,
    save_figure,
    write_csv,
    write_json,
    write_status,
)

sys.path.insert(0, str(REPO_ROOT))

import numpy as np  # noqa: E402
import face_recognition  # noqa: E402

from faceverifier import FaceVerifier  # noqa: E402


def make_encoder():
    """Create a FaceVerifier without MongoDB, solely for preprocessing/encoding."""
    verifier = FaceVerifier.__new__(FaceVerifier)
    verifier.logger = logging.getLogger("evaluation.face")
    verifier.face_encoding_model = "hog"
    verifier.detection_upsample = 0
    verifier.detection_scale = 1.0
    verifier.live_encoding_samples = 1
    verifier.last_face_count = 0
    return verifier


def encode_cached(path: str, verifier, cache: dict):
    if path in cache:
        return cache[path]
    image = face_recognition.load_image_file(path)
    encoding = verifier.get_best_face_encoding(image, num_samples=1)
    cache[path] = encoding
    return encoding


def threshold_for_validation(rows, cache, verifier, fixed_threshold: float | None):
    validation = [row for row in rows if row["split"] == "validation"]
    if fixed_threshold is not None or not validation:
        return fixed_threshold if fixed_threshold is not None else 0.5, "fixed"

    distances = []
    labels = []
    for row in validation:
        encoding_a = encode_cached(row["image_a"], verifier, cache)
        encoding_b = encode_cached(row["image_b"], verifier, cache)
        if encoding_a is None or encoding_b is None:
            continue
        distances.append(float(face_recognition.face_distance([encoding_a], encoding_b)[0]))
        labels.append(int(row["label"]))

    if not distances:
        return 0.5, "fixed_no_validation_encodings"

    best = (0.5, -1.0)
    for threshold in np.linspace(0.0, 1.0, 201):
        predictions = [1 if distance <= threshold else 0 for distance in distances]
        # Balanced accuracy is robust to pair imbalance.
        tp = sum(1 for y, p in zip(labels, predictions) if y == 1 and p == 1)
        tn = sum(1 for y, p in zip(labels, predictions) if y == 0 and p == 0)
        fp = sum(1 for y, p in zip(labels, predictions) if y == 0 and p == 1)
        fn = sum(1 for y, p in zip(labels, predictions) if y == 1 and p == 0)
        tpr = tp / (tp + fn) if (tp + fn) else 0.0
        tnr = tn / (tn + fp) if (tn + fp) else 0.0
        score = (tpr + tnr) / 2.0
        if score > best[1]:
            best = (float(threshold), float(score))
    return best[0], "validation_balanced_accuracy"


def pair_rows(rows, split, threshold, cache, verifier):
    output = []
    y_true = []
    scores = []
    failures = []
    for row in rows:
        if row["split"] != split:
            continue
        encoding_a = encode_cached(row["image_a"], verifier, cache)
        encoding_b = encode_cached(row["image_b"], verifier, cache)
        if encoding_a is None or encoding_b is None:
            failures.append({
                "image_a": row["image_a"],
                "image_b": row["image_b"],
                "reason": "no_face_detected",
                "identity_a": row.get("identity_a", ""),
                "identity_b": row.get("identity_b", ""),
            })
            continue
        distance = float(face_recognition.face_distance([encoding_a], encoding_b)[0])
        confidence = 1.0 - distance  # similarity, not a probability
        prediction = 1 if distance <= threshold else 0
        y_true.append(int(row["label"]))
        scores.append(confidence)
        output.append({
            "image_a": row["image_a"],
            "image_b": row["image_b"],
            "identity_a": row.get("identity_a", ""),
            "identity_b": row.get("identity_b", ""),
            "quality": row.get("quality", ""),
            "label": int(row["label"]),
            "distance": round(distance, 6),
            "similarity": round(confidence, 6),
            "threshold": threshold,
            "predicted": prediction,
        })
    return output, y_true, scores, failures


def identity_leakage(rows):
    """Fail if the same identity appears in different splits."""
    split_by_identity: dict[str, set[str]] = {}
    for row in rows:
        for key in ("identity_a", "identity_b"):
            identity = row.get(key, "").strip()
            if identity:
                split_by_identity.setdefault(identity, set()).add(row["split"])
    return sorted(identity for identity, splits in split_by_identity.items() if len(splits) > 1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "evaluation" / "results" / "face")
    parser.add_argument("--fixed-threshold", type=float, default=None)
    args = parser.parse_args()

    path = require_file(args.pairs, "face pair CSV")
    rows = read_csv(path)
    if not rows:
        raise SystemExit(f"No rows in {path}")

    leaks = identity_leakage(rows)
    if leaks:
        raise SystemExit(
            "Identity leakage across splits: " + ", ".join(leaks) +
            ". Fix the split before evaluating."
        )

    verifier = make_encoder()
    cache = {}
    threshold, threshold_source = threshold_for_validation(rows, cache, verifier, args.fixed_threshold)

    output, y_true, scores, failures = pair_rows(rows, "test", threshold, cache, verifier)
    if not y_true:
        raise SystemExit("No scored test pairs. Check paths, face detection and split labels.")

    predictions = [1 if score >= 1.0 - threshold else 0 for score in scores]
    report = classification_report(
        [str(value) for value in y_true],
        [str(value) for value in predictions],
        ["0", "1"],
    )
    # Derive FAR/FRR explicitly from the confusion matrix.
    matrix = report["confusion_matrix"]
    tn, fp = matrix[0][0], matrix[0][1]
    fn, tp = matrix[1][0], matrix[1][1]
    far = fp / (fp + tn) if (fp + tn) else 0.0
    frr = fn / (fn + tp) if (fn + tp) else 0.0

    roc = roc_curve_figure(y_true, scores, "Face verification ROC", "face_roc")
    pr = pr_curve_figure(y_true, scores, "Face verification precision–recall", "face_precision_recall")

    # Threshold sweep on test is descriptive only; selection was validation-only.
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    sweep = []
    for value in np.linspace(0.0, 1.0, 101):
        pred = [1 if score >= (1.0 - value) else 0 for score in scores]
        tp_i = sum(1 for y, p in zip(y_true, pred) if y == 1 and p == 1)
        tn_i = sum(1 for y, p in zip(y_true, pred) if y == 0 and p == 0)
        fp_i = sum(1 for y, p in zip(y_true, pred) if y == 0 and p == 1)
        fn_i = sum(1 for y, p in zip(y_true, pred) if y == 1 and p == 0)
        sweep.append({
            "threshold": round(float(value), 4),
            "far": round(fp_i / (fp_i + tn_i), 6) if (fp_i + tn_i) else 0.0,
            "frr": round(fn_i / (fn_i + tp_i), 6) if (fn_i + tp_i) else 0.0,
        })
    fig, ax = plt.subplots(figsize=(6.0, 4.6))
    ax.plot([row["threshold"] for row in sweep], [row["far"] for row in sweep], label="FAR", color="#B23A48")
    ax.plot([row["threshold"] for row in sweep], [row["frr"] for row in sweep], label="FRR", color="#1F4E79")
    ax.axvline(threshold, color="#555555", linestyle="--", label=f"selected = {threshold:.3f}")
    ax.set_xlabel("Distance threshold (match if distance ≤ threshold)")
    ax.set_ylabel("Rate")
    ax.set_title("Face verification FAR and FRR sweep (test; descriptive)")
    ax.grid(alpha=0.25)
    ax.legend()
    save_figure(fig, "face_threshold_sweep")
    plt.close(fig)

    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "face_pairs_scored.csv", output)
    write_json(args.out / "face_metrics.json", {
        "status": "run",
        "threshold": round(threshold, 6),
        "threshold_source": threshold_source,
        "n_test_pairs": len(output),
        "n_failures": len(failures),
        "failures": failures,
        "confusion": {
            "tn": tn, "fp": fp, "fn": fn, "tp": tp,
        },
        "far": round(far, 6),
        "frr": round(frr, 6),
        "accuracy": report["accuracy"],
        "accuracy_ci95": report["accuracy_ci95"],
        "roc_auc": roc["roc_auc"],
        "average_precision": pr["average_precision"],
        "confidence_type": "1 - dlib Euclidean distance; a similarity score, not a probability",
        "identity_leakage": leaks,
    })
    write_status("face_status.json", {
        "status": "run",
        "threshold": round(threshold, 6),
        "n_test_pairs": len(output),
        "far": round(far, 6),
        "frr": round(frr, 6),
        "accuracy": report["accuracy"],
        "roc_auc": roc["roc_auc"],
        "average_precision": pr["average_precision"],
    })

    print(f"face: n={len(output)} FAR={far:.4f} FRR={frr:.4f} "
          f"accuracy={report['accuracy']:.4f} AUC={roc['roc_auc']:.4f}")


if __name__ == "__main__":
    main()
