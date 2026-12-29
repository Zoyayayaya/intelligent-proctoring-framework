"""Validate the event/risk engine against controlled event timelines.

This does NOT evaluate cheating accuracy. It checks whether the implementation
follows its own documented rules: duration weighting, group caps, pulses,
decay, the identity gate, EMA smoothing and category transitions.

Run from the repository root:
    python evaluation/scripts/simulate_scoring.py
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from eval_common import (  # noqa: E402
    REPO_ROOT,
    RESULTS_ROOT,
    save_figure,
    write_csv,
    write_json,
    write_status,
)

sys.path.insert(0, str(REPO_ROOT))

from scoring import ScoringEngine  # noqa: E402


def base_snapshot(**overrides) -> dict:
    snapshot = {
        "verification_status": "Verified",
        "verification_complete": True,
        "verification_confidence": 1.0,
        "verification_elapsed": 10.0,
        "face_count": 1,
        "no_face": False,
        "gaze_away": False,
        "head_away": False,
        "phone_visible": False,
        "phone_confidence": None,
    }
    snapshot.update(overrides)
    return snapshot


def run_scenario(name: str, duration: int, flags_for, tab_at=()):
    engine = ScoringEngine()
    engine.start_session(session_id=name, user_id="synthetic", now=0.0)
    rows = []
    tab_at = set(tab_at)

    for t in range(1, duration + 1):
        if t in tab_at:
            engine.on_tab_switch(now=float(t))
        snapshot = flags_for(t)
        result = engine.update(snapshot, now=float(t))
        contributions = [
            {
                "event": item["event"],
                "points": item["points"],
                "active": item["active"],
                "duration_s": item["duration_s"],
            }
            for item in result.get("contributions", [])
        ]
        rows.append({
            "scenario": name,
            "t": t,
            "gaze_away": int(bool(snapshot["gaze_away"])),
            "head_away": int(bool(snapshot["head_away"])),
            "phone_visible": int(bool(snapshot["phone_visible"])),
            "multiple_faces": int(snapshot["face_count"] > 1),
            "no_face": int(bool(snapshot["no_face"])),
            "score": result["score"],
            "raw_score": result["raw_score"],
            "category": result["category"],
            "pending_identity": int(bool(result["pending_identity"])),
            "identity_ok": int(bool(result["identity_ok"])),
            "identity_failed": int(bool(result["identity_failed"])),
            "contributions": ";".join(
                f"{item['event']}={item['points']}({int(item['active'])})"
                for item in contributions
            ),
            "identity_group": result["group_scores"]["identity"],
            "attention_group": result["group_scores"]["attention"],
            "objects_group": result["group_scores"]["objects"],
            "context_group": result["group_scores"]["context"],
            "tab_switch_count": result["tab_switch_count"],
        })
    return rows, engine


def neutral(_t: int) -> dict:
    return base_snapshot()


def brief_gaze(t: int) -> dict:
    return base_snapshot(gaze_away=(t == 10))


def sustained_gaze(t: int) -> dict:
    return base_snapshot(gaze_away=(5 <= t <= 15))


def sustained_head(t: int) -> dict:
    return base_snapshot(head_away=(5 <= t <= 15))


def phone(t: int) -> dict:
    return base_snapshot(phone_visible=(5 <= t <= 10), phone_confidence=0.9)


def multiple_faces(t: int) -> dict:
    return base_snapshot(face_count=2 if 5 <= t <= 15 else 1)


def face_absent(t: int) -> dict:
    return base_snapshot(no_face=(5 <= t <= 20))


def mixed(t: int) -> dict:
    return base_snapshot(
        gaze_away=(5 <= t <= 15),
        head_away=(5 <= t <= 15),
        phone_visible=(8 <= t <= 12),
        phone_confidence=0.9,
    )


def decay_only(t: int) -> dict:
    return base_snapshot(gaze_away=(5 <= t <= 15))


def flicker(t: int) -> dict:
    # One-second present / one-second absent around the event boundary.
    return base_snapshot(gaze_away=(10 <= t <= 25 and t % 2 == 0))


def identity_failure(t: int) -> dict:
    if t == 1:
        return base_snapshot()
    status = "Failed" if t in (2, 3, 125, 126) else "Verified"
    return base_snapshot(verification_status=status)


def pending_identity(t: int) -> dict:
    return base_snapshot(
        verification_status=None,
        verification_complete=False,
        verification_elapsed=float(min(t, 21)),
    )


def main() -> None:
    scenarios = {
        "S0_neutral": (60, neutral, ()),
        "S1_brief_gaze": (25, brief_gaze, ()),
        "S2_sustained_gaze": (25, sustained_gaze, ()),
        "S3_sustained_head": (25, sustained_head, ()),
        "S4_phone": (20, phone, ()),
        "S5_multiple_faces": (25, multiple_faces, ()),
        "S6_face_absent": (30, face_absent, ()),
        "S7_identity_failure": (135, identity_failure, ()),
        "S8_tab_switches": (25, neutral, (5, 10, 15)),
        "S9_mixed": (30, mixed, ()),
        "S10_decay": (60, decay_only, ()),
        "S11_flicker": (35, flicker, ()),
        "S12_pending_identity": (25, pending_identity, ()),
    }

    all_rows = []
    traces = {}
    checks = []

    for name, (duration, flags, tab_at) in scenarios.items():
        rows, engine = run_scenario(name, duration, flags, tab_at)
        traces[name] = rows
        all_rows.extend(rows)

    # Invariant checks are deliberately about implementation rules, not cheating.
    by_name = {name: rows for name, rows in traces.items()}

    def max_raw(name):
        return max(row["raw_score"] for row in by_name[name])

    def at(name, t):
        return next(row for row in by_name[name] if row["t"] == t)

    checks.append({
        "check": "neutral_session_stays_at_zero",
        "passed": max_raw("S0_neutral") == 0,
        "observed": max_raw("S0_neutral"),
        "expected": 0,
    })
    checks.append({
        "check": "brief_gaze_has_no_duration_factor",
        "passed": at("S1_brief_gaze", 10)["attention_group"] == 0,
        "observed": at("S1_brief_gaze", 10)["attention_group"],
        "expected": 0,
    })
    checks.append({
        "check": "sustained_gaze_reaches_weight_15",
        "passed": at("S2_sustained_gaze", 15)["attention_group"] == 15,
        "observed": at("S2_sustained_gaze", 15)["attention_group"],
        "expected": 15,
    })
    checks.append({
        "check": "attention_group_caps_at_25",
        "passed": at("S9_mixed", 15)["attention_group"] == 25,
        "observed": at("S9_mixed", 15)["attention_group"],
        "expected": 25,
    })
    checks.append({
        "check": "phone_reaches_weight_45",
        "passed": at("S4_phone", 10)["objects_group"] == 45,
        "observed": at("S4_phone", 10)["objects_group"],
        "expected": 45,
    })
    checks.append({
        "check": "mixed_attention_and_phone_combine",
        "passed": (
            at("S9_mixed", 13)["attention_group"] > 0
            and at("S9_mixed", 13)["objects_group"] > 0
            and at("S9_mixed", 13)["raw_score"] > 50
        ),
        "observed": {
            "attention": at("S9_mixed", 13)["attention_group"],
            "objects": at("S9_mixed", 13)["objects_group"],
            "raw": at("S9_mixed", 13)["raw_score"],
        },
        "expected": "both groups contribute; raw > 50",
    })
    checks.append({
        "check": "three_tab_switches_cap_at_30",
        "passed": (
            at("S8_tab_switches", 25)["context_group"] <= 30
            and at("S8_tab_switches", 25)["tab_switch_count"] == 3
        ),
        "observed": {
            "context": at("S8_tab_switches", 25)["context_group"],
            "tab_count": at("S8_tab_switches", 25)["tab_switch_count"],
        },
        "expected": "context <= 30, tab count 3",
    })
    checks.append({
        "check": "score_decays_after_gaze_ends",
        "passed": at("S10_decay", 40)["score"] < at("S10_decay", 16)["score"],
        "observed": [at("S10_decay", 16)["score"], at("S10_decay", 40)["score"]],
        "expected": "later score lower",
    })
    checks.append({
        "check": "identity_gate_pending_score_withheld",
        "passed": (
            at("S12_pending_identity", 10)["pending_identity"] == 1
            and at("S12_pending_identity", 10)["identity_ok"] == 0
        ),
        "observed": {
            "pending": at("S12_pending_identity", 10)["pending_identity"],
            "identity_ok": at("S12_pending_identity", 10)["identity_ok"],
        },
        "expected": "pending=1, identity_ok=0",
    })
    checks.append({
        "check": "identity_failure_pulse_created",
        "passed": any("identity_failure" in row["contributions"] for row in by_name["S7_identity_failure"]),
        "observed": [row["contributions"] for row in by_name["S7_identity_failure"] if "identity_failure" in row["contributions"]],
        "expected": "at least one identity_failure pulse",
    })
    checks.append({
        "check": "categories_are_within_defined_bands",
        "passed": all(
            row["category"] in {"Normal", "Low", "Moderate", "High", "Critical"}
            for row in all_rows
        ),
        "observed": sorted({row["category"] for row in all_rows}),
        "expected": ["Normal", "Low", "Moderate", "High", "Critical"],
    })

    RESULTS_ROOT.mkdir(parents=True, exist_ok=True)
    write_csv(RESULTS_ROOT / "scoring_traces.csv", all_rows)
    write_json(RESULTS_ROOT / "scoring_checks.json", {
        "status": "run",
        "scenario_count": len(scenarios),
        "checks": checks,
        "all_passed": all(item["passed"] for item in checks),
    })

    # Publication-quality trace plot: raw vs smoothed for four representative scenarios.
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    selected = ["S2_sustained_gaze", "S4_phone", "S9_mixed", "S10_decay"]
    fig, axes = plt.subplots(2, 2, figsize=(10.0, 7.0), sharex=False)
    for ax, name in zip(axes.flat, selected):
        rows = by_name[name]
        ax.plot([r["t"] for r in rows], [r["raw_score"] for r in rows], label="Raw score", color="#1F4E79")
        ax.plot([r["t"] for r in rows], [r["score"] for r in rows], label="EMA score", color="#B23A48", linestyle="--")
        ax.set_title(name.replace("_", " "))
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Score")
        ax.set_ylim(0, 100)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=7)
    fig.suptitle("Risk-score progression under controlled event sequences")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    save_figure(fig, "scoring_progression")
    plt.close(fig)

    write_status("scoring_status.json", {
        "status": "run",
        "checks_passed": sum(1 for item in checks if item["passed"]),
        "checks_total": len(checks),
        "scenario_count": len(scenarios),
        "artifacts": [
            "results/scoring_traces.csv",
            "results/scoring_checks.json",
            "results/figures/scoring_progression.png",
            "results/figures/scoring_progression.pdf",
        ],
        "note": "Rule-conformance validation only; not cheating accuracy.",
    })

    print(f"scoring checks: {sum(1 for item in checks if item['passed'])}/{len(checks)} passed")
    for item in checks:
        print(("PASS" if item["passed"] else "FAIL"), item["check"], item["observed"])


if __name__ == "__main__":
    main()
