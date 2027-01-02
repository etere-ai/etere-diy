#include "face.h"
#include "glyphs.h"
#include "menu.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

#define RGB(r, g, b) ((uint16_t)(((r) & 0xf8) << 8 | ((g) & 0xfc) << 3 | (b) >> 3))

// Etere.AI's main display: a liquid crystal lit from behind. What is off still shows in the glass.
static const uint16_t ink = RGB(29, 18, 6), hot = RGB(172, 30, 18), lit = RGB(255, 196, 104);
enum { FULL = 15, SOFT = 11, GHOST = 2 };

#if CONFIG_ETERE_ROTARY
// One face in three sizes, laid out on the 240 pixels of the 1.28 inch one.
#define SCALED(n) ((n) * FACE_WIDTH / 240)
#if CONFIG_ETERE_ROTARY_21
enum { WIDE = BROAD_FIGURE_WIDTH, HIGH = BROAD_FIGURE_HEIGHT };
#define FIGURE broad_figure
#define WORDS wide_font
#define HEADS huge_font
#elif CONFIG_ETERE_ROTARY_146
enum { WIDE = FIGURE_WIDTH, HIGH = FIGURE_HEIGHT };
#define FIGURE figure
#define WORDS large_font
#define HEADS tall_font
#else
enum { WIDE = SMALL_FIGURE_WIDTH, HIGH = SMALL_FIGURE_HEIGHT };
#define FIGURE small_figure
#endif
enum { FIGURES_TOP = SCALED(88), NAME_TOP = SCALED(142), NOTICE_TOP = SCALED(72), POINT = SCALED(6), UNDER = SCALED(17) };
#elif CONFIG_ETERE_PAGER
enum { FIGURES_TOP = 32, NAME_TOP = 130, METER_TOP = 180, METER_HIGH = 28, NOTICE_TOP = 58, WIDE = WIDE_FIGURE_WIDTH, HIGH = WIDE_FIGURE_HEIGHT, POINT = 14, UNDER = 42 };
#define FIGURE wide_figure
#else
enum { WIDE = FIGURE_WIDTH, HIGH = FIGURE_HEIGHT, POINT = 9, UNDER = 27 };
#define FIGURE figure
#if CONFIG_ETERE_EMBED
enum { FIGURES_TOP = 30, NAME_TOP = 97, METER_TOP = 142, METER_HIGH = 18, NOTICE_TOP = 40 };
#elif CONFIG_ETERE_ADVANCE
enum { FIGURES_TOP = 36, NAME_TOP = 108, METER_TOP = 156, METER_HIGH = 20, NOTICE_TOP = 76 };
#else
enum { FIGURES_TOP = 52, NAME_TOP = 132, METER_TOP = 192, METER_HIGH = 28, NOTICE_TOP = 76 };
#endif
#endif

// The row of keys: under the knob on the boards that have nothing else, always there and to be touched on the Advance.
#define KEY_ROW (CONFIG_ETERE_EMBED || CONFIG_ETERE_PAGER || CONFIG_ETERE_ADVANCE)
#if CONFIG_ETERE_PAGER
enum { KEYS_LEFT = 9, KEYS_TOP = 158, KEY_WIDE = 72, KEY_HIGH = 46, KEY_PITCH = 78 };
#define KEY_FONT HEADS
#elif CONFIG_ETERE_ADVANCE
enum { KEYS_LEFT = 6, KEYS_TOP = 190, KEY_WIDE = 48, KEY_HIGH = 42, KEY_PITCH = 52 };
#elif CONFIG_ETERE_EMBED
enum { KEYS_LEFT = 6, KEYS_TOP = 127, KEY_WIDE = 48, KEY_HIGH = 32, KEY_PITCH = 52 };
#endif
#ifndef SCALED
#define SCALED(n) (n)
#endif
#ifndef WORDS
#define WORDS small_font
#define HEADS large_font
#endif
#ifndef KEY_FONT
#define KEY_FONT WORDS
#endif

static uint16_t *page;

static uint16_t mix(uint16_t under, uint16_t ink, int a)
{
    const int b = 15 - a;
    const int r = ((under >> 11) * b + (ink >> 11) * a + 7) / 15;
    const int g = ((under >> 5 & 63) * b + (ink >> 5 & 63) * a + 7) / 15;
    const int l = ((under & 31) * b + (ink & 31) * a + 7) / 15;
    return (uint16_t)(r << 11 | g << 5 | l);
}

static void stamp(const uint8_t *bits, int x, int y, int w, int h, uint16_t colour, int strength)
{
    for (int i = 0; i < w * h; ++i) {
        const int a = i % 2 ? bits[i / 2] & 15 : bits[i / 2] >> 4;
        const int px = x + i % w, py = y + i / w;
        if (!a || px < 0 || px >= FACE_WIDTH || py < 0 || py >= FACE_HEIGHT) continue;
        uint16_t *p = &page[py * FACE_WIDTH + px];
        *p = mix(*p, colour, a * strength / FULL);
    }
}

