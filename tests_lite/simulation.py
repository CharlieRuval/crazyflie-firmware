"""Modelo de contrato para las pruebas. No importa drivers ni ejecuta firmware."""

from collections import deque
from dataclasses import dataclass
import json
import math

STOPPED = (0.0, 0.0, 0.0, 0.0)
MODES = {
    "velocity": ("vx", "vy", "vz", "yaw_rate"),
    "rates": ("roll_rate", "pitch_rate", "yaw_rate", "collective"),
    "motors": ("m1", "m2", "m3", "m4"),
}


@dataclass(frozen=True)
class TestPolicy:
    """Límites de la simulación, independientes de los valores futuros del firmware."""

    command_timeout_ms: int = 100
    position_timeout_ms: int = 250
    speed_limit: float = 2.0
    angular_limit: float = 4.0
    position_limit: float = 10.0


@dataclass
class FakeClock:
    now_ms: int = 0

    def advance(self, milliseconds):
        if type(milliseconds) is not int or milliseconds < 0:
            raise ValueError("El reloj simulado solo avanza en milisegundos enteros")
        self.now_ms += milliseconds


class FakeTransport:
    def __init__(self):
        self.connected = False
        self.session = 0
        self.queue = deque()

    def connect(self):
        self.session += 1
        self.connected = True

    def disconnect(self):
        self.connected = False
        self.queue.clear()

    def send(self, packet):
        if self.connected:
            self.queue.append(packet)

    def receive_batch(self):
        batch = tuple(self.queue)
        self.queue.clear()
        return batch


class FakeMotorOutput:
    def __init__(self):
        self.values = STOPPED
        self.history = []

    def write(self, values):
        self.values = tuple(values)
        self.history.append(self.values)


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Campos duplicados")
    return fields


def decode(packet, session):
    """El JSON de prueba representa contratos lógicos, sin definir paquetes CRTP."""
    if type(packet) is not bytes or len(packet) > 512:
        return None
    try:
        message = json.loads(packet, object_pairs_hook=unique_fields)
    except (ValueError, RecursionError):
        return None

    if not isinstance(message, dict):
        return None
    if type(message.get("version")) is not int or message["version"] != 1:
        return None
    if type(message.get("session")) is not int or message["session"] != session:
        return None
    return message


def valid_number(value, minimum, maximum):
    # Comparar antes de math.isfinite también rechaza enteros demasiado grandes.
    return type(value) in (int, float) and minimum <= value <= maximum and math.isfinite(value)


class ContractSimulation:
    def __init__(self, clock, transport, motors, policy=None, velocity_ready=None):
        self.clock = clock
        self.velocity_ready = velocity_ready
        self.transport = transport
        self.motors = motors
        self.policy = policy if policy is not None else TestPolicy()
        self.session = None
        self.emergency = False
        self.reset_session()

    def reset_session(self):
        self.mode = None
        self.position_time = None
        self.last_position_sequence = -1
        self.last_command_sequence = -1
        self.last_velocity_capture = None
        self.inhibit()

    def inhibit(self):
        self.armed = False
        self.command_time = None
        self.requested = STOPPED

    def position_is_fresh(self):
        return self.position_time is not None and (
            self.clock.now_ms - self.position_time < self.policy.position_timeout_ms
        )

    def velocity_is_authorized(self):
        return self.position_is_fresh() and (self.velocity_ready is None or self.velocity_ready())

    def supervise(self):
        if self.mode == "velocity" and self.velocity_ready is not None and not self.velocity_ready():
            self.inhibit()
            return
        if self.armed and (
            self.clock.now_ms - self.command_time >= self.policy.command_timeout_ms
            or (self.mode == "velocity" and not self.velocity_is_authorized())
        ):
            self.inhibit()

    def tick(self):
        if self.session != self.transport.session:
            self.session = self.transport.session
            self.reset_session()
        if not self.transport.connected:
            self.reset_session()
            self.motors.write(STOPPED)
            return

        self.supervise()
        messages = [
            message for packet in self.transport.receive_batch()
            if (message := decode(packet, self.session)) is not None
        ]
        interlocks = {
            message["kind"] for message in messages
            if message.keys() == {"version", "session", "kind"}
            and message["kind"] in ("stop", "disarm")
        }
        if interlocks:
            self.emergency |= "stop" in interlocks
            self.inhibit()

        for message in messages:
            kind = message.get("kind")
            if kind == "position":
                self.accept_position(message)
            elif not interlocks and not self.emergency:
                self.accept_command(kind, message)
        self.supervise()
        self.motors.write(self.requested if self.armed else STOPPED)

    def accept_command(self, kind, message):
        envelope = {"version", "session", "kind", "sequence"}
        sequence = message.get("sequence")
        if type(sequence) is not int or sequence <= self.last_command_sequence:
            return

        if kind == "select" and message.keys() == envelope | {"mode"}:
            mode = message["mode"]
            if self.armed or not isinstance(mode, str) or mode not in MODES:
                return
            self.mode = mode
            self.inhibit()
        elif kind == "arm" and message.keys() == envelope:
            if self.mode is None or self.armed or self.command_time is None:
                return
            if self.clock.now_ms - self.command_time >= self.policy.command_timeout_ms:
                return
            if self.mode == "velocity" and not self.velocity_is_authorized():
                return
            self.armed = True
        elif kind == "setpoint":
            fields = envelope | {"mode", "values"}
            if self.mode == "velocity":
                fields.add("captured_ms")
            if self.mode is None or message.keys() != fields or message["mode"] != self.mode:
                return
            values = message["values"]
            if not self.valid_values(values):
                return
            if self.mode == "velocity":
                captured = message["captured_ms"]
                if not self.velocity_capture_is_fresh(captured):
                    return
                self.last_velocity_capture = captured
                self.command_time = captured
            else:
                self.command_time = self.clock.now_ms
            # Solo el modo directo tiene una salida en este modelo. Antes de
            # armar, una consigna válida nunca almacena una salida de actuación.
            if self.mode == "motors" and self.armed:
                self.requested = tuple(values[field] for field in MODES[self.mode])
        else:
            return
        self.last_command_sequence = sequence

    def velocity_capture_is_fresh(self, captured):
        return (
            type(captured) is int and captured >= 0
            and (self.velocity_ready is None or self.velocity_ready())
            and 0 <= self.clock.now_ms - captured < self.policy.command_timeout_ms
            and (self.last_velocity_capture is None or captured > self.last_velocity_capture)
        )

    def valid_values(self, values):
        if not isinstance(values, dict) or values.keys() != set(MODES[self.mode]):
            return False
        for field, value in values.items():
            if self.mode == "motors" or field == "collective":
                low, high = 0, 1
            else:
                high = self.policy.speed_limit if field in ("vx", "vy", "vz") else self.policy.angular_limit
                low = -high
            if not valid_number(value, low, high):
                return False
        return True

    def accept_position(self, message):
        if message.keys() != {"version", "session", "kind", "sequence", "captured_ms", "x", "y", "z"}:
            return
        sequence = message["sequence"]
        captured = message["captured_ms"]
        limit = self.policy.position_limit
        if type(sequence) is not int or sequence <= self.last_position_sequence:
            return
        if type(captured) is not int or not 0 <= self.clock.now_ms - captured < self.policy.position_timeout_ms:
            return
        if self.position_time is not None and captured <= self.position_time:
            return
        if not all(valid_number(message[axis], -limit, limit) for axis in ("x", "y", "z")):
            return
        self.last_position_sequence = sequence
        self.position_time = captured
