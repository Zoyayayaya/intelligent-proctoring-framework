import unittest

from avatar import AvatarController


def make_risk(score, events=None, pending=False, failed=False):
    contributions = [
        {
            "event": event,
            "group": "test",
            "points": 10,
            "active": True,
            "confidence": 1.0,
            "duration_s": 3.0,
        }
        for event in (events or [])
    ]
    return {
        "score": score,
        "pending_identity": pending,
        "identity_failed": failed,
        "contributions": contributions,
    }


class AvatarControllerTests(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.controller = AvatarController()

    def update(self, score, events=None, step=1.0, **kwargs):
        self.now += step
        return self.controller.update(
            make_risk(score, events=events, **kwargs),
            monitoring={"camera": True, "face_visible": True},
            now=self.now,
        )

    def test_neutral_score(self):
        self.assertEqual(self.update(10)["state"], "neutral")

    def test_alert_score(self):
        self.assertEqual(self.update(25)["state"], "alert")

    def test_warning_score(self):
        self.assertEqual(self.update(65)["state"], "warning")

    def test_critical_score(self):
        self.assertEqual(self.update(90)["state"], "critical")

    def test_boundary_20(self):
        self.assertEqual(self.update(20)["state"], "alert")

    def test_boundary_50(self):
        self.assertEqual(self.update(50)["state"], "warning")

    def test_boundary_80(self):
        self.assertEqual(self.update(80)["state"], "critical")

    def test_phone_message(self):
        result = self.update(25, events=["phone"])
        self.assertEqual(result["message"], "Please put your phone away.")

    def test_gaze_message(self):
        result = self.update(25, events=["gaze_away"])
        self.assertEqual(result["message"], "Please look towards your screen.")

    def test_head_message(self):
        result = self.update(25, events=["head_away"])
        self.assertEqual(result["message"], "Please keep your attention on the examination.")

    def test_multiple_indicator_priority(self):
        result = self.update(65, events=["gaze_away", "head_away"])
        self.assertIn("appropriate examination posture", result["message"])

    def test_phone_priority_over_multiple(self):
        result = self.update(65, events=["phone", "gaze_away", "head_away"])
        self.assertEqual(result["message"], "Please put your phone away.")

    def test_tab_message(self):
        result = self.update(25, events=["tab_switch"])
        self.assertIn("examination tab", result["message"])

    def test_face_absent_message(self):
        result = self.update(25, events=["face_absent"])
        self.assertIn("face clearly visible", result["message"])

    def test_multiple_faces_message(self):
        result = self.update(65, events=["multiple_faces"])
        self.assertIn("registered student", result["message"])

    def test_inactive_contribution_is_ignored(self):
        risk = make_risk(25, events=["phone"])
        risk["contributions"][0]["active"] = False
        result = self.controller.update(risk, now=self.now + 1)
        self.assertNotEqual(result["message"], "Please put your phone away.")

    def test_duplicate_message_not_spammed(self):
        first = self.update(25, events=["gaze_away"])
        revision = first["message_revision"]
        second = self.update(26, events=["gaze_away"], step=1.0)
        self.assertEqual(second["message_revision"], revision)
        self.assertEqual(second["message"], first["message"])

    def test_boundary_flicker_does_not_downgrade_immediately(self):
        self.update(65)
        self.assertEqual(self.controller.state, "warning")
        self.update(49, step=1.0)
        self.assertEqual(self.controller.state, "warning")
        self.update(49, step=1.0)
        self.assertEqual(self.controller.state, "warning")
        self.update(49, step=1.0)
        self.assertEqual(self.controller.state, "warning")
        self.update(49, step=1.0)
        self.assertEqual(self.controller.state, "alert")

    def test_neutral_recovery_requires_interval(self):
        self.update(25)
        self.assertEqual(self.controller.state, "alert")
        for _ in range(9):
            self.update(10)
        self.assertEqual(self.controller.state, "alert")
        for _ in range(2):
            self.update(10)
        self.assertEqual(self.controller.state, "neutral")

    def test_camera_unavailable_is_monitoring_not_accusation(self):
        result = self.controller.update(
            make_risk(90, events=["phone"]),
            monitoring={"camera": False, "face_visible": False},
            now=self.now + 1,
        )
        self.assertEqual(result["state"], "neutral")
        self.assertTrue(result["monitoring"])
        self.assertIn("camera unavailable", result["message"])
        self.assertNotIn("phone", result["message"].lower())

    def test_pending_identity_is_monitoring(self):
        result = self.controller.update(
            make_risk(0, pending=True),
            monitoring={"camera": True, "face_visible": True},
            now=self.now + 1,
        )
        self.assertEqual(result["state"], "neutral")
        self.assertTrue(result["monitoring"])
        self.assertIn("verification", result["message"].lower())

    def test_failed_identity_is_not_an_accusation(self):
        result = self.controller.update(
            make_risk(0, failed=True),
            monitoring={"camera": True, "face_visible": True},
            now=self.now + 1,
        )
        self.assertTrue(result["monitoring"])
        self.assertNotIn("cheat", result["message"].lower())

    def test_monitoring_message_clears_after_verification(self):
        self.controller.update(
            make_risk(0, pending=True),
            monitoring={"camera": True, "face_visible": True},
            now=self.now + 1,
        )
        result = self.update(10, step=1.0)
        self.assertFalse(result["monitoring"])
        self.assertEqual(result["label"], "All good")
        self.assertEqual(result["message"], "")

    def test_critical_without_active_indicator_has_safe_fallback(self):
        result = self.update(90)
        self.assertEqual(result["state"], "critical")
        self.assertIn("examination guidelines", result["message"])
        self.assertNotIn("cheat", result["message"].lower())

    def test_reset(self):
        self.update(90, events=["phone"])
        result = self.controller.reset(now=self.now + 1)
        self.assertEqual(result["state"], "neutral")
        self.assertEqual(result["message"], "")
        self.assertEqual(result["label"], "All good")


if __name__ == "__main__":
    unittest.main()
