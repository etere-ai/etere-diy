// The Dial's display: an ILI9341 on SPI, the ST7789 of the T-Embed and of the CrowPanel Advance, the T-LoRa Pager's ST7796, the CrowPanel
// Rotary's round GC9A01, or QEMU's panel.
#pragma once
#include "radio.h"

void screen_start(void);
// Upside down, for a display mounted the other way round. Remembered.
void screen_turn(void);
bool screen_turned(void);
// Draws again only what changed, at most 25 times a second.
void screen_show(const radio_t *r, int64_t now_us);
