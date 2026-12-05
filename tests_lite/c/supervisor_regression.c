/* Exercise the original CRTP handler and supervisor with no radio or hardware. */
#include <stdio.h>
#include "crtp_supervisor.c"
#include "supervisor_state_machine.h"
#include "planner.h"

void resetSupervisorFixture(supervisorState_t state, bool armed);
bool runMotorStopTests(void);
void setEmergencyStopParameter(bool active);

static TickType_t tick;
static unsigned failures;

TickType_t xTaskGetTickCount(void)
{
  return tick;
}

void vPortEnterCritical(void)
{
}

void vPortExitCritical(void)
{
}

static bool watchdogHealthyAt(uint32_t now)
{
  tick = now;
  return !crtpSupervisorIsEmergencyStopWatchdogExpired(M2T(1000));
}

int crtpSendPacket(CRTPPacket *packet)
{
  (void)packet;
  return 1;
}

bool deckSupervisorHasFault(void)
{
  return false;
}

enum trajectory_state crtpCommanderHighLevelGetPlannerState(void)
{
  return TRAJECTORY_STATE_DISABLED;
}

bool crtpCommanderHighLevelIsTrajectoryFinished(void)
{
  return true;
}

static void check(const char *test, bool passed)
{
  printf("%s %s\n", passed ? "PASS" : "FAIL", test);
  failures += !passed;
}

static void command(uint8_t kind, uint8_t size, uint8_t argument)
{
  CRTPPacket packet = {0};
  packet.header = CRTP_HEADER(CRTP_PORT_SUPERVISOR, SUPERVISOR_CH_COMMAND);
  packet.size = size;
  packet.data[0] = kind;
  packet.data[1] = argument;
  crtpSupervisorCB(&packet);
}

#ifdef CONFIG_LITE_BENCH
static const bool bench = true;
#else
static const bool bench = false;
#endif

static void testArming(void)
{
  resetSupervisorFixture(supervisorStatePreFlChecksNotPassed, false);
  command(CMD_ARM_SYSTEM, 2, 1);
  check("arm_rejected_before_preflight", !supervisorIsArmed());

  resetSupervisorFixture(supervisorStatePreFlChecksPassed, false);
  command(CMD_ARM_SYSTEM, 0, 1);
  check("empty_packet_does_not_arm", !supervisorIsArmed());
  command(CMD_ARM_SYSTEM, 1, 1);
  check("missing_arm_argument_does_not_arm", !supervisorIsArmed());

  resetSupervisorFixture(supervisorStatePreFlChecksPassed, false);
  command(CMD_ARM_SYSTEM, 2, 2);
  check(bench ? "bench_rejects_legacy_nonzero_arm_argument" : "legacy_nonzero_arm_argument_is_accepted",
        supervisorIsArmed() == !bench);

  resetSupervisorFixture(supervisorStatePreFlChecksPassed, false);
  command(CMD_ARM_SYSTEM, 2, 1);
  check(bench ? "bench_rejects_valid_arm_after_preflight" : "valid_arm_accepted_after_preflight",
        supervisorIsArmed() == !bench);
  command(CMD_ARM_SYSTEM, 2, 0);
  check("valid_disarm_clears_armed_flag", !supervisorIsArmed());
}

static void testCommanderWatchdog(void)
{
  const sensorData_t sensors = { .acc.z = 1 };
  setpoint_t setpoint = { .timestamp = 100, .thrust = 1000, .attitude.roll = 5 };
  resetSupervisorFixture(supervisorStateFlying, true);

  tick = 100 + M2T(500);
  supervisorUpdate(&sensors, &setpoint, 0);
  supervisorOverrideSetpoint(&setpoint);
  check("commander_500ms_boundary_preserves_setpoint", setpoint.attitude.roll == 5);

  tick += 1;
  supervisorUpdate(&sensors, &setpoint, 0);
  supervisorOverrideSetpoint(&setpoint);
  check("commander_warning_levels_roll_and_preserves_thrust",
        setpoint.attitude.roll == 0 && setpoint.thrust == 1000);

  tick = 100 + M2T(2000);
  supervisorUpdate(&sensors, &setpoint, 0);
  check(bench ? "bench_blocks_motors_at_commander_2000ms_boundary" : "commander_2000ms_boundary_allows_motors",
        supervisorAreMotorsAllowedToRun() == !bench);

  tick += 1;
  supervisorUpdate(&sensors, &setpoint, 0);
  supervisorOverrideSetpoint(&setpoint);
  check("commander_shutdown_inhibits_motors", !supervisorAreMotorsAllowedToRun()
        && !supervisorIsArmed() && setpoint.thrust == 0);
}

