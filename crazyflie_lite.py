"""Provider-independent position input for Crazyflie Lite.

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
