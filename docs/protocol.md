# How a build talks to the Mac

One USB cable, a serial port at `/dev/cu.usbmodem*`, lines of ASCII closed by `\n`. A line starts with one letter and a
space separates its fields. Unknown lines are ignored on both sides, so either can learn new ones first. A line is at most
120 bytes. Nothing here can key a transmitter.

## From the build

| Line | Meaning |
|---|---|
| `H 1 <model> <firmware>` | Hello: protocol 1, `knob`, `dial`, `embed` (the Dial on a T-Embed), `rotary` (on a CrowPanel Rotary of any size), `pager` (on a T-LoRa Pager), `advance` (on a CrowPanel Advance 2.8) or `sdr`, version. Sent at start, and as the answer to `?` |
| `T <hz>` | The knob moved the dial by this many hertz, signed |
| `A <action>` | A key: `power`, `mode`, `scan`, `next`, `prev`, `save` |

## From the Mac

| Line | Meaning |
|---|---|
| `?` | Who are you |
| `S <hz> <mode> <dbm> <power> <link> <scan>` | The radio: `7074000 USB -81 1 1 0`. `-` where the level is not known |
| `N <text>` | Name of the receiver, ASCII |
| `X` | Etere.AI is not open, or Settings > Terminal is off |

The Mac sends `S` when something changes and at least every two seconds. After five seconds without a line the build shows
that it is alone.

## The SDR build only

| Line | Direction | Meaning |
|---|---|---|
| `F <hz>` | to the build | Centre frequency |
| `I 1` / `I 0` | to the build | Samples on, off |
| `R <samples per second> <bits>` | from the build | What the samples are, before the first ones |

With samples on, the build sends binary frames between lines: `A5 5A`, sequence (1 byte), number of I/Q pairs (2 bytes,
little endian), then the pairs, 16 bit signed little endian, I first. The sequence counts the frames that did not leave
too: a jump is a hole. `R` can come again: when the cable does not carry 96000 the build goes down to 48000 by itself.
`E <text>` says what is wrong with the board.
