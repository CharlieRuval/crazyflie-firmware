"""Provider-independent position input and a simulated mode 1 sender for Lite.

A caller supplies the transport. Importing this module neither creates a
connection nor loads a radio driver.
"""

from dataclasses import dataclass
import struct
import time
from typing import Protocol

LOCALIZATION_PORT = 6
POSITION_CHANNEL = 0
AGED_POSITION_CHANNEL = 3
POSITION_VERSION = 1
MAX_POSITION_AGE_MS = 250
COORDINATE_LIMIT_M = 1000.0


class PositionTransport(Protocol):
    def send_packet(self, port: int, channel: int, payload: bytes) -> None: ...


@dataclass(frozen=True)
class ExternalPosition:
    """World-frame metres and capture time from the host monotonic clock."""

    x: float
    y: float
    z: float
    captured_ns: int


class CrazyflieLite:
    def __init__(self, transport: PositionTransport, *, clock_ns=time.monotonic_ns):
        self._transport = transport
        self._clock_ns = clock_ns
        self._last_capture_ns = None

    def publish_position(self, sample: ExternalPosition, *, legacy: bool = False) -> None:
        """Send a fresh XYZ sample. Legacy framing carries no capture age."""
        coords = (sample.x, sample.y, sample.z)
        if not all(
            type(value) in (float, int) and -COORDINATE_LIMIT_M <= value <= COORDINATE_LIMIT_M
            for value in coords
        ):
            raise ValueError("La posición requiere tres coordenadas finitas dentro del límite numérico")
        captured_ns = sample.captured_ns
        if type(captured_ns) is not int or captured_ns < 0:
            raise ValueError("La captura requiere un timestamp monotónico entero")
        if self._last_capture_ns is not None and captured_ns <= self._last_capture_ns:
            raise ValueError("La posición está repetida o fuera de orden")
        age_ns = self._clock_ns() - captured_ns
        if age_ns < 0:
            raise ValueError("La captura está en el futuro")
        age_ms = (age_ns + 999_999) // 1_000_000
        if age_ms >= MAX_POSITION_AGE_MS:
            raise ValueError("La posición está obsoleta")

        if legacy:
            channel = POSITION_CHANNEL
            payload = struct.pack("<fff", *coords)
        else:
            channel = AGED_POSITION_CHANNEL
            payload = struct.pack("<BHfff", POSITION_VERSION, age_ms, *coords)
        self._transport.send_packet(LOCALIZATION_PORT, channel, payload)
        self._last_capture_ns = captured_ns


# Private framing for the software bench. These bytes have no CRTP port.
_MODE1_FRAME = struct.Struct("<BIIQffff")
_FLOAT32_MAX = float.fromhex("0x1.fffffep127")


@dataclass(frozen=True)
class WorldVelocity:
    """World-frame metres per second and right-handed yaw radians per second."""

    vx: float
    vy: float
    vz: float
    yaw_rate: float


class SimulatedMode1:
    """Encode mode 1 into an in-memory mailbox with one shared clock.

    Session allocation, alignment, arm and safety inputs belong to the receiver
    bench. This sender has no injected transport and cannot open a radio link.
    """

    def __init__(self, *, session, clock_ms, max_age_ms, speed_limit, yaw_rate_limit):
        if type(session) is not int or not 0 < session <= 0xFFFFFFFF:
            raise ValueError("Identificador de sesión inválido")
        if type(max_age_ms) is not int or max_age_ms <= 0:
            raise ValueError("Presupuesto de edad inválido")
        limits = (speed_limit, yaw_rate_limit)
        if not all(type(value) in (int, float) and 0 < value <= _FLOAT32_MAX for value in limits):
            raise ValueError("Límites de velocidad inválidos")
        self._session = session
        self._clock_ms = clock_ms
        self._max_age_ms = max_age_ms
        self._limits = limits
        self._sequence = 0
        self._last_capture = -1
        self._packets = []

    def publish_velocity(self, velocity: WorldVelocity, *, captured_ms: int) -> None:
        now = self._clock_ms()
        if (type(captured_ms) is not int or not self._last_capture < captured_ms <= 0xFFFFFFFFFFFFFFFF
                or not 0 <= now - captured_ms < self._max_age_ms):
            raise ValueError("Captura inválida, repetida, futura u obsoleta")
        values = (velocity.vx, velocity.vy, velocity.vz, velocity.yaw_rate)
        speed, yaw_rate = self._limits
        for value, limit in zip(values, (speed, speed, speed, yaw_rate)):
            if type(value) not in (int, float) or not -limit <= value <= limit:
                raise ValueError("Referencia de velocidad inválida")
        if self._sequence > 0xFFFFFFFF:
            raise ValueError("La secuencia se agotó. Es necesaria una sesión nueva")
        self._packets.append(_MODE1_FRAME.pack(1, self._session, self._sequence, captured_ms, *values))
        self._sequence += 1
        self._last_capture = captured_ms

    def drain(self) -> tuple[bytes, ...]:
        """Remove and return queued messages for delivery by the test harness."""
        packets = tuple(self._packets)
        self._packets.clear()
        return packets
