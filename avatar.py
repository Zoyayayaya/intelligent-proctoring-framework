"""Rule-based avatar feedback for the proctoring dashboard.

This is a presentation layer only.  It consumes the existing risk snapshot
(``risk.score`` and active contributions) and produces a four-state avatar
message.  It never computes a score, runs a detector, or classifies a student
as cheating.
"""

from __future__ import annotations

import time

STATE_NEUTRAL = "neutral"
STATE_ALERT = "alert"
STATE_WARNING = "warning"
STATE_CRITICAL = "critical"

_SEVERITY = {
    STATE_NEUTRAL: 0,
    STATE_ALERT: 1,
    STATE_WARNING: 2,
    STATE_CRITICAL: 3,
}

_LABELS = {
    STATE_NEUTRAL: "All good",
    STATE_ALERT: "Please stay focused",
    STATE_WARNING: "Please follow the guidelines",
    STATE_CRITICAL: "Please correct your behaviour",
}

# Presentation thresholds requested for the avatar.  These are deliberately
# independent of scoring.py's risk.category boundaries.
ENTER_ALERT = 20.0
ENTER_WARNING = 50.0
ENTER_CRITICAL = 80.0
EXIT_ALERT = 17.0
EXIT_WARNING = 47.0
EXIT_CRITICAL = 77.0

DOWNGRADE_PERSISTENCE = 3.0
NEUTRAL_RECOVERY = 10.0
MESSAGE_COOLDOWN = 10.0
MIN_MESSAGE_DISPLAY = 8.0


