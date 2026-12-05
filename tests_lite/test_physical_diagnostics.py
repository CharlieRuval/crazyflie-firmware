import struct
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from tools.diagnostics.physical import Diagnostics


class DiagnosticProtocolTest(unittest.TestCase):
    def setUp(self):
        self.link = Mock()
        self.packet = Mock()
        self.diagnostic = Diagnostics(self.link, lambda: self.packet)

    def test_command_ports_and_volatile_log_reset_are_rejected(self):
        for port, channel, command in ((3, 0, 0), (7, 0, 0), (9, 1, 1), (13, 0, 1),
                                       (2, 2, 0), (5, 1, 5)):
            with self.subTest(port=port, channel=channel, command=command), self.assertRaises(ValueError):
                self.diagnostic.request(port, channel, bytes([command]), b"")
        self.link.send_packet.assert_not_called()

    def test_identity_uses_only_platform_version_channel(self):
        self.link.receive_packet.side_effect = [
            SimpleNamespace(port=13, channel=0, data=b"\0BAD"),
            SimpleNamespace(port=13, channel=1, data=b"\0\x0c\0\0\0"),
            SimpleNamespace(port=13, channel=1, data=b"\x01test-version"),
            SimpleNamespace(port=13, channel=1, data=b"\x02Crazyflie 2.1"),
        ]
        self.assertEqual(self.diagnostic.identify(), {
            "protocol": 12, "firmware": "test-version", "device": "Crazyflie 2.1",
        })
        self.assertEqual(self.packet.set_header.call_args_list, [unittest.mock.call(13, 1)] * 3)
        estimator_item = b"\x02\0\0\x28stabilizer\0estimator\0"
        self.link.receive_packet.side_effect = [
            SimpleNamespace(port=2, channel=0, data=b"\x03\x01\0"),
            SimpleNamespace(port=2, channel=0, data=estimator_item),
            SimpleNamespace(port=2, channel=1, data=b"\0\0\0\x02"),
        ]
        self.assertEqual(self.diagnostic.read_estimator(), 2)
        self.assertEqual(self.packet.set_header.call_args_list[-3:], [
            unittest.mock.call(2, 0), unittest.mock.call(2, 0), unittest.mock.call(2, 1),
        ])

    def test_supervisor_state_and_selftest_use_read_only_channels(self):
        self.link.receive_packet.side_effect = [
            SimpleNamespace(port=9, channel=0, data=b"\x8c\0\x04"),
            SimpleNamespace(port=2, channel=0, data=b"\x03\x01\0"),
            SimpleNamespace(port=2, channel=0, data=b"\x02\0\0\x40system\0selftestPassed\0"),
            SimpleNamespace(port=2, channel=1, data=b"\0\0\0\x01"),
        ]
        self.assertEqual(self.diagnostic.read_supervisor(), 0x0400)
        self.assertEqual(self.diagnostic.read_byte_parameter("system.selftestPassed", 0), 1)
        self.assertEqual(self.packet.set_header.call_args_list, [
            unittest.mock.call(9, 0), unittest.mock.call(2, 0), unittest.mock.call(2, 0),
            unittest.mock.call(2, 1),
        ])

    def test_owned_log_block_is_deleted_after_read_failure(self):
        report = {}
        with patch("tools.diagnostics.physical.secrets.randbelow", return_value=42), \
                patch.object(self.diagnostic, "request", side_effect=[b"\x06*\0", b"\x02*\0"]) as request, \
                patch.object(self.diagnostic, "collect", side_effect=OSError("lost link")):
            with self.assertRaises(OSError):
                self.diagnostic.telemetry(report, {"pm.vbat": (123, 7)}, ("pm.vbat",))
        self.assertTrue(report["log_block_deleted"])
        self.assertEqual(request.call_args_list, [
            unittest.mock.call(5, 1, b"\x06*" + struct.pack("<BH", 7, 123), b"\x06*"),
            unittest.mock.call(5, 1, b"\x02*", b"\x02*"),
        ])

    def test_refused_log_id_is_not_deleted(self):
        report = {}
        with patch.object(self.diagnostic, "request", return_value=b"\x06*\x11") as request:
            self.diagnostic.telemetry(report, {"pm.vbat": (123, 7)}, ("pm.vbat",))
        self.assertEqual(report["status"], "failed")
        self.assertEqual(request.call_count, 1)
