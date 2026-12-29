#!/usr/bin/env node
// Between a Knob, a Dial or an SDR on the USB cable and Etere.AI on this Mac, or any radio behind Hamlib's rigctld.
//
//   etere-diy [--port /dev/cu.usbmodem1101 | tcp:localhost:4000] [--radio localhost:4532] [--listen 5555] [--swap] [--verbose]
//
// Knob and Dial: it talks to the socket Etere.AI opens with Settings > Terminal. SDR: it is a SpyServer, for this Mac only.
// No dependencies.
import { execFile } from 'node:child_process';
import { constants, open, close, readdirSync } from 'node:fs';
import http from 'node:http';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { setTimeout as sleep } from 'node:timers/promises';
import { ReadStream } from 'node:tty';
import { promisify, parseArgs } from 'node:util';
import { rigctld } from './rigctl.mjs';
import { SpyServer, Splitter } from './sdr.mjs';

const socketPath = process.env.ETERE_SOCKET ?? path.join(os.homedir(), 'Library/Containers/com.andreapiani.etere/Data/etere.sock');
const POLL = 330;
const TUNE_EVERY = 120;
const MODES = ['USB', 'LSB', 'CW', 'AM', 'SAM', 'FM'];

const { values: options } = parseArgs({ options: { port: { type: 'string' }, radio: { type: 'string' }, listen: { type: 'string', default: '5555' }, swap: { type: 'boolean' }, verbose: { type: 'boolean' }, help: { type: 'boolean' } } });
if (options.help) {
  console.log(`etere-diy [--port /dev/cu.usbmodem...] [--radio localhost:4532] [--listen 5555] [--swap] [--verbose]
Connects an Etere Knob, Dial or SDR to Etere.AI on this Mac.
  --port    only this port. Needed for a board behind a USB to serial adapter (cu.usbserial..., cu.wchusbserial...)
  --radio   turn the radio behind this rigctld (Hamlib), instead of Etere.AI
  --listen  the SDR's port, for Etere.AI's "my receivers"
  --swap    the SDR has I and Q the other way round: stations are mirrored`);
  process.exit(0);
}
const say = (...words) => console.log(new Date().toLocaleTimeString('en-GB'), ...words);
const chat = (...words) => options.verbose && say(...words);

function etere(route, params = {}) {
  const query = new URLSearchParams(params).toString();
  return new Promise((resolve, reject) => {
    const request = http.request({ socketPath, path: query ? `${route}?${query}` : route, headers: { 'X-Etere': '1' }, timeout: 4000 }, (answer) => {
      const parts = [];
      answer.on('data', (p) => parts.push(p));
      answer.on('error', reject);
      answer.on('end', () => {
        try { resolve(JSON.parse(Buffer.concat(parts).toString('utf8'))); } catch (e) { reject(e); }
      });
    });
    request.on('timeout', () => request.destroy(new Error('timeout')));
    request.on('error', reject);
    request.end();
  });
}

const ask = options.radio ? rigctld(options.radio) : etere;

const ascii = (text) => text.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/\u00b7/g, '-').replace(/[^\x20-\x7e]/g, '').replace(/ +/g, ' ').trim();

/** Etere.AI's state as the two lines the build shows. */
export function lines(state) {
  const level = Number.isFinite(state.signalDBm) ? Math.round(state.signalDBm) : '-';
  const network = state.mode !== 'hf';
  const bit = (on) => (on ? 1 : 0);
  return [
    `S ${state.dialHz ?? 0} ${network ? 'NET' : String(state.emission).toUpperCase()} ${level} ${bit(state.power === 'on')} ${bit(state.link === 'online')} ${bit(state.scan?.running)}`,
    `N ${ascii(state.receiverName ?? '').slice(0, 60)}`,
  ];
}

/** One build on one line, until the line falls. */
class Desk {
  constructor(line, name) {
    this.line = line;
    this.name = name;
    this.shown = ['', ''];
    this.sentAt = 0;
    this.model = null;
    this.target = null;
    this.asked = { hz: 0, at: 0 };
    this.turning = false;
    this.state = null;
    this.up = true;
  }

  send(text) {
    if (this.up) this.line.write(`${text}\n`);
  }

  show(state) {
    this.state = state;
    const now = lines(state);
    // The dial is still being turned: this is where it was.
    if (this.target !== null) return;
    const due = Date.now() - this.sentAt > 2000;
    if (now[1] !== this.shown[1] || due) this.send(now[1]);
    if (now[0] !== this.shown[0] || due) this.send(now[0]);
    if (due || now.some((l, i) => l !== this.shown[i])) this.sentAt = Date.now();
    this.shown = now;
  }

  gone() {
    if (this.state !== null || Date.now() - this.sentAt > 2000) {
      if (this.state) say(options.radio ? `${options.radio} does not answer: is rigctld there?` : 'Etere.AI does not answer: open it and switch on Settings > Terminal');
      this.state = null;
      this.shown = ['', ''];
      this.send('X');
      this.sentAt = Date.now();
    }
  }

