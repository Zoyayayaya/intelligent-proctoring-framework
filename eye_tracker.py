"""Eye / iris tracking and gaze stability.

Landmark extraction lives here; the decision logic lives in ``gaze.py`` so it
can be unit-tested without a camera or MediaPipe.  Each measurement is
normalised by the eye's own width/height and projected onto the eye's axes, so
it is independent of image resolution and tolerant of slight head roll.
"""

import time
import threading
from collections import deque
from dataclasses import dataclass

import cv2
import mediapipe as mp
import numpy as np

from gaze import (
    CODE_BLINK,
    CODE_CALIBRATING,
    CODE_CENTER,
    GazeClassifier,
    classify_stateless,
)

# Sentinel so callers can pass "no face detected" (None) explicitly and skip
# the internal FaceMesh run, while an omitted argument still runs it.
_UNSET = object()


@dataclass(frozen=True)
class EyeMeasurement:
    rel_x: float
    rel_y: float
    quality: float
    ear: float
    blinking: bool = False


# MediaPipe FaceMesh indices.  Corners define the horizontal axis; lid points
# define the vertical axis.  Using named corners is more stable than taking the
# min/max of all 16 contour points (which include lid and corner points).
LEFT_EYE_CORNERS = (33, 133)
RIGHT_EYE_CORNERS = (362, 263)
LEFT_EYE_LIDS = (159, 145)   # upper, lower
RIGHT_EYE_LIDS = (386, 374)  # upper, lower
LEFT_IRIS = (468, 469, 470, 471, 472)
RIGHT_IRIS = (473, 474, 475, 476, 477)

# Kept for compatibility with older callers/tests.
LEFT_EYE = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158,
            159, 160, 161, 246]
RIGHT_EYE = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387,
             386, 385, 384, 398]


def _eye_vectors(landmarks, w, h, corners, lids, iris_indices):
    """Return the eye's horizontal/vertical axes and measurements."""
    c1 = np.array([landmarks[corners[0]].x * w, landmarks[corners[0]].y * h],
                  dtype=np.float64)
    c2 = np.array([landmarks[corners[1]].x * w, landmarks[corners[1]].y * h],
                  dtype=np.float64)
    upper = np.array([landmarks[lids[0]].x * w, landmarks[lids[0]].y * h],
                     dtype=np.float64)
    lower = np.array([landmarks[lids[1]].x * w, landmarks[lids[1]].y * h],
                     dtype=np.float64)
    iris = np.array([
        [landmarks[index].x * w, landmarks[index].y * h]
        for index in iris_indices
    ], dtype=np.float64).mean(axis=0)

    horizontal = c2 - c1
    width = float(np.linalg.norm(horizontal))
    if width < 1e-6:
        return None
    axis = horizontal / width

    # Rotate the horizontal axis 90 degrees in screen coordinates (y down) to
    # get the downward vertical axis.
    perpendicular = np.array([-axis[1], axis[0]], dtype=np.float64)
    vertical = lower - upper
    height = float(abs(np.dot(vertical, perpendicular)))
    if height < 1e-6:
        height = 1e-6

    # A partially closed/squinting eye makes the vertical ratio extremely
    # sensitive (a 2 px landmark wobble would look like a large glance).  Floor
    # the normaliser at a fraction of the eye width to keep vertical gaze
    # stable; the blink check still uses the true height.
    height_scale = max(height, width * 0.22)

    centre = (c1 + c2) / 2.0
    rel = iris - centre
    return {
        "rel_x": float(np.dot(rel, axis) / width),
        "rel_y": float(np.dot(rel, perpendicular) / height_scale),
        "width": width,
        "height": height,
        "ear": height / width,
    }


