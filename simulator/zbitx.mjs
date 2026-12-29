// An HF Signals zBitx on the network, made up: the lines of its port 8081 and a band to listen to, for programs that talk to one.
// Written from PROTOCOL.md of github.com/afarhan/zbitxre, not from its code. The picture and the screen are ours, not the maker's.

import { Band } from './air.mjs';

const BINS = 2048, POINTS = 534, PER_POINT = 46.875, SPAN = 25031;
const FLOOR = -130; // dBm, where the points start from
const MODES = ['USB', 'LSB', 'CW', 'CWR', 'AM', 'FT8', 'JTTY', '2TONE', 'RADE1', 'RADE2', 'VOIP'];
const BANDS = { '80M': [3500, 4000], '60M': [5250, 5450], '40M': [7000, 7300], '30M': [10100, 10150], '20M': [14000, 14350],
  '17M': [18068, 18168], '15M': [21000, 21450], '12M': [24890, 24990], '10M': [28000, 29700] };
const STEPS = { '10H': 10, '100H': 100, '500H': 500, '1K': 1000, '10K': 10_000 };

// group, name, kind, what it takes, value at power on. The radio has more: a client must read the schema and not count on a list.
const CONTROLS = [
  ['CW', 'WPM', 'number', [5, 50, 1], 20],
  ['CW', 'PITCH', 'number', [100, 3000, 10], 600],
  ['CW', 'BW_CW', 'number', [50, 3000, 50], 400],
  ['CW', 'CW_TEXT', 'action', []],
  ['CW', 'CW_KEY', 'action', []],
  ['FT8', 'FT8_DO', 'action', ['CQ', 'HALT']],
  ['VOICE', 'MIC', 'number', [0, 100, 1], 50],
  ['VOICE', 'BW_VOICE', 'number', [300, 3000, 50], 2400],
  ['RADIO', 'FREQ', 'number', [500_000, 30_000_000, 1], 7_074_000],
  ['RADIO', 'BAND', 'choice', Object.keys(BANDS), '40M'],
  ['RADIO', 'MODE', 'choice', MODES, 'USB'],
  ['RADIO', 'AUDIO', 'number', [0, 100, 1], 60],
  ['RADIO', 'IF', 'number', [0, 100, 1], 60],
  ['RADIO', 'DRIVE', 'number', [0, 100, 1], 50],
  ['RADIO', 'AGC', 'choice', ['OFF', 'SLOW', 'MED', 'FAST'], 'MED'],
  ['RADIO', 'TX', 'choice', ['OFF', 'ON'], 'OFF'],
  ['STATION', 'MYCALLSIGN', 'text', null, 'N0CALL'],
  ['METER', 'SMETER', 'number', [0, 9999, 1], 0],
  ['METER', 'BATTERY', 'number', [0, 9999, 1], 780],
  ['PANEL', 'SPAN', 'choice', ['25K', '10K', '6K', '2.5K'], '25K'],
  ['PANEL', 'STEP', 'choice', Object.keys(STEPS), '100H'],
  ['SYSTEM', 'CLOCK', 'text', null, 'NOT SET'],
];
const TOLD = ['SMETER', 'BATTERY', 'CLOCK']; // the radio's own to say

/** The power of each of `n` frequencies in as many pairs of I and Q, from the lowest up. */
export function transform(iq, n) {
  const re = new Float64Array(n), im = new Float64Array(n), bits = Math.log2(n);
  for (let i = 0; i < n; i++) {
    let j = 0;
    for (let b = 0; b < bits; b++) j |= (i >> b & 1) << (bits - 1 - b);
    const hann = 1 - Math.cos(2 * Math.PI * i / n);
    re[j] = iq[2 * i] * hann / n; im[j] = iq[2 * i + 1] * hann / n;
  }
  for (let half = 1; half < n; half *= 2) {
    for (let k = 0; k < half; k++) {
      const c = Math.cos(Math.PI * k / half), d = -Math.sin(Math.PI * k / half);
      for (let i = k; i < n; i += 2 * half) {
        const j = i + half, x = re[j] * c - im[j] * d, y = re[j] * d + im[j] * c;
        re[j] = re[i] - x; im[j] = im[i] - y; re[i] += x; im[i] += y;
      }
    }
  }
  return Float64Array.from({ length: n }, (_, i) => { const k = i + n / 2 & n - 1; return re[k] ** 2 + im[k] ** 2; });
}

