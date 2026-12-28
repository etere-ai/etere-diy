# Etere Knob

A tuning knob and two keys on a USB cable. **Simulated, not built yet**: see [what is proven](../../README.md#what-is-proven-and-what-is-not).

![Etere Knob, rendered from the files of this folder](photo.jpg)

| | Press | Hold |
|---|---|---|
| Knob, turned | Tunes. Slowly one step a click, faster the more you spin it | |
| Knob, pushed | Next step: 10 Hz, 100 Hz, 1, 5, 10 kHz. The light winks one to five times | |
| Key 1 | Scan, stop | Next mode |
| Key 2 | Radio on, off | Save the frequency in the memories |

The light: steady when Etere.AI answers, one short wink every two seconds when it does not.

## Parts

[BOM.csv](BOM.csv). An ESP32-C3 SuperMini, a bare EC11 encoder with push, two 12 mm buttons that close when pressed, some wire. No
resistors: the chip has its own.

## Wiring

![Wiring](wiring.svg)

Read the names printed on your board: copies differ. If the knob turns the wrong way, swap A and B.

## Circuit board

![The board, front and back](pcb/board.jpg)

It takes the place of the loose wires, and you can do without it. 50 x 40 mm, two layers. The encoder is soldered on it, a cable of six
wires goes to the ESP32 board and one of two to each button. Send [etere-knob-gerber.zip](pcb/etere-knob-gerber.zip) to any maker of
circuit boards, or open [etere-knob.kicad_pcb](pcb/etere-knob.kicad_pcb) in KiCad 10.

Drawn by `../pcb.py`, which asks KiCad to check it: no rule broken, nothing left unconnected, and `../case.py`
finds room for it in the case. **Nobody has ordered one yet**: look at the board in KiCad before you pay for it.

## Case

![All the parts](parts.jpg)


`case/shell.stl` with its front on the bed, `case/back.stl` with its outer face on the bed, `case/knob.stl` with its top on the bed. No
supports, 0.2 mm layers. Four M3 x 10 screws close the back. The board stands in the holder on the back plate, USB in the opening, with a
cable tie. Before closing: push the encoder and both buttons, and look at the light.
