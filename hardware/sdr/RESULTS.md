# What the simulation says

Made by `simulate.py` (ngspice), with the values of `circuit.json`. Nobody has measured a real one.

| Low-pass | Loss at 1.8 | 3.6 | 7.1 | 14.2 | 21.3 | 28.5 | 42.6 | 88 MHz |
|---|---|---|---|---|---|---|---|---|
| 30 MHz | 0.0 dB | 0.0 dB | 0.0 dB | 0.0 dB | 0.0 dB | 0.0 dB | 8.2 dB | 46.3 dB |
| 11 MHz | 0.1 dB | 0.1 dB | 0.1 dB | 10.8 dB | 33.4 dB | 48.0 dB | 79.2 dB | 143.5 dB |
| 3.5 MHz | 0.0 dB | 0.9 dB | 36.4 dB | 67.7 dB | 86.5 dB | 99.3 dB | 129.6 dB | 192.5 dB |

| Tuned to | Low-pass | Gain, antenna EMF to ADC | Mirror image |
|---|---|---|---|
| 1.8 MHz | 3.5 MHz | 31.7 dB | -45 dB |
| 3.5 MHz | 3.5 MHz | 29.4 dB | -37 dB |
| 7.1 MHz | 11 MHz | 30.9 dB | -45 dB |
| 14.1 MHz | 30 MHz | 32.1 dB | -103 dB |
| 28.1 MHz | 30 MHz | 31.1 dB | -57 dB |

| Away from the centre | Level, against 12 kHz |
|---|---|
| 3 kHz | +0.1 dB |
| 24 kHz | -0.1 dB |
| 40 kHz | -0.9 dB |
| 100 kHz | -5.3 dB |

- Tuned to 7.1 MHz, a station at 21.3 MHz comes through 9 dB weaker with the 30 MHz low-pass and 35 dB weaker with the 11 MHz one.
- Half a nanosecond between the two phases, at 14.1 MHz, leaves a mirror image at -33 dB. The app can correct it.
- The ADC is full (1.5 V peak) with 43 mV of EMF at the antenna, -23 dBm.
