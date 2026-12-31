// The displays that can be wired to the ESP8266 and to the Uno, as their controllers take what comes on the wires.
#include "parts.h"
#include "emu.h"
#include <string.h>

static enum { NOTHING, SSD1306, ILI9341 } part;
static uint16_t glass[240 * 320];
static bool changed;

// ---------------------------------------------------------------- SSD1306, on I2C
static struct {
    int high;
    uint8_t ram[8][128];
    uint8_t mode, column, page, from, to, top, bottom, first, offset, rows;
    bool on, pump, inverted, full, mirrored, down;
    uint8_t order[8]; int got, wants;
    bool data, one, control;                                      // what the control byte before said of the next
} oled;

static int oled_wants(uint8_t c)
{
    switch (c) {
    case 0x20: case 0x23: case 0x81: case 0x8D: case 0xA8: case 0xD3: case 0xD5: case 0xD6: case 0xD9: case 0xDA: case 0xDB: return 1;
    case 0x21: case 0x22: case 0xA3: return 2;
    case 0x29: case 0x2A: return 5;
    case 0x26: case 0x27: return 6;
    default: return 0;
    }
}

static void oled_order(const uint8_t *o)
{
    uint8_t c = o[0];
    if (c < 0x10) oled.column = (oled.column & 0xF0) | c;
    else if (c < 0x20) oled.column = (oled.column & 0x0F) | (c & 7) << 4;
    else if (c >= 0x40 && c < 0x80) oled.first = c & 63;
    else if (c >= 0xB0 && c < 0xB8) oled.page = c & 7;
    else switch (c) {
    case 0x20: oled.mode = o[1] & 3; break;
    case 0x21: oled.from = oled.column = o[1] & 127; oled.to = o[2] & 127; break;
    case 0x22: oled.top = oled.page = o[1] & 7; oled.bottom = o[2] & 7; break;
    case 0x8D: oled.pump = o[1] & 4; break;
    case 0xA0: case 0xA1: oled.mirrored = c & 1; break;
    case 0xA4: case 0xA5: oled.full = c & 1; break;
    case 0xA6: case 0xA7: oled.inverted = c & 1; break;
    case 0xA8: oled.rows = o[1] & 63; break;
    case 0xAE: case 0xAF: oled.on = c & 1; break;
    case 0xC0: case 0xC8: oled.down = c & 8; break;
    case 0xD3: oled.offset = o[1] & 63; break;
    }
    changed = true;
}

static void oled_dots(uint8_t b)
{
    // The segments are mirrored on the way in: what was written before stays where it is.
    oled.ram[oled.page][oled.mirrored ? oled.column : 127 - oled.column] = b;
    changed = true;
    if (oled.mode == 2) { oled.column = (oled.column + 1) & 127; return; }
    if (oled.mode == 1) {
        if (oled.page != oled.bottom) { oled.page = (oled.page + 1) & 7; return; }
        oled.page = oled.top;
        oled.column = oled.column == oled.to ? oled.from : (oled.column + 1) & 127;
        return;
    }
    if (oled.column != oled.to) { oled.column = (oled.column + 1) & 127; return; }
    oled.column = oled.from;
    oled.page = oled.page == oled.bottom ? oled.top : (oled.page + 1) & 7;
}

static void oled_byte(uint8_t b)
{
    if (oled.control) {
        oled.data = b & 0x40;
        oled.one = b & 0x80;
        oled.control = false;
        return;
    }
    oled.control = oled.one;
    if (oled.data) { oled_dots(b); return; }
    if (!oled.got) oled.wants = oled_wants(b);
    oled.order[oled.got++] = b;
    if (oled.got > oled.wants) { oled_order(oled.order); oled.got = 0; }
}

static void oled_draw(void)
{
    // Without the charge pump the module has no voltage for its dots: a sketch that forgets it sees nothing.
    bool lit = oled.on && oled.pump;
    for (int y = 0; y < oled.high; y++) {
        int com = oled.down ? y : oled.high - 1 - y, line = (com + oled.first + oled.offset) & 63;
        for (int x = 0; x < 128; x++) {
            bool dot = oled.full || ((oled.ram[line >> 3][x] >> (line & 7) & 1) != oled.inverted);
            glass[y * 128 + x] = lit && com <= oled.rows && dot ? 0xFFFF : 0;
        }
    }
}

// The bus, for a display that only listens: the ESP8266 has no I2C of its own and moves the two pins one by one.
static struct { int sda, scl, address; bool data, clock, on, greeted, read; int bits; uint8_t shift; } bus;

bool parts_i2c(int address)
{
    if (part != SSD1306 || address != bus.address) return false;
    oled.control = true;
    return true;
}
void parts_i2c_byte(uint8_t b) { oled_byte(b); }

static void bus_moved(bool data, bool clock)
{
    bool rose = clock && !bus.clock, fell = !clock && bus.clock, turned = clock && bus.clock && data != bus.data;
    bus.data = data;
    bus.clock = clock;
    if (turned) {                                                 // START, or STOP
        bus.on = !data;
        bus.greeted = false;
        bus.bits = 0;
    } else if (rose && bus.on) {
        if (bus.bits++ < 8) bus.shift = (uint8_t)(bus.shift << 1 | data);
    } else if (fell && bus.on && bus.bits == 8) {
        if (bus.greeted) { if (!bus.read) oled_byte(bus.shift); }
        else if (!parts_i2c(bus.shift >> 1)) { bus.on = false; return; }
        else { bus.greeted = true; bus.read = bus.shift & 1; }
        if (!bus.read) soc_set_input(bus.sda, 0);                 // acknowledged
    } else if (fell && bus.bits == 9) {
        bus.bits = 0;
        soc_set_input(bus.sda, -1);
    }
}

