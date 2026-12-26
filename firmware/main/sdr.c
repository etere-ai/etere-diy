// Etere SDR: the samples of a quadrature receiver, from an ADC to the Mac. See hardware/sdr.
#include "clock.h"
#include "link.h"
#include "radio.h"
#include "sdkconfig.h"
#include "esp_app_desc.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include <stdio.h>
#include <string.h>

enum { PAIRS = 256, HEAD = 5, FASTEST = 96000, SLOWEST = 48000, LOWEST_HZ = 500000, HIGHEST_HZ = 30000000 };

static uint32_t tuned = 7100000, rate = FASTEST;

#if CONFIG_ETERE_EMULATED

#include <math.h>

// A station on 7100 kHz, amplitude modulated with 1 kHz, for a build with no aerial and no ADC.
static int64_t begun;
static uint64_t made;

static void front_start(void) {}
static void front_tune(void) {}

static void front_rate(void)
{
    begun = esp_timer_get_time();
    made = 0;
}

static bool front_read(int16_t *iq)
{
    while ((uint64_t)(esp_timer_get_time() - begun) * rate / 1000000 < made + PAIRS) vTaskDelay(1);
    static float carrier, voice;
    const float step = 6.2831853f * (float)(7100000 - (int32_t)tuned) / (float)rate;
    const bool heard = fabsf(step) < 3.1f;
    for (int i = 0; i < PAIRS; ++i) {
        const float level = heard ? 8000 * (1 + 0.5f * sinf(voice)) : 0;
        iq[2 * i] = (int16_t)(level * cosf(carrier));
        iq[2 * i + 1] = (int16_t)(level * sinf(carrier));
        carrier = remainderf(carrier + step, 6.2831853f);
        voice = remainderf(voice + 6283.1853f / (float)rate, 6.2831853f);
    }
    made += PAIRS;
    return true;
}

#else

#include "driver/i2c_master.h"
#include "driver/i2s_std.h"

enum { SDA = 1, SCL = 2, BCK = 42, WS = 41, DIN = 40, SI5351 = 0x60 };

static i2c_master_dev_handle_t synth;
static i2s_chan_handle_t adc;
static bool synth_there;

static void put(uint8_t reg, const uint8_t *values, size_t n)
{
    uint8_t out[9] = { reg };
    memcpy(out + 1, values, n);
    if (i2c_master_transmit(synth, out, n + 1, 50) != ESP_OK) synth_there = false;
}

static void put1(uint8_t reg, uint8_t value) { put(reg, &value, 1); }

static void front_tune(void)
{
    static uint16_t divider;
    const clock_plan_t c = clock_for_tuning(tuned);
    put(26, c.pll, 8);
    if (c.divider == divider) return;
    divider = c.divider;
    put(42, c.out, 8);
    put1(177, 0x20); // PLL A only: a reset of B would stop the ADC for a moment
}

static void front_rate(void)
{
    const clock_plan_t c = clock_for_adc(rate);
    put(34, c.pll, 8);
    put(58, c.out, 8);
    put1(177, 0x80);
}

static void front_start(void)
{
    const i2c_master_bus_config_t bus = {
        .i2c_port = -1, .sda_io_num = SDA, .scl_io_num = SCL, .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7, .flags.enable_internal_pullup = true,
    };
    i2c_master_bus_handle_t i2c;
    ESP_ERROR_CHECK(i2c_new_master_bus(&bus, &i2c));
    const i2c_device_config_t chip = { .dev_addr_length = I2C_ADDR_BIT_LEN_7, .device_address = SI5351, .scl_speed_hz = 400000 };
    ESP_ERROR_CHECK(i2c_master_bus_add_device(i2c, &chip, &synth));
    synth_there = i2c_master_probe(i2c, SI5351, 100) == ESP_OK;

    put1(3, 0xff);    // everything off while it is set
    put1(183, 0xd2);  // 10 pF on the crystal, what the common modules want
    put1(149, 0);     // no spread spectrum
    front_rate();
    front_tune();
    put1(16, 0x4f);   // CLK0: PLL A, whole divider, 8 mA
    put1(17, 0x80);   // CLK1 off
    put1(18, 0x6d);   // CLK2: PLL B, whole divider, 4 mA
    put1(3, 0xfa);    // CLK0 and CLK2 out

    // The PCM1808 is the master: its clock comes from the same crystal, and never from this chip.
    const i2s_chan_config_t channel = {
        .id = I2S_NUM_0, .role = I2S_ROLE_SLAVE, .dma_desc_num = 12, .dma_frame_num = PAIRS, .auto_clear = false,
    };
    ESP_ERROR_CHECK(i2s_new_channel(&channel, NULL, &adc));
    const i2s_std_config_t line = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(FASTEST),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO),
        .gpio_cfg = { .mclk = I2S_GPIO_UNUSED, .bclk = BCK, .ws = WS, .dout = I2S_GPIO_UNUSED, .din = DIN },
    };
    ESP_ERROR_CHECK(i2s_channel_init_std_mode(adc, &line));
    ESP_ERROR_CHECK(i2s_channel_enable(adc));
}

static bool front_read(int16_t *iq)
{
    static int32_t wide[2 * PAIRS];
    size_t got;
    if (i2s_channel_read(adc, wide, sizeof wide, &got, 100) != ESP_OK || got != sizeof wide) return false;
    for (int i = 0; i < 2 * PAIRS; ++i) iq[i] = (int16_t)(wide[i] >> 16);
    return true;
}

#endif

static volatile bool wanted;

static void say_rate(void) { link_print("R %lu 16", (unsigned long)rate); }

static void obey(const char *line)
{
    unsigned long hz;
    if (strcmp(line, "?") == 0) {
        link_print("H 1 sdr %s", esp_app_get_description()->version);
        say_rate();
#if !CONFIG_ETERE_EMULATED
        if (!synth_there) link_print("E no Si5351 on the I2C bus");
#endif
    } else if (sscanf(line, "F %lu", &hz) == 1) {
        if (hz < LOWEST_HZ || hz > HIGHEST_HZ) return;
        tuned = hz;
        front_tune();
    } else if (strcmp(line, "I 1") == 0) {
        say_rate();
        wanted = true;
    } else if (strcmp(line, "I 0") == 0) {
        wanted = false;
    }
}

void app_main(void)
{
    static uint8_t frame[HEAD + 4 * PAIRS] = { 0xa5, 0x5a, 0, PAIRS & 0xff, PAIRS >> 8 };
    static int16_t iq[2 * PAIRS];
    char line[LINE_MAX_BYTES + 1];
    link_start();
    front_start();
    front_rate();
    obey("?");
    int sent = 0, lost = 0;
    while (true) {
        if (link_read(line, sizeof line, wanted ? 0 : 10)) obey(line);
        if (!wanted) {
            sent = lost = 0;
            continue;
        }
        if (!front_read(iq)) continue;
        memcpy(frame + HEAD, iq, sizeof iq);
        // The number goes up even when the frame does not leave: that is how the Mac knows of a hole.
        if (link_write(frame, sizeof frame)) ++sent;
        else ++lost;
        ++frame[2];
        // More holes than one in fifty: this cable does not carry 96 kHz.
        if (sent + lost >= 750) {
            if (lost > 15 && rate > SLOWEST) {
                rate = SLOWEST;
                front_rate();
                say_rate();
            }
            sent = lost = 0;
        }
    }
}
