#include "lite_mode1.h"
#include "mode1_frame_fixture.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

static const LiteMode1Policy policy = {100, 50, 2.0f, 4.0f};

static LiteMode1 state;
static LiteMode1Input input;
static LiteWorldVelocity output;
static int failures;

#define CHECK(name, expression) do { \
  bool passed = (expression); \
  printf("%s%s\n", passed ? "PASS " : "FAIL ", name); \
  failures += !passed; \
} while (0)

static bool reset(void)
{
  input = (LiteMode1Input){
    .now_ms = 100, .ekf_sample_ms = 100, .ekf_generation = 1,
    .connected = true, .supervisor_ok = true, .ekf_valid = true,
  };
  return liteMode1Init(&state, policy) && liteMode1Begin(&state, 7);
}

static bool receive(const uint8_t *frame)
{
  return liteMode1Receive(&state, input, frame, sizeof(mode1FrameFixture));
}

static bool armed(void)
{
  return reset() && liteMode1Align(&state, input, 0) && receive(mode1FrameFixture) &&
         liteMode1Arm(&state, input);
}

static bool inhibited(void)
{
  output = (LiteWorldVelocity){1, 1, 1, 1};
  return !liteMode1Read(&state, input, &output) &&
         !output.vx && !output.vy && !output.vz && !output.yaw_rate;
}

static void nextFrame(uint8_t *frame)
{
  memcpy(frame, mode1FrameFixture, sizeof(mode1FrameFixture));
  frame[5]++;
  frame[9]++;
  input.now_ms++;
}

int main(void)
{
  uint8_t frame[sizeof(mode1FrameFixture)];
  CHECK("arm_startup_selftest", liteMode1SelfTest());
  CHECK("diagnostic_reports_missing_prediction_without_claiming_bounds",
        liteMode1DiagnosticWord(30, 0, false, true, true) == (UINT32_MAX & ~3u));
  CHECK("diagnostic_uses_wrap_safe_age_and_keeps_supervisor_bit_independent",
        liteMode1DiagnosticWord(1, UINT32_MAX, true, true, false) == (2u << 3 | 3u) &&
        liteMode1DiagnosticWord(1, UINT32_MAX, true, false, true) == (2u << 3 | 5u));
  CHECK("invalid_policy_fail_closed",
        !liteMode1Init(&state, (LiteMode1Policy){100, 50, INFINITY, 4}) &&
        !liteMode1Begin(&state, 7));
  CHECK("explicit_alignment_required",
        reset() && !receive(mode1FrameFixture) && !liteMode1Arm(&state, input) &&
        !liteMode1Align(&state, input, NAN));
  CHECK("valid_si_frame_needs_explicit_arm",
        liteMode1Align(&state, input, 0.1f) && receive(mode1FrameFixture) && inhibited() &&
        liteMode1Arm(&state, input) && liteMode1Read(&state, input, &output) &&
        output.vx == 0.5f && output.vy == -0.25f && output.vz == 1.0f &&
        fabsf(output.yaw_rate - 1.57079633f) < 1e-6f);
  CHECK("active_session_cannot_change",
        !liteMode1Begin(&state, 8) && !liteMode1Align(&state, input, -0.1f));
  nextFrame(frame);
  CHECK("truncation_null_and_trailing_bytes_rejected",
        !liteMode1Receive(&state, input, frame, sizeof(frame) - 1) &&
        !liteMode1Receive(&state, input, NULL, sizeof(frame)) &&
        !liteMode1Receive(&state, input, frame, sizeof(frame) + 1));
  frame[0] = 2;
  CHECK("unsupported_version_rejected", !receive(frame));
  frame[0] = 1;
  frame[1] = 6;
  CHECK("wrong_session_rejected", !receive(frame));
  frame[1] = 7;
  CHECK("duplicate_and_regressed_sequence_rejected", !receive(mode1FrameFixture) && receive(frame) && !receive(mode1FrameFixture));
  frame[5]++;
  CHECK("duplicate_capture_with_new_sequence_rejected", !receive(frame));
  frame[9]--;
  CHECK("regressed_capture_with_new_sequence_rejected", !receive(frame));
  frame[9] += 2;
  CHECK("future_capture_rejected", !receive(frame));

  CHECK("armed_setup_for_watchdog", armed());
  input.now_ms = 199;
  input.ekf_sample_ms = 199;
  CHECK("command_just_inside_deadline", liteMode1Read(&state, input, &output));
  frame[9] = 100;
  CHECK("deadline_exclusive_and_pending_discarded",
        (++input.now_ms, inhibited()) && !receive(frame) && !liteMode1Arm(&state, input));
  frame[9] = 200;
  CHECK("fresh_command_alone_does_not_rearm", receive(frame) && inhibited() && liteMode1Arm(&state, input));

  nextFrame(frame);
  frame[19] = 0xc0;
  frame[20] = 0x7f;
  CHECK("nan_rejected", armed() && (++input.now_ms, !receive(frame)));
  frame[19] = 0x80;
  CHECK("infinity_rejected", !receive(frame));
  frame[19] = 0x40;
  frame[20] = 0x40;
  CHECK("out_of_range_rejected", !receive(frame));
  input.now_ms = input.ekf_sample_ms = 200;
  CHECK("invalid_packets_do_not_extend_authority", inhibited());

  CHECK("stale_estimate_disarms",
        armed() && (input.now_ms = 150, inhibited()));
  CHECK("recovered_estimate_requires_new_alignment",
        (input.ekf_sample_ms = 150, !receive(mode1FrameFixture)) && !liteMode1Arm(&state, input) &&
        liteMode1Align(&state, input, 0) && !liteMode1Arm(&state, input));
  CHECK("ekf_reset_revokes_alignment", armed() && (++input.ekf_generation, inhibited()) && !receive(mode1FrameFixture));
  CHECK("invalid_ekf_revokes_output", armed() && (input.ekf_valid = false, inhibited()));
  CHECK("future_ekf_rejected", armed() && (++input.ekf_sample_ms, inhibited()));
  CHECK("clock_regression_revokes_alignment", armed() && (--input.now_ms, inhibited()));
  CHECK("supervisor_denial_preempts_reference", armed() && (input.supervisor_ok = false, inhibited()));
  CHECK("link_loss_inhibits", armed() && (input.connected = false, inhibited()));
  CHECK("link_recovery_requires_new_session",
        (input.connected = true, !liteMode1Align(&state, input, 0)) && !receive(mode1FrameFixture));
  CHECK("new_session_rejects_old_frames",
        liteMode1Begin(&state, 8) && !liteMode1Begin(&state, 7) &&
        (input.connected = true, liteMode1Align(&state, input, 0)) && !receive(mode1FrameFixture));
  CHECK("disarm_discards_pending_reference", armed() && (liteMode1Disarm(&state), inhibited()) &&
        !liteMode1Arm(&state, input) && !receive(mode1FrameFixture));
  CHECK("stop_preempts_new_reference",
        armed() && (nextFrame(frame), input.stop = true, !receive(frame)) && inhibited());
  CHECK("stop_stays_latched",
        (input.stop = false, !liteMode1Begin(&state, 8)) && !liteMode1Arm(&state, input) && inhibited());
  return failures != 0;
}
