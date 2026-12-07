"""Runtime configuration for the proctoring framework.

All values can be overridden with environment variables (prefix ``IPF_``), so
deployments can tune cadence and quality without touching the detection code.
Example::

    set IPF_ANALYSIS_FPS=10
    set IPF_OBJECT_INTERVAL=2.0
    set IPF_STREAM_FPS=10

Defaults preserve the original behaviour closely, but reduce the measured
bottlenecks (face verification cost, redundant face-mesh inference, duplicate
camera reads, redundant JPEG encoding).
"""

import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # python-dotenv is optional; environment variables still work without it.
    pass


def _get(name, default, cast):
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return cast(raw)
    except (TypeError, ValueError):
        return default


def _bool(value):
    return str(value).strip().lower() in ("1", "true", "yes", "on", "y")


class Config:
    # -- Application --------------------------------------------------------
    SECRET_KEY = _get("FLASK_SECRET_KEY", "dev-only-change-me", str)
    MONGODB_URI = _get("MONGODB_URI", "mongodb://localhost:27017/", str)

    # -- Camera -------------------------------------------------------------
    CAMERA_INDEX = _get("IPF_CAMERA_INDEX", 0, int)
    FRAME_WIDTH = _get("IPF_FRAME_WIDTH", 640, int)
    FRAME_HEIGHT = _get("IPF_FRAME_HEIGHT", 480, int)
    CAMERA_BUFFERSIZE = _get("IPF_CAMERA_BUFFERSIZE", 1, int)

    # -- Analysis loop ------------------------------------------------------
    # Frames analysed per second. 0 disables the limiter (run as fast as the
    # models allow).  The capture thread keeps only the newest frame, so slow
    # analysis never builds a backlog of stale frames.
    ANALYSIS_FPS = _get("IPF_ANALYSIS_FPS", 15.0, float)
    METRICS_LOG_INTERVAL = _get("IPF_METRICS_LOG_INTERVAL", 60.0, float)

    # -- Eye / head ---------------------------------------------------------
    # Both detectors share one MediaPipe FaceMesh result per analysis tick.
    EYE_PROCESS_EVERY_N_FRAMES = _get("IPF_EYE_PROCESS_EVERY_N_FRAMES", 1, int)
    # Only log a gaze-direction change once it has been stable for this long,
    # avoiding log churn when the classifier oscillates between two labels.
    GAZE_LOG_DEBOUNCE = _get("IPF_GAZE_LOG_DEBOUNCE", 0.5, float)

    # -- Object detection (YOLOv4-tiny) ------------------------------------
    OBJECT_DETECTION_ACTIVE = _get("IPF_OBJECT_DETECTION_ACTIVE", True, _bool)
    OBJECT_INTERVAL = _get("IPF_OBJECT_INTERVAL", 1.0, float)
    OBJECT_INPUT_SIZE = _get("IPF_OBJECT_INPUT_SIZE", 416, int)
    OBJECT_CONFIDENCE = _get("IPF_OBJECT_CONFIDENCE", 0.45, float)
    OBJECT_DRAW_ANNOTATIONS = _get("IPF_OBJECT_DRAW", False, _bool)
    # Optional cheap motion gate: skip YOLO when the scene is unchanged.
    # Disabled by default so that a slowly introduced object cannot be missed;
    # enable on constrained machines after checking detection latency.
    OBJECT_MOTION_GATE = _get("IPF_OBJECT_MOTION_GATE", False, _bool)
    OBJECT_MOTION_THRESHOLD = _get("IPF_OBJECT_MOTION_THRESHOLD", 2.0, float)
    OBJECT_MOTION_HEARTBEAT = _get("IPF_OBJECT_MOTION_HEARTBEAT", 5.0, float)

    # -- Face verification --------------------------------------------------
    # HOG upsample=1 (face_recognition default) costs ~200 ms at 640x480;
    # upsample=0 costs ~48 ms and detected the same face in testing.
    FACE_DETECT_UPSAMPLE = _get("IPF_FACE_DETECT_UPSAMPLE", 0, int)
    # Scale used only for detection; the face chip is encoded at full res.
    FACE_DETECT_SCALE = _get("IPF_FACE_DETECT_SCALE", 1.0, float)
    # Number of shifted crops averaged per encoding. 1 is the canonical dlib
    # descriptor; each extra sample costs one full encoder pass (~0.4 s here).
    FACE_LIVE_SAMPLES = _get("IPF_FACE_LIVE_SAMPLES", 1, int)
    FACE_REGISTRATION_SAMPLES = _get("IPF_FACE_REGISTRATION_SAMPLES", 1, int)
    FACE_VERIFY_INTERVAL = _get("IPF_FACE_VERIFY_INTERVAL", 1.5, float)
    # Periodic re-verification after the initial check. The original code
    # never re-verified after registration (verification_mode stayed True),
    # so this stays off by default to preserve behaviour.
    FACE_MONITORING_ENABLED = _get("IPF_FACE_MONITORING_ENABLED", False, _bool)
    FACE_MONITOR_INTERVAL = _get("IPF_FACE_MONITOR_INTERVAL", 5.0, float)

    # -- MJPEG stream -------------------------------------------------------
    STREAM_FPS = _get("IPF_STREAM_FPS", 15.0, float)
    JPEG_QUALITY = _get("IPF_JPEG_QUALITY", 80, int)
    STREAM_WIDTH = _get("IPF_STREAM_WIDTH", 640, int)  # 0 = native

    # -- Logging / services -------------------------------------------------
    LOG_LEVEL = _get("IPF_LOG_LEVEL", "INFO", str).upper()
    LOG_FILE = _get("IPF_LOG_FILE", "eye_tracking.log", str)
    AUDIO_AUTOSTART = _get("IPF_AUDIO_AUTOSTART", True, _bool)


config = Config()
