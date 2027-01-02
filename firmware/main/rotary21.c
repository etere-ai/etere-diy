#include "rotary21.h"
#include "board.h"
#include "face.h"
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "esp_err.h"
#include "esp_lcd_panel_ops.h"
#include "esp_lcd_panel_rgb.h"
#include "esp_rom_sys.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

// What the ST7701 is told when it wakes. The values belong to this glass: Elecrow starts it with st7701_type5_init_operations of
// Arduino_GFX (https://github.com/moononournation/Arduino_GFX, BSD). Each line is a command, how many bytes follow, the bytes.
static const uint8_t settings[] = {
    0xFF, 5, 0x77, 0x01, 0x00, 0x00, 0x10,
    0xC0, 2, 0x3B, 0x00,
    0xC1, 2, 0x0B, 0x02,
    0xC2, 2, 0x00, 0x02,
    0xCC, 1, 0x10,
    0xCD, 1, 0x08,
    0xB0, 16, 0x02, 0x13, 0x1B, 0x0D, 0x10, 0x05, 0x08, 0x07, 0x07, 0x24, 0x04, 0x11, 0x0E, 0x2C, 0x33, 0x1D,
    0xB1, 16, 0x05, 0x13, 0x1B, 0x0D, 0x11, 0x05, 0x08, 0x07, 0x07, 0x24, 0x04, 0x11, 0x0E, 0x2C, 0x33, 0x1D,
    0xFF, 5, 0x77, 0x01, 0x00, 0x00, 0x11,
    0xB0, 1, 0x5D,
    0xB1, 1, 0x43,
    0xB2, 1, 0x81,
    0xB3, 1, 0x80,
    0xB5, 1, 0x43,
    0xB7, 1, 0x85,
    0xB8, 1, 0x20,
    0xC1, 1, 0x78,
    0xC2, 1, 0x78,
    0xD0, 1, 0x88,
    0xE0, 3, 0x00, 0x00, 0x02,
    0xE1, 11, 0x03, 0xA0, 0x00, 0x00, 0x04, 0xA0, 0x00, 0x00, 0x00, 0x20, 0x20,
    0xE2, 13, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0xE3, 4, 0x00, 0x00, 0x11, 0x00,
    0xE4, 2, 0x22, 0x00,
    0xE5, 16, 0x05, 0xEC, 0xA0, 0xA0, 0x07, 0xEE, 0xA0, 0xA0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0xE6, 4, 0x00, 0x00, 0x11, 0x00,
    0xE7, 2, 0x22, 0x00,
    0xE8, 16, 0x06, 0xED, 0xA0, 0xA0, 0x08, 0xEF, 0xA0, 0xA0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0xEB, 7, 0x00, 0x00, 0x40, 0x40, 0x00, 0x00, 0x00,
    0xED, 16, 0xFF, 0xFF, 0xFF, 0xBA, 0x0A, 0xBF, 0x45, 0xFF, 0xFF, 0x54, 0xFB, 0xA0, 0xAB, 0xFF, 0xFF, 0xFF,
    0xEF, 6, 0x10, 0x0D, 0x04, 0x08, 0x3F, 0x1F,
    0xFF, 5, 0x77, 0x01, 0x00, 0x00, 0x13,
    0xEF, 1, 0x08,
    0xFF, 5, 0x77, 0x01, 0x00, 0x00, 0x00,
    0x36, 1, 0x08,
    0x3A, 1, 0x60,
};

static i2c_master_dev_handle_t expander;
static esp_lcd_panel_handle_t panel;
static uint16_t *pages[2];
static int hidden = 1; // the page that is not on the glass
static SemaphoreHandle_t changed;
static volatile bool pushed;

// A pin of the PCF8574 is let go by writing 1, and can be read then: the push of the ring always is.
static void expander_hold_low(uint8_t pins)
{
    const uint8_t levels = (uint8_t)~pins;
    ESP_ERROR_CHECK(i2c_master_transmit(expander, &levels, 1, 100));
}

// The PCF8574 goes at 100 kHz at most, too slow for the timer that watches the contacts of the ring: it is read from here.
static void watch_push(void *unused)
{
    (void)unused;
    while (true) {
        uint8_t levels;
        if (i2c_master_receive(expander, &levels, 1, 20) == ESP_OK) pushed = !(levels & 1 << EXP_ENC_PUSH);
        vTaskDelay(pdMS_TO_TICKS(5));
    }
}

bool rotary21_pushed(void) { return pushed; }

// The ST7701 takes its settings nine bits at a time: first whether it is a value or a command.
static void tell(bool value, uint8_t byte)
{
    gpio_set_level(PIN_LCD_CS, 0);
    for (int bits = value << 8 | byte, i = 8; i >= 0; --i) {
        gpio_set_level(PIN_LCD_SCK, 0);
        gpio_set_level(PIN_LCD_MOSI, bits >> i & 1);
        esp_rom_delay_us(1);
        gpio_set_level(PIN_LCD_SCK, 1);
        esp_rom_delay_us(1);
    }
    gpio_set_level(PIN_LCD_CS, 1);
}

