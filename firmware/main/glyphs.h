// The characters of the display, four bits a pixel. Made by scripts/glyphs.py.
#pragma once
#include <stdint.h>

#define FIGURE_WIDTH 31
#define FIGURE_HEIGHT 58
#define SMALL_FIGURE_WIDTH 20
#define SMALL_FIGURE_HEIGHT 37
#define WIDE_FIGURE_WIDTH 46
#define WIDE_FIGURE_HEIGHT 86

typedef struct { uint16_t at; uint8_t width; } glyph_t;
typedef struct { const uint8_t *bits; const glyph_t *glyphs; uint8_t height; } font_t; // from space to ~

extern const font_t small_font, large_font;
const uint8_t *figure(int n), *small_figure(int n), *wide_figure(int n);