static void testEmergencyWatchdog(void)
{
  emergencyStopWatchdogActive = false;
  check("watchdog_inactive_until_first_notification", watchdogHealthyAt(M2T(10000)));

  tick = 0;
  command(CMD_EMERGENCY_STOP_WATCHDOG, 1, 0);
  check("watchdog_expires_after_notification_at_tick_zero", !watchdogHealthyAt(M2T(1000)));

  const uint32_t first = 100;
  tick = first;
  command(CMD_EMERGENCY_STOP_WATCHDOG, 1, 0);
  check("watchdog_healthy_before_deadline", watchdogHealthyAt(first + M2T(1000) - 1));
  check("watchdog_expires_at_deadline", !watchdogHealthyAt(first + M2T(1000)));

  const uint32_t beforeWrap = UINT32_MAX - M2T(500);
  tick = beforeWrap;
  command(CMD_EMERGENCY_STOP_WATCHDOG, 1, 0);
  check("watchdog_stays_healthy_before_tick_wrap", watchdogHealthyAt(beforeWrap));
  check("watchdog_stays_healthy_after_tick_wrap", watchdogHealthyAt(beforeWrap + M2T(600)));
  check("watchdog_expires_at_deadline_after_tick_wrap", !watchdogHealthyAt(beforeWrap + M2T(1000)));

  resetSupervisorFixture(supervisorStateFlying, true);
  const bool inhibitedBeforeUpdate = !supervisorAreMotorsAllowedToRun();
  command(CMD_EMERGENCY_STOP_WATCHDOG, 1, 0);
  check("late_keepalive_cannot_restore_motor_permission", inhibitedBeforeUpdate
        && !supervisorAreMotorsAllowedToRun() && crtpSupervisorIsEmergencyStopRequested());

  isEmergencyStopRequested = false;
  emergencyStopWatchdogActive = false;
}

static void testEmergencyStop(void)
{
  const sensorData_t sensors = { .acc.z = 1 };
  tick = 100;
  resetSupervisorFixture(supervisorStateFlying, true);
  setpoint_t pending = { .timestamp = tick, .thrust = 1000 };
  command(CMD_EMERGENCY_STOP, 1, 0);
  check("emergency_stop_inhibits_motors_before_supervisor_update", !supervisorAreMotorsAllowedToRun());
  supervisorUpdate(&sensors, &pending, 0);
  supervisorOverrideSetpoint(&pending);
  check("emergency_stop_supersedes_fresh_setpoint",
        crtpSupervisorIsEmergencyStopRequested() && !supervisorAreMotorsAllowedToRun()
        && !supervisorIsArmed() && pending.thrust == 0);

  command(CMD_ARM_SYSTEM, 2, 1);
  check("emergency_state_rejects_rearm", !supervisorIsArmed() && !supervisorAreMotorsAllowedToRun());

  resetSupervisorFixture(supervisorStateLanded, true);
  pending = (setpoint_t){ .timestamp = tick, .thrust = 1000 };
  supervisorUpdate(&sensors, &pending, 0);
  supervisorOverrideSetpoint(&pending);
  check("emergency_stop_supersedes_fresh_setpoint_when_landed",
        !supervisorAreMotorsAllowedToRun() && !supervisorIsArmed() && pending.thrust == 0);

  const supervisorState_t otherMotorStates[] = {
    supervisorStateArming, supervisorStateReadyToFly, supervisorStateWarningLevelOut,
  };
  for (size_t i = 0; i < sizeof(otherMotorStates) / sizeof(otherMotorStates[0]); i++) {
    const supervisorState_t state = otherMotorStates[i];
    resetSupervisorFixture(state, true);
    pending = (setpoint_t){ .timestamp = tick, .thrust = 1000 };
    const bool inhibitedBeforeUpdate = !supervisorAreMotorsAllowedToRun();
    supervisorUpdate(&sensors, &pending, 0);
    supervisorOverrideSetpoint(&pending);
    char name[64];
    snprintf(name, sizeof(name), "emergency_stop_motor_enabled_state_%zu", i);
    check(name, inhibitedBeforeUpdate && !supervisorAreMotorsAllowedToRun()
          && !supervisorIsArmed() && pending.thrust == 0);
  }

  resetSupervisorFixture(supervisorStatePreFlChecksPassed, false);
  command(CMD_ARM_SYSTEM, 2, 1);
  check("latched_emergency_blocks_arming_even_in_preflight_ready_state", !supervisorIsArmed());

  isEmergencyStopRequested = false;
  resetSupervisorFixture(supervisorStateFlying, true);
  setEmergencyStopParameter(true);
  const bool inhibitedBeforeUpdate = !supervisorAreMotorsAllowedToRun();
  setEmergencyStopParameter(false);
  check("clearing_stop_parameter_cannot_restore_motor_permission", inhibitedBeforeUpdate
        && supervisorIsEmergencyStopActive() && !supervisorAreMotorsAllowedToRun());
}

int main(void)
{
  testArming();
  testCommanderWatchdog();
  testEmergencyWatchdog();
  testEmergencyStop();
  const bool motorsPassed = runMotorStopTests();
  return failures == 0 && motorsPassed ? 0 : 1;
}
