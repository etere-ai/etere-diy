# Etere Dial on a LILYGO T-Embed

The Dial with nothing to build: the [T-Embed](https://lilygo.cc/products/t-embed) is a small case with an ESP32-S3, a colour display
and a knob that is also a key. Write the firmware, plug in the cable. **Simulated, not tried on a real one yet**: see
[what is proven](../../README.md#what-is-proven-and-what-is-not).

![Rendered, not a photo](photo.jpg)

![The two sides of the board, without the case. Rendered, not a photo](board.jpg)

![The display, tuning and with the row of keys open](../../docs/embed.png)

**In your language**: [the page of every build](https://etereai.com/hardware/diy/), in 34 languages, writes the firmware from the browser too.

- Knob, turned: tunes. Slowly one step a click, faster the more you spin it. Pushed: next step, the red line under the figures shows which.
- Knob, held for a second: a row of keys opens. Turn to choose, push to do it: MODE, SCAN, NEXT station, SAVE, ON or OFF, FLIP. Held again,
  or left alone for six seconds, it closes. FLIP turns the picture upside down, and is remembered.

## Which T-Embed

The first T-Embed, with the ST7789 display of 320 x 170. With the SI4732 radio on it too: there it is better kept with
[its own firmware](../embed4732), which Etere.AI drives, and this one makes a knob of it. The **T-Embed CC1101** is another board with other
pins: this firmware is not for it.

## Write the firmware

The short way: [from the page](https://etereai.com/hardware/diy/#write), with Chrome or Edge on a computer. By hand, with
[Python](https://www.python.org) and the file from [the latest release](https://github.com/etere-ai/etere-diy/releases/latest):

```sh
pip install esptool
esptool.py --chip esp32s3 write_flash 0 etere-embed-0.3.4.bin
```

Not found? Hold the knob down, press RST at the back, let the knob go, and try again.

**To go back**, write LILYGO's own, `tembed-factory` in [LilyGoLib, firmware](https://github.com/Xinyuan-LilyGO/LilyGoLib/tree/master/firmware), or
[ATS-Mini](https://github.com/esp32-si4732/ats-mini) if yours has the radio.

## Connect it to Etere.AI

| | |
|---|---|
| **Mac** | Switch on *Settings > Terminal* in [Etere.AI](https://etereai.com), plug in the cable and, with [Node 18](https://nodejs.org) or later, run the two lines below. Leave the second one running |
| **Android** | Plug it in the phone's USB-C and open Etere.AI. Nothing to install |
| **No radio, no board** | [The simulator](https://etereai.com/esp32-simulator/) runs this very firmware in the browser |

```sh
curl -L https://github.com/etere-ai/etere-diy/archive/refs/tags/v0.3.4.tar.gz | tar xz
node etere-diy-0.3.4/mac/etere-diy.mjs
```

## Wiring and pins

[![Wiring and pins](wiring.svg)](wiring.svg)

Nothing to solder. The pins are from LILYGO's own [pin_config.h](https://github.com/Xinyuan-LilyGO/T-Embed/blob/main/examples/factory/pin_config.h). Tables: [docs/pins.md](../../docs/pins.md#lilygo-t-embed). The drawing comes out of [boards.json](../boards.json) and a script compares it with the
firmware's own [board.h](../../firmware/main/board.h).

## Change it

The firmware is C for ESP-IDF 5.5, MIT: [firmware/main](../../firmware/main). `scripts/build.sh embed` makes the file above, and
`node simulator/server/cli.mjs run embed` tries it without the board. What travels on the cable is in [docs/protocol.md](../../docs/protocol.md): a
program or a firmware of yours can speak it too.
