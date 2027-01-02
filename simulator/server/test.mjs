// The radios asked as the programs ask them, and boards with their real firmware on the bench: node simulator/server/test.mjs
import assert from 'node:assert/strict';
import http from 'node:http';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createInterface } from 'node:readline';
import { setTimeout as sleep } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';
import { STATIONS } from '../air.mjs';
import { look } from '../chip.mjs';
import { BUILDS } from './board.mjs';
import { client } from './client.mjs';
import { flash, project } from './project.mjs';
import { bench as radios, serve } from './serve.mjs';

const ROOT = fileURLToPath(new URL('../..', import.meta.url)), VERSION = readFileSync(path.join(ROOT, 'firmware/VERSION'), 'utf8').trim();

// A make-believe Etere.AI, before mac/etere-diy.mjs looks for the real one.
const socket = path.join(os.tmpdir(), `etere-test-${process.pid}.sock`);
process.env.ETERE_SOCKET = socket;
const etere = { mode: 'hf', emission: 'usb', dialHz: 14074000, signalDBm: -73, power: 'on', link: 'online', receiverName: 'Tijarafe' }, asked = [];
const app = http.createServer((q, a) => {
  if (q.url !== '/state') asked.push(q.url);
  const khz = q.url.match(/^\/tune\?khz=(.*)/);
  if (khz) etere.dialHz = Math.round(khz[1] * 1000);
  a.end(JSON.stringify(etere));
}).listen(socket);

const table = await radios({ rigctld: 0, kenwood: 0, rtl: 0, airspyhf: 0, airspymini: 0, zbitx: 0 });
const { openKenwood, openRigctld } = await import('./rig.mjs');
const { open } = await import('./rtl.mjs');
const { open: openAirspy } = await import('./airspy.mjs');
const doors = [await openRigctld(table.rig, { port: 0 }), await openKenwood(table.rig, { port: 0 }), await open({ port: 0 }), await openAirspy({ port: 0, model: 'hf' }), await openAirspy({ port: 0, model: 'mini' })];
const { rig } = table;

function talk(port) {
  const line = net.connect(port, '127.0.0.1');
  let got = '';
  line.on('data', (b) => { got += b.toString('latin1'); });
  return { line, ask: async (text, end) => {
    got = '';
    line.write(text);
    for (let i = 0; i < 200 && !end.test(got); i++) await sleep(5);
    assert.match(got, end, text);
    return got;
  } };
}

{ // Hamlib's own rigctld gives these answers (4.7.2, -m 1): both forms, and what Etere.AI, WSJT-X and Gpredict ask.
  const { line, ask } = talk(doors[0].port);
  assert.equal(await ask('f\n', /\n/), '14074000\n');
  assert.equal(await ask('+\\set_freq 7074000\n', /RPRT.*\n/), 'set_freq: 7074000\nRPRT 0\n');
  assert.equal(await ask('+\\get_freq\n', /RPRT.*\n/), 'get_freq: \nFrequency: 7074000\nRPRT 0\n');
  assert.equal(await ask('M LSB 0\n', /RPRT.*\n/), 'RPRT 0\n');
  assert.equal(await ask('+\\get_mode currVFO\n', /RPRT.*\n/), 'get_mode: \nMode: LSB\nPassband: 2400\nRPRT 0\n');
  assert.equal(await ask('M NONSENSE 0\n', /RPRT.*\n/), 'RPRT -1\n');
  assert.equal(await ask('F 5\n', /RPRT.*\n/), 'RPRT -1\n');
  assert.equal(await ask('\\chk_vfo\n', /\n/), '0\n');
  assert.match(await ask('\\dump_state\n', /done\n/), /^1\n2\n0\n/);
  assert.match(await ask('+\\get_level STRENGTH\n', /RPRT.*\n/), /^get_level: STRENGTH\n-?\d+\nRPRT 0\n$/);
  await ask('T 1\n', /RPRT 0/); assert.equal(rig.ptt, true); await ask('T 0\n', /RPRT 0/); assert.equal(rig.ptt, false);
  line.end();
}

