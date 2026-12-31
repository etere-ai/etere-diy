// The ESP8266 (esp8266/), for the bench.
import { HIGH, engine, picture, serve } from './bench.js';

let wasm = null;
const text = (at) => { const b = new Uint8Array(wasm.memory.buffer, at); return new TextDecoder().decode(b.subarray(0, b.indexOf(0))); };

const chip = {
  name: 'esp8266', pins: 17, dead: false, warned: false,
  async init(bytes) { wasm = await engine(bytes); },
  /** BUS:ADDRESS:ssd1306 is on the pins that the boards call SDA and SCL, D2 and D1; SDA:SCL:ADDRESS:ssd1306 is wherever the sketch has moved
   * them. A display on SPI can only be on the pins of the chip's own: 14 for the clock, 13 for the data. */
  wire(model, at) {
    const high = HIGH[model];
    if (high && at.length === 2) return at[0] === 0 && wasm.ssd1306(4, 5, at[1], high);
    if (high && at.length === 3) return wasm.ssd1306(...at, high);
    return model === 'ili9341' && at.length === 4 && at[0] === 14 && at[1] === 13 && wasm.ili9341(at[2], at[3]);
  },
  load(bytes, megabytes) {
    const at = wasm.flash(megabytes * 2 ** 20);
    if (at) new Uint8Array(wasm.memory.buffer).set(bytes, at);
    return at !== 0;
  },
  run() { this.dead = !wasm.run(); return !this.dead; },
  seconds: () => wasm.seconds(),
  insns: () => wasm.insns(),
  pin: (n, high) => wasm.pin(n, high ? 1 : 0),
  /** A0, which Arduino calls 17: the boards divide 3.3 V down to the 1 V that the chip takes. */
  volts: (n, v) => wasm.analogue(Math.max(0, Math.round(v / 3.3 * 1023))),
  level: (n) => wasm.level(n),
  trace: (pins) => wasm.trace(pins.reduce((all, n) => all | 1 << n, 0)),
  edges() {
    const n = wasm.edges_n(), from = new DataView(wasm.memory.buffer, wasm.edges(), n * 16);
    return Array.from({ length: n }, (_, i) => [Math.round(from.getFloat64(i * 16, true) * 1000), from.getUint32(i * 16 + 8, true), from.getUint32(i * 16 + 12, true)]);
  },
  hear: (byte) => wasm.hear(byte),
  serial() { const n = wasm.serial_n(); return n ? new Uint8Array(wasm.memory.buffer, wasm.serial(), n) : null; },
  frame: () => picture(wasm),
  /** Why it stopped, or the first call to a part of the ROM that is not here. */
  complaint() {
    if (this.dead) return text(wasm.reason());
    if (this.warned || !wasm.hole()) return null;
    this.warned = true;
    return text(wasm.reason());
  },
};
serve(chip);
