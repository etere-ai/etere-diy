// A transceiver that is not there. Programs reach it as they reach a real one: through Hamlib's rigctld, or as a Kenwood TS-2000 on a line.
// Whatever turns it, a program or the knob of a board, everybody sees it move. Its transmitter is a flag: nothing goes anywhere.
import { EventEmitter } from 'node:events';
import net from 'node:net';
import { level } from '../air.mjs';

const HAMLIB = { USB: 'USB', LSB: 'LSB', CW: 'CW', CWR: 'CW', AM: 'AM', AMS: 'SAM', SAM: 'SAM', FM: 'FM', WFM: 'FM', PKTUSB: 'USB', PKTLSB: 'LSB', PKTFM: 'FM', RTTY: 'LSB', RTTYR: 'USB' };
const WIDTH = { USB: 2400, LSB: 2400, CW: 500, AM: 6000, SAM: 6000, FM: 15000 };
const KENWOOD = { 1: 'LSB', 2: 'USB', 3: 'CW', 4: 'FM', 5: 'AM', 6: 'LSB', 7: 'CW', 9: 'USB' };
const LOW = 10000, HIGH = 1300000000;

export class Rig extends EventEmitter {
  constructor() {
    super();
    Object.assign(this, { hz: 14074000, mode: 'USB', data: true, power: true, ptt: false, other: 14074000, split: false });
  }

  get dbm() { return this.power ? Math.round(level(this.hz)) : -140; }

  set(change) {
    if ('hz' in change && !(change.hz >= LOW && change.hz <= HIGH)) return false;
    const moved = Object.entries(change).filter(([k, v]) => this[k] !== v);
    if (moved.length) { Object.assign(this, Object.fromEntries(moved)); this.emit('change', this); }
    return true;
  }
}

/** Lines in, lines out, for as many programs as come. */
function door(answer, { port, host = '127.0.0.1', end, change = () => {}, log }) {
  const inside = new Set();
  const server = net.createServer((line) => {
    inside.add(line); change(inside.size);
    line.setNoDelay(true);
    const own = {};
    let rest = '';
    line.on('data', (bytes) => {
      rest += bytes.toString('latin1');
      for (let at; (at = rest.search(end)) >= 0;) {
        const text = rest.slice(0, at);
        rest = rest.slice(at + 1);
        const back = answer(text.trim(), own);
        if (text.trim()) log?.(text.trim(), back ?? '');
        if (back === null) { line.end(); return; }
        if (back) line.write(back, 'latin1');
      }
      if (rest.length > 1000) line.destroy();
    });
    line.on('error', () => {}).on('close', () => { inside.delete(line); change(inside.size); });
  });
  return new Promise((done, failed) => {
    server.once('error', failed).listen(port, host, () => done({ port: server.address().port, close: () => { server.close(); for (const l of inside) l.destroy(); } }));
  });
}

// What Hamlib's "NET rigctl" asks first: protocol, model, region, where it receives and transmits, steps, filters, functions, levels.
const MODES = 0x1 | 0x2 | 0x4 | 0x8 | 0x10 | 0x20 | 0x400 | 0x800; // AM CW USB LSB RTTY FM PKTLSB PKTUSB
const STATE = [
  '1', '2', '0',
  `${LOW}.000000 ${HIGH}.000000 0x${MODES.toString(16)} -1 -1 0x3 0x1`, '0 0 0 0 0 0 0',
  `1800000.000000 450000000.000000 0x${MODES.toString(16)} 5000 100000 0x3 0x1`, '0 0 0 0 0 0 0',
  `0x${MODES.toString(16)} 1`, '0 0',
  '0xc0c 2400', '0x2 500', '0x11 6000', '0x20 15000', '0 0',
  '0', '0', '0', '0', '0', '0',
  '0x0', '0x0', '0x40000000', '0x0', '0x0', '0x0',
  'vfo_ops=0x0', 'ptt_type=0x1', 'targetable_vfo=0x0', 'has_set_vfo=1', 'has_get_vfo=1', 'has_set_freq=1', 'has_get_freq=1', 'has_get_ant=0',
  'has_set_ant=0', 'timeout=1000', 'rig_model=2', 'rigctld_version=Etere Simulator', 'done',
];
const CAPS = ['Caps dump for model: 2', 'Model name:\tSimulated radio', 'Mfg name:\tEtere', 'Backend version:\t1', 'Rig type:\tTransceiver', 'PTT type:\tRig capable'];
const LONG = { f: 'get_freq', F: 'set_freq', m: 'get_mode', M: 'set_mode', v: 'get_vfo', V: 'set_vfo', t: 'get_ptt', T: 'set_ptt', l: 'get_level', L: 'set_level', s: 'get_split_vfo', S: 'set_split_vfo', i: 'get_split_freq', I: 'set_split_freq', x: 'get_split_mode', X: 'set_split_mode', _: 'get_info', 1: 'dump_caps', q: 'quit', Q: 'quit', j: 'get_rit', J: 'set_rit', u: 'get_func', U: 'set_func' };

