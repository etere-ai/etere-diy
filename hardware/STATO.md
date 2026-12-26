# State of the Knob and Dial hardware, 26 December 2026

Work stopped halfway, on request (usage limit). This covers `knob/`, `dial/` and `common/` only, not `sdr/`.
Nobody has built either controller, and no checker script exists yet.

## Done

- `common/modules.json`: pin order of every bought module, with sources.
- `knob/circuit.json`, `dial/circuit.json`: the netlists, single source for the drawings to come.
- `knob/BOM.csv`, `dial/BOM.csv`: parts. Prices only where one was seen on a page on 26/12/2026; the others are empty.

## Missing

- `schematic.svg` and `wiring.svg` for both, and the script that draws them from `circuit.json`.
- The checker (netlist against `docs/pins.md`, single-pin nets, forbidden pins). The netlists were written from
  `docs/pins.md` by hand; a throwaway script checked only that they are coherent (see the end of this file).
- Cases: parametric source, STL, watertight, clearance and overhang checks, pictures.
- Both README files, with the notice that nobody has built it yet.

## Read in the sources

| Fact | Source |
|---|---|
| C3 SuperMini, USB up, component side. Left: 5 6 7 8 9 10 20 21. Right: 5V G 3.3 4 3 2 1 0. Two pictures agree | mischianti.org and espboards.dev, links in `modules.json` |
| C3 SuperMini: 22.5 x 18 mm, pin rows 15.24 mm apart. Blue LED on GPIO8 | mischianti.org size drawing, espboards.dev |
| DevKitC-1: J1 and J3 order, same in v1.0 and v1.1. Every pin the Dial uses is on J1, except the ground on J3 pin 1 | Espressif guide and schematics, links in `modules.json` |
| DevKitC-1: PCB 62.74 x 25.4 mm, pins 1.27 mm from the edge, 8 mm free of pins at the USB end | dl.espressif.com, DXF_ESP32-S3-DevKitC-1_V1.1_20220429.pdf and the V1 one |
| DevKitC-1: RGB LED on GPIO48 in v1.0, on **GPIO38 in v1.1**. Micro-USB sockets, native one marked USB | same drawings and schematics |
| DevKitC-1: both USB sockets feed the 5V pin through a 1N5819 diode in both schematics, but the v1.0 guide says the native port "cannot output 5 V to peripherals" | Espressif schematics, v1.0 guide |
| Display MSP2807: pins 1 to 14 are VCC GND CS RESET DC SDI SCK LED SDO T_CLK T_CS T_DIN T_DO T_IRQ | lcdwiki.com |
| Display supply 3.3 to 5 V, logic 3.3 V, 0.31 W. Jumper J1 on its back: open for 5 V, bridged for 3.3 V | lcdwiki.com page and schematic |
| Display LED pin drives an S8050 transistor through 1 k, so on this board a GPIO can drive it | lcdwiki.com schematic |
| Display: PCB 86 x 50 mm, 3.2 mm holes at 76.08 x 44 mm, 3 mm from the edge opposite the header. Lit area 57.6 x 43.2 mm, starting 9.3 mm from that same edge and 3.4 mm from the side. 5.6 mm thick without header | lcdwiki.com, MSP2807_Size.pdf |
| EC11: pins A C B on one side (C common), D E for the push. Bushing M7 x 0.75, shaft 6 mm, 4.5 mm over the flat | Bourns PEC11R datasheet, Alps EC11 catalogue |
| EC11 (Alps EC11B with push): body 11.7 mm wide and 6.7 mm deep, bushing 7 mm, shaft 20 mm, flat 10 mm, push travel 0.5 mm. Bourns body 12.5 x 13.4 mm | same |
| Button PBS-33B: 12 mm hole, 17.5 mm head, "normally open (typical)" | alpha3dlab.com product page |

## Choices made here, not in the brief

- Display VCC goes to 3V3, not 5V: whatever the state of J1, the display cannot be overfed. The vendor schematic wants J1
  bridged for 3.3 V. That it also works with J1 open is an assumption.
- R1, 220 ohm, in the LED wire (GPIO13). The vendor schematic does not need it. Search results (forum posts, not opened)
  say that some red boards have no transistor and draw about 40 mA; there the resistor protects the GPIO, but the
  screen will be dim and needs a transistor, or LED tied to 3V3.
- One ground wire from J3 pin 1, passed from part to part. J1 pin 22 is a ground too.

## Doubts a builder could trip over

- Board copies differ: always read the print on your own board. Copies of the DevKitC-1 can have other sizes (a 56.5 mm
  one was found) and USB-C.
- `docs/pins.md` lists GPIO38 as free for the SDR build and GPIO48 as the LED. On a v1.1 board GPIO38 is the LED. The Dial
  uses neither. `docs/pins.md` belongs to the main session and was not touched.
- EC11 encoders come with different detents and pulses per turn, and some with a shorter bushing: the firmware step and the
  panel thickness depend on it. If the knob turns the wrong way, swap A and B.
- Depth of the PBS-33B behind the panel was not found. The 28 mm in the BOM is the limit planned for the case.
- The Adafruit encoder showed no stock when its price was read.

## Case plan, nothing modelled or tried

- Shell in one piece: panel leaning back 20 degrees, four walls, open at the rear. Printed with the panel on the bed, so
  holes are vertical and walls lean by 20 degrees. Flat rear plate with four M3 screws and the USB opening. Knob apart.
- Panel 2.8 mm, walls 2.4 mm. Knob about 112 wide x 62 high x 62 mm deep. Dial about 168 x 84 x 82 mm.
- Tuning knob about 50 mm across, D bore, 2 mm above the panel to leave room for the push.
- Dial: ESP32 board upside down on a strip (pins up), at the right behind the encoder, clear of the buttons. Cable tie over
  the 8 mm without pins at the USB end.
- Display behind the panel on four bosses 4.2 mm high, at most 6 mm across (the glass starts 3.4 mm from the hole centres).
  The side the header is on decides the rotation in the firmware: to be agreed with the main session.

## Checked by script (one-off, not kept)

In both netlists every pin of every module is either in one net or listed as unconnected, never twice. No net has a single
pin. Both BOM files parse.
