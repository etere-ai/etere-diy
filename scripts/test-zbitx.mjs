#!/usr/bin/env node
// The made-up zBitx against what PROTOCOL.md says of the real one: node scripts/test-zbitx.mjs
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { EventEmitter } from 'node:events';
import { readFileSync } from 'node:fs';
import net from 'node:net';
import test from 'node:test';
import { turn } from '../simulator/chip.mjs';
import { ZBitx, open, start } from '../simulator/zbitx.mjs';

function program(radio) {
  const heard = [], me = radio.join((l) => heard.push(l));
  heard.length = 0;
  return { heard, say: (l) => { heard.length = 0; me.take(l); return [...heard]; }, leave: me.leave };
}

test('every value on connecting, and again with ?', () => {
  const radio = new ZBitx(), heard = [];
  const me = radio.join((l) => heard.push(l));
  assert.ok(heard.includes('FREQ 7074000') && heard.includes('MODE USB'));
  const first = [...heard];
  heard.length = 0;
  me.take('?');
  assert.deepEqual(heard, first);
});

test('the schema, to its end', () => {
  const lines = program(new ZBitx()).say('schema');
  assert.ok(lines.includes('CONTROL RADIO FREQ number 500000 30000000 1'));
  assert.ok(lines.includes('CONTROL RADIO MODE choice USB/LSB/CW/CWR/AM/FT8/JTTY/2TONE/RADE1/RADE2/VOIP'));
  assert.ok(lines.includes('CONTROL CW CW_TEXT action '));
  assert.ok(lines.includes('CONTROL STATION MYCALLSIGN text'));
  assert.equal(lines.at(-1), 'CONTROL END');
});

test('the worked session of the manual', () => {
  const p = program(new ZBitx());
  assert.deepEqual(p.say('FREQ 14074000'), ['BAND 20M'], 'the dial is not echoed, the new band is told');
  assert.deepEqual(p.say('MODE USB'), []);
  assert.deepEqual(p.say('FREQ 1'), ['ERROR FREQ a number from 500000 to 30000000']);
  assert.deepEqual(p.say('MODE usb'), ['ERROR MODE one of USB/LSB/CW/CWR/AM/FT8/JTTY/2TONE/RADE1/RADE2/VOIP']);
  assert.deepEqual(p.say('hello'), ['ERROR hello a label and a value']);
  assert.match(p.say('time')[0], /^TIME \d{10}$/);
});

test('the others are told, a value moved onto its steps comes back', () => {
  const radio = new ZBitx(), a = program(radio), b = program(radio);
  assert.deepEqual(a.say('MODE LSB'), []);
  assert.deepEqual(b.heard, ['MODE LSB']);
  assert.deepEqual(a.say('BW_VOICE 2120'), ['BW_VOICE 2100']);
  a.heard.length = 0;
  radio.turn(3);
  assert.deepEqual(a.heard, ['FREQ 7074300']);
});

test('the spectrum: 534 points, the dial in the middle, only for who asked', () => {
  const radio = new ZBitx({ now: () => 1_800_000_000_000 }), a = program(radio), b = program(radio);
  radio.set('MODE', 'AM');
  radio.set('FREQ', 9_600_000);
  a.say('spectrum on');
  radio.tick();
  const line = a.heard.find((l) => l.startsWith('SPECTRUM'));
  const [, span, points] = line.split(' ');
  assert.equal(span, '25031');
  assert.equal(points.length, 1068);
  const db = Buffer.from(points, 'hex');
  assert.ok(Math.abs(db.indexOf(Math.max(...db)) - 266) <= 1);
  assert.ok(!b.heard.some((l) => l.startsWith('SPECTRUM')));
  assert.ok(radio.values.SMETER >= 900, 'a broadcaster is over S9');
  radio.set('FREQ', 9_750_000);
  radio.tick();
  assert.ok(radio.values.SMETER < 500, `nothing there but noise: ${radio.values.SMETER}`);
});

test('on the air it says so, and a new band brings it back', () => {
  const said = [], radio = new ZBitx({ log: (l) => said.push(l) }), p = program(radio);
  p.say('spectrum on');
  p.say('TX ON');
  radio.tick();
  assert.ok(p.heard.some((l) => l.startsWith('MODULATION') && l.length === 11 + 800));
  p.say('MODE CW');
  assert.equal(radio.values.TX, 'OFF');
  p.say('CW_TEXT CQ');
  assert.equal(radio.onAir, 2);
  assert.equal(said.length, 2);
});

test('eight programs and no more', () => {
  const radio = new ZBitx(), all = Array.from({ length: 8 }, () => radio.join(() => {}));
  assert.equal(radio.join(() => {}), null);
  all[0].leave();
  assert.ok(radio.join(() => {}));
});

