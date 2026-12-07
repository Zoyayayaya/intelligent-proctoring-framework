"""Event-based behavioural risk scoring.

The scoring layer consumes detector outputs; it never runs inference itself.
It keeps one continuous episode per behaviour instead of adding points on every
frame, decays old evidence, and exposes a stable 0-100 risk score with a
per-signal explanation.

Policy currently approved:
- Initial 20-second identity verification is a gate; no risk score until the
  verifier reports ``Verified`` (or an already-complete verified state).
- Face penalties: lost identity 35, multiple faces 30, prolonged absence 15.
- Only phones are scored as objects.
- Tab switches: 10 / 20 / 30 for the 1st / 2nd / 3rd switch; third still
  terminates the exam in the browser.
- Speech is intentionally not scored.
"""

from __future__ import annotations

import math
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Optional


SCORE_BANDS = (
    (20, "Normal"),
    (40, "Low"),
    (60, "Moderate"),
    (80, "High"),
    (101, "Critical"),
)


def classify(score: float) -> str:
    for ceiling, label in SCORE_BANDS:
        if score < ceiling:
            return label
    return "Critical"


def _duration_factor(duration: float, minimum: float, full: float) -> float:
    if duration <= minimum:
        return 0.0
    if full <= minimum:
        return 1.0
    return max(0.0, min(1.0, (duration - minimum) / (full - minimum)))


@dataclass
class Episode:
    kind: str
    group: str
    weight: float
    half_life: float
    now: float
    confidence: float = 1.0
    min_duration: float = 0.0
    full_duration: float = 1.0
    hold: float = 1.0
    pulse: bool = False
    points: float = 0.0
    active: bool = True
    started_at: float = field(default=0.0)
    last_seen: float = field(default=0.0)
    last_update: float = field(default=0.0)
    ended_at: Optional[float] = None

    def __post_init__(self):
        self.started_at = self.now
        self.last_seen = self.now
        self.last_update = self.now
        if self.pulse:
            self.active = False
            self.points = self.weight * self.confidence

    def decay(self, now: float) -> None:
        dt = max(0.0, now - self.last_update)
        if dt > 0.0:
            if self.half_life > 0:
                self.points *= math.exp(-math.log(2.0) * dt / self.half_life)
            else:
                self.points = 0.0
            self.last_update = now

    def update_present(self, now: float, confidence: float = 1.0) -> float:
        self.decay(now)
        self.active = True
        self.ended_at = None
        self.last_seen = now
        self.confidence = max(0.0, min(1.0, confidence))
        factor = _duration_factor(now - self.started_at, self.min_duration,
                                  self.full_duration)
        self.points = self.weight * factor * self.confidence
        return self.points

    def update_absent(self, now: float) -> float:
        self.decay(now)
        if self.active and (now - self.last_seen) >= self.hold:
            self.active = False
            self.ended_at = now
        return self.points

    def as_contribution(self) -> dict:
        return {
            "event": self.kind,
            "group": self.group,
            "points": round(self.points, 1),
            "active": self.active,
            "confidence": round(self.confidence, 3),
            "duration_s": round(max(0.0, (self.ended_at or self.last_update) - self.started_at), 1),
        }


