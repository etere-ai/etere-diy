# SDR build

**Unfinished. Nobody has built this, and it has not been simulated yet. Do not buy parts from this list.**

The aim is a receive-only I/Q receiver for 0.5 to 30 MHz that sends samples to a Mac over USB. `STATO.md` says what is done
and what is missing.

Signal path: antenna, clamp, 30 MHz low-pass, a hand switch that adds an 11 MHz or 3.5 MHz low-pass, sampling detector
(SN74CBTLV3253), dual op-amp (MCP6022), PCM1808 module, ESP32-S3, USB. A Si5351A makes four times the wanted frequency and
an SN74LVC74A divides it into two square waves a quarter period apart.

Limits already known:

- The detector also hears odd multiples of the tuned frequency. The switch weakens them, it does not remove them.
- 16 bit samples and a plain front end: strong broadcast stations will overload it.
- Expect false signals near 24.576 MHz (ADC clock) and 25 MHz (Si5351 crystal), and a hump at the centre frequency.
- Two chips are surface mount. A breadboard is not a good home for a 120 MHz clock.

`python3 check_netlist.py` checks `circuit.json` and writes `BOM.csv`.

By Andrea Piani. Hardware CERN-OHL-P-2.0, code MIT.
