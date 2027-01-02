# The simulator, inside

How to use it is in [the guide](../docs/simulator.md). This is how it is made. No packages and no build step.

```
page (app.mjs) ────┐
command line ──────┼── server/serve.mjs ── one board: chip.mjs in a thread ── engine/ (esp32sim)
an AI (mcp.mjs) ───┘           └── one transceiver (rig.mjs) ── rigctld, Kenwood, zBitx; stations (air.mjs) ── rtl_tcp, SPY Server
```

On a computer the board runs in the Node program, so that the page, the terminal and an AI work on the same one. On
[the site](https://etereai.com/esp32-simulator/) it runs in the page, with a make-believe Etere.AI at the end of its cable: a site cannot and
must not reach a program on your computer.

## How it is made

| File | What it does |
|---|---|
| `engine/` | [esp32sim](https://github.com/mikroverk/esp32sim) as WebAssembly, in a worker: the processor, the pins, the buses, the USB port |
| `engine/bench.js` | The worker of the chips that esp32sim has not, with the messages of the other |
| `engine/esp8266.js`, `engine/esp8266/` | The ESP8266, and its source in C |
| `engine/uno.js`, `engine/avr8js/` | The Arduino Uno |
| `chip.mjs` | Starts a flash image on it and carries frames, serial lines, pin levels and the traces of the logic analyser |
| `device.mjs`, `plane.mjs` | Lay the live display on the picture, turn the knob in its plane, press the keys |
| `radio.mjs` | Pretends to be Etere.AI at the other end of the cable ([protocol](../docs/protocol.md)), on the site |
| `app.mjs`, `deck.mjs`, `bench.css`, `words.mjs` | The bench: the boards, their instruments, the form for your own firmware, the words |
| `index.html`, `desk.css`, `radios.mjs`, `develop.mjs`, `engine.mjs` | What only the program on a computer has: its window, the radios, the commands, the way to the shared board |
| `air.mjs` | The stations: each makes its own signal, as I and Q |
| `zbitx.mjs` | A radio that speaks the network protocol of the HF Signals zBitx |
| `server/` | `cli.mjs` the command, `serve.mjs` the page and the ports, `board.mjs` the shared board, `project.mjs` finds a firmware in a build folder, `mcp.mjs` the tools of an AI, `rig.mjs`, `rtl.mjs` and `airspy.mjs` the radios, `midi.mjs` the MIDI controller, `test.mjs` tries all of it |
| `languages/`, `hardware/tongue.mjs` | The window in the other languages, by English sentence. `scripts/languages.mjs` writes what is missing |
| `firmware/` | [What some boards on the bench come with](firmware/README.md): ATS-Mini, and the sketches of the D1 mini and the Uno |
| `builds.json` | Each build: its wires, and where display, knob and keys are in its picture |

In a page of yours:

```js
import { bench } from './simulator/app.mjs';
bench(element, { builds, files: (key) => ({ photo: `${key}.jpg`, image: `${key}.bin` }) });
```

## Add a device

1. A picture of 1200 x 800, and in it the four corners (top left, top right, bottom right, bottom left) of the display, of the knob and of
   each key. `hardware/render.py` writes them beside each render.
2. An entry in `builds.json`: `devices` are the parts wired to the ESP32-S3, as esp32sim's
   [`--device`](https://github.com/mikroverk/esp32sim/blob/main/docs/boards.md) takes them, `encoder`, `push` and `keys` are pins, `turned` puts
   the display upright, `touch` makes it feel the finger, `wheel` is a knob seen from the side, `firmware` a file of others in place of ours, `leds` the pins with a light on them (`low`: it
   shines when the pin is low), `looks` the build whose pictures it is shown with. A pin from 100 on is one of the board's I2C expander. Without a picture yet, leave `screen` and `knob` out: the board runs from the command line and has no tab.
3. Its firmware as one file for address 0.

## The engine

esp32sim is by Joakim Eriksson, Alice and Mattia Fiumara, under the [MIT licence](engine/LICENSE). `engine/esp32sim.wasm` is built from the
branch [`bench`](https://github.com/andreapianidev/esp32sim/tree/bench) of our fork: their `main`, with the ST7789 displays
([#545](https://github.com/mikroverk/esp32sim/pull/545)) the ST7796 of the T-LoRa Pager, the Si4732 and the Si5351 by us, the round GC9A01 displays by
[@wizd](https://github.com/mikroverk/esp32sim/pull/536) with the direction of its columns by us, the ST77961 and the ST7701 of the larger
CrowPanel Rotary with buttons on an I2C expander, and the wired boards of the command line made available to the page. When they are in
a release of esp32sim we take that one. To build it: `tools/wasm-build.sh` there.

The boot ROMs are from Espressif's [esp-rom-elfs](https://github.com/espressif/esp-rom-elfs), [Apache 2.0](engine/LICENSE-esp-rom-elfs).

### The ESP8266

`engine/esp8266.wasm` is the interpreter of [digitake/esp8266-emulator](https://github.com/digitake/esp8266-emulator), commit c4c840d, under
the [MIT licence](engine/esp8266/LICENSE). It holds no ROM of Espressif: what a firmware calls there is written again in C. Its first commit here
is the original; ours are, in the files of theirs:

- SPI on the chip's own pins, and pins that let go of the line, for displays;
- the analogue pin, a serial port that takes the time of its bytes, and deep sleep, from which the chip wakes as if D0 were wired to RST;
- the errors a real chip gives and theirs forgave: an address out of step, a byte read straight from the flash (`PROGMEM` without `pgm_read_byte`);
- the log of the ROM and of the SDK, which they write at 74880 baud before the sketch sets its speed, kept back unless the port stays at that;
- some more calls of the ROM (interrupts held off, as MicroPython does, and strings);
- a way out of the interpreter every millisecond, for a worker.

New are `bench.c`, the door for the worker, `parts.c`, the SSD1306 and the ILI9341, and `setjmp.c`. To build it: `engine/esp8266/build.sh`,
with Zig 0.15.2.

An instruction is a cycle there. What waits, the timers, SPI and the serial port keep the right time; a loop that only computes ends sooner than on the chip.

### The Arduino Uno

`engine/avr8js/` is [avr8js](https://github.com/wokwi/avr8js) 0.21.2 as npm has it, under the [MIT licence](engine/avr8js/LICENSE), without the parts for
other chips; the changes are the `.js` in its imports, which browsers want, and a serial port that sends without a
gap between the bytes, as the chip does. Its displays are those of `esp8266.wasm`. There is no bootloader: a
sketch starts at once, and one that the watchdog restarts starts from its first line.

## What it does not do

It runs the program, and not the electricity. Wi-Fi, Bluetooth and sound are not on this bench. Displays and sensors can be wired to the
ESP32-S3, and one display to the ESP8266 and the Uno. There is no Wi-Fi on the ESP8266: a sketch
that waits for a network waits for ever. What works here has still to be tried on the board.
