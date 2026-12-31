# Etere Dial on an Elecrow CrowPanel 1.28 inch Rotary

The Dial as one round knob: the [CrowPanel Rotary](https://www.elecrow.com/crowpanel-1-28inch-hmi-esp32-rotary-display-240-240-ips-round-touch-knob-screen.html)
is an ESP32-S3 with a round colour display and a metal ring that turns and pushes. Write the firmware, plug in the cable.
**Simulated, not tried on a real one yet**: see [what is proven](../../README.md#what-is-proven-and-what-is-not).

![Rendered, not a photo](photo.jpg)

![The two sides of the board, without the case. Rendered, not a photo](board.jpg)

![The display, tuning and with the row of keys open](../../docs/rotary.png)

**In your language**: [the page of every build](https://etereai.com/hardware/diy/), in 34 languages, writes the firmware from the browser too.

- Ring, turned: tunes. Slowly one step a click, faster the more you spin it. Pushed: next step, the red line under the figures shows which.
- Ring, held for a second: the keys open. Turn to choose, push to do it: MODE, SCAN, NEXT station, SAVE, ON or OFF, FLIP. Held again, or
  left alone for six seconds, they close. FLIP turns the picture upside down, and is remembered.
- The bars round the edge are the S meter, red above S9.

## Which one

The 1.28 inch, 240 x 240 with an ESP32-S3. The 1.46 and 2.1 inch ones are other boards: this firmware is not for them.

## Write the firmware

The short way: [from the page](https://etereai.com/hardware/diy/#write), with Chrome or Edge on a computer. By hand, with
[Python](https://www.python.org) and the file from [the latest release](https://github.com/etere-ai/etere-diy/releases/latest):

```sh
pip install esptool
esptool.py --chip esp32s3 write_flash 0 etere-rotary-0.3.3.bin
```

Not found? Hold BOOT, press RESET, let BOOT go, and try again.

**To go back**, write the one in the `factory_firmware` folder of
[Elecrow's repository](https://github.com/Elecrow-RD/CrowPanel-1.28inch-HMI-ESP32-Rotary-Display-240-240-IPS-Round-Touch-Knob-Screen).

## Connect it to Etere.AI

| | |
|---|---|
| **Mac** | Switch on *Settings > Terminal* in [Etere.AI](https://etereai.com), plug in the cable and, with [Node 18](https://nodejs.org) or later, run the two lines below. Leave the second one running |
| **Android** | Plug it in the phone's USB-C and open Etere.AI. Nothing to install |
| **No radio, no board** | [The simulator](https://etereai.com/esp32-simulator/) runs this very firmware in the browser |

```sh
curl -L https://github.com/etere-ai/etere-diy/archive/refs/tags/v0.3.3.tar.gz | tar xz
node etere-diy-0.3.3/mac/etere-diy.mjs
```

The firmware answers both on the chip's own USB and on its serial line, because the board's sockets carry the two of them. On the USB the Mac
program finds it by itself. Behind a USB to serial adapter the port has another name, and it has to be told:

```sh
node etere-diy-0.3.3/mac/etere-diy.mjs --port /dev/cu.wchusbserial1101
```

It is not tried by itself because such a port may belong to a transceiver, and opening it can key the transmitter.

## Wiring and pins

[![Wiring and pins](wiring.svg)](wiring.svg)

Nothing to solder. The pins are from Elecrow's schematic; none of their code is in this firmware. Tables: [docs/pins.md](../../docs/pins.md#elecrow-crowpanel-rotary-128-inch). The drawing comes out of [boards.json](../boards.json) and a script compares it with the
firmware's own [board.h](../../firmware/main/board.h).

## Change it

The firmware is C for ESP-IDF 5.5, MIT: [firmware/main](../../firmware/main). `scripts/build.sh rotary` makes the file above, and
`node simulator/server/cli.mjs run rotary` tries it without the board. What travels on the cable is in [docs/protocol.md](../../docs/protocol.md): a
program or a firmware of yours can speak it too.
