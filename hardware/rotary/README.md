# Etere Dial on an Elecrow CrowPanel 1.28 inch Rotary

The Dial as one round knob: the [CrowPanel Rotary](https://www.elecrow.com/crowpanel-1-28inch-hmi-esp32-rotary-display-240-240-ips-round-touch-knob-screen.html)
is an ESP32-S3 with a round colour display and a metal ring that turns and pushes. Write the firmware, plug in the cable.
**Simulated, not tried on a real one yet**: see [what is proven](../../README.md#what-is-proven-and-what-is-not).

![Rendered, not a photo](photo.jpg)

![The two sides of the board, without the case. Rendered, not a photo](board.jpg)

![The display, tuning and with the row of keys open](../../docs/rotary.png)

- Ring, turned: tunes. Slowly one step a click, faster the more you spin it. Pushed: next step, the red line under the figures shows which.
- Ring, held for a second: the keys open. Turn to choose, push to do it: MODE, SCAN, NEXT station, SAVE, ON or OFF, FLIP. Held again, or
  left alone for six seconds, they close. FLIP turns the picture upside down, and is remembered.
- The bars round the edge are the S meter, red above S9.

## Which one

The 1.28 inch, 240 x 240 with an ESP32-S3. The 1.46 and 2.1 inch ones are other boards: this firmware is not for them.

## Write it

From [the page](https://etereai.com/hardware/diy/#write), or by hand:

```sh
esptool.py --chip esp32s3 write_flash 0 etere-rotary-0.3.0.bin
```

This takes the place of Elecrow's demo. To go back, write the one in the `factory_firmware` folder of
[Elecrow's repository](https://github.com/Elecrow-RD/CrowPanel-1.28inch-HMI-ESP32-Rotary-Display-240-240-IPS-Round-Touch-Knob-Screen).
If the board is not found, hold BOOT, press RESET, let BOOT go and try again.

## The cable

The firmware answers both on the chip's own USB and on its serial line, because the board's sockets carry the two of them. On the USB the Mac
program finds it by itself. Behind a USB to serial adapter the port has another name, and it has to be told:

```sh
node mac/etere-diy.mjs --port /dev/cu.wchusbserial1101
```

It is not tried by itself because such a port may belong to a transceiver, and opening it can key the transmitter.

## Pins

From Elecrow's schematic. In [docs/pins.md](../../docs/pins.md). None of Elecrow's code is in this firmware.
