from dataclasses import replace
import json
import math
import struct
import unittest

from tests_lite.mode1_adapter import encode_world_velocity
from tests_lite.mode1_readiness import EstimatorEvidence, ReadinessLimits
from tests_lite.simulation import (
    ContractSimulation, FakeClock, FakeMotorOutput, FakeTransport, STOPPED,
)

MOTORS = {"m1": 0.1, "m2": 1.0, "m3": 0.0, "m4": 0.4}
VELOCITY = {"vx": 2.0, "vy": -2.0, "vz": 0, "yaw_rate": 4.0}
RATES = {"roll_rate": -4.0, "pitch_rate": 4.0, "yaw_rate": 0, "collective": 1.0}


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.link = FakeTransport()
        self.motors = FakeMotorOutput()
        self.model = ContractSimulation(self.clock, self.link, self.motors)
        self.link.connect()
        self.sequence = 0

    def send(self, kind, **fields):
        self.sequence += 1
        message = {"version": 1, "session": self.link.session, "kind": kind}
        if kind not in ("stop", "disarm"):
            message["sequence"] = self.sequence
        self.link.send(json.dumps({**message, **fields}).encode())

    def position(self, **fields):
        self.send("position", **({"captured_ms": self.clock.now_ms, "x": 1, "y": 2, "z": 0} | fields))

    def setpoint(self, mode="motors", values=None, **fields):
        if mode == "velocity":
            fields = {"captured_ms": self.clock.now_ms} | fields
        self.send("setpoint", mode=mode, values=MOTORS if values is None else values, **fields)

    def arm_motors(self):
        self.send("select", mode="motors")
        self.setpoint()
        self.send("arm")
        self.model.tick()
        self.assertTrue(self.model.armed)
        self.assertEqual(self.motors.values, STOPPED)
        self.setpoint()
        self.model.tick()
        self.assertEqual(self.motors.values, tuple(MOTORS.values()))

    def test_selects_exactly_three_modes(self):
        for mode, values in (("velocity", VELOCITY), ("rates", RATES), ("motors", MOTORS)):
            with self.subTest(mode=mode):
                self.send("select", mode=mode)
                self.setpoint(mode, values)
                self.model.tick()
                self.assertEqual(self.model.mode, mode)
                self.assertEqual(self.model.command_time, self.clock.now_ms)
        for invalid in ("hover", 4, [], None):
            self.send("select", mode=invalid)
            self.model.tick()
            self.assertEqual(self.model.mode, "motors")

    def test_rejects_mode_changes_while_armed(self):
        self.arm_motors()
        self.send("select", mode="rates")
        self.setpoint("rates", RATES)
        self.model.tick()
        self.assertTrue(self.model.armed)
        self.assertEqual(self.model.mode, "motors")
        self.assertEqual(self.motors.values, tuple(MOTORS.values()))

    def test_disarmed_mode_selection_invalidates_previous_setpoint(self):
        self.send("select", mode="motors")
        self.setpoint()
        self.send("select", mode="rates")
        self.send("arm")
        self.model.tick()
        self.assertEqual(self.model.mode, "rates")
        self.assertFalse(self.model.armed)
        self.assertEqual(self.motors.values, STOPPED)

    def test_ranges_and_collective_boundaries(self):
        for mode, values, field, invalid in (
            ("velocity", VELOCITY, "vx", 2.01),
            ("rates", RATES, "roll_rate", -4.01),
            ("rates", RATES, "collective", -0.01),
            ("rates", RATES, "collective", 1.01),
            ("motors", MOTORS, "m1", -0.01),
            ("motors", MOTORS, "m2", 1.01),
        ):
            with self.subTest(mode=mode, field=field, value=invalid):
                self.send("select", mode=mode)
                self.setpoint(mode, values | {field: invalid})
                self.model.tick()
                self.assertIsNone(self.model.command_time)
                self.setpoint(mode, values)
                self.model.tick()
                self.assertEqual(self.model.command_time, self.clock.now_ms)
        self.send("select", mode="rates")
        self.setpoint("rates", RATES | {"collective": 0})
        self.model.tick()
        self.assertEqual(self.model.command_time, self.clock.now_ms)

    def test_nonfinite_and_non_numeric_values_are_rejected(self):
        self.arm_motors()
        self.clock.advance(1)
        for invalid in (float("nan"), float("inf"), float("-inf"), "0.5", True, None, 10**400):
            with self.subTest(value=invalid):
                self.setpoint(values=MOTORS | {"m3": invalid})
                self.position(x=invalid)
                self.model.tick()
                self.assertEqual(self.model.command_time, 0)
                self.assertIsNone(self.model.position_time)
                self.assertEqual(self.motors.values, tuple(MOTORS.values()))

    def test_invalid_messages_do_not_refresh_command(self):
        self.arm_motors()
        self.clock.advance(1)
        for packet in (b"{", b"[]", b"{}", b"\xff", b" " * 513, b'{"version":1,"session":1,"kind":[]}', b'{"version":1,"version":1,"session":1,"kind":"stop"}'):
            self.link.send(packet)
        self.setpoint(values={"m1": 0.4})
        self.setpoint(values=MOTORS | {"other": 1})
        self.setpoint(version=2)
        self.setpoint(sequence=1)
        self.setpoint(session=0)
        self.model.tick()
        self.assertEqual(self.model.command_time, 0)
        self.assertTrue(self.model.armed)
        self.assertFalse(self.model.emergency)
        self.assertEqual(self.motors.values, tuple(MOTORS.values()))

    def test_command_timeout_is_independent_of_position_traffic(self):
        self.arm_motors()
        self.clock.advance(99)
        self.position()
        self.model.tick()
        self.assertTrue(self.model.armed)
        self.clock.advance(1)
        self.position()
        self.setpoint(values=MOTORS | {"m2": 2})
        self.model.tick()
        self.assertEqual(self.model.position_time, 100)
        self.assertFalse(self.model.armed)
        self.assertEqual(self.motors.values, STOPPED)
        self.setpoint()
        self.model.tick()
        self.assertEqual(self.motors.values, STOPPED)

    def test_link_loss_and_reconnect_invalidate_old_commands(self):
        self.arm_motors()
        old_session = self.link.session
        self.link.disconnect()
        self.model.tick()
        self.assertEqual(self.motors.values, STOPPED)
        self.link.connect()
        self.send("select", mode="motors", session=old_session)
        self.setpoint(session=old_session)
        self.send("arm", session=old_session)
        self.model.tick()
        self.assertIsNone(self.model.mode)
        self.assertFalse(self.model.armed)
        self.assertEqual(self.motors.values, STOPPED)

    def test_old_future_and_duplicate_position_do_not_extend_freshness(self):
        self.position()
        self.send("select", mode="velocity")
        self.setpoint("velocity", VELOCITY)
        self.send("arm")
        self.model.tick()
        self.assertTrue(self.model.armed)
        for _ in range(3):
            self.clock.advance(80)
            self.position(captured_ms=0)
            self.position(captured_ms=self.clock.now_ms + 1)
            self.setpoint("velocity", VELOCITY)
            self.model.tick()
            self.assertTrue(self.model.armed)
        self.clock.advance(10)
        self.position(captured_ms=0)
        self.model.tick()
        self.assertFalse(self.model.armed)
        self.assertEqual(self.model.position_time, 0)
        self.assertEqual(self.motors.values, STOPPED)

    def test_position_is_accepted_in_every_mode_and_while_unarmed(self):
        for mode in ("velocity", "rates", "motors"):
            self.clock.advance(1)
            self.send("select", mode=mode)
            self.position()
            self.model.tick()
            self.assertEqual(self.model.position_time, self.clock.now_ms)
            self.assertEqual(self.motors.values, STOPPED)

    def test_stop_overrides_both_queued_and_later_commands(self):
        self.arm_motors()
        self.setpoint()
        self.send("stop")
        self.setpoint()
        self.send("arm")
        self.model.tick()
        self.assertTrue(self.model.emergency)
        self.assertEqual(self.motors.values, STOPPED)
        self.link.connect()
        self.send("select", mode="motors")
        self.setpoint()
        self.send("arm")
        self.setpoint()
        self.model.tick()
        self.assertFalse(self.model.armed)
        self.assertEqual(self.motors.history[-2:], [STOPPED, STOPPED])

    def test_disarm_discards_queued_output_and_arming(self):
        self.arm_motors()
        self.setpoint()
        self.send("disarm")
        self.setpoint()
        self.send("arm")
        self.model.tick()
        self.assertFalse(self.model.armed)
        self.assertEqual(self.motors.values, STOPPED)
        self.assertFalse(self.model.emergency)

    def test_startup_and_unarmed_input_never_energize_simulated_motors(self):
        self.model.tick()
        self.send("arm")
        self.send("select", mode="motors")
        self.setpoint()
        self.model.tick()
        self.assertFalse(self.model.armed)
        self.assertTrue(all(values == STOPPED for values in self.motors.history))

    def test_final_stop_wins_even_with_nonzero_previous_requests(self):
        self.arm_motors()
        self.send("disarm")
        self.model.tick()
        self.assertEqual(self.motors.history[-2:], [tuple(MOTORS.values()), STOPPED])

    def select_velocity(self):
        self.send("select", mode="velocity")
        self.setpoint("velocity", VELOCITY)
        self.model.tick()

    def arm_velocity(self):
        self.select_velocity()
        self.position()
        self.send("arm")
        self.model.tick()
        self.assertTrue(self.model.armed)

    def test_mode1_waits_for_fresh_position_before_arming(self):
        self.select_velocity()
        self.send("arm")
        self.model.tick()
        self.assertFalse(self.model.armed)
        self.clock.advance(250)
        self.position(captured_ms=0)
        self.setpoint("velocity", VELOCITY)
        self.send("arm")
        self.model.tick()
        self.assertFalse(self.model.armed)
        self.assertIsNone(self.model.position_time)
        self.assertEqual(self.motors.values, STOPPED)

    def test_mode1_rejects_bad_axis_or_partial_command_without_renewal(self):
        self.arm_velocity()
        self.clock.advance(1)
        for axis in VELOCITY:
            for bad in (float("nan"), float("inf"), -float("inf"), 99, True):
                with self.subTest(axis=axis, bad=bad):
                    self.setpoint("velocity", VELOCITY | {axis: bad})
        self.setpoint("velocity", {"vx": 0.1, "vy": 0.2})
        self.model.tick()
        self.assertEqual(self.model.command_time, 0)
        self.assertEqual(self.motors.values, STOPPED)

    def test_mode1_reordered_positions_do_not_move_capture_watermark(self):
        self.clock.advance(10)
        self.arm_velocity()
        self.clock.advance(10)
        self.position(captured_ms=8)
        self.position(captured_ms=10)
        self.position(sequence=1)
        self.model.tick()
        self.assertEqual(self.model.position_time, 10)
        self.position()
        self.model.tick()
        self.assertEqual(self.model.position_time, 20)

    def test_mode1_position_does_not_keep_expired_command_authorized(self):
        self.arm_velocity()
        self.clock.advance(100)
        self.position()
        self.model.tick()
        self.assertTrue(self.model.position_is_fresh())
        self.assertFalse(self.model.armed)
        self.assertEqual(self.motors.values, STOPPED)

    def test_mode1_stop_overrides_valid_reference_and_fresh_position(self):
        self.arm_velocity()
        self.clock.advance(1)
        self.position()
        self.setpoint("velocity", VELOCITY)
        self.send("stop")
        self.setpoint("velocity", VELOCITY)
        self.send("arm")
        self.model.tick()
        self.assertTrue(self.model.position_is_fresh())
        self.assertTrue(self.model.emergency)
        self.assertFalse(self.model.armed)
        self.assertEqual(self.motors.values, STOPPED)

    def test_mode1_age_uses_capture_time_even_when_delivery_is_delayed(self):
        self.arm_velocity()
        self.clock.advance(90)
        self.setpoint("velocity", VELOCITY, captured_ms=20)
        self.model.tick()
        self.assertEqual(self.model.command_time, 20)
        self.clock.advance(30)
        self.setpoint("velocity", VELOCITY, captured_ms=20)
        self.model.tick()
        self.assertFalse(self.model.armed)
        self.assertIsNone(self.model.command_time)

    def test_mode1_rejects_replayed_sequence_future_time_and_cross_session(self):
        self.arm_velocity()
        sequence = self.model.last_command_sequence
        self.clock.advance(5)
        self.setpoint("velocity", VELOCITY, sequence=sequence)
        self.setpoint("velocity", VELOCITY, session=self.link.session - 1)
        self.setpoint("velocity", VELOCITY, captured_ms=6)
        self.send("setpoint", mode="velocity", values=VELOCITY)
        self.model.tick()
        self.assertEqual(self.model.command_time, 0)
        self.assertEqual(self.model.last_command_sequence, sequence)

    def test_mode1_recovery_needs_new_arm_and_new_command(self):
        ready = True
        self.model.velocity_ready = lambda: ready
        self.arm_velocity()
        self.clock.advance(1)
        ready = False
        self.position()
        self.setpoint("velocity", VELOCITY)
        self.send("arm")
        self.model.tick()
        self.assertFalse(self.model.armed)
        self.assertEqual(self.motors.values, STOPPED)
        self.assertIsNone(self.model.command_time)
        self.clock.advance(1)
        ready = True
        self.send("arm")
        self.model.tick()
        self.assertFalse(self.model.armed)
        self.setpoint("velocity", VELOCITY)
        self.send("arm")
        self.model.tick()
        self.assertTrue(self.model.armed)


