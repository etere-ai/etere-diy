# The LILYGO T-Embed SI4732 with Etere.AI

A shortwave and FM receiver in the hand: the [T-Embed SI4732](https://lilygo.cc/products/t-embed-si4732) is a T-Embed with a Si4732 on it. It
**keeps its own firmware**, [ATS-Mini](https://github.com/esp32-si4732/ats-mini), open source, and Etere.AI drives it by Bluetooth or Wi-Fi:
frequency, mode and S meter on the big screen. **Simulated, not tried on a real one yet**.

![Rendered, not a photo](photo.jpg)

![Its display with ATS-Mini 2.51, from the simulator](../../docs/embed4732.png)

**In your language**: [the page of the ATS-Mini](https://etereai.com/ats-mini/), in 34 languages.

## Connect it to Etere.AI

On iPhone, iPad and Mac, with ATS-Mini 2.51 or later.

| | On the radio | In Etere.AI |
|---|---|---|
| **Bluetooth**, from 3.3.3 | *Settings > Bluetooth > CAT TS-2000* | *Settings > My radio > ATS-Mini > Bluetooth*, then *Listen to my radio* |
| **Wi-Fi**, from 3.3.2 | *Settings > Wi-Fi > Connect*, then *Settings > TCP Port > CAT TS-2000* | *Settings > My radio > ATS-Mini > Wi-Fi*: `ats-mini.local`, port 60000 |

The sound comes out of the radio. The radio takes one program at a time and has no password: switch its Bluetooth off when you do not need it.

## Try it without the board

`node simulator/server/cli.mjs run embed4732`, or [in the browser](https://etereai.com/esp32-simulator/): the official 2.51 on a simulated
board, with a simulated Si4732 that hears made-up stations. The first screen has the
address of its manual: push the knob to go on, then turn it, and push it again for the menu.

## Write its firmware

The file for this board is `ats-mini-v2.51-lilygo-t-embed.zip`, or the newer one, in
[their releases](https://github.com/esp32-si4732/ats-mini/releases):

```sh
pip install esptool
esptool.py --chip esp32s3 write_flash 0 ats-mini.ino.merged.bin
```

Not found? Hold the knob down, press RST at the back, let the knob go, and try again.

**As a knob for Etere.AI instead**: the board is a T-Embed underneath, and takes [our firmware for the T-Embed](../embed). The receiver
sleeps then. To come back, write the file above again.

## Wiring and pins

[![Wiring and pins](wiring.svg)](wiring.svg)

Nothing to solder. Tables: [docs/pins.md](../../docs/pins.md#lilygo-t-embed-si4732). The drawing comes out of [boards.json](../boards.json) from LILYGO's pin map and the source of ATS-Mini.

## Whose work this is

ATS-Mini is by its community, MIT with a GPL part: [the notice](../../simulator/firmware/README.md). We are not part of it, nor of LILYGO.
