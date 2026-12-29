"""Collect real-time system metrics from a running proctoring server.

This script does not start or modify the application. It polls /perf_metrics and,
optionally, the server process CPU/RSS through psutil (if installed).

Run while the app is live:
    python evaluation/scripts/eval_system.py --seconds 60 --out evaluation/results/system

The output contains only values returned by the running server or the OS. If the
server is not running, the script exits without writing invented results.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from eval_common import REPO_ROOT, RESULTS_ROOT, save_figure, write_csv, write_json, write_status  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:5001")
    parser.add_argument("--seconds", type=float, default=60.0)
    parser.add_argument("--interval", type=float, default=0.5)
    parser.add_argument("--pid", type=int, default=None, help="Optional server PID for CPU/RSS.")
    parser.add_argument("--out", type=Path, default=RESULTS_ROOT / "system")
    args = parser.parse_args()

    try:
        import json
        import urllib.request
    except ImportError:
        raise SystemExit("Python standard library is unavailable")

    psutil = None
    if args.pid is not None:
        try:
            import psutil as psutil_module
            psutil = psutil_module
        except ImportError:
            print("psutil not installed: CPU/RSS will be reported as unavailable")

    rows = []
    started = time.time()
    process = psutil.Process(args.pid) if psutil is not None else None

    while time.time() - started < args.seconds:
        url = args.base_url.rstrip("/") + "/perf_metrics"
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            raise SystemExit(f"Could not read {url}: {exc}")
        row = {
            "t": round(time.time() - started, 3),
            "capture_fps": payload.get("capture_fps"),
            "analysis_fps": payload.get("analysis_fps"),
            "processed_frames": payload.get("processed_frames"),
            "dropped_frames": payload.get("dropped_frames"),
            "last_frame_latency_ms": payload.get("last_frame_latency_ms"),
            "object_runs": payload.get("object_runs"),
            "verification_runs": payload.get("verification_runs"),
            "camera": payload.get("components", {}).get("camera"),
        }
        stage = payload.get("stage_ema_ms", {})
        for key, value in stage.items():
            row[f"stage_{key}_ms"] = value
        if process is not None:
            row["cpu_percent"] = process.cpu_percent(interval=None)
            row["rss_mb"] = process.memory_info().rss / (1024 ** 2)
        rows.append(row)
        time.sleep(args.interval)

    if not rows:
        raise SystemExit("No /perf_metrics samples collected")

    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "perf_timeseries.csv", rows)
    first = rows[0]
    last = rows[-1]
    write_json(args.out / "perf_summary.json", {
        "status": "run",
        "base_url": args.base_url,
        "seconds": args.seconds,
        "interval": args.interval,
        "samples": len(rows),
        "capture_fps_mean": round(statistics.mean(
            [row["capture_fps"] for row in rows if row["capture_fps"] is not None]), 4),
        "analysis_fps_mean": round(statistics.mean(
            [row["analysis_fps"] for row in rows if row["analysis_fps"] is not None]), 4),
        "dropped_frames_total": max(0, int(last["dropped_frames"] or 0) - int(first["dropped_frames"] or 0)),
        "object_runs_total": max(0, int(last["object_runs"] or 0) - int(first["object_runs"] or 0)),
        "verification_runs_total": max(0, int(last["verification_runs"] or 0) - int(first["verification_runs"] or 0)),
        "cpu_percent_mean": round(statistics.mean(
            [row["cpu_percent"] for row in rows if "cpu_percent" in row]), 4) if any(
                "cpu_percent" in row for row in rows) else None,
        "rss_mb_mean": round(statistics.mean(
            [row["rss_mb"] for row in rows if "rss_mb" in row]), 4) if any(
                "rss_mb" in row for row in rows) else None,
        "note": "Server-reported metrics; CPU/RSS only when psutil and --pid are supplied.",
    })

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    times = [row["t"] for row in rows]
    fig, axes = plt.subplots(1, 2, figsize=(10.0, 4.2))
    axes[0].plot(times, [row["capture_fps"] for row in rows], label="Capture FPS", color="#1F4E79")
    axes[0].plot(times, [row["analysis_fps"] for row in rows], label="Analysis FPS", color="#B23A48")
    axes[0].set_xlabel("Time (s)")
    axes[0].set_ylabel("FPS")
    axes[0].set_title("Capture and analysis throughput")
    axes[0].grid(alpha=0.25)
    axes[0].legend()

    for key in ("stage_face_mesh_ms", "stage_eye_ms", "stage_head_ms", "stage_object_ms", "stage_verify_ms"):
        if key in rows[0]:
            axes[1].plot(times, [row[key] for row in rows], label=key.replace("stage_", "").replace("_ms", ""))
    axes[1].set_xlabel("Time (s)")
    axes[1].set_ylabel("EMA latency (ms)")
    axes[1].set_title("Per-component latency")
    axes[1].grid(alpha=0.25)
    axes[1].legend(fontsize=7)
    save_figure(fig, "system_performance")
    plt.close(fig)

    write_status("system_status.json", {"status": "run", "samples": len(rows)})
    print(f"system: {len(rows)} samples written to {args.out}")


if __name__ == "__main__":
    main()
