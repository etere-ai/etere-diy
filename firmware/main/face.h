// The picture on the Dial, drawn in memory. No hardware in here: scripts/face.sh draws it on a computer too.
#pragma once
#include "radio.h"

#if __has_include("sdkconfig.h")
#include "sdkconfig.h"
#endif

#if CONFIG_ETERE_ROTARY
#define FACE_WIDTH 240
#define FACE_HEIGHT 240
#elif CONFIG_ETERE_EMBED
#define FACE_WIDTH 320
#define FACE_HEIGHT 170
#else
#define FACE_WIDTH 320
#define FACE_HEIGHT 240
#endif

void face_draw(uint16_t *pixels, const radio_t *r);