  hear(text) {
    chat('<', text);
    const [kind, ...rest] = text.split(' ');
    if (kind === 'H') {
      if (rest[0] !== '1') say(`This build speaks protocol ${rest[0]}, newer than this program: update etere-diy`);
      if (!this.model) say(`Etere ${rest[1]} ${rest[2]} on ${this.name}`);
      this.model = rest[1];
      if (this.model === 'sdr' && !this.server) this.serve();
      this.shown = ['', ''];
    } else if (kind === 'T') {
      const hz = Number(rest[0]);
      if (!Number.isInteger(hz) || !this.state || this.state.mode !== 'hf') return;
      // Etere.AI glides to a frequency: for a moment its state still says where it was.
      const from = Date.now() - this.asked.at < 1500 ? this.asked.hz : this.state.dialHz;
      this.target = (this.target ?? from) + hz;
      this.turn();
    } else if (kind === 'R') {
      this.server?.setRate(Number(rest[0]));
    } else if (kind === 'E') {
      say(`The build says: ${rest.join(' ')}`);
    } else if (kind === 'A') {
      this.press(rest[0]).catch((e) => chat('refused:', e.message));
    }
  }

  serve() {
    this.server = new SpyServer({ order: (text) => this.send(text), say, port: Number(options.listen), swap: options.swap });
    this.server.open().then(
      (port) => say(`In Etere.AI add the receiver sdr://localhost:${port}`),
      (e) => { say(`Port ${options.listen} is taken (${e.code}): choose another with --listen`); process.exit(1); },
    );
  }

  /** Only the last place the knob got to, a few times a second. */
  async turn() {
    if (this.turning) return;
    this.turning = true;
    try {
      while (this.target !== null && this.up) {
        const hz = this.target;
        await ask('/tune', { khz: hz / 1000 });
        this.asked = { hz, at: Date.now() };
        await sleep(TUNE_EVERY);
        if (this.target === hz) this.target = null;
      }
    } catch (e) {
      chat('not tuned:', e.message);
      this.target = null;
    } finally {
      this.turning = false;
    }
  }

  async press(action) {
    const state = this.state;
    if (!state) return;
    const scanning = state.scan?.running;
    switch (action) {
      case 'power': await ask('/power', { on: state.power === 'on' ? 0 : 1 }); break;
      case 'mode': {
        if (state.mode !== 'hf') return;
        const next = MODES[(MODES.indexOf(String(state.emission).toUpperCase()) + 1) % MODES.length];
        const done = await ask('/call', { tool: 'set_mode', mode: next.toLowerCase() });
        if (done.ok === false) say(`Refused, ${next}: ${done.message ?? done.error}`);
        break;
      }
      case 'scan': await ask('/scan', { do: scanning ? 'stop' : 'start' }); break;
      case 'next': await ask('/scan', { do: 'next' }); break;
      case 'prev': await ask('/call', { tool: 'next', direction: 'down' }); break;
      case 'save': {
        const done = await ask('/call', { tool: 'save_memory' });
        say(done.ok === false ? `Not saved: ${done.message ?? done.error}` : 'Saved in the memories');
        break;
      }
      default: chat('unknown key', action);
    }
  }

  async run() {
    const bytes = new Splitter((text) => this.hear(text), (n, body) => this.server?.frame(n, body));
    const over = new Promise((resolve) => {
      this.line.on('data', (b) => bytes.feed(b));
      for (const end of ['error', 'close', 'end']) this.line.on(end, resolve);
    });
    over.then(() => { this.up = false; this.server?.close(); });
    const start = Date.now();
    while (this.up) {
      if (!this.model) {
        if (Date.now() - start > 4000) return false;
        this.send('?');
        await Promise.race([sleep(500), over]);
        continue;
      }
      if (this.server) {
        const { holes } = this.server;
        await Promise.race([sleep(5000), over]);
        if (this.server.holes > holes) say(`${this.server.holes - holes} holes in the samples: try another USB port`);
        continue;
      }
      try { this.show(await ask('/state')); } catch { this.gone(); }
      await Promise.race([sleep(POLL), over]);
    }
    say('Unplugged');
    return true;
  }
}

/** The port as a stream. macOS forgets the settings when nobody holds it, so it is opened before they are made. */
async function connect(port) {
  if (port.startsWith('tcp:')) {
    const [, host, number] = port.split(':');
    const line = net.connect({ host, port: Number(number) });
    await new Promise((resolve, reject) => { line.once('connect', resolve); line.once('error', reject); });
    return line;
  }
  const fd = await promisify(open)(port, constants.O_RDWR | constants.O_NOCTTY | constants.O_NONBLOCK);
  try {
    await promisify(execFile)('/bin/stty', ['-f', port, 'raw', '-echo', 'clocal', '115200']);
    return new ReadStream(fd);
  } catch (e) {
    close(fd, () => {});
    throw e;
  }
}

// An adapter may have a transceiver behind it, and opening its port can key the transmitter: those are named, never tried.
const adapters = () => readdirSync('/dev').filter((n) => /^cu\.(usbserial|wchusbserial|SLAB)/.test(n));
const ports = () => (options.port ? [options.port] : readdirSync('/dev').filter((n) => n.startsWith('cu.usbmodem')).map((n) => `/dev/${n}`));

const resting = new Map();
let waiting = false;
while (true) {
  let used = false;
  for (const port of ports()) {
    // Something else on that port: it is left alone for a while.
    if ((resting.get(port) ?? 0) > Date.now()) continue;
    let line;
    try {
      line = await connect(port);
      const desk = new Desk(line, port);
      used = await desk.run();
    } catch (e) {
      chat(port, e.message);
    }
    line?.destroy();
    if (!used && !options.port) resting.set(port, Date.now() + 30_000);
    if (used) waiting = false;
  }
  if (!used && !waiting) {
    say('Waiting for a Knob, a Dial or an SDR on USB');
    if (!options.port) for (const n of adapters()) say(`If your build is behind this adapter: --port /dev/${n}`);
    waiting = true;
  }
  await sleep(1000);
}