export class ZBitx {
  /** `log` hears what is worth writing down; `now` is the clock, in milliseconds. */
  constructor({ log = () => {}, now = Date.now } = {}) {
    Object.assign(this, { log, now, clients: new Set(), values: {}, onAir: 0, line: null, air: new Band(BINS * PER_POINT) });
    for (const [, name, kind, , value] of CONTROLS) if (kind !== 'action') this.values[name] = value;
    this.places = {};
  }

  /** A program connects: `send` takes a line. Null when the eight places are taken. */
  join(send) {
    if (this.clients.size >= 8) return null;
    const client = { send, spectrum: false };
    this.clients.add(client);
    this.tellAll(client);
    return { take: (line) => this.take(client, line), leave: () => this.clients.delete(client) };
  }

  tellAll(client) { for (const [name, value] of Object.entries(this.values)) client.send(`${name} ${value}`); }

  take(client, line) {
    const at = line.indexOf(' '), name = at < 0 ? line : line.slice(0, at), value = at < 0 ? null : line.slice(at + 1);
    if (line === '') return;
    if (line === '?') return this.tellAll(client);
    if (line === 'schema') {
      for (const [group, n, kind, range] of CONTROLS) {
        client.send(`CONTROL ${group} ${n} ${kind}${kind === 'text' ? '' : ` ${range.join(kind === 'number' ? ' ' : '/')}`}`);
      }
      return client.send('CONTROL END');
    }
    if (line === 'time') return client.send(`TIME ${Math.floor(this.now() / 1000)}`);
    if (name === 'spectrum' && ['on', 'off'].includes(value)) { client.spectrum = value === 'on'; return; }
    if (name === 'messages' && ['on', 'off'].includes(value)) return;
    const control = CONTROLS.find(([, n]) => n === name);
    if (!control || value === null) return client.send(`ERROR ${line} a label and a value`);
    const refused = this.set(name, value, client);
    if (refused) client.send(`ERROR ${name} ${refused}`);
  }

  /** Changes a control and tells whoever did not ask for it. Returns why not. */
  set(name, value, by = null) {
    const [, , kind, range] = CONTROLS.find(([, n]) => n === name);
    if (by && TOLD.includes(name)) return 'cannot be set';
    if (kind === 'action') {
      if (range.length && !range.includes(value)) return `one of ${range.join('/')}`;
      if (value !== 'HALT') this.key(`${name} ${value}`);
      return null;
    }
    let taken = value;
    if (kind === 'number') {
      const [low, high, step] = range, n = Number(value);
      if (!/^-?\d+$/.test(String(value)) || n < low || n > high) return `a number from ${low} to ${high}`;
      taken = low + Math.round((n - low) / step) * step;
    } else if (kind === 'choice' && !range.includes(value)) return `one of ${range.join('/')}`;
    if (name === 'TX') {
      if (taken === 'ON') this.key('TX ON'); else this.unkey(by);
      return null;
    }
    // Back to receive before the band or the mode changes.
    if (name === 'MODE' || name === 'BAND') this.unkey();
    if (name === 'BAND') this.goTo(taken);
    this.put(name, taken, String(taken) === String(value) ? by : null);
    if (name === 'FREQ') {
      const khz = taken / 1000, band = Object.keys(BANDS).find((b) => khz >= BANDS[b][0] && khz <= BANDS[b][1]) ?? 'OUT';
      this.places[band] = taken;
      if (band !== this.values.BAND) { this.unkey(); this.put('BAND', band); }
    }
    return null;
  }

  goTo(band) { this.put('FREQ', this.places[band] ?? BANDS[band][0] * 1000 + (band === '40M' || band === '20M' ? 74_000 : 0)); }

  put(name, value, but = null) {
    if (this.values[name] === value) return;
    this.values[name] = value;
    for (const c of this.clients) if (c !== but) c.send(`${name} ${value}`);
  }

  /** Something put the transmitter on. A program made for listening must never get here. */
  key(why) {
    this.onAir++;
    this.log(`ON THE AIR: ${why}`);
    this.put('TX', 'ON');
    this.keyedAt = this.now();
  }

  unkey(but) { this.put('TX', 'OFF', but); }

