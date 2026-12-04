/* Exercise the original CRTP handler and supervisor with no radio or hardware. */
#include <stdio.h>
#include "crtp_supervisor.c"
#include "supervisor_state_machine.h"
#include "planner.h"

void resetSupervisorFixture(supervisorState_t state, bool armed);
bool watchdogHealthyAt(uint32_t tick);
bool runMotorStopTests(void);

static TickType_t tick;
static unsigned failures;

TickType_t xTaskGetTickCount(void)
{
  return tick;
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
  check("legacy_nonzero_arm_argument_is_accepted", supervisorIsArmed());

  resetSupervisorFixture(supervisorStatePreFlChecksPassed, false);
  command(CMD_ARM_SYSTEM, 2, 1);
  check("valid_arm_accepted_after_preflight", supervisorIsArmed());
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
  check("commander_2000ms_boundary_allows_motors", supervisorAreMotorsAllowedToRun());

  tick += 1;
  supervisorUpdate(&sensors, &setpoint, 0);
  supervisorOverrideSetpoint(&setpoint);
  check("commander_shutdown_inhibits_motors", !supervisorAreMotorsAllowedToRun()
        && !supervisorIsArmed() && setpoint.thrust == 0);
}

static void testEmergencyWatchdog(void)
{
  emergencyStopWatchdogNotificationTick = 0;
  check("watchdog_inactive_until_first_notification", watchdogHealthyAt(M2T(10000)));

  tick = 0;
  command(CMD_EMERGENCY_STOP_WATCHDOG, 1, 0);
  check("watchdog_expires_after_notification_at_tick_zero", !watchdogHealthyAt(M2T(1000)));

  tick = 100;
  command(CMD_EMERGENCY_STOP_WATCHDOG, 1, 0);
  check("watchdog_healthy_before_deadline", watchdogHealthyAt(tick + M2T(1000) - 1));
  check("watchdog_expires_at_deadline", !watchdogHealthyAt(tick + M2T(1000)));

  tick = UINT32_MAX - M2T(500);
  command(CMD_EMERGENCY_STOP_WATCHDOG, 1, 0);
  check("watchdog_stays_healthy_before_tick_wrap", watchdogHealthyAt(tick));
  check("watchdog_stays_healthy_after_tick_wrap", watchdogHealthyAt(tick + M2T(600)));
  emergencyStopWatchdogNotificationTick = 0;
}

static void testEmergencyStop(void)
{
  const sensorData_t sensors = { .acc.z = 1 };
  tick = 100;
  resetSupervisorFixture(supervisorStateFlying, true);
  setpoint_t pending = { .timestamp = tick, .thrust = 1000 };
  command(CMD_EMERGENCY_STOP, 1, 0);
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
        !supervisorAreMotorsAllowedToRun() && pending.thrust == 0);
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
