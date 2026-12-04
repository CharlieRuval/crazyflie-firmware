/* Read-only resource counters for the optional bench image. */
#include "FreeRTOS.h"
#include "task.h"
#include "log.h"

static uint32_t heapFree(uint32_t timestamp, void* data)
{
  return xPortGetFreeHeapSize();
}

static uint32_t heapMin(uint32_t timestamp, void* data)
{
  return xPortGetMinimumEverFreeHeapSize();
}

static uint32_t stackFree(uint32_t timestamp, void* data)
{
  TaskHandle_t task = xTaskGetHandle(data);
  return task ? uxTaskGetStackHighWaterMark(task) * sizeof(StackType_t) : UINT32_MAX;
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
static const logByFunction_t stabLog = {.acquireUInt32 = stackFree, .data = STABILIZER_TASK_NAME};
static const logByFunction_t kalmanLog = {.acquireUInt32 = stackFree, .data = KALMAN_TASK_NAME};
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
