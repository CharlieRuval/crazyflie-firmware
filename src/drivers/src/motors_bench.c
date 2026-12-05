/*
 * Lite bench motor backend. This translation unit never accesses motor
 * registers or configures GPIO, timers, DMA, or ESC power. The real motor
 * driver is excluded from this image by Kbuild.
 */
#include "motors.h"

static bool initialized;

void motorsInit(const MotorPerifDef** motorMapSelect)
{
  (void)motorMapSelect;
  initialized = true;
}

bool motorsTest(void)
{
  // Report initialization of this backend only. No motor self-test runs.
  return initialized;
}

void motorsStop(void) {}
void motorsResetESCs(void) {}

void motorsSetRatio(uint32_t id, uint16_t ratio)
{
  (void)id;
  (void)ratio;
}

uint16_t motorsGetRatio(uint32_t id)
{
  (void)id;
  return 0;
}

void motorsBeep(int id, bool enable, uint16_t frequency, uint16_t ratio)
{
  (void)id;
  (void)enable;
  (void)frequency;
  (void)ratio;
}

float motorsCompensateBatteryVoltage(uint32_t id, float thrust, float supplyVoltage)
{
  (void)id;
  (void)thrust;
  (void)supplyVoltage;
  return 0.0f;
}
