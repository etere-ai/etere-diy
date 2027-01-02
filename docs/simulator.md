# Etere Hardware Simulator: the guide

A bench on your computer. On it there is one board at a time, with its real firmware, and a set of radios for programs to connect to.
The window, the terminal and an AI all work on the same board: what one does, the others see. The window speaks 34 languages and takes
the one of your computer; the terminal speaks English. It does not simulate the Etere.AI app.
Nothing here transmits.

- [Start](#start)
- [If it does not start](#if-it-does-not-start)
- [Your firmware](#your-firmware)
- [A board of your own](#a-board-of-your-own)
- [The radios](#the-radios)
- [The boards on the bench](#the-boards-on-the-bench)
- [A MIDI controller](#a-midi-controller)
- [With the real Etere.AI](#with-the-real-etereai)
- [With an AI](#with-an-ai)
- [Commands](#commands)
- [What it does not do](#what-it-does-not-do)

## Start

**Mac app.** Download the one for your Mac from [the latest release](https://github.com/etere-ai/etere-diy/releases/latest): `arm64` for Apple
silicon (M1 and later), `intel` for the others. The Apple menu, About This Mac, says which you have. Open the .dmg, drag the app to
Applications, open it. It needs macOS 13.3 and nothing else. For the terminal, choose *Install command line tool…* in its menu.

**Any computer**, with [Node](https://nodejs.org) 22 or later. We use it on the Mac; Linux and Windows are not tested yet.

```sh
npx --allow-remote=root https://etereai.com/simulator.tgz
```

To keep it, with the `etere-simulator` command used in the rest of this page, and to update it later:

```sh
npm install -g --allow-remote=root https://etereai.com/simulator.tgz
```

**From the source**, to change it:

```sh
git clone https://github.com/etere-ai/etere-diy && cd etere-diy
node simulator/server/cli.mjs
```

The window has four sections. *Devices*: the board, its counters, a logic analyser and its serial console. *Radio*: the simulated transceiver
and the stations. *Connect*: the open ports, and what programs say on them. *Develop*: commands and AI settings to copy.

## If it does not start

| What you see | What to do |
|---|---|
| "requires Node 22", or a syntax error at the first line | `node --version` is older than 22: install a newer one, or use the Mac app |
| Port 4532, 4533, 1234, 5555, 5556 or 8081 "is taken by another program" | Another `rigctld` or `rtl_tcp` is running, or a second copy of the simulator. The rest works. Close it, or choose another port: `--rigctld 4632` |
| The page opens on a port that is not 8460 | 8460 was taken. The commands need the same: `--port 8461` |
| "This file has the application alone" | You gave `firmware.bin`. Give the build folder, or the `.merged.bin` |
| The display stays dark | Check the four wires in `--part`, and the model. The simulated display listens only on the pins you say |
| It is slow | The bench writes the speed against the real chip. Under 100% the firmware is right but late: close what keeps the computer busy |
| macOS will not open the app | Download it again from the release page. Our builds are signed and notarised by Apple |

Still stuck: [open an issue](https://github.com/etere-ai/etere-diy/issues) with the output of the terminal.

## Your firmware

Give it what your tools leave behind, unchanged:

```sh
etere-simulator run .pio/build/esp32-s3-devkitc-1        # PlatformIO
etere-simulator run build                                # ESP-IDF
etere-simulator run sketch.ino.merged.bin                # Arduino: Sketch, Export Compiled Binary
etere-simulator run sketch.ino.bin                       # the same for an ESP8266, which has one file
etere-simulator run sketch.ino.hex                       # and for an Arduino Uno
```

With parts wired to it, on the ESP32-S3:

```sh
etere-simulator run build --part 12:11:10:9:st7789 --part 0:0x76:bme280 --part 48:1:ws2812
```

| Part | Written as | Models |
|---|---|---|
| Display on SPI | `SCLK:MOSI:CS:DC:model` | `st7789`, `st7789-240x240`, `st7789-170x320`, `st7789-135x240`, `st7796`, `st7796-222x480`, `ili9341`, `gc9a01`, `st7735`, `ili9486`, `ili9488`, `ssd1351` |
| Sensor on I2C | `bus:address:model` | `bmp280`, `bme280` and the others in [the list of esp32sim](https://github.com/mikroverk/esp32sim/blob/main/docs/boards.md) |
| Touch panel on I2C | `bus:address:ft5x06` | FT6336 and its family |
| Receiver on I2C | `bus:0x63:si4732` | Si4732 and Si4735, with made-up stations |
| LED strip | `pin:number:ws2812` | |

On an ESP8266 (Wemos D1 mini, NodeMCU) or an Arduino Uno one display:

```sh
etere-simulator run sketch.ino.bin --part 4:5:0x3c:ssd1306      # I2C: SDA:SCL:address:model, here D2 and D1
etere-simulator run sketch.ino.bin --part 14:13:15:0:ili9341    # SPI: D5 and D7 always, then CS and DC, here D8 and D3
etere-simulator run sketch.ino.hex --part 0:0x3c:ssd1306        # Uno, I2C: on A4 and A5
etere-simulator run sketch.ino.hex --part 13:11:10:9:ili9341    # Uno, SPI: 13 and 11 always, then CS and DC
```

The models are `ssd1306`, `ssd1306-128x32` and `ili9341`. Pins are the numbers of the chip, on the Uno those of the board: D0 is 16, D1 5, D2 4, D3 0, D4 2, D5 14, D6 12, D7 13, D8 15; A0 of the Uno is 14.

Then use it:

```sh
etere-simulator turn 3              # needs a board that says where its encoder is, see below
etere-simulator touch 60 120 90 120 # a finger on the display, from here to there; two numbers are a tap
etere-simulator press 0             # GPIO0 to ground for a moment
etere-simulator volts 17 1.2        # on A0 of an ESP8266; A0 to A5 of an Uno are 14 to 19
etere-simulator serial              # what it wrote
etere-simulator say "status"        # a line on its USB port
etere-simulator screen shot.png
etere-simulator trace 4,5 2 encoder.vcd   # pins 4 and 5 for two seconds, for PulseView or GTKWave
```

These commands end with an error when something is wrong, so they fit in a script or in a CI job that has the bench open
(`etere-simulator --no-browser &`).

## A board of your own

A `.json` beside your firmware, and `etere-simulator run myvfo.json`:

```json
{
  "name": "My VFO",
  "firmware": ".pio/build/esp32s3",
  "devices": ["12:11:10:9:st7789", "0:0x76:bme280"],
  "turned": 90,
  "encoder": [4, 5],
  "push": 6,
  "keys": [{ "name": "MODE", "pin": 7 }],
  "psram": false,
  "to": "localhost:4532"
}
```

`turned` puts the display upright: 0, 90, 180 or 270. `encoder` are the two contacts, in the order that counts clockwise; add `"halves": true`
for the encoders that rest twice a cycle. With an `ft5x06` among the devices, `"touch": true` makes the display feel the finger. `to` is what its USB cable ends in, if it speaks [our protocol](protocol.md): a `rigctld`, or
`"etere"`.

**With a picture**, the bench shows your device and you turn its knob there. Add `"photo": "myvfo.jpg"`, 1200 x 800, and the four corners in
it, top left first and then clockwise, of `"screen"`, of `"knob"` and, as `"at"`, of each key. A round display takes `"round": true`.
[builds.json](../simulator/builds.json) has ten examples. To start from our scenes, open `hardware/knob/etere-knob.blend` and the others in
Blender: `hardware/render.py` writes the corners beside each picture.

**Without its case**: *Bare board*, on the picture, shows the same device as its electronics on the table, the maker's board, the display,
the encoder and the switches, and everything there works too: whatever is running goes on. A firmware of yours shows the board one buys with
its chip: ESP32-S3-DevKitC-1, ESP32-DevKitC, ESP32-C6-DevKitC-1 or ESP32-C3 SuperMini. All of them are renders of ours.

## The radios

One simulated transceiver, reached in several ways. Turn it from a program, from a board's knob or from the window, and all of them follow.

| Port | What it is | In your program |
|---|---|---|
| 4532 | Hamlib's `rigctld` | WSJT-X, Gpredict, most logs: *Hamlib NET rigctl*, `localhost:4532`. By hand: `rigctl -m 2 -r localhost:4532 f` |
| 4533 | Kenwood TS-2000, CAT on TCP | Hamlib model 2014 with `-r localhost:4533`, or a program that takes a network CAT |
| 1234 | RTL-SDR, `rtl_tcp` | Any program with an `rtl_tcp` source: address `localhost`, port 1234 |
| 5555 | Airspy HF+ Discovery, SPY Server | Any program with a SPY Server source: `localhost`, port 5555. Up to 768 kHz of band, from 0.5 kHz to 31 MHz and from 64 to 260 MHz |
| 5556 | Airspy Mini, SPY Server | The same, port 5556. Up to 6 MHz of band, from 24 to 1700 MHz |
| 8081 | HF Signals zBitx | Programs that know [its network protocol](https://github.com/afarhan/zbitxre) |

What you hear on `rtl_tcp` and on the two SPY Servers is made here: broadcasts in AM and FM, Morse, a teleprinter, and FT8 that a real FT8 decoder decodes. Two FT8
stations and a teleprinter are around 14.074 MHz. *Connect* shows every command and its answer: useful when it is your program that is wrong.

The ports listen on this computer only. `--lan` opens the radios to your home network, never the window.

The two Airspy are ours, written from the protocol Airspy publishes: not Airspy's server, nor its receivers, and each program that connects has
one of its own. Tested with Hamlib 4.7.2. If a program does not get on with it, [tell us](https://github.com/etere-ai/etere-diy/issues) which.

## The boards on the bench

| `run` | Board | Firmware |
|---|---|---|
| `knob`, `dial` | The two you build | Etere |
| `embed` | LILYGO T-Embed | Etere |
| `embed4732` | LILYGO T-Embed SI4732, with its receiver | The official [ATS-Mini 2.51](../simulator/firmware/README.md) |
| `pager` | LILYGO T-LoRa Pager | Etere |
| `rotary`, `rotary146`, `rotary21` | Elecrow CrowPanel Rotary 1.28, 1.46 and 2.1 | Etere |
| `advance` | Elecrow CrowPanel Advance 2.8, with its touch panel | Etere |
| `d1mini` | Wemos D1 mini (ESP8266) with an SSD1306 display and a knob on a breadboard | [Its sketch](../simulator/firmware/d1mini/d1mini.ino) |
| `uno` | Arduino Uno with the same parts | [Its sketch](../simulator/firmware/uno/uno.ino) |

How each is wired: [pins.md](pins.md).

## A MIDI controller

On a Mac, a controller with knobs and keys that every program with MIDI sees as one plugged in. It needs no bench and no board:

```sh
etere-simulator midi ctr2-dial "turn 100 5" "press 31"     # knob 100 five clicks up, then key 31
etere-simulator midi                                       # the same, typed: Ctrl-D pulls it out
```

`ctr2-midi`, `ctr2-dial`, `ctr2-max` and `ctr2-bluetooth` have the port names of the CTR2 controllers by
[Lynovation](https://ctr2.lynovation.com), for programs that recognise them; any other word is a name of yours. Knobs are control changes, keys
are notes, all on channel 1.

| Order | What it sends |
|---|---|
| `turn KNOB CLICKS` | 65 for each click up, 63 for each down: an endless knob that says its speed around 64 |
| `step KNOB CLICKS` | 1 up, 126 down: the other usual kind of endless knob |
| `set KNOB VALUE` | the value, 0 to 127: a knob with two ends |
| `notes KNOB CLICKS` | a CTR2 dial of the Buttons type, 100 to 117: a note for each click, 60 to the left and 61 to the right for dial 100, 62 and 63 for 101 |
| `press KEY [MS]` | a note on, and its note off after 60 ms or as long as you say |
| `down KEY`, `up KEY` | one half of it: pull the plug with a key down and see that your program lets it go |
| `wait MS` | nothing, for that long |

It is ours and not Lynovation's, and says nothing about how a real one behaves over Bluetooth.

## With the real Etere.AI

This is what we made it for: trying a control on the app before anybody solders it.

- **A board tunes Etere.AI.** In Etere.AI switch on Settings > Terminal. In the simulator start one of our boards and, under *At the other end
  of the cable*, choose *Etere.AI, open on this Mac*. Or `etere-simulator run dial --to etere`. Turn the knob and Etere.AI tunes; change station
  there and the display follows.
- **Etere.AI uses the simulated radio.** Give it the address of the `rigctld` of the `rtl_tcp` or of a SPY Server above, as for a real one.

The cable ends in the same local socket that [etere-cli](https://github.com/etere-ai/etere-cli) uses, so an AI that tunes Etere.AI moves the
simulated display too.

## With an AI

An AI can write a firmware, build it, run it here, look at the display, turn the knob, read the serial port and start again. The simulator is
an [MCP](https://modelcontextprotocol.io) server. With the `etere-simulator` command installed (from the menu of the Mac app, or with `npm install -g` as above):

```sh
claude mcp add etere-simulator -- etere-simulator mcp
codex mcp add etere-simulator -- etere-simulator mcp
gemini mcp add etere-simulator etere-simulator mcp
```

Any other program that takes MCP servers:

```json
{ "mcpServers": { "etere-simulator": { "command": "etere-simulator", "args": ["mcp"] } } }
```

With the Mac app instead of Node, *Copy MCP Configuration* in its menu gives the same with the right path. An AI without MCP that can use a
terminal needs only the commands below.

The tools: `state`, `run_board`, `stop_board`, `look`, `turn_knob`, `press_key`, `touch_display`, `set_pin`, `set_volts`, `send_serial`, `read_serial`, `trace_pins`,
`tune_radio`, `stations`. The bench opens by itself if it is not open. Everything stays on your computer, apart from what your AI program sends
to its own service.

## Commands

`etere-simulator --help` has the whole list. `run`, `turn`, `press`, `touch`, `say`, `serial`, `screen`, `trace`, `radio`, `stop` work on the bench that
is open; `run` opens one if there is none. `etere-simulator radio 7074000 USB` tunes the transceiver, `etere-simulator radio` says where it is.

## What it does not do

It runs the program, and not the electricity: no voltages, no noise, no aerial. Wi-Fi, Bluetooth and sound are not on this bench.
Displays and sensors can be wired to the ESP32-S3, and one display to the ESP8266 and the Uno. Only the ESP8266 and the Uno take a voltage on their analogue pins. What works here has still to be tried on the board.

The ESP8266 is [esp8266-emulator](https://github.com/digitake/esp8266-emulator) by digitake, MIT, with displays by us; the Uno is [avr8js](https://github.com/wokwi/avr8js) by Uri Shaked, MIT. The ESP32 is [esp32sim](https://github.com/mikroverk/esp32sim), by Joakim Eriksson, Alice and Mattia Fiumara, MIT. Our changes to it are
offered back to them. The FT8 messages come from [ft8_lib](https://github.com/kgoba/ft8_lib), MIT. How the rest is made is in
[simulator/README.md](../simulator/README.md).