{ // A Kenwood on a line: it sees where rigctld left the radio.
  const { line, ask } = talk(doors[1].port);
  assert.equal(await ask('ID;FA;MD;', /MD.;/), 'ID019;FA00007074000;MD1;');
  await ask('FA00014074000;MD2;FA;', /FA.*;/);
  assert.deepEqual([rig.hz, rig.mode], [14074000, 'USB']);
  const state = await ask('IF;', /;/);
  assert.equal(state.length, 38);
  assert.equal(state.slice(2, 13), '00014074000');
  assert.equal(state[29], '2');
  line.end();
}

{ // The receiver: the carriers are where the table of stations says, in the units a program works with.
  const line = net.connect(doors[2].port, '127.0.0.1');
  const parts = [];
  line.on('data', (b) => parts.push(b));
  const order = (n, value) => { const b = Buffer.alloc(5); b[0] = n; b.writeUInt32BE(value, 1); line.write(b); };
  order(2, 240000); order(1, 9550000);
  await sleep(700);
  line.destroy();
  const all = Buffer.concat(parts);
  assert.equal(all.toString('latin1', 0, 4), 'RTL0');
  assert.ok(all.length > 240000 * 2 * 0.4, `only ${all.length} bytes`);
  const iq = all.subarray(all.length - 2 * 16384 & ~1); // the length is even: twelve bytes, then pairs
  const strength = (hz) => { let re = 0, im = 0; for (let i = 0; i < 16384; i++) { const w = 2 * Math.PI * hz * i / 240000, a = iq[2 * i] - 127.5, b = iq[2 * i + 1] - 127.5; re += a * Math.cos(w) + b * Math.sin(w); im += b * Math.cos(w) - a * Math.sin(w); } return 10 * Math.log10((re * re + im * im) / 16384 ** 2 + 1e-9); };
  assert.ok(STATIONS.some((s) => s.hz === 9600000));
  assert.ok(strength(50000) > strength(-50000) + 25, `carrier ${strength(50000)}, its mirror ${strength(-50000)}`);
}

// The two Airspys, as a program meets their SPY Server: who they are, then I and Q in 16 bits with the carrier where the table says.
for (const [at, type, hz, station] of [[3, 2, 9550000, 9600000], [4, 1, 100_000_000, null]]) {
  const line = net.connect(doors[at].port, '127.0.0.1'), got = [];
  let kept = Buffer.alloc(0);
  line.on('data', (b) => {
    for (kept = Buffer.concat([kept, b]); kept.length >= 20 && kept.length >= 20 + kept.readUInt32LE(16);) {
      got.push({ type: kept.readUInt32LE(4) & 0xffff, body: kept.subarray(20, 20 + kept.readUInt32LE(16)) });
      kept = kept.subarray(20 + kept.readUInt32LE(16));
    }
  });
  const say = (order, ...body) => { const b = Buffer.alloc(8 + 4 * body.length); [order, 4 * body.length, ...body].forEach((v, i) => b.writeUInt32LE(v, 4 * i)); line.write(b); };
  const hello = Buffer.concat([Buffer.alloc(12), Buffer.from('test')]);
  hello.writeUInt32LE(0, 0); hello.writeUInt32LE(8, 4); hello.writeUInt32LE(2 << 24 | 1700, 8);
  line.write(hello);
  await sleep(200);
  const device = got.find((m) => m.type === 0).body, stages = device.readUInt32LE(16);
  assert.deepEqual([device.length, device.readUInt32LE(0), got.find((m) => m.type === 1).body.length], [48, type, 36]);
  say(2, 0, 1); say(2, 100, 2); say(2, 101, hz); say(2, 102, Math.min(2, stages)); say(2, 1, 1);
  await sleep(600);
  line.destroy();
  const rate = device.readUInt32LE(8) >> Math.min(2, stages), iq = Buffer.concat(got.filter((m) => m.type === 101).map((m) => m.body));
  assert.ok(iq.length > rate * 4 * 0.2, `only ${iq.length} bytes`);
  if (station) {
    const n = 16384, from = iq.length - 4 * n;
    const strength = (f) => { let re = 0, im = 0; for (let i = 0; i < n; i++) { const w = 2 * Math.PI * f * i / rate, a = iq.readInt16LE(from + 4 * i), b = iq.readInt16LE(from + 4 * i + 2); re += a * Math.cos(w) + b * Math.sin(w); im += b * Math.cos(w) - a * Math.sin(w); } return 10 * Math.log10((re * re + im * im) / n ** 2 + 1e-9); };
    assert.ok(strength(station - hz) > strength(hz - station) + 25, `carrier ${strength(station - hz)}, its mirror ${strength(hz - station)}`);
  }
}

