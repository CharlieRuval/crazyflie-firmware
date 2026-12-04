#ifndef LITE_MODE1_H
#define LITE_MODE1_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { LITE_MODE1_FRAME_SIZE = 33 };

typedef struct {
  uint64_t command_age_ms;
  uint64_t ekf_age_ms;
  float speed_limit;
  float yaw_rate_limit;
} LiteMode1Policy;

typedef struct {
  uint64_t now_ms;
  uint64_t ekf_sample_ms;
  uint32_t ekf_generation;
  bool connected;
  bool supervisor_ok;
  bool stop;
  bool ekf_valid;
} LiteMode1Input;

typedef struct {
  float vx, vy, vz, yaw_rate;
} LiteWorldVelocity;

typedef struct {
  LiteMode1Policy policy;
  LiteWorldVelocity pending;
  uint64_t now_ms, captured_ms;
  uint32_t session, sequence, aligned_generation;
  bool seen, aligned, ready, armed, stopped, session_lost;
} LiteMode1;

bool liteMode1Init(LiteMode1 *state, LiteMode1Policy policy);
bool liteMode1Begin(LiteMode1 *state, uint32_t session);
bool liteMode1Align(LiteMode1 *state, LiteMode1Input input, float heading_rad);
bool liteMode1Receive(LiteMode1 *state, LiteMode1Input input, const uint8_t *frame, size_t size);
bool liteMode1Arm(LiteMode1 *state, LiteMode1Input input);
void liteMode1Disarm(LiteMode1 *state);
bool liteMode1Read(LiteMode1 *state, LiteMode1Input input, LiteWorldVelocity *output);

bool liteMode1SelfTest(void);
uint32_t liteMode1DiagnosticWord(uint32_t now_ms, uint32_t prediction_ms,
                                 bool predicted, bool in_bounds, bool supervisor_ok);

#endif
