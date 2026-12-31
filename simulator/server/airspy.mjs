// An Airspy on the network that hears air.mjs: what Airspy's SPY Server says with an HF+ Discovery or a Mini plugged in, for Etere.AI, SDR++,
// SDR# and the others. Structures as published in Airspy's spyserver_protocol.h, version 2.0.1700. Two differences from the real one: each
// program has a receiver of its own, and nothing is ever refused.
import net from 'node:net';
import { Band } from '../air.mjs';
import { spectrum } from '../../mac/sdr.mjs';

// `type`: AIRSPY_ONE is 1, AIRSPY_HF 2. Ranges and rates from Airspy's own pages of the two: the HF+ is deaf from 31 to 64 MHz, and no station
// of air.mjs is there.
export const MODELS = {
  hf: { type: 2, serial: 0x3b52a0c1, rate: 768_000, clean: 660_000, stages: 5, low: 500, high: 260_000_000, bits: 18 },
  mini: { type: 1, serial: 0x62cc68ff, rate: 6_000_000, clean: 4_800_000, stages: 8, low: 24_000_000, high: 1_700_000_000, bits: 12 },
};
const HELLO = 0, SET = 2, PING = 3, DEVICE = 0, SYNC = 1, PONG = 2, FFT8 = 301;
const IQ = 1, FFT = 4, EVERY = 40, MOST = 65536;
// Message, bytes of a number and how it is written.
const FORMATS = {
  1: [100, 1, (b, at, x) => b.writeUInt8(Math.round(x * 127) + 128, at)],
  2: [101, 2, (b, at, x) => b.writeInt16LE(Math.round(x * 32767), at)],
  3: [102, 3, (b, at, x) => b.writeIntLE(Math.round(x * 8388607), at, 3)],
  4: [103, 4, (b, at, x) => b.writeFloatLE(x, at)],
};
const words = (...all) => { const b = Buffer.alloc(all.length * 4); all.forEach((v, i) => b.writeUInt32LE(v >>> 0, i * 4)); return b; };

function listen(line, model, log) {
  const { rate, stages, low, high } = model, within = (hz) => Math.min(high, Math.max(low, hz));
  let kept = Buffer.alloc(0), number = 0, on = false, mode = IQ, format = 2, gain = 0, sent = 0, from = 0;
  let pixels = 1024, floor = 0, range = 127, stage = stages, wide = stages, hz = within(7_100_000), centre = hz;
  let band = null, view = null;
  const send = (type, stream, body) => line.write(Buffer.concat([words(2 << 24 | 1700, type, stream, number++, body.length), body]));
  const again = () => {
    (band = new Band(rate >> stage)).tune(hz);
    (view = new Band(rate >> wide)).tune(centre);
    from = performance.now(); sent = 0;
  };
  const sync = () => send(SYNC, 0, words(1, 0, hz, hz, centre, low, high, low, high));
  const set = {
    0: (v) => { mode = v; }, 1: (v) => { on = v === 1; again(); },
    100: (v) => { if (FORMATS[v]) format = v; }, 101: (v) => { hz = within(v); band?.tune(hz); log(`${hz} Hz, ${rate >> stage} samples a second`, ''); sync(); },
    102: (v) => { stage = Math.min(v, stages); again(); }, 103: (v) => { gain = Math.min(v, 100); },
    201: (v) => { centre = within(v); view?.tune(centre); }, 202: (v) => { wide = Math.min(v, stages); again(); },
    203: (v) => { floor = v | 0; }, 204: (v) => { range = Math.min(150, Math.max(10, v)); }, 205: (v) => { pixels = 2 ** Math.round(Math.log2(Math.min(32768, Math.max(128, v)))); },
  };
  line.setNoDelay(true);
  line.on('data', (data) => {
    for (kept = Buffer.concat([kept, data]); kept.length >= 8;) {
      const order = kept.readUInt32LE(0), size = kept.readUInt32LE(4);
      if (size > 1024) return line.destroy();
      if (kept.length < 8 + size) return;
      const body = kept.subarray(8, 8 + size);
      kept = kept.subarray(8 + size);
      if (order === HELLO) {
        send(DEVICE, 0, words(model.type, model.serial, rate, model.clean, stages, 0, 0, low, high, model.bits, 0, 0));
        sync();
      } else if (order === PING) send(PONG, 0, body);
      else if (order === SET && size >= 8) set[body.readUInt32LE(0)]?.(body.readUInt32LE(4));
    }
  });
  let beat = 0;
  const timer = setInterval(() => {
    if (!on) return;
    const due = Math.floor((performance.now() - from) / 1000 * band.rate) - sent;
    sent += due;
    // A program that does not read is not worth a queue.
    if (line.writableLength > 4_000_000) return;
    const t = Date.now() / 1000;
    if (mode & IQ) {
      const [type, bytes, put] = FORMATS[format], up = 10 ** (gain / 20);
      // A computer that cannot make the whole band in time leaves holes, as a busy USB port does.
      for (let left = Math.min(due, band.rate / 4); left > 0; left -= MOST) {
        const iq = band.next(Math.floor(Math.min(left, MOST)), t), body = Buffer.allocUnsafe(iq.length * bytes);
        for (let i = 0; i < iq.length; i++) put(body, i * bytes, Math.max(-1, Math.min(1, iq[i] * up)));
        send(gain << 16 | type, IQ, body);
      }
    }
    if (mode & FFT && beat++ % 2 === 0) {
      const levels = spectrum(view.next(pixels, t), pixels);
      send(FFT8, FFT, Buffer.from(Array.from(levels, (db) => Math.max(0, Math.min(255, Math.round((db - floor + range) / range * 255))))));
    }
  }, EVERY);
  return () => clearInterval(timer);
}

export function open({ model = 'hf', port = 5555, host = '127.0.0.1', change = () => {}, log = () => {} } = {}) {
  const inside = new Set();
  const server = net.createServer((line) => {
    const over = listen(line, MODELS[model], log);
    inside.add(line); change(inside.size);
    line.on('error', () => {}).on('close', () => { over(); inside.delete(line); change(inside.size); });
  });
  return new Promise((done, failed) => {
    server.once('error', failed).listen(port, host, () => done({ port: server.address().port, close: () => { server.close(); for (const l of inside) l.destroy(); } }));
  });
}