const page = await serve(table, 0), here = page.url.slice(0, -1), port = Number(new URL(page.url).port);

// Every device with its case and without, and the board of each chip.
const pictured = Object.fromEntries(Object.entries(BUILDS).filter(([, b]) => b.knob || b.screen));
for (const [key, build] of Object.entries(pictured)) {
  assert.ok(build.knob || build.touch, key);
  for (const [x, y] of [build.screen, build.knob].filter(Boolean).flat()) assert.ok(x >= 0 && x <= 1200 && y >= 0 && y <= 800, `${key}: ${x}, ${y}`);
  if (!build.board) continue;
  const { knob, screen, keys } = build.board;
  for (const [with_, without] of [[build.knob, knob], [build.screen, screen]]) assert.equal(Boolean(with_), Boolean(without), key);
  assert.deepEqual(keys.map((k) => [k.name, k.pin]), build.keys.map((k) => [k.name, k.pin]), key);
  for (const [x, y] of [screen, ...keys.map((k) => k.at)].filter(Boolean).flat()) assert.ok(x >= 0 && x <= 1200 && y >= 0 && y <= 800, `${key}: ${x}, ${y}`);
}
for (const name of [...Object.keys(pictured).flatMap((key) => (pictured[key].board ? [key, `${key}-board`] : [key])), 'esp32-board', 'esp32s3-board', 'esp32c3-board', 'esp32c6-board']) {
  const answer = await fetch(`${here}/${name}.jpg`);
  assert.equal(answer.status, 200, name);
  assert.equal(Buffer.from(await answer.arrayBuffer()).readUInt16BE(0), 0xffd8, name);
}
// The window in the language of the computer, the nearest there is.
const { LANGUAGES, nearest } = await import('../hardware/tongue.mjs');
for (const code of LANGUAGES) assert.equal((await fetch(`${here}/languages/${code}.json`)).status, 200, code);
for (const [wanted, code] of [[['it-IT', 'en'], 'it'], [['pt-PT'], 'pt-PT'], [['pt-BR'], 'pt-BR'], [['zh-TW'], 'zh-Hant'], [['zh-Hans-CN'], 'zh-Hans'], [['no'], 'nb'], [['xx', 'de-AT'], 'de'], [['en-GB', 'it'], 'en'], [[], 'en']]) assert.equal(nearest(wanted), code, wanted.join());
const raw = (method, where, headers = {}, body) => new Promise((done, failed) => http.request({ host: '127.0.0.1', port, method, path: where, headers }, done).on('error', failed).end(body));
const ours = { Origin: here, 'X-Etere': '1' };

{ // Another site, a name of its own for this address, a plain form: none of them gets to a radio.
  for (const headers of [{ Origin: 'https://example.com' }, { Host: `example.com:${port}` }, { 'Sec-Fetch-Site': 'cross-site' }])
    for (const where of ['/board', '/board/frame', '/state']) assert.equal((await raw('GET', where, headers)).statusCode, 403);
  assert.equal((await raw('POST', '/state', { Origin: here }, '{"hz":1}')).statusCode, 403);
  assert.equal((await raw('POST', '/state', { ...ours, Origin: 'https://example.com' }, '{"hz":7000000}')).statusCode, 403);
  assert.equal((await raw('GET', '/../mac/etere-diy.mjs')).statusCode, 404);
  assert.equal((await raw('GET', '/server/serve.mjs')).statusCode, 404);
}

const bench = client(port), news = [];
page.board.on('news', (x) => news.push(x));
const wait = async (wanted, what) => { for (let i = 0; i < 1500; i++) { const x = news.find(wanted); if (x) { news.length = 0; return x; } await sleep(10); } assert.fail(`never came: ${what ?? wanted}, but ${JSON.stringify(news.filter((x) => !x.speed).slice(-20))}`); };
const until = async (so, what) => { for (let i = 0; i < 300; i++) { if (await so()) return; await sleep(50); } assert.fail(what()); };
const line = (start) => wait((x) => x.line?.startsWith(start), start);
// Until the board has read its first frequency a knob has nothing to move, and its clicks are let go: a board that is drawing reads it a moment after it was sent.
const tuned = async (start) => {
  await line(start);
  const { speed: { seconds } } = await wait((x) => x.speed, 'the clock of the chip');
  await wait((x) => x.speed?.seconds > seconds + 0.3, 'a third of a second of the chip');
};
const firmware = (key) => project(path.join(ROOT, `dist/etere-${key}-${VERSION}.bin`)).image;

