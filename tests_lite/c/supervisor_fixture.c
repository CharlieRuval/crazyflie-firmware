/* Compile the original supervisor and expose only a test state fixture. */
#include "supervisor.c"

void resetSupervisorFixture(supervisorState_t state, bool armed)
{
  supervisorMem = (SupervisorMem_t){
    .state = state, .isArmingActivated = armed,
    .latestThrustTick = state == supervisorStateFlying ? 100 : 0,
  };
}

void setEmergencyStopParameter(bool active)
{
  supervisorMem.paramEmergencyStop = active;
}
