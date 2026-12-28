// The T-Embed and the CrowPanel Rotary have no keys beside the knob: held down it opens a row of them, the knob chooses, a push does it.
// No hardware in here.
#pragma once
#include "radio.h"

enum { MENU_CLOSED, MENU_MODE, MENU_SCAN, MENU_NEXT, MENU_SAVE, MENU_POWER, MENU_FLIP, MENU_ENTRIES = MENU_FLIP };

void menu_open(radio_t *r, int64_t now_us);
void menu_turn(radio_t *r, int clicks, int64_t now_us);
// The entry pushed. MODE stays open, to go through them all; the others close.
uint8_t menu_push(radio_t *r, int64_t now_us);
// Forgotten open, it closes by itself.
void menu_tick(radio_t *r, int64_t now_us);
