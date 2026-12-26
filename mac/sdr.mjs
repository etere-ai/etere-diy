// The Etere SDR as a SpyServer on this Mac: Etere.AI 3.2 takes it as one of "my receivers" at sdr://localhost, and so do
// the other programs that speak the protocol. Structures as published in Airspy's spyserver_protocol.h, version 2.0.1700.
import net from 'node:net';

const COMMAND = { hello: 0, setting: 2, ping: 3 };
const SETTING = { mode: 0, streaming: 1, iqFormat: 100, iqFrequency: 101, iqDecimation: 102, fftFormat: 200, fftFrequency: 201, fftDecimation: 202, fftPixels: 205 };
const MESSAGE = { device: 0, sync: 1, pong: 2, iq16: 101, fft8: 301 };
const IQ = 1;
const FFT = 4;
const STAGES = 3; // whole band, half, quarter
const LOWEST = 500_000;
const HIGHEST = 30_000_000;

/** Moves a slice of the band to zero and keeps one sample in `by`. */
export class Slice {
  constructor(rate, offset, by) {
    this.by = by;
    this.step = (-2 * Math.PI * offset) / rate;
    this.phase = 0;
    // A windowed sinc that is flat over nine tenths of what is left.
    const taps = by === 1 ? 1 : 32 * by + 1;
    this.taps = new Float64Array(taps);
    let sum = 0;
    for (let i = 0; i < taps; i++) {
      const x = i - (taps - 1) / 2;
      const sinc = x === 0 ? 1 / by : Math.sin((Math.PI * x) / by) / (Math.PI * x);
      const w = taps === 1 ? 1 : 0.42 - 0.5 * Math.cos((2 * Math.PI * i) / (taps - 1)) + 0.08 * Math.cos((4 * Math.PI * i) / (taps - 1));
      this.taps[i] = sinc * w;
      sum += this.taps[i];
    }
    for (let i = 0; i < taps; i++) this.taps[i] /= sum;
    this.re = new Float64Array(taps);
    this.im = new Float64Array(taps);
    this.at = 0;
    this.count = 0;
  }

  /** Interleaved I, Q in and out. */
  run(iq) {
    const out = [];
    const n = this.taps.length;
    for (let k = 0; k < iq.length; k += 2) {
      const c = Math.cos(this.phase);
      const s = Math.sin(this.phase);
      this.phase = (this.phase + this.step) % (2 * Math.PI);
      this.at = (this.at + 1) % n;
      this.re[this.at] = iq[k] * c - iq[k + 1] * s;
      this.im[this.at] = iq[k] * s + iq[k + 1] * c;
      if (++this.count < this.by) continue;
      this.count = 0;
      let re = 0;
      let im = 0;
      for (let i = 0, j = this.at; i < n; i++, j = j === 0 ? n - 1 : j - 1) {
        re += this.taps[i] * this.re[j];
        im += this.taps[i] * this.im[j];
      }
      out.push(re, im);
    }
    return out;
  }
}

/** Decibels under full scale of each of n frequencies, lowest first. */
export function spectrum(iq, n) {
  const re = new Float64Array(n);
  const im = new Float64Array(n);
  const bits = Math.log2(n);
  for (let i = 0; i < n; i++) {
    let j = 0;
    for (let b = 0; b < bits; b++) j |= ((i >> b) & 1) << (bits - 1 - b);
    const w = (0.5 - 0.5 * Math.cos((2 * Math.PI * i) / n)) * (2 / n);
    re[j] = iq[2 * i] * w;
    im[j] = iq[2 * i + 1] * w;
  }
  for (let size = 2; size <= n; size *= 2) {
    const half = size / 2;
    for (let k = 0; k < half; k++) {
      const c = Math.cos((-2 * Math.PI * k) / size);
      const s = Math.sin((-2 * Math.PI * k) / size);
      for (let a = k; a < n; a += size) {
        const b = a + half;
        const x = re[b] * c - im[b] * s;
        const y = re[b] * s + im[b] * c;
        re[b] = re[a] - x;
        im[b] = im[a] - y;
        re[a] += x;
        im[a] += y;
      }
    }
  }
  const out = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const k = (i + n / 2) % n;
    out[i] = 10 * Math.log10(re[k] * re[k] + im[k] * im[k] + 1e-15);
  }
  return out;
}

/** Takes away the direct voltage and what differs between the two halves of the receiver: without it each station has a mirror image. */
export class Balance {
  constructor() {
    this.dcI = this.dcQ = 0;
    this.ii = this.qq = 1e-9;
    this.iq = 0;
  }

