# zBitx, simulated

A radio on the network to write programs for, without having one. It speaks the lines of port 8081 of an HF Signals
zBitx or sBitx running [zbitxre](https://github.com/afarhan/zbitxre), written from its `PROTOCOL.md` and not from its code.

    node scripts/zbitx.mjs            then, in another terminal: nc localhost 8081

It answers `schema`, `?`, `time`, `spectrum on`, tunes, changes mode and filter, and tells every other program what changed.
The spectrum and the S meter are computed from the same air as the other radios of the simulator. When a program puts the
transmitter on, it writes `ON THE AIR`: a program made for listening can check that it never does.

Not there: FT8 messages, the log, the sound (the real one does not send it over the home network either), my.sbitx.net.
It has been checked against the manual, never against a real radio.

The picture and the screen are our own drawing. We are not HF Signals, and this is not their design.
`face.swift` draws the screen, `render.py` the picture, `places.json` says where the screen and the knob are in it.
