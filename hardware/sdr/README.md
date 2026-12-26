# Etere SDR

A shortwave receiver, 0.5 to 30 MHz, that sends a slice of the band to the Mac over USB. **It works in simulation. Nobody has built it
yet**, so this is a design to try on a bench, not a kit: two chips are surface mount and one clock runs at up to 120 MHz.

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

## Files

`circuit.json` is the netlist, and the schematic, the parts list ([BOM.csv](BOM.csv)) and the simulation are made from it: `check_netlist.py`,
`draw.py`, `simulate.py`. [NOTES.md](NOTES.md) says where the numbers come from, [PRIOR-ART.md](PRIOR-ART.md) who did it before.
