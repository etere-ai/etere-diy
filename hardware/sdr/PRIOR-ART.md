# Receivers other people built

Looked at on 26 December 2026. Nothing here is copied into this design. "None stated" means we may read it and cite it, not reuse it.

| Project | What it is | Licence | Can it feed a computer? |
|---|---|---|---|
| [PicoRX](https://github.com/dawsonjon/PicoRX), Jonathan P Dawson | Raspberry Pi Pico, quadrature sampling detector, op-amp, the Pico's own ADC, 0 to 30 MHz, 250 kHz wide. Its author says it works. [Notes](https://101-things.readthedocs.io/en/latest/radio_receiver.html) | MIT text in COPYING.txt, parts under other licences | Yes. The source has a USB audio device and a "USB Stream" setting with "Audio" and "Raw IQ". Not tried by us on a Mac |
| [uSDX](https://github.com/threeme3/usdx), threeme3 | Transceiver on an ATmega328P with Si5351 and a quadrature sampling detector | None found by GitHub | Through a sound card, as audio |
| [guido57/usdx](https://github.com/guido57/usdx) and its [project page](https://hackaday.io/project/205224-esp32-hf-qrp-ft8-transceiver) | FT8 transceiver on an ESP32-S3, sampling detector, PCM1808. The closest to ours | None stated on the pages read | Audio over the network. No USB I/Q found |
| [jgauchia/ESP32-SDR](https://github.com/jgauchia/ESP32-SDR) | ESP32, PCM1808, PCM5102, Si5351, display | None found | Not stated |
| [radioroy/ESP32-SDR](https://github.com/radioroy/ESP32-SDR) | HF receiver on an ESP32 with an MCP3008 ADC, two of them used 20 km apart | None found | Sketches send over UDP |
| [SoapyHifiBerry](https://github.com/paulh002/SoapyHifiBerry) | Tayloe board and Si5351 for a Raspberry Pi with a HifiBerry card. Its README says 160 m is out of reach because of the Si5351 | None found | Yes, SoapySDR on the Pi |
| [PhaseLoom](https://github.com/AndersBNielsen/PhaseLoom) | Sampling detector shield with Si5351 | Calls itself open source, licence file not found | Needs an external ADC |
| [QRP Labs receiver module](https://www.qrp-labs.com/receiver.html) | Kit with FST3253, 74AC74 divider, LM4562 | Commercial | Yes, with a sound card |
| [QRP Labs QDX](https://qrp-labs.com/qdx) | Transceiver with FST3253/74CBT3253 and PCM1804, 48 kHz USB sound card. 69 USD as a kit in a search result of 26 December 2026 | Commercial | Yes, as a USB sound card |

SoftRock is the classic of this kind, but its shop, fivedash.com, showed only a placeholder page that day, so it is not described here.

PicoRX needs fewer parts and has been built by others. We did not compare costs. Someone who only wants I/Q in a Mac should look at it first. Ours exists to share a board with the Dial.
