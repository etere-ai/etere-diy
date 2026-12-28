// Where everything is wired. The same table is in docs/pins.md and in the schematics.
#pragma once
#include "sdkconfig.h"

#if CONFIG_ETERE_EMBED
// LILYGO T-Embed: everything is on the board already. One key, under the knob: the rest is in menu.h.
#define MODEL "embed"
#define PIN_POWER 46 // feeds the display
#define PIN_ENC_A 2
#define PIN_ENC_B 1
#define PIN_ENC_PUSH 0
#define PIN_KEYS { }
#define PIN_LCD_SCK 12
#define PIN_LCD_MOSI 11
#define PIN_LCD_CS 10
#define PIN_LCD_DC 13
#define PIN_LCD_RESET 9
#define PIN_LCD_LIGHT 15
#elif CONFIG_ETERE_ROTARY
// Elecrow CrowPanel 1.28" Rotary: the knob is the ring round the display.
#define MODEL "rotary"
#define PIN_POWER 1   // feeds the display
#define PIN_POWER_2 2 // the maker keeps this one on too
#define PIN_ENC_A 45
#define PIN_ENC_B 42
#define PIN_ENC_PUSH 41
#define PIN_KEYS { }
#define PIN_LCD_SCK 10
#define PIN_LCD_MOSI 11
#define PIN_LCD_CS 9
#define PIN_LCD_DC 3
#define PIN_LCD_RESET 14
#define PIN_LCD_LIGHT 46
#define PIN_TXD 43 // the serial line on the programming socket
#define PIN_RXD 44
#elif CONFIG_ETERE_DIAL
#define MODEL "dial"
#define PIN_ENC_A 4
#define PIN_ENC_B 5
#define PIN_ENC_PUSH 6
#define PIN_KEYS { 7, 15, 16, 17 }
#define PIN_LCD_SCK 12
#define PIN_LCD_MOSI 11
#define PIN_LCD_CS 10
#define PIN_LCD_DC 9
#define PIN_LCD_RESET 14
#define PIN_LCD_LIGHT 13
#else
#define MODEL "knob"
#define PIN_ENC_A 3
#define PIN_ENC_B 4
#define PIN_ENC_PUSH 5
#define PIN_KEYS { 6, 7 }
#define PIN_LED 8 // lit when low
#endif
