// The board on the bench: one ESP32 with its firmware, for everyone who is looking. The page, the command line and an AI's tools
// (mcp.mjs) all turn the same knob and see the same display.
import { spawn } from 'node:child_process';
import { EventEmitter } from 'node:events';
import { readFileSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import net from 'node:net';
import { fileURLToPath } from 'node:url';
import { Worker } from 'node:worker_threads';
import { crc32, deflateSync } from 'node:zlib';
import { host, start, turn, under } from '../chip.mjs';

host.bytes = async (url) => { const b = await readFile(url); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); };
host.worker = (url) => {
  const thread = new Worker(new URL('thread.mjs', import.meta.url), { workerData: url.href });
  thread.on('message', (data) => thread.onmessage({ data })).on('error', (e) => thread.onerror(e));
  return thread;
};

export const BUILDS = JSON.parse(readFileSync(new URL('../builds.json', import.meta.url), 'utf8'));
const DESK = fileURLToPath(new URL('../../mac/etere-diy.mjs', import.meta.url));
const KEPT = 500;

/** Says 'news' with one of { board }, { gone }, { who, line }, { speed }, { spin }, { trace }, { stopped }; 'frame' when the display changes. */
export class Board extends EventEmitter {
  spec = null; frame = null; lines = [];
  #chip = null; #cable = null; #turn = 0; #count = 0; #clicks = Promise.resolve();

