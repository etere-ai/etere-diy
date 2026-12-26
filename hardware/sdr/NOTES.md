# SDR: where the numbers come from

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

## Choices

- A clock four times as fast and a divider, not the phase register of the Si5351: one way for the whole range.
- The Si5351 also makes the ADC's clock and the PCM1808 is the I2S master: the ESP32-S3 needs only five pins, and its own clock
  never reaches the ADC.
- 96 kHz of band, or 48 when the USB cable does not carry it. The firmware goes down by itself.

## Not verified

- USB: 384 kB/s fits the 12 Mbit/s bus on paper, but no measured rate was found. One Espressif issue reports 50 KiB/s with TinyUSB, from computer to board (espressif/idf-extra-components, issue 311). Measure board to Mac before anything else.
- The ADC as master and the ESP32-S3 as slave: compiled with ESP-IDF, never run with a real ADC.
- Module boards: supply pins, input capacitors, and whether MD0/MD1 are tied to ground. Measure before wiring them to 3.3 V: a hard tie would be a short.
- The PCM1808 may see less than 4.5 V after the board's diode and R18.
- Noise and overload are not in the simulation.
- Sign and order of I and Q: if stations are mirrored, start `etere-diy --swap`.
