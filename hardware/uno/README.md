# Arduino Uno, a display and a knob

The board most people begin with, an SSD1306 display of 128 x 64 dots and a KY-040 encoder module. Everything goes on a breadboard: nothing to solder if the pins of the modules
are already on. **Simulated, not tried on a real one yet.**

![Rendered, not a photo](photo.jpg)

![The two sides of the board. Rendered, not a photo](board.jpg)

![Wiring](wiring.svg)

| From | To | Wire |
|---|---|---|
| 5V | display VCC, encoder + | red |
| GND | display GND, encoder GND | black |
| A5 | display SCL | yellow |
| A4 | display SDA | green |
| 2 | encoder CLK | blue |
| 3 | encoder DT | violet |
| 4 | encoder SW | orange |

- Pins 2 and 3 are the only two of the Uno that wake the program by themselves (interrupts): the knob is there so that no click is lost.
- Pins 0 and 1 belong to the USB line, so nothing is wired to them. The LED of the board is on 13.
- The display must be a module that takes 5 V, as most with four pins do: read the page of the shop. If it says 3.3 V only, it needs a level shifter.
- Arduino is a trademark of Arduino SA. This project is not theirs.
- With Etere.AI on a Mac, `node mac/etere-diy.mjs` finds an Uno R3 by itself. A copy with a CH340 for its USB has to be named: `--port /dev/cu.usbserial-...`. The sketch has to speak [the protocol](../../docs/protocol.md).

The wiring comes from [circuit.json](circuit.json): `python3 hardware/draw.py` checks it and draws it again. The board in the pictures has the size, the
parts and the pins of the real one; the copper between them is drawn by us, it is not a file to have a board made from.
