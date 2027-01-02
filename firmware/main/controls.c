#include "sdkconfig.h"
#include "controls.h"
#include "board.h"
#include "driver/gpio.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include <stdio.h>
#if CONFIG_ETERE_ROTARY_21
#include "rotary21.h"
#endif

static const uint8_t outer_keys[] = PIN_KEYS;
enum { KEYS = 1 + sizeof outer_keys };

static QueueHandle_t queue;
#if CONFIG_ETERE_EMBED
static encoder_t encoder = { .halves = true };
#else
static encoder_t encoder;
#endif
static key_state_t keys[KEYS];

#if CONFIG_ETERE_EMULATED
static volatile bool level_a = true, level_b = true, closed[KEYS];
static bool read_a(void) { return level_a; }
static bool read_b(void) { return level_b; }
static bool read_key(int k) { return closed[k]; }

void controls_move(const char *line)
{
    int x, y;
    if (sscanf(line, "!E %d %d", &x, &y) == 2) {
        level_a = x;
        level_b = y;
    } else if (sscanf(line, "!K %d %d", &x, &y) == 2 && x >= 0 && x < KEYS) {
        closed[x] = y;
    }
    // Lines arrive in bunches, a hand does not: each position lasts long enough to be seen.
    vTaskDelay(pdMS_TO_TICKS(3));
}
#else
static bool read_a(void) { return gpio_get_level(PIN_ENC_A); }
static bool read_b(void) { return gpio_get_level(PIN_ENC_B); }
#if CONFIG_ETERE_ROTARY_21
static uint64_t key_pins(void) { return 0; }
static bool read_key(int k) { return k == PUSH_KEY && rotary21_pushed(); }
#else
static int pin_of(int k) { return k == PUSH_KEY ? PIN_ENC_PUSH : outer_keys[k - 1]; }
static uint64_t key_pins(void)
{
    uint64_t pins = 0;
    for (int k = 0; k < KEYS; ++k) pins |= 1ULL << pin_of(k);
    return pins;
}
static bool read_key(int k) { return !gpio_get_level(pin_of(k)); }
#endif
#endif

static void tell(control_t c)
{
    c.at_us = esp_timer_get_time();
    xQueueSend(queue, &c, 0);
}

// Twice a millisecond: an EC11 spun by hand changes level four hundred times a second.
static void look(void *unused)
{
    (void)unused;
    static bool odd;
    const int clicks = encoder_read(&encoder, read_a(), read_b());
    if (clicks) tell((control_t){ .clicks = (int8_t)clicks });
    odd = !odd;
    if (odd) return;
    for (int k = 0; k < KEYS; ++k) {
        const press_t p = key_read(&keys[k], read_key(k));
        if (p != PRESS_NONE) tell((control_t){ .key = (uint8_t)k, .press = p });
    }
}

void controls_start(void)
{
    queue = xQueueCreate(64, sizeof(control_t));
#if !CONFIG_ETERE_EMULATED
    const uint64_t pins = 1ULL << PIN_ENC_A | 1ULL << PIN_ENC_B | key_pins();
    const gpio_config_t in = { .pin_bit_mask = pins, .mode = GPIO_MODE_INPUT, .pull_up_en = GPIO_PULLUP_ENABLE };
    ESP_ERROR_CHECK(gpio_config(&in));
#endif
    esp_timer_handle_t timer;
    ESP_ERROR_CHECK(esp_timer_create(&(esp_timer_create_args_t){ .callback = look, .name = "controls" }, &timer));
    ESP_ERROR_CHECK(esp_timer_start_periodic(timer, 500));
}

bool controls_next(control_t *c) { return xQueueReceive(queue, c, 0) == pdTRUE; }
