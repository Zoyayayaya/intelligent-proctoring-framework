import unittest
from unittest.mock import patch

from head_detector import HeadDetector


class HeadStraightTimeTests(unittest.TestCase):
    def setUp(self):
        self.detector = HeadDetector.__new__(HeadDetector)
        self.detector.head_tracking_stats = {
            "head_direction": "head_straight",
            "head_direction_vector": (0, 0, 0),
            "head_movement_count": 0,
            "slight_movement_count": 0,
            "last_movement_time": 100.0,
            "tracking_start_time": 100.0,
            "straight_time_percentage": 0.0,
            "straight_head_time": 0.0,
            "last_status_change_time": 100.0,
            "last_update_time": 100.0,
        }

    def update_at(self, now):
        with patch("head_detector.time.time", return_value=now):
            self.detector.update_head_metrics(
                "head_straight", "Head Straight", (0, 0, 0))

    def test_straight_time_counts_each_interval_once(self):
        self.update_at(101.0)
        self.update_at(102.0)
        self.update_at(103.0)

        self.assertAlmostEqual(
            self.detector.head_tracking_stats["straight_head_time"], 3.0)
        self.assertAlmostEqual(
            self.detector.head_tracking_stats["straight_time_percentage"], 100.0)

    def test_non_straight_head_does_not_add_straight_time(self):
        self.update_at(101.0)
        with patch("head_detector.time.time", return_value=102.0):
            self.detector.update_head_metrics(
                "head_away", "Head Away", (0, 0, 0))

        self.assertAlmostEqual(
            self.detector.head_tracking_stats["straight_head_time"], 1.0)

    def test_percentage_is_capped_at_100(self):
        self.detector.head_tracking_stats["straight_head_time"] = 50.0

        self.update_at(101.0)

        self.assertLessEqual(
            self.detector.head_tracking_stats["straight_time_percentage"], 100.0)


if __name__ == "__main__":
    unittest.main()