  run(pairs, out) {
    const slow = 1e-5;
    for (let k = 0; k < pairs.length; k += 2) {
      let i = pairs[k] / 32768;
      let q = pairs[k + 1] / 32768;
      this.dcI += (i - this.dcI) * 1e-4;
      this.dcQ += (q - this.dcQ) * 1e-4;
      i -= this.dcI;
      q -= this.dcQ;
      this.ii += (i * i - this.ii) * slow;
      this.qq += (q * q - this.qq) * slow;
      this.iq += (i * q - this.iq) * slow;
      const lean = this.iq / this.ii;
      const size = Math.sqrt(Math.max(this.qq - lean * this.iq, 1e-12) / this.ii);
      out[k] = i;
      // Far from alike means there is no signal to judge by yet.
      out[k + 1] = size > 0.7 && size < 1.4 && Math.abs(lean) < 0.3 ? (q - lean * i) / size : q;
    }
    return out;
  }
}

class Listener {
  constructor(socket, sdr) {
    Object.assign(this, { socket, sdr, kept: Buffer.alloc(0), sequence: 0, on: false, mode: IQ, stage: 2, centre: 0, fftStage: 2, fftCentre: 0, pixels: 1024 });
    this.window = [];
    socket.setNoDelay(true);
    socket.on('data', (b) => this.hear(b));
    socket.on('error', () => socket.destroy());
    socket.on('close', () => sdr.leave(this));
  }

  hear(bytes) {
    this.kept = Buffer.concat([this.kept, bytes]);
    while (this.kept.length >= 8) {
      const size = this.kept.readUInt32LE(4);
      if (size > 1024) { this.socket.destroy(); return; }
      if (this.kept.length < 8 + size) return;
      const command = this.kept.readUInt32LE(0);
      const body = this.kept.subarray(8, 8 + size);
      this.kept = this.kept.subarray(8 + size);
      if (command === COMMAND.hello) {
        this.device();
        this.sync();
      } else if (command === COMMAND.ping) {
        this.send(MESSAGE.pong, 0, body);
      } else if (command === COMMAND.setting && size >= 8) {
        this.set(body.readUInt32LE(0), body.readUInt32LE(4));
      }
    }
  }

  send(type, stream, body) {
    // A program that does not keep up loses samples, it does not fill the memory.
    if (this.socket.writableLength > 2_000_000 && type >= 100) return;
    const head = Buffer.alloc(20);
    [(2 << 24) | 1700, type, stream, this.sequence++, body.length].forEach((v, i) => head.writeUInt32LE(v >>> 0, i * 4));
    this.socket.write(Buffer.concat([head, body]));
  }

  words(...values) {
    const b = Buffer.alloc(values.length * 4);
    values.forEach((v, i) => b.writeUInt32LE(Math.max(0, Math.round(v)), i * 4));
    return b;
  }

  device() {
    const { rate } = this.sdr;
    this.send(MESSAGE.device, 0, this.words(0, 0, rate, rate * 0.9, STAGES, 0, 0, LOWEST, HIGHEST, 16, 0, 2));
  }

  sync() {
    const { lo, rate } = this.sdr;
    this.send(MESSAGE.sync, 0, this.words(1, 0, lo, this.centre || lo, this.fftCentre || lo, LOWEST, HIGHEST, lo - rate / 2, lo + rate / 2));
  }

  set(what, value) {
    switch (what) {
      case SETTING.mode: this.mode = value; break;
      case SETTING.streaming: this.on = value === 1; this.sdr.want(); break;
      case SETTING.iqDecimation: this.stage = Math.min(value, STAGES - 1); break;
      case SETTING.iqFrequency:
        this.centre = Math.min(HIGHEST, Math.max(LOWEST, value));
        this.sdr.follow(this.centre, this.sdr.rate >> this.stage);
        break;
      case SETTING.fftDecimation: this.fftStage = Math.min(value, STAGES - 1); break;
      case SETTING.fftFrequency: this.fftCentre = value; break;
      case SETTING.fftPixels: this.pixels = 2 ** Math.round(Math.log2(Math.min(8192, Math.max(256, value)))); break;
      default: return;
    }
    this.cut();
  }

  /** The two slices this program wants of the band the receiver is on. */
  cut() {
    const { lo, rate } = this.sdr;
    const key = [lo, rate, this.centre, this.stage, this.fftCentre, this.fftStage, this.pixels].join();
    if (key === this.key) return;
    this.key = key;
    this.voice = new Slice(rate, (this.centre || lo) - lo, 1 << this.stage);
    this.view = new Slice(rate, (this.fftStage === 0 ? lo : this.fftCentre || lo) - lo, 1 << this.fftStage);
    this.window = [];
  }

