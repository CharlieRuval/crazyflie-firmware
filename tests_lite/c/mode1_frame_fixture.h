#pragma once

#include <stdint.h>

/* The Python sender test asserts these bytes for the same SI input. */
static const uint8_t mode1FrameFixture[] = {
  1, 7, 0, 0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0,
  0, 0, 0, 0x3f, 0, 0, 0x80, 0xbe, 0, 0, 0x80, 0x3f, 0xdb, 0x0f, 0xc9, 0x3f,
};