class ScoringEngine:
    """One risk engine per proctoring session."""

    GROUP_CAPS = {
        "identity": 45.0,
        "attention": 25.0,
        "objects": 45.0,
        "context": 30.0,
    }

    def __init__(self):
        self.active = False
        self.session_id = None
        self.user_id = None
        self.started_at = 0.0
        self.identity_ok = False
        self.identity_failed = False
        self.verified_at = None
        self.identity_fail_streak = 0
        self.last_identity_failure = 0.0
        self.tab_count = 0
        self._tabs_applied = 0
        self.episodes = []
        self._active = {}
        self.raw_score = 0.0
        self.score = 0.0
        self.peak = 0.0
        self.history = deque(maxlen=1800)
        self.updated_at = 0.0
        self._has_score = False

    # -- lifecycle ---------------------------------------------------------
    def start_session(self, session_id=None, user_id=None, now=None):
        now = time.time() if now is None else now
        self.active = True
        self.session_id = session_id
        self.user_id = user_id
        self.started_at = now
        self.identity_ok = False
        self.identity_failed = False
        self.verified_at = None
        self.identity_fail_streak = 0
        self.last_identity_failure = 0.0
        self.tab_count = 0
        self._tabs_applied = 0
        self.episodes = []
        self._active = {}
        self.raw_score = 0.0
        self.score = 0.0
        self.peak = 0.0
        self.history.clear()
        self.updated_at = now
        self._has_score = False
        return self.snapshot(now)

    def stop_session(self):
        self.active = False
        return self.snapshot(self.updated_at or time.time())

    # -- public events -----------------------------------------------------
    def on_tab_switch(self, now=None):
        """Called once per browser tab-switch event."""
        if not self.active:
            return self.snapshot(now)
        now = time.time() if now is None else now
        self.tab_count += 1
        if self.identity_ok:
            self._apply_tab_points(now)
        self._recompute(now)
        return self.snapshot(now)

    def update(self, snapshot: dict, now=None):
        """Reconcile with a detector snapshot. Call at ~1 Hz."""
        if not self.active:
            return self.snapshot(now)
        now = time.time() if now is None else now
        self.updated_at = now

        status = snapshot.get("verification_status")
        verification_elapsed = snapshot.get("verification_elapsed", 0.0)
        try:
            verification_elapsed = float(verification_elapsed)
        except (TypeError, ValueError):
            verification_elapsed = 0.0

        if not self.identity_ok:
            if status == "Verified":
                self.identity_ok = True
                self.verified_at = now
                self.identity_failed = False
                self._apply_tab_points(now)
            elif verification_elapsed >= 20.0 and not self.identity_ok:
                self.identity_failed = True

        if not self.identity_ok:
            self._decay_all(now)
            self._recompute(now)
            return self.snapshot(now, history=False)

        # Identity risk only after the gate.
        if status == "Failed":
            self.identity_fail_streak += 1
        else:
            self.identity_fail_streak = 0
        if (self.identity_fail_streak >= 2
                and now - self.last_identity_failure >= 120.0):
            self._pulse("identity_failure", "identity", 35.0, now, half_life=120.0)
            self.last_identity_failure = now

        face_count = snapshot.get("face_count")
        no_face = bool(snapshot.get("no_face"))

        self._continuous(
            "face_absent", "identity", 15.0, now,
            present=no_face,
            confidence=1.0,
            minimum=5.0,
            full=15.0,
            half_life=120.0,
            hold=2.0,
        )
        self._continuous(
            "multiple_faces", "identity", 30.0, now,
            present=(face_count is not None and face_count > 1),
            confidence=1.0,
            minimum=1.0,
            full=5.0,
            half_life=60.0,
            hold=2.0,
        )
        self._continuous(
            "gaze_away", "attention", 15.0, now,
            present=snapshot.get("gaze_away", False),
            confidence=1.0,
            minimum=2.0,
            full=10.0,
            half_life=30.0,
            hold=2.0,
        )
        self._continuous(
            "head_away", "attention", 10.0, now,
            present=snapshot.get("head_away", False),
            confidence=1.0,
            minimum=2.0,
            full=10.0,
            half_life=30.0,
            hold=2.0,
        )
        # A phone is a high-severity event. The detector already applies its
        # own confidence threshold; once the event is sustained, the penalty
        # is not reduced by detector confidence.
        self._continuous(
            "phone", "objects", 45.0, now,
            present=bool(snapshot.get("phone_visible")),
            confidence=1.0,
            minimum=1.0,
            full=5.0,
            half_life=45.0,
            hold=2.0,
        )

        self._recompute(now)
        return self.snapshot(now)

    # -- internals ---------------------------------------------------------
    def _apply_tab_points(self, now):
        while self._tabs_applied < self.tab_count:
            self._tabs_applied += 1
            points = (10.0, 20.0, 30.0)[min(self._tabs_applied, 3) - 1]
            self._pulse("tab_switch", "context", points, now, half_life=300.0,
                        confidence=1.0)

    def _pulse(self, kind, group, points, now, half_life, confidence=1.0):
        episode = Episode(kind=kind, group=group, weight=points,
                          half_life=half_life, now=now,
                          confidence=confidence, pulse=True)
        self.episodes.append(episode)
        return episode

    def _continuous(self, kind, group, weight, now, present, confidence,
                    minimum, full, half_life, hold):
        episode = self._active.get(kind)
        if present:
            if (episode is None
                    or (not episode.active and episode.ended_at is not None
                        and now - episode.ended_at >= hold)):
                episode = Episode(kind=kind, group=group, weight=weight,
                                  half_life=half_life, now=now,
                                  min_duration=minimum, full_duration=full,
                                  hold=hold)
                self._active[kind] = episode
                self.episodes.append(episode)
            episode.update_present(now, confidence)
        elif episode is not None:
            episode.update_absent(now)
            if not episode.active:
                self._active.pop(kind, None)

    def _decay_all(self, now):
        for episode in self.episodes:
            episode.decay(now)

    def _recompute(self, now):
        self._decay_all(now)
        group_points = defaultdict(float)
        for episode in self.episodes:
            if episode.points > 0.01:
                group_points[episode.group] += episode.points

        group_scores = {
            group: min(cap, group_points.get(group, 0.0))
            for group, cap in self.GROUP_CAPS.items()
        }
        self.raw_score = min(100.0, sum(group_scores.values()))
        alpha = 0.5
        if self._has_score:
            self.score = alpha * self.raw_score + (1.0 - alpha) * self.score
        else:
            self.score = self.raw_score
            self._has_score = True
        self.peak = max(self.peak, self.raw_score)
        self.history.append({
            "t": round(now, 3),
            "score": int(round(self.score)),
            "raw": int(round(self.raw_score)),
            "category": classify(int(round(self.score))),
        })
        # Drop old, fully decayed episodes.
        cutoff = now - 600.0
        self.episodes = [
            episode for episode in self.episodes
            if episode.active or episode.points > 0.05 or episode.started_at >= cutoff
        ]

    def snapshot(self, now=None, history=True):
        now = time.time() if now is None else now
        contributions = sorted(
            (episode for episode in self.episodes if episode.points >= 0.5),
            key=lambda episode: episode.points,
            reverse=True,
        )[:5]
        payload = {
            "score": int(round(self.score)),
            "raw_score": int(round(self.raw_score)),
            "category": classify(int(round(self.score))),
            "pending_identity": not self.identity_ok and not self.identity_failed,
            "identity_ok": self.identity_ok,
            "identity_failed": self.identity_failed,
            "tab_switch_count": self.tab_count,
            "peak_score": int(round(self.peak)),
            "contributions": [episode.as_contribution() for episode in contributions],
            "group_scores": {
                group: round(min(cap, sum(
                    episode.points for episode in self.episodes
                    if episode.group == group
                )), 1)
                for group, cap in self.GROUP_CAPS.items()
            },
            "updated_at": round(now, 3),
        }
        if history:
            payload["history"] = list(self.history)[-20:]
        return payload
