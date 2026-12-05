/* Read-only resource counters for the optional bench image. */
#include "lite_resources.h"
#include "log.h"

static uint32_t heapFree(uint32_t timestamp, void* data)
{
  return xPortGetFreeHeapSize();
}

static uint32_t heapMin(uint32_t timestamp, void* data)
{
  return xPortGetMinimumEverFreeHeapSize();
}

static uint32_t stackFree(TaskHandle_t task)
{
  // Passing NULL to FreeRTOS would measure the logging worker instead.
  return task ? uxTaskGetStackHighWaterMark(task) * sizeof(StackType_t) : UINT32_MAX;
}

static uint32_t stabilizerStackFree(uint32_t timestamp, void* data)
{
  return stackFree(stabilizerGetTaskHandle());
}

static uint32_t kalmanStackFree(uint32_t timestamp, void* data)
{
  return stackFree(estimatorKalmanGetTaskHandle());
}

static uint32_t idleTime(uint32_t timestamp, void* data)
{
  return ulTaskGetIdleRunTimeCounter();
}

static uint32_t clockTime(uint32_t timestamp, void* data)
{
  return (uint32_t)usecTimestamp();
}

static const logByFunction_t freeLog = {.acquireUInt32 = heapFree};
static const logByFunction_t minLog = {.acquireUInt32 = heapMin};
static const logByFunction_t stabLog = {.acquireUInt32 = stabilizerStackFree};
static const logByFunction_t kalmanLog = {.acquireUInt32 = kalmanStackFree};
static const logByFunction_t idleLog = {.acquireUInt32 = idleTime};
static const logByFunction_t clockLog = {.acquireUInt32 = clockTime};

LOG_GROUP_START(liteRes)
LOG_ADD_BY_FUNCTION(LOG_UINT32, heapFree, &freeLog)
LOG_ADD_BY_FUNCTION(LOG_UINT32, heapMin, &minLog)
LOG_ADD_BY_FUNCTION(LOG_UINT32, stabStack, &stabLog)
LOG_ADD_BY_FUNCTION(LOG_UINT32, ekfStack, &kalmanLog)
LOG_ADD_BY_FUNCTION(LOG_UINT32, idleUs, &idleLog)
LOG_ADD_BY_FUNCTION(LOG_UINT32, clockUs, &clockLog)
LOG_GROUP_STOP(liteRes)
