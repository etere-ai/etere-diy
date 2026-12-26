#include "clock.h"

enum { CRYSTAL = 25000000, VCO_TOP = 900000000, PARTS = 1000000 };

static void fill(uint8_t r[8], uint32_t whole, uint32_t part, uint32_t parts)
{
    const uint32_t extra = (uint32_t)((uint64_t)128 * part / parts);
    const uint32_t p1 = 128 * whole + extra - 512, p2 = 128 * part - parts * extra, p3 = parts;
    r[0] = p3 >> 8;
    r[1] = p3;
    r[2] = p1 >> 16 & 3;
    r[3] = p1 >> 8;
    r[4] = p1;
    r[5] = (p3 >> 12 & 0xf0) | (p2 >> 16 & 0x0f);
    r[6] = p2 >> 8;
    r[7] = p2;
}

static clock_plan_t plan(uint32_t out_hz)
{
    clock_plan_t c;
    // The divider is whole and even, which is where this chip jitters least; the PLL makes up the difference.
    c.divider = (uint16_t)(VCO_TOP / out_hz & ~1u);
    c.vco_hz = out_hz * c.divider;
    fill(c.pll, c.vco_hz / CRYSTAL, (uint32_t)((uint64_t)(c.vco_hz % CRYSTAL) * PARTS / CRYSTAL), PARTS);
    fill(c.out, c.divider, 0, 1);
    return c;
}

clock_plan_t clock_for_tuning(uint32_t hz) { return plan(4 * hz); }
clock_plan_t clock_for_adc(uint32_t rate) { return plan(256 * rate); }
