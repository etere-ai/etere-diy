#include "face.h"
#include "glyphs.h"
#include "menu.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

#define RGB(r, g, b) ((uint16_t)(((r) & 0xf8) << 8 | ((g) & 0xfc) << 3 | (b) >> 3))

static const uint16_t glass = RGB(14, 10, 6), amber = RGB(255, 176, 64), dim = RGB(158, 104, 40), ghost = RGB(38, 26, 14),
                      hot = RGB(255, 92, 48);

#if CONFIG_ETERE_ROTARY
enum { FIGURES_TOP = 92, NAME_TOP = 144, NOTICE_TOP = 76, WIDE = SMALL_FIGURE_WIDTH, HIGH = SMALL_FIGURE_HEIGHT, POINT = 6, UNDER = 15 };
#define FIGURE small_figure
#else
enum { WIDE = FIGURE_WIDTH, HIGH = FIGURE_HEIGHT, POINT = 9, UNDER = 19 };
#define FIGURE figure
#if CONFIG_ETERE_EMBED
enum { FIGURES_TOP = 30, NAME_TOP = 91, METER_TOP = 146, NOTICE_TOP = 44 };
#else
enum { FIGURES_TOP = 42, NAME_TOP = 110, METER_TOP = 164, NOTICE_TOP = 78 };
#endif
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

static void stamp(const uint8_t *bits, int x, int y, int w, int h, uint16_t ink)
{
    for (int i = 0; i < w * h; ++i) {
        const int a = i % 2 ? bits[i / 2] & 15 : bits[i / 2] >> 4;
        const int px = x + i % w, py = y + i / w;
        if (!a || px < 0 || px >= FACE_WIDTH || py < 0 || py >= FACE_HEIGHT) continue;
        uint16_t *p = &page[py * FACE_WIDTH + px];
        *p = mix(*p, ink, a);
    }
}

static void box(int x, int y, int w, int h, uint16_t ink)
{
    for (int py = y; py < y + h; ++py)
        for (int px = x; px < x + w; ++px) page[py * FACE_WIDTH + px] = ink;
}

static int width(const font_t *f, const char *s)
{
    int w = 0;
    for (; *s; ++s) w += f->glyphs[*s - 0x20].width;
    return w;
}

static int text(const font_t *f, int x, int y, const char *s, uint16_t ink)
{
    for (; *s; ++s) {
        const glyph_t g = f->glyphs[*s - 0x20];
        stamp(f->bits + g.at, x, y, g.width, f->height, ink);
        x += g.width;
    }
    return x;
}

static void centred(const font_t *f, int middle, int y, const char *s, uint16_t ink) { text(f, middle - width(f, s) / 2, y, s, ink); }

// Nine figures, 2000.000.00 at most: megahertz, kilohertz, tens of hertz. The unlit ones show through the glass.
static void frequency(const radio_t *r)
{
    enum { FIGURES = 9, TOP = FIGURES_TOP };
    const int left = (FACE_WIDTH - FIGURES * (WIDE + 1) - 2 * POINT) / 2;
    int64_t left_over = r->hz / 10;
    int32_t worth = 10;
    int x = left + FIGURES * (WIDE + 1) + 2 * POINT;
    const bool lit = radio_tunes(r);
    for (int i = 0; i < FIGURES; ++i) {
        if (i == 2 || i == 5) {
            x -= POINT;
            box(x + 1, TOP + HIGH - POINT / 2 - 2, POINT / 2 + 1, POINT / 2 + 1, !lit ? ghost : r->power ? amber : dim);
        }
        x -= WIDE + 1;
        stamp(FIGURE(8), x, TOP, WIDE, HIGH, ghost);
        // Down to 0.000.00 the zeros stay on.
        if (lit && (left_over > 0 || i <= 5)) stamp(FIGURE((int)(left_over % 10)), x, TOP, WIDE, HIGH, r->power ? amber : dim);
        left_over /= 10;
        // The figure the knob moves.
        const int32_t step = radio_step_hz(r);
        if (lit && step >= worth && (i == 5 || step < worth * 10)) box(x + 1, TOP + HIGH + 5, UNDER, 3, hot);
        if (i < 8) worth *= 10;
    }
}

#if CONFIG_ETERE_ROTARY
// The S meter runs round the edge, open at the bottom: S9 at 90 of radio_s_tenths, +60 at 150.
static void ring(const radio_t *r)
{
    enum { BARS = 45, OUTER = 117, INNER = 107 };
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
            page[y * FACE_WIDTH + x] = at > now ? ghost : at > 91 ? hot : amber;
        }
    }
}

