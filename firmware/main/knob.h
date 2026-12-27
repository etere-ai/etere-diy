// Turning contacts into clicks and presses. No hardware in here: the tests run it on a computer.
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint8_t last;
    int8_t quarter;
    bool started;
    // Clicks where both contacts are closed too, as on the T-Embed: two for every turn of the contacts.
    bool halves;
} encoder_t;

// Levels of A and B, every half millisecond. +1 or -1 for each click, contact bounce included.
int encoder_read(encoder_t *e, bool a, bool b);

typedef enum { PRESS_NONE, PRESS_SHORT, PRESS_LONG } press_t;

typedef struct {
    uint16_t steady_ms, held_ms;
    bool down, told;
} key_state_t;

// The level of a key (true: closed), every millisecond. Long is told while the finger is still on it.
press_t key_read(key_state_t *k, bool closed);

typedef struct {
    int64_t last_us;
    float speed;
} spin_t;

// How many steps a click is worth: one when turned slowly, up to ten when spun.
int spin_gain(spin_t *s, int64_t now_us);
