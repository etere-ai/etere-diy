#include "knob.h"

int encoder_read(encoder_t *e, bool a, bool b)
{
    // Quarter turns between one pair of levels and the next. Zero where both changed: one was missed, and
    // which way it went is anybody's guess.
    static const int8_t moves[16] = { 0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0 };
    const uint8_t now = (uint8_t)(a << 1 | b);
    if (!e->started) {
        e->started = true;
        e->last = now;
        return 0;
    }
    e->quarter += moves[e->last << 2 | now];
    e->last = now;
    // An EC11 rests with both contacts open. Counting only there swallows the bounce in between.
    if (now != 3 && !(e->halves && now == 0)) return 0;
    const int click = e->quarter >= 2 ? 1 : e->quarter <= -2 ? -1 : 0;
    e->quarter = 0;
    return click;
}

press_t key_read(key_state_t *k, bool closed)
{
    enum { BOUNCE_MS = 15, LONG_MS = 600 };
    if (closed == k->down) {
        k->steady_ms = 0;
    } else if (++k->steady_ms >= BOUNCE_MS) {
        k->steady_ms = 0;
        k->down = closed;
        if (closed) {
            k->held_ms = 0;
            k->told = false;
        } else if (!k->told) {
            return PRESS_SHORT;
        }
    }
    if (k->down && !k->told && ++k->held_ms >= LONG_MS) {
        k->told = true;
        return PRESS_LONG;
    }
    return PRESS_NONE;
}

int spin_gain(spin_t *s, int64_t now_us)
{
    const int64_t gap = now_us - s->last_us;
    s->last_us = now_us;
    if (gap <= 0 || gap > 200000) {
        s->speed = 0;
        return 1;
    }
    // Clicks a second, smoothed. A hand reaches about a hundred.
    s->speed += (1e6f / (float)gap - s->speed) * 0.3f;
    if (s->speed < 18) return 1;
    const int gain = (int)(s->speed / 9);
    return gain > 10 ? 10 : gain;
}