test('on the network', async () => {
  const child = spawn(process.execPath, [new URL('zbitx.mjs', import.meta.url).pathname, '--port', '0', '--control']);
  const port = await new Promise((done) => child.stdout.on('data', (d) => { const m = /port=(\d+)/.exec(d); if (m) done(Number(m[1])); }));
  const socket = net.connect(port, '127.0.0.1');
  let heard = '';
  socket.setEncoding('utf8').on('data', (d) => { heard += d; });
  const until = async (what) => { for (let i = 0; i < 200 && !heard.includes(what); i++) await new Promise((r) => setTimeout(r, 10)); assert.ok(heard.includes(what), what); };
  await until('FREQ 7074000\n');
  socket.write('spectrum on\r\nMODE LSB\n');
  await until('SPECTRUM 25031 ');
  child.stdin.write('turn -1\n');
  await until('FREQ 7073900\n');
  socket.destroy();
  child.stdin.write('quit\n');
});

test('one with the radio of the bench', async () => {
  const rig = Object.assign(new EventEmitter(), { hz: 6_070_000, mode: 'SAM', ptt: false, sets: 0,
    set(to) { if (Object.entries(to).every(([k, v]) => this[k] === v)) return; this.sets++; Object.assign(this, to); this.emit('change'); } });
  const counts = [], it = await open({ rig, port: 0, change: (n) => counts.push(n) }), socket = net.connect(it.port, '127.0.0.1');
  let heard = '';
  socket.setEncoding('utf8').on('data', (d) => { heard += d; });
  const until = async (met) => { for (let i = 0; i < 200 && !met(); i++) await new Promise((r) => setTimeout(r, 10)); assert.ok(met(), String(met)); };
  await until(() => heard.includes('FREQ 6070000\n') && heard.includes('MODE AM\n'));
  rig.set({ hz: 6_075_000 });
  await until(() => heard.includes('FREQ 6075000\n'));
  assert.equal(rig.mode, 'SAM');
  socket.write('FREQ 14060000\nMODE CW\n');
  await until(() => rig.hz === 14_060_000 && rig.mode === 'CW');
  await new Promise((r) => setTimeout(r, 50));
  assert.equal(rig.sets, 2, 'once each way, no going round');
  rig.set({ mode: 'FM' });
  assert.equal(it.radio.values.MODE, 'CW', 'it has no FM');
  rig.set({ hz: 145_500_000 });
  heard = '';
  socket.write('?\n');
  await until(() => heard.includes('MODE CW'));
  assert.equal(rig.hz, 145_500_000, 'and does not pull the bench back from where it cannot go');
  await it.close();
  assert.deepEqual(counts, [1, 0]);
});

test('a bench that answers late does not pull the dial back', async () => {
  const rig = Object.assign(new EventEmitter(), { hz: 7_074_000, mode: 'USB', ptt: false,
    set(to) { setTimeout(() => { Object.assign(this, to); this.emit('change'); }, 150); } });
  const it = await open({ rig, port: 0 }), socket = net.connect(it.port, '127.0.0.1');
  await new Promise((r) => socket.once('data', r));
  socket.write('FREQ 14060000\n');
  await new Promise((r) => setTimeout(r, 60));
  rig.emit('change'); // still the old dial
  assert.equal(it.radio.values.FREQ, 14_060_000);
  await new Promise((r) => setTimeout(r, 200));
  assert.equal(rig.hz, 14_060_000);
  rig.set({ hz: 3_580_000 });
  await new Promise((r) => setTimeout(r, 1000));
  assert.equal(it.radio.values.FREQ, 3_580_000);
  await it.close();
});

test('the knob of the page turns it, a click at a time', async () => {
  const pen = new Proxy({}, { get: (o, k) => o[k] ?? (k === 'getImageData' ? (x, y, w, h) => ({ data: new Uint8ClampedArray(w * h * 4) }) : () => {}) });
  globalThis.OffscreenCanvas = class { getContext() { return pen; } };
  let spun = 0, heard = [];
  const chip = await start({ on: { serial: (line) => heard.push(line) } }), { zbitx } = JSON.parse(readFileSync(new URL('../simulator/builds.json', import.meta.url)));
  await turn(chip, zbitx, 5, (way) => { spun += way; });
  assert.equal(heard.findLast((l) => l.startsWith('FREQ')), 'FREQ 7074500');
  await turn(chip, zbitx, -2, (way) => { spun += way; });
  assert.equal(heard.findLast((l) => l.startsWith('FREQ')), 'FREQ 7074300');
  assert.equal(spun, 3);
  chip.stop();
});
