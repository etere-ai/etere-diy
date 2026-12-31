// An ESP32 in this page, or in server/board.mjs: the worker of esp32sim (engine/), its firmware, its pins and its USB cable.

const HERE = new URL('./', import.meta.url);
// The chips by the id in the header of their images: name, mask ROM, where the bootloader is, PSRAM esp32sim can give it.
const CHIPS = {
  0: { name: 'esp32', rom: 'esp32_rev300_rom.elf', boot: 0x1000, psram: 4 },
  5: { name: 'esp32c3', rom: 'esp32c3_rev3_rom.elf', boot: 0, psram: 0 },
  9: { name: 'esp32s3', rom: 'esp32s3_rev0_rom.elf', boot: 0, psram: 8 },
  13: { name: 'esp32c6', rom: 'esp32c6_rev0_rom.elf', boot: 0, psram: 0 },
};
const ENGINE = { worker: 'engine/worker.js', wasm: 'engine/esp32sim.wasm' };
// The ROM of the ESP8266 is written again in its engine: there is none to load.
const ESP8266 = { name: 'esp8266', boot: 0, psram: 0, analogue: [17], worker: 'engine/esp8266.js', wasm: 'engine/esp8266.wasm' };
const UNO = { ...ESP8266, name: 'atmega328p', analogue: [14, 15, 16, 17, 18, 19], worker: 'engine/uno.js', flash: 1 }; // the wasm for its displays

/** Whether what is at 0 is for an ESP8266, which begins with the same 0xe9 and has no chip id. Where an ESP32 has the drive of its flash pins,
 * it has already the address of its first piece; that and the entry are in its RAM, where no ESP32 has any for a bootloader. */
export function is8266(image) {
  if (image.byteLength < 36) return false;
  const at = new DataView(image), entry = at.getUint32(4, true), ram = (a) => (a >= 0x40100000 && a < 0x40110000) || (a >= 0x3ffe8000 && a < 0x40000000);
  return at.getUint8(0) === 0xe9 && entry >= 0x40100000 && entry < 0x40110000 && ram(at.getUint32(8, true));
}

/** The chip a whole flash image is for and the megabytes of flash it wants, both from the header of its bootloader. */
export function look(image) {
  const at = new DataView(image);
  // An Uno's comes as text, in Intel HEX: a record of data for address 0.
  if (/^:[0-9A-F]{2}000000/i.test(new TextDecoder().decode(new Uint8Array(image, 0, Math.min(9, image.byteLength))))) return UNO;
  if (is8266(image)) return { ...ESP8266, flash: Math.max([1, 1, 1, 2, 4, 2, 4, 4, 8, 16][at.getUint8(3) >> 4] ?? 4, Math.ceil(image.byteLength / 2 ** 20)) };
  const boot = [0, 0x1000].find((o) => image.byteLength > o + 36 && at.getUint8(o) === 0xe9);
  if (boot === undefined) throw new Error('image');
  if (at.getUint32(boot + 32, true) === 0xabcd5432) throw new Error('app'); // an application's descriptor: no bootloader, no partitions
  const chip = CHIPS[at.getUint16(boot + 12, true)];
  if (!chip || chip.boot !== boot) throw new Error('chip');
  return { ...ENGINE, ...chip, flash: Math.max([1, 2, 4, 8, 16][at.getUint8(boot + 3) >> 4] ?? 4, Math.ceil(image.byteLength / 2 ** 20)) };
}

/** What a browser gives and Node does not: server/board.mjs puts its own. */
export const host = {
  worker: (url) => new Worker(url, { type: 'module' }),
  bytes: async (url) => {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`${url}: ${r.status}`);
    return r.arrayBuffer();
  },
};
/** Turns the encoder of `build` on the pins of `chip`, clockwise above zero; `spun` hears each click. The contacts close and open in
 * their order, a click in 80 ms of the chip's time: by the wall's, a busy computer would let the firmware miss some. */
export async function turn(chip, { encoder: [a, b], halves }, clicks, spun) {
  const up = clicks > 0, [first, second] = up ? [a, b] : [b, a];
  for (let i = 0; i < Math.abs(clicks); i++) {
    // Some encoders click where both contacts are closed too, as the T-Embed's: half the way each time.
    const levels = halves ? [chip.closed = !chip.closed] : [true, false];
    for (const closed of levels) for (const n of [first, second]) {
      chip.pin(n, !closed);
      await chip.rest(halves ? 0.04 : 0.02);
    }
    spun?.(up ? 1 : -1);
  }
}

/** Where on the panel's own rows and columns the point `x`, `y` of the picture is, once the picture is `turned` upright: a touch chip counts as they do. */
export function under(turned, wide, high, x, y) {
  return { 0: [x, y], 90: [y, high - 1 - x], 180: [wide - 1 - x, high - 1 - y], 270: [wide - 1 - y, x] }[turned];
}

const engines = {}, roms = {};

/**
 * Starts `image`, the whole flash of the board from address 0. `devices` are the parts wired to it, as esp32sim's --device
 * takes them, on the ESP32-S3; on the ESP8266 and the Uno a display, as engine/esp8266.js and engine/uno.js do. `on` hears frame(width, height, rgb565), serial(line, port), stopped(), once a second speed({ speed, mips, seconds, insns, frames }), and
 * trace(message), of docs/web-ui.md of esp32sim.
 */