class Mode1WireTests(unittest.TestCase):
    @staticmethod
    def encode(vx, vy, vz, yaw, *, legacy=False):
        return encode_world_velocity(vx, vy, vz, yaw, speed_limit=2, yaw_limit=4, legacy=legacy)

    def test_world_axes_unchanged_and_legacy_yaw_compensated(self):
        modern = self.encode(0.5, -0.25, 1, math.pi / 2)
        legacy = self.encode(0.5, -0.25, 1, math.pi / 2, legacy=True)
        self.assertEqual(modern.hex(), "080000003f000080be0000803f0000b442")
        self.assertEqual(legacy.hex(), "010000003f000080be0000803f0000b4c2")
        self.assertEqual(struct.unpack("<Bffff", self.encode(0, 0, 0, -math.pi / 2))[4], -90)

    def test_encoder_rejects_nonfinite_and_non_numeric_before_conversion(self):
        for invalid in (float("nan"), float("inf"), -float("inf"), True, "1", 10 ** 400):
            with self.subTest(value=invalid):
                with self.assertRaises(ValueError):
                    self.encode(0, invalid, 0, 0)
                with self.assertRaises(ValueError):
                    self.encode(0, 0, 0, invalid)

    def test_encoder_rejects_out_of_fixture_envelope(self):
        with self.assertRaises(ValueError):
            self.encode(0, 0, -2.01, 0)
        with self.assertRaises(ValueError):
            self.encode(0, 0, 0, 4.01)


