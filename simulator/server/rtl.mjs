// An RTL-SDR on the network that hears air.mjs: the protocol of rtl_tcp, for Etere.AI, SDR++, Gqrx, SDR#, GNU Radio and the others.
import net from 'node:net';
import { Band } from '../air.mjs';

const GAINS = [0, 9, 14, 27, 37, 77, 87, 125, 144, 157, 166, 197, 207, 229, 254, 280, 297, 328, 338, 364, 372, 386, 402, 421, 434, 439, 445, 480, 496];
const EVERY = 40; // milliseconds between two pieces

export function open({ port = 1234, host = '127.0.0.1', change = () => {} } = {}) {
  const inside = new Set();
  const server = net.createServer((line) => {
    inside.add(line); change(inside.size);
    line.setNoDelay(true);
    const hello = Buffer.alloc(12);
    hello.write('RTL0'); hello.writeUInt32BE(5, 4); hello.writeUInt32BE(GAINS.length, 8);
    line.write(hello);
    let band = new Band(2048000), rest = Buffer.alloc(0), gain = 0, sent = 0, from = performance.now();
    const world = Date.now() / 1000;
    line.on('data', (data) => {
      for (rest = Buffer.concat([rest, data]); rest.length >= 5; rest = rest.subarray(5)) {
        const value = rest.readUInt32BE(1);
        switch (rest[0]) {
          case 1: band.tune(value); break;
          case 2: if (value >= 225001 && value <= 3200000) { const { hz } = band; band = new Band(value); band.tune(hz); from = performance.now(); sent = 0; } break;
          case 4: gain = value / 10 - 30; break;
          case 13: gain = (GAINS[value] ?? 300) / 10 - 30; break;
          case 3: if (!value) gain = 0; break;
        }
      }
    });
    const timer = setInterval(() => {
      const now = performance.now();
      const count = Math.min(Math.floor((now - from) / 1000 * band.rate) - sent, Math.floor(band.rate / 4));
      // A program that does not read is not worth a queue.
      if (count <= 0 || line.writableLength > band.rate) { if (count > band.rate / 5) { sent += count; } return; }
      const iq = band.next(count, Date.now() / 1000), bytes = Buffer.allocUnsafe(iq.length), up = 127 * 10 ** (gain / 20);
      for (let i = 0; i < iq.length; i++) { const x = iq[i] * up + 127.4 + Math.random(); bytes[i] = x < 0 ? 0 : x > 255 ? 255 : x; }
      sent += count;
      line.write(bytes);
    }, EVERY);
    const over = () => { clearInterval(timer); inside.delete(line); change(inside.size); };
    line.on('error', () => {}).on('close', over);
  });
  return new Promise((done, failed) => {
    server.once('error', failed).listen(port, host, () => done({ port: server.address().port, close: () => { server.close(); for (const l of inside) l.destroy(); } }));
  });
}