// The chips of others, with a sketch of Arduino: the knob, which it hears by interrupts, the serial port, the LED and the display.
for (const [key, chip, refused] of [['d1mini', 'esp8266', '12:11:10:9:ili9341'], ['uno', 'atmega328p', '1:0x3c:ssd1306']]) {
  const { spec } = project(key), image = flash(path.join(ROOT, 'simulator', BUILDS[key].firmware)), [{ pin: led }] = spec.leds;
  assert.equal(look(image).name, chip);
  await assert.rejects(bench.run({ spec: { name: 'x', devices: [refused] }, image }), /refused/);
  await bench.run({ spec });
  await line('ready: turn the knob');
  assert.ok(!page.board.lines.some((l) => /rf\[|ets Jan|SDK ver/.test(l.line)), 'the log of the ESP8266 before the sketch, at another speed');
  await bench.act({ trace: 'start', pins: `${led},${spec.encoder[0]}` });
  await bench.act({ turn: 5 });
  await line('7105000 Hz');
  await bench.act({ press: 'knob' });
  await line('step 10 kHz');
  await bench.act({ turn: -8 });
  await line('7025000 Hz');
  await bench.act({ say: '14074000' });
  await line('14074000 Hz');
  // Upright, the frequency is above and the lower right corner is empty. A busy computer gives the board its time late: this waits for what is to be there.
  const lit = (x0, y0) => { let n = 0; for (let y = y0; y < y0 + 16; y++) for (let x = x0; x < x0 + 40; x++) n += page.board.frame?.dots?.[y * 128 + x] === 0xffff; return n; };
  await until(() => lit(0, 20) > 100 && lit(88, 48) === 0, () => `${key}: ${lit(0, 20)} and ${lit(88, 48)} dots`);
  const png = await bench.screen();
  assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], [128, 64]);
  await until(async () => (await bench.waves()).split(`g${led}\n`).length > 4, () => `${key}: its LED does not move`);
  const waves = await bench.waves(), edges = waves.split('#').slice(2).flatMap((x) => { const [ns, ...all] = x.trim().split('\n'); return all.map((e) => [Number(ns), Number(e.slice(2))]); });
  assert.equal(edges.filter(([, pin]) => pin === spec.encoder[0]).length, 2 * (5 + 8), `${key}: ${waves}`);
  const [one, two] = edges.filter(([, pin]) => pin === led);
  assert.ok(Math.abs(two[0] - one[0] - 500e6) < 40e6, `${key}: its LED moves every ${(two[0] - one[0]) / 1e6} ms`);
  await bench.stop();
}

