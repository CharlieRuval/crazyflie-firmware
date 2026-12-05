#pragma once

#include "FreeRTOS.h"
#include "task.h"

/* Created once during startup and never deleted. NULL until creation succeeds. */
TaskHandle_t stabilizerGetTaskHandle(void);
TaskHandle_t estimatorKalmanGetTaskHandle(void);
