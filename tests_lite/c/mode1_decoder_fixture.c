/* Compile the original world-velocity decoder without radio or motor I/O. */
#include "crtp_commander_generic.c"

void decodeWorldVelocity(setpoint_t* setpoint, float vx, float vy, float vz, float yawDegrees,
                         bool legacy)
{
  const struct velocityPacket_s packet = {vx, vy, vz, yawDegrees};
  *setpoint = (setpoint_t){0};
  if (legacy) {
    legacyVelocityDecoder(setpoint, legacyVelocityWorldType, &packet, sizeof(packet));
  } else {
    velocityDecoder(setpoint, velocityWorldType, &packet, sizeof(packet));
  }
}

void decodeWorldVelocityWire(setpoint_t* setpoint, const uint8_t bytes[17])
{
  CRTPPacket packet = {.size = 17};
  memcpy(packet.data, bytes, 17);
  crtpCommanderGenericDecodeSetpoint(setpoint, &packet);
}
