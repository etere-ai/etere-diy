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

## D1 mini and Uno

An SSD1306 display on I2C and a KY-040 encoder module, on a breadboard: [the D1 mini](../hardware/d1mini), [the Uno](../hardware/uno).

| | D1 mini, ESP8266 | Uno, ATmega328P |
|---|---|---|
| Display SCL | D1, GPIO5 | A5 |
| Display SDA | D2, GPIO4 | A4 |
| Encoder A, B, push | D5, D6, D7: GPIO14, 12, 13 | 2, 3, 4 |
| LED of the board | D4, GPIO2, lit when low | 13 |

The five boards below are wired by their makers: nothing to solder. Their tables and drawings come out of `hardware/boards.json` with
`hardware/pinout.py`, which stops if a pin is not the one in `firmware/main/board.h`.

## LILYGO T-Embed

![LILYGO T-Embed, wiring](../hardware/embed/wiring.svg)

The first T-Embed, not the CC1101 one.

<!-- embed -->
Used by Etere Dial:

| Pin | Goes to |
|---|---|
| GPIO0 | Knob, and its push: PUSH, also BOOT |
| GPIO1 | Knob, and its push: B |
| GPIO2 | Knob, and its push: A |
| GPIO9 | ST7789 display, 320 x 170: RESET |
| GPIO10 | ST7789 display, 320 x 170: CS |
| GPIO11 | ST7789 display, 320 x 170: MOSI |
| GPIO12 | ST7789 display, 320 x 170: SCK |
| GPIO13 | ST7789 display, 320 x 170: DC |
| GPIO15 | ST7789 display, 320 x 170: LIGHT |
| GPIO19 | USB-C, to the Mac or the phone: D- |
| GPIO20 | USB-C, to the Mac or the phone: D+ |
| GPIO46 | Power switch of the display: ON when high |

<details><summary>The rest of the board</summary>

| Pin | Goes to |
|---|---|
| GPIO5 | Speaker, MAX98357A: WCLK |
| GPIO6 | Speaker, MAX98357A: DOUT |
| GPIO7 | Speaker, MAX98357A: BCLK |
| GPIO14 | Microphones, ES7210: DIN |
| GPIO21 | Microphones, ES7210: LRCK |
| GPIO38 | TF card: MISO |
| GPIO39 | TF card: CS |
| GPIO40 | TF card: SCLK |
| GPIO41 | TF card: MOSI |
| GPIO42 | APA102 lights: DI |
| GPIO43 | Grove socket: IO43 |
| GPIO44 | Grove socket: IO44 |
| GPIO45 | APA102 lights: CLK |
| GPIO47 | Microphones, ES7210: BCLK |
| GPIO48 | Microphones, ES7210: MCLK |

</details>
<!-- /embed -->

## LILYGO T-Embed SI4732

![LILYGO T-Embed SI4732, wiring](../hardware/embed4732/wiring.svg)

