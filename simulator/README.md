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
| `chip.mjs` | Starts a flash image on it and carries frames, serial lines, pin levels and the traces of the logic analyser |
| `device.mjs`, `plane.mjs` | Lay the live display on the picture, turn the knob in its plane, press the keys |
| `radio.mjs` | Pretends to be Etere.AI at the other end of the cable ([protocol](../docs/protocol.md)), on the site |
| `app.mjs`, `deck.mjs`, `bench.css`, `words.mjs` | The bench: the boards, their instruments, the form for your own firmware, the words |
| `index.html`, `desk.css`, `radios.mjs`, `develop.mjs`, `engine.mjs` | What only the program on a computer has: its window, the radios, the commands, the way to the shared board |
| `air.mjs` | The stations: each makes its own signal, as I and Q |
| `zbitx.mjs` | A radio that speaks the network protocol of the HF Signals zBitx |
| `server/` | `cli.mjs` the command, `serve.mjs` the page and the ports, `board.mjs` the shared board, `project.mjs` finds a firmware in a build folder, `mcp.mjs` the tools of an AI, `rig.mjs`, `rtl.mjs` and `airspy.mjs` the radios, `midi.mjs` the MIDI controller, `test.mjs` tries all of it |
| `firmware/` | [ATS-Mini](firmware/README.md), the firmware of others that a board on the bench comes with |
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
   the display upright, `touch` makes it feel the finger, `wheel` is a knob seen from the side, `firmware` a file of others in place of ours.
3. Its firmware as one file for address 0.

## The engine

esp32sim is by Joakim Eriksson, Alice and Mattia Fiumara, under the [MIT licence](engine/LICENSE). `engine/esp32sim.wasm` is built from the
branch [`bench`](https://github.com/andreapianidev/esp32sim/tree/bench) of our fork: their `main`, with the ST7789 displays
([#545](https://github.com/mikroverk/esp32sim/pull/545)) the ST7796 of the T-LoRa Pager, the Si4732 and the Si5351 by us, the round GC9A01 displays by
[@wizd](https://github.com/mikroverk/esp32sim/pull/536) with the direction of its columns by us, and the wired boards of the command line made available to the page. When they are in
a release of esp32sim we take that one. To build it: `tools/wasm-build.sh` there.

The boot ROMs are from Espressif's [esp-rom-elfs](https://github.com/espressif/esp-rom-elfs), [Apache 2.0](engine/LICENSE-esp-rom-elfs).

## What it does not do

It runs the program, and not the electricity. Wi-Fi, Bluetooth and sound are not on this bench. Displays and sensors can be wired to the
ESP32-S3 only. What works here has still to be tried on the board.
