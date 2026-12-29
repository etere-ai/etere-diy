# Etere SDR

A shortwave receiver, 0.5 to 30 MHz, that sends a slice of the band to the Mac over USB. **It works in simulation. Nobody has built it
yet**, so this is a design to try on a bench, not a kit: two chips are surface mount and one clock runs at up to 120 MHz.

![Rendered, not a photo](photo.jpg)

![Schematic](schematic.svg)

The aerial goes through a low-pass to a detector: four switches that open one after the other, once for each wave of the wanted station.
What is left on their capacitors is the station itself, brought down to sound, in two halves a quarter of a wave apart. A stereo ADC turns
the two halves into numbers, and the ESP32-S3 hands them to the Mac. The rest of the radio is Etere.AI.

## What the simulation says

[RESULTS.md](RESULTS.md), made by `simulate.py`: about 30 dB of gain from 1.8 to 28 MHz, and a band that is flat within 1 dB up to 40 kHz each side.

## Limits

- The detector also hears three and five times the wanted frequency. Set the low-pass switch to the lowest position above your band.
- The input is simple: next to a strong broadcast station it will overload. The ADC is full at about -23 dBm.
- Expect false signals near 24.576 MHz and 25 MHz, where its own clocks are.
- Whether the USB port of the ESP32-S3 carries 96 kHz of band is not measured. If it does not, the firmware goes down to 48.

## Before you wire it

- Module boards with the PCM1808 differ. Measure whether MD0 and MD1 are tied to ground: if they are, wiring them to 3.3 V is a short.
  Cut the tie first.
- Power the Si5351 module from 3.3 V, so that its pull-ups never bring 5 V to the ESP32.
- Solder it over a ground plane, short wires, each 100 nF next to its chip. A breadboard is no home for this clock.
- Put it up in steps: ESP32 and Si5351 alone (`etere-diy` complains if the Si5351 does not answer), then the divider, then the rest.

## Case

![The case, open](case/case.png)

`case/tray.stl` with its floor on the bed, `case/lid.stl` with its outer face on the bed. No supports. It has not been printed yet.

- It takes a copper clad board of 150 x 100 mm, held by four M3 screws, 5 mm in from its corners. The end walls are held to the lid by M3 screws
  too: M3 x 8 at the plate's end, where two more go into the tray, M3 x 6 at the other.
- One end is a flat wall for the front plate, with a 9.6 mm hole for a BNC and a 10.2 mm one for a rotary switch, 30 mm of room behind
  them. Plate and wall are 4 mm together: check that the thread of both is long enough. The knob is a bought one, about 22 mm wide, for the shaft
  of your switch. The other has the opening for
  the ESP32's USB sockets: put the ESP32 in the middle of that side, sockets flush with the edge of the board.
- Nothing on the board may stand higher than 14 mm in the corners and 23 mm elsewhere.
- Plastic does not keep noise out. Line the inside with copper tape joined to the board's ground, away from everything else.

The front plate: `plate/` has one drawing in three forms, made by `../plate.py`: layer CUT is the outline and the holes, layer PRINT the white.

- [DXF](plate/etere-sdr-plate.dxf) and [SVG](plate/etere-sdr-plate.svg), in millimetres, for a shop that cuts, colours and prints metal. This is
  the way to the brushed graphite of the picture.
- [Gerber](plate/etere-sdr-plate-gerber.zip) for a maker of circuit boards: one layer, aluminium, 1.6 mm, black solder mask, white print. No copper
  is left on it, so say in the order that it is a front plate. It comes out black, not brushed. Ask first whether they do black on aluminium.
- Its three marks are 30 degrees apart, as on common rotary switches: check yours. **Nobody has ordered one yet.**

Measure your own parts first: the sizes are in `../case.py`, which stops if two parts touch.

## Files

`circuit.json` is the netlist, and the schematic, the parts list ([BOM.csv](BOM.csv)) and the simulation are made from it: `check_netlist.py`,
`draw.py`, `simulate.py`. [NOTES.md](NOTES.md) says where the numbers come from, [PRIOR-ART.md](PRIOR-ART.md) who did it before.