static bool page_changed(esp_lcd_panel_handle_t p, const esp_lcd_rgb_panel_event_data_t *event, void *user)
{
    (void)p, (void)event, (void)user;
    BaseType_t woken = pdFALSE;
    xSemaphoreGiveFromISR(changed, &woken);
    return woken == pdTRUE;
}

static void wake(void)
{
    const i2c_master_bus_config_t wires = {
        .i2c_port = I2C_NUM_0, .sda_io_num = PIN_SDA, .scl_io_num = PIN_SCL, .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7, .flags.enable_internal_pullup = true,
    };
    i2c_master_bus_handle_t bus;
    ESP_ERROR_CHECK(i2c_new_master_bus(&wires, &bus));
    const i2c_device_config_t chip = { .dev_addr_length = I2C_ADDR_BIT_LEN_7, .device_address = EXPANDER, .scl_speed_hz = 100000 };
    ESP_ERROR_CHECK(i2c_master_bus_add_device(bus, &chip, &expander));
    // Everything let go is how the chip starts: the power of the display is on. The times are the maker's.
    expander_hold_low(1 << EXP_LCD_RESET | 1 << EXP_TOUCH_RESET);
    vTaskDelay(pdMS_TO_TICKS(120));
    expander_hold_low(0);
    vTaskDelay(pdMS_TO_TICKS(120));

    gpio_set_level(PIN_LCD_CS, 1);
    const gpio_config_t out = { .pin_bit_mask = 1ULL << PIN_LCD_CS | 1ULL << PIN_LCD_SCK | 1ULL << PIN_LCD_MOSI | 1ULL << PIN_LCD_LIGHT,
                                .mode = GPIO_MODE_OUTPUT };
    ESP_ERROR_CHECK(gpio_config(&out));
    for (size_t i = 0; i < sizeof settings; i += 2 + settings[i + 1]) {
        tell(false, settings[i]);
        for (int k = 0; k < settings[i + 1]; ++k) tell(true, settings[i + 2 + k]);
    }
    enum { SLEEP_OUT = 0x11, DISPLAY_ON = 0x29 };
    tell(false, SLEEP_OUT);
    vTaskDelay(pdMS_TO_TICKS(120));
    tell(false, DISPLAY_ON);
}

void rotary21_open(void)
{
    gpio_set_direction(PIN_LCD_LIGHT, GPIO_MODE_OUTPUT);
    gpio_set_level(PIN_LCD_LIGHT, 0);
    wake();
    changed = xSemaphoreCreateBinary();
    const esp_lcd_rgb_panel_config_t c = {
        .clk_src = LCD_CLK_SRC_DEFAULT,
        .timings = {
            .pclk_hz = 12 * 1000 * 1000, .h_res = FACE_WIDTH, .v_res = FACE_HEIGHT,
            .hsync_front_porch = 10, .hsync_pulse_width = 4, .hsync_back_porch = 20,
            .vsync_front_porch = 10, .vsync_pulse_width = 4, .vsync_back_porch = 20,
        },
        .data_width = 16, .bits_per_pixel = 16, .num_fbs = 2,
        // The picture goes through the chip's own memory: PSRAM alone is late now and then, and the picture jumps.
        .bounce_buffer_size_px = FACE_WIDTH * 20,
        .hsync_gpio_num = PIN_LCD_HSYNC, .vsync_gpio_num = PIN_LCD_VSYNC, .de_gpio_num = PIN_LCD_DE, .pclk_gpio_num = PIN_LCD_PCLK,
        .disp_gpio_num = -1, .data_gpio_nums = PIN_LCD_DATA, .flags.fb_in_psram = true,
    };
    ESP_ERROR_CHECK(esp_lcd_new_rgb_panel(&c, &panel));
    const esp_lcd_rgb_panel_event_callbacks_t hear = { .on_frame_buf_complete = page_changed };
    ESP_ERROR_CHECK(esp_lcd_rgb_panel_register_event_callbacks(panel, &hear, NULL));
    ESP_ERROR_CHECK(esp_lcd_rgb_panel_get_frame_buffer(panel, 2, (void **)&pages[0], (void **)&pages[1]));
    ESP_ERROR_CHECK(esp_lcd_panel_reset(panel));
    ESP_ERROR_CHECK(esp_lcd_panel_init(panel));
    xTaskCreate(watch_push, "push", 2560, NULL, 5, NULL);
}

uint16_t *rotary21_page(void) { return pages[hidden]; }

void rotary21_show(void)
{
    static bool shown;
    ESP_ERROR_CHECK(esp_lcd_panel_draw_bitmap(panel, 0, 0, FACE_WIDTH, FACE_HEIGHT, pages[hidden]));
    // From the end of this frame the other page is free. An end already told may be of before.
    xSemaphoreTake(changed, 0);
    xSemaphoreTake(changed, pdMS_TO_TICKS(100));
    hidden = !hidden;
    // The light after the first picture: before it there is only noise.
    if (!shown) gpio_set_level(PIN_LCD_LIGHT, 1);
    shown = true;
}
