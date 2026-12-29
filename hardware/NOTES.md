# Knob and Dial: where the numbers come from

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
| MX switch: 15.6 mm square, hole in the frame 14 +-0.05 mm square with corners of 0.3 mm at most, frame 1.5 +0.1 mm thick. From the frame's upper face: housing 6.6 mm up, stem 3.6 more, 5 mm down to the circuit board and 3.3 more for the pins. Travel 4 mm | Cherry, "Keymodule" catalogue of 2002, [farnell.com](https://www.farnell.com/datasheets/16916.pdf), page 6. The same 18.5 mm in all, 15.63 mm wide and 4 mm travel in the [MX2A data sheet](https://cdn.sparkfun.com/assets/f/4/4/1/4/MX2A_BLUE-Datasheet-EN_US.pdf) |
| Socket of a cap for the MX stem: a cross 4.1 mm long, arms 1.17 mm. Second hand, Cherry's own paper was not found | deskthority.net, thread on the stem |
| M3 button head, ISO 7380-1: head 5.7 mm wide, 1.65 high, 2 mm key | mcmaster.com and accu-components.com product pages |
| Aluminium circuit boards: one layer, 1.6 mm among the thicknesses, cutter 1.6 mm. White print on bare aluminium is said to be hard to see | [jlcpcb.com](https://jlcpcb.com/help/article/jlc-aluminum-substrates-are-now-available) help pages |

## Choices

- The display takes 3.3 V, not 5 V: whatever the state of its jumper J1, it cannot be overfed. The maker's schematic wants J1
  bridged for 3.3 V. That it also works with J1 open is an assumption: if the picture is faint, bridge it.
- R1, 220 ohm, in the wire of the display's light. The maker's board has a transistor there and does not need it. Some red boards
  are said not to: there the resistor protects the chip, and the picture is dim.
- The case leaves 0.5 mm around the lit area of the display. `case.py` stops if two parts touch, with the keys and the knob up and pushed down.
- The plate is 1.6 mm, the thickest Cherry allows and the usual one of an aluminium circuit board. The switches clip in it; the printed front
  behind it has 17 mm holes, room for their clips.
- A cutter of 1.6 mm cannot leave a corner of 0.3 mm, so it goes 0.23 mm past the sides there. The switch's 15.6 mm rim hides it.
- The encoder holds on to the printed front, not to the plate: its 7 mm of thread would hardly reach a nut through both. The plate has a 16 mm
  hole there, under the knob.
- The caps stay 5.4 mm above the plate and come down to 1.4: lower, they would hit the rim of the switch. Their top is at 12.4 mm.
- The skirt of the knob rests where the flat of the shaft begins, 5.6 mm above the plate, and holds on 5.4 mm of flat.

## Doubts a builder could trip over

- Board copies differ: always read the print on your own board. Copies of the DevKitC-1 can have other sizes (a 56.5 mm
  one was found) and USB-C.
- EC11 encoders come with different detents and pulses per turn, and some with a shorter bushing: the firmware step and the
  panel thickness depend on it. If the knob turns the wrong way, swap A and B.
- MX copies: some differ in the hold of their clips and in the stem. The cap's socket is drawn 4.1 mm with arms of 1.2 and 1.3 mm, a little loose for
  a printer that lays its lines wide. Nobody has printed one.
- The thickness of the switch's rim (1 mm) and the slope of its housing are guesses from Cherry's drawing. Try one cap before you print them all.
- The plate has never been cut. Boards are usually routed to a coarser tolerance than the 0.05 mm of the switch holes: ask before you order.
- The Adafruit encoder showed no stock when its price was read.