class AvatarController:
    """Small, deterministic state machine for the virtual invigilator."""

    def __init__(self):
        self.reset()

    def reset(self, now=None):
        self.state = STATE_NEUTRAL
        self.label = _LABELS[STATE_NEUTRAL]
        self.message = ""
        self.tone = "neutral"
        self.asset = "neutral"
        self.monitoring = False
        self.updated_at = time.time() if now is None else now
        self._lower_candidate = None
        self._lower_since = 0.0
        self._message_since = 0.0
        self._last_message_shown = 0.0
        self._last_message_text = ""
        self._current_priority = 0
        self._message_revision = 0
        return self.snapshot()

    def update(self, risk, monitoring=None, now=None):
        """Reconcile with the existing risk snapshot.

        ``risk`` is the dict returned by ScoringEngine.snapshot()/the /status
        response.  ``monitoring`` may contain:
            camera: bool       (camera is open)
            face_visible: bool (face currently detected)
        """
        now = time.time() if now is None else float(now)
        risk = risk or {}
        monitoring = monitoring or {}
        self.updated_at = now
        was_monitoring = self.monitoring

        camera = monitoring.get("camera", True)
        if not camera:
            return self._monitor(
                "Monitoring paused",
                "Monitoring paused — camera unavailable.",
                now,
            )

        if risk.get("pending_identity"):
            return self._monitor(
                "Identity check",
                "Identity verification is in progress.",
                now,
            )

        if risk.get("identity_failed"):
            return self._monitor(
                "Identity check",
                "Please keep your face clearly visible so identity verification can complete.",
                now,
            )

        # Leaving a monitoring state must clear its procedural message rather
        # than letting it persist as an old bubble under "All good".
        if was_monitoring:
            self.message = ""
            self._message_since = 0.0
            self._current_priority = 0
            self._message_revision += 1

        try:
            score = max(0.0, min(100.0, float(risk.get("score", 0.0))))
        except (TypeError, ValueError):
            score = 0.0

        old_state = self.state
        raw_state = self._derive_state(score)
        self._advance_state(raw_state, score, now)
        state_changed = old_state != self.state

        self.monitoring = False
        self.tone = self.state
        self.asset = self.state
        self.label = _LABELS[self.state]

        active = [
            item for item in risk.get("contributions", [])
            if item.get("active")
        ]
        message, priority, kind = self._select_message(active, self.state)
        self._advance_message(message, priority, state_changed, now)
        return self.snapshot()

    def snapshot(self):
        return {
            "state": self.state,
            "label": self.label,
            "message": self.message,
            "tone": self.tone,
            "asset": self.asset,
            "monitoring": self.monitoring,
            "message_revision": self._message_revision,
            "updated_at": round(self.updated_at, 3),
        }

    # -- state -------------------------------------------------------------
    @staticmethod
    def _derive_state(score):
        if score >= ENTER_CRITICAL:
            return STATE_CRITICAL
        if score >= ENTER_WARNING:
            return STATE_WARNING
        if score >= ENTER_ALERT:
            return STATE_ALERT
        return STATE_NEUTRAL

    def _advance_state(self, raw_state, score, now):
        current = _SEVERITY[self.state]
        target = _SEVERITY[raw_state]

        if target > current:
            self.state = raw_state
            self._lower_candidate = None
            self._lower_since = 0.0
            return

        if target == current:
            self._lower_candidate = None
            self._lower_since = 0.0
            return

        # Downgrades require persistence to prevent score-boundary flicker.
        required = NEUTRAL_RECOVERY if raw_state == STATE_NEUTRAL else DOWNGRADE_PERSISTENCE
        if self._lower_candidate != raw_state:
            self._lower_candidate = raw_state
            self._lower_since = now
            return
        if now - self._lower_since >= required:
            self.state = raw_state
            self._lower_candidate = None
            self._lower_since = 0.0

    # -- messages ----------------------------------------------------------
    @staticmethod
    def _select_message(active, state):
        events = {item.get("event") for item in active}

        if "phone" in events:
            return ("Please put your phone away.", 100, "phone")

        attention = sum(1 for event in ("gaze_away", "head_away", "tab_switch")
                        if event in events)
        if attention >= 2:
            return (
                "Please maintain an appropriate examination posture and keep your attention on the screen.",
                90,
                "multiple",
            )

        if "gaze_away" in events:
            if state in (STATE_WARNING, STATE_CRITICAL):
                return ("Please return your attention to the examination.", 80, "gaze")
            return ("Please look towards your screen.", 80, "gaze")

        if "head_away" in events:
            return ("Please keep your attention on the examination.", 70, "head")

        if "tab_switch" in events:
            return ("Please remain on the examination tab.", 60, "tab")

        if "multiple_faces" in events:
            return (
                "Please make sure only the registered student is visible.",
                50,
                "multiple_faces",
            )

        if "face_absent" in events:
            return (
                "Please keep your face clearly visible to the camera.",
                40,
                "face_absent",
            )

        if "identity_failure" in events:
            return (
                "Please keep your face clearly visible so identity verification can continue.",
                35,
                "identity",
            )

        if state == STATE_CRITICAL:
            return (
                "Repeated unusual activity has been noticed. Please follow the examination guidelines.",
                10,
                "critical",
            )
        if state == STATE_WARNING:
            return ("Please continue to follow the examination guidelines.", 10, "warning")
        return ("", 0, "none")

    def _advance_message(self, message, priority, state_changed, now):
        if not message:
            if self.message and (now - self._message_since) < MIN_MESSAGE_DISPLAY:
                return
            if self.message:
                self.message = ""
                self._current_priority = 0
                self._message_revision += 1
            return

        if message == self.message:
            return

        if (not state_changed
                and not self.message
                and message == self._last_message_text
                and (now - self._last_message_shown) < MESSAGE_COOLDOWN):
            return

        can_replace = (
            state_changed
            or not self.message
            or priority > self._current_priority
            or (now - self._last_message_shown) >= MESSAGE_COOLDOWN
        )
        if not can_replace:
            return

        self.message = message
        self._message_since = now
        self._last_message_shown = now
        self._last_message_text = message
        self._current_priority = priority
        self._message_revision += 1

    def _monitor(self, label, message, now):
        changed = (
            self.label != label
            or self.message != message
            or not self.monitoring
        )
        self.state = STATE_NEUTRAL
        self.label = label
        self.message = message
        self.tone = "muted"
        self.asset = "neutral"
        self.monitoring = True
        self._lower_candidate = None
        self._lower_since = 0.0
        self._message_since = now
        self._last_message_shown = now
        self._last_message_text = message
        self._current_priority = 100
        if changed:
            self._message_revision += 1
        return self.snapshot()
