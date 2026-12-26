# Where the SDR build stands (26 December 2026)

Work stopped early at a usage limit. The design choices are made, the numbers are not proven.

## Done

- `circuit.json`: full first netlist. `check_netlist.py` checks it (single pins, doubles, open chip pins, `docs/pins.md`) and writes `BOM.csv`.
- `PRIOR-ART.md`.

## Read in datasheets

| Fact | Source |
|---|---|
| Phase offset register is 7 bits, one step is a quarter of a VCO period. With a 600 MHz VCO, 90 degrees direct stops at 600/127 = 4.72 MHz | [AN619](https://www.skyworksinc.com/-/media/Skyworks/SL/documents/public/application-notes/AN619.pdf) section 6, registers 165 to 170 |
| Output divider 8 to 2048 fractional, integer mode only for even values | AN619 section 4.1 |
| CBTLV3253: 5 ohm typical at 0 V, 10 at 2.4 V; enable 4 ns max, disable 5.5 ns max at 3.3 V; pinout and truth table | [TI SCDS039K](https://www.ti.com/lit/ds/symlink/sn74cbtlv3253.pdf) |
| 74HC4066: turn-on 21 ns typical, 36 max at 4.5 V. A quarter period at 28 MHz is 8.9 ns, so it is ruled out | [TI](https://www.ti.com/lit/ds/symlink/sn74hc4066.pdf) |
| LVC74A: 150 MHz to 85 C at 3.3 V; 5.2 ns delay plus 3 ns setup fits the 8.33 ns of 120 MHz, barely | [TI SCAS287W](https://www.ti.com/lit/ds/symlink/sn74lvc74a.pdf) |
| PCM1808: 4.5 to 5.5 V analogue, 2.7 to 3.6 V digital, 8 to 96 kHz, clock 256/384/512 fs, 3 Vpp input, 60k. MD1 = MD0 = high is master at 256 fs, FMT low is I2S 24 bit, 64 BCK per frame. Slave mode refuses 32 BCK | [TI SLES177B](https://www.ti.com/lit/ds/symlink/pcm1808.pdf) |
| MCP6022: 10 MHz, 8.7 nV/rtHz, rail to rail, 2.5 to 5.5 V, DIP-8 | [Microchip DS20001685E](https://ww1.microchip.com/downloads/en/DeviceDoc/20001685E.pdf) |
| ESP32-S3 I2S as slave needs a module clock of at least 8 times BCK | ESP32-S3 Technical Reference Manual, I2S chapter |
| GPIO1, 2, 42, 41, 40 are neighbours on header J3. GPIO38 is the RGB LED on board v1.1, GPIO48 on v1.0. GPIO47 can be 1.8 V on some modules | Espressif DevKitC-1 guides v1.0 and v1.1, ESP32-S3 datasheet |

## Choices (made by Claude, not confirmed by Andrea)

- 4x clock and divider instead of the Si5351 phase register: one method over the whole range, no phase trick below 4.72 MHz.
- The Si5351 also makes the ADC clock and the PCM1808 is I2S master, so the ESP32-S3 needs only 5 pins and its own clock does not reach the ADC.
- 96 kHz wanted, 48 kHz as the fallback.

## Firmware needs

- I2C: SDA GPIO1, SCL GPIO2, Si5351 at 0x60.
- CLK0 = 4 x F from PLLA: even integer divider, VCO 600 to 900 MHz, fractional PLL. Above 112.5 MHz on the output use divider 6. Phase offset 0.
- CLK2 = 256 x fs from PLLB: 24.576 MHz for 96 kHz, 12.288 MHz for 48 kHz. Never reset PLLB when tuning. CLK1 off.
- I2S receive, slave, standard format, 32 bit slots, 24 bit data, stereo: BCK GPIO42, WS GPIO41, DIN GPIO40, no MCLK pin. Keep the top 16 bits. Left is I.
- USB on the native port. 96 kHz needs 384 kB/s plus headers, 48 kHz 192 kB/s. A serial bridge chip is too slow.

## Not verified

- USB: 384 kB/s fits the 12 Mbit/s bus on paper, but no measured rate was found. One Espressif issue reports 50 KiB/s with TinyUSB, from computer to board (espressif/idf-extra-components, issue 311). Measure board to Mac before anything else.
- I2S slave in ESP-IDF was not checked, only the chip manual.
- Module boards: supply pins, input capacitors, and whether MD0/MD1 are tied to ground. Measure before wiring them to 3.3 V: a hard tie would be a short.
- The PCM1808 may see less than 4.5 V after the board's diode and R18.
- Gain (about 45), detector capacitors and filter values are hand calculations. The filters assume 50 ohm at both ends, which the detector does not promise.
- Sign and order of I and Q.

## Missing

1. `simulate.py` with results and plot. ngspice 47 is installed; no simulation has been run.
2. `schematic.svg` and the script that draws it.
3. Final values, prices (none collected), build and bring-up steps in the README.
