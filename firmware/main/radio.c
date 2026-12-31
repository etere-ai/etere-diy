#include "radio.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

static const int32_t steps[] = { 10, 100, 1000, 5000, 10000 };
enum { STEPS = sizeof steps / sizeof steps[0], FIRST_STEP = 2 };

// What Etere.AI can be tuned to.
static const int64_t lowest = 1000, highest = 2000000000;

static const int64_t mac_gone_us = 5000000;
// The display follows the hand; the Mac's answer about a moment ago would pull it back.
static const int64_t hand_us = 700000;

void radio_start(radio_t *r)
{
    memset(r, 0, sizeof *r);
    r->dbm = NO_LEVEL;
    r->step = FIRST_STEP;
}

bool radio_line(radio_t *r, const char *line, int64_t now_us)
{
    if (strcmp(line, "?") == 0) {
        r->mac = true;
        r->heard_us = now_us;
        return true;
    }
    if (strcmp(line, "X") == 0) {
        r->mac = true;
        r->app = r->power = r->online = r->scanning = false;
        r->dbm = NO_LEVEL;
        r->heard_us = now_us;
    } else if (line[0] == 'N' && line[1] == ' ') {
        size_t n = 0;
        for (const char *c = line + 2; *c && n < sizeof r->receiver - 1; ++c) {
            if (*c >= 0x20 && *c < 0x7f) r->receiver[n++] = *c;
        }
        r->receiver[n] = 0;
        r->mac = true;
        r->heard_us = now_us;
    } else if (line[0] == 'S' && line[1] == ' ') {
        int64_t hz;
        char mode[6], level[8];
        int power, online, scan;
        if (sscanf(line + 2, "%" SCNd64 " %5s %7s %d %d %d", &hz, mode, level, &power, &online, &scan) != 6) return false;
        if (hz < 0 || hz > highest) return false;
        int dbm;
        r->dbm = sscanf(level, "%d", &dbm) == 1 ? dbm : NO_LEVEL;
        if (!r->turned_us || now_us - r->turned_us > hand_us) r->hz = hz;
        strcpy(r->mode, mode);
        r->power = power == 1;
        r->online = online == 1;
        r->scanning = scan == 1;
        r->mac = r->app = true;
        r->heard_us = now_us;
    }
    return false;
}

bool radio_tick(radio_t *r, int64_t now_us)
{
    if (!r->mac || now_us - r->heard_us < mac_gone_us) return false;
    r->mac = r->app = r->power = r->online = r->scanning = false;
    r->dbm = NO_LEVEL;
    return true;
}

bool radio_tunes(const radio_t *r) { return r->app && r->hz > 0 && strcmp(r->mode, "NET") != 0; }

int32_t radio_step_hz(const radio_t *r) { return steps[r->step]; }

void radio_next_step(radio_t *r) { r->step = (uint8_t)((r->step + 1) % STEPS); }

void radio_set_step(radio_t *r, int32_t hz)
{
    uint8_t i = STEPS - 1;
    while (i > 0 && steps[i] > hz) --i;
    r->step = i;
}

int32_t radio_turn(radio_t *r, int clicks, int64_t now_us)
{
    if (!clicks || !radio_tunes(r)) return 0;
    const int64_t step = steps[r->step];
    // The first click lands on a round figure, as on a real set: 7074.35 goes to 7075 and not to 7075.35.
    const int64_t rest = r->hz % step;
    int64_t to = r->hz - rest + clicks * step;
    if (rest && clicks < 0) to += step;
    if (to < lowest) to = lowest;
    if (to > highest) to = highest;
    const int32_t moved = (int32_t)(to - r->hz);
    r->hz = to;
    if (moved) r->turned_us = now_us;
    return moved;
}

int radio_s_tenths(const radio_t *r)
{
    if (r->dbm == NO_LEVEL) return 0;
    // S9 is -73 dBm on short wave and -93 above 30 MHz, six decibels to the unit (IARU Region 1, R.1).
    const int over = r->dbm - (r->hz > 30000000 ? -93 : -73);
    const int tenths = over > 0 ? 90 + over : 90 + over * 10 / 6;
    return tenths < 0 ? 0 : tenths > 150 ? 150 : tenths;
}
