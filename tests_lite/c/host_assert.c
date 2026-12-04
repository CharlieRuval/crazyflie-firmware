#include <stdio.h>
#include <stdlib.h>

void assertFail(char *expression, char *file, int line)
{
  fprintf(stderr, "Assertion failed: %s (%s:%d)\n", expression, file, line);
  abort();
}
