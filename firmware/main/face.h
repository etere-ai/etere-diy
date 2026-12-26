// The picture on the Dial, drawn in memory. No hardware in here: scripts/face.sh draws it on a computer too.
#pragma once
#include "radio.h"

#define FACE_WIDTH 320
#define FACE_HEIGHT 240

void face_draw(uint16_t *pixels, const radio_t *r);
