"""Gaze-stability regression tests (no camera or MediaPipe required).

These tests drive the real decision logic with synthetic normalised
measurements.  They establish that natural micro-movements stay centred,
sustained excursions are recognised, and confidence is never a hard 100% for a
marginal direction.
"""

import unittest

from gaze import (
    CODE_BLINK,
    CODE_CENTER,
    CODE_DOWN,
    CODE_LEFT,
    CODE_RIGHT,
    CODE_UNCERTAIN,
    CODE_UP,
    GazeClassifier,
    is_directional_event,
)


DT = 1.0 / 15.0


def calibrated_classifier(**kwargs):
    classifier = GazeClassifier(**kwargs)
    now = 0.0
    for _ in range(classifier.calibration_frames):
        now += DT
        classifier.update(0.0, 0.0, quality=1.0, now=now)
    assert classifier.calibrated
    return classifier, now


def feed(classifier, now, rel_x=0.0, rel_y=0.0, frames=1, quality=1.0,
         **kwargs):
    results = []
    for _ in range(frames):
        now += DT
        results.append(classifier.update(
            rel_x, rel_y, quality=quality, now=now, **kwargs))
    return results, now


class CalibrationTests(unittest.TestCase):
    def test_calibration_requires_samples_and_then_centres(self):
        classifier = GazeClassifier(calibration_frames=10,
                                    min_calibration_samples=5)
        now = 0.0
        for _ in range(9):
            now += DT
            result = classifier.update(0.02, 0.02, quality=1.0, now=now)
            self.assertEqual(result.code, "calibrating")
        now += DT
        result = classifier.update(0.02, 0.02, quality=1.0, now=now)
        self.assertTrue(classifier.calibrated)
        self.assertEqual(result.code, CODE_CENTER)

    def test_personal_baseline_is_used(self):
        classifier = GazeClassifier()
        now = 0.0
        # This candidate's natural centre sits visibly to the right/below zero.
        for _ in range(classifier.calibration_frames):
            now += DT
            classifier.update(0.12, -0.08, quality=1.0, now=now)
        results, now = feed(classifier, now, 0.12, -0.08, frames=30)
        self.assertTrue(all(result.code == CODE_CENTER for result in results))

    def test_low_quality_samples_do_not_calibrate(self):
        classifier = GazeClassifier(calibration_frames=5)
        now = 0.0
        for _ in range(10):
            now += DT
            result = classifier.update(0.0, 0.0, quality=0.0, now=now)
        self.assertFalse(classifier.calibrated)
        self.assertEqual(result.code, CODE_UNCERTAIN)

    def test_centred_reference_adapts_slowly_to_a_new_posture(self):
        classifier = GazeClassifier(adaptation=0.01)
        now = 0.0
        for _ in range(classifier.calibration_frames):
            now += DT
            classifier.update(0.0, 0.0, quality=1.0, now=now)

        # A small, persistent offset (e.g. a shifted chair) is absorbed.
        for _ in range(60):
            now += DT
            result = classifier.update(0.03, 0.0, quality=1.0, now=now)
        self.assertEqual(result.code, CODE_CENTER)
        self.assertGreater(classifier.reference_x, 0.01)

        # A clear sideways glance is not absorbed and is still reported.
        results, now = feed(classifier, now, 0.35, 0.0, frames=20)
        self.assertEqual(results[-1].code, CODE_RIGHT)

    def test_sustained_direction_is_not_absorbed(self):
        classifier = GazeClassifier(adaptation=0.01)
        now = 0.0
        for _ in range(classifier.calibration_frames):
            now += DT
            classifier.update(0.0, 0.0, quality=1.0, now=now)
        results, now = feed(classifier, now, 0.30, 0.0, frames=300)
        self.assertEqual(results[-1].code, CODE_RIGHT)
        self.assertAlmostEqual(classifier.reference_x, 0.0, places=3)