  /** `spec`: one of builds.json, or the same words for a board of yours. `to`: what is at the other end of its USB cable, 'etere' or the
   * host:port of a rigctld; nothing for a board that does not speak docs/protocol.md. */
  async start({ to, ...spec }, image) {
    this.stop();
    const mine = this.#turn, still = (f) => (...a) => { if (mine === this.#turn) f(...a); };
    const chip = await start({ image, devices: spec.devices, psram: spec.psram, on: {
      frame: still((wide, high, dots) => { this.frame = { n: (this.frame?.n ?? 0) + 1, wide, high, dots }; this.emit('frame'); }),
      serial: still((line, port) => { this.#cable?.hear(line, port); this.#say(port === 'usb' ? 'board' : port, line); }),
      speed: still((x) => { this.speed = x; this.#news({ speed: x }); }),
      trace: still((x) => (x.t === 'gpio_trace_vcd' ? this.emit('vcd', x.vcd) : this.#news({ trace: x }))),
      stopped: still(() => this.#news({ stopped: true })),
    } });
    if (mine !== this.#turn) { chip.stop(); throw new Error('another board took its place'); }
    this.#chip = chip;
    this.spec = { ...spec, id: ++this.#count, chip: chip.chip, to };
    this.#news({ board: this.spec });
    if (to) this.#cable = cable(to, (line) => { chip.say(line); this.#say('radio', line); });
    return this.spec;
  }
  stop() {
    this.#turn++;
    this.#chip?.stop(); this.#cable?.close();
    const was = this.spec;
    this.#chip = this.#cable = this.spec = this.speed = null;
    if (this.frame) this.frame = { ...this.frame, dots: null };
    this.lines = [];
    this.#seen = '';
    if (was) this.#news({ gone: was.id });
  }
  #news(x) { this.emit('news', x); }
  #seen = '';
  #say(who, line) {
    // What a build and its cable tell each other all the time is not news: the level alone, the name again.
    if (this.#cable) {
      if (line === '?' || (who !== 'radio' && who !== 'board')) return;
      // A sketch may write there what it likes, but its name it says at every question.
      if (who === 'board' && line.startsWith('H ') && this.lines.some((l) => l.who === who && l.line === line)) return;
      const what = line.startsWith('S ') ? line.split(' ').toSpliced(3, 1).join(' ') : line;
      if (who === 'radio' && this.#seen.includes(`${what}\n`)) return;
      if (who === 'radio') this.#seen = (line.startsWith('S ') ? '' : this.#seen.split('\n').filter((x) => x.startsWith('S ')).join('\n') + '\n') + `${what}\n`;
    }
    this.lines.push({ who, line });
    if (this.lines.length > KEPT) this.lines.shift();
    this.#news({ who, line });
  }
  #on() { if (!this.#chip) throw new Error('no board is running'); return this.#chip; }

  pin(n, high) { this.#on().pin(n, high); }
  volts(n, v) { this.#on().volts(n, v); }
  say(line, port = 'usb') { this.#on().say(line, port); }
  /** Turns the knob, clockwise for a number above zero. The clicks of everyone wait for each other. */
  turn(clicks) {
    const chip = this.#on(), { spec } = this;
    if (!spec.encoder) throw new Error('this board has no knob');
    const some = Math.max(-200, Math.min(200, Math.trunc(clicks) || 0));
    return this.#clicks = this.#clicks.then(() => chip === this.#chip && turn(chip, spec, some, (spin) => this.#news({ spin })));
  }
  /** `key`: the name of a key of this board, 'knob', or the number of a pin. A press takes it to ground. */
  async press(key, ms = 100) {
    const chip = this.#on(), n = key === 'knob' ? this.spec.push : this.spec.keys?.find((k) => k.name === key)?.pin ?? Number(key);
    if (!Number.isInteger(n)) throw new Error(`no key "${key}": this board has ${['knob', ...(this.spec.keys ?? []).map((k) => k.name)].join(', ')}`);
    // Let go by the chip itself: from here, on a busy computer, a short press became a long one.
    const held = Math.min(10_000, ms) / 1000;
    chip.pin(n, false);
    chip.pin(n, true, held);
    await chip.rest(held);
  }

  /** A finger on the display, as it is seen: put down, moved or lifted. */
  touch(x, y, down) {
    const chip = this.#on(), { wide, high } = this.frame ?? {};
    if (!this.spec.touch) throw new Error('the display of this board feels nothing');
    if (!wide) throw new Error('nothing on the display yet');
    const across = this.spec.turned % 180 !== 0, inside = (v, n) => Math.max(0, Math.min(n - 1, Math.round(v)));
    chip.touch(...under(this.spec.turned ?? 0, wide, high, inside(x, across ? high : wide), inside(y, across ? wide : high)), down);
  }
  /** A tap at x, y; with two more numbers, the finger goes there before it lets go. */
  async drag([x, y, X = x, Y = y], ms = X === x && Y === y ? 80 : 400) {
    const chip = this.#on(), steps = Math.max(1, Math.round(Math.min(10_000, ms) / 20));
    for (let i = 0; i <= steps; i++) {
      this.touch(x + (X - x) * i / steps, y + (Y - y) * i / steps, true);
      await chip.rest(0.02);
    }
    this.touch(X, Y, false);
    await chip.rest(0.03);
  }

  trace(cmd, pins) { this.#on().trace(cmd, pins); }
  /** What the logic analyser holds, for PulseView or GTKWave. */
  waves() {
    return new Promise((done, failed) => {
      const late = setTimeout(() => { this.off('vcd', got); failed(new Error('nothing recorded: start the trace first')); }, 3000);
      const got = (vcd) => { clearTimeout(late); done(vcd); };
      this.once('vcd', got);
      this.trace('vcd');
    });
  }

  /** The display as a PNG, the right way up; null while there is nothing on it. */
  picture() {
    if (!this.frame?.dots) return null;
    const { wide, high, dots } = this.frame, turned = this.spec?.turned ?? 0, across = turned % 180 !== 0;
    const [w, h] = across ? [high, wide] : [wide, high], rows = Buffer.alloc((w * 3 + 1) * h);
    for (let y = 0; y < high; y++) for (let x = 0; x < wide; x++) {
      const [X, Y] = { 0: [x, y], 90: [w - 1 - y, x], 180: [w - 1 - x, h - 1 - y], 270: [y, h - 1 - x] }[turned];
      const p = dots[y * wide + x], at = Y * (w * 3 + 1) + 1 + X * 3;
      rows[at] = (p >> 11) * 255 / 31; rows[at + 1] = (p >> 5 & 63) * 255 / 63; rows[at + 2] = (p & 31) * 255 / 31;
    }
    const chunk = (name, data) => {
      const c = Buffer.alloc(12 + data.length);
      c.writeUInt32BE(data.length); c.write(name, 4, 'latin1'); data.copy(c, 8);
      c.writeUInt32BE(crc32(c.subarray(4, 8 + data.length)), 8 + data.length);
      return c;
    };
    const head = Buffer.alloc(13);
    head.writeUInt32BE(w); head.writeUInt32BE(h, 4); head[8] = 8; head[9] = 2;
    return Buffer.concat([Buffer.from('89504e470d0a1a0a', 'hex'), chunk('IHDR', head), chunk('IDAT', deflateSync(rows)), chunk('IEND', Buffer.alloc(0))]);
  }
}

/** A board's USB port, given to the program a real board needs. */
function cable(to, say) {
  const way = to === 'etere' ? [] : ['--radio', to];
  let far = null, desk = null;
  const door = net.createServer((line) => {
    far = line;
    let rest = '';
    line.on('data', (bytes) => {
      const lines = (rest + bytes).split('\n');
      rest = lines.pop();
      lines.forEach(say);
    }).on('error', () => {});
  }).listen(0, '127.0.0.1', () => {
    desk = spawn(process.execPath, [DESK, '--port', `tcp:127.0.0.1:${door.address().port}`, ...way], { stdio: 'ignore' });
    desk.on('error', () => {});
  });
  const over = () => { desk?.kill(); far?.destroy(); door.close(); process.off('exit', over); };
  process.on('exit', over);
  return { hear: (line, port) => { if (port === 'usb') far?.write(`${line}\n`); }, close: over };
}
