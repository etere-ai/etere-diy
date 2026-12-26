// Asks the SDR's SpyServer for 7098 and 7103 kHz, and looks for the test station of the emulated build on 7100 kHz.
//   listen.mjs <port>
import net from 'node:net';
import { spectrum } from '../mac/sdr.mjs';

const words = (...v) => { const b = Buffer.alloc(v.length * 4); v.forEach((x, i) => b.writeUInt32LE(x, i * 4)); return b; };
const set = (k, v) => words(2, 8, k, v);

/** The strongest thing in the slice around `hz`: how far from the middle, and how loud. */
async function look(hz) {
  const socket = net.connect(Number(process.argv[2]), '127.0.0.1');
  let kept = Buffer.alloc(0);
  let rate = 0;
  let iq = [];
  let frames = 0;
  const from = Date.now();
  await new Promise((resolve, reject) => {
    socket.on('error', reject);
    socket.on('data', (b) => {
      kept = Buffer.concat([kept, b]);
      while (kept.length >= 20 && kept.length >= 20 + kept.readUInt32LE(16)) {
        const type = kept.readUInt32LE(4);
        const body = kept.subarray(20, 20 + kept.readUInt32LE(16));
        kept = kept.subarray(20 + body.length);
        if (type === 0) rate = body.readUInt32LE(8) >> 2;
        if (type === 101 && ++frames > 60) for (let i = 0; i < body.length; i += 2) iq.push(body.readInt16LE(i) / 32768);
        if (iq.length >= 16384) resolve();
      }
    });
    socket.write(Buffer.concat([words(0, 8, (2 << 24) | 1700, 0x54534554), set(0, 1), set(102, 2), set(101, hz), set(1, 1)]));
    setTimeout(() => reject(new Error(`nothing in 25 seconds on ${hz}, ${frames} frames`)), 25_000).unref();
  });
  socket.destroy();
  const s = spectrum(iq.slice(-16384), 8192);
  const top = s.indexOf(Math.max(...s));
  return { off: ((top - 4096) * rate) / 8192, level: s[top], rate, seconds: (Date.now() - from) / 1000 };
}

for (const hz of [7_098_000, 7_103_000]) {
  const r = await look(hz);
  console.log(`    tuned to ${hz / 1000} kHz: a carrier at ${((hz + r.off) / 1000).toFixed(2)} kHz, ${r.level.toFixed(0)} dBFS, ${r.rate} samples a second`);
  if (Math.abs(hz + r.off - 7_100_000) > 10) { console.error('not where the station is'); process.exit(1); }
}
