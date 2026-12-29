"""Normalised iris-measurement tests using synthetic FaceMesh landmarks.

No camera or MediaPipe graph is created; the measurement function is the same
one the tracker uses in production.
"""

import math
import types
import unittest

from eye_tracker import measure_gaze


WIDTH = 640
HEIGHT = 480

LEFT_CORNERS = (33, 133)
RIGHT_CORNERS = (362, 263)
LEFT_LIDS = (159, 145)
RIGHT_LIDS = (386, 374)
LEFT_IRIS = (468, 469, 470, 471, 472)
RIGHT_IRIS = (473, 474, 475, 476, 477)


def make_landmarks(rel_x=0.0, rel_y=0.0, blink=False, roll_degrees=0.0):
    points = [types.SimpleNamespace(x=0.5, y=0.5, z=0.0) for _ in range(478)]

    def rotate(px, py, cx, cy):
        angle = math.radians(roll_degrees)
        dx, dy = px - cx, py - cy
        return (cx + dx * math.cos(angle) - dy * math.sin(angle),
                cy + dx * math.sin(angle) + dy * math.cos(angle))

    def set_eye(corners, lids, iris_indices, centre_x):
        width = 0.10
        height = 0.040 if not blink else 0.002
        left = (centre_x - width / 2, 0.50)
        right = (centre_x + width / 2, 0.50)
        upper = (centre_x, 0.50 - height / 2)
        lower = (centre_x, 0.50 + height / 2)
        if roll_degrees:
            left = rotate(*left, centre_x, 0.50)
            right = rotate(*right, centre_x, 0.50)
            upper = rotate(*upper, centre_x, 0.50)
            lower = rotate(*lower, centre_x, 0.50)

        for index, (x, y) in zip(corners, (left, right)):
            points[index].x, points[index].y = x, y
        for index, (x, y) in zip(lids, (upper, lower)):
            points[index].x, points[index].y = x, y

        iris_x = centre_x + rel_x * width
        iris_y = 0.50 + rel_y * (height if not blink else 0.04)
        if roll_degrees:
            iris_x, iris_y = rotate(iris_x, iris_y, centre_x, 0.50)
        for index in iris_indices:
            points[index].x, points[index].y = iris_x, iris_y

    set_eye(LEFT_CORNERS, LEFT_LIDS, LEFT_IRIS, 0.35)
    set_eye(RIGHT_CORNERS, RIGHT_LIDS, RIGHT_IRIS, 0.60)
    return points


class MeasurementTests(unittest.TestCase):
    def test_centred_measurement_is_near_zero(self):
        measurement = measure_gaze(make_landmarks(), WIDTH, HEIGHT)
        self.assertIsNotNone(measurement)
        self.assertAlmostEqual(measurement.rel_x, 0.0, places=3)
        self.assertAlmostEqual(measurement.rel_y, 0.0, places=3)
        self.assertGreater(measurement.quality, 0.9)

    def test_positive_horizontal_shift_is_right(self):
        measurement = measure_gaze(
            make_landmarks(rel_x=0.25), WIDTH, HEIGHT)
        self.assertAlmostEqual(measurement.rel_x, 0.25, places=3)

    def test_negative_horizontal_shift_is_left(self):
        measurement = measure_gaze(
            make_landmarks(rel_x=-0.25), WIDTH, HEIGHT)
        self.assertAlmostEqual(measurement.rel_x, -0.25, places=3)

    def test_negative_vertical_shift_is_up(self):
        measurement = measure_gaze(
            make_landmarks(rel_y=-0.30), WIDTH, HEIGHT)
        self.assertAlmostEqual(measurement.rel_y, -0.30, places=3)

    def test_positive_vertical_shift_is_down(self):
        measurement = measure_gaze(
            make_landmarks(rel_y=0.30), WIDTH, HEIGHT)
        self.assertAlmostEqual(measurement.rel_y, 0.30, places=3)

    def test_measurement_is_resolution_independent(self):
        small = measure_gaze(make_landmarks(rel_x=0.2), 320, 240)
        large = measure_gaze(make_landmarks(rel_x=0.2), 1280, 960)
        self.assertAlmostEqual(small.rel_x, large.rel_x, places=3)

    def test_blink_is_detected(self):
        measurement = measure_gaze(
            make_landmarks(blink=True), WIDTH, HEIGHT)
        self.assertTrue(measurement.blinking)

    def test_head_roll_does_not_create_horizontal_offset(self):
        rolled = measure_gaze(
            make_landmarks(roll_degrees=15), WIDTH, HEIGHT)
        self.assertAlmostEqual(rolled.rel_x, 0.0, places=3)

    def test_degenerate_eye_geometry_returns_none(self):
        points = make_landmarks()
        # Collapse both eyes to a few pixels, as happens on a distant face.
        for left_index, right_index in (LEFT_CORNERS, RIGHT_CORNERS):
            points[left_index].x += 0.045
            points[right_index].x -= 0.045
        measurement = measure_gaze(points, WIDTH, HEIGHT)
        self.assertIsNone(measurement)


if __name__ == "__main__":
    unittest.main()
