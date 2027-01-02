# Etere Dial on a LILYGO T-LoRa Pager

The [T-LoRa Pager](https://lilygo.cc/products/t-lora-pager) has a wide display and a wheel under the thumb: with this firmware it tunes
Etere.AI. Write it, plug in the cable. **Simulated, not tried on a real one yet**: see
[what is proven](../../README.md#what-is-proven-and-what-is-not).

![Rendered, not a photo](photo.jpg)

![The display, tuning and with the row of keys open](../../docs/pager.png)

**In your language**: [the page of every build](https://etereai.com/hardware/diy/), in 34 languages, writes the firmware from the browser too.

- Wheel, turned: tunes. Slowly one step a click, faster the more you spin it. Pushed: next step, the line under the figures shows which.
- Wheel, held for a second: a row of keys opens. Turn to choose, push to do it: MODE, SCAN, NEXT station, SAVE, ON or OFF, FLIP. Held
  again, or left alone for six seconds, it closes. FLIP turns the picture upside down, and is remembered.
- Keyboard, LoRa, GPS and NFC stay off: this firmware does not use them, and transmits nothing.

## Which one

Any T-LoRa Pager, whatever its LoRa chip and its band: display and wheel are the same. **It takes the place of what is on it**, Meshtastic
included: see how to go back below.

## Write the firmware

The short way: [from the page](https://etereai.com/hardware/diy/#write), with Chrome or Edge on a computer. By hand, with
[Python](https://www.python.org) and the file from [the latest release](https://github.com/etere-ai/etere-diy/releases/latest):

```sh
pip install esptool
esptool.py --chip esp32s3 write_flash 0 etere-pager-0.3.6.bin
```

Not found? The three keys are at the bottom, beside the USB: hold BOOT, press RESET, let BOOT go, and try again.

**To go back**, write LILYGO's own, in [LilyGoLib, firmware](https://github.com/Xinyuan-LilyGO/LilyGoLib/tree/master/firmware): the file
`tlora-pager` with the name of your LoRa chip, at address 0 as above. Or [Meshtastic](https://flasher.meshtastic.org).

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

## Wiring and pins

[![Wiring and pins](wiring.svg)](wiring.svg)

Display, LoRa, NFC and card share one bus: the firmware holds the other three silent. Nothing to solder. Tables: [docs/pins.md](../../docs/pins.md#lilygo-t-lora-pager). The drawing comes out of [boards.json](../boards.json) and a script compares it with the
firmware's own [board.h](../../firmware/main/board.h).

## Change it

The firmware is C for ESP-IDF 5.5, MIT: [firmware/main](../../firmware/main). `scripts/build.sh pager` makes the file above, and
`node simulator/server/cli.mjs run pager` tries it without the board. What travels on the cable is in [docs/protocol.md](../../docs/protocol.md): a
program or a firmware of yours can speak it too.

## Whose work this is

Pins and the order of the display's lines are from LILYGO's [LilyGoLib](https://github.com/Xinyuan-LilyGO/LilyGoLib), MIT. The case in the
picture is theirs too, from the files they publish for printing it: [case/](case/), under [their licence](case/LICENSE). The rest is ours.
