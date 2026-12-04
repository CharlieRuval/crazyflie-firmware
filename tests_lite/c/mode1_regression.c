/* The controller output remains in memory. This test never links a motor driver. */
#include <stdio.h>
#include "autoconf.h"
#include "controller_pid.c"
#include "controller.h"
#include "supervisor.h"
#include "supervisor_state_machine.h"

void decodeWorldVelocity(setpoint_t* setpoint, float vx, float vy, float vz, float yawDegrees,
                         bool legacy);
void resetSupervisorFixture(supervisorState_t state, bool armed);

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

int main(void)
{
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
