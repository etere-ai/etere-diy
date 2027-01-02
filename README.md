<p align="center"><a href="https://etereai.com/hardware/diy/"><img src="docs/banner.jpg" alt="Build your own radio controls: ESP32 knobs, displays and a shortwave receiver for the Mac"></a></p>

<h1 align="center">Etere DIY</h1>

<p align="center">
<a href="https://github.com/etere-ai/etere-diy/actions/workflows/test.yml"><img src="https://github.com/etere-ai/etere-diy/actions/workflows/test.yml/badge.svg" alt="tests"></a>
<a href="https://github.com/etere-ai/etere-diy/releases"><img src="https://img.shields.io/github/v/release/etere-ai/etere-diy?label=firmware" alt="firmware release"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/code-MIT-e58a2e" alt="code under the MIT licence"></a>
<a href="hardware/LICENSE"><img src="https://img.shields.io/badge/hardware-CERN--OHL--P-e58a2e" alt="hardware under CERN-OHL-P"></a>
<img src="https://img.shields.io/badge/status-simulated-b8361f" alt="simulated, not built yet">
</p>

<p align="center">
<a href="https://etereai.com/esp32-simulator/"><b>Try them in the simulator</b></a> ·
<a href="https://etereai.com/hardware/diy/#write"><b>Write the firmware from the browser</b></a> ·
<a href="#the-circuit-boards">Circuit boards</a> ·
<a href="#build-and-connect">Build and connect</a> ·
<a href="#what-is-proven-and-what-is-not">What is proven</a> ·
<a href="https://etereai.com/hardware/diy/">Website</a>
</p>