def measure_gaze(landmarks, width, height, min_eye_width=10.0):
    """Measure normalised iris position from FaceMesh landmarks.

    ``landmarks`` is a sequence of objects with ``.x``/``.y`` (MediaPipe
    normalised landmarks).  Returns ``EyeMeasurement`` or ``None`` when there
    is not enough geometry to measure anything.
    """
    left = _eye_vectors(landmarks, width, height,
                        LEFT_EYE_CORNERS, LEFT_EYE_LIDS, LEFT_IRIS)
    right = _eye_vectors(landmarks, width, height,
                         RIGHT_EYE_CORNERS, RIGHT_EYE_LIDS, RIGHT_IRIS)

    eyes = []
    for eye in (left, right):
        if eye is None or eye["width"] < min_eye_width:
            continue
        quality = min(1.0, eye["width"] / 40.0)
        # The iris should stay inside a slightly expanded eye box.  A landmark
        # glitch that puts it far outside is still measurable, but less trusted.
        if abs(eye["rel_x"]) > 0.75 or abs(eye["rel_y"]) > 1.2:
            quality *= 0.4
        if eye["ear"] < 0.10:
            quality *= 0.4
        eyes.append((eye, quality))

    if not eyes:
        return None

    blinking = any(eye["ear"] < 0.13 for eye, _ in eyes)
    if blinking:
        return EyeMeasurement(0.0, 0.0, 0.0, min(e["ear"] for e, _ in eyes),
                              blinking=True)

    total_quality = sum(quality for _, quality in eyes)
    if total_quality <= 0:
        return None

    rel_x = sum(eye["rel_x"] * quality for eye, quality in eyes) / total_quality
    rel_y = sum(eye["rel_y"] * quality for eye, quality in eyes) / total_quality
    quality = min(1.0, total_quality / 1.2)

    # Disagreement between the two eyes usually means a landmark glitch (or a
    # strong head roll); do not let it produce a confident direction.
    if len(eyes) == 2:
        (left_eye, _), (right_eye, _) = eyes
        if abs(left_eye["rel_x"] - right_eye["rel_x"]) > 0.30:
            quality *= 0.5
        if abs(left_eye["rel_y"] - right_eye["rel_y"]) > 0.55:
            quality *= 0.6

    ear = sum(eye["ear"] * quality for eye, quality in eyes) / total_quality
    return EyeMeasurement(float(rel_x), float(rel_y), float(quality), float(ear))


