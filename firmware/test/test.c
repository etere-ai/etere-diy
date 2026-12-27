// The parts without hardware, run on a computer: scripts/test.sh.
#include "../main/clock.h"
#include "../main/knob.h"
#include "../main/menu.h"
#include "../main/radio.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static int turn(encoder_t *e, int way, bool bounce)
{
    static const uint8_t cw[] = { 1, 0, 2, 3 }; // A leads
    int clicks = 0;
    for (int i = 0; i < 4; ++i) {
        const uint8_t to = way > 0 ? cw[i] : (uint8_t[]){ 2, 0, 1, 3 }[i];
        const uint8_t from = e->last;
        if (bounce) for (int n = 0; n < 5; ++n) {
            clicks += encoder_read(e, to >> 1, to & 1);
            clicks += encoder_read(e, from >> 1, from & 1);
        }
        clicks += encoder_read(e, to >> 1, to & 1);
    }
    return clicks;
}

static void contacts(void)
{
    encoder_t e = { 0 };
    encoder_read(&e, 1, 1);
    for (int i = 0; i < 20; ++i) assert(turn(&e, 1, i % 2) == 1);
    for (int i = 0; i < 20; ++i) assert(turn(&e, -1, i % 2) == -1);
    // Half way and back is no click.
    assert(encoder_read(&e, 0, 1) == 0 && encoder_read(&e, 1, 1) == 0);

    // The T-Embed's clicks twice as often, the same way, and the bounce adds none.
    encoder_t h = { .halves = true };
    encoder_read(&h, 1, 1);
    for (int i = 0; i < 20; ++i) assert(turn(&h, 1, i % 2) == 2);
    for (int i = 0; i < 20; ++i) assert(turn(&h, -1, i % 2) == -2);
    assert(encoder_read(&h, 0, 1) == 0 && encoder_read(&h, 0, 0) == 1);
    assert(encoder_read(&h, 0, 1) == 0 && encoder_read(&h, 1, 1) == -1);

    key_state_t k = { 0 };
    int shorts = 0, longs = 0;
    for (int ms = 0; ms < 100; ++ms) { press_t p = key_read(&k, ms > 5 ? true : ms % 2); shorts += p == PRESS_SHORT; longs += p == PRESS_LONG; }
    for (int ms = 0; ms < 50; ++ms) { press_t p = key_read(&k, false); shorts += p == PRESS_SHORT; longs += p == PRESS_LONG; }
    assert(shorts == 1 && longs == 0);
    for (int ms = 0; ms < 2000; ++ms) { press_t p = key_read(&k, true); shorts += p == PRESS_SHORT; longs += p == PRESS_LONG; }
    for (int ms = 0; ms < 50; ++ms) { press_t p = key_read(&k, false); shorts += p == PRESS_SHORT; longs += p == PRESS_LONG; }
    assert(shorts == 1 && longs == 1);

    spin_t s = { 0 };
    int64_t t = 1000000;
    for (int i = 0; i < 20; ++i) assert(spin_gain(&s, t += 100000) == 1);
    int fast = 1;
    for (int i = 0; i < 20; ++i) fast = spin_gain(&s, t += 10000);
    assert(fast == 10);
    assert(spin_gain(&s, t += 300000) == 1);
}

