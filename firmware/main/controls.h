// The encoder and the keys, read by a timer.
#pragma once
#include "knob.h"

#define PUSH_KEY 0 // the encoder's own; the others follow in board.h's order

typedef struct {
    int8_t clicks;  // of the encoder, or
    uint8_t key;    // a key
    press_t press;
    int64_t at_us;  // when the hand did it: the display may be drawing by the time it is read
} control_t;

void controls_start(void);
bool controls_next(control_t *c);
#if CONFIG_ETERE_EMULATED
// "!E 1 0" sets the levels of A and B, "!K 2 1" closes key 2.
void controls_move(const char *line);
#endif
