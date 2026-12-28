# Etere Dial

A tuning knob, four keys and a display on a USB cable. **Simulated, not built yet**: see [what is proven](../../README.md#what-is-proven-and-what-is-not).

![Etere Dial, rendered from the files of this folder](photo.jpg)

- Knob, turned: tunes. Slowly one step a click, faster the more you spin it. Pushed: next step, the red line under the figures shows which.
- Knob, held for a second: turns the picture upside down, if your display sits the other way round. It is remembered.
- Keys, from the left: POWER, MODE, SCAN (held: next station), SAVE.

## Parts

[BOM.csv](BOM.csv). An ESP32-S3-DevKitC-1 with its pins soldered, any memory size; the red 2.8 inch 320 x 240 display with ILI9341 and 14
pins; a bare EC11 encoder with push; four 12 mm buttons; a 220 ohm resistor; jumper wires. The touch of the display is not used.

## Wiring

![Wiring](wiring.svg)

Everything is on one side of the ESP32 board. The resistor goes in the violet wire of the display's light. Plug the cable in the socket
marked USB, not UART. If the knob turns the wrong way, swap A and B.

## Circuit board

![The board, front and back](pcb/board.jpg)

It takes the place of the loose wires, and you can do without it. 37 x 58 mm, two layers. It goes on the pins of the ESP32-S3-DevKitC-1,
the end marked USB towards the sockets, and carries the resistor and the headers for display, encoder and keys. Send
[etere-dial-gerber.zip](pcb/etere-dial-gerber.zip) to any maker of circuit boards, or open [etere-dial.kicad_pcb](pcb/etere-dial.kicad_pcb)
in KiCad 10. The distance between its rows is that of Espressif's board: measure a copy before you order.

Drawn by `../pcb.py`, which asks KiCad to check it: no rule broken, nothing left unconnected, and `../case.py`
finds room for it in the case. **Nobody has ordered one yet**: look at the board in KiCad before you pay for it.

## Case

![All the parts](parts.jpg)


`case/shell.stl` with its front on the bed, `case/back.stl` with its outer face on the bed, `case/knob.stl` with its top on the bed. No
supports, 0.2 mm layers. The display goes on its four pillars with M2.5 x 6 screws, pins at the left seen from the front. The ESP32 board
lies on the back plate, sockets towards the plate and out of the side opening, with cable ties. Four M3 x 10 screws close it.
Boards from other makers can be shorter or have their sockets elsewhere: measure before printing, the sizes are at the top of `../case.py`.