class NaturalMovementTests(unittest.TestCase):
    def setUp(self):
        self.classifier, self.now = calibrated_classifier(
            deadzone_x=0.09, deadzone_y=0.12, persistence=0.35)

    def test_tiny_fluctuations_stay_centred(self):
        pattern = [0.00, 0.04, -0.03, 0.06, -0.05, 0.02, -0.06, 0.05]
        results = []
        for _ in range(10):
            for value in pattern:
                batch, self.now = feed(
                    self.classifier, self.now, value, value * 0.6, frames=1)
                results.extend(batch)
        self.assertTrue(all(result.code == CODE_CENTER for result in results))

    def test_just_outside_old_threshold_is_not_a_direction(self):
        # The old classifier used a 0.04 normalised threshold with a 2.5x
        # amplification, so 0.02 raw was already "Looking Right (100%)".
        results, self.now = feed(
            self.classifier, self.now, 0.05, 0.0, frames=60)
        self.assertTrue(all(result.code == CODE_CENTER for result in results))

    def test_single_spike_is_smoothed_away(self):
        results, self.now = feed(
            self.classifier, self.now, 0.45, 0.0, frames=1)
        self.assertEqual(results[0].code, CODE_CENTER)

    def test_blink_does_not_become_a_direction(self):
        self.now += DT
        blink = self.classifier.mark_blink(self.now)
        self.assertEqual(blink.code, CODE_BLINK)
        results, self.now = feed(self.classifier, self.now, 0.01, 0.0, frames=5)
        self.assertTrue(all(result.code == CODE_CENTER for result in results))


class DirectionTests(unittest.TestCase):
    def setUp(self):
        self.classifier, self.now = calibrated_classifier(
            deadzone_x=0.09, deadzone_y=0.12, persistence=0.35)

    def test_sustained_right_is_recognised_after_persistence(self):
        results, self.now = feed(
            self.classifier, self.now, 0.34, 0.0, frames=20)
        early = results[:3]
        self.assertTrue(all(result.code == CODE_CENTER for result in early))
        self.assertEqual(results[-1].code, CODE_RIGHT)
        self.assertIn("Looking Right", results[-1].status)

    def test_sustained_left_is_recognised(self):
        results, self.now = feed(
            self.classifier, self.now, -0.34, 0.0, frames=20)
        self.assertEqual(results[-1].code, CODE_LEFT)

    def test_sustained_up_and_down_are_recognised(self):
        up, _ = feed(self.classifier, self.now, 0.0, -0.42, frames=20)
        self.assertEqual(up[-1].code, CODE_UP)

        classifier, now = calibrated_classifier(
            deadzone_x=0.09, deadzone_y=0.12, persistence=0.35)
        down, _ = feed(classifier, now, 0.0, 0.42, frames=20)
        self.assertEqual(down[-1].code, CODE_DOWN)

    def test_short_excursion_is_not_published(self):
        results, self.now = feed(
            self.classifier, self.now, 0.34, 0.0, frames=3)
        self.assertTrue(all(result.code == CODE_CENTER for result in results))

    def test_confidence_is_meaningful_and_never_100(self):
        marginal, self.now = feed(
            self.classifier, self.now, 0.10, 0.0, frames=15)
        marginal_conf = marginal[-1].confidence
        self.assertEqual(marginal[-1].code, CODE_RIGHT)
        self.assertLessEqual(marginal_conf, 65.0)

        classifier, now = calibrated_classifier(
            deadzone_x=0.09, deadzone_y=0.12, persistence=0.35)
        strong, _ = feed(classifier, now, 0.45, 0.0, frames=20)
        strong_conf = strong[-1].confidence
        self.assertGreater(strong_conf, marginal_conf)
        self.assertLess(strong_conf, 100.0)
        self.assertLess(marginal_conf, 100.0)

    def test_marginal_label_is_not_a_scoring_event(self):
        self.assertFalse(is_directional_event(CODE_RIGHT, 54.0))
        self.assertFalse(is_directional_event(CODE_CENTER, 99.0))
        self.assertTrue(is_directional_event(CODE_RIGHT, 80.0))

        marginal, self.now = feed(
            self.classifier, self.now, 0.10, 0.0, frames=15)
        self.assertEqual(marginal[-1].code, CODE_RIGHT)
        self.assertFalse(is_directional_event(
            marginal[-1].code, marginal[-1].confidence))

        classifier, now = calibrated_classifier()
        strong, _ = feed(classifier, now, 0.45, 0.0, frames=20)
        self.assertTrue(is_directional_event(
            strong[-1].code, strong[-1].confidence))

    def test_hysteresis_prevents_rapid_switching(self):
        results, self.now = feed(
            self.classifier, self.now, 0.18, 0.0, frames=12)
        self.assertEqual(results[-1].code, CODE_RIGHT)

        # Oscillate between the entry threshold and the hysteresis band.
        transitions = 0
        previous = results[-1].code
        for _ in range(40):
            for value in (0.16, 0.12, 0.10):
                batch, self.now = feed(
                    self.classifier, self.now, value, 0.0, frames=1)
                code = batch[0].code
                if code != previous:
                    transitions += 1
                    previous = code
        self.assertLessEqual(transitions, 2)

    def test_return_to_centre_requires_persistence(self):
        results, self.now = feed(
            self.classifier, self.now, 0.34, 0.0, frames=20)
        self.assertEqual(results[-1].code, CODE_RIGHT)
        recentre, self.now = feed(
            self.classifier, self.now, 0.0, 0.0, frames=2)
        self.assertEqual(recentre[-1].code, CODE_RIGHT)
        recentre, self.now = feed(
            self.classifier, self.now, 0.0, 0.0, frames=10)
        self.assertEqual(recentre[-1].code, CODE_CENTER)


