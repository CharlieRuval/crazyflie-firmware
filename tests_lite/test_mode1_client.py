import math
import unittest

from crazyflie_lite import SimulatedMode1, WorldVelocity


class Mode1ClientTest(unittest.TestCase):
    def setUp(self):
        self.now = 100
        self.sender = SimulatedMode1(
            session=7, clock_ms=lambda: self.now, max_age_ms=100,
            speed_limit=2, yaw_rate_limit=4,
        )
        self.reference = WorldVelocity(0.5, -0.25, 1, math.pi / 2)

    def test_si_frame_matches_c_fixture_and_mailbox_drains(self):
        self.sender.publish_velocity(self.reference, captured_ms=100)
        self.assertEqual(self.sender.drain(), (bytes.fromhex(
            "01070000000000000064000000000000000000003f000080be0000803fdb0fc93f"
        ),))
        self.assertEqual(self.sender.drain(), ())

    def test_rejects_invalid_values_without_consuming_sequence(self):
        for value in (math.nan, math.inf, -math.inf, 2.01, True, "1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.sender.publish_velocity(WorldVelocity(value, 0, 0, 0), captured_ms=100)
        self.sender.publish_velocity(self.reference, captured_ms=100)
        self.assertEqual(self.sender.drain()[0][5:9], bytes(4))

    def test_rejects_stale_future_and_repeated_capture(self):
        for capture in (0, 101, -1, 1.0, False):
            with self.subTest(capture=capture), self.assertRaises(ValueError):
                self.sender.publish_velocity(self.reference, captured_ms=capture)
        self.sender.publish_velocity(self.reference, captured_ms=1)
        with self.assertRaises(ValueError):
            self.sender.publish_velocity(self.reference, captured_ms=1)
        self.sender.publish_velocity(self.reference, captured_ms=100)
        self.assertEqual(self.sender.drain()[1][5:9], b"\x01\x00\x00\x00")

    def test_invalid_configuration(self):
        for session in (0, -1, True, 2**32):
            with self.subTest(session=session), self.assertRaises(ValueError):
                SimulatedMode1(session=session, clock_ms=lambda: 0, max_age_ms=100,
                               speed_limit=2, yaw_rate_limit=4)
