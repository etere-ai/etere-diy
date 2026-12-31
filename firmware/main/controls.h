// The encoder and the keys, read by a timer; on the CrowPanel Advance the finger on the glass, touch.c.
#pragma once
#include "knob.h"

#define PUSH_KEY 0 // the encoder's own; the others follow in board.h's order

typedef struct {
    int8_t clicks;  // of the encoder, or
    uint8_t key;    // a key
    press_t press;
    int32_t step_hz; // or the figure that was tapped
    int64_t at_us;  // when the hand did it: the display may be drawing by the time it is read
} control_t;

void controls_start(void);
bool controls_next(control_t *c);
#if CONFIG_ETERE_ADVANCE
// The key of the row that the finger is on.
uint8_t controls_held(void);
#endif
#if CONFIG_ETERE_EMULATED
// On the Advance "!P 100 200 1" puts a finger on the glass, 0 lifts it. Elsewhere "!E 1 0" sets the levels of A and B, "!K 2 1" closes key 2.
void controls_move(const char *line);
#endif
