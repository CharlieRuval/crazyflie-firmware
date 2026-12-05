/* The controller output remains in memory. This test never links a motor driver. */
#include <stdio.h>
#include "autoconf.h"
#include "lite_mode1.h"
#include "mode1_frame_fixture.h"
#include "controller_pid.c"
#include "controller.h"
#include "crtp_supervisor.h"
#include "supervisor.h"
#include "supervisor_state_machine.h"

void decodeWorldVelocity(setpoint_t* setpoint, float vx, float vy, float vz, float yawDegrees,
                         bool legacy);
void decodeWorldVelocityWire(setpoint_t* setpoint, const uint8_t bytes[17]);
void resetSupervisorFixture(supervisorState_t state, bool armed);

static bool emergency;

bool crtpSupervisorIsEmergencyStopRequested(void) { return emergency; }
void crtpSupervisorSetEmergencyStop(void) { emergency = true; }
bool crtpSupervisorIsEmergencyStopWatchdogExpired(uint32_t timeoutTicks)
{
  (void)timeoutTicks;
  return false;
}

static unsigned failures;

static void check(const char* label, bool passed)
{
  printf("%s %s\n", passed ? "PASS" : "FAIL", label);
  failures += !passed;
}

static bool closeTo(float actual, float expected, float tolerance)
{
  return fabsf(actual - expected) < tolerance;
}

static control_t evaluate(const state_t* state, const setpoint_t* setpoint, float gyroYaw)
{
  const setpoint_t zero = {0};
  const sensorData_t sensors = {.gyro.z = gyroYaw};
  control_t output = {0};
  controllerPidInit();
  controllerPid(&output, &zero, &sensors, state, 0);
  controllerPid(&output, setpoint, &sensors, state, 0);
  return output;
}

static void testWireCompatibility(void)
{
  // Golden bytes asserted by the Python test-only encoder.
  const uint8_t modern[17] = {8, 0, 0, 0, 63, 0, 0, 128, 190, 0, 0, 128, 63, 0, 0, 180, 66};
  const uint8_t legacy[17] = {1, 0, 0, 0, 63, 0, 0, 128, 190, 0, 0, 128, 63, 0, 0, 180, 194};
  setpoint_t first;
  setpoint_t second;
  decodeWorldVelocityWire(&first, modern);
  decodeWorldVelocityWire(&second, legacy);
  check("wire_modern_and_adapted_legacy_reach_same_world_reference",
        first.velocity.x == 0.5f && first.velocity.y == -0.25f && first.velocity.z == 1.0f &&
        first.attitudeRate.yaw == 90 && second.attitudeRate.yaw == 90 &&
        first.velocity.x == second.velocity.x && first.velocity.y == second.velocity.y &&
        first.velocity.z == second.velocity.z && !first.velocity_body && !second.velocity_body);
}

static void testIsolatedContractWithPid(void)
{
  LiteMode1 contract;
  LiteMode1Input input = {
    .now_ms = 100, .ekf_sample_ms = 100, .ekf_generation = 1,
    .connected = true, .ekf_valid = true,
  };
  resetSupervisorFixture(supervisorStateFlying, true);
  input.supervisor_ok = supervisorAreMotorsAllowedToRun();

  LiteWorldVelocity reference;
  bool accepted = liteMode1Init(&contract, (LiteMode1Policy){100, 50, 2, 4}) &&
      liteMode1Begin(&contract, 7) && liteMode1Align(&contract, input, 0) &&
      liteMode1Receive(&contract, input, mode1FrameFixture, sizeof(mode1FrameFixture)) &&
      liteMode1Arm(&contract, input) && liteMode1Read(&contract, input, &reference);
  const state_t estimate = {0};
  setpoint_t setpoint = {0};
  if (accepted) {
    decodeWorldVelocity(&setpoint, reference.vx, reference.vy, reference.vz,
                        degrees(reference.yaw_rate), false);
  }
  const control_t output = evaluate(&estimate, &setpoint, 0);
#ifdef CONFIG_LITE_BENCH
  check("bench_supervisor_blocks_contract_even_in_flying_fixture", !accepted && output.thrust == 0);
#else
  check("contract_reference_reaches_original_pid_in_memory",
        accepted && output.thrust > 0 && attitudeDesired.pitch < 0 &&
        closeTo(attitudeDesired.yaw, 0.18f, 0.001f));
#endif

  emergency = true;
  input.supervisor_ok = supervisorAreMotorsAllowedToRun();
  const bool allowed = liteMode1Read(&contract, input, &reference);
  const setpoint_t neutral = {0};
  const control_t stopped = evaluate(&estimate, allowed ? &setpoint : &neutral, 0);
  check("original_supervisor_revokes_contract_before_pid",
        !allowed && stopped.thrust == 0 && stopped.roll == 0 && stopped.pitch == 0 && stopped.yaw == 0);
  emergency = false;
}

