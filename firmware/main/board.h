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
#elif CONFIG_ETERE_ROTARY_21
// Elecrow CrowPanel 2.1" Rotary: the display takes nearly every pin, so its power, its reset and the push of the ring are on a
// PCF8574. Pins from their schematic V1.0.
#define MODEL "rotary" // one name for the three sizes: the apps know it
#define PIN_ENC_A 4 // B of their schematic: this way up is the clockwise of their factory program
#define PIN_ENC_B 42
#define PIN_KEYS { }
#define PIN_SDA 38
#define PIN_SCL 39
#define EXPANDER 0x21
#define EXP_TOUCH_RESET 0
#define EXP_TOUCH_INT 2
#define EXP_POWER 3
#define EXP_LCD_RESET 4
#define EXP_ENC_PUSH 5
#define PIN_LCD_SCK 2 // its settings; the picture goes by the lines below
#define PIN_LCD_MOSI 1
#define PIN_LCD_CS 16
#define PIN_LCD_DE 40
#define PIN_LCD_VSYNC 7
#define PIN_LCD_HSYNC 15
#define PIN_LCD_PCLK 41
// Blue, green, red. Their factory program changes red and blue over in every pixel: here the wires are, and the pixels stay.
#define PIN_LCD_DATA { 46, 3, 8, 18, 17, 14, 13, 12, 11, 10, 9, 5, 45, 48, 47, 21 }
#define PIN_LCD_LIGHT 6
#define PIN_TXD 43
#define PIN_RXD 44
#elif CONFIG_ETERE_ROTARY
// Elecrow CrowPanel 1.28" Rotary: the knob is the ring round the display. The 1.46" has the same pins.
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
#elif CONFIG_ETERE_PAGER
// LILYGO T-LoRa Pager: the wheel at the side is the knob. Pins from their pins_arduino.h (LilyGoLib, MIT).
#define MODEL "pager"
#define PIN_ENC_A 41 // so that the way their library calls up tunes up
#define PIN_ENC_B 40
#define PIN_ENC_PUSH 7
#define PIN_KEYS { }
#define PIN_LCD_SCK 35
#define PIN_LCD_MOSI 34
#define PIN_LCD_CS 38
#define PIN_LCD_DC 37
#define PIN_LCD_RESET -1 // not wired: the driver resets it with a command
#define PIN_LCD_LIGHT 42
// On the display's bus too: the NFC reader, the LoRa radio and the card, not chosen while these are high.
#define PIN_OTHERS { 39, 36, 21 }
#elif CONFIG_ETERE_ADVANCE
// Elecrow CrowPanel Advance 2.8": no knob, a finger on the glass. Pins from their schematic, V1.2.
#define MODEL "advance"
#define PIN_LCD_SCK 42
#define PIN_LCD_MOSI 39
#define PIN_LCD_CS 40
#define PIN_LCD_DC 41
#define PIN_LCD_RESET -1 // held by a resistor and a capacitor
#define PIN_LCD_LIGHT 38
#define PIN_TOUCH_SDA 15
#define PIN_TOUCH_SCL 16
#define PIN_TOUCH_RESET 48
#define PIN_TXD 43 // the CH340's, on the UART0 socket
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
