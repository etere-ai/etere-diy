// A finger on the glass of the CrowPanel Advance: dragged it is a knob, a tap picks a figure or a key. No hardware in here.
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    bool down, dragged;
    int from_x, x, y;  // where the last click was, and where the finger is
    uint8_t key;       // the one it came down on
} finger_t;

typedef struct {
    int clicks;
    uint8_t key;       // of menu.h, let go where it was pressed
    int32_t step_hz;   // the figure tapped
    bool next_step;    // tapped anywhere else
} did_t;

// Every ten milliseconds: whether there is a finger, and where on the picture.
did_t finger_read(finger_t *f, bool down, int x, int y);