  /** The tuning knob, in clicks. */
  turn(clicks) {
    const step = STEPS[this.values.STEP], hz = Math.max(500_000, Math.min(30_000_000, (Math.round(this.values.FREQ / step) + clicks) * step));
    this.set('FREQ', hz);
  }

  /** The knob pressed: the next step. */
  push() {
    const all = Object.keys(STEPS);
    this.set('STEP', all[(all.indexOf(this.values.STEP) + 1) % all.length]);
  }

  /** The dBm in each of the 2048 bins round the dial, from the same air as the other radios of the bench. */
  hear(t) {
    this.air.tune(this.values.FREQ);
    this.air.voices.clear(); // a glance ten times a second, each at its own time
    return transform(this.air.next(BINS, t), BINS).map((p) => 10 * Math.log10(p + 1e-15) + this.air.full);
  }

  /** S units times a hundred plus the dB over the last whole one: S9 is -73 dBm, all that is in the filter. */
  meter(dbm) {
    const { MODE, BW_VOICE, BW_CW } = this.values, middle = BINS / 2;
    const [from, to] = { LSB: [-BW_VOICE, 0], CW: [-BW_CW / 2, BW_CW / 2], CWR: [-BW_CW / 2, BW_CW / 2], AM: [-BW_VOICE, BW_VOICE] }[MODE] ?? [0, BW_VOICE];
    const heard = dbm.subarray(middle + Math.floor(from / PER_POINT), middle + 1 + Math.ceil(to / PER_POINT));
    const over = Math.max(0, Math.round(127 + 10 * Math.log10(heard.reduce((sum, d) => sum + 10 ** (d / 10), 0)))), units = Math.min(9, Math.floor(over / 6));
    return units * 100 + Math.min(99, over - units * 6);
  }

  /** Every tenth of a second. */
  tick() {
    const t = this.now() / 1000;
    if (this.values.TX === 'ON' && this.now() - this.keyedAt > 120_000) this.unkey();
    this.put('CLOCK', `${new Date(this.now()).toISOString().slice(0, 16).replace('T', ' ')} NTP`);
    if (this.values.TX === 'ON') {
      this.put('SMETER', 0);
      this.line = null;
      const points = Array.from({ length: 400 }, (_, i) => Math.round(53 + 53 * Math.sin(i / 9 + t * 7)).toString(16).padStart(2, '0')).join('');
      return this.spread(`MODULATION ${points}`);
    }
    const heard = this.hear(t), low = BINS / 2 - 266;
    this.line = heard.subarray(low, low + POINTS).map((dbm) => dbm - FLOOR);
    this.put('SMETER', this.meter(heard));
    this.spread(`SPECTRUM ${SPAN} ${Array.from(this.line, (d) => Math.max(0, Math.min(255, Math.round(d + 30))).toString(16).padStart(2, '0')).join('')}`);
  }

  spread(line) { for (const c of this.clients) if (c.spectrum) c.send(line); }
}

export const WIDE = 480, HIGH = 320;

