// Etere DIY: a tuning knob for Etere.AI, with a display (Dial) or without (Knob).
// Receive only: there is no line in the protocol that could key a transmitter.
#include "board.h"
#include "controls.h"
#include "link.h"
#include "radio.h"
#include "driver/gpio.h"
#include "esp_app_desc.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#if CONFIG_ETERE_DIAL
#include "screen.h"
#endif
#if CONFIG_ETERE_ONE_KNOB || CONFIG_ETERE_ADVANCE
#include "menu.h"
#endif

static radio_t radio;

// What each key does, pressed and held. The encoder's own push changes the step.
#if !CONFIG_ETERE_ONE_KNOB && !CONFIG_ETERE_ADVANCE
typedef struct { const char *press, *hold; } action_t;
#endif
#if CONFIG_ETERE_ONE_KNOB || CONFIG_ETERE_ADVANCE
static const char *const actions[] = { [MENU_MODE] = "mode", [MENU_SCAN] = "scan", [MENU_NEXT] = "next", [MENU_SAVE] = "save", [MENU_POWER] = "power" };
#elif CONFIG_ETERE_DIAL
static const action_t keys[] = { { "power", NULL }, { "mode", NULL }, { "scan", "next" }, { "save", NULL } };
#else
static const action_t keys[] = { { "scan", "mode" }, { "power", "save" } };
#endif

#if !CONFIG_ETERE_DIAL
// The Knob's only light. Steady: Etere.AI is there. A slow wink: it is not. Quick winks: the step just chosen, one for
// 10 Hz up to five for 10 kHz.
static struct { int winks; int64_t from_us; } told;

static void light(int64_t now)
{
    bool lit;
    const int64_t since = (now - told.from_us) / 1000;
    if (told.winks && since < told.winks * 240) {
        lit = since % 240 < 120;
    } else {
        told.winks = 0;
        lit = radio.app || (now / 1000) % 2000 < 60;
    }
#if !CONFIG_ETERE_EMULATED
    gpio_set_level(PIN_LED, !lit);
#else
    (void)lit;
#endif
}
#endif

static void hello(void) { link_print("H 1 %s %s", MODEL, esp_app_get_description()->version); }

#if CONFIG_ETERE_ADVANCE
// The finger: dragged it tunes, on a figure it chooses the step, on a key it does what is written there.
static void obey(const control_t *c, spin_t *spin)
{
    if (c->clicks) {
        const int32_t hz = radio_turn(&radio, c->clicks * spin_gain(spin, c->at_us), c->at_us);
        if (hz) link_print("T %ld", (long)hz);
    } else if (c->key == MENU_FLIP) {
        screen_turn();
    } else if (c->key) {
        if (radio.app) link_print("A %s", actions[c->key]);
    } else if (c->step_hz) {
        radio_set_step(&radio, c->step_hz);
    } else {
        radio_next_step(&radio);
    }
}
#else
#if CONFIG_ETERE_ONE_KNOB
static void choose(const control_t *c)
{
    if (c->clicks) return menu_turn(&radio, c->clicks, c->at_us);
    if (c->press == PRESS_LONG) { radio.menu = MENU_CLOSED; return; }
    const uint8_t entry = menu_push(&radio, c->at_us);
    if (entry == MENU_FLIP) screen_turn();
    else link_print("A %s", actions[entry]);
}
#endif

static void obey(const control_t *c, spin_t *spin)
{
#if CONFIG_ETERE_ONE_KNOB
    if (radio.menu) return choose(c);
#endif
    if (c->clicks) {
        const int32_t hz = radio_turn(&radio, c->clicks * spin_gain(spin, c->at_us), c->at_us);
        if (hz) link_print("T %ld", (long)hz);
#if CONFIG_ETERE_ONE_KNOB
    } else if (c->press == PRESS_LONG) {
        if (radio.app) menu_open(&radio, c->at_us);
#elif CONFIG_ETERE_DIAL
    } else if (c->key == PUSH_KEY && c->press == PRESS_LONG) {
        screen_turn();
#endif
    } else if (c->key == PUSH_KEY) {
        radio_next_step(&radio);
#if !CONFIG_ETERE_DIAL
        told.winks = radio.step + 1;
        told.from_us = c->at_us;
#endif
#if !CONFIG_ETERE_ONE_KNOB
    } else {
        const action_t *k = &keys[c->key - 1];
        const char *action = c->press == PRESS_LONG && k->hold ? k->hold : k->press;
        link_print("A %s", action);
#endif
    }
}
#endif

void app_main(void)
{
    radio_start(&radio);
    link_start();
    controls_start();
#if CONFIG_ETERE_DIAL
    screen_start();
#elif !CONFIG_ETERE_EMULATED
    gpio_set_direction(PIN_LED, GPIO_MODE_OUTPUT);
#endif
    hello();

    spin_t spin = { 0 };
    char line[LINE_MAX_BYTES + 1];
    control_t c;
    while (true) {
        while (controls_next(&c)) obey(&c, &spin);
        if (link_read(line, sizeof line, 5)) {
#if CONFIG_ETERE_EMULATED
            if (line[0] == '!') controls_move(line);
            else
#endif
            if (radio_line(&radio, line, esp_timer_get_time())) hello();
        }
        const int64_t now = esp_timer_get_time();
        radio_tick(&radio, now);
#if CONFIG_ETERE_ONE_KNOB
        menu_tick(&radio, now);
#elif CONFIG_ETERE_ADVANCE
        radio.menu = controls_held();
#endif
#if CONFIG_ETERE_DIAL
        screen_show(&radio, now);
#else
        light(now);
#endif
    }
}
