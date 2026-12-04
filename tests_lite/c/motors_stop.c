/* Compile the original driver with a host-side timer output. */
#include <stdio.h>
#include "motors.c"

static TIM_TypeDef timers[NBR_OF_MOTORS];
static MotorPerifDef definitions[NBR_OF_MOTORS];
static const MotorPerifDef *mapping[NBR_OF_MOTORS];
static uint32_t writes[NBR_OF_MOTORS];
static uint16_t compareValues[NBR_OF_MOTORS];

static void recordCompare(TIM_TypeDef *timer, uint32_t value)
{
  const size_t index = (size_t)(timer - timers);
  compareValues[index] = value;
  writes[index]++;
}

float pmGetBatteryVoltage(void)
{
  return 4.2f;
}

uint64_t usecTimestamp(void)
{
  return 0;
}

static bool checkStop(uint8_t override)
{
  motorSetEnable = 0;
  for (size_t i = 0; i < NBR_OF_MOTORS; i++) {
    motorPowerSet[i] = (uint16_t)(16000 + 1000 * i);
    motorsSetRatio(MOTORS[i], motorPowerSet[i]);
    if (writes[i] == 0 || compareValues[i] == 0) {
      fprintf(stderr, "Fixture failed to record nonzero compare for M%zu\n", i + 1);
      return false;
    }
    writes[i] = 0;
  }

  motorSetEnable = override;
  motorsStop();

  bool passed = true;
  for (size_t i = 0; i < NBR_OF_MOTORS; i++) {
    const uint16_t expectedRatio = powerDistributionStopRatio(i);
    const uint16_t expectedCompare = motorsConv16ToBits(expectedRatio);
    const bool match = writes[i] == 1 && compareValues[i] == expectedCompare
                       && motor_ratios[i] == expectedRatio;
    printf("%s motor_stop_override_%u_M%zu (writes=%lu, compare=%u, expected=%u)\n",
           match ? "PASS" : "FAIL", override, i + 1,
           (unsigned long)writes[i], compareValues[i], expectedCompare);
    passed = passed && match;
  }
  return passed;
}

bool runMotorStopTests(void)
{
  for (size_t i = 0; i < NBR_OF_MOTORS; i++) {
    definitions[i].drvType = BRUSHED;
    definitions[i].tim = &timers[i];
    definitions[i].setCompare = recordCompare;
    mapping[i] = &definitions[i];
  }
  motorMap = mapping;
  isInit = true;

  bool passed = true;
  for (uint8_t override = 0; override <= 3; override++) {
    if (!checkStop(override)) {
      passed = false;
    }
  }
  return passed;
}
