import unittest

from eye_tracker import EyeTracker


class GazeVerticalDirectionTests(unittest.TestCase):
    def setUp(self):
        self.tracker = EyeTracker.__new__(EyeTracker)
        self.tracker.max_y_value = 0.2
        self.tracker.min_y_value = -0.2
        self.tracker.calibration_complete = True
        self.tracker.UP_THRESHOLD_MULTIPLIER = 0.8
        self.tracker.DOWN_THRESHOLD_MULTIPLIER = 0.9

    def classify(self, rel_y):
        return self.tracker.classify_gaze(
            0.0, rel_y, 0.0, 0.0, 0.08, 0.05)[0]

    def test_negative_vertical_offset_is_looking_up(self):
        self.assertEqual(self.classify(-0.10), "looking_up")

    def test_positive_vertical_offset_is_looking_down(self):
        self.assertEqual(self.classify(0.10), "looking_down")

    def test_centered_is_looking_at_screen(self):
        self.assertEqual(self.classify(0.0), "looking_at_screen")


if __name__ == "__main__":
    unittest.main()