/** The front of the radio on a 2D canvas of 480 x 320. `trail` is a canvas kept from one picture to the next. */
export function paint(g, radio, trail) {
  const v = radio.values, amber = '#ffb545', dim = '#8b6a35';
  const text = (words, x, y, size, colour, align = 'left', bold = '600') => {
    g.font = `${bold} ${size}px "Barlow Condensed", "Arial Narrow", system-ui, sans-serif`;
    g.fillStyle = colour; g.textAlign = align; g.textBaseline = 'alphabetic';
    g.fillText(words, x, y);
  };
  g.fillStyle = '#07090c';
  g.fillRect(0, 0, WIDE, HIGH);
  const hz = String(v.FREQ).padStart(7, '0');
  text(`${Number(hz.slice(0, -6))}.${hz.slice(-6, -3)}.${hz.slice(-3)}`, 14, 56, 56, v.TX === 'ON' ? '#ff5a4a' : amber, 'left', '700');
  text(v.MODE, 466, 32, 28, amber, 'right', '700');
  text(`${v.BAND}   ${v.STEP}`, 466, 56, 18, dim, 'right');

  const units = Math.floor(v.SMETER / 100), over = v.SMETER % 100;
  const lit = Math.round(units * 2 + (units === 9 ? over / 5 : over / 3));
  for (let i = 0; i < 30; i++) {
    g.fillStyle = i < lit ? (i < 18 ? amber : '#ff5a4a') : '#1d1a14';
    g.fillRect(14 + i * 11, 72, 8, 12);
  }
  text(v.TX === 'ON' ? 'TX' : `S${units}${over && units === 9 ? `+${over}` : ''}`, 466, 85, 20, amber, 'right', '700');

  const top = 96, floor = 176, low = 180, high = 100, k = { '25K': 1, '10K': 0.4, '6K': 0.24, '2.5K': 0.1 }[v.SPAN];
  const at = (x) => 266 + (x - WIDE / 2) / WIDE * POINTS * k;
  if (radio.line) {
    const level = (x) => Math.max(0, Math.min(1, (radio.line[Math.max(0, Math.min(POINTS - 1, Math.round(at(x))))] + 4) / 66));
    g.beginPath();
    for (let x = 0; x <= WIDE; x += 1) g.lineTo(x, floor - level(x) * (floor - top));
    g.strokeStyle = amber; g.lineWidth = 1.2; g.stroke();
    g.lineTo(WIDE, floor); g.lineTo(0, floor); g.fillStyle = 'rgba(255,181,69,.16)'; g.fill();
    const t = trail.getContext('2d');
    t.drawImage(trail, 0, 2);
    for (let x = 0; x < WIDE; x++) {
      const l = level(x) ** 1.6;
      t.fillStyle = `rgb(${Math.round(255 * Math.min(1, l * 2.4))},${Math.round(200 * l * l + 20 * l)},${Math.round(60 * l + 14)})`;
      t.fillRect(x, 0, 1, 2);
    }
    g.drawImage(trail, 0, 0, WIDE, high, 0, low, WIDE, high);
  }
  const cw = v.MODE.startsWith('CW'), wide = cw ? v.BW_CW : v.BW_VOICE, px = WIDE / (SPAN * k);
  const [a, b] = v.MODE === 'LSB' ? [-wide, 0] : cw ? [-wide / 2, wide / 2] : v.MODE === 'AM' ? [-wide, wide] : [0, wide];
  g.fillStyle = 'rgba(255,255,255,.09)';
  g.fillRect(WIDE / 2 + a * px, top, (b - a) * px, low + high - top);
  g.fillStyle = '#ff5a4a';
  g.fillRect(WIDE / 2 - 0.5, top, 1, low + high - top);
  text(`AF ${v.AUDIO}`, 14, 308, 18, dim);
  text(`BW ${wide}`, 110, 308, 18, dim);
  text(`AGC ${v.AGC}`, 210, 308, 18, dim);
  text(`${(v.BATTERY / 100).toFixed(1)} V`, 330, 308, 18, dim);
  text(v.CLOCK === 'NOT SET' ? '--:--' : v.CLOCK.slice(11, 16), 466, 308, 18, dim, 'right');
}

/** The radio in a page, with the shape of chip.mjs: `on` hears frame(width, height, rgb565), serial(line, port) and stopped(). `rig` as in open(). */
export async function start({ on, rig }) {
  const radio = new ZBitx({ log: (line) => on.serial?.(line, 'net') });
  const face = new OffscreenCanvas(WIDE, HIGH), trail = new OffscreenCanvas(WIDE, 100), g = face.getContext('2d', { willReadFrequently: true });
  trail.getContext('2d').fillRect(0, 0, WIDE, 100);
  const me = radio.join((line) => on.serial?.(line, 'net'));
  const bench = together(radio, rig);
  const every = setInterval(() => {
    radio.tick();
    paint(g, radio, trail);
    const { data } = g.getImageData(0, 0, WIDE, HIGH), out = new Uint16Array(WIDE * HIGH);
    for (let i = 0; i < out.length; i++) out[i] = data[i * 4] >> 3 << 11 | data[i * 4 + 1] >> 2 << 5 | data[i * 4 + 2] >> 3;
    on.frame?.(WIDE, HIGH, out);
  }, 100);
  const pins = { 0: 1, 1: 1, 2: 1 };
  return {
    chip: 'zBitx',
    /** 0 and 1 are the knob, 2 its push. A click ends with both contacts open, and the last to open says which way it went. */
    pin(n, high) {
      const was = pins[n];
      pins[n] = high ? 1 : 0;
      if (n === 2 && was && !high) radio.push();
      if (n < 2 && !was && high && pins[1 - n]) radio.turn(n === 1 ? 1 : -1);
      bench.tell();
    },
    /** No firmware reads these contacts: no need to give one the time to see them. */
    rest: async () => {},
    say: (line) => { me.take(line); bench.tell(); },
    stop: () => { clearInterval(every); bench.stop(); on.stopped?.(); },
  };
}

