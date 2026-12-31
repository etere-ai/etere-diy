// What the workers of the chips that esp32sim has not have in common: the messages of worker.js, so that chip.mjs asks every chip the same
// things, their pace and the logic analyser. A chip here is an object with
//   init(wasm), wire(device), load(bytes, megabytes), run(): a millisecond of its time, false when it can go no further, seconds(), insns(),
//   pin(n, high), volts(n, v): on an analogue pin, level(n), trace(pins), edges(): [ns, pin, level] since the last time, hear(byte), serial(), frame(): { wide, high, dots } if it
//   has changed, and complaint(): what the engine has to say, once.
const enc = new TextEncoder(), dec = new TextDecoder();
const FRAME = 0.03, BEHIND = 0.5, TURN = 12;   // seconds of the chip between two pictures, and late enough to give up; ms before the messages
const post = (x) => postMessage({ text: JSON.stringify(x) });

// The C library of the module wants somewhere to complain, and has nothing to say.
const nowhere = new Proxy({}, { get: () => () => 0 });

/** esp8266.wasm: a chip and the displays, which uno.js takes alone. */
export async function engine(bytes) {
  const { exports } = (await WebAssembly.instantiate(bytes, { wasi_snapshot_preview1: nowhere })).instance;
  exports._initialize();
  return exports;
}

/** What is on the display of `engine`, if it has changed. */
export function picture(engine) {
  const at = engine.frame(), wide = engine.frame_wide(), high = engine.frame_high();
  return at ? { wide, high, dots: new Uint8Array(engine.memory.buffer, at, wide * high * 2) } : null;
}

/** The rows of the displays on I2C. */
export const HIGH = { ssd1306: 64, 'ssd1306-128x32': 32 };

