// The SDR's side of the Mac program: node mac/test.mjs
import assert from 'node:assert/strict';
import net from 'node:net';
import { Balance, Slice, SpyServer, Splitter, spectrum } from './sdr.mjs';

const tone = (n, hz, rate, level = 0.25, skew = 0, gain = 1) => {
  const iq = new Float64Array(2 * n);
  for (let i = 0; i < n; i++) {
    const w = (2 * Math.PI * hz * i) / rate;
    iq[2 * i] = level * Math.cos(w);
    iq[2 * i + 1] = level * gain * Math.sin(w + skew);
  }
  return iq;
};
const loudest = (levels) => levels.indexOf(Math.max(...levels));

{ // A tone comes out where it should, and what is outside does not.
  const s = spectrum(tone(1024, 12_000, 96_000), 1024);
  assert.equal(loudest(s), 512 + 128);
  assert.ok(Math.abs(Math.max(...s) - 20 * Math.log10(0.25)) < 0.1);
  const cut = new Slice(96_000, 20_000, 4);
  const kept = cut.run(tone(8192, 21_500, 96_000));
  const seen = spectrum(kept.slice(-2048), 1024);
  assert.equal(loudest(seen), 512 + 64);
  assert.ok(Math.abs(Math.max(...seen) + 12.04) < 0.2);
  const other = spectrum(new Slice(96_000, 20_000, 4).run(tone(8192, -10_000, 96_000)).slice(-2048), 1024);
  assert.ok(Math.max(...other) < -80, `a station outside leaks: ${Math.max(...other)}`);
}

{ // The mirror image goes away.
  const raw = tone(400_000, 12_000, 96_000, 0.25, 0.05, 0.93);
  const pairs = Int16Array.from(raw, (x) => Math.round(x * 32768 + 300));
  const image = (iq) => { const s = spectrum(iq.slice(-2048), 1024); return s[512 - 128] - s[512 + 128]; };
  const before = image(raw);
  const after = image(new Balance().run(pairs, new Float64Array(pairs.length)));
  assert.ok(before > -33 && after < -50, `image ${before} then ${after}`);
}

{ // Lines and frames on one cable, in pieces of any size.
  const frame = Buffer.concat([Buffer.from([0xa5, 0x5a, 7, 2, 0]), Buffer.from([10, 0, 0xa5, 0x5a, 1, 2, 3, 4])]);
  const all = Buffer.concat([Buffer.from('H 1 sdr 0.1.0\nR 96000 16\n'), frame, frame, Buffer.from('R 48000 16\n'), frame]);
  for (const size of [1, 3, 7, 1000]) {
    const got = [];
    const s = new Splitter((l) => got.push(l), (n, b) => got.push([n, b.length]));
    for (let i = 0; i < all.length; i += size) s.feed(all.subarray(i, i + size));
    assert.deepEqual(got, ['H 1 sdr 0.1.0', 'R 96000 16', [7, 8], [7, 8], 'R 48000 16', [7, 8]]);
  }
}

{ // A program asks for a station and gets it in the middle.
  const orders = [];
  const server = new SpyServer({ order: (x) => orders.push(x), say: () => {}, port: 0 });
  const port = await server.open();
  const words = (...v) => { const b = Buffer.alloc(v.length * 4); v.forEach((x, i) => b.writeUInt32LE(x, i * 4)); return b; };
  const set = (k, v) => words(2, 8, k, v);
  const c = net.connect(port, '127.0.0.1');
  const got = {};
  let kept = Buffer.alloc(0);
  c.on('data', (b) => {
    kept = Buffer.concat([kept, b]);
    while (kept.length >= 20 && kept.length >= 20 + kept.readUInt32LE(16)) {
      const size = kept.readUInt32LE(16);
      (got[kept.readUInt32LE(4)] ??= []).push(kept.subarray(20, 20 + size));
      kept = kept.subarray(20 + size);
    }
  });
  const pause = (ms) => new Promise((r) => setTimeout(r, ms));
  c.write(Buffer.concat([words(0, 8, (2 << 24) | 1700, 0x41414141), set(0, 5), set(102, 2), set(101, 7_100_000), set(202, 2), set(205, 1024), set(201, 7_100_000), set(1, 1)]));
  await pause(200);
  assert.equal(got[0][0].readUInt32LE(8), 96_000);
  assert.equal(got[1][0].length, 36);
  assert.equal(orders.at(-1), 'I 1');
  assert.ok(server.lo !== 7_100_000 && orders.includes(`F ${server.lo}`));
  const air = tone(256 * 100, 7_103_000 - server.lo, 96_000);
  for (let k = 0; k < 100; k++) {
    const b = Buffer.alloc(1024);
    for (let i = 0; i < 512; i++) b.writeInt16LE(Math.round(air[k * 512 + i] * 32767), i * 2);
    server.frame(k, b);
  }
  await pause(200);
  const picture = got[301].at(-1);
  assert.equal(loudest([...picture]), 512 + 128, 'the station is 3 kHz above the middle');
  const sound = Buffer.concat(got[101]);
  const iq = Array.from({ length: sound.length / 2 }, (_, i) => sound.readInt16LE(i * 2) / 32768);
  assert.equal(loudest(spectrum(iq.slice(-2048), 1024)), 512 + 128);
  assert.equal(server.holes, 0);
  c.destroy();
  await pause(100);
  assert.equal(orders.at(-1), 'I 0');
  server.close();
}
console.log('mac: ok');