Radio controls you build yourself for [Etere.AI](https://etereai.com) on the Mac: cheap ESP32 boards, a few wires, a printed case.
Schematics, circuit boards, firmware, cases, front plates and the Mac program are all here, all open source. The pictures are renders:
nobody has built one yet.

## Etere Hardware Simulator

[![The Dial in the simulator: the knob turns, the display follows](docs/simulator.gif)](https://etereai.com/esp32-simulator/)

A bench for people who write firmware and radio programs, on the Mac and in the browser. It simulates **hardware**, not the Etere.AI app:

- **ESP32 boards with their real firmware**: the binary you would flash, on an emulated ESP32, S3, C3 or C6. Displays, sensors, LEDs, keys and
  encoders, a serial console and a logic analyser that writes VCD.
- **With the case or without**: one press on the picture and the device becomes its bare boards, wired on the table. The firmware goes on.
- **Radios your programs can connect to**: a transceiver behind Hamlib's `rigctld` or as a Kenwood TS-2000, an RTL-SDR on `rtl_tcp`, an
  Airspy HF+ Discovery and an Airspy Mini on SPY Server, an HF Signals zBitx. With stations to hear: CW, RTTY, FT8, AM, FM. Nothing is transmitted.
- **Etere.AI itself**: the simulated knob tunes the real app, and the simulated display follows it.
- **Your AI at the bench**: Claude Code, Codex, Gemini and whatever speaks MCP can run a board, look at its display, turn its knob and read
  its serial port.

| | | |
|---|---|---|
| ![Etere Dial, the boards inside](hardware/dial/board.jpg) | ![CrowPanel Rotary, the two sides of its board](hardware/rotary/board.jpg) | ![T-Embed, the two sides of its board](hardware/embed/board.jpg) |
| ![Etere Knob, the boards inside](hardware/knob/board.jpg) | ![zBitx, a layout of ours from its public circuit](hardware/zbitx/board.jpg) | ![ESP32-S3-DevKitC-1](hardware/boards/esp32s3.jpg) |
| ![CrowPanel Advance 2.8, the two sides of its board](hardware/advance/board.jpg) | ![T-LoRa Pager with the frequency on its display](hardware/pager/photo.jpg) | ![T-Embed SI4732 with its aerial](hardware/embed4732/photo.jpg) |

| | |
|---|---|
| Try it now, nothing to install | [etereai.com/esp32-simulator](https://etereai.com/esp32-simulator/) |
| Mac app, Apple silicon | [Etere-Hardware-Simulator-arm64.dmg](https://github.com/etere-ai/etere-diy/releases/latest/download/Etere-Hardware-Simulator-arm64.dmg) |
| Mac app, Intel | [Etere-Hardware-Simulator-intel.dmg](https://github.com/etere-ai/etere-diy/releases/latest/download/Etere-Hardware-Simulator-intel.dmg) |
| Any computer with Node 22 | `npx --allow-remote=root https://etereai.com/simulator.tgz` |
| From the source | `git clone https://github.com/etere-ai/etere-diy && node etere-diy/simulator/server/cli.mjs` |

```sh
npm install -g --allow-remote=root https://etereai.com/simulator.tgz         # once; the Mac app has the same command in its menu
etere-simulator                                          # opens the bench
etere-simulator run .pio/build/esp32s3                   # your firmware on it: Arduino, PlatformIO, ESP-IDF
etere-simulator turn 3                                   # the knob, three clicks
etere-simulator screen display.png                       # what the display shows
claude mcp add etere-simulator -- etere-simulator mcp    # the bench for Claude Code
```

**[The guide](docs/simulator.md)**: every command, boards of your own, the radios, AI tools, and what to do when it does not start.

## The builds

| | |
|---|---|
| <a href="hardware/knob"><img src="hardware/knob/photo.jpg" width="420" alt="Etere Knob: a graphite front with a turned aluminium knob and two keys"></a> | **[Etere Knob](hardware/knob)**<br>A real tuning knob and two keys. No display.<br><br>*Parts:* ESP32-C3 SuperMini, one encoder, two key switches<br>[Wiring](hardware/knob/wiring.svg) |
| <a href="hardware/dial"><img src="hardware/dial/photo.jpg" width="420" alt="Etere Dial: a graphite front with an amber display, four keys and a turned aluminium knob"></a> | **[Etere Dial](hardware/dial)**<br>The same with a 2.8 inch display: frequency, mode, receiver, S meter, and four keys.<br><br>*Parts:* ESP32-S3-DevKitC-1, ILI9341 display, one encoder, four key switches<br>[Wiring](hardware/dial/wiring.svg) |
| <a href="hardware/embed"><img src="hardware/embed/photo.jpg" width="420" alt="LILYGO T-Embed with the frequency on an amber display"></a> | **[Etere Dial on a T-Embed](hardware/embed)**<br>The Dial with nothing to solder or print: display and knob are on the board already.<br><br>*Parts:* LILYGO T-Embed (the first one, not the CC1101)<br>[Wiring and pins](hardware/embed/wiring.svg) |
| <a href="hardware/pager"><img src="hardware/pager/photo.jpg" width="420" alt="LILYGO T-LoRa Pager with the frequency on its wide display"></a> | **[Etere Dial on a T-LoRa Pager](hardware/pager)**<br>The Dial in the pocket: a wide display, and a wheel under the thumb. Nothing to solder or print.<br><br>*Parts:* LILYGO T-LoRa Pager<br>[Wiring and pins](hardware/pager/wiring.svg) |
| <a href="hardware/rotary"><img src="hardware/rotary/photo.jpg" width="420" alt="CrowPanel Rotary: a metal knob with the frequency on its round display"></a> | **[Etere Dial on a CrowPanel Rotary](hardware/rotary)**<br>The Dial as one round knob: the ring turns, the display is inside it. Nothing to solder or print.<br><br>*Parts:* Elecrow CrowPanel Rotary, 1.28, 1.46 or 2.1 inch: one firmware for each<br>[Wiring and pins](hardware/rotary/wiring.svg) |
| <a href="hardware/advance"><img src="hardware/advance/photo.jpg" width="420" alt="CrowPanel Advance 2.8 with the frequency, the S meter and six keys on its display"></a> | **[Etere Dial on a CrowPanel Advance 2.8](hardware/advance)**<br>The Dial as a touch panel: drag to tune, tap a figure for the step, six keys always there. Nothing to solder or print.<br><br>*Parts:* Elecrow CrowPanel Advance 2.8 inch<br>[Wiring and pins](hardware/advance/wiring.svg) |
| <a href="hardware/embed4732"><img src="hardware/embed4732/photo.jpg" width="420" alt="T-Embed SI4732: a clear green case, an orange dial and an aerial"></a> | **[T-Embed SI4732, with ATS-Mini](hardware/embed4732)**<br>A real receiver that Etere.AI drives by Bluetooth or Wi-Fi. It keeps its own open source firmware, and runs in the simulator.<br><br>*Parts:* LILYGO T-Embed SI4732<br>[Wiring and pins](hardware/embed4732/wiring.svg) |
| <a href="hardware/d1mini"><img src="hardware/d1mini/photo.jpg" width="420" alt="D1 mini, SSD1306 display and encoder on a breadboard"></a> | **[D1 mini, ESP8266](hardware/d1mini)**<br>For your own sketches: the little ESP8266 board, a small display and a knob on a breadboard. Runs in the simulator.<br><br>*Parts:* Wemos D1 mini, SSD1306 display, KY-040 encoder<br>[Wiring and pins](hardware/d1mini/wiring.svg) |
| <a href="hardware/uno"><img src="hardware/uno/photo.jpg" width="420" alt="Arduino Uno, SSD1306 display and encoder on a breadboard"></a> | **[Arduino Uno](hardware/uno)**<br>For your own sketches: the board everybody starts with, with the same display and knob. Runs in the simulator.<br><br>*Parts:* Arduino Uno R3, SSD1306 display, KY-040 encoder<br>[Wiring and pins](hardware/uno/wiring.svg) |
| <a href="hardware/sdr"><img src="hardware/sdr/photo.jpg" width="420" alt="Etere SDR: a flat black case, its metal front with the filter knob and the aerial socket"></a> | **[Etere SDR](hardware/sdr)**<br>A shortwave receiver, 0.5 to 30 MHz, that Etere.AI listens to through the Mac. For those who already solder.<br><br>*Parts:* ESP32-S3-DevKitC-1, Si5351, detector, op-amp, ADC<br>[Schematic](hardware/sdr/schematic.svg) |

## How each one is wired

| Board | Drawing | Pins | Firmware | Goes to Etere.AI by |
|---|---|---|---|---|
| Etere Knob, ESP32-C3 | [wiring](hardware/knob/wiring.svg) | [table](docs/pins.md#knob-esp32-c3-supermini) | `etere-knob` | USB: Mac, Android |
| Etere Dial, ESP32-S3 | [wiring](hardware/dial/wiring.svg) | [table](docs/pins.md#dial-esp32-s3-devkitc-1) | `etere-dial` | USB: Mac, Android |
| LILYGO T-Embed | [wiring](hardware/embed/wiring.svg) | [table](docs/pins.md#lilygo-t-embed) | `etere-embed` | USB: Mac, Android |
| LILYGO T-LoRa Pager | [wiring](hardware/pager/wiring.svg) | [table](docs/pins.md#lilygo-t-lora-pager) | `etere-pager` | USB: Mac, Android |
| LILYGO T-Embed SI4732 | [wiring](hardware/embed4732/wiring.svg) | [table](docs/pins.md#lilygo-t-embed-si4732) | [ATS-Mini](https://github.com/esp32-si4732/ats-mini) | Bluetooth, Wi-Fi: iPhone, iPad, Mac |
| CrowPanel Rotary 1.28 | [wiring](hardware/rotary/wiring.svg) | [table](docs/pins.md#elecrow-crowpanel-rotary-128-inch) | `etere-rotary` | USB: Mac, Android |
| CrowPanel Rotary 1.46 | [wiring](hardware/rotary146/wiring.svg) | [table](docs/pins.md#elecrow-crowpanel-rotary-146-inch) | `etere-rotary146` | USB: Mac, Android |
| CrowPanel Rotary 2.1 | [wiring](hardware/rotary21/wiring.svg) | [table](docs/pins.md#elecrow-crowpanel-rotary-21-inch) | `etere-rotary21` | USB: Mac, Android |
| CrowPanel Advance 2.8 | [wiring](hardware/advance/wiring.svg) | [table](docs/pins.md#elecrow-crowpanel-advance-28-inch) | `etere-advance` | USB: Mac, Android |
| Wemos D1 mini, ESP8266 | [wiring](hardware/d1mini/wiring.svg) | [table](docs/pins.md#d1-mini-and-uno) | [sketch](simulator/firmware/d1mini/d1mini.ino) | USB, with a sketch that speaks [the protocol](docs/protocol.md) |
| Arduino Uno | [wiring](hardware/uno/wiring.svg) | [table](docs/pins.md#d1-mini-and-uno) | [sketch](simulator/firmware/uno/uno.ino) | USB, with a sketch that speaks [the protocol](docs/protocol.md) |
| Etere SDR | [schematic](hardware/sdr/schematic.svg) | [notes](hardware/sdr/README.md) | `etere-sdr` | USB: Mac |

[![Wiring and pins of the T-LoRa Pager](hardware/pager/wiring.svg)](hardware/pager)

## The circuit boards

For the Knob and the Dial, in place of the loose wires. Drawn in KiCad 10 from the same list of connections as the firmware.

| Knob, 50 x 40 mm | Dial, 37 x 58 mm |
|---|---|
| <img src="hardware/knob/pcb/board.jpg" width="420" alt="Circuit board of the Knob, front and back"> | <img src="hardware/dial/pcb/board.jpg" width="420" alt="Circuit board of the Dial, front and back"> |
| [Gerber files](hardware/knob/pcb/etere-knob-gerber.zip), [KiCad](hardware/knob/pcb/etere-knob.kicad_pcb), [wiring](hardware/knob/wiring.svg) | [Gerber files](hardware/dial/pcb/etere-dial-gerber.zip), [KiCad](hardware/dial/pcb/etere-dial.kicad_pcb), [wiring](hardware/dial/wiring.svg) |

The SDR has its [schematic](hardware/sdr/schematic.svg) and no board yet. The boards of LILYGO and Elecrow need none.

![The Dial's display, from the emulator](docs/dial.png)

## What is proven, and what is not

**Nobody has built one of these yet.** This is what stands behind them today:

- The Knob's and the Dial's firmware runs in Espressif's emulator, from the contacts of the encoder to the orders that reach the
  Mac, with a make-believe Etere.AI at the other end (`scripts/emulator.py`), and with the real app: tuning, step, mode, scan and
  power do on its panel what they should (`scripts/emulator.py dial --etere`, with Etere.AI 3.3).
- The T-Embed's firmware runs in the same emulator, row of keys included, with the make-believe Etere.AI. Its pins, its display's start-up
  and the two clicks a turn of its knob come from LILYGO's own code; the emulator has another display, so that part is not proven.
- The CrowPanel Rotary's firmware runs there too, with the make-believe Etere.AI. Its pins come from Elecrow's schematic, its display's
  colours and mirroring from Elecrow's example and the driver's register list. The emulator has another display: that part is not proven.
- The 1.46 and the 2.1 inch Rotary run in the emulator and in the simulator, on an ST77961 and on an ST7701 that answer as theirs do, the push
  of the larger on its I2C expander. Pins, start-up and colours come from Elecrow's programs, which for the 2.1 disagree on which way the
  ring counts: see [its pins](docs/pins.md#elecrow-crowpanel-rotary-21-inch).
- The T-LoRa Pager's and the CrowPanel Advance's firmware runs there and in the simulator, on displays that answer as theirs do (ST7796, ST7789) and,
  for the CrowPanel, with a finger on a simulated FT6336. Pins and start-up come from LILYGO's library and from Elecrow's schematics.
- The T-Embed SI4732 runs the official ATS-Mini 2.51 in the simulator, with a simulated Si4732. How Etere.AI drives it was tried with the
  firmware's own command code on a computer, not over the air.
- The D1 mini and the Uno run in the simulator, with sketches of Arduino built by the usual tools. Neither has been tried beside a real board.
- The SDR's receiving path works in an ngspice simulation ([results](hardware/sdr/RESULTS.md)). Its firmware runs in the emulator with a
  station of its own in place of the aerial, and the Mac program finds that station where it should be.
  Etere.AI's own receiver code recognises the SDR by its address and plays the station at the right pitch in AM and USB.
- The wiring drawings are made from the netlists, and a script compares these with the firmware's pins.
- The circuit boards of the Knob and the Dial are drawn from the same netlists and pass KiCad's rule check. Nobody has ordered one.
- The photos are renders (`hardware/render.py`), from the drawing of the front (`hardware/front.py`), the circuit boards and the emulator's
  display.
- So are the bare boards (`hardware/boards.py`, `hardware/bare.py`). Sizes, parts and where they sit follow what the makers publish:
  Espressif's drawing of the ESP32-S3-DevKitC-1, Elecrow's board file of the Rotary, LILYGO's photo of the T-Embed. The ESP32-DevKitC, the
  ESP32-C6-DevKitC-1 and the C3 SuperMini are drawn by eye. The tracks are ours everywhere, and the zBitx's board is a layout of ours
  with the parts of its published circuit. They show what is on a board: do not measure on them, and do not have a board made from them.
- The firmware written on the real boards, not a build of its own, also runs in [esp32sim](https://github.com/mikroverk/esp32sim): in
  `scripts/board.py`, and in the simulator. Knob and keys are levels on the pins, the Mac is on the chip's USB port, and the displays are
  wired as in the schematics: the Dial's ILI9341, the T-Embed's and the CrowPanel Advance's ST7789, the Pager's ST7796 and the
  GC9A01, the ST77961 and the ST7701 of the Rotary. With one wire of the display moved, the
  picture goes.
- Real boards, cables and printed cases: not tried.

If you build one, [tell us](https://github.com/etere-ai/etere-diy/issues) how it went. The first ones go on this page.

None of them transmits, and there is no order in the protocol that could.

## Build and connect

1. Build it: each folder has the parts, the wiring and the case.
2. Load the firmware. The short way is [from the page](https://etereai.com/hardware/diy/#write), with Chrome or Edge. By hand, the `.bin`
   files are in [Releases](https://github.com/etere-ai/etere-diy/releases). With Python:

   ```sh
   pip install esptool
   esptool.py --chip esp32c3 write_flash 0 etere-knob-0.3.4.bin     # Knob
   esptool.py --chip esp32s3 write_flash 0 etere-dial-0.3.4.bin     # Dial
   esptool.py --chip esp32s3 write_flash 0 etere-embed-0.3.4.bin    # Dial on a T-Embed
   esptool.py --chip esp32s3 write_flash 0 etere-pager-0.3.4.bin    # Dial on a T-LoRa Pager
   esptool.py --chip esp32s3 write_flash 0 etere-rotary-0.3.4.bin   # Dial on a CrowPanel Rotary 1.28; 1.46: etere-rotary146, 2.1: etere-rotary21
   esptool.py --chip esp32s3 write_flash 0 etere-advance-0.3.4.bin  # Dial on a CrowPanel Advance 2.8
   ```

   If the board is not found, hold BOOT, press RESET, let BOOT go, and try again.
3. On Android, plug it in the phone and open Etere.AI: that is all. On the Mac, with [Node 18](https://nodejs.org) or later:

   ```sh
   curl -L https://github.com/etere-ai/etere-diy/archive/refs/tags/v0.3.4.tar.gz | tar xz
   node etere-diy-0.3.4/mac/etere-diy.mjs
   ```

   Leave it running. For the Knob and the Dial, open Etere.AI (3.0 or later) and switch on Settings > Terminal. For the SDR, add
   `sdr://localhost:5555` to your own receivers (Etere.AI 3.2 or later).

The Mac program has no dependencies. It talks to Etere.AI on this Mac only, and sends nothing to the network.

## Change it

- `firmware/`: C, for ESP-IDF 5.5. `scripts/build.sh knob|dial|embed|rotary|rotary146|rotary21|pager|advance|sdr`, and with `--emulated` the build for QEMU.
- `mac/`: the program on the Mac, plain JavaScript.
- `docs/protocol.md`: the lines that travel on the cable. Any board that speaks them works, an Arduino too.
- `docs/pins.md`: one table of pins for the firmware and the schematics.
- `simulator/`: the simulator, plain JavaScript round esp32sim ([how it is made](simulator/README.md)). `app/`: the Mac app round it, in Swift.
- `scripts/board.py knob|dial|embed|rotary|rotary146|pager|advance|sdr`, after `scripts/build.sh`: the real firmware, turned and pressed without a board.
- `scripts/test.sh` needs a C compiler and Node. `python3 hardware/draw.py` checks the netlists and draws them again,
  `python3 hardware/pinout.py` does it for the boards wired by their makers, from `hardware/boards.json`.
- `hardware/pcb.py` makes the circuit boards again, with the Python inside KiCad 10. `hardware/render.py` takes the photos, with Blender 5. Each
  build's scene is beside its photo (`hardware/knob/etere-knob.blend`): a start for a design of yours. `hardware/bare.py` takes the boards
  without their case, from the circuits that `hardware/boards.py` draws; their Blender
  scenes are in the [releases](https://github.com/etere-ai/etere-diy/releases), `etere-boards-blender.zip`.

## Licence

Code: [MIT](LICENSE). Hardware (`hardware/`): [CERN-OHL-P-2.0](hardware/LICENSE). The letters on the display and on the fronts are Barlow Condensed,
SIL Open Font License. The engine of the simulator is esp32sim, MIT, and the chips' boot ROMs are Espressif's, Apache 2.0: see
[simulator/engine](simulator/engine). You may build them, change them and sell them. "Etere.AI" stays the name of the app: give yours its own.

© 2026 Andrea Piani
