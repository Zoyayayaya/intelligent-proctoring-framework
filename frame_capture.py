"""Threaded camera capture that always exposes only the newest frame.

The original design read the camera directly from the analysis loop (and a
second time inside ``EyeTracker``).  When inference was slow, OpenCV's internal
buffer accumulated stale frames, so analysis lagged further and further behind
real time.  A capture thread plus a latest-frame slot keeps end-to-end latency
bounded: frames that cannot be analysed in time are dropped instead of queued.
"""

import threading
import time

import cv2


class LatestFrameCapture:
    def __init__(self, index=0, width=640, height=480, buffersize=1, logger=None):
        self.index = index
        self.width = width
        self.height = height
        self.buffersize = buffersize
        self.logger = logger
        self.cap = None
        self._frame = None
        self._frame_id = 0
        self._captured_at = 0.0
        self._lock = threading.Lock()
        self._lifecycle_lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None
        self._frames = 0
        self._fps = 0.0
        self._last_fps_time = 0.0

    def start(self):
        """Open the camera and start capture, or return True if already running.

        The lifecycle lock makes end-session / new-registration races safe: a
        restart cannot clear the stop flag while the previous capture thread is
        still shutting down.
        """
        with self._lifecycle_lock:
            if self._thread is not None and self._thread.is_alive():
                return True

            if self.cap is not None:
                self.cap.release()
                self.cap = None

            stop_event = threading.Event()
            cap = cv2.VideoCapture(self.index)
            if self.width:
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            if self.height:
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            if self.buffersize:
                try:
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, self.buffersize)
                except Exception:
                    pass
            if not cap.isOpened():
                if self.logger:
                    self.logger.error("Failed to open video capture (index %s)", self.index)
                cap.release()
                return False

            self.cap = cap
            self._stop = stop_event
            self._frame = None
            self._frames = 0
            self._fps = 0.0
            self._last_fps_time = time.time()
            self._thread = threading.Thread(
                target=self._capture_loop,
                args=(stop_event, cap),
                name="camera-capture",
                daemon=True,
            )
            self._thread.start()
            return True

    def _capture_loop(self, stop_event, cap):
        failures = 0
        while not stop_event.is_set():
            ok, frame = cap.read()
            if not ok:
                failures += 1
                if failures % 50 == 1 and self.logger:
                    self.logger.warning("Camera read failed (%d); retrying", failures)
                time.sleep(0.02)
                continue
            failures = 0
            now = time.time()
            with self._lock:
                self._frame = frame
                self._frame_id += 1
                self._captured_at = now
                self._frames += 1
                if now - self._last_fps_time >= 1.0:
                    self._fps = self._frames / (now - self._last_fps_time)
                    self._frames = 0
                    self._last_fps_time = now

    def latest(self):
        """Return ``(frame, frame_id, captured_at)`` without blocking.

        The returned array must be treated as read-only.  ``frame_id`` lets
        callers skip frames they have already processed.
        """
        with self._lock:
            return self._frame, self._frame_id, self._captured_at

    @property
    def is_opened(self):
        return self.cap is not None and self.cap.isOpened()

    @property
    def fps(self):
        with self._lock:
            return self._fps

    def stop(self):
        """Stop capture and release the camera. Safe to call more than once."""
        with self._lifecycle_lock:
            self._stop.set()
            if self._thread is not None:
                self._thread.join(timeout=2.0)
                self._thread = None
            if self.cap is not None:
                self.cap.release()
                self.cap = None
            with self._lock:
                self._frame = None
                self._frames = 0
                self._fps = 0.0
