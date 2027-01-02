// The radios of server/ in the page: where the simulated transceiver is, who is connected to it, and what there is to hear.
import { Band } from './air.mjs';
import { t } from './hardware/tongue.mjs';
import english from './words.mjs';
import { transform } from './zbitx.mjs';

const make = (tag, props = {}, ...inside) => { const e = Object.assign(document.createElement(tag), props); e.append(...inside); return e; };
const fill = (text, values) => text.replace(/\{(\w+)\}/g, (_, k) => values[k]);
const MODES = ['USB', 'LSB', 'CW', 'AM', 'SAM', 'FM'];
const shown = (hz) => `${Math.floor(hz / 1e6)}.${String(Math.floor(hz / 1e3) % 1000).padStart(3, '0')}.${String(Math.floor(hz / 10) % 100).padStart(2, '0')}`;

/** The simulated transceiver seen from the page, with the words of server/rig.mjs: 'change' comes when the server says so. */
export class Rig {
  #heard = new Set();
  constructor() {
    new EventSource('state').onmessage = ({ data }) => {
      const was = JSON.stringify([this.hz, this.mode, this.ptt]);
      Object.assign(this, JSON.parse(data));
      for (const [f, always] of this.#heard) if (always || was !== JSON.stringify([this.hz, this.mode, this.ptt])) f();
    };
  }
  set(change) { fetch('state', { method: 'POST', headers: { 'X-Etere': '1' }, body: JSON.stringify(change) }); }
  /** 'change', or 'news' for the level and the doors too. */
  on(what, f) { this.#heard.add([f, what === 'news']); return this; }
  off(what, f) { for (const h of this.#heard) if (h[0] === f) this.#heard.delete(h); return this; }
}

/** 48 kHz of the simulated band around the dial: spectrum above, waterfall below. */
function spectrum(now, set, words) {
  const BINS = 1024, RATE = 48000, LINE = 150, FALL = 170, air = new Band(RATE);
  const canvas = make('canvas', { className: 'rig-band', width: BINS, height: LINE + FALL + 24, title: words.band }), g = canvas.getContext('2d');
  const old = make('canvas', { width: BINS, height: FALL }), fall = old.getContext('2d');
  canvas.onclick = (e) => set({ hz: Math.round((now.hz + (e.offsetX / canvas.clientWidth - 0.5) * RATE) / 100) * 100 });
  canvas.addEventListener('wheel', (e) => { e.preventDefault(); if (e.deltaY) set({ hz: now.hz + (e.deltaY < 0 ? 100 : -100) }); }, { passive: false });
  let smooth = null, at = 0;
  setInterval(() => {
    if (!canvas.offsetParent || !now.hz) return;
    if (at && at !== now.hz) { // what has gone by moves with the dial
      const by = Math.round((at - now.hz) / RATE * BINS);
      const was = make('canvas', { width: BINS, height: FALL });
      was.getContext('2d').drawImage(old, 0, 0);
      fall.fillStyle = '#0a0b10'; fall.fillRect(0, 0, BINS, FALL); fall.drawImage(was, by, 0);
      smooth = null;
    }
    air.tune(at = now.hz);
    air.voices.clear();
    const dbm = transform(air.next(BINS, Date.now() / 1000), BINS).map((p) => 10 * Math.log10(p + 1e-15) + air.full);
    smooth = smooth ? smooth.map((s, i) => s + (dbm[i] - s) * 0.4) : dbm;
    const high = (d) => Math.max(0, Math.min(1, (d + 130) / 85));
    fall.drawImage(old, 0, 2);
    for (let x = 0; x < BINS; x++) {
      const l = high(dbm[x]) ** 1.5;
      fall.fillStyle = `rgb(${255 * Math.min(1, l * 2.4)},${200 * l * l + 20 * l},${60 * l + 16})`;
      fall.fillRect(x, 0, 1, 2);
    }
    g.fillStyle = '#0a0b10'; g.fillRect(0, 0, BINS, canvas.height);
    g.font = '15px ui-monospace, Menlo, monospace';
    for (let d = -120; d <= -60; d += 20) {
      const y = LINE - high(d) * LINE;
      g.fillStyle = '#ffffff14'; g.fillRect(0, y, BINS, 1);
      g.fillStyle = '#8d8a82'; g.textAlign = 'left'; g.fillText(`${d}`, 4, y - 3);
    }
    for (let k = -20; k <= 20; k += 10) {
      const x = BINS / 2 + k * 1000 / RATE * BINS;
      g.fillStyle = '#ffffff14'; g.fillRect(x, 0, 1, LINE);
      g.fillStyle = '#a8a49a'; g.textAlign = 'center'; g.fillText(((now.hz + k * 1000) / 1e6).toFixed(3), x, LINE + 17);
    }
    g.beginPath();
    smooth.forEach((d, x) => g.lineTo(x, LINE - high(d) * LINE));
    g.strokeStyle = '#ffb547'; g.lineWidth = 1.5; g.stroke();
    g.lineTo(BINS, LINE); g.lineTo(0, LINE); g.fillStyle = '#ffb54728'; g.fill();
    g.drawImage(old, 0, LINE + 24);
    const [low, wide] = { LSB: [-2700, 2400], CW: [-250, 500], AM: [-3000, 6000], SAM: [-3000, 6000], FM: [-7500, 15000] }[now.mode] ?? [300, 2400];
    g.fillStyle = '#ffffff1f'; g.fillRect(BINS / 2 + low / RATE * BINS, 0, wide / RATE * BINS, LINE);
    g.fillStyle = '#ff5a4a'; g.fillRect(BINS / 2, 0, 1, canvas.height);
  }, 100);
  return canvas;
}

/** What programs ask the doors and what they get. A program that asks the same thing over and over keeps one line, with a count. */
function traffic(words) {
  const paper = make('pre', { className: 'bench-paper rig-traffic', tabIndex: 0 }, words.quiet), rows = [];
  new EventSource('traffic').onmessage = ({ data }) => {
    const { door, line, back = '' } = JSON.parse(data);
    let row = rows.find((r) => r.door === door && r.line === line);
    if (!row) {
      const low = paper.scrollHeight - paper.scrollTop - paper.clientHeight < 30;
      if (!rows.length) paper.textContent = '';
      row = { door, line, n: 0, answer: make('span'), count: make('i') };
      paper.append(make('div', {}, make('i', {}, door.padEnd(10)), make('b', {}, line.slice(0, 80)), row.answer, row.count));
      rows.push(row);
      if (rows.length > 200) { rows.shift(); paper.firstChild.remove(); }
      if (low) paper.scrollTop = paper.scrollHeight;
    }
    row.answer.textContent = back.trim().replace(/\s*\n\s*/g, ' | ').slice(0, 160);
    if (++row.n > 1) row.count.textContent = `x${row.n}`;
  };
  return paper;
}

/** `root`: the transceiver and what it hears. `connect`: its doors and their traffic. */
export async function radios(root, connect, now, words = english.radio) {
  let was = '';
  const set = (change) => now.set(change);
  const key = (name, act) => make('button', { type: 'button', onclick: act }, name);
  const dial = make('output', { className: 'rig-dial' }), meter = make('meter', { min: -127, max: -13 });
  const strength = make('span'), sends = make('span', { className: 'rig-ptt', hidden: true }, words.sends);
  const glass = make('div', { className: 'rig-glass' }, dial, make('div', { className: 'rig-meter' }, meter, strength, sends));
  glass.addEventListener('wheel', (e) => { e.preventDefault(); if (e.deltaY) set({ hz: now.hz + (e.deltaY < 0 ? 100 : -100) }); }, { passive: false });
  const modes = make('div', { className: 'rig-keys' }, ...MODES.map((mode) => key(mode, () => set({ mode }))));
  const steps = make('div', { className: 'rig-keys' }, ...[['-1 kHz', -1000], ['-100 Hz', -100], ['+100 Hz', 100], ['+1 kHz', 1000]].map(([name, by]) => key(name, () => set({ hz: now.hz + by }))));
  const doors = make('ul', { className: 'rig-doors' }), air = make('ul', { className: 'rig-air' });
  root.classList.add('rig');
  connect.classList.add('rig');
  root.replaceChildren(make('section', {}, make('h2', {}, words.title), glass, modes, steps, spectrum(now, set, words)), make('section', {}, make('h2', {}, words.air), air));
  connect.replaceChildren(make('section', {}, make('h2', {}, words.doors), doors), make('section', {}, make('h2', {}, words.traffic), traffic(words)));

  for (const s of await fetch('stations').then((r) => r.json())) {
    const go = key('', () => set({ hz: s.hz, mode: s.mode === 'WFM' ? 'FM' : s.mode }));
    go.append(make('b', {}, shown(s.hz)), make('span', {}, s.mode), t(s.name));
    air.append(make('li', {}, go));
  }
  now.on('news', () => {
    dial.textContent = now.power ? shown(now.hz) : words.off;
    meter.value = now.dbm;
    const over = now.dbm + 73;
    strength.textContent = `S${over >= 0 ? 9 : Math.max(0, Math.round(9 + over / 6))}${over >= 5 ? `+${over}` : ''}, ${now.dbm} dBm`;
    sends.hidden = !now.ptt;
    for (const b of modes.children) b.ariaPressed = String(b.textContent === now.mode);
    const text = JSON.stringify(now.doors);
    if (text === was) return;
    was = text;
    doors.replaceChildren(...Object.entries(now.doors).map(([name, d]) => make('li', {},
      make('h3', {}, words.names[name] ?? name, ...(d.clients ? [make('span', {}, fill(words.inside, { n: d.clients }))] : [])),
      d.open ? make('p', {}, `${words.here} `, make('code', {}, `127.0.0.1:${d.port}`)) : make('p', { className: 'shut' }, fill(words.taken, d)),
      make('p', {}, words.how[name] ?? ''))));
  });
}
