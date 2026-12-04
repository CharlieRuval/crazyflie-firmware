#include "lite_mode1.h"

#include <float.h>
#include <math.h>
#include <string.h>

_Static_assert(sizeof(float) == sizeof(uint32_t) && FLT_RADIX == 2 &&
               FLT_MANT_DIG == 24 && FLT_MAX_EXP == 128, "binary32 required");

static uint32_t read32(const uint8_t *bytes)
{
  return (uint32_t)bytes[0] | (uint32_t)bytes[1] << 8 |
         (uint32_t)bytes[2] << 16 | (uint32_t)bytes[3] << 24;
}

static uint64_t read64(const uint8_t *bytes)
{
  return read32(bytes) | (uint64_t)read32(bytes + 4) << 32;
}

static float readFloat(const uint8_t *bytes)
{
  const uint32_t bits = read32(bytes);
  float value;
  memcpy(&value, &bits, sizeof(value));
  return value;
}

static bool fresh(uint64_t now, uint64_t timestamp, uint64_t limit)
{
  return timestamp <= now && now - timestamp < limit;
}

static bool within(float value, float limit)
{
  return isfinite(value) && fabsf(value) <= limit;
}

void liteMode1Disarm(LiteMode1 *state)
{
  state->armed = false;
  state->ready = false;
}

static bool supervise(LiteMode1 *state, LiteMode1Input input)
{
  state->stopped |= input.stop;
  state->session_lost |= !input.connected;
  const bool clock_regressed = input.now_ms < state->now_ms;
  if (!clock_regressed) {
    state->now_ms = input.now_ms;
  }
  if (state->stopped || state->session_lost || !input.supervisor_ok ||
      clock_regressed || !input.ekf_valid ||
      !fresh(input.now_ms, input.ekf_sample_ms, state->policy.ekf_age_ms) ||
      (state->aligned && state->aligned_generation != input.ekf_generation)) {
    liteMode1Disarm(state);
    state->aligned = false;
    return false;
  }

  if (state->ready && !fresh(input.now_ms, state->captured_ms, state->policy.command_age_ms)) {
    liteMode1Disarm(state);
  }
  return true;
}

bool liteMode1Init(LiteMode1 *state, LiteMode1Policy policy)
{
  *state = (LiteMode1){0};
  if (!policy.command_age_ms || !policy.ekf_age_ms ||
      !isfinite(policy.speed_limit) || policy.speed_limit <= 0 ||
      !isfinite(policy.yaw_rate_limit) || policy.yaw_rate_limit <= 0) {
    return false;
  }
  state->policy = policy;
  return true;
}

bool liteMode1Begin(LiteMode1 *state, uint32_t session)
{
  if (state->stopped || state->armed || !state->policy.command_age_ms || session <= state->session) {
    return false;
  }
  *state = (LiteMode1){.policy = state->policy, .session = session, .now_ms = state->now_ms};
  return true;
}

bool liteMode1Align(LiteMode1 *state, LiteMode1Input input, float heading_rad)
{
  if (!supervise(state, input) || !state->session || state->armed ||
      !within(heading_rad, 3.14159265358979323846f)) {
    return false;
  }
  liteMode1Disarm(state);
  state->aligned = true;
  state->aligned_generation = input.ekf_generation;
  return true;
}

bool liteMode1Receive(LiteMode1 *state, LiteMode1Input input, const uint8_t *frame, size_t size)
{
  if (!supervise(state, input) || !state->aligned || !frame ||
      size != LITE_MODE1_FRAME_SIZE || frame[0] != 1 || read32(frame + 1) != state->session) {
    return false;
  }

  const uint32_t sequence = read32(frame + 5);
  const uint64_t capture = read64(frame + 9);
  if (!fresh(input.now_ms, capture, state->policy.command_age_ms) ||
      (state->seen && (sequence <= state->sequence || capture <= state->captured_ms))) {
    return false;
  }
  const LiteWorldVelocity value = {
    readFloat(frame + 17), readFloat(frame + 21), readFloat(frame + 25), readFloat(frame + 29),
  };
  if (!within(value.vx, state->policy.speed_limit) || !within(value.vy, state->policy.speed_limit) ||
      !within(value.vz, state->policy.speed_limit) || !within(value.yaw_rate, state->policy.yaw_rate_limit)) {
    return false;
  }
  state->pending = value;
  state->seen = true;
  state->sequence = sequence;
  state->captured_ms = capture;
  state->ready = true;
  return true;
}

bool liteMode1Arm(LiteMode1 *state, LiteMode1Input input)
{
  if (!supervise(state, input) || !state->aligned || !state->ready || state->armed) {
    return false;
  }
  state->armed = true;
  return true;
}

bool liteMode1Read(LiteMode1 *state, LiteMode1Input input, LiteWorldVelocity *output)
{
  const bool allowed = supervise(state, input) && state->armed;
  *output = allowed ? state->pending : (LiteWorldVelocity){0};
  return allowed;
}

uint32_t liteMode1DiagnosticWord(uint32_t now_ms, uint32_t prediction_ms,
                                 bool predicted, bool in_bounds, bool supervisor_ok)
{
  const uint32_t noAge = UINT32_MAX >> 3;
  const uint32_t age = now_ms - prediction_ms;
  const uint32_t encodedAge = predicted && age < noAge ? age : noAge;
  return (encodedAge << 3) | (predicted ? 1u : 0u) |
         (predicted && in_bounds ? 2u : 0u) | (supervisor_ok ? 4u : 0u);
}
