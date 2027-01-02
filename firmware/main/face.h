// The picture on the Dial, drawn in memory. No hardware in here: scripts/face.sh draws it on a computer too.
#pragma once
#include "radio.h"

#if __has_include("sdkconfig.h")
#include "sdkconfig.h"
#endif

#if CONFIG_ETERE_ROTARY_21
#define FACE_WIDTH 480
#define FACE_HEIGHT 480
#elif CONFIG_ETERE_ROTARY_146
#define FACE_WIDTH 360
#define FACE_HEIGHT 360
#elif CONFIG_ETERE_ROTARY
#define FACE_WIDTH 240
#define FACE_HEIGHT 240
#elif CONFIG_ETERE_PAGER
#define FACE_WIDTH 480
#define FACE_HEIGHT 222
#elif CONFIG_ETERE_EMBED
#define FACE_WIDTH 320
#define FACE_HEIGHT 170
#else
#define FACE_WIDTH 320
#define FACE_HEIGHT 240
#endif

void face_draw(uint16_t *pixels, const radio_t *r);

// Where a finger is on the picture: an entry of menu.h, or MENU_CLOSED; and the hertz of the figure there, 0 where there is none.
uint8_t face_key(int x, int y);
int32_t face_figure(int x, int y);