class UncertaintyTests(unittest.TestCase):
    def setUp(self):
        self.classifier, self.now = calibrated_classifier()

    def test_lost_landmarks_become_uncertain_not_directional(self):
        results, self.now = feed(
            self.classifier, self.now, 0.0, 0.0, frames=8, quality=0.0)
        self.assertEqual(results[-1].code, CODE_UNCERTAIN)
        self.assertTrue(results[-1].uncertain)

    def test_single_bad_frame_does_not_flicker(self):
        results, self.now = feed(
            self.classifier, self.now, 0.0, 0.0, frames=1, quality=0.0)
        self.assertEqual(results[0].code, CODE_CENTER)

    def test_single_sample_after_a_long_gap_is_ignored(self):
        # Jump the clock by 1 s and present a strong direction.  The first two
        # frames after the gap must not publish a new label.
        self.now += 1.0
        result = self.classifier.update(
            0.45, 0.0, quality=1.0, now=self.now)
        self.assertEqual(result.code, CODE_CENTER)
        results, self.now = feed(
            self.classifier, self.now, 0.45, 0.0, frames=2)
        self.assertTrue(all(r.code == CODE_CENTER for r in results))
        results, self.now = feed(
            self.classifier, self.now, 0.45, 0.0, frames=12)
        self.assertEqual(results[-1].code, CODE_RIGHT)

    def test_recovery_after_missing_landmarks(self):
        _, self.now = feed(
            self.classifier, self.now, 0.0, 0.0, frames=10, quality=0.0)
        results, self.now = feed(
            self.classifier, self.now, 0.01, 0.01, frames=10)
        self.assertEqual(results[-1].code, CODE_CENTER)

    def test_head_rotation_defers_to_head_detector(self):
        results, self.now = feed(
            self.classifier, self.now, 0.35, 0.0, frames=10,
            head_yaw=20.0)
        self.assertTrue(all(result.code == CODE_UNCERTAIN for result in results))

    def test_no_face_is_explicit(self):
        result = self.classifier.mark_no_face(self.now + DT)
        self.assertEqual(result.code, "no_face")


if __name__ == "__main__":
    unittest.main()