  take(iq) {
    if (!this.on) return;
    this.cut();
    if (this.mode & IQ) {
      const v = this.voice.run(iq);
      const body = Buffer.alloc(v.length * 2);
      v.forEach((x, i) => body.writeInt16LE(Math.max(-32768, Math.min(32767, Math.round(x * 32767))), i * 2));
      this.send(MESSAGE.iq16, IQ, body);
    }
    if (this.mode & FFT) {
      for (const x of this.view.run(iq)) this.window.push(x);
      if (this.window.length < this.pixels * 2) return;
      const levels = spectrum(this.window, this.pixels);
      this.window = [];
      // Byte 255 is full scale, half a decibel each step.
      this.send(MESSAGE.fft8, FFT, Buffer.from(Array.from(levels, (x) => Math.max(0, Math.min(255, Math.round(255 + x * 2))))));
    }
  }
}

export class SpyServer {
  constructor({ order, say, port = 5555, swap = false }) {
    Object.assign(this, { order, say, port, swap, rate: 96_000, lo: 7_120_000, listeners: new Set(), balance: new Balance(), sequence: null, holes: 0, running: false });
    this.server = net.createServer((socket) => this.listeners.add(new Listener(socket, this)));
  }

  /** Only for programs on this Mac. */
  open() {
    return new Promise((resolve, reject) => {
      this.server.once('error', reject);
      this.server.listen(this.port, '127.0.0.1', () => { this.port = this.server.address().port; resolve(this.port); });
    });
  }

  close() {
    for (const l of this.listeners) l.socket.destroy();
    this.server.close();
  }

  setRate(rate) {
    if (rate === this.rate) return;
    this.say(`The build sends ${rate / 1000} kHz of band`);
    this.rate = rate;
    // What a program was told at the start is no longer true: it calls again and is told the new rate.
    for (const l of this.listeners) l.socket.destroy();
  }

  want() {
    const on = [...this.listeners].some((l) => l.on);
    if (on === this.running) return;
    this.running = on;
    if (on) this.order(`F ${this.lo}`);
    this.order(on ? 'I 1' : 'I 0');
  }

  leave(listener) {
    this.listeners.delete(listener);
    this.want();
  }

  /** The receiver stays beside the wanted frequency, never on it: at its own centre it hears its own noise. */
  follow(hz, width) {
    const away = Math.abs(hz - this.lo);
    if (away >= Math.min(width / 4, 5000) && away + width / 2 <= this.rate * 0.46) return;
    const aside = Math.round(this.rate * 0.2);
    this.lo = hz + aside <= HIGHEST ? hz + aside : hz - aside;
    this.order(`F ${this.lo}`);
    for (const l of this.listeners) l.sync();
  }

  /** A frame from the cable. */
  frame(sequence, body) {
    if (this.sequence !== null && sequence !== ((this.sequence + 1) & 255)) this.holes += 1;
    this.sequence = sequence;
    const pairs = new Int16Array(body.length / 2);
    for (let i = 0; i < pairs.length; i++) pairs[this.swap ? i ^ 1 : i] = body.readInt16LE(i * 2);
    const iq = this.balance.run(pairs, new Float64Array(pairs.length));
    for (const l of this.listeners) l.take(iq);
  }
}

/** Tells the lines from the frames on the same cable. */
export class Splitter {
  constructor(line, frame) {
    this.line = line;
    this.frame = frame;
    this.kept = Buffer.alloc(0);
  }

  feed(bytes) {
    let b = this.kept.length ? Buffer.concat([this.kept, bytes]) : bytes;
    while (b.length) {
      if (b[0] === 0xa5) {
        if (b.length < 5) break;
        const size = 5 + 4 * b.readUInt16LE(3);
        if (b[1] !== 0x5a || size > 8192) { b = b.subarray(1); continue; }
        if (b.length < size) break;
        this.frame(b[2], b.subarray(5, size));
        b = b.subarray(size);
        continue;
      }
      const end = b.indexOf(10);
      const next = b.indexOf(0xa5);
      if (next >= 0 && (end < 0 || next < end)) { b = b.subarray(next); continue; } // half a line, then a frame
      if (end < 0) { if (b.length > 200) b = b.subarray(b.length); break; }
      const text = b.subarray(0, end).toString('latin1').trim();
      if (text) this.line(text);
      b = b.subarray(end + 1);
    }
    this.kept = Buffer.from(b);
  }
}
