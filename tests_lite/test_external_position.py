import struct
import unittest

from crazyflie_lite import CrazyflieLite, ExternalPosition


class RecordingTransport:
    def __init__(self):
        self.packets = []
        self.failure = None

    def send_packet(self, port, channel, payload):
        if self.failure:
            raise self.failure
        self.packets.append((port, channel, payload))


class ExternalPositionTests(unittest.TestCase):
    def setUp(self):
        self.transport = RecordingTransport()
        self.now_ns = 1_000_000_000
        self.client = CrazyflieLite(self.transport, clock_ns=lambda: self.now_ns)

    def test_v1_transport_preserves_world_frame_and_rounds_age_up(self):
        self.client.publish_position(ExternalPosition(1, -2.5, 0.125, self.now_ns - 1_000_001))
        self.assertEqual(self.transport.packets, [(6, 3, struct.pack("<BHfff", 1, 2, 1, -2.5, 0.125))])

    def test_legacy_transport_framing_is_explicit(self):
        self.client.publish_position(ExternalPosition(-1.25, 2, -3, self.now_ns), legacy=True)
        self.assertEqual(self.transport.packets, [(6, 0, struct.pack("<fff", -1.25, 2, -3))])

    def test_invalid_coordinates_never_reach_transport(self):
        for value in (float("nan"), float("inf"), -float("inf"), 1000.1, -1000.1, 10**400, True, "2"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.client.publish_position(ExternalPosition(1, value, 2, self.now_ns))
        self.assertEqual(self.transport.packets, [])

    def test_stale_future_and_invalid_capture_never_reach_transport(self):
        for captured in (self.now_ns - 250_000_000, self.now_ns + 1, -1, 0.5, True):
            with self.subTest(captured=captured):
                with self.assertRaises(ValueError):
                    self.client.publish_position(ExternalPosition(1, 2, 3, captured))
        self.assertEqual(self.transport.packets, [])

    def test_last_valid_age_and_numeric_limits(self):
        self.client.publish_position(ExternalPosition(1000, -1000, 0, self.now_ns - 249_000_000))
        self.assertEqual(struct.unpack("<BHfff", self.transport.packets[0][2]), (1, 249, 1000, -1000, 0))

    def test_does_not_send_duplicate_or_out_of_order_captures(self):
        self.client.publish_position(ExternalPosition(0, 0, 0, self.now_ns))
        for captured in (self.now_ns, self.now_ns - 1):
            with self.assertRaises(ValueError):
                self.client.publish_position(ExternalPosition(0, 0, 0, captured))
        self.assertEqual(len(self.transport.packets), 1)

    def test_transport_failure_does_not_advance_the_capture_watermark(self):
        sample = ExternalPosition(0, 0, 0, self.now_ns)
        self.transport.failure = OSError("transporte simulado no disponible")
        with self.assertRaises(OSError):
            self.client.publish_position(sample)
        self.transport.failure = None
        self.client.publish_position(sample)
        self.assertEqual(len(self.transport.packets), 1)
