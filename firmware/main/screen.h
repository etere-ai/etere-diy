// The Dial's display: an ILI9341 on SPI, the T-Embed's ST7789, the CrowPanel's round GC9A01, or QEMU's panel.
#pragma once
#include "radio.h"

void screen_start(void);
// Upside down, for a display mounted the other way round. Remembered.
void screen_turn(void);
// Draws again only what changed, at most 25 times a second.
void screen_show(const radio_t *r, int64_t now_us);
