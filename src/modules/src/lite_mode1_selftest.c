#include "lite_mode1.h"

bool liteMode1SelfTest(void)
{
  LiteMode1 state;
  LiteWorldVelocity output;
  // Private bench frame, session 1, capture 0, with vx = 1 m/s.
  static const uint8_t frame[LITE_MODE1_FRAME_SIZE] = {
    [0] = 1, [1] = 1, [19] = 0x80, [20] = 0x3f,
  };
  LiteMode1Input input = {
    .connected = true, .supervisor_ok = true, .ekf_valid = true,
  };
  if (!liteMode1Init(&state, (LiteMode1Policy){100, 50, 2, 4}) ||
      !liteMode1Begin(&state, 1) || !liteMode1Align(&state, input, 0) ||
      !liteMode1Receive(&state, input, frame, sizeof(frame)) ||
      liteMode1Read(&state, input, &output) || !liteMode1Arm(&state, input) ||
      !liteMode1Read(&state, input, &output) || output.vx != 1) {
    return false;
  }

  input.stop = true;
  if (liteMode1Read(&state, input, &output) || output.vx != 0) {
    return false;
  }
  input.stop = false;
  return !liteMode1Begin(&state, 2) && !liteMode1Arm(&state, input);
}
