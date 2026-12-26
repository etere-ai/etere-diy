// The serial line to the Mac.
#pragma once
#include <stdbool.h>

void link_start(void);
// The next whole line, without its ending. Waits at most this long for each character.
bool link_read(char *line, int size, int wait_ms);
void link_print(const char *format, ...) __attribute__((format(printf, 1, 2)));
// All of it or nothing. False when the Mac does not empty the line.
bool link_write(const void *bytes, int n);
