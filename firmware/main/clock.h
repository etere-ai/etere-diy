// The Si5351 of the SDR: from a frequency to what is written in its registers. No hardware in here.
// Skyworks AN619, "Manually Generating an Si5351 Register Map".
#pragma once
#include <stdint.h>

typedef struct {
    uint32_t vco_hz;     // the PLL's, for the tests
    uint16_t divider;    // from the PLL to the output, even
    uint8_t pll[8], out[8];
} clock_plan_t;

// 500 kHz to 30 MHz: CLK0 runs four times as fast, the 74LVC74 divides it into the two phases.
clock_plan_t clock_for_tuning(uint32_t hz);
// 256 times the ADC's sampling rate, 48000 or 96000.
clock_plan_t clock_for_adc(uint32_t rate);
