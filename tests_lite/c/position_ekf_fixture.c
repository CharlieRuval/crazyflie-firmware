/* Compile the original EKF implementation and expose its XYZ dispatch path. */
#include "estimator_kalman.c"

void initPositionEkf(float yaw, uint32_t nowMs)
{
  kalmanCoreParams_t params;
  kalmanCoreDefaultParams(&params);
  params.initialYaw = yaw;
  kalmanCoreInit(&coreData, &params, nowMs);
}

void feedPositionEkf(positionMeasurement_t position)
{
  updatePositionMeasurement(&position);
}

float positionEkfState(unsigned axis)
{
  return coreData.S[KC_STATE_X + axis];
}

float positionEkfHeadingComponent(void)
{
  return coreData.q[3];
}