static void testSyntheticTrace(void)
{
  state_t state = {0};
  sensorData_t sensors = {0};
  control_t output = {0};
  const setpoint_t idle = {0};
  setpoint_t requested;
  decodeWorldVelocity(&requested, 0.3f, 0, 0, 30, false);
  controllerPidInit();
  controllerPid(&output, &idle, &sensors, &state, 0);

  float peakHeadingError = 0;
  bool finiteOutput = true;
  for (stabilizerStep_t step = 0; step < 1000; step++) {
    // Prescribed estimator trace. The controller does not drive these states.
    state.velocity.x = 0.3f * (float)(step + 1) / 1000.0f;
    state.attitude.yaw = 0.03f * (float)(step + 1);
    sensors.gyro.z = 30;
    controllerPid(&output, &requested, &sensors, &state, step);
    peakHeadingError = fmaxf(peakHeadingError, fabsf(attitudeDesired.yaw - state.attitude.yaw));
    finiteOutput = finiteOutput && isfinite(output.thrust)
                   && output.thrust > 0 && output.thrust <= UINT16_MAX;
  }

  printf("METRIC trace_yaw_reference_deg=%.5f trace_yaw_max_error_deg=%.5f trace_final_vx_mps=%.3f\n",
         (double)attitudeDesired.yaw, (double)peakHeadingError, (double)state.velocity.x);
  check("trace_yaw_reference_after_one_second", closeTo(attitudeDesired.yaw, 30, 0.01f) &&
        peakHeadingError < 0.04f);
  check("trace_pid_thrust_finite_and_bounded", finiteOutput);

  resetSupervisorFixture(supervisorStateFlying, true);
  emergency = true;
  controllerPid(&output, &requested, &sensors, &state, 1001);
  check("trace_emergency_inhibits_output_between_pid_updates", output.thrust > 0 &&
        !supervisorAreMotorsAllowedToRun());
  emergency = false;

  resetSupervisorFixture(supervisorStateLocked, false);
  bool stopped = true;
  for (stabilizerStep_t step = 1002; step <= 1020; step++) {
    setpoint_t pending = requested;
    supervisorOverrideSetpoint(&pending);
    controllerPid(&output, &pending, &sensors, &state, step);
    stopped = stopped && !supervisorAreMotorsAllowedToRun()
        && output.thrust == 0 && output.roll == 0 && output.pitch == 0 && output.yaw == 0;
  }
  check("trace_supervisor_stop_wins_against_repeated_fresh_reference", stopped);
}