// And what else a sketch asks of them: server/probes says it one thing a line.
for (const [key, file, devices, button, pwm, hz, duty, restart] of [
  ['d1mini', 'probe-d1mini.bin', ['14:13:15:0:ili9341'], 5, 4, 1000, 0.25, /^reset Deep-Sleep Wake$/],
  ['uno', 'probe-uno.hex', ['13:11:10:9:ili9341'], 2, 6, 976.56, 65 / 256, /^restarted, eeprom 77$/],
]) {
  const analogue = key === 'uno' ? [14, 5] : [17, 3.3];
  await bench.run({ spec: { name: key, devices, turned: 0, keys: [] }, image: flash(path.join(ROOT, 'simulator/server/probes', file)) });
  await line('go?');
  for (let i = 0; i < 3; i++) { await bench.act({ press: button, ms: 5 }); await sleep(20); }
  await bench.act({ pin: analogue[0], volts: analogue[1] / 2 });
  await assert.rejects(bench.act({ pin: 1, volts: 1 }), /analogue pins/);
  await bench.act({ trace: 'start', pins: `${pwm}` });
  await until(async () => (await bench.waves()).split('#').length > 60, () => `${key}: no PWM on ${pwm}`);
  await bench.act({ trace: 'stop' });
  const turns = (await bench.waves()).split('#').slice(2).map((x) => x.trim().split('\n')).map(([ns, e]) => [Number(ns), e[0]]), ups = turns.filter(([, to]) => to === '1');
  const period = (ups.at(-1)[0] - ups[0][0]) / (ups.length - 1), high = turns.slice(turns.indexOf(ups[0])).reduce((sum, [ns, to], i, all) => sum + (to === '1' && all[i + 1] ? all[i + 1][0] - ns : 0), 0) / ups.length;
  assert.ok(Math.abs(period * hz / 1e9 - 1) < 0.02 && Math.abs(high / period - duty) < 0.02, `${key}: PWM of ${1e9 / period} Hz, high for ${high / period}`);
  const dots = (colour) => page.board.frame?.dots?.filter((dot) => dot === colour).length;
  await until(() => dots(0xf800) === 3600 && dots(0x07e0) === 3600 && dots(0x000f) === 240 * 320 - 7200, () => `${key}: ${[0xf800, 0x07e0, 0x000f].map(dots)} dots of red, green and blue`);
  await bench.act({ say: 'go' });
  await wait((x) => restart.test(x.line ?? ''), String(restart));
  const said = (what) => Number((page.board.lines.find((l) => l.line.startsWith(what))?.line ?? '').slice(what.length).match(/\d+/)?.[0]), near = (n, wanted, by) => assert.ok(Math.abs(n - wanted) <= by, `${key}: ${n}, not ${wanted}`);
  near(said('a0 '), 512, 1);
  assert.equal(said('falls '), 3, key);
  if (key === 'd1mini') near(said('ticks '), 50, 1);
  near(said('576 bytes in '), key === 'uno' ? 48960 : 50000, 200);      // ten bits each, at 115200: the Uno's clock makes it 117647
  near(said('1000 us are '), 1000, 20);
  if (key === 'd1mini') assert.ok(page.board.lines.some((l) => l.line === 'littlefs a file'));
  await bench.stop();
}

