// The CrowPanel Advance's controls: an FT6336 under the glass, asked a hundred times a second.
#include "sdkconfig.h"
#include "controls.h"
#include "board.h"
#include "face.h"
#include "finger.h"
#include "screen.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#if CONFIG_ETERE_EMULATED
#include <stdio.h>
#else
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#endif

static QueueHandle_t queue;
static volatile uint8_t held;

#if CONFIG_ETERE_EMULATED
static volatile int put_x, put_y;
static volatile bool put;

void controls_move(const char *line)
{
    int x, y, down;
    if (sscanf(line, "!P %d %d %d", &x, &y, &down) != 3) return;
    put_x = x;
    put_y = y;
    put = down;
    // Lines arrive in bunches, a hand does not.
    vTaskDelay(pdMS_TO_TICKS(25));
}

static void open_glass(void) {}
static bool on_glass(int *x, int *y) { *x = put_x; *y = put_y; return put; }
#else
static i2c_master_dev_handle_t glass;

static void open_glass(void)
{
    ESP_ERROR_CHECK(gpio_set_direction(PIN_TOUCH_RESET, GPIO_MODE_OUTPUT));
    ESP_ERROR_CHECK(gpio_set_level(PIN_TOUCH_RESET, 0));
    vTaskDelay(pdMS_TO_TICKS(10));
    ESP_ERROR_CHECK(gpio_set_level(PIN_TOUCH_RESET, 1));
    const i2c_master_bus_config_t pins = {
        .i2c_port = I2C_NUM_0, .sda_io_num = PIN_TOUCH_SDA, .scl_io_num = PIN_TOUCH_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT, .glitch_ignore_cnt = 7, .flags.enable_internal_pullup = true,
    };
    i2c_master_bus_handle_t bus;
    ESP_ERROR_CHECK(i2c_new_master_bus(&pins, &bus));
    const i2c_device_config_t chip = { .dev_addr_length = I2C_ADDR_BIT_LEN_7, .device_address = 0x38, .scl_speed_hz = 400000 };
    ESP_ERROR_CHECK(i2c_master_bus_add_device(bus, &chip, &glass));
}

static bool on_glass(int *x, int *y)
{
    // From register 2: how many fingers, then X and Y of the first, on the 240 x 320 of the glass standing up.
    uint8_t r[5];
    if (i2c_master_transmit_receive(glass, (const uint8_t[]){ 2 }, 1, r, sizeof r, 20) != ESP_OK) return false;
    const int fingers = r[0] & 15;
    if (fingers < 1 || fingers > 2) return false; // 255 while it wakes up
    *x = FACE_WIDTH - 1 - ((r[3] & 15) << 8 | r[4]);
    *y = (r[1] & 15) << 8 | r[2];
    if (screen_turned()) {
        *x = FACE_WIDTH - 1 - *x;
        *y = FACE_HEIGHT - 1 - *y;
    }
    return true;
}
#endif

static void look(void *unused)
{
    (void)unused;
    static finger_t finger;
    while (true) {
        int x = 0, y = 0;
        const bool down = on_glass(&x, &y);
        const did_t did = finger_read(&finger, down, x, y);
        held = finger.down ? finger.key : 0;
        if (did.clicks || did.key || did.step_hz || did.next_step) {
            const control_t c = { .clicks = (int8_t)did.clicks, .key = did.key, .step_hz = did.step_hz, .press = PRESS_SHORT, .at_us = esp_timer_get_time() };
            xQueueSend(queue, &c, 0);
        }
        vTaskDelay(pdMS_TO_TICKS(10));
    }
}

void controls_start(void)
{
    queue = xQueueCreate(64, sizeof(control_t));
    open_glass();
    xTaskCreate(look, "touch", 4096, NULL, 5, NULL);
}

bool controls_next(control_t *c) { return xQueueReceive(queue, c, 0) == pdTRUE; }
uint8_t controls_held(void) { return held; }
