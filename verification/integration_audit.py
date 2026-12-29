"""Phase 2/5C integration audit against the running proctoring server.

Exercises the real HTTP surface of the application in the order a candidate
uses it: dashboard -> registration list -> select user (opens camera) ->
monitoring status -> tab-switch event -> report download -> end session.
Read-only probes are run first; the session lifecycle only runs when the camera
is free.

The audit never registers a new identity (that needs a real face) and never
claims a detector result it cannot measure. It records JSON evidence and a
short Markdown summary.

Run (server already started with `python app.py`):
  python verification/integration_audit.py --base http://localhost:5001
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "verification" / "integration"
STATUS_KEYS = {
    "gaze_status", "gaze_confidence", "head_status", "head_direction",
    "blink_rate", "object_detection", "audio", "risk", "avatar", "verification",
}


def get(base, path, timeout=10):
    with urllib.request.urlopen(base + path, timeout=timeout) as r:
        return r.status, r.read(), dict(r.headers)


def post(base, path, data=b"", timeout=30):
    req = urllib.request.Request(base + path, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:  # 409 etc. are valid observations
        return e.code, e.read(), dict(e.headers)


def main() -> int:
    ap = argparse.ArgumentParser()
    # NOTE: on this Windows host `localhost` resolves to ::1 first and the
    # Flask dev server binds IPv4 only, so a literal "localhost" adds a ~2 s
    # IPv6 fallback delay per request. Browsers use happy-eyeballs and do not
    # see this; scripts and the audit should use 127.0.0.1.
    ap.add_argument("--base", default="http://127.0.0.1:5001")
    ap.add_argument("--skip-lifecycle", action="store_true")
    ap.add_argument("--settle", type=float, default=8.0)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    checks = []
    evidence = {}

    def record(name, ok, detail):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        print(("PASS " if ok else "FAIL ") + name + " — " + str(detail)[:160])

    # 1. Static pages and header assets -----------------------------------
    # `/` serves the registration page when no session is active and the
    # dashboard when one is; both are valid states, so accept either marker.
    for path, markers in [
        ("/", ["Student Registration", "Virtual invigilator"]),
        ("/register", ["Start Session"]),
    ]:
        try:
            code, body, _ = get(args.base, path)
            text = body.decode("utf-8", "replace").lower()
            record(f"GET {path} reachable", code == 200, f"status={code}")
            matched = [m for m in markers if m.lower() in text]
            record(f"GET {path} renders a known page", bool(matched),
                   f"matched={matched} len={len(text)}")
        except Exception as e:
            record(f"GET {path}", False, repr(e))

    # 2. Metric endpoints --------------------------------------------------
    latencies = []
    metrics = {}
    for path in ["/status", "/perf_metrics", "/object_metrics", "/audio_metrics",
                 "/head_metrics", "/verification_metrics", "/reading_metrics"]:
        try:
            t0 = time.perf_counter()
            code, body, _ = get(args.base, path)
            latencies.append((time.perf_counter() - t0) * 1000.0)
            data = json.loads(body) if body[:1] in (b"{", b"[") else None
            metrics[path] = data
            record(f"GET {path} 200 JSON", code == 200 and data is not None,
                   f"keys={sorted(data)[:8] if isinstance(data, dict) else type(data).__name__}")
        except Exception as e:
            record(f"GET {path}", False, repr(e))
    if latencies:
        latencies.sort()
        record("metric endpoints respond under 250 ms",
               latencies[-1] < 250,
               f"n={len(latencies)} max={latencies[-1]:.1f} ms")

    status = metrics.get("/status") or {}
    missing = STATUS_KEYS - set(status)
    record("status payload has all documented groups", not missing,
           f"missing={sorted(missing)}")

    perf = metrics.get("/perf_metrics") or {}
    stage = perf.get("stage_ema_ms", {})
    for key in ("eye", "head", "object", "verify", "face_mesh"):
        record(f"perf stage '{key}' present", key in stage, stage.get(key))
    record("analysis_fps reported", "analysis_fps" in perf, perf.get("analysis_fps"))

    # 3. Session lifecycle -------------------------------------------------
    lifecycle = {}
    if not args.skip_lifecycle:
        # Leave any previous session (from an earlier probe or another tab)
        # before starting a clean one, so the camera is not opened twice.
        try:
            current = (metrics.get("/status") or {}).get("verification") or {}
            if current.get("user_id"):
                post(args.base, "/end_session")
                time.sleep(1.5)
                record("pre-existing session closed", True, current.get("user_id"))
        except Exception as e:
            record("close pre-existing session", False, repr(e))

        users = []
        try:
            _, body, _ = get(args.base, "/register")
            users = re.findall(
                r"/start_verification/([0-9a-f]{24})",
                body.decode("utf-8", "replace"))
        except Exception as e:
            record("read student list", False, repr(e))
        record("registered student available", bool(users), users[:1])

        if users:
            started = time.time()
            try:
                code, body, _ = get(args.base, f"/start_verification/{users[0]}")
                record("start_verification starts session", code == 200,
                       f"status={code}")
                dashboard = body.decode("utf-8", "replace")
                record("dashboard includes 3D avatar", "avatar3d" in dashboard.lower(),
                       f"len={len(dashboard)}")
            except Exception as e:
                record("start_verification", False, repr(e))

            samples = []
            deadline = time.time() + args.settle
            while time.time() < deadline:
                try:
                    _, body, _ = get(args.base, "/status")
                    s = json.loads(body)
                    samples.append({
                        "t": round(time.time() - started, 2),
                        "gaze": s.get("gaze_status"),
                        "gaze_confidence": s.get("gaze_confidence"),
                        "head": s.get("head_status"),
                        "score": (s.get("risk") or {}).get("score"),
                        "pending": (s.get("risk") or {}).get("pending_identity"),
                        "avatar_state": (s.get("avatar") or {}).get("state"),
                        "avatar_message": (s.get("avatar") or {}).get("message"),
                        "objects": (s.get("object_detection") or {}).get("objects_detected"),
                    })
                except Exception:
                    pass
                time.sleep(1.0)

            lifecycle["samples"] = samples
            record("status responds during session", len(samples) >= max(2, int(args.settle) - 2),
                   f"samples={len(samples)}")
            gaze_labels = [x.get("gaze") for x in samples]
            # With an empty room the tracker legitimately reports
            # "Not initialized" (no face to calibrate on). Accept either a
            # calibrated label or that documented no-face state, but never a
            # missing/empty field.
            record("gaze status produced",
                   all(g not in (None, "", "No data") for g in gaze_labels),
                   gaze_labels[:3])
            record("gaze calibration state recorded",
                   any(("Looking" in str(g)) or ("Not initialized" in str(g))
                       or ("No Face" in str(g)) for g in gaze_labels),
                   sorted({str(g) for g in gaze_labels}))
            record("avatar state exposed", all(x.get("avatar_state") for x in samples),
                   [x.get("avatar_state") for x in samples][:3])
            record("risk snapshot exposed", all(x.get("score") is not None for x in samples),
                   [x.get("score") for x in samples][:3])

            # Tab switch: while identity is pending the score must stay gated.
            try:
                code, body, _ = post(args.base, "/tab_switch")
                risk = json.loads(body).get("risk", {})
                record("tab_switch accepted", code == 200, f"status={code}")
                record("tab counter increments", risk.get("tab_switch_count", 0) >= 1,
                       risk.get("tab_switch_count"))
                if risk.get("pending_identity"):
                    record("identity gate withholds score", risk.get("score") == 0,
                           risk.get("score"))
                lifecycle["tab_risk"] = risk
            except Exception as e:
                record("tab_switch", False, repr(e))

            # Report generation
            try:
                code, body, headers = get(args.base, "/generate_report", timeout=30)
                record("generate_report returns a PDF",
                       code == 200 and body[:4] == b"%PDF",
                       f"status={code} bytes={len(body)} ctype={headers.get('Content-Type')}")
                if body[:4] == b"%PDF":
                    (OUT / "session_report.pdf").write_bytes(body)
            except Exception as e:
                record("generate_report", False, repr(e))

            # End session and confirm hardware release
            try:
                code, _, _ = post(args.base, "/end_session")
                record("end_session redirects", code in (200, 302), f"status={code}")
                time.sleep(2.0)
                _, body, _ = get(args.base, "/status")
                after = json.loads(body)
                lifecycle["after_end"] = {
                    "audio_active": (after.get("audio") or {}).get("audio_monitoring_active"),
                    "avatar_state": (after.get("avatar") or {}).get("state"),
                }
                record("session ended / audio released",
                       not (after.get("audio") or {}).get("audio_monitoring_active"),
                       lifecycle["after_end"])
            except Exception as e:
                record("end_session", False, repr(e))

    evidence["checks"] = checks
    evidence["lifecycle"] = lifecycle
    evidence["status_snapshot"] = status
    evidence["perf_snapshot"] = perf
    passed = sum(1 for c in checks if c["pass"])
    evidence["summary"] = {"total": len(checks), "passed": passed,
                           "failed": len(checks) - passed}
    (OUT / "integration_audit.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")

    lines = [
        "# Integration audit",
        "",
        f"Target: {args.base}",
        f"Run: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"Checks: {passed}/{len(checks)} passed",
        "",
        "| Check | Result | Detail |",
        "|---|---|---|",
    ]
    for c in checks:
        lines.append(f"| {c['check']} | {'pass' if c['pass'] else 'FAIL'} | {str(c['detail'])[:120]} |")
    (OUT / "integration_audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n{passed}/{len(checks)} checks passed")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
