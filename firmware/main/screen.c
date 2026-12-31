#include "sdkconfig.h"
#include "screen.h"
#include "board.h"
#include "face.h"
#include "esp_err.h"
#include "esp_lcd_panel_ops.h"
#include "nvs.h"
#include "nvs_flash.h"
#include <string.h>
#if CONFIG_ETERE_EMULATED
#include "esp_lcd_qemu_rgb.h"
#else
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_attr.h"
#if CONFIG_ETERE_ROTARY
#include "esp_lcd_gc9a01.h"
#elif CONFIG_ETERE_PAGER
#include "esp_lcd_st7796.h"
#elif CONFIG_ETERE_EMBED || CONFIG_ETERE_ADVANCE
#include "esp_lcd_panel_vendor.h"
#else
#include "esp_lcd_ili9341.h"
#endif
#include "esp_lcd_panel_io.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#endif

// In the chip's own memory: works on every ESP32-S3, with PSRAM or without.
static uint16_t page[FACE_WIDTH * FACE_HEIGHT];
static esp_lcd_panel_handle_t panel;
static uint8_t turned;
static bool again;

#if CONFIG_ETERE_EMULATED

static void open_panel(void)
{
    const esp_lcd_rgb_qemu_config_t c = { .width = FACE_WIDTH, .height = FACE_HEIGHT, .bpp = RGB_QEMU_BPP_16 };
    ESP_ERROR_CHECK(esp_lcd_new_rgb_qemu(&c, &panel));
    ESP_ERROR_CHECK(esp_lcd_panel_reset(panel));
    ESP_ERROR_CHECK(esp_lcd_panel_init(panel));
}

static void push(void)
{
    ESP_ERROR_CHECK(esp_lcd_panel_draw_bitmap(panel, 0, 0, FACE_WIDTH, FACE_HEIGHT, page));
}

#else

#if CONFIG_ETERE_PAGER
enum { STRIP = FACE_HEIGHT / 6 };
#else
enum { STRIP = FACE_HEIGHT / 10 };
#endif
static DMA_ATTR uint16_t strip[FACE_WIDTH * STRIP];
static SemaphoreHandle_t sent;

// The two ways up. The ST7789's glass is mounted the other way across. The GC9A01 has its sources the other way round
// until its register B6 is written, which Espressif's driver does not do: mirrored here instead.
static void face_up(void)
{
#if CONFIG_ETERE_EMBED
    ESP_ERROR_CHECK(esp_lcd_panel_mirror(panel, turned, !turned));
#elif CONFIG_ETERE_ROTARY
    ESP_ERROR_CHECK(esp_lcd_panel_mirror(panel, !turned, turned));
#elif CONFIG_ETERE_PAGER
    ESP_ERROR_CHECK(esp_lcd_panel_mirror(panel, !turned, !turned));
#elif CONFIG_ETERE_ADVANCE
    ESP_ERROR_CHECK(esp_lcd_panel_mirror(panel, turned, !turned));
#else
    ESP_ERROR_CHECK(esp_lcd_panel_mirror(panel, turned, turned));
#endif
}

static bool strip_sent(esp_lcd_panel_io_handle_t io, esp_lcd_panel_io_event_data_t *event, void *user)
{
    (void)io, (void)event, (void)user;
    BaseType_t woken = pdFALSE;
    xSemaphoreGiveFromISR(sent, &woken);
    return woken == pdTRUE;
}

static void open_panel(void)
{
    sent = xSemaphoreCreateBinary();
#ifdef PIN_OTHERS
    static const uint8_t others[] = PIN_OTHERS;
    for (size_t i = 0; i < sizeof others; ++i) {
        ESP_ERROR_CHECK(gpio_set_direction(others[i], GPIO_MODE_OUTPUT));
        ESP_ERROR_CHECK(gpio_set_level(others[i], 1));
    }
#endif
#ifdef PIN_POWER
    ESP_ERROR_CHECK(gpio_set_direction(PIN_POWER, GPIO_MODE_OUTPUT));
    ESP_ERROR_CHECK(gpio_set_level(PIN_POWER, 1));
#ifdef PIN_POWER_2
    ESP_ERROR_CHECK(gpio_set_direction(PIN_POWER_2, GPIO_MODE_OUTPUT));
    ESP_ERROR_CHECK(gpio_set_level(PIN_POWER_2, 1));
#endif
    vTaskDelay(pdMS_TO_TICKS(20));
#endif
    ESP_ERROR_CHECK(gpio_set_direction(PIN_LCD_LIGHT, GPIO_MODE_OUTPUT));
    ESP_ERROR_CHECK(gpio_set_level(PIN_LCD_LIGHT, 0));
    const spi_bus_config_t bus = {
        .sclk_io_num = PIN_LCD_SCK, .mosi_io_num = PIN_LCD_MOSI, .miso_io_num = -1,
        .quadwp_io_num = -1, .quadhd_io_num = -1, .max_transfer_sz = sizeof strip,
    };
    ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO));
#if CONFIG_ETERE_ROTARY || CONFIG_ETERE_PAGER || CONFIG_ETERE_ADVANCE
    enum { CLOCK_MHZ = 40 };
