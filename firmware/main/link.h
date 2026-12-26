// The serial line to the Mac.
#pragma once
#include <stdbool.h>

void link_start(void);
// The next whole line, without its ending. Waits at most a few milliseconds.
bool link_read(char *line, int size);
void link_print(const char *format, ...) __attribute__((format(printf, 1, 2)));