const OF_RIG = { SAM: 'AM', FM: null };
const SETTLE = 700; // ms a rig may take to do what it was asked, before it is believed again

/** Keeps the radio and the bench's `rig` on the same dial. Each is told only what it has not got, or they would answer for ever. */
function together(radio, rig) {
  if (!rig) return { tell() {}, stop() {} };
  // What the radio had when last looked at: only what moved since is its own doing, the rig may be where it cannot go.
  let asked = 0, again, last = { ...radio.values };
  const theirs = () => (rig.mode in OF_RIG ? OF_RIG[rig.mode] : rig.mode);
  function tell() {
    const { FREQ: hz, MODE, TX } = radio.values, ptt = TX === 'ON', change = {};
    const mode = { USB: 'USB', LSB: 'LSB', CW: 'CW', CWR: 'CW', AM: 'AM', FT8: 'USB', JTTY: 'USB' }[MODE];
    if (hz !== last.FREQ && hz !== rig.hz) change.hz = hz;
    if (MODE !== last.MODE && mode && mode !== theirs()) change.mode = mode;
    if (TX !== last.TX && ptt !== !!rig.ptt) change.ptt = ptt;
    last = { ...radio.values };
    if (!Object.keys(change).length) return;
    asked = Date.now();
    rig.set(change);
  }
  function follow() {
    const mode = theirs(), mine = radio.values.MODE;
    const other = mode && mode !== mine && !(mode === 'CW' && mine === 'CWR') && !(mode === 'USB' && mine === 'FT8');
    if (!other && rig.hz === radio.values.FREQ) return;
    // What it says may be from before it was asked.
    const wait = asked + SETTLE - Date.now();
    clearTimeout(again);
    if (wait > 0) { again = setTimeout(follow, wait); return; }
    if (other) radio.set('MODE', mode);
    if (rig.hz !== radio.values.FREQ) radio.set('FREQ', rig.hz);
    last = { ...radio.values };
  }
  follow();
  rig.on('change', follow);
  return { tell, stop() { clearTimeout(again); rig.off('change', follow); } };
}

/**
 * The radio on a TCP port of this computer, or of the whole home network with `host` empty. `rig` is the bench's own radio:
 * what turns one turns the other. `heard` gets each line a program sends, `change` how many are
 * connected. For Node.
 */
export async function open({ rig, port = 8081, host = '127.0.0.1', log, heard = () => {}, change = () => {} } = {}) {
  const { createServer } = await import('node:net');
  const radio = new ZBitx({ log }), bench = together(radio, rig), sockets = new Map();
  const server = createServer((socket) => {
    const me = radio.join((line) => {
      // A program that does not read loses the spectrum, not the radio.
      if (!line.startsWith('SPECTRUM') || !socket.writableLength) socket.write(`${line}\n`);
    });
    if (!me) return void socket.destroy();
    let rest = '';
    socket.setNoDelay(true).setEncoding('utf8');
    socket.on('data', (text) => {
      const lines = (rest + text).split('\n');
      rest = lines.pop();
      if (rest.length > 4096) return void socket.destroy();
      for (const line of lines.map((l) => l.replace(/\r$/, ''))) {
        heard(line);
        me.take(line);
      }
      bench.tell();
    });
    const gone = () => { if (sockets.delete(socket)) { me.leave(); change(sockets.size); } };
    sockets.set(socket, gone);
    change(sockets.size);
    socket.on('close', gone).on('error', gone);
  });

  await new Promise((yes, no) => server.once('error', no).listen(port, host || undefined, yes));
  const drop = () => { for (const [socket, gone] of sockets) { socket.destroy(); gone(); } };
  const every = setInterval(() => radio.tick(), 100);
  return {
    port: server.address().port,
    radio,
    /** Cuts every program off; they may come back. */
    drop,
    /** Stops talking without hanging up, as when the radio goes out of the Wi-Fi. */
    freeze: () => { clearInterval(every); radio.join = () => ({ take() {}, leave() {} }); },
    close: () => { clearInterval(every); bench.stop(); drop(); return new Promise((done) => server.close(done)); },
  };
}