// The rest needs the firmware: scripts/build.sh makes it, and the tests of the radios alone go without.
if (existsSync(path.join(ROOT, `dist/etere-dial-${VERSION}.bin`))) {
  // A board with its real firmware, its cable up to Etere.AI through the program a real board needs.
  await bench.run(project('dial', { to: 'etere' }));
  await tuned('S 14074000 USB');
  await bench.act({ turn: 1 });
  await line('S 14075000 USB');
  await bench.act({ press: 'power' }); await bench.act({ press: 'scan' });
  for (let i = 0; i < 300 && !asked.includes('/scan?do=start'); i++) await sleep(10);
  assert.ok(asked.includes('/power?on=0') && asked.includes('/scan?do=start'), asked.join());

  // Another on the radio of the bench. Not a click is lost, on either kind of encoder, and none counts for two.
  for (const [key, clicks] of [['rotary', 12], ['rotary146', -5], ['rotary21', 5], ['embed', -12], ['pager', 7]]) {
    rig.set({ hz: 7050000, mode: 'CW' });
    await bench.run(project(key));
    await tuned('S 7050000 CW');
    await bench.act({ turn: clicks });
    await line(`S ${7050000 + 1000 * clicks} CW`);
  }

  // A finger is a knob, chooses the step from the figures and presses the keys, on a picture that FLIP has turned too.
  rig.set({ hz: 7050000, mode: 'CW' });
  await bench.run(project('advance'));
  await tuned('S 7050000 CW');
  await bench.act({ drag: [60, 120, 84, 120] });
  await line('S 7051000 CW');
  for (let flips = 0; flips < 2; flips++) {
    // The finger is on the glass: with the picture upside down, the same figure is at the opposite corner.
    const on = (...at) => (flips ? at.map((v, i) => (i % 2 ? 239 : 319) - v) : at);
    await bench.act({ drag: on(300, 60) }); // the last figure: 10 Hz
    const was = rig.hz;
    await bench.act({ drag: on(60, 120, 84, 120) });
    await line(`S ${was + 10} CW`);
    await bench.act({ drag: on(290, 210) });
  }
  await assert.rejects(bench.act({ turn: 1 }), /no knob/);

  // The T-Embed SI4732 with the firmware it is sold with: it starts, finds its receiver and draws.
  await bench.run(project('embed4732'));
  const colours = () => new Set(page.board.frame?.dots ?? []).size;
  for (let i = 0; i < 300 && colours() < 3; i++) await sleep(100);
  await bench.act({ press: 'knob' }); // the first time it shows where its manual is, and waits for the knob
  for (let i = 0; i < 300 && colours() < 6; i++) await sleep(100);
  assert.ok(colours() >= 6, `ATS-Mini has drawn nothing: ${colours()} colours`);
  await assert.rejects(bench.act({ drag: [1, 1] }), /feels nothing/);

  // The display is what is on the glass: a round one lit in the middle and dark in the corners, written from left to right.
  rig.set({ hz: 7038000, mode: 'CW' });
  await bench.run(project('rotary'));
  await line('S 7038000 CW');
  const dark = (x) => {
    const { wide, dots } = page.board.frame;
    let n = 0;
    for (let y = 88; y < 124; y++) for (let i = x; i < x + 40; i++) n += (dots[y * wide + i] >> 11) < 8;
    return n;
  };
  // The answer is on the glass a moment after it is on the line, more where the computer is busy.
  for (let i = 0; i < 100 && dark(175) <= 1.5 * dark(20); i++) await sleep(100);
  assert.ok(dark(175) > 1.5 * dark(20), `mirrored: ${dark(20)} dark dots on the left, ${dark(175)} on the right`);
  const png = await bench.screen(), { wide, high } = page.board.frame;
  assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20), wide, high], [240, 240, 240, 240]);

  // Its two larger sisters: each with its own display, and the push of the larger on an expander. Held, the ring opens the row of keys.
  for (const [key, side] of [['rotary146', 360], ['rotary21', 480]]) {
    rig.set({ hz: 7038000, mode: 'CW' });
    await bench.run(project(key));
    await line('S 7038000 CW');
    const dots = (left, top, w, h) => { // places on the 240 of the small one
      const { wide, dots } = page.board.frame, s = side / 240;
      let n = 0;
      for (let y = top * s; y < (top + h) * s; y++) for (let x = left * s; x < (left + w) * s; x++) n += (dots?.[Math.floor(y) * wide + Math.floor(x)] >> 11) < 8;
      return n;
    };
    for (let i = 0; i < 100 && !(dots(175, 88, 40, 36) > 1.5 * dots(20, 88, 40, 36)); i++) await sleep(100);
    assert.ok(dots(175, 88, 40, 36) > 1.5 * dots(20, 88, 40, 36), `${key}, mirrored or dark`);
    assert.deepEqual([page.board.frame.wide, page.board.frame.high], [side, side]);
    // Pixels that reach the glass late move it sideways: the mode is written in the middle.
    const half = [dots(60, 58, 60, 24), dots(120, 58, 60, 24)];
    assert.ok(Math.min(...half) > 0.6 * Math.max(...half), `${key}, not in the middle: ${half}`);
    const before = dots(86, 148, 68, 30);
    await bench.act({ press: 'knob', ms: 1200 });
    for (let i = 0; i < 100 && dots(86, 148, 68, 30) < 2 * before + 500; i++) await sleep(100);
    assert.ok(dots(86, 148, 68, 30) >= 2 * before + 500, `${key}: the row of keys did not open, ${before} and ${dots(86, 148, 68, 30)} dark dots`);
  }
  await bench.run(project('rotary'));
  await line('S 7038000 CW');

  // The logic analyser sees the contacts of a click, and says so in a file others read.
  await bench.act({ trace: 'start', pins: '45,42' });
  await bench.act({ turn: 1 });
  await line('S 7039000 CW');
  const vcd = await bench.waves();
  assert.match(vcd, /\$timescale/);
  assert.ok(vcd.split('\n').filter((l) => /^[01]\S/.test(l)).length >= 4, vcd.slice(0, 400));
  await bench.act({ turn: -1 });
  await line('S 7038000 CW');

  // An AI's tools on the same board.
  const ai = spawn(process.execPath, [path.join(ROOT, 'simulator/server/cli.mjs'), 'mcp', '--port', String(port)], { stdio: ['pipe', 'pipe', 'inherit'] });
  const answers = createInterface({ input: ai.stdout })[Symbol.asyncIterator]();
  let id = 0;
  const call = async (method, params) => { ai.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', id: ++id, method, params })}\n`); const a = JSON.parse((await answers.next()).value); assert.equal(a.id, id); return a.result; };
  const tool = (name, given) => call('tools/call', { name, arguments: given });
  assert.equal((await call('initialize', { protocolVersion: '2025-06-18', capabilities: {} })).serverInfo.name, 'etere-simulator');
  assert.ok((await call('tools/list')).tools.every((t) => t.description && t.inputSchema.type === 'object'));
  await tool('turn_knob', { clicks: 2 });
  assert.match((await tool('read_serial', { wait_for: 'S 7040000' })).content[0].text, /^(?!"S 7040000)/);
  assert.equal(rig.hz, 7040000);
  const [picture] = (await tool('look')).content;
  assert.equal(Buffer.from(picture.data, 'base64').toString('latin1', 1, 4), 'PNG');
  assert.ok((await tool('press_key', { key: 'nothing' })).isError);
  ai.stdin.end();

  // A firmware of somebody else: the pieces as the three tools leave them, and what cannot run says why.
  const image = Buffer.from(firmware('dial')), there = mkdtempSync(path.join(os.tmpdir(), 'etere-'));
  const put = (name, bytes) => writeFileSync(path.join(there, name), bytes);
  put('bootloader.bin', image.subarray(0, 0x7000)); put('partitions.bin', image.subarray(0x8000, 0x8c00)); put('firmware.bin', image.subarray(0x10000));
  assert.ok(Buffer.from(flash(there)).equals(image)); // PlatformIO
  assert.ok(Buffer.from(flash(path.join(there, 'firmware.bin'))).equals(image));
  put('flasher_args.json', JSON.stringify({ flash_files: { '0x0': 'bootloader.bin', '0x8000': 'partitions.bin', '0x10000': 'firmware.bin' } }));
  assert.ok(Buffer.from(flash(there)).equals(image)); // ESP-IDF
  put('mine.json', JSON.stringify({ firmware: 'firmware.bin', devices: BUILDS.dial.devices, keys: [{ name: 'go', pin: 7 }] }));
  await bench.run(project(path.join(there, 'mine.json')));
  await wait((x) => x.line?.startsWith('H 1 dial'), 'the greeting of a board from a file');
  await bench.act({ press: 'go' });
  await line('A power');
  rmSync(there, { recursive: true });
  await assert.rejects(bench.run({ spec: { name: 'x', devices: [] }, image: Buffer.alloc(100_000) }), /image/);
} else console.log('no firmware in dist/: the boards are not tried');

{ // The MIDI controller: what each order sends and, on a Mac, a port that others see and that takes it.
  const { plug, strokes } = await import('./midi.mjs');
  assert.deepEqual(strokes('turn 100 2'), [[0xb0, 100, 65], 20, [0xb0, 100, 65], 20]);
  assert.deepEqual(strokes('turn 100 -1'), [[0xb0, 100, 63], 20]);
  assert.deepEqual(strokes('step 7 -1'), [[0xb0, 7, 126], 20]);
  assert.deepEqual(strokes('set 101 127'), [[0xb0, 101, 127]]);
  assert.deepEqual(strokes('notes 100 1'), [[0x90, 61, 127], [0x80, 61, 0], 20]);
  assert.deepEqual(strokes('notes 117 -1'), [[0x90, 94, 127], [0x80, 94, 0], 20]);
  assert.deepEqual(strokes('press 31 5'), [[0x90, 31, 127], 5, [0x80, 31, 0]]);
  for (const wrong of ['set 101 128', 'press', 'turn 100', 'notes 99 1', 'sing 1']) assert.throws(() => strokes(wrong));
  if (process.platform === 'darwin') {
    // Another program listens, as Etere.AI does: osascript cannot, so the count of sources is what it sees.
    const sources = () => new Promise((done) => {
      const look = spawn('/usr/bin/osascript', ['-l', 'JavaScript', '-e', "ObjC.import('CoreMIDI'); $.MIDIGetNumberOfSources()"]);
      look.stdout.on('data', (b) => done(Number(b)));
    });
    const before = await sources(), midi = await plug('etere-simulator test');
    assert.equal(await sources(), before + 1);
    await midi.send('turn 100 3');
    await midi.close();
    assert.equal(await sources(), before);
  }
}

page.close(); app.close(); for (const d of doors) d.close(); table.close();
rmSync(socket, { force: true });
console.log('simulator: ok');
process.exit(0);
