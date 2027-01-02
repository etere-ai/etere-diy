#!/usr/bin/env python3
"""Draws the characters of the Dial's display into firmware/main/glyphs.c.

    scripts/glyphs.py BarlowCondensed-Bold.ttf

The words are Barlow Condensed (SIL Open Font License, firmware/main/OFL-BarlowCondensed.txt), as on Etere.AI's panel, the figures of the
frequency are seven segments drawn here. Four bits a pixel, two pixels a byte. Needs Pillow; only for who changes them.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "firmware/main"
W, H, FINE, SLANT = 31, 58, 8, 0.0
SMALL_W, SMALL_H = 20, 37 # for the round display
WIDE_W, WIDE_H = 46, 86    # for the T-LoRa Pager
BROAD_W, BROAD_H = 41, 74  # for the round display of 480
LIT = {0: "abcdef", 1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc", 7: "abc", 8: "abcdefg", 9: "abcdfg"}


def digit(n, size=(W, H)):
    thick, gap, w, h = 6.4, 0.6, 29.0, 56.0
    half, mid = thick / 2, h / 2
    x0, x1 = half, w - half

    def bar(x, y, long, upright):
        a, b = gap, long - gap
        pts = [(a, 0), (a + half, -half), (b - half, -half), (b, 0), (b - half, half), (a + half, half)]
        return [(x + (q if upright else p), y + (p if upright else q)) for p, q in pts]

    across, down = x1 - x0, mid - half
    shapes = {
        "a": bar(x0, half, across, False), "g": bar(x0, mid, across, False), "d": bar(x0, h - half, across, False),
        "f": bar(x0, half, down, True), "b": bar(x1, half, down, True),
        "e": bar(x0, mid, down, True), "c": bar(x1, mid, down, True),
    }
    fine = FINE * max(1, round(size[0] / W))
    im = Image.new("L", (W * fine, H * fine))
    draw = ImageDraw.Draw(im)
    for s in LIT[n]:
        draw.polygon([((x + (h - y) * SLANT + 1) * fine, (y + 1) * fine) for x, y in shapes[s]], fill=255)
    return im.resize(size, Image.LANCZOS)


def packed(im):
    v = [(p * 15 + 127) // 255 for p in im.tobytes()]
    v += [0] * (len(v) % 2)
    return [v[i] << 4 | v[i + 1] for i in range(0, len(v), 2)]


def table(name, data):
    rows = [", ".join(f"0x{b:02x}" for b in data[i:i + 24]) for i in range(0, len(data), 24)]
    return f"static const uint8_t {name}[] = {{\n    " + ",\n    ".join(rows) + "\n};\n"


out = ["// Made by scripts/glyphs.py. Words: Barlow Condensed, SIL Open Font License (OFL-BarlowCondensed.txt).\n#include \"glyphs.h\"\n"]
for size, name in [(17, "small"), (25, "large"), (34, "wide"), (37, "tall"), (50, "huge")]:
    font = ImageFont.truetype(sys.argv[1], size)
    up, down = font.getmetrics()
    data, places = [], []
    for code in range(0x20, 0x7F):
        c = chr(code)
        wide = round(font.getlength(c)) + 1  # a little air between letters
        im = Image.new("L", (max(wide, 1), up + down))
        ImageDraw.Draw(im).text((0, 0), c, font=font, fill=255)
        places.append((len(data), im.width))
        data += packed(im)
    out.append(table(f"{name}_bits", data))
    out.append(f"static const glyph_t {name}_glyphs[] = {{ " + ", ".join(f"{{ {a}, {w} }}" for a, w in places) + " };\n")
    out.append(f"const font_t {name}_font = {{ {name}_bits, {name}_glyphs, {up + down} }};\n")
figures = [packed(digit(n)) for n in range(10)]
out.append(table("figure_bits", [b for f in figures for b in f]))
out.append(f"const uint8_t *figure(int n) {{ return figure_bits + n * {len(figures[0])}; }}\n")
for name, size in [("small", (SMALL_W, SMALL_H)), ("wide", (WIDE_W, WIDE_H)), ("broad", (BROAD_W, BROAD_H))]:
    figures = [packed(digit(n, size)) for n in range(10)]
    out.append(table(f"{name}_figure_bits", [b for f in figures for b in f]))
    out.append(f"const uint8_t *{name}_figure(int n) {{ return {name}_figure_bits + n * {len(figures[0])}; }}\n")
(OUT / "glyphs.c").write_text("\n".join(out))
(OUT / "glyphs.h").write_text(f"""// The characters of the display, four bits a pixel. Made by scripts/glyphs.py.
#pragma once
#include <stdint.h>

#define FIGURE_WIDTH {W}
#define FIGURE_HEIGHT {H}
#define SMALL_FIGURE_WIDTH {SMALL_W}
#define SMALL_FIGURE_HEIGHT {SMALL_H}
#define WIDE_FIGURE_WIDTH {WIDE_W}
#define WIDE_FIGURE_HEIGHT {WIDE_H}
#define BROAD_FIGURE_WIDTH {BROAD_W}
#define BROAD_FIGURE_HEIGHT {BROAD_H}

typedef struct {{ uint32_t at; uint8_t width; }} glyph_t;
typedef struct {{ const uint8_t *bits; const glyph_t *glyphs; uint8_t height; }} font_t; // from space to ~

extern const font_t small_font, large_font, wide_font, tall_font, huge_font;
const uint8_t *figure(int n), *small_figure(int n), *wide_figure(int n), *broad_figure(int n);
""")