// ---------------------------------------------------------------- ILI9341, on HSPI
static struct {
    int cs, dc;
    uint16_t ram[240 * 320];
    uint8_t order, axes, depth, given[4], dot[3];
    int got, half;
    uint16_t x, y, left, right, top, bottom;
    bool on, awake, inverted;
} lcd;

static void lcd_reset(void)
{
    int cs = lcd.cs, dc = lcd.dc;
    memset(&lcd, 0, sizeof lcd);
    lcd.cs = cs;
    lcd.dc = dc;
    lcd.right = 239;
    lcd.bottom = 319;
    lcd.depth = 0x66;
}

static void lcd_order(uint8_t c)
{
    lcd.order = c;
    lcd.got = lcd.half = 0;
    switch (c) {
    case 0x01: lcd_reset(); break;
    case 0x10: case 0x11: lcd.awake = c & 1; break;
    case 0x20: case 0x21: lcd.inverted = c & 1; break;
    case 0x28: case 0x29: lcd.on = c & 1; break;
    case 0x2C: lcd.x = lcd.left; lcd.y = lcd.top; return;
    default: return;
    }
    changed = true;
}

static void lcd_dot(uint16_t p)
{
    int column = lcd.axes & 0x20 ? lcd.y : lcd.x, row = lcd.axes & 0x20 ? lcd.x : lcd.y;
    if (column < 240 && row < 320) {
        // The glass is wired from right to left and in blue, green, red: libraries ask for both to be turned.
        if (!(lcd.axes & 0x40)) column = 239 - column;
        if (lcd.axes & 0x80) row = 319 - row;
        if (!(lcd.axes & 0x08)) p = (uint16_t)(p << 11 | (p & 0x07E0) | p >> 11);
        lcd.ram[row * 240 + column] = p;
        changed = true;
    }
    if (lcd.x++ != lcd.right) return;
    lcd.x = lcd.left;
    if (lcd.y++ == lcd.bottom) lcd.y = lcd.top;
}

static void lcd_data(uint8_t b)
{
    if (lcd.order == 0x2C || lcd.order == 0x3C) {
        int wants = (lcd.depth & 7) == 5 ? 2 : 3;
        lcd.dot[lcd.half++] = b;
        if (lcd.half < wants) return;
        lcd.half = 0;
        const uint8_t *d = lcd.dot;
        lcd_dot((uint16_t)(wants == 2 ? d[0] << 8 | d[1] : (d[0] >> 3) << 11 | (d[1] >> 2) << 5 | d[2] >> 3));
        return;
    }
    if (lcd.got == 4) return;
    lcd.given[lcd.got++] = b;
    const uint8_t *g = lcd.given;
    if (lcd.order == 0x36) lcd.axes = b;
    else if (lcd.order == 0x3A) lcd.depth = b;
    else if (lcd.order == 0x2A && lcd.got == 4) { lcd.left = g[0] << 8 | g[1]; lcd.right = g[2] << 8 | g[3]; }
    else if (lcd.order == 0x2B && lcd.got == 4) { lcd.top = g[0] << 8 | g[1]; lcd.bottom = g[2] << 8 | g[3]; }
}

static void lcd_draw(void)
{
    uint16_t with = lcd.inverted ? 0xFFFF : 0;
    for (int i = 0; i < 240 * 320; i++) glass[i] = lcd.on && lcd.awake ? lcd.ram[i] ^ with : 0;
}

// ---------------------------------------------------------------- the wires
bool parts_ssd1306(int sda, int scl, int address, int high)
{
    if (part || sda == scl || (unsigned)sda > 15 || (unsigned)scl > 15) return false;
    part = SSD1306;
    bus.sda = sda;
    bus.scl = scl;
    bus.address = address;
    oled.high = high;
    return true;
}

bool parts_ili9341(int cs, int dc)
{
    if (part || (unsigned)cs > 16 || (unsigned)dc > 16) return false;
    part = ILI9341;
    lcd.cs = cs;
    lcd.dc = dc;
    return true;
}

void parts_power(void)
{
    int high = oled.high;
    memset(&oled, 0, sizeof oled);
    oled.high = high;
    oled.mode = 2;
    oled.to = 127;
    oled.bottom = 7;
    oled.rows = 63;
    bus.data = bus.clock = true;
    lcd_reset();
    changed = true;
}

void parts_pins(uint32_t moved, uint32_t levels)
{
    if (part == SSD1306 && (moved & (1u << bus.sda | 1u << bus.scl))) bus_moved(levels >> bus.sda & 1, levels >> bus.scl & 1);
}

void parts_spi(uint8_t *bytes, int n, uint32_t levels)
{
    if (part == ILI9341 && !(levels >> lcd.cs & 1)) for (int i = 0; i < n; i++) {
        if (levels >> lcd.dc & 1) lcd_data(bytes[i]); else lcd_order(bytes[i]);
    }
    memset(bytes, 0xFF, (size_t)n);                               // nobody answers: MISO stays high
}

const uint16_t *parts_frame(int *wide, int *high)
{
    if (!part || !changed) return NULL;
    changed = false;
    if (part == SSD1306) { oled_draw(); *wide = 128; *high = oled.high; }
    else { lcd_draw(); *wide = 240; *high = 320; }
    return glass;
}
