# Etere Dial on a LILYGO T-Embed

The Dial with nothing to build: the [T-Embed](https://www.lilygo.cc/products/t-embed) is a small box with an ESP32-S3, a colour display
and a knob that is also a key. Write the firmware, plug in the cable. **Simulated, not tried on a real one yet**: see
[what is proven](../../README.md#what-is-proven-and-what-is-not).

![Rendered, not a photo](photo.jpg)

![The two sides of the board, without the case. Rendered, not a photo](board.jpg)

![The display, tuning and with the row of keys open](../../docs/embed.png)

- Knob, turned: tunes. Slowly one step a click, faster the more you spin it. Pushed: next step, the red line under the figures shows which.
- Knob, held for a second: a row of keys opens. Turn to choose, push to do it: MODE, SCAN, NEXT station, SAVE, ON or OFF, FLIP. Held again,
  or left alone for six seconds, it closes. FLIP turns the picture upside down, and is remembered.

## Which T-Embed

The first T-Embed, with the ST7789 display of 320 x 170, sold bare, with the SI4732 radio shield or with others. The shields are not used:
the radio is Etere.AI, on the Mac. The **T-Embed CC1101** is another board with other pins: this firmware is not for it.

## Write it

From [the page](https://etereai.com/hardware/diy/#write), or by hand:

```sh
esptool.py --chip esp32s3 write_flash 0 etere-embed-0.3.0.bin
```

This takes the place of the firmware on the board, ATS-Mini's included. To go back, write that one again from
[its own page](https://github.com/esp32-si4732/ats-mini). If the T-Embed is not found, hold the knob down, press RST at the back, let the knob go and
try again.

## Pins

From LILYGO's own [pin_config.h](https://github.com/Xinyuan-LilyGO/T-Embed/blob/main/examples/factory/pin_config.h). In [docs/pins.md](../../docs/pins.md).
