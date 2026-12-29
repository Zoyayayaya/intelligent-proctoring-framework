"""Gaze tests on real MediaPipe landmarks with synthetic iris shifts.

This is not a human-subject study: it uses one stored face image and moves the
iris landmarks by known pixel amounts, then checks the normalised classifier.
It complements the pure synthetic tests by exercising real eye geometry.
"""

import os
import types
import unittest

import cv2

from eye_tracker import EyeTracker, LEFT_IRIS, RIGHT_IRIS, measure_gaze
from gaze import GazeClassifier


PHOTOS = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "passport_photos")


def first_photo():
    if not os.path.isdir(PHOTOS):
        return None
    for name in sorted(os.listdir(PHOTOS)):
        if name.lower().endswith((".jpg", ".jpeg", ".png")):
            return os.path.join(PHOTOS, name)
    return None


@unittest.skipUnless(first_photo(), "No face image available")
class RealLandmarkGazeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tracker = EyeTracker()
        image = cv2.resize(cv2.imread(first_photo()), (640, 480))
        results = cls.tracker.detect_face(
            cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        if (not results.multi_face_landmarks):
            raise unittest.SkipTest("MediaPipe did not find a face")
        cls.landmarks = results.multi_face_landmarks[0].landmark
        cls.width = image.shape[1]
        cls.height = image.shape[0]

    @classmethod
    def tearDownClass(cls):
        try:
            cls.tracker.face_mesh.close()
        except Exception:
            pass

    def shifted(self, dx_px, dy_px):
        points = [types.SimpleNamespace(x=p.x, y=p.y, z=p.z)
                  for p in self.landmarks]
        for index in LEFT_IRIS + RIGHT_IRIS:
            points[index].x += dx_px / self.width
            points[index].y += dy_px / self.height
        return measure_gaze(points, self.width, self.height)

    def classifier(self, baseline):
        classifier = GazeClassifier()
        now = 0.0
        for _ in range(classifier.calibration_frames):
            now += 1 / 15
            classifier.update(baseline.rel_x, baseline.rel_y,
                              baseline.quality, now)
        return classifier, now

    def run_sequence(self, classifier, now, dx_px, dy_px, frames=20):
        measurement = self.shifted(dx_px, dy_px)
        results = []
        for _ in range(frames):
            now += 1 / 15
            results.append(classifier.update(
                measurement.rel_x, measurement.rel_y,
                measurement.quality, now))
        return results, now

    def test_baseline_and_tiny_movements_stay_centred(self):
        baseline = self.shifted(0, 0)
        classifier, now = self.classifier(baseline)
        for dx, dy in ((0, 0), (1, 0), (-2, 0), (2, 1), (-1, -1)):
            results, now = self.run_sequence(
                classifier, now, dx, dy, frames=15)
            self.assertEqual(results[-1].code, "looking_at_screen",
                             (dx, dy, results[-1]))

    def test_clear_horizontal_glance_is_recognised(self):
        baseline = self.shifted(0, 0)
        classifier, now = self.classifier(baseline)
        # Shift by ~0.27 of the eye width (eye width is ~55 px in this frame).
        results, now = self.run_sequence(classifier, now, 15, 0, frames=20)
        self.assertEqual(results[-1].code, "looking_right")
        self.assertLess(results[-1].confidence, 100.0)
        self.assertGreater(results[-1].confidence, 70.0)

        classifier, now = self.classifier(baseline)
        results, now = self.run_sequence(classifier, now, -15, 0, frames=20)
        self.assertEqual(results[-1].code, "looking_left")

    def test_marginal_glance_has_low_confidence(self):
        baseline = self.shifted(0, 0)
        classifier, now = self.classifier(baseline)
        results, now = self.run_sequence(classifier, now, 5, 0, frames=20)
        self.assertEqual(results[-1].code, "looking_right")
        self.assertLess(results[-1].confidence, 70.0)

    def test_vertical_movements_are_relative_to_baseline(self):
        baseline = self.shifted(0, 0)
        classifier, now = self.classifier(baseline)
        results, now = self.run_sequence(classifier, now, 0, -6, frames=20)
        self.assertEqual(results[-1].code, "looking_up")

        classifier, now = self.classifier(baseline)
        results, now = self.run_sequence(classifier, now, 0, 6, frames=20)
        self.assertEqual(results[-1].code, "looking_down")


if __name__ == "__main__":
    unittest.main()
