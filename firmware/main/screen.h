// The Dial's display: an ILI9341 on SPI, or QEMU's panel.
#pragma once
#include "radio.h"

void screen_start(void);
// Draws again only what changed, at most 25 times a second.
void screen_show(const radio_t *r, int64_t now_us);
