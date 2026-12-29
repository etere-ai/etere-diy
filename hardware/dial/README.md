# Etere Dial

A tuning knob, four keys and a display on a USB cable. **Simulated, not built yet**: see [what is proven](../../README.md#what-is-proven-and-what-is-not).

![Etere Dial, rendered from the files of this folder](photo.jpg)

![The boards inside, wired. Rendered, not a photo](board.jpg)

- Knob, turned: tunes. Slowly one step a click, faster the more you spin it. Pushed: next step, the red line under the figures shows which.
- Knob, held for a second: turns the picture upside down, if your display sits the other way round. It is remembered.
- Keys, from the left: POWER, MODE, SCAN (held: next station), SAVE.

## Parts

[BOM.csv](BOM.csv). An ESP32-S3-DevKitC-1 with its pins soldered, any memory size; the red 2.8 inch 320 x 240 display with ILI9341 and 14
pins; a bare EC11 encoder with push; four MX key switches; a 220 ohm resistor; jumper wires. The touch of the display is not used.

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

## Front plate

`plate/` has one drawing in three forms, made by `../plate.py`: layer CUT is the outline and the holes, layer PRINT the white.

- [DXF](plate/etere-dial-plate.dxf) and [SVG](plate/etere-dial-plate.svg), in millimetres, for a shop that cuts, colours and prints metal. This is
  the way to the brushed graphite of the picture.
- [Gerber](plate/etere-dial-plate-gerber.zip) for a maker of circuit boards: one layer, aluminium, 1.6 mm, black solder mask, white print. No copper
  is left on it, so say in the order that it is a front plate. It comes out black, not brushed. Ask first whether they do black on aluminium.
- The square holes are 14 mm, and Cherry allows 0.05 either way: tell the shop. The little rounds in their corners are the cutter's. If the
  switches are loose, a drop of glue holds them; if they are tight, file.

**Nobody has ordered one yet.**

## Case

![All the parts](parts.jpg)

The knob is two parts: the printed skirt, `case/knob.stl`, and a cap of aluminium glued in it. For the lathe: 35.0 mm wide, 7.3 high, edge
bevelled 0.9, in its back a hole of 6.6 mm, 5.2 deep, in the middle for the end of the shaft. The dimple for the finger is a 9 mm ball, 1.3 deep,
10.9 from the middle. `case/cap.stl` is the same part, to print if you have no lathe.

Every file already lies as it is printed, without supports: 0.2 mm layers, 0.12 for the caps `case/key-*.stl`, whose letters are 0.5 mm deep and
wait for white paint. Print one cap first and try it on a switch: the socket of the stem is the part that depends most on your printer.

The encoder goes in the printed front, its nut in the large hole of the plate. Screw the plate on with four M3 x 8, clip the switches in, then solder
their wires. The frame of the display, `case/bezel.stl`, sits in the window of the plate: thin double-sided tape holds it. The display goes on its four pillars with M2.5 x 6 screws, pins at the left seen from the front. The ESP32 board
lies on the back plate, sockets towards the plate and out of the side opening, with cable ties. Four M3 x 10 screws close it.
Boards from other makers can be shorter or have their sockets elsewhere: measure before printing, the sizes are at the top of `../case.py`.
