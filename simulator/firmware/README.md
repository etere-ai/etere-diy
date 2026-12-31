# Firmware of others

`ats-mini-2.51-t-embed.bin` is **ATS-Mini 2.51** for the LILYGO T-Embed SI4732, as its authors publish it: the file
`ats-mini.ino.merged.bin` of `ats-mini-v2.51-lilygo-t-embed.zip`, without the empty flash at the end. We changed nothing in it.

- Its page, its manual and its releases: [esp32-si4732/ats-mini](https://github.com/esp32-si4732/ats-mini)
- The exact source it is built from: [tag v2.51](https://github.com/esp32-si4732/ats-mini/tree/v2.51)
- Licence: MIT, in [LICENSE-ats-mini](LICENSE-ats-mini). Its `Rotary` library is by Ben Buxton, GNU GPL version 3, in
  [LICENSE-GPL-3](LICENSE-GPL-3): with that in it, the program as a whole is given under the GPL, and the source is at the link above.

On a real T-Embed SI4732 write the one of their releases, which is newer when they have made a newer one.

## The sketches of the D1 mini and of the Uno

`d1mini/d1mini.bin` and `uno/uno.hex` are ours: [d1mini.ino](d1mini/d1mini.ino) and [uno.ino](uno/uno.ino), with the libraries Adafruit SSD1306
2.5.18, GFX 2.0.1 and BusIO 1.17.4 and the cores of Arduino for the [ESP8266, 3.1.2](https://github.com/esp8266/Arduino/tree/3.1.2) and for
[AVR, 1.8.8](https://github.com/arduino/ArduinoCore-avr/tree/1.8.8). To build them again:

```sh
arduino-cli compile -b esp8266:esp8266:d1_mini --output-dir out simulator/firmware/d1mini    # out/d1mini.ino.bin
arduino-cli compile -b arduino:avr:uno --output-dir out simulator/firmware/uno               # out/uno.ino.hex
```

In them are also the works of others, under their licences: both cores, [LGPL 2.1](LICENSE-LGPL-2.1), the SDK of Espressif in the first, for use
[on the ESP8266 only](LICENSE-espressif-esp8266-sdk), and the [libraries of Adafruit](LICENSE-adafruit).