static void box(int x, int y, int w, int h, uint16_t colour, int strength)
{
    for (int py = y; py < y + h; ++py)
        for (int px = x; px < x + w; ++px) page[py * FACE_WIDTH + px] = mix(page[py * FACE_WIDTH + px], colour, strength);
}

#if KEY_ROW
static void frame(int x, int y, int w, int h, uint16_t colour, int strength)
{
    box(x, y, w, 1, colour, strength);
    box(x, y + h - 1, w, 1, colour, strength);
    box(x, y + 1, 1, h - 2, colour, strength);
    box(x + w - 1, y + 1, 1, h - 2, colour, strength);
}
#endif

// The lamp behind the glass, brightest up and to the left. Sixteen bits have few ambers: a 4 x 4 pattern hides the steps.
static void lamp(void)
{
    static const uint8_t pattern[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
    enum { X = FACE_WIDTH * 38 / 100, Y = FACE_HEIGHT * 28 / 100, FAR = (FACE_WIDTH - X) * (FACE_WIDTH - X) + (FACE_HEIGHT - Y) * (FACE_HEIGHT - Y) };
    static const int near[3] = { 255, 200, 116 }, mid[3] = { 247, 163, 60 }, far[3] = { 226, 132, 34 };
    for (int y = 0; y < FACE_HEIGHT; ++y) {
        for (int x = 0; x < FACE_WIDTH; ++x) {
            const int d = ((x - X) * (x - X) + (y - Y) * (y - Y)) * 256 / FAR, nudge = pattern[(y & 3) * 4 + (x & 3)];
            int c[3];
            for (int i = 0; i < 3; ++i) {
                const int v = d < 96 ? near[i] + (mid[i] - near[i]) * d / 96 : mid[i] + (far[i] - mid[i]) * (d - 96) / 160;
                c[i] = v + (i == 1 ? nudge / 4 : nudge / 2);
                if (c[i] > 255) c[i] = 255;
            }
            page[y * FACE_WIDTH + x] = RGB(c[0], c[1], c[2]);
        }
    }
}

static int width(const font_t *f, const char *s)
{
    int w = 0;
    for (; *s; ++s) w += f->glyphs[*s - 0x20].width;
    return w;
}

static int text(const font_t *f, int x, int y, const char *s, uint16_t colour, int strength)
{
    for (; *s; ++s) {
        const glyph_t g = f->glyphs[*s - 0x20];
        stamp(f->bits + g.at, x, y, g.width, f->height, colour, strength);
        x += g.width;
    }
    return x;
}

static void centred(const font_t *f, int middle, int y, const char *s, uint16_t colour, int strength)
{
    text(f, middle - width(f, s) / 2, y, s, colour, strength);
}

#if !CONFIG_ETERE_ROTARY
// A word cut out of a dark plate, as the mode on Etere.AI's display.
static int plate(const font_t *f, int x, int y, const char *s)
{
    const int w = width(f, s) + 11;
    box(x, y, w, f->height, ink, FULL);
    text(f, x + 6, y, s, lit, FULL);
    return x + w;
}
#endif

enum { FIGURES = 9, FIGURES_LEFT = (FACE_WIDTH - FIGURES * (WIDE + 1) - 2 * POINT) / 2 };

// Nine figures, 2000.000.00 at most: megahertz, kilohertz, tens of hertz. The unlit ones show through the glass.
static void frequency(const radio_t *r)
{
    enum { TOP = FIGURES_TOP };
    int64_t left_over = r->hz / 10;
    int32_t worth = 10;
    int x = FIGURES_LEFT + FIGURES * (WIDE + 1) + 2 * POINT;
    const bool on = radio_tunes(r);
    const int strength = r->power ? FULL : SOFT / 2;
    for (int i = 0; i < FIGURES; ++i) {
        if (i == 2 || i == 5) {
            x -= POINT;
            box(x + 1, TOP + HIGH - POINT / 2 - 2, POINT / 2 + 1, POINT / 2 + 1, ink, on ? strength : GHOST);
        }
        x -= WIDE + 1;
        stamp(FIGURE(8), x, TOP, WIDE, HIGH, ink, GHOST);
        // Down to 0.000.00 the zeros stay on.
        if (on && (left_over > 0 || i <= 5)) stamp(FIGURE((int)(left_over % 10)), x, TOP, WIDE, HIGH, ink, strength);
        left_over /= 10;
        // The figure the knob moves.
        const int32_t step = radio_step_hz(r);
        if (on && step >= worth && (i == 5 || step < worth * 10)) box(x + 1, TOP + HIGH + SCALED(4), UNDER, SCALED(4), ink, FULL);
        if (i < 8) worth *= 10;
    }
}

#if CONFIG_ETERE_ROTARY
// The S meter runs round the edge, open at the bottom: S9 at 90 of radio_s_tenths, +60 at 150.
static void ring(const radio_t *r)
{
    enum { BARS = 45, OUTER = SCALED(117), INNER = SCALED(107) };
    const int now = radio_s_tenths(r);
    for (int y = 0; y < FACE_HEIGHT; ++y) {
        for (int x = 0; x < FACE_WIDTH; ++x) {
            const int dx = 2 * x - FACE_WIDTH + 1, dy = 2 * y - FACE_HEIGHT + 1, far = dx * dx + dy * dy;
            if (far > 4 * OUTER * OUTER || far < 4 * INNER * INNER) continue;
            // Clockwise from the lower left corner, in bars of six degrees.
            const float turn = fmodf(atan2f((float)dy, (float)dx) * (180 / 3.14159265f) + 225, 360) / 6;
            const int bar = (int)turn;
            if (bar >= BARS || turn - (float)bar > 0.72f) continue;
            const int at = (bar + 1) * 150 / BARS;
            uint16_t *p = &page[y * FACE_WIDTH + x];
            *p = mix(*p, at > 91 ? hot : ink, at > now ? GHOST : FULL);
        }
    }
}

// Under the figures, while the knob chooses: the entry in hand, and the ones beside it.
static void menu(const radio_t *r)
{
    const char *const names[] = { "MODE", "SCAN", "NEXT", "SAVE", r->power ? "OFF" : "ON", "FLIP" };
    enum { MIDDLE = FACE_WIDTH / 2, TOP = SCALED(146) };
    const int i = r->menu - 1;
    box(MIDDLE - SCALED(36), TOP, SCALED(72), SCALED(34), ink, FULL);
    centred(&HEADS, MIDDLE, TOP + SCALED(2), names[i], lit, FULL);
    if (i > 0) centred(&WORDS, MIDDLE - SCALED(62), TOP + SCALED(7), names[i - 1], ink, SOFT);
    if (i + 1 < MENU_ENTRIES) centred(&WORDS, MIDDLE + SCALED(62), TOP + SCALED(7), names[i + 1], ink, SOFT);
    for (int k = 0; k < MENU_ENTRIES; ++k) box(MIDDLE + SCALED(4 - MENU_ENTRIES * 6 + k * 12), TOP + SCALED(46), SCALED(5), SCALED(5), ink, k == i ? FULL : GHOST);
}
#else
static void meter(const radio_t *r)
{
    enum { TOP = METER_TOP, BARS = 48, PITCH = FACE_WIDTH / 50, LEFT = (FACE_WIDTH - BARS * PITCH) / 2 };
    static const struct { int tenths; const char *name; } marks[] = {
        { 10, "1" }, { 30, "3" }, { 50, "5" }, { 70, "7" }, { 90, "9" }, { 110, "+20" }, { 130, "+40" }, { 150, "+60" } };
    // The scale of radio_s_tenths: S9 at 90, then ten decibels each ten up to +60.
    const int now = radio_s_tenths(r);
    centred(&WORDS, LEFT, TOP - 22, "S", ink, FULL);
    for (size_t i = 0; i < sizeof marks / sizeof marks[0]; ++i) {
        const int x = LEFT + marks[i].tenths * BARS * PITCH / 150 - PITCH / 2;
        centred(&WORDS, x < FACE_WIDTH - 24 ? x : FACE_WIDTH - 24, TOP - 22, marks[i].name, marks[i].tenths > 90 ? hot : ink, FULL);
    }
    for (int i = 0; i < BARS; ++i) {
        const int at = (i + 1) * 150 / BARS;
        box(LEFT + i * PITCH, TOP, PITCH - 2, METER_HIGH, at > 91 ? hot : ink, at > now ? GHOST : FULL);
    }
}

#if KEY_ROW
// Over the meter, while the knob chooses; on the Advance under it, and the one under the finger is lit.
static void menu(const radio_t *r)
{
    static const char *const names[] = { "MODE", "SCAN", "NEXT", "SAVE", "", "FLIP" };
    for (int i = 0; i < MENU_ENTRIES; ++i) {
        const int x = KEYS_LEFT + i * KEY_PITCH;
        const bool on = r->menu == i + 1;
        if (on) box(x, KEYS_TOP, KEY_WIDE, KEY_HIGH, ink, FULL);
        else frame(x, KEYS_TOP, KEY_WIDE, KEY_HIGH, ink, SOFT);
        centred(&KEY_FONT, x + KEY_WIDE / 2, KEYS_TOP + (KEY_HIGH - KEY_FONT.height) / 2, i + 1 == MENU_POWER ? (r->power ? "OFF" : "ON") : names[i], on ? lit : ink, FULL);
    }
}
#endif
#endif

static void notice(const char *head, const char *first, const char *second)
{
    centred(&HEADS, FACE_WIDTH / 2, NOTICE_TOP, head, ink, FULL);
    centred(&WORDS, FACE_WIDTH / 2, NOTICE_TOP + SCALED(40), first, ink, SOFT);
    centred(&WORDS, FACE_WIDTH / 2, NOTICE_TOP + SCALED(62), second, ink, SOFT);
}

void face_draw(uint16_t *pixels, const radio_t *r)
{
    page = pixels;
    lamp();
    if (!r->mac) return notice("Waiting for the Mac", "Plug in the cable and run", "etere-diy");
#if CONFIG_ETERE_ROTARY
    const char *const silent = "Etere.AI: no answer";
#else
    const char *const silent = "Etere.AI is not answering";
#endif
    if (!r->app) return notice(silent, "Open it on the Mac, then switch on", "Settings > Terminal");

    char step[12];
    const int hz = (int)radio_step_hz(r);
    snprintf(step, sizeof step, hz < 1000 ? "%d Hz" : "%d kHz", hz < 1000 ? hz : hz / 1000);
    const char *state = !r->power ? "OFF" : r->scanning ? "SCANNING" : r->online ? "ONLINE" : "CONNECTING";
#if CONFIG_ETERE_ROTARY
    ring(r);
    centred(&WORDS, FACE_WIDTH / 2, SCALED(30), state, ink, r->online && r->power ? FULL : SOFT);
    centred(&HEADS, FACE_WIDTH / 2, SCALED(53), r->mode, ink, FULL);
    if (!r->menu) {
        if (radio_tunes(r)) centred(&WORDS, FACE_WIDTH / 2, SCALED(168), step, ink, SOFT);
        const int s = radio_s_tenths(r);
        char level[8];
        snprintf(level, sizeof level, s > 90 ? "S9+%d" : "S%d", s > 90 ? s - 90 : s / 10);
        if (s) centred(&HEADS, FACE_WIDTH / 2, SCALED(192), level, s > 90 ? hot : ink, FULL);
    }
    enum { NAME_WIDTH = SCALED(176) };
#else
    enum { EDGE = 14, HEAD = FIGURES_TOP > 40 ? 12 : 5, NAME_WIDTH = FACE_WIDTH - 2 * EDGE };
    const int after = plate(&WORDS, EDGE, HEAD, r->mode);
    if (radio_tunes(r)) text(&WORDS, after + 14, HEAD, step, ink, FULL);
    text(&WORDS, FACE_WIDTH - EDGE - width(&WORDS, state), HEAD, state, ink, r->online && r->power ? FULL : SOFT);
#endif

    frequency(r);

    char name[sizeof r->receiver + 3];
    strcpy(name, r->receiver);
    for (size_t n = strlen(name); n > 1 && width(&WORDS, name) > NAME_WIDTH; --n) strcpy(name + n - 1, "...");
#if CONFIG_ETERE_ROTARY
    if (r->menu) return menu(r);
#endif
    centred(&WORDS, FACE_WIDTH / 2, NAME_TOP, name, ink, FULL);
#if CONFIG_ETERE_ROTARY
#elif CONFIG_ETERE_ADVANCE
    meter(r);
    menu(r);
#elif KEY_ROW
    if (r->menu) menu(r);
    else meter(r);
#else
    box(EDGE, NAME_TOP - 7, FACE_WIDTH - 2 * EDGE, 1, ink, 5);
    meter(r);
#endif
}

#if CONFIG_ETERE_ADVANCE
uint8_t face_key(int x, int y)
{
    // The gaps belong to the key on their left: a finger is wider than they are.
    const int i = (x - KEYS_LEFT) / KEY_PITCH;
    return y < KEYS_TOP - 4 || x < KEYS_LEFT || i >= MENU_ENTRIES ? MENU_CLOSED : (uint8_t)(i + 1);
}

int32_t face_figure(int x, int y)
{
    if (y < FIGURES_TOP - 6 || y > FIGURES_TOP + HIGH + 10) return 0;
    int32_t worth = 10;
    int left = FIGURES_LEFT + FIGURES * (WIDE + 1) + 2 * POINT;
    if (x >= left) return 0;
    for (int i = 0; i < FIGURES; ++i, worth *= 10) {
        left -= WIDE + 1 + (i == 2 || i == 5 ? POINT : 0);
        if (x >= left) return worth;
        if (i == FIGURES - 1) break;
    }
    return 0;
}
#endif