class EyeTracker:
    def __init__(self, video_source=None, process_every_n_frames=1, gaze=None):
        self.frame_counter = 0
        self.process_every_n_frames = max(1, int(process_every_n_frames))

        # Initialize MediaPipe Face Mesh
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )

        # Public landmark lists retained for compatibility.
        self.LEFT_EYE = LEFT_EYE
        self.RIGHT_EYE = RIGHT_EYE
        self.LEFT_IRIS = list(LEFT_IRIS)
        self.RIGHT_IRIS = list(RIGHT_IRIS)

        self.gaze = gaze or GazeClassifier()

        # Retained so external code (and the old tests) can inspect the
        # effective thresholds.  The classifier is the source of truth.
        self.SCREEN_THRESHOLD_X = self.gaze.base_deadzone_x
        self.SCREEN_THRESHOLD_Y = self.gaze.base_deadzone_y
        self.CALIBRATION_FRAMES = self.gaze.calibration_frames
        self.min_y_value = float("inf")
        self.max_y_value = float("-inf")
        self.reference_x = 0.0
        self.reference_y = 0.0
        self.calibration_complete = False
        self.calibration_data = []
        self.left_gaze_history = deque(maxlen=8)
        self.right_gaze_history = deque(maxlen=8)

        self.current_gaze_status = "Not initialized"
        self.current_gaze_code = "uninitialized"
        self.current_gaze_confidence = 0.0

        self.cap = video_source
        self.output_frame = None
        self.lock = threading.Lock()

        self.frame_count = 0

        # Reading / blink metrics.
        self.on_screen_start_time = None
        self.reading_time = 0
        self.continuous_reading_threshold = 2.0
        self.is_currently_reading = False
        self.total_reading_sessions = 0
        self.total_reading_time = 0
        self.last_status_change_time = time.time()
        self.reading_stats = {
            "continuous_reading_time": 0.0,
            "reading_sessions": 0,
            "total_reading_time": 0.0,
            "on_screen_percentage": 0.0,
            "tracking_start_time": time.time(),
        }
        self.blink_count = 0
        self.last_blink_time = time.time()
        self.blink_rate = 0
        self._blinking = False

    # -- capture (standalone mode) ----------------------------------------
    def start_video_capture(self):
        if self.cap is None:
            self.cap = cv2.VideoCapture(0)

    def stop_video_capture(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    # -- calibration -------------------------------------------------------
    def start_calibration(self):
        self.gaze.start_calibration()
        self.calibration_complete = False
        self.calibration_data = []
        self.frame_count = 0
        self.min_y_value = float("inf")
        self.max_y_value = float("-inf")
        self.reference_x = 0.0
        self.reference_y = 0.0
        self.SCREEN_THRESHOLD_X = self.gaze.base_deadzone_x
        self.SCREEN_THRESHOLD_Y = self.gaze.base_deadzone_y
        self.on_screen_start_time = None
        self.reading_time = 0
        self.reading_stats = {
            "continuous_reading_time": 0.0,
            "reading_sessions": 0,
            "total_reading_time": 0.0,
            "on_screen_percentage": 0.0,
            "tracking_start_time": time.time(),
        }
        self.blink_count = 0
        self.last_blink_time = time.time()
        self.blink_rate = 0
        self._blinking = False
        self.left_gaze_history.clear()
        self.right_gaze_history.clear()
        self.current_gaze_status = "Not initialized"
        self.current_gaze_code = "uninitialized"
        self.current_gaze_confidence = 0.0
        self.last_status_change_time = time.time()

    # -- analysis ----------------------------------------------------------
    def detect_face(self, rgb_frame):
        """Run the shared MediaPipe FaceMesh once per analysis tick."""
        return self.face_mesh.process(rgb_frame)

    def process_frame(self, frame=None, face_landmarks=_UNSET, head_pose=None):
        """Analyse one frame.

        Args:
            frame: BGR frame to analyse.  If omitted the tracker reads its own
                video source (standalone mode) and mirrors it.
            face_landmarks: landmark list from a shared FaceMesh run.  Pass
                ``None`` when no face was found, or omit to run the mesh here.
            head_pose: optional ``(yaw_degrees, pitch_degrees)`` deviation from
                the calibrated neutral head pose.  Used to avoid double-counting
                head movement as eye movement.
        """
        self.frame_counter += 1
        if self.frame_counter % self.process_every_n_frames != 0:
            return None

        if frame is None:
            if self.cap is None:
                self.start_video_capture()
            ret, frame = self.cap.read()
            if not ret:
                return None
            frame = cv2.flip(frame, 1)  # Mirror flip for intuitive display

        h, w = frame.shape[:2]

        if face_landmarks is _UNSET:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.face_mesh.process(rgb_frame)
            landmarks_list = results.multi_face_landmarks
        else:
            landmarks_list = face_landmarks

        now = time.time()
        measurement = None
        if landmarks_list:
            measurement = measure_gaze(landmarks_list[0].landmark, w, h)

        if measurement is None:
            result = self.gaze.mark_no_face(now)
        elif measurement.blinking:
            result = self.gaze.mark_blink(now)
            self._register_blink(now)
        else:
            yaw = pitch = None
            if head_pose is not None:
                try:
                    yaw, pitch = float(head_pose[0]), float(head_pose[1])
                except (TypeError, ValueError, IndexError):
                    yaw = pitch = None
            result = self.gaze.update(
                measurement.rel_x,
                measurement.rel_y,
                quality=measurement.quality,
                now=now,
                head_yaw=yaw,
                head_pitch=pitch,
            )
            self._track_vertical_range(measurement)
            # Compatibility with the evaluation harness and external callers:
            # keep the latest per-eye/combined normalised measurement.  The
            # classifier itself uses its own smoothed state.
            self.left_gaze_history.append(
                (measurement.rel_x, measurement.rel_y))
            self.right_gaze_history.append(
                (measurement.rel_x, measurement.rel_y))

        # Keep compatibility attributes in sync with the classifier.
        self.calibration_complete = self.gaze.calibrated
        self.reference_x = self.gaze.reference_x
        self.reference_y = self.gaze.reference_y
        self.SCREEN_THRESHOLD_X = self.gaze.deadzone_x
        self.SCREEN_THRESHOLD_Y = self.gaze.deadzone_y

        # Reading metrics: blinking is handled separately (one event per
        # closure); calibration is not a gaze observation yet.  Everything else
        # — including uncertain/no-face — updates the on-screen accounting so a
        # gap is not later counted as continuous reading.
        if self.gaze.calibrated and result.code not in (CODE_BLINK, CODE_CALIBRATING):
            self.update_reading_metrics(result.code)

        self.current_gaze_status = result.status
        self.current_gaze_code = result.code
        self.current_gaze_confidence = float(result.confidence)
        with self.lock:
            self.output_frame = frame
        return frame

    def _register_blink(self, now):
        # Count one blink per closure, not one per frame.  The old code counted
        # consecutive "blinking" frames and inflated the blink rate.
        if not self._blinking and (now - self.last_blink_time) >= 0.15:
            self.blink_count += 1
            self.last_blink_time = now
            elapsed_minutes = max(
                1e-6,
                (now - self.reading_stats["tracking_start_time"]) / 60.0,
            )
            self.blink_rate = self.blink_count / elapsed_minutes
        self._blinking = True

    def _track_vertical_range(self, measurement):
        self.min_y_value = min(self.min_y_value, measurement.rel_y)
        self.max_y_value = max(self.max_y_value, measurement.rel_y)

    def update_reading_metrics(self, gaze_code):
        """Update reading metrics based on the stable gaze label."""
        current_time = time.time()
        elapsed = current_time - self.last_status_change_time
        self._blinking = False

        if gaze_code == CODE_CENTER:
            if self.on_screen_start_time is None:
                self.on_screen_start_time = current_time

            continuous_time = current_time - self.on_screen_start_time
            if continuous_time > self.reading_stats["continuous_reading_time"]:
                self.reading_stats["continuous_reading_time"] = continuous_time

            if (not self.is_currently_reading
                    and continuous_time >= self.continuous_reading_threshold):
                self.is_currently_reading = True
                self.reading_stats["reading_sessions"] += 1

            if self.is_currently_reading:
                self.reading_stats["total_reading_time"] += elapsed
        else:
            if self.on_screen_start_time is not None:
                final_continuous_time = current_time - self.on_screen_start_time
                if final_continuous_time > self.reading_stats["continuous_reading_time"]:
                    self.reading_stats["continuous_reading_time"] = final_continuous_time
            self.on_screen_start_time = None
            self.is_currently_reading = False

        total_tracking_time = current_time - self.reading_stats["tracking_start_time"]
        if total_tracking_time > 0:
            self.reading_stats["on_screen_percentage"] = min(
                100.0,
                (self.reading_stats["total_reading_time"] / total_tracking_time) * 100.0,
            )

        self.last_status_change_time = current_time
        self.reading_stats["total_reading_time"] = float(
            self.reading_stats["total_reading_time"])
        self.reading_stats["continuous_reading_time"] = float(
            self.reading_stats["continuous_reading_time"])
        self.reading_stats["on_screen_percentage"] = float(
            self.reading_stats["on_screen_percentage"])
        self.reading_stats["reading_sessions"] = int(
            self.reading_stats["reading_sessions"])

    # -- legacy helpers ----------------------------------------------------
    def classify_gaze(self, rel_x, rel_y, ref_x, ref_y, threshold_x, threshold_y):
        """Stateless compatibility wrapper (no calibration/persistence)."""
        return classify_stateless(
            rel_x, rel_y, ref_x, ref_y, threshold_x, threshold_y)

    def run_tracking(self):
        self.start_video_capture()
        while True:
            self.process_frame()

    def get_output_frame(self):
        with self.lock:
            if self.output_frame is None:
                return None
            return self.output_frame.copy()

    def get_current_gaze_status(self):
        return self.current_gaze_status

    def get_current_gaze_code(self):
        return self.current_gaze_code

    def get_current_gaze_confidence(self):
        """Return the last classifier confidence in percent (0-100)."""
        return self.current_gaze_confidence

    def get_reading_metrics(self):
        return self.reading_stats
