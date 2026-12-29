"""Stable eye-gaze classification.

The original classifier compared a *raw, amplified* iris displacement against a
tiny threshold (as little as 4% of the eye width) and mapped the ratio directly
to confidence.  A few pixels of natural eye movement therefore produced
``Looking Left (100% confidence)``.

This module keeps the noisy geometric work separate from the decision logic so
the decision logic can be tested without a camera or MediaPipe:

* measurements are normalised by the individual eye's width/height,
* a neutral reference is calibrated per person (robust median + MAD),
* a dead zone absorbs natural micro-movements,
* an exponential filter removes frame-to-frame noise,
* separate entry/exit thresholds provide hysteresis,
* a direction must persist before it is published,
* confidence grows with normalised excursion and is capped below 100%,
* low-quality landmarks and large head rotations produce ``uncertain`` instead
  of a forced direction.

The classifier is intentionally dependency-free (standard library only).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Tuple

# Public gaze codes.  The rest of the application already branches on these
# strings, so they are kept stable.
CODE_LEFT = "looking_left"
CODE_RIGHT = "looking_right"
CODE_UP = "looking_up"
CODE_DOWN = "looking_down"
CODE_CENTER = "looking_at_screen"
CODE_BLINK = "blinking"
CODE_UNCERTAIN = "uncertain"
CODE_CALIBRATING = "calibrating"
CODE_NO_FACE = "no_face"

DIRECTIONS = (CODE_LEFT, CODE_RIGHT, CODE_UP, CODE_DOWN)

STATUS_TEXT = {
    CODE_LEFT: "Looking Left",
    CODE_RIGHT: "Looking Right",
    CODE_UP: "Looking Up",
    CODE_DOWN: "Looking Down",
    CODE_CENTER: "Looking at Screen",
}


@dataclass(frozen=True)
class GazeResult:
    """One classifier decision."""

    code: str
    status: str
    confidence: float
    rel_x: float = 0.0
    rel_y: float = 0.0
    calibrated: bool = False
    uncertain: bool = False

    def __str__(self) -> str:  # pragma: no cover - convenience only
        return self.status


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _median(values):
    ordered = sorted(values)
    count = len(ordered)
    if not count:
        return 0.0
    middle = count // 2
    if count % 2:
        return float(ordered[middle])
    return float((ordered[middle - 1] + ordered[middle]) / 2.0)


def _mad(values, centre):
    return _median([abs(value - centre) for value in values])


class GazeClassifier:
    """Turn normalised iris measurements into a stable gaze label.

    Parameters are exposed as attributes so a deployment (or a test) can tune
    them without editing the decision code.
    """

    def __init__(
        self,
        deadzone_x: float = 0.09,
        deadzone_y: float = 0.12,
        full_x: float = 0.20,
        full_y: float = 0.18,
        persistence: float = 0.35,
        neutral_persistence: float = 0.20,
        smoothing: float = 0.35,
        calibration_frames: int = 45,
        min_calibration_samples: int = 20,
        min_quality: float = 0.30,
        uncertain_after: float = 0.25,
        head_gate_yaw: float = 12.0,
        head_gate_pitch: float = 12.0,
        adaptation: float = 0.002,
        exit_ratio: float = 0.65,
        confidence_floor: float = 52.0,
        confidence_ceiling: float = 95.0,
    ):
        self.base_deadzone_x = float(deadzone_x)
        self.base_deadzone_y = float(deadzone_y)
        self.full_x = max(float(full_x), self.base_deadzone_x + 0.05)
        self.full_y = max(float(full_y), self.base_deadzone_y + 0.05)
        self.persistence = max(0.0, float(persistence))
        self.neutral_persistence = max(0.0, float(neutral_persistence))
        # Persistence is required in both wall time and frames.  Wall time is
        # correct for the live 15 fps loop; the frame count makes the same
        # classifier work in offline evaluators that feed frames faster than
        # real time (the canonical evaluation harness does exactly that).
        self.persistence_frames = max(
            1, int(math.ceil(self.persistence * 15.0)))
        self.neutral_frames = max(
            1, int(math.ceil(self.neutral_persistence * 15.0)))
        self.smoothing = _clamp(float(smoothing), 0.05, 1.0)
        self.calibration_frames = max(1, int(calibration_frames))
        self.min_calibration_samples = max(1, int(min_calibration_samples))
        # Never call a calibration complete before the minimum sample count.
        self.calibration_frames = max(self.calibration_frames,
                                      self.min_calibration_samples)
        self.min_quality = _clamp(float(min_quality), 0.0, 1.0)
        self.uncertain_after = max(0.0, float(uncertain_after))
        self.head_gate_yaw = max(0.0, float(head_gate_yaw))
        self.head_gate_pitch = max(0.0, float(head_gate_pitch))
        self.adaptation = _clamp(float(adaptation), 0.0, 0.05)
        self.exit_ratio = _clamp(float(exit_ratio), 0.0, 1.0)
        self.confidence_floor = _clamp(float(confidence_floor), 1.0, 99.0)
        self.confidence_ceiling = _clamp(
            float(confidence_ceiling), self.confidence_floor, 99.0)
        self.reset()

    # -- lifecycle ---------------------------------------------------------
    def reset(self):
        """Forget calibration and tracking state (new session)."""
        self.calibrated = False
        self.reference_x = 0.0
        self.reference_y = 0.0
        self.deadzone_x = self.base_deadzone_x
        self.deadzone_y = self.base_deadzone_y
        self.noise_x = 0.0
        self.noise_y = 0.0
        self._calibration_samples = []
        self.smoothed_x = None
        self.smoothed_y = None
        self.stable = CODE_CENTER
        self._pending = None
        self._pending_since = 0.0
        self._pending_frames = 0
        self._last_update = None
        self._last_good = None
        self._last_confidence = 0.0
        self._resume_guard = 0

    def start_calibration(self):
        """Recalibrate the neutral reference for the current candidate."""
        self.reset()

    # -- input -------------------------------------------------------------
    def update(
        self,
        rel_x: float,
        rel_y: float,
        quality: float = 1.0,
        now: Optional[float] = None,
        head_yaw: Optional[float] = None,
        head_pitch: Optional[float] = None,
    ) -> GazeResult:
        """Consume one normalised measurement.

        ``rel_x``/``rel_y`` are iris offsets divided by that eye's width and
        height (roughly -0.5..0.5).  ``quality`` is 0..1 and reflects landmark
        geometry.  ``head_yaw``/``head_pitch`` are deviations from the
        calibrated neutral head pose in degrees, when available.
        """
        now = 0.0 if now is None else float(now)
        quality = _clamp(float(quality), 0.0, 1.0)

        # Reject unusable geometry rather than forcing a direction.
        if quality < self.min_quality:
            return self._low_quality(now)

        if not self.calibrated:
            return self._collect_calibration(rel_x, rel_y, quality, now)

        # A long gap (blink, dropped landmarks, tab switch) invalidates the
        # smoothing history; resume from the current measurement and ignore the
        # next two direction candidates so a single noisy frame after a stall
        # cannot publish a new label.
        if self._last_update is not None and now - self._last_update > 0.6:
            self.smoothed_x = float(rel_x)
            self.smoothed_y = float(rel_y)
            self._resume_guard = 2
        elif self.smoothed_x is None:
            self.smoothed_x = float(rel_x)
            self.smoothed_y = float(rel_y)
        else:
            alpha = self.smoothing
            self.smoothed_x = alpha * float(rel_x) + (1.0 - alpha) * self.smoothed_x
            self.smoothed_y = alpha * float(rel_y) + (1.0 - alpha) * self.smoothed_y

        self._last_update = now
        self._last_good = now

        # Slowly track a changed sitting position while the gaze is clearly
        # centred.  This is deliberately much slower than a glance and only
        # applies inside half the dead zone, so a sustained direction is never
        # absorbed into the baseline.
        if (self.adaptation > 0.0 and self.stable == CODE_CENTER
                and abs(float(rel_x) - self.reference_x) < 0.5 * self.deadzone_x
                and abs(float(rel_y) - self.reference_y) < 0.5 * self.deadzone_y):
            self.reference_x += self.adaptation * (float(rel_x) - self.reference_x)
            self.reference_y += self.adaptation * (float(rel_y) - self.reference_y)

        dx = self.smoothed_x - self.reference_x
        dy = self.smoothed_y - self.reference_y

        # If the head is clearly turned, the head detector owns that signal.
        # Eye-relative iris geometry cannot separate eye rotation from head
        # rotation reliably enough to call a strong gaze direction here.
        if head_yaw is not None and self.head_gate_yaw:
            if abs(float(head_yaw)) > self.head_gate_yaw:
                self._clear_pending()
                return self._uncertain("Gaze uncertain (head pose)", dx, dy, quality)
        if head_pitch is not None and self.head_gate_pitch:
            if abs(float(head_pitch)) > self.head_gate_pitch:
                self._clear_pending()
                return self._uncertain("Gaze uncertain (head pose)", dx, dy, quality)

        if self._resume_guard > 0:
            self._resume_guard -= 1
            self._clear_pending()
            return self._result(self.stable, dx, dy, quality)

        candidate = self._entry_direction(dx, dy)

        # Hysteresis: once a direction is stable, a smaller displacement keeps
        # it, so measurement noise around the threshold cannot flicker.
        if candidate == CODE_CENTER and self.stable in DIRECTIONS:
            if self._beyond_exit(dx, dy, self.stable):
                candidate = self.stable

        if candidate == self.stable:
            self._clear_pending()
            return self._result(self.stable, dx, dy, quality)

        if candidate != self._pending:
            self._pending = candidate
            self._pending_since = now
            self._pending_frames = 1
            required_seconds = (self.neutral_persistence
                                if candidate == CODE_CENTER
                                else self.persistence)
            required_frames = (self.neutral_frames
                               if candidate == CODE_CENTER
                               else self.persistence_frames)
            if required_seconds <= 0.0 and required_frames <= 1:
                self.stable = candidate
                self._clear_pending()
                return self._result(self.stable, dx, dy, quality)
            return self._result(self.stable, dx, dy, quality)

        self._pending_frames += 1
        required_seconds = (self.neutral_persistence
                            if candidate == CODE_CENTER
                            else self.persistence)
        required_frames = (self.neutral_frames
                           if candidate == CODE_CENTER
                           else self.persistence_frames)
        if (now - self._pending_since >= required_seconds
                or self._pending_frames >= required_frames):
            self.stable = candidate
            self._clear_pending()
            return self._result(self.stable, dx, dy, quality)

        # Not persisted yet: keep the previous stable label to avoid flicker.
        return self._result(self.stable, dx, dy, quality)

    def mark_blink(self, now: Optional[float] = None) -> GazeResult:
        """A blink is a valid observation, but not a gaze direction."""
        now = 0.0 if now is None else float(now)
        self._clear_pending()
        self._last_update = now
        return GazeResult(
            code=CODE_BLINK,
            status="Blinking",
            confidence=0.0,
            rel_x=self.smoothed_x or 0.0,
            rel_y=self.smoothed_y or 0.0,
            calibrated=self.calibrated,
        )

    def mark_no_face(self, now: Optional[float] = None) -> GazeResult:
        self._clear_pending()
        return GazeResult(
            code=CODE_NO_FACE,
            status="No Face Detected",
            confidence=0.0,
            rel_x=0.0,
            rel_y=0.0,
            calibrated=self.calibrated,
        )

    # -- calibration -------------------------------------------------------
    def _collect_calibration(self, rel_x, rel_y, quality, now):
        if quality >= self.min_quality:
            self._calibration_samples.append((float(rel_x), float(rel_y)))
            if len(self._calibration_samples) > self.calibration_frames:
                self._calibration_samples.pop(0)

        count = len(self._calibration_samples)
        if count >= self.calibration_frames:
            self._finish_calibration()
            self._last_good = now
            self._last_update = now
            return self._result(CODE_CENTER, 0.0, 0.0, quality)

        return GazeResult(
            code=CODE_CALIBRATING,
            status=f"Calibrating gaze ({count}/{self.calibration_frames})",
            confidence=0.0,
            calibrated=False,
        )

    def _finish_calibration(self):
        xs = [sample[0] for sample in self._calibration_samples]
        ys = [sample[1] for sample in self._calibration_samples]
        self.reference_x = _median(xs)
        self.reference_y = _median(ys)

        # Robust spread estimate.  Four MADs keeps ordinary micro-movements
        # inside the dead zone without hiding a deliberate glance.
        self.noise_x = 1.4826 * _mad(xs, self.reference_x)
        self.noise_y = 1.4826 * _mad(ys, self.reference_y)
        self.deadzone_x = _clamp(max(self.base_deadzone_x, 4.0 * self.noise_x),
                                 self.base_deadzone_x, 0.30)
        self.deadzone_y = _clamp(max(self.base_deadzone_y, 4.0 * self.noise_y),
                                 self.base_deadzone_y, 0.42)
        self.full_x = max(self.full_x, self.deadzone_x + 0.08)
        self.full_y = max(self.full_y, self.deadzone_y + 0.08)
        self.calibrated = True
        self._calibration_samples = []
        self.smoothed_x = self.reference_x
        self.smoothed_y = self.reference_y
        self.stable = CODE_CENTER
        self._clear_pending()

    # -- decisions ---------------------------------------------------------
    def _entry_direction(self, dx, dy):
        ax = abs(dx) / self.deadzone_x if self.deadzone_x else float("inf")
        ay = abs(dy) / self.deadzone_y if self.deadzone_y else float("inf")
        if ax <= 1.0 and ay <= 1.0:
            return CODE_CENTER
        if ay >= ax:
            return CODE_UP if dy < 0 else CODE_DOWN
        return CODE_LEFT if dx < 0 else CODE_RIGHT

    def _beyond_exit(self, dx, dy, direction):
        if direction == CODE_LEFT:
            return dx <= -self.deadzone_x * self.exit_ratio
        if direction == CODE_RIGHT:
            return dx >= self.deadzone_x * self.exit_ratio
        if direction == CODE_UP:
            return dy <= -self.deadzone_y * self.exit_ratio
        if direction == CODE_DOWN:
            return dy >= self.deadzone_y * self.exit_ratio
        return False

    def _result(self, code, dx, dy, quality):
        if code == CODE_CENTER:
            stress = max(
                abs(dx) / self.deadzone_x if self.deadzone_x else 0.0,
                abs(dy) / self.deadzone_y if self.deadzone_y else 0.0,
            )
            stress = _clamp(stress, 0.0, 1.0)
            confidence = 99.0 - 44.0 * stress
        else:
            if code in (CODE_LEFT, CODE_RIGHT):
                value, dead, full = abs(dx), self.deadzone_x, self.full_x
            else:
                value, dead, full = abs(dy), self.deadzone_y, self.full_y
            span = max(1e-6, full - dead)
            saturation = _clamp((value - dead) / span, 0.0, 1.0)
            confidence = (
                self.confidence_floor
                + (self.confidence_ceiling - self.confidence_floor) * saturation
            )

        # Poor (but still usable) geometry reduces certainty.  A hard label is
        # never automatically 100%.
        confidence *= 0.90 + 0.10 * _clamp(quality, 0.0, 1.0)
        confidence = _clamp(confidence, 1.0, self.confidence_ceiling)
        self._last_confidence = confidence

        if code in STATUS_TEXT:
            status = f"{STATUS_TEXT[code]} ({int(round(confidence))}% confidence)"
        else:  # pragma: no cover - defensive
            status = code

        return GazeResult(
            code=code,
            status=status,
            confidence=confidence,
            rel_x=dx,
            rel_y=dy,
            calibrated=self.calibrated,
        )

    def _uncertain(self, status, dx, dy, quality):
        return GazeResult(
            code=CODE_UNCERTAIN,
            status=status,
            confidence=0.0,
            rel_x=dx,
            rel_y=dy,
            calibrated=self.calibrated,
            uncertain=True,
        )

    def _low_quality(self, now):
        if self._last_good is None or now - self._last_good >= self.uncertain_after:
            self._clear_pending()
            return self._uncertain(
                "Gaze uncertain (landmark quality)",
                (self.smoothed_x or 0.0) - self.reference_x,
                (self.smoothed_y or 0.0) - self.reference_y,
                0.0,
            )
        # A single poor frame: keep the last stable decision, but compute its
        # confidence from the last known displacement rather than pretending
        # the gaze is perfectly centred.
        dx = ((self.smoothed_x if self.smoothed_x is not None
               else self.reference_x) - self.reference_x)
        dy = ((self.smoothed_y if self.smoothed_y is not None
               else self.reference_y) - self.reference_y)
        return self._result(self.stable, dx, dy, 0.5)

    def _clear_pending(self):
        self._pending = None
        self._pending_since = 0.0
        self._pending_frames = 0

    # -- introspection -----------------------------------------------------
    @property
    def state(self) -> dict:
        return {
            "calibrated": self.calibrated,
            "stable": self.stable,
            "reference_x": self.reference_x,
            "reference_y": self.reference_y,
            "deadzone_x": self.deadzone_x,
            "deadzone_y": self.deadzone_y,
            "samples": len(self._calibration_samples),
            "pending": self._pending,
        }


def is_directional_event(code: str, confidence: float,
                         minimum: float = 60.0) -> bool:
    """Whether a gaze label should feed the behavioural risk score.

    The label is still shown in the UI at lower confidence, but a marginal
    glance at the dead-zone boundary is not treated as a scoring event.  This
    is the downstream half of the "directional gaze is only one signal" rule.
    """
    return code in DIRECTIONS and float(confidence) >= float(minimum)


def classify_stateless(
    rel_x: float,
    rel_y: float,
    ref_x: float,
    ref_y: float,
    threshold_x: float,
    threshold_y: float,
    **kwargs,
) -> Tuple[str, str]:
    """Backwards-compatible helper for the legacy ``classify_gaze`` call.

    ``threshold_x``/``threshold_y`` are interpreted as dead-zone half-widths.
    The confidence range is the calibrated one (never 100%).
    """
    classifier = GazeClassifier(
        deadzone_x=max(0.01, float(threshold_x)),
        deadzone_y=max(0.01, float(threshold_y)),
        full_x=max(0.05, float(threshold_x) * 2.2),
        full_y=max(0.05, float(threshold_y) * 2.2),
        persistence=0.0,
        **kwargs,
    )
    classifier.calibrated = True
    classifier.reference_x = float(ref_x)
    classifier.reference_y = float(ref_y)
    classifier.smoothed_x = float(rel_x)
    classifier.smoothed_y = float(rel_y)
    result = classifier.update(rel_x, rel_y, quality=1.0, now=1.0)
    return result.code, result.status
