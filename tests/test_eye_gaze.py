"""Compatibility checks for the legacy ``EyeTracker.classify_gaze`` wrapper.

The full classifier behaviour lives in ``test_gaze_classifier.py``.
"""

import unittest

from eye_tracker import EyeTracker


class LegacyGazeWrapperTests(unittest.TestCase):
    def setUp(self):
        self.tracker = EyeTracker.__new__(EyeTracker)

    def classify(self, x, y):
        return self.tracker.classify_gaze(x, y, 0.0, 0.0, 0.09, 0.12)[0]

    def test_center(self):
        self.assertEqual(self.classify(0.0, 0.0), "looking_at_screen")

    def test_up(self):
        self.assertEqual(self.classify(0.0, -0.20), "looking_up")

    def test_down(self):
        self.assertEqual(self.classify(0.0, 0.20), "looking_down")

    def test_left(self):
        self.assertEqual(self.classify(-0.20, 0.0), "looking_left")

    def test_right(self):
        self.assertEqual(self.classify(0.20, 0.0), "looking_right")


if __name__ == "__main__":
    unittest.main()