class Mode1EstimatorReadinessTests(unittest.TestCase):
    def setUp(self):
        self.limits = ReadinessLimits(10, 250, 0.05, 3)
        self.evidence = EstimatorEvidence(
            ekf_active=True, alignment_confirmed=True, reset_pending=False,
            generation=1, position_generation=1, update_age_ms=2, position_age_ms=20,
            accepted_positions=3, state=(0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
            position_variance=(0.01, 0.01, 0.01),
        )

    def assertNotReady(self, **changes):
        self.assertFalse(replace(self.evidence, **changes).ready(self.limits))

    def test_estimator_and_heading_must_be_confirmed(self):
        self.assertTrue(self.evidence.ready(self.limits))
        self.assertNotReady(ekf_active=False)
        self.assertNotReady(alignment_confirmed=False)

    def test_reset_requires_new_evidence_and_convergence(self):
        self.assertNotReady(reset_pending=True)
        self.assertNotReady(generation=2)
        self.assertNotReady(generation=2, position_generation=2, accepted_positions=2)
        recovered = replace(self.evidence, generation=2, position_generation=2)
        self.assertTrue(recovered.ready(self.limits))

    def test_stale_position_and_stale_state_are_independent(self):
        self.assertNotReady(update_age_ms=10)
        self.assertNotReady(position_age_ms=250)
        self.assertNotReady(position_age_ms=-1)

    def test_nonfinite_or_inconsistent_state_blocks_readiness(self):
        self.assertNotReady(position_variance=(0.01, float("nan"), 0.01))
        self.assertNotReady(position_variance=(0.01, 0.06, 0.01))
        self.assertNotReady(state=(float("inf"),) + self.evidence.state[1:])
        self.assertNotReady(state=(0,) * 10)
