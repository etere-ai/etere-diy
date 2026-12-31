# Wemos D1 mini, a display and a knob

The smallest way into the ESP8266: a board of 34 x 26 mm with Wi-Fi, an SSD1306 display of 128 x 64 dots and a KY-040 encoder module. Everything goes on a breadboard: nothing to solder if the pins of the modules
are already on. **Simulated, not tried on a real one yet.**

![Rendered, not a photo](photo.jpg)

![The two sides of the board. Rendered, not a photo](board.jpg)

![Wiring](wiring.svg)

| From | To | Wire |
|---|---|---|
| 3V3 | display VCC, encoder + | red |
| G | display GND, encoder GND | black |
| D1, GPIO5 | display SCL | yellow |
| D2, GPIO4 | display SDA | green |
| D5, GPIO14 | encoder CLK | blue |
| D6, GPIO12 | encoder DT | violet |
| D7, GPIO13 | encoder SW | orange |

- The ESP8266 works at 3.3 V: display and encoder take their power from **3V3**, never from 5V.
- D3, D4 and D8 decide how the chip starts, so nothing is wired to them. The blue LED of the board is on D4, lit when low.
- Some displays have GND and VCC the other way round: go by what is printed on yours.
- With Etere.AI on a Mac, the port has to be named, because behind an adapter like this one there can be a transceiver: `node mac/etere-diy.mjs --port /dev/cu.usbserial-...`. The sketch has to speak [the protocol](../../docs/protocol.md).

The wiring comes from [circuit.json](circuit.json): `python3 hardware/draw.py` checks it and draws it again. The board in the pictures has the size, the
parts and the pins of the real one; the copper between them is drawn by us, it is not a file to have a board made from.
