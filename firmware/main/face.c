#include "face.h"
#include "glyphs.h"
#include "menu.h"
#include <stdio.h>
#include <string.h>

#define RGB(r, g, b) ((uint16_t)(((r) & 0xf8) << 8 | ((g) & 0xfc) << 3 | (b) >> 3))

static const uint16_t glass = RGB(14, 10, 6), amber = RGB(255, 176, 64), dim = RGB(158, 104, 40), ghost = RGB(38, 26, 14),
                      hot = RGB(255, 92, 48);

#if CONFIG_ETERE_EMBED
enum { FIGURES_TOP = 30, NAME_TOP = 91, METER_TOP = 146, NOTICE_TOP = 44 };
#else
enum { FIGURES_TOP = 42, NAME_TOP = 110, METER_TOP = 164, NOTICE_TOP = 78 };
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
    enum { FIGURES = 9, POINT = 9, TOP = FIGURES_TOP };
    const int left = (FACE_WIDTH - FIGURES * (FIGURE_WIDTH + 1) - 2 * POINT) / 2;
    int64_t left_over = r->hz / 10;
    int32_t worth = 10;
    int x = left + FIGURES * (FIGURE_WIDTH + 1) + 2 * POINT;
    const bool lit = radio_tunes(r);
    for (int i = 0; i < FIGURES; ++i) {
        if (i == 2 || i == 5) {
            x -= POINT;
            box(x + 1, TOP + FIGURE_HEIGHT - 6, 5, 5, !lit ? ghost : r->power ? amber : dim);
        }
        x -= FIGURE_WIDTH + 1;
        stamp(figure(8), x, TOP, FIGURE_WIDTH, FIGURE_HEIGHT, ghost);
        // Down to 0.000.00 the zeros stay on.
        if (lit && (left_over > 0 || i <= 5)) stamp(figure((int)(left_over % 10)), x, TOP, FIGURE_WIDTH, FIGURE_HEIGHT, r->power ? amber : dim);
        left_over /= 10;
        // The figure the knob moves.
        const int32_t step = radio_step_hz(r);
        if (lit && step >= worth && (i == 5 || step < worth * 10)) box(x + 1, TOP + FIGURE_HEIGHT + 5, 19, 3, hot);
        if (i < 8) worth *= 10;
    }
}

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
    if (!r->app) return notice("Etere.AI is not answering", "Open it on the Mac, then switch on", "Settings > Terminal");

    char step[12];
    const int hz = (int)radio_step_hz(r);
    snprintf(step, sizeof step, hz < 1000 ? "%d Hz" : "%d kHz", hz < 1000 ? hz : hz / 1000);
    text(&large_font, 12, 6, r->mode, amber);
    if (radio_tunes(r)) centred(&small_font, FACE_WIDTH / 2, 10, step, dim);
    const char *state = !r->power ? "OFF" : r->scanning ? "SCANNING" : r->online ? "ONLINE" : "CONNECTING";
    text(&small_font, FACE_WIDTH - 12 - width(&small_font, state), 10, state, r->online && r->power ? amber : dim);

    frequency(r);

    char name[sizeof r->receiver + 3];
    strcpy(name, r->receiver);
    for (size_t n = strlen(name); n > 1 && width(&small_font, name) > FACE_WIDTH - 24; --n) strcpy(name + n - 1, "...");
    centred(&small_font, FACE_WIDTH / 2, NAME_TOP, name, dim);
#if CONFIG_ETERE_EMBED
    if (r->menu) menu(r);
    else meter(r);
#else
    meter(r);
    keys(r);
#endif
}