int main(void)
{
  testWireCompatibility();
  testIsolatedContractWithPid();
  testSyntheticTrace();

  setpoint_t sp;
  const float ninetyDegPerSec = degrees((float)M_PI / 2.0f);
  decodeWorldVelocity(&sp, 0.3f, -0.2f, 0.1f, ninetyDegPerSec, false);
  check("decoder_modern_keeps_world_mps_and_yaw_degrees", !sp.velocity_body &&
        sp.mode.x == modeVelocity && sp.mode.y == modeVelocity && sp.mode.z == modeVelocity &&
        sp.mode.yaw == modeVelocity && sp.velocity.x == 0.3f && sp.velocity.y == -0.2f &&
        sp.velocity.z == 0.1f && closeTo(sp.attitudeRate.yaw, 90.0f, 0.001f));
  decodeWorldVelocity(&sp, 0.3f, -0.2f, 0.1f, ninetyDegPerSec, true);
  check("decoder_legacy_inverts_only_yaw", sp.velocity.x == 0.3f &&
        sp.velocity.y == -0.2f && sp.velocity.z == 0.1f &&
        closeTo(sp.attitudeRate.yaw, -90.0f, 0.001f));

  state_t state = {0};
  decodeWorldVelocity(&sp, 0.3f, 0, 0, 0, false);
  evaluate(&state, &sp, 0);
  check("pid_global_x_at_zero_heading_requests_forward_pitch",
        attitudeDesired.pitch < 0 && closeTo(attitudeDesired.roll, 0, 0.001f));
  const float forwardPitch = attitudeDesired.pitch;
  state.velocity.x = 0.2f;
  evaluate(&state, &sp, 0);
  check("pid_reduces_pitch_as_measured_velocity_approaches_reference",
        attitudeDesired.pitch < 0 && attitudeDesired.pitch > forwardPitch);
  state.velocity.x = 0;

  state.attitude.yaw = 90;
  evaluate(&state, &sp, 0);
  check("pid_global_x_at_positive_quarter_turn_requests_right_roll",
        attitudeDesired.roll > 0 && closeTo(attitudeDesired.pitch, 0, 0.001f));
  state.attitude.yaw = -90;
  evaluate(&state, &sp, 0);
  check("pid_global_x_at_negative_quarter_turn_requests_left_roll",
        attitudeDesired.roll < 0 && closeTo(attitudeDesired.pitch, 0, 0.001f));
  state.attitude.yaw = 0;

  decodeWorldVelocity(&sp, 0, 0, 0, 0, false);
  const float hold = evaluate(&state, &sp, 0).thrust;
  const control_t yawCorrection = evaluate(&state, &sp, 30);
  check("pid_rate_feedback_opposes_positive_yaw_gyro_after_mixer_sign",
        yawCorrection.yaw > 0 && closeTo(attitudeDesired.yaw, 0, 0.001f));
  decodeWorldVelocity(&sp, 0, 0, 0.2f, 0, false);
  const float up = evaluate(&state, &sp, 0).thrust;
  decodeWorldVelocity(&sp, 0, 0, -0.2f, 0, false);
  const float down = evaluate(&state, &sp, 0).thrust;
  check("pid_z_comparison_is_monotonic_and_bounded", hold > 0 &&
        up > hold && down < hold && down >= 0 && up <= UINT16_MAX);

  decodeWorldVelocity(&sp, 0, 0, 0, ninetyDegPerSec, false);
  state.attitude.yaw = 179.9f;
  evaluate(&state, &sp, 0);
  check("pid_yaw_integrates_at_500hz_and_wraps", closeTo(attitudeDesired.yaw, -179.92f, 0.01f));

  resetSupervisorFixture(supervisorStateLocked, false);
  supervisorOverrideSetpoint(&sp);
  const control_t stopped = evaluate(&state, &sp, 0);
  check("pid_cannot_actuate_when_supervisor_supplies_null_setpoint",
        stopped.thrust == 0 && stopped.roll == 0 && stopped.pitch == 0 && stopped.yaw == 0);
  check("pid_null_setpoint_reanchors_yaw_to_current_estimate",
        closeTo(attitudeDesired.yaw, state.attitude.yaw, 0.001f));

  decodeWorldVelocity(&sp, NAN, 0, 0, INFINITY, false);
  /* Characterization only. Never hand a nonfinite setpoint to the PID. */
  check("decoder_nonfinite_values_require_validation_before_pid",
        isnan(sp.velocity.x) && isinf(sp.attitudeRate.yaw));
#ifdef CONFIG_LITE_PID_ONLY
  controllerInit(ControllerTypeAutoSelect);
  controllerInit(ControllerTypeMellinger);
  check("pid_only_rejects_alternative_selection", controllerGetType() == ControllerTypePID);
#endif
  return failures ? 1 : 0;
}
