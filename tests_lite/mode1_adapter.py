"""Pure wire oracle for software tests. It has no transport or radio API."""

import math
import struct

from tests_lite.simulation import valid_number


def encode_world_velocity(vx, vy, vz, yaw_rate, *, speed_limit, yaw_limit, legacy=False):
    """Encode the original CRTP payload from world-frame SI quantities."""
    if not all(valid_number(value, -speed_limit, speed_limit) for value in (vx, vy, vz)):
        raise ValueError("Velocidad lineal inválida")
    if not valid_number(yaw_rate, -yaw_limit, yaw_limit):
        raise ValueError("Tasa de yaw inválida")
    degrees_per_second = math.degrees(yaw_rate)
    if legacy:
        return struct.pack("<Bffff", 1, vx, vy, vz, -degrees_per_second)
    return struct.pack("<Bffff", 8, vx, vy, vz, degrees_per_second)