static void lines(void)
{
    radio_t r;
    radio_start(&r);
    int64_t t = 1000000;
    assert(radio_turn(&r, 1, t) == 0); // nothing to tune yet
    assert(radio_line(&r, "?", t));
    assert(!radio_line(&r, "S 7074350 USB -81 1 1 0", t));
    assert(r.app && r.hz == 7074350 && r.dbm == -81 && r.power && r.online && !r.scanning && !strcmp(r.mode, "USB"));
    // Round figures both ways.
    assert(radio_turn(&r, 1, t) == 650 && r.hz == 7075000);
    r.hz = 7074350;
    assert(radio_turn(&r, -1, t) == -350 && r.hz == 7074000);
    assert(radio_turn(&r, -3, t) == -3000);
    // The Mac still telling where it was does not pull the hand back; later it counts again.
    radio_line(&r, "S 7074350 USB - 1 1 0", t + 100000);
    assert(r.hz == 7071000 && r.dbm == NO_LEVEL && radio_s_tenths(&r) == 0);
    radio_line(&r, "S 7071000 USB -73 1 1 1", t + 900000);
    assert(r.hz == 7071000 && r.scanning && radio_s_tenths(&r) == 90);
    radio_line(&r, "S 7071000 USB -53 1 1 1", t + 900000);
    assert(radio_s_tenths(&r) == 110);
    radio_line(&r, "S 145500000 FM -93 1 1 0", t + 1900000);
    assert(radio_s_tenths(&r) == 90);
    // Nonsense changes nothing.
    const radio_t was = r;
    const char *bad[] = { "S", "S ", "S x USB -81 1 1 0", "S 7074000", "S -5 USB -81 1 1 0", "S 99999999999999 USB - 1 1 0", "Q 1", "", " ", "S 1 VERYLONGMODE - 1 1 0" };
    for (size_t i = 0; i < sizeof bad / sizeof bad[0]; ++i) {
        assert(!radio_line(&r, bad[i], t + 1900000));
        assert(!memcmp(&was, &r, sizeof r));
    }
    radio_line(&r, "N Tijarafe \xc3\xa8 0123456789012345678901234567890123456789012345678901234567890123456789", t + 1900000);
    assert(strlen(r.receiver) == sizeof r.receiver - 1);
    // A network has no dial.
    radio_line(&r, "S 7071000 NET - 1 1 0", t + 1900000);
    assert(radio_turn(&r, 1, t + 1900000) == 0);
    // Edges.
    radio_line(&r, "S 1500 AM - 1 1 0", t + 3000000);
    assert(r.hz == 1500);
    radio_turn(&r, -10, t + 3000000);
    assert(r.hz == 1000);
    assert(!radio_tick(&r, t + 7000000) && radio_tick(&r, t + 8100000) && !r.app && !radio_tick(&r, t + 8200000));
    radio_line(&r, "X", t + 9000000);
    assert(r.mac && !r.app);
}

static void menus(void)
{
    radio_t r;
    radio_start(&r);
    int64_t t = 1000000;
    radio_line(&r, "S 7074000 USB -81 1 1 0", t);
    menu_open(&r, t);
    assert(r.menu == MENU_MODE);
    // MODE stays, the others close, and the ends hold.
    assert(menu_push(&r, t) == MENU_MODE && r.menu == MENU_MODE);
    menu_turn(&r, -5, t);
    assert(r.menu == MENU_MODE);
    menu_turn(&r, 1, t);
    assert(menu_push(&r, t) == MENU_SCAN && r.menu == MENU_CLOSED);
    menu_open(&r, t);
    menu_turn(&r, 50, t);
    assert(r.menu == MENU_FLIP);
    menu_tick(&r, t + 5000000);
    assert(r.menu == MENU_FLIP);
    menu_tick(&r, t + 7000000);
    assert(r.menu == MENU_CLOSED);
    // Off: the first thing offered is to switch it on. Etere.AI gone: nothing to choose.
    radio_line(&r, "S 7074000 USB - 0 0 0", t);
    menu_open(&r, t);
    assert(r.menu == MENU_POWER);
    radio_line(&r, "X", t);
    menu_tick(&r, t);
    assert(r.menu == MENU_CLOSED);
}

// The registers read back the way the chip does (AN619): what comes out, in hertz.
static double hertz(const clock_plan_t *c)
{
    double ratio[2];
    const uint8_t *r = c->pll;
    for (int i = 0; i < 2; ++i, r = c->out) {
        const double p3 = (r[5] >> 4) << 16 | r[0] << 8 | r[1], p1 = (r[2] & 3) << 16 | r[3] << 8 | r[4], p2 = (r[5] & 15) << 16 | r[6] << 8 | r[7];
        ratio[i] = (p1 + p2 / p3 + 512) / 128;
    }
    return 25e6 * ratio[0] / ratio[1];
}

static void synthesizer(void)
{
    for (uint32_t hz = 500000; hz <= 30000000; hz += 1237) {
        const clock_plan_t c = clock_for_tuning(hz);
        assert(c.vco_hz >= 600000000 && c.vco_hz <= 900000000 && c.divider % 2 == 0 && c.divider >= 6 && c.divider <= 900);
        const double off = hertz(&c) / 4 - hz;
        assert(off < 0.01 && off > -1.1);
    }
    const clock_plan_t fast = clock_for_adc(96000), slow = clock_for_adc(48000);
    assert(hertz(&fast) > 24575999.9 && hertz(&fast) < 24576000.1 && hertz(&slow) > 12287999.9 && hertz(&slow) < 12288000.1);
}

int main(void)
{
    synthesizer();
    contacts();
    lines();
    menus();
    puts("firmware logic: ok");
}
