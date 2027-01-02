# Etere Dial on an Elecrow CrowPanel Advance 2.8

The Dial as a touch panel: the [CrowPanel Advance 2.8](https://www.elecrow.com/crowpanel-advance-2-8-hmi-esp32-ai-display-320x240-artificial-ips-intelligent-touchscreen.html)
is an ESP32-S3 behind a 320 x 240 glass that feels the finger. Write the firmware, plug in the cable. **Simulated, not tried on a real one yet**: see
[what is proven](../../README.md#what-is-proven-and-what-is-not).

![Rendered, not a photo](photo.jpg)

![The display, tuning](../../docs/advance.png)

![The two sides of the board, without the case. Rendered, not a photo](board.jpg)

**In your language**: [the page of every build](https://etereai.com/hardware/diy/), in 34 languages, writes the firmware from the browser too.

- Drag across the picture: tunes. Slowly one step a click, faster the quicker you go.
- Tap a figure of the frequency: that is the step now. Tap anywhere else: next step.
- The six keys are always there: MODE, SCAN, NEXT station, SAVE, ON or OFF, FLIP. FLIP turns the picture upside down, fingers included, and is
  remembered.

## Which one

The **Advance** 2.8 inch, IPS, 320 x 240, with an ESP32-S3: on the boards V1.0 to V1.3 the pins used here are the same. The other CrowPanels
have other pins: this firmware is not for them.

## Write the firmware

The short way: [from the page](https://etereai.com/hardware/diy/#write), with Chrome or Edge on a computer. By hand, with
[Python](https://www.python.org) and the file from [the latest release](https://github.com/etere-ai/etere-diy/releases/latest):

```sh
pip install esptool
esptool.py --chip esp32s3 write_flash 0 etere-advance-0.3.6.bin
```

Not found? Hold BOOT, press RESET, let BOOT go, and try again.

**To go back**, write the one in `factory_firmware` of [Elecrow's repository](https://github.com/Elecrow-RD/CrowPanel-Advance-2.8-HMI-ESP32-S3-AI-Powered-IPS-Touch-Screen-320x240).

## Connect it to Etere.AI

| | |
|---|---|
| **Mac** | Switch on *Settings > Terminal* in [Etere.AI](https://etereai.com), plug in the cable and, with [Node 18](https://nodejs.org) or later, run the two lines below. Leave the second one running |
| **Android** | Plug it in the phone's USB-C and open Etere.AI. Nothing to install |
| **No radio, no board** | [The simulator](https://etereai.com/esp32-simulator/) runs this very firmware in the browser |

```sh
curl -L https://github.com/etere-ai/etere-diy/archive/refs/tags/v0.3.6.tar.gz | tar xz
node etere-diy-0.3.6/mac/etere-diy.mjs
```

It has two USB-C sockets. The one of the chip is found by itself. Behind the one marked UART0 there is a converter, and its port has to be
told, because one like it may belong to a transceiver and opening that could key it:

```sh
node etere-diy-0.3.6/mac/etere-diy.mjs --port /dev/cu.wchusbserial1101
```

## Wiring and pins

[![Wiring and pins](wiring.svg)](wiring.svg)

Nothing to solder. Tables: [docs/pins.md](../../docs/pins.md#elecrow-crowpanel-advance-28-inch). The drawing comes out of [boards.json](../boards.json) and a script compares it with the
firmware's own [board.h](../../firmware/main/board.h).

## Change it

The firmware is C for ESP-IDF 5.5, MIT: [firmware/main](../../firmware/main). `scripts/build.sh advance` makes the file above, and
`node simulator/server/cli.mjs run advance` tries it without the board. What travels on the cable is in [docs/protocol.md](../../docs/protocol.md): a
program or a firmware of yours can speak it too.

## Whose work this is

The pins are from Elecrow's schematics. None of Elecrow's code is in this firmware. The case in the picture has
the size of the one Elecrow gives it from V1.2 on (its `3D file` folder), drawn again by us: yours may be the bare board.
