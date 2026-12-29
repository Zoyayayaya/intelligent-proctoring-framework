"""Validate avatar state selection, message priority and cooldown behaviour.

This is a deterministic rule/state-machine evaluation. It does not test visual
rendering latency or behavioural deterrence (those require browser/user tests).
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from eval_common import REPO_ROOT, RESULTS_ROOT, save_figure, write_csv, write_json, write_status  # noqa: E402

sys.path.insert(0, str(REPO_ROOT))

from avatar import AvatarController  # noqa: E402


def risk(score, events=(), pending=False, failed=False):
    return {
        "score": score,
        "pending_identity": pending,
        "identity_failed": failed,
        "contributions": [
            {
                "event": event,
                "group": "test",
                "points": 10,
                "active": True,
                "confidence": 1.0,
                "duration_s": 3.0,
            }
            for event in events
        ],
    }


def update(controller, score, events=(), now=1.0, monitoring=None, **kwargs):
    return controller.update(
        risk(score, events=events, **kwargs),
        monitoring=monitoring or {"camera": True, "face_visible": True},
        now=now,
    )


def main() -> None:
    checks = []

    # Boundary mapping, fresh controller for each score.
    for score, expected in ((19, "neutral"), (20, "alert"), (49, "alert"), (50, "warning"), (79, "warning"), (80, "critical"), (100, "critical")):
        controller = AvatarController()
        result = update(controller, score, now=1.0)
        checks.append({
            "check": f"state_at_score_{score}",
            "passed": result["state"] == expected,
            "observed": result["state"],
            "expected": expected,
        })

    # Priority: phone must beat gaze + head.
    controller = AvatarController()
    result = update(controller, 65, events=("gaze_away", "head_away", "phone"), now=1.0)
    checks.append({
        "check": "phone_priority_over_multiple_attention",
        "passed": result["message"] == "Please put your phone away.",
        "observed": result["message"],
        "expected": "Please put your phone away.",
    })

    # Priority: two attention indicators produce the combined message.
    controller = AvatarController()
    result = update(controller, 65, events=("gaze_away", "head_away"), now=1.0)
    checks.append({
        "check": "multiple_attention_message",
        "passed": "appropriate examination posture" in result["message"],
        "observed": result["message"],
        "expected": "message mentions appropriate examination posture",
    })

    # Cooldown: repeated identical message must not increment revision.
    controller = AvatarController()
    first = update(controller, 25, events=("gaze_away",), now=1.0)
    revision = first["message_revision"]
    second = update(controller, 26, events=("gaze_away",), now=2.0)
    checks.append({
        "check": "duplicate_message_not_spammed",
        "passed": second["message_revision"] == revision,
        "observed": [revision, second["message_revision"]],
        "expected": "same revision",
    })

    # Downgrade persistence: warning must not drop immediately at score 49.
    controller = AvatarController()
    update(controller, 65, now=1.0)
    states = []
    for t in range(2, 7):
        states.append(update(controller, 49, now=float(t))["state"])
    checks.append({
        "check": "warning_downgrade_requires_persistence",
        "passed": states[0] == "warning" and states[-1] in {"warning", "alert"},
        "observed": states,
        "expected": "no immediate downgrade; 3 s persistence",
    })

    # Monitoring states must not accuse.
    controller = AvatarController()
    camera_off = controller.update(risk(90, events=("phone",)), monitoring={"camera": False, "face_visible": False}, now=1.0)
    checks.append({
        "check": "camera_off_is_monitoring_not_accusation",
        "passed": camera_off["monitoring"] and "camera unavailable" in camera_off["message"],
        "observed": camera_off,
        "expected": "muted monitoring message",
    })

    controller = AvatarController()
    pending = controller.update(risk(0, pending=True), monitoring={"camera": True, "face_visible": True}, now=1.0)
    checks.append({
        "check": "pending_identity_is_monitoring",
        "passed": pending["monitoring"] and "verification" in pending["message"].lower(),
        "observed": pending,
        "expected": "muted identity-check message",
    })

    # Timeline for a score trajectory: 90 -> 60 -> 10.
    controller = AvatarController()
    timeline = []
    now = 0.0
    for score, duration in ((90, 5), (60, 5), (10, 15)):
        for _ in range(duration):
            now += 1.0
            result = update(controller, score, now=now)
            timeline.append({
                "t": round(now, 2),
                "score_in": score,
                "state": result["state"],
                "label": result["label"],
                "message": result["message"],
                "tone": result["tone"],
                "message_revision": result["message_revision"],
            })

    write_csv(RESULTS_ROOT / "avatar_timeline.csv", timeline)
    write_json(RESULTS_ROOT / "avatar_checks.json", {
        "status": "run",
        "checks": checks,
        "all_passed": all(item["passed"] for item in checks),
    })

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    state_codes = {"neutral": 0, "alert": 1, "warning": 2, "critical": 3}
    fig, ax = plt.subplots(figsize=(8.4, 4.4))
    ax.step(
        [row["t"] for row in timeline],
        [state_codes[row["state"]] for row in timeline],
        where="post",
        color="#1F4E79",
        linewidth=2,
    )
    ax.set_yticks([0, 1, 2, 3], ["neutral", "alert", "warning", "critical"])
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Avatar state")
    ax.set_title("Avatar state timeline for a 90 → 60 → 10 risk trajectory")
    ax.grid(alpha=0.25)
    save_figure(fig, "avatar_state_timeline")
    plt.close(fig)

    write_status("avatar_status.json", {
        "status": "run",
        "checks_passed": sum(1 for item in checks if item["passed"]),
        "checks_total": len(checks),
        "artifacts": [
            "results/avatar_checks.json",
            "results/avatar_timeline.csv",
            "results/figures/avatar_state_timeline.png",
            "results/figures/avatar_state_timeline.pdf",
        ],
        "note": "State/message correctness only; latency and deterrence are separate.",
    })

    print(f"avatar checks: {sum(1 for item in checks if item['passed'])}/{len(checks)} passed")
    for item in checks:
        print(("PASS" if item["passed"] else "FAIL"), item["check"], item["observed"])


if __name__ == "__main__":
    main()
