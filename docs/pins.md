# Pins

One table for every build. A change here is a change in `firmware/main/board.h` and in the schematics.

## Knob: ESP32-C3 SuperMini

| Pin | Goes to |
|---|---|
| GPIO3 | Encoder A |
| GPIO4 | Encoder B |
| GPIO5 | Encoder push |
| GPIO6 | Key 1 |
| GPIO7 | Key 2 |
| GPIO8 | The board's own blue LED, lit when low |

GPIO2, 8 and 9 decide how the chip starts: nothing outside the board is wired to them.

## Dial: ESP32-S3-DevKitC-1

| Pin | Goes to |
|---|---|
| GPIO12 | Display SCK |
| GPIO11 | Display MOSI (SDI) |
| GPIO10 | Display CS |
| GPIO9 | Display DC (RS) |
| GPIO14 | Display RESET |
| GPIO13 | Display LED |
| GPIO4, 5, 6 | Encoder A, B, push |
| GPIO7, 15, 16, 17 | Keys 1 to 4 |

## Dial on a LILYGO T-Embed

Wired by the maker, first T-Embed only (not the CC1101 one).

| Pin | Goes to |
|---|---|
| GPIO46 | Power of the display, on when high |
| GPIO12, 11 | Display SCK, MOSI |
| GPIO10, 13, 9 | Display CS, DC, RESET |
| GPIO15 | Display light |
| GPIO2, 1, 0 | Encoder A, B, push |

## Dial on an Elecrow CrowPanel 1.28 inch Rotary

Wired by the maker.

| Pin | Goes to |
|---|---|
| GPIO1 | Power of the display, on when high |
| GPIO2 | Power of the I2C and serial sockets, kept on as the maker does |
| GPIO10, 11 | Display SCK, MOSI |
| GPIO9, 3, 14 | Display CS, DC, RESET |
| GPIO46 | Display light |
| GPIO45, 42, 41 | Encoder A, B, push |
| GPIO19, 20 | USB, on the 4-pin and the 12-pin socket |
| GPIO43, 44 | Serial, 115200, on its own socket and on the 12-pin one |

Not used: the touch panel (GPIO5, 6, 7, 13), the five coloured LEDs (GPIO48).

## Notes on the DevKitC-1

Keys and encoder close to GND, with the chip's own pull-ups. Free: GPIO1, 2, 8, 18, 21, 39 to 42.
The SDR build takes GPIO1, 2 (I2C) and 40, 41, 42 (I2S).
Not to be used: 0, 3, 45, 46 (start-up), 19, 20 (USB), 26 to 37 (flash and PSRAM), 43, 44 (serial), 38 and 48 (the RGB LED: 38 on board v1.1,
48 on v1.0), 47 (1.8 V on some modules).