// Under the figures, while the knob chooses: the entry in hand, and the ones beside it.
static void menu(const radio_t *r)
{
    const char *const names[] = { "MODE", "SCAN", "NEXT", "SAVE", r->power ? "OFF" : "ON", "FLIP" };
    enum { MIDDLE = FACE_WIDTH / 2, TOP = 146 };
    const int i = r->menu - 1;
    box(MIDDLE - 36, TOP, 72, 34, amber);
    centred(&large_font, MIDDLE, TOP + 3, names[i], glass);
    if (i > 0) centred(&small_font, MIDDLE - 62, TOP + 7, names[i - 1], dim);
    if (i + 1 < MENU_ENTRIES) centred(&small_font, MIDDLE + 62, TOP + 7, names[i + 1], dim);
    for (int k = 0; k < MENU_ENTRIES; ++k) box(MIDDLE - MENU_ENTRIES * 6 + 4 + k * 12, TOP + 46, 5, 5, k == i ? amber : ghost);
}
#else
static void meter(const radio_t *r)
{
    enum { LEFT = 16, TOP = METER_TOP, BARS = 48, PITCH = 6 };
    static const struct { int tenths; const char *name; } marks[] = {
        { 10, "1" }, { 30, "3" }, { 50, "5" }, { 70, "7" }, { 90, "9" }, { 110, "+20" }, { 130, "+40" }, { 150, "+60" } };
    // The scale of radio_s_tenths: S9 at 90, then ten decibels each ten up to +60.
    const int now = radio_s_tenths(r);
    centred(&small_font, LEFT - 4, TOP - 19, "S", dim);
    for (size_t i = 0; i < sizeof marks / sizeof marks[0]; ++i) {
        const int x = LEFT + marks[i].tenths * BARS * PITCH / 150 - PITCH / 2;
        centred(&small_font, x < 302 ? x : 302, TOP - 19, marks[i].name, marks[i].tenths > 90 ? hot : dim);
    }
    for (int i = 0; i < BARS; ++i) {
        const int at = (i + 1) * 150 / BARS;
        box(LEFT + i * PITCH, TOP, PITCH - 2, 14, at > now ? ghost : at > 91 ? hot : amber);
    }
}

#if CONFIG_ETERE_EMBED
// Over the meter, while the knob chooses.
static void menu(const radio_t *r)
{
    static const char *const names[] = { "MODE", "SCAN", "NEXT", "SAVE", "", "FLIP" };
    for (int i = 0; i < MENU_ENTRIES; ++i) {
        const int x = 6 + i * 52;
        const bool on = r->menu == i + 1;
        box(x, 127, 48, 32, on ? amber : dim);
        if (!on) box(x + 1, 128, 46, 30, glass);
        centred(&small_font, x + 24, 133, i + 1 == MENU_POWER ? (r->power ? "OFF" : "ON") : names[i], on ? glass : amber);
    }
}
#else
static void keys(const radio_t *r)
{
    static const char *const names[] = { "POWER", "MODE", "SCAN", "SAVE" };
    for (int i = 0; i < 4; ++i) {
        const int x = 8 + i * 77;
        const bool on = (i == 0 && r->power) || (i == 2 && r->scanning);
        box(x, 206, 73, 26, on ? amber : dim);
        if (!on) box(x + 1, 207, 71, 24, glass);
        centred(&small_font, x + 36, 209, names[i], on ? glass : amber);
    }
}
#endif
#endif

static void notice(const char *head, const char *first, const char *second)
{
    centred(&large_font, FACE_WIDTH / 2, NOTICE_TOP, head, amber);
    centred(&small_font, FACE_WIDTH / 2, NOTICE_TOP + 40, first, dim);
    centred(&small_font, FACE_WIDTH / 2, NOTICE_TOP + 62, second, dim);
}

void face_draw(uint16_t *pixels, const radio_t *r)
{
    page = pixels;
    box(0, 0, FACE_WIDTH, FACE_HEIGHT, glass);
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
    centred(&small_font, FACE_WIDTH / 2, 32, state, r->online && r->power ? amber : dim);
    centred(&large_font, FACE_WIDTH / 2, 56, r->mode, amber);
    if (!r->menu) {
        if (radio_tunes(r)) centred(&small_font, FACE_WIDTH / 2, 168, step, dim);
        const int s = radio_s_tenths(r);
        char level[8];
        snprintf(level, sizeof level, s > 90 ? "S9+%d" : "S%d", s > 90 ? s - 90 : s / 10);
        if (s) centred(&large_font, FACE_WIDTH / 2, 194, level, s > 90 ? hot : amber);
    }
    enum { NAME_WIDTH = 176 };
#else
    text(&large_font, 12, 6, r->mode, amber);
    if (radio_tunes(r)) centred(&small_font, FACE_WIDTH / 2, 10, step, dim);
    text(&small_font, FACE_WIDTH - 12 - width(&small_font, state), 10, state, r->online && r->power ? amber : dim);
    enum { NAME_WIDTH = FACE_WIDTH - 24 };
#endif

    frequency(r);

    char name[sizeof r->receiver + 3];
    strcpy(name, r->receiver);
    for (size_t n = strlen(name); n > 1 && width(&small_font, name) > NAME_WIDTH; --n) strcpy(name + n - 1, "...");
#if CONFIG_ETERE_ROTARY
    if (r->menu) return menu(r);
#endif
    centred(&small_font, FACE_WIDTH / 2, NAME_TOP, name, dim);
#if CONFIG_ETERE_ROTARY
#elif CONFIG_ETERE_EMBED
    if (r->menu) menu(r);
    else meter(r);
#else
    meter(r);
    keys(r);
#endif
}