/** One line to rigctld. Values come back bare; after a "+" with their names, closed by RPRT. */
export function rigctl(rig, text) {
  const more = text.startsWith('+');
  let words = text.replace(/^[+;|,]/, '').trim().split(/\s+/);
  if (!words[0]) return '';
  const name = words[0].startsWith('\\') ? words[0].slice(1) : LONG[words[0]];
  words = words.slice(1);
  if (/^(currVFO|VFO[AB]|Main|Sub)$/.test(words[0]) && !/set_vfo|set_split_vfo/.test(name)) words.shift();
  const say = (...pairs) => (more ? `${name}: ${words.join(' ')}\n${pairs.map(([k, v]) => (k ? `${k}: ${v}` : v)).join('\n')}\nRPRT 0\n` : `${pairs.map(([, v]) => v).join('\n')}\n`);
  const done = (ok = true, code = -1) => `${more ? `${name}: ${words.join(' ')}\n` : ''}RPRT ${ok ? 0 : code}\n`;
  const mode = () => (rig.data && /SB$/.test(rig.mode) ? `PKT${rig.mode}` : rig.mode === 'SAM' ? 'AMS' : rig.mode);
  switch (name) {
    case 'quit': return null;
    case 'chk_vfo': return '0\n';
    case 'dump_state': return `${STATE.join('\n')}\n`;
    case 'dump_caps': return `${more ? 'dump_caps:\n' : ''}${CAPS.join('\n')}\n${more ? 'RPRT 0\n' : ''}`;
    case 'get_powerstat': return say(['Power Status', +rig.power]);
    case 'set_powerstat': rig.set({ power: words[0] !== '0' }); return done();
    case 'get_lock_mode': return say(['Locked', 0]);
    case 'get_info': return say(['Info', 'Etere Simulator']);
    case 'get_freq': return say(['Frequency', rig.hz]);
    case 'set_freq': return done(rig.set({ hz: Math.round(Number(words[0])) }));
    case 'get_split_freq': return say(['TX VFO Frequency', rig.split ? rig.other : rig.hz]);
    case 'set_split_freq': return done(rig.set({ other: Math.round(Number(words[0])) || 0 }));
    case 'get_mode': return say(['Mode', mode()], ['Passband', WIDTH[rig.mode]]);
    case 'get_split_mode': return say(['TX Mode', mode()], ['TX Passband', WIDTH[rig.mode]]);
    case 'set_mode':
      if (words[0] === '?') return `${Object.keys(HAMLIB).join(' ')}\n`;
      return done(words[0] in HAMLIB && rig.set({ mode: HAMLIB[words[0]], data: words[0].startsWith('PKT') }));
    case 'set_split_mode': return done(words[0] in HAMLIB);
    case 'get_vfo': return say(['VFO', 'VFOA']);
    case 'set_vfo': return done(/^(VFOA|VFO|currVFO|Main)$/.test(words[0]));
    case 'get_split_vfo': return say(['Split', +rig.split], ['TX VFO', rig.split ? 'VFOB' : 'VFOA']);
    case 'set_split_vfo': rig.set({ split: words[0] === '1' }); return done();
    case 'get_ptt': return say(['PTT', +rig.ptt]);
    case 'set_ptt': rig.set({ ptt: words[0] !== '0' }); return done();
    case 'get_level': return words[0] === 'STRENGTH' ? say(['', rig.dbm + 73]) : done(false, -11);
    default: return done(false, -11); // not available, as Hamlib says it
  }
}

/** One order to a Kenwood, without its semicolon. */
export function kenwood(rig, text) {
  const order = text.slice(0, 2).toUpperCase(), what = text.slice(2);
  const hz = (n) => String(n).padStart(11, '0');
  const mode = Object.entries(KENWOOD).find(([, m]) => m === (rig.mode === 'SAM' ? 'AM' : rig.mode))[0];
  const tune = (name, key) => (what ? (rig.set({ [key]: Number(what) }) ? '' : '?;') : `${name}${hz(rig[key])};`);
  switch (order) {
    case 'ID': return 'ID019;';
    case 'FA': return tune('FA', 'hz');
    case 'FB': return tune('FB', 'other');
    case 'MD': if (!what) return `MD${mode};`; return KENWOOD[what] ? (rig.set({ mode: KENWOOD[what], data: false }), '') : '?;';
    // Frequency, step, RIT, its two switches, memory, transmitter, mode, VFO, scan, split, tone.
    case 'IF': return `IF${hz(rig.hz)}0000+0000000000${+rig.ptt}${mode}00${+rig.split}0000;`;
    // S9 is the fifteenth of its thirty marks.
    case 'SM': return `SM0${String(Math.max(0, Math.min(30, Math.round(15 + (rig.dbm + 73) / (rig.dbm > -73 ? 4 : 3.6))))).padStart(4, '0')};`;
    case 'PS': if (what) { rig.set({ power: what === '1' }); return ''; } return `PS${+rig.power};`;
    case 'TX': rig.set({ ptt: true }); return '';
    case 'RX': rig.set({ ptt: false }); return '';
    case 'FR': return what ? '' : 'FR0;';
    case 'FT': if (what) { rig.set({ split: what === '1' }); return ''; } return `FT${+rig.split};`;
    case 'AI': return what ? '' : 'AI0;';
    default: return '?;';
  }
}

export const openRigctld = (rig, options) => door((text) => rigctl(rig, text), { port: 4532, end: /[\n\r]/, ...options });
export const openKenwood = (rig, options) => door((text) => text && kenwood(rig, text), { port: 4533, end: /;/, ...options });
