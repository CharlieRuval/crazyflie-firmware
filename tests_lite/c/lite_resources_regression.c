/* Exercise the production log table and callbacks with host RTOS doubles. */
#include <stdio.h>
#include <string.h>

#include "lite_resources.c"

static TaskHandle_t stabilizer;
static TaskHandle_t kalman;
static unsigned failures, stackCalls, invalidCalls;
static unsigned char stabilizerToken, kalmanToken;

TaskHandle_t stabilizerGetTaskHandle(void) { return stabilizer; }
TaskHandle_t estimatorKalmanGetTaskHandle(void) { return kalman; }
size_t xPortGetFreeHeapSize(void) { return 20000; }
size_t xPortGetMinimumEverFreeHeapSize(void) { return 19000; }
uint32_t ulTaskGetIdleRunTimeCounter(void) { return 900; }
uint64_t usecTimestamp(void) { return 1200; }

UBaseType_t uxTaskGetStackHighWaterMark(TaskHandle_t handle)
{
  stackCalls++;
  if (handle == (TaskHandle_t)&stabilizerToken) {
    return 125;
  }
  if (handle == (TaskHandle_t)&kalmanToken) {
    return 87;
  }
  invalidCalls++;
  return 0;
}

static void check(const char *label, bool passed)
{
  printf("%s %s\n", passed ? "PASS" : "FAIL", label);
  failures += !passed;
}

static const logByFunction_t *findMetric(const char *name)
{
  for (size_t i = 0; i < sizeof(__logs_liteRes) / sizeof(*__logs_liteRes); i++) {
    const struct log_s *entry = &__logs_liteRes[i];
    if (entry->type == (LOG_UINT32 | LOG_BY_FUNCTION) && strcmp(entry->name, name) == 0) {
      return entry->address;
    }
  }
  return NULL;
}

static uint32_t readMetric(const char *name)
{
  const logByFunction_t *metric = findMetric(name);
  return metric ? metric->acquireUInt32(50, metric->data) : 0;
}

int main(void)
{
  check("uninitialized_handles_report_unavailable_without_querying_rtos",
        readMetric("stabStack") == UINT32_MAX && readMetric("ekfStack") == UINT32_MAX && stackCalls == 0);

  stabilizer = (TaskHandle_t)&stabilizerToken;
  check("one_missing_task_does_not_hide_the_other",
        readMetric("stabStack") == 125 * sizeof(StackType_t) && readMetric("ekfStack") == UINT32_MAX &&
        stackCalls == 1);

  kalman = (TaskHandle_t)&kalmanToken;
  const logByFunction_t *metric = findMetric("stabStack");
  char boundary[] = "ABCDEFGHI";
  char tooLong[] = STABILIZER_TASK_NAME;
  check("nine_and_ten_character_contexts_are_never_looked_up",
        strlen(boundary) == configMAX_TASK_NAME_LEN - 1 && strlen(tooLong) == configMAX_TASK_NAME_LEN &&
        metric && metric->acquireUInt32(0, boundary) == 125 * sizeof(StackType_t) &&
        metric->acquireUInt32(0, tooLong) == 125 * sizeof(StackType_t));
  check("invalid_callback_identifier_cannot_reach_rtos",
        metric && metric->acquireUInt32(0, (void *)1) == 125 * sizeof(StackType_t) && invalidCalls == 0);

  bool intact = true;
  for (unsigned i = 0; i < 10; i++) {
    intact &= readMetric("heapFree") == 20000 && readMetric("heapMin") == 19000 &&
              readMetric("stabStack") == 125 * sizeof(StackType_t) &&
              readMetric("ekfStack") == 87 * sizeof(StackType_t) &&
              readMetric("idleUs") == 900 && readMetric("clockUs") == 1200;
  }
  check("repeated_acquisition_uses_correct_handles_and_keeps_counters", intact && invalidCalls == 0);
  return failures != 0;
}
