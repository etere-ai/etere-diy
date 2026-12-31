// What the build knows of the radio, and the lines it exchanges with the Mac (docs/protocol.md). No hardware in here.
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define LINE_MAX_BYTES 120
#define NO_LEVEL INT32_MIN

typedef struct {
    int64_t hz;
    char mode[6];
    int32_t dbm;
    bool power, online, scanning;
    char receiver[64];
    // The Mac is there, and Etere.AI answers it.
    bool mac, app;
    int64_t heard_us;  // last line from the Mac
    int64_t turned_us; // last turn of the knob
    uint8_t step;
    uint8_t menu;      // menu.h, where the knob is the only key
    int64_t menu_us;   // last touched
} radio_t;

void radio_start(radio_t *r);

// A line from the Mac. True when it asks who is here.
bool radio_line(radio_t *r, const char *line, int64_t now_us);

// Time goes by. True when the Mac has just gone silent.
bool radio_tick(radio_t *r, int64_t now_us);

// The knob: the hertz to ask for, 0 when it has nothing to move.
int32_t radio_turn(radio_t *r, int clicks, int64_t now_us);

int32_t radio_step_hz(const radio_t *r);
void radio_next_step(radio_t *r);
void radio_set_step(radio_t *r, int32_t hz);

// The networks have no dial.
bool radio_tunes(const radio_t *r);

// S units in tenths: 90 is S9, and above it a tenth of a decibel each ten: 110 is S9+20.
int radio_s_tenths(const radio_t *r);
