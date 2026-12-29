# Etere Knob

A tuning knob and two keys on a USB cable. **Simulated, not built yet**: see [what is proven](../../README.md#what-is-proven-and-what-is-not).

![Etere Knob, rendered from the files of this folder](photo.jpg)

![The boards inside, wired. Rendered, not a photo](board.jpg)

| | Press | Hold |
|---|---|---|
| Knob, turned | Tunes. Slowly one step a click, faster the more you spin it | |
| Knob, pushed | Next step: 10 Hz, 100 Hz, 1, 5, 10 kHz. The light winks one to five times | |
| SCAN | Scan, stop | Next mode |
| POWER | Radio on, off | Save the frequency in the memories |

The light: steady when Etere.AI answers, one short wink every two seconds when it does not.

## Parts

[BOM.csv](BOM.csv). An ESP32-C3 SuperMini, a bare EC11 encoder with push, two MX key switches, some wire. No
resistors: the chip has its own.

## Wiring

![Wiring](wiring.svg)

Read the names printed on your board: copies differ. If the knob turns the wrong way, swap A and B.

## Circuit board

![The board, front and back](pcb/board.jpg)

It takes the place of the loose wires, and you can do without it. 50 x 40 mm, two layers. The encoder is soldered on it, a cable of six
wires goes to the ESP32 board and one of two to each key. Send [etere-knob-gerber.zip](pcb/etere-knob-gerber.zip) to any maker of
circuit boards, or open [etere-knob.kicad_pcb](pcb/etere-knob.kicad_pcb) in KiCad 10.

Drawn by `../pcb.py`, which asks KiCad to check it: no rule broken, nothing left unconnected, and `../case.py`
finds room for it in the case. **Nobody has ordered one yet**: look at the board in KiCad before you pay for it.

## Front plate

`plate/` has one drawing in three forms, made by `../plate.py`: layer CUT is the outline and the holes, layer PRINT the white.

- [DXF](plate/etere-knob-plate.dxf) and [SVG](plate/etere-knob-plate.svg), in millimetres, for a shop that cuts, colours and prints metal. This is
  the way to the brushed graphite of the picture.
- [Gerber](plate/etere-knob-plate-gerber.zip) for a maker of circuit boards: one layer, aluminium, 1.6 mm, black solder mask, white print. No copper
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
their wires. SCAN is key 1, POWER key 2. Four M3 x 10 screws close the back. The board stands in the holder on the back plate, USB in the opening, with a
cable tie. Before closing: push the encoder and both keys, and look at the light.