#else
    enum { CLOCK_MHZ = 20 }; // jumper wires on a breadboard do not carry much more
#endif
    const esp_lcd_panel_io_spi_config_t line = {
        .cs_gpio_num = PIN_LCD_CS, .dc_gpio_num = PIN_LCD_DC, .pclk_hz = CLOCK_MHZ * 1000 * 1000, .spi_mode = 0,
        .trans_queue_depth = 4, .lcd_cmd_bits = 8, .lcd_param_bits = 8, .on_color_trans_done = strip_sent,
    };
    esp_lcd_panel_io_handle_t io;
    ESP_ERROR_CHECK(esp_lcd_new_panel_io_spi((esp_lcd_spi_bus_handle_t)SPI2_HOST, &line, &io));
    const esp_lcd_panel_dev_config_t c = {
#if CONFIG_ETERE_EMBED
        .reset_gpio_num = PIN_LCD_RESET, .rgb_ele_order = LCD_RGB_ELEMENT_ORDER_RGB, .bits_per_pixel = 16,
#else
        .reset_gpio_num = PIN_LCD_RESET, .rgb_ele_order = LCD_RGB_ELEMENT_ORDER_BGR, .bits_per_pixel = 16,
#endif
    };
#if CONFIG_ETERE_ROTARY
    ESP_ERROR_CHECK(esp_lcd_new_panel_gc9a01(io, &c, &panel));
#elif CONFIG_ETERE_PAGER
    ESP_ERROR_CHECK(esp_lcd_new_panel_st7796(io, &c, &panel));
#elif CONFIG_ETERE_EMBED || CONFIG_ETERE_ADVANCE
    ESP_ERROR_CHECK(esp_lcd_new_panel_st7789(io, &c, &panel));
#else
    ESP_ERROR_CHECK(esp_lcd_new_panel_ili9341(io, &c, &panel));
#endif
    ESP_ERROR_CHECK(esp_lcd_panel_reset(panel));
    ESP_ERROR_CHECK(esp_lcd_panel_init(panel));
#if !CONFIG_ETERE_ROTARY
    ESP_ERROR_CHECK(esp_lcd_panel_swap_xy(panel, true));
#endif
#if CONFIG_ETERE_EMBED
    // 170 lines in the middle of the 240 the chip can drive.
    ESP_ERROR_CHECK(esp_lcd_panel_set_gap(panel, 0, 35));
#elif CONFIG_ETERE_PAGER
    // 222 lines in the middle of its 320.
    ESP_ERROR_CHECK(esp_lcd_panel_set_gap(panel, 0, 49));
#endif
#if CONFIG_ETERE_ONE_KNOB || CONFIG_ETERE_ADVANCE
    ESP_ERROR_CHECK(esp_lcd_panel_invert_color(panel, true));
#endif
    face_up();
    ESP_ERROR_CHECK(esp_lcd_panel_disp_on_off(panel, true));
}

static void push(void)
{
    static bool shown;
    for (int y = 0; y < FACE_HEIGHT; y += STRIP) {
        // The panel wants the high byte first.
        for (int i = 0; i < FACE_WIDTH * STRIP; ++i) strip[i] = __builtin_bswap16(page[y * FACE_WIDTH + i]);
        ESP_ERROR_CHECK(esp_lcd_panel_draw_bitmap(panel, 0, y, FACE_WIDTH, y + STRIP, strip));
        xSemaphoreTake(sent, pdMS_TO_TICKS(100));
    }
    // The light after the first picture: before it there is only noise.
    if (!shown) gpio_set_level(PIN_LCD_LIGHT, 1);
    shown = true;
}
_Static_assert(FACE_HEIGHT % STRIP == 0, "strips cover the display");

#endif

void screen_start(void)
{
    // A memory it cannot read is an empty one: the display starts the usual way up.
    if (nvs_flash_init() != ESP_OK && nvs_flash_erase() == ESP_OK) nvs_flash_init();
    nvs_handle_t kept;
    if (nvs_open("screen", NVS_READONLY, &kept) == ESP_OK) {
        nvs_get_u8(kept, "turned", &turned);
        nvs_close(kept);
    }
    open_panel();
}

void screen_turn(void)
{
    turned = !turned;
    again = true;
#if !CONFIG_ETERE_EMULATED
    face_up();
#endif
    nvs_handle_t kept;
    if (nvs_open("screen", NVS_READWRITE, &kept) != ESP_OK) return;
    nvs_set_u8(kept, "turned", turned);
    nvs_commit(kept);
    nvs_close(kept);
}

bool screen_turned(void) { return turned; }

void screen_show(const radio_t *r, int64_t now_us)
{
    static radio_t drawn;
    static int64_t drawn_us;
    if (drawn_us && now_us - drawn_us < 40000) return;
    // The clocks inside do not show.
    radio_t now = *r;
    now.heard_us = now.turned_us = now.menu_us = 0;
    if (drawn_us && !again && memcmp(&now, &drawn, sizeof now) == 0) return;
    drawn = now;
    again = false;
    drawn_us = now_us;
    face_draw(page, r);
    push();
}