export async function start({ image, devices = [], psram = false, on }) {
  const chip = look(image);
  if (devices.length && !['esp32s3', 'esp8266', 'atmega328p'].includes(chip.name)) throw new Error('parts');
  const wasm = engines[chip.wasm] ??= host.bytes(new URL(chip.wasm, HERE));
  if (chip.rom) roms[chip.name] ??= host.bytes(new URL(`engine/${chip.rom}`, HERE));
  const worker = host.worker(new URL(chip.worker, HERE));
  const waiting = new Map(), rest = {};
  let running = false, stat = {};
  const reply = (what) => new Promise((yes, no) => waiting.set(what, [yes, no]));
  const settle = (what, ok, why) => { const w = waiting.get(what); waiting.delete(what); w?.[ok ? 0 : 1](ok ? why : new Error(why)); };
  const hear = (m) => {
    if (m.t === 'stat') { stat = m; return; }
    if (m.t.startsWith('gpio_trace')) { on.trace?.(m); return; }
    if (m.t !== 'serial') return;
    const lines = ((rest[m.src] ?? '') + m.data).split('\n');
    rest[m.src] = lines.pop();
    for (const line of lines) on.serial?.(line.trimEnd(), m.src);
  };
  worker.onerror = (e) => { for (const w of [...waiting.keys()]) settle(w, false, e.message); };
  worker.onmessage = ({ data: m }) => {
    if (m.bin) {
      const head = new DataView(m.bin);
      if (head.getUint8(0) === 1) on.frame?.(head.getUint16(1, true), head.getUint16(3, true), new Uint16Array(m.bin.slice(5)));
      if (m.ack) worker.postMessage({ op: 'frame-ack' });
    } else if (m.text !== undefined) hear(JSON.parse(m.text));
    else if (m.log !== undefined) console.log(m.log);
    else if (m.ready) settle('ready', true);
    else if (m.created !== undefined) settle('created', m.created, 'refused');
    else if (m.loaded !== undefined) settle('loaded', m.ok, 'not loaded');
    else if (m.started !== undefined) settle('started', m.started, m.error ?? 'not started');
    else if (m.clock !== undefined) settle('clock', true, m.clock);
    else if (m.pace?.speed != null) on.speed?.({ speed: Math.min(1, m.pace.speed), mips: m.pace.mips, seconds: stat.time, insns: stat.insns, frames: stat.frames });
    else if (m.stopped !== undefined) { running = false; on.stopped?.(); }
  };
  const ask = (what, order, move = []) => { const r = reply(what); worker.postMessage(order, move); return r; };
  try {
    await ask('ready', { op: 'init', wasm: await wasm, frameAck: true });
    const board = devices.length ? `custom:${devices.join(',')}` : chip.name === 'esp32s3' ? 'none' : chip.name;
    await ask('created', { op: 'create', board, flash_mb: chip.flash, psram_mb: psram ? chip.psram : 0 });
    const pieces = [...(chip.rom ? [[0, (await roms[chip.name]).slice(0)]] : []), [5, image.slice(0)]];
    for (const [kind, data] of pieces) await ask('loaded', { op: 'load', kind, data, flash_mb: chip.flash }, [data]);
    await ask('started', { op: 'start' });
  } catch (e) {
    worker.terminate();
    throw e;
  }
  running = true;
  // Everyone who asks waits for the same answer.
  let asked = null;
  const clock = () => asked ??= ask('clock', { op: 'clock' }).finally(() => { asked = null; });
  const order = (o, after = 0) => running && worker.postMessage({ op: 'text', data: JSON.stringify(o), after });
  return {
    chip: chip.name,
    /** Moves a wire, now or `after` so many seconds of the chip's time. */
    pin: (n, high, after) => order({ t: 'btn', pin: n, v: high ? 0 : 1 }, after),
    /** Puts a voltage on an analogue pin, on the chips whose engine takes one. */
    volts(n, v) {
      if (!chip.analogue?.includes(n)) throw new Error(chip.analogue ? `the analogue pins of this board are ${chip.analogue.join(', ')}` : 'the analogue pins of this chip are not simulated');
      order({ t: 'volts', pin: n, v });
    },
    /** A finger on the panel, in its own columns and rows; for a board with an ft5x06. */
    touch: (x, y, down) => order({ t: 'touch', x, y, down: down ? 1 : 0 }),
    /** Until `seconds` of the chip's time have gone by; at once when it stops. */
    async rest(seconds) {
      const until = await clock() + seconds;
      while (running && await clock() < until) await new Promise((done) => setTimeout(done, 2));
    },
    /** The logic analyser: 'start' on `pins`, as '4,5'; 'stop'; 'vcd' for all it holds. */
    trace: (cmd, pins = '') => order({ t: 'gpio_trace', cmd, pins, cap: 65536 }),
    say: (line, port = 'usb') => order({ t: 'serial', src: port, line }),
    stop: () => { running = false; settle('clock', true, Infinity); worker.terminate(); },
  };
}
