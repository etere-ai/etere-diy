#include "menu.h"

static const int64_t forgotten_us = 6000000;

void menu_open(radio_t *r, int64_t now_us)
{
    // Switched off, there is one thing to do.
    r->menu = r->power ? MENU_MODE : MENU_POWER;
    r->menu_us = now_us;
}

void menu_turn(radio_t *r, int clicks, int64_t now_us)
{
    const int to = r->menu + clicks;
    r->menu = (uint8_t)(to < 1 ? 1 : to > MENU_ENTRIES ? MENU_ENTRIES : to);
    r->menu_us = now_us;
}

uint8_t menu_push(radio_t *r, int64_t now_us)
{
    const uint8_t entry = r->menu;
    r->menu_us = now_us;
    if (entry != MENU_MODE) r->menu = MENU_CLOSED;
    return entry;
}

void menu_tick(radio_t *r, int64_t now_us)
{
    if (r->menu && (!r->app || now_us - r->menu_us > forgotten_us)) r->menu = MENU_CLOSED;
}