The same board with a shortwave and FM receiver on it. It runs [ATS-Mini](https://github.com/esp32-si4732/ats-mini).

<!-- embed4732 -->
Used by ATS-Mini:

| Pin | Goes to |
|---|---|
| GPIO0 | Knob, and its push: PUSH, also BOOT |
| GPIO1 | Knob, and its push: B |
| GPIO2 | Knob, and its push: A |
| GPIO8 | Si4732 receiver, address 0x63: SCL |
| GPIO9 | ST7789 display, 320 x 170: RESET |
| GPIO10 | ST7789 display, 320 x 170: CS |
| GPIO11 | ST7789 display, 320 x 170: MOSI |
| GPIO12 | ST7789 display, 320 x 170: SCK |
| GPIO13 | ST7789 display, 320 x 170: DC |
| GPIO15 | ST7789 display, 320 x 170: LIGHT |
| GPIO16 | Si4732 receiver, address 0x63: RESET |
| GPIO17 | Si4732 receiver, address 0x63: AUDIO, to the ESP32 |
| GPIO18 | Si4732 receiver, address 0x63: SDA |
| GPIO19 | USB-C, to write the firmware: D- |
| GPIO20 | USB-C, to write the firmware: D+ |
| GPIO46 | Power of display and radio: ON when high |

<details><summary>The rest of the board</summary>

| Pin | Goes to |
|---|---|
| GPIO5 | Speaker, MAX98357A: WCLK |
| GPIO6 | Speaker, MAX98357A: DOUT |
| GPIO7 | Speaker, MAX98357A: BCLK |
| GPIO42 | APA102 lights: DI |
| GPIO43 | Grove socket: IO43 |
| GPIO44 | Grove socket: IO44 |
| GPIO45 | APA102 lights: CLK |

</details>
<!-- /embed4732 -->

## LILYGO T-LoRa Pager

![LILYGO T-LoRa Pager, wiring](../hardware/pager/wiring.svg)

Display, LoRa, NFC and card share one SPI bus: the firmware holds the select lines of the other three high, so that they do not listen.

<!-- pager -->
Used by Etere Dial:

| Pin | Goes to |
|---|---|
| GPIO7 | Wheel, and its push: PUSH |
| GPIO19 | USB-C, to the Mac or the phone: D- |
| GPIO20 | USB-C, to the Mac or the phone: D+ |
| GPIO21 | Kept silent on the same bus: CS of the TF card, high |
| GPIO34 | ST7796 display, 480 x 222: MOSI, shared |
| GPIO35 | ST7796 display, 480 x 222: SCK, shared |
| GPIO36 | Kept silent on the same bus: CS of the LoRa, high |
| GPIO37 | ST7796 display, 480 x 222: DC |
| GPIO38 | ST7796 display, 480 x 222: CS |
| GPIO39 | Kept silent on the same bus: CS of the NFC, high |
| GPIO40 | Wheel, and its push: A |
| GPIO41 | Wheel, and its push: B |
| GPIO42 | ST7796 display, 480 x 222: LIGHT |

<details><summary>The rest of the board</summary>

| Pin | Goes to |
|---|---|
| GPIO0 | BOOT key: BOOT |
| GPIO1 | Keyboard, power, clock, motion: Clock INT |
| GPIO2 | Keyboard, power, clock, motion: SCL |
| GPIO3 | Keyboard, power, clock, motion: SDA |
| GPIO4 | GNSS, MIA-M10Q: RX |
| GPIO6 | Keyboard, power, clock, motion: Keyboard INT |
| GPIO8 | Keyboard, power, clock, motion: Motion INT |
| GPIO9 | 12-pin socket on top: IO9 |
| GPIO10 | Sound, ES8311: MCLK |
| GPIO11 | Sound, ES8311: SCK |
| GPIO12 | GNSS, MIA-M10Q: TX |
| GPIO13 | GNSS, MIA-M10Q: PPS |
| GPIO14 | LoRa radio, SX1262: IRQ |
| GPIO17 | Sound, ES8311: DIN |
| GPIO18 | Sound, ES8311: WS |
| GPIO33 | LoRa radio, SX1262: MISO, shared |
| GPIO43 | 12-pin socket on top: TX |
| GPIO44 | 12-pin socket on top: RX |
| GPIO45 | Sound, ES8311: DOUT |
| GPIO47 | LoRa radio, SX1262: RESET |
| GPIO48 | LoRa radio, SX1262: BUSY |

</details>
<!-- /pager -->

## Elecrow CrowPanel Rotary 1.28 inch

![Elecrow CrowPanel Rotary 1.28 inch, wiring](../hardware/rotary/wiring.svg)

The 1.28 inch one. Its two larger sisters follow.

<!-- rotary -->
Used by Etere Dial:

| Pin | Goes to |
|---|---|
| GPIO1 | Power switches: Display, ON when high |
| GPIO2 | Power switches: Sockets, ON when high |
| GPIO3 | GC9A01 round display, 240 x 240: DC |
| GPIO9 | GC9A01 round display, 240 x 240: CS |
| GPIO10 | GC9A01 round display, 240 x 240: SCK |
| GPIO11 | GC9A01 round display, 240 x 240: MOSI |
| GPIO14 | GC9A01 round display, 240 x 240: RESET |
| GPIO19 | USB, on the 4 and the 12-pin socket: D- |
| GPIO20 | USB, on the 4 and the 12-pin socket: D+ |
| GPIO41 | Ring, and its push: PUSH |
| GPIO42 | Ring, and its push: B |
| GPIO43 | Serial, 115200, on its own socket: TX |
| GPIO44 | Serial, 115200, on its own socket: RX |
| GPIO45 | Ring, and its push: A |
| GPIO46 | GC9A01 round display, 240 x 240: LIGHT |

<details><summary>The rest of the board</summary>

| Pin | Goes to |
|---|---|
| GPIO5 | Touch panel: INT |
| GPIO6 | Touch panel: SDA |
| GPIO7 | Touch panel: SCL |
| GPIO13 | Touch panel: RESET |
| GPIO48 | Five WS2812 lights: DIN |

</details>
<!-- /rotary -->

## Elecrow CrowPanel Rotary 1.46 inch

![Elecrow CrowPanel Rotary 1.46 inch, wiring](../hardware/rotary146/wiring.svg)

The same pins as the 1.28 inch one, with another display on them.

<!-- rotary146 -->
Used by Etere Dial:

| Pin | Goes to |
|---|---|
| GPIO1 | Power switches: Display, ON when high |
| GPIO2 | Power switches: Sockets, ON when high |
| GPIO3 | ST77961 round display, 360 x 360: DC |
| GPIO9 | ST77961 round display, 360 x 360: CS |
| GPIO10 | ST77961 round display, 360 x 360: SCK |
| GPIO11 | ST77961 round display, 360 x 360: MOSI |
| GPIO14 | ST77961 round display, 360 x 360: RESET |
| GPIO19 | USB, on the 4 and the 12-pin socket: D- |
| GPIO20 | USB, on the 4 and the 12-pin socket: D+ |
| GPIO41 | Ring, and its push: PUSH |
| GPIO42 | Ring, and its push: B |
| GPIO43 | Serial, 115200, on its own socket: TX |
| GPIO44 | Serial, 115200, on its own socket: RX |
| GPIO45 | Ring, and its push: A |
| GPIO46 | ST77961 round display, 360 x 360: LIGHT |

<details><summary>The rest of the board</summary>

| Pin | Goes to |
|---|---|
| GPIO5 | Touch panel: INT |
| GPIO6 | Touch panel: SDA |
| GPIO7 | Touch panel: SCL |
| GPIO13 | Touch panel: RESET |
| GPIO48 | Five WS2812 lights: DIN |

</details>
<!-- /rotary146 -->

## Elecrow CrowPanel Rotary 2.1 inch

![Elecrow CrowPanel Rotary 2.1 inch, wiring](../hardware/rotary21/wiring.svg)

The display takes nearly every pin, so its reset and the push of the ring are on an I2C expander. Elecrow's own programs for this board
disagree on which way the ring counts up: the firmware follows the one they ship on it, clockwise. If yours tunes backwards, tell us.

<!-- rotary21 -->
Used by Etere Dial:

| Pin | Goes to |
|---|---|
| GPIO1 | ST7701 round display, 480 x 480: SDA |
| GPIO2 | ST7701 round display, 480 x 480: SCK |
| GPIO3 | Its picture: Blue 1 |
| GPIO4 | Ring, and its push: A |
| GPIO5 | Its picture: Red 0 |
| GPIO6 | ST7701 round display, 480 x 480: LIGHT |
| GPIO7 | Its picture: VSYNC |
| GPIO8 | Its picture: Blue 2 |
| GPIO9 | Its picture: Green 5 |
| GPIO10 | Its picture: Green 4 |
| GPIO11 | Its picture: Green 3 |
| GPIO12 | Its picture: Green 2 |
| GPIO13 | Its picture: Green 1 |
| GPIO14 | Its picture: Green 0 |
| GPIO15 | Its picture: HSYNC |
| GPIO16 | ST7701 round display, 480 x 480: CS |
| GPIO17 | Its picture: Blue 4 |
| GPIO18 | Its picture: Blue 3 |
| GPIO19 | USB, on the 12-pin socket: D- |
| GPIO20 | USB, on the 12-pin socket: D+ |
| GPIO21 | Its picture: Red 4 |
| GPIO38 | PCF8574 expander, at 0x21: SDA |
| GPIO39 | PCF8574 expander, at 0x21: SCL |
| GPIO40 | Its picture: DE |
| GPIO41 | Its picture: PCLK |
| GPIO42 | Ring, and its push: B |
| GPIO43 | Serial, 115200, on its own socket: TX |
| GPIO44 | Serial, 115200, on its own socket: RX |
| GPIO45 | Its picture: Red 1 |
| GPIO46 | Its picture: Blue 0 |
| GPIO47 | Its picture: Red 3 |
| GPIO48 | Its picture: Red 2 |
| P3 | ST7701 round display, 480 x 480: Power, ON when high |
| P4 | ST7701 round display, 480 x 480: RESET |
| P5 | Ring, and its push: PUSH |

<details><summary>The rest of the board</summary>

| Pin | Goes to |
|---|---|
| P0 | Touch panel, on the same two wires: RESET |
| P2 | Touch panel, on the same two wires: INT |

</details>
<!-- /rotary21 -->

## Elecrow CrowPanel Advance 2.8 inch

![Elecrow CrowPanel Advance 2.8 inch, wiring](../hardware/advance/wiring.svg)

The reset of the display is on a resistor and a capacitor, and has no pin.

<!-- advance -->
Used by Etere Dial:

| Pin | Goes to |
|---|---|
| GPIO15 | Touch panel, FT6336, address 0x38: SDA |
| GPIO16 | Touch panel, FT6336, address 0x38: SCL |
| GPIO19 | USB-C of the chip: D- |
| GPIO20 | USB-C of the chip: D+ |
| GPIO38 | ST7789 display, 320 x 240: LIGHT |
| GPIO39 | ST7789 display, 320 x 240: MOSI |
| GPIO40 | ST7789 display, 320 x 240: CS |
| GPIO41 | ST7789 display, 320 x 240: DC |
| GPIO42 | ST7789 display, 320 x 240: SCK |
| GPIO43 | USB-C, UART0, a CH340K: TX |
| GPIO44 | USB-C, UART0, a CH340K: RX |
| GPIO47 | Touch panel, FT6336, address 0x38: INT, not needed |
| GPIO48 | Touch panel, FT6336, address 0x38: RESET |

<details><summary>The rest of the board</summary>

| Pin | Goes to |
|---|---|
| GPIO3 | Radio module or microphone: MOSI |
| GPIO4 | TF card: MISO |
| GPIO5 | TF card: SCK |
| GPIO6 | TF card: MOSI |
| GPIO7 | TF card: CS |
| GPIO8 | Buzzer: BEEP |
| GPIO9 | Radio module or microphone: MISO |
| GPIO10 | Radio module or microphone: CLK |
| GPIO11 | Speaker: LRCLK |
| GPIO12 | Speaker: SDIN |
| GPIO13 | Speaker: BCLK |

</details>
<!-- /advance -->

## Notes on the DevKitC-1

Keys and encoder close to GND, with the chip's own pull-ups. Free: GPIO1, 2, 8, 18, 21, 39 to 42.
The SDR build takes GPIO1, 2 (I2C) and 40, 41, 42 (I2S).
Not to be used: 0, 3, 45, 46 (start-up), 19, 20 (USB), 26 to 37 (flash and PSRAM), 43, 44 (serial), 38 and 48 (the RGB LED: 38 on board v1.1,
48 on v1.0), 47 (1.8 V on some modules).
