#include <stdio.h>
#include "motors.h"

static unsigned failures;

static void check(const char *label, bool passed)
{
  printf("%s %s\n", passed ? "PASS" : "FAIL", label);
  failures += !passed;
}

static bool ratiosAreZero(void)
{
  for (uint32_t id = 0; id < NBR_OF_MOTORS; id++) {
    if (motorsGetRatio(id) != 0) {
      return false;
    }
  }
  return true;
}

int main(void)
{
  motorsSetRatio(UINT32_MAX, UINT16_MAX);
  motorsBeep(-1, true, UINT16_MAX, UINT16_MAX);
  check("bench_power_on_has_no_output_before_init", !motorsTest() && ratiosAreZero());

  motorsInit(NULL);
  check("bench_startup_selftest_checks_only_backend_initialization", motorsTest() && ratiosAreZero());

  for (uint32_t id = 0; id < NBR_OF_MOTORS; id++) {
    motorsSetRatio(id, UINT16_MAX);
    motorsBeep(id, true, 440, UINT16_MAX);
  }
  check("bench_discards_maximum_pwm_and_sound_requests", ratiosAreZero());

  motorsStop();
  motorsResetESCs();
  motorsInit(NULL);
  motorsSetRatio(MOTOR_M1, UINT16_MAX);
  check("bench_stop_esc_reset_and_reinit_cannot_restore_output", motorsTest() && ratiosAreZero());
  check("bench_battery_compensation_returns_zero", motorsCompensateBatteryVoltage(0, 1000, 4) == 0);
  return failures != 0;
}