/** Makes this worker the one of `chip`. */
export function serve(chip) {
  let running = false, t0 = 0, last = null;
  let inFlight = 0, drawn = 0, frames = 0;       // no more than two pictures that the page has not taken
  const later = [];                              // what waits for its moment on the chip's clock

  const analyser = {
    gen: 0, on: false, pins: [], start: {}, held: [], total: 0, dropped: 0, cap: 65536,
    say(edges = [], first = this.total) {
      post({ t: 'gpio_trace', gen: this.gen, on: +this.on, cap: this.cap, len: this.held.length, total: this.total, dropped: this.dropped, late: 0, first, edges });
    },
    order({ cmd, pins, cap }) {
      if (cmd === 'start') {
        this.pins = pins.split(',').map(Number).filter((n) => n >= 0 && n < chip.pins);
        Object.assign(this, { gen: this.gen + 1, on: true, held: [], total: 0, dropped: 0, cap: cap ?? this.cap });
        this.start = Object.fromEntries(this.pins.map((n) => [n, chip.level(n)]));
        chip.trace(this.pins);
      } else if (cmd === 'stop') { this.on = false; chip.trace([]); }
      if (cmd === 'vcd') post({ t: 'gpio_trace_vcd', gen: this.gen, total: this.total, dropped: this.dropped, late: 0, vcd: this.vcd() });
      else this.say();
    },
    take() {
      const some = chip.edges(), first = this.total;
      if (!some.length) return;
      this.held.push(...some);
      this.total += some.length;
      const over = this.held.length - this.cap;
      if (over > 0) { this.held.splice(0, over); this.dropped += over; }
      this.say(some, first);
    },
    vcd() {
      return [`$comment ${chip.name} gpio trace: ${this.held.length} edges held of ${this.total}, time since power-on $end`, '$timescale 1ns $end', `$scope module ${chip.name} $end`,
        ...this.pins.map((n) => `$var wire 1 g${n} gpio${n} $end`), '$upscope $end', '$enddefinitions $end', '#0', '$dumpvars',
        // With the oldest edges gone, what the pins were before is not known.
        ...this.pins.map((n) => `${this.dropped ? 'x' : this.start[n]}g${n}`), '$end',
        ...this.held.map(([ns, n, to], i, all) => `${all[i - 1]?.[0] === ns ? '' : `#${ns}\n`}${to}g${n}`), ''].join('\n');
    },
  };

  /** One of `devices` of builds.json: numbers, then the model. */
  function wire(spec) {
    const words = spec.split(':'), model = words.pop(), at = words.map(Number);
    return at.every(Number.isInteger) && Boolean(chip.wire(model, at));
  }

  function hear(o) {
    if (o.t === 'btn') chip.pin(o.pin, !o.v);
    else if (o.t === 'volts') chip.volts(o.pin, o.v);
    else if (o.t === 'serial') for (const byte of enc.encode(`${o.line}\n`)) chip.hear(byte);
    else if (o.t === 'gpio_trace') analyser.order(o);
  }

  function drain(now) {
    const sent = chip.serial(), why = chip.complaint();
    if (sent?.length) post({ t: 'serial', src: 'usb', data: dec.decode(sent, { stream: true }) });
    if (why) post({ t: 'serial', src: 'chip', data: `${why}\n` });
    analyser.take();
    if (now - drawn < FRAME || inFlight >= 2) return;
    const picture = chip.frame();
    if (!picture) return;
    drawn = now;
    frames++;
    inFlight++;
    const { wide, high, dots } = picture, bin = new Uint8Array(5 + dots.length), head = new DataView(bin.buffer);
    head.setUint8(0, 1); head.setUint16(1, wide, true); head.setUint16(3, high, true);
    bin.set(dots, 5);
    postMessage({ bin: bin.buffer, ack: true }, [bin.buffer]);
  }

  function loop() {
    if (!running) return;
    const began = performance.now();
    let now = chip.seconds();
    if ((began - t0) / 1000 - now > BEHIND) t0 = began - now * 1000;
    const until = (began - t0) / 1000;
    while (now < until && performance.now() - began < TURN) {
      while (later.length && later[0].at <= now) hear(later.shift().order);
      const goes = chip.run();
      now = chip.seconds();
      drain(now);
      if (goes) continue;
      running = false;
      postMessage({ stopped: 1 });
      return;
    }
    const wall = performance.now();
    if (wall - last.wall > 1000) {
      const insns = chip.insns(), passed = (wall - last.wall) / 1000;
      post({ t: 'stat', time: now, insns, frames });
      postMessage({ pace: { speed: (now - last.now) / passed, mips: (insns - last.insns) / passed / 1e6 } });
      last = { wall, now, insns };
    }
    if (now < until) turns.port2.postMessage(0);
    else setTimeout(loop, 1);
  }
  // A timer waits at least 4 ms once it is in a chain of them.
  const turns = new MessageChannel();
  turns.port1.onmessage = loop;

  const orders = {
    async init({ wasm }) {
      await chip.init(wasm);
      postMessage({ ready: true });
    },
    create({ board }) { postMessage({ created: board === chip.name || board.replace(/^custom:/, '').split(',').every(wire) }); },
    load({ kind, data, flash_mb }) { postMessage({ loaded: kind, ok: chip.load(new Uint8Array(data), flash_mb) }); },
    start() {
      running = true;
      t0 = performance.now();
      last = { wall: t0, now: 0, insns: 0 };
      postMessage({ started: true });
      loop();
    },
    clock() { postMessage({ clock: chip.seconds() }); },
    text({ data, after }) {
      const order = JSON.parse(data);
      if (!(after > 0)) return hear(order);
      later.push({ at: chip.seconds() + after, order });
      later.sort((a, b) => a.at - b.at);
    },
    'frame-ack': () => { inFlight--; },
  };
  onmessage = async ({ data: m }) => {
    try { await orders[m.op](m); } catch (e) { running = false; postMessage(m.op === 'start' ? { started: false, error: e.message } : { log: `[${chip.name}] ${e.stack}` }); }
  };
}
