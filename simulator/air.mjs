// What is on the air of the simulator: stations that are not there, for programs that listen. Every client of rtl.mjs and airspy.mjs hears the same.
// Callsigns are the ones the FT8 authors use in their examples, nobody's.

const RATE = 48000; // of a station's own baseband
const TAU = 2 * Math.PI;

const MORSE = { A: '.-', B: '-...', C: '-.-.', D: '-..', E: '.', F: '..-.', G: '--.', H: '....', I: '..', J: '.---', K: '-.-', L: '.-..', M: '--', N: '-.', O: '---', P: '.--.', Q: '--.-', R: '.-.', S: '...', T: '-', U: '..-', V: '...-', W: '.--', X: '-..-', Y: '-.--', Z: '--..', 0: '-----', 1: '.----', 2: '..---', 3: '...--', 4: '....-', 5: '.....', 6: '-....', 7: '--...', 8: '---..', 9: '----.', '/': '-..-.', '?': '..--..' };
// The code of the teleprinters, ITA2: a letter's place is its number.
const LETTERS = '\0E\nA SIU\rDRJNFCKTZLWHYPQOBG\x0eMXV\x0f', FIGURES = '\x003\n- \x0787\r$4\',!:(5")2#6019?&\x0e./;\x0f';
// Tones of whole FT8 messages, from ft8_lib (Karlis Goba, MIT).
const FT8 = [
  ['CQ K1ABC FN42', '3140652000000001005476704606021533433140652736011047517007334745455133543140652'],
  ['W9XYZ K1ABC -15', '3140652020355725005476704617461021403140652545042011501365247225314515523140652'],
  ['W9XYZ K1ABC RR73', '3140652020355725005476704617455424123140652134504310075332620661276412433140652'],
  ['CQ W9XYZ EN37', '3140652000000001004061147005134327023140652527476570561660640101346156613140652'],
  ['K1ABC W9XYZ R-08', '3140652032247523504061147027463431203140652753007715327564361556500121053140652'],
  ['CQ TEST G4ABC IO91', '3140652000406275505515065407405437173140652760056206210146245237276304163140652'],
];
const TUNE = [440, 554.37, 659.25, 880, 659.25, 554.37, 493.88, 587.33, 739.99, 987.77, 739.99, 587.33];

/** A tune, a note every three tenths of a second, from -1 to 1. */
const melody = (t) => {
  const at = t % 0.3;
  return Math.sin(TAU * TUNE[Math.floor(t / 0.3) % TUNE.length] * t) * Math.min(1, at * 60, (0.3 - at) * 60);
};

/** On and off, with soft edges, as a function of time. */
function keying(text, wpm) {
  const unit = 1.2 / wpm, on = [];
  let at = 0;
  for (const letter of text) {
    if (letter === ' ') { at += 4; continue; }
    for (const sign of MORSE[letter]) {
      const long = sign === '-' ? 3 : 1;
      on.push([at * unit, (at + long) * unit]);
      at += long + 1;
    }
    at += 2;
  }
  const whole = (at + 14) * unit;
  return (t) => {
    const now = t % whole;
    for (const [a, b] of on) if (now >= a && now < b + 0.005) return Math.min(1, (now - a) / 0.005, (b + 0.005 - now) / 0.005);
    return 0;
  };
}

/** 45.45 baud, five bits, a stop and a half: true is mark. */
function teleprinter(text) {
  const bits = [];
  const send = (n) => bits.push([1, 0], ...[0, 1, 2, 3, 4].map((i) => [1, n >> i & 1]), [1.5, 1]);
  let table = null;
  for (const c of text) {
    const letters = LETTERS.indexOf(c), wanted = letters >= 0 ? LETTERS : FIGURES;
    if (wanted !== table && c !== ' ') { send(wanted === LETTERS ? 31 : 27); table = wanted; }
    send(wanted.indexOf(c));
  }
  bits.push([40, 1]);
  const ends = [];
  let whole = 0;
  for (const [long, mark] of bits) ends.push([whole += long, mark]);
  return (t) => {
    const now = (t * 45.45) % whole;
    let low = 0, high = ends.length - 1;
    while (low < high) { const mid = low + high >> 1; if (ends[mid][0] > now) high = mid; else low = mid + 1; }
    return ends[low][1];
  };
}

// Each maker gives a function that writes the station's next samples, I and Q, from the second `t` of the clock of the world.
const am = (sound, depth = 0.7) => () => (t) => [(1 + depth * sound(t)) / 2, 0];
const cw = (text, wpm = 20) => () => { const key = keying(text, wpm); return (t) => [key(t), 0]; };
/** A tone that changes: `hz(t)`, its phase carried from sample to sample. */
const swinging = (make) => () => {
  const hz = make();
  let phase = 0;
  return (t) => {
    const f = hz(t);
    if (f === null) return [0, 0];
    phase = (phase + TAU * f / RATE) % TAU;
    return [Math.cos(phase), Math.sin(phase)];
  };
};
const fm = (sound, deviation) => swinging(() => (t) => deviation * sound(t));
const rtty = (text) => swinging(() => { const mark = teleprinter(text); return (t) => (mark(t) ? 85 : -85); });
/** Turns of fifteen seconds; `turns`: messages of the even ones and of the odd ones. The tones slide into each other. */
const ft8 = (hz, ...turns) => swinging(() => {
  const tones = turns.map((list) => list.map((text) => FT8.find(([m]) => m === text)[1]));
  return (t) => {
    const slot = Math.floor(t / 15), at = (t - slot * 15 - 0.5) / 0.16;
    const list = tones[slot % 2];
    if (!list?.length || at < 0 || at >= 79) return null;
    const message = list[Math.floor(slot / 2) % list.length], n = Math.floor(at), into = at - n;
    const now = Number(message[n]), next = Number(message[Math.min(78, n + 1)]), before = Number(message[Math.max(0, n - 1)]);
    const slide = into > 0.8 ? (into - 0.8) / 0.4 : into < 0.2 ? (into + 0.2) / 0.4 : null;
    const from = into < 0.2 ? before : now, to = into < 0.2 ? now : next;
    const soft = slide === null ? now : from + (to - from) * (0.5 - 0.5 * Math.cos(Math.PI * slide));
    return hz + 6.25 * soft;
  };
});

/** `hz`: the carrier, or the dial's place for a sideband. `dbm`: as strong as at its aerial. */
export const STATIONS = [
  { hz: 1000000, mode: 'AM', name: 'Simulated broadcast', dbm: -58, make: am(melody) },
  { hz: 3580000, mode: 'USB', name: 'Teleprinter, 45 baud', dbm: -80, at: 1500, make: rtty('RYRYRY CQ CQ DE ETERE SIMULATOR 73\r\n') },
  { hz: 7030000, mode: 'CW', name: 'Morse, 20 words a minute', dbm: -75, make: cw('VVV VVV DE ETERE SIMULATOR') },
  { hz: 7074000, mode: 'USB', name: 'FT8', dbm: -85, make: ft8(1200, ['CQ K1ABC FN42', 'W9XYZ K1ABC -15', 'W9XYZ K1ABC RR73'], ['K1ABC W9XYZ R-08']) },
  { hz: 9600000, mode: 'AM', name: 'Simulated broadcast', dbm: -55, make: am(melody) },
  { hz: 14030000, mode: 'CW', name: 'Morse, 12 words a minute', dbm: -82, make: cw('CQ TEST DE ETERE SIMULATOR', 12) },
  { hz: 14074000, mode: 'USB', name: 'FT8', dbm: -88, make: ft8(1000, ['CQ K1ABC FN42', 'W9XYZ K1ABC -15', 'W9XYZ K1ABC RR73'], ['K1ABC W9XYZ R-08']) },
  { hz: 14074000, mode: 'USB', name: 'FT8', dbm: -94, make: ft8(1850, [], ['CQ TEST G4ABC IO91', 'CQ W9XYZ EN37']) },
  { hz: 14083000, mode: 'USB', name: 'Teleprinter, 45 baud', dbm: -80, at: 1500, make: rtty('RYRYRY CQ CQ DE ETERE SIMULATOR 73\r\n') },
  { hz: 15400000, mode: 'AM', name: 'Simulated broadcast', dbm: -62, make: am(melody) },
  { hz: 100000000, mode: 'WFM', name: 'Simulated FM broadcast', dbm: -50, make: fm(melody, 20000) },
  { hz: 145500000, mode: 'FM', name: 'Simulated FM channel', dbm: -75, make: fm(melody, 2500) },
];

/** The floor, in dBm for each hertz: more noise on the low bands, as outside. */
const floor = (hz) => (hz < 30e6 ? -132 - 14 * Math.log10(Math.max(0.1, hz / 1e6)) : -160);

/** What a receiver on `hz` reads: the station within its reach, or the noise. */
export function level(hz, t = Date.now() / 1000) {
  let best = floor(hz) + 34;
  for (const s of STATIONS) {
    const reach = s.mode === 'WFM' ? 100000 : s.mode === 'AM' || s.mode === 'FM' ? 5000 : 3000;
    if (Math.abs(hz - s.hz) <= reach) best = Math.max(best, s.dbm + fading(s, t));
  }
  return best;
}
const fading = (s, t) => (s.hz < 30e6 ? 3 * Math.sin(t / 7 + s.hz) + 2 * Math.sin(t / 2.7) : 0);

const HISS = Float32Array.from({ length: 1 << 17 }, () => { // bell-shaped, of size one
  let x = 0;
  for (let i = 0; i < 12; i++) x += Math.random();
  return x - 6;
});

/** The band round a frequency as an SDR hears it: I and Q, one after the other, -1 to 1 at `full` dBm. */
export class Band {
  constructor(rate, full = -35) { Object.assign(this, { rate, full, hz: 0, voices: new Map(), n: 0 }); this.tune(100e6); }

  tune(hz) { this.hz = hz; }

  /** `count` pairs from the second `t` of the clock. */
  next(count, t) {
    const out = new Float32Array(2 * count), { rate } = this;
    const size = 10 ** ((floor(this.hz) + 10 * Math.log10(rate) - this.full) / 20) / Math.SQRT2;
    let h = Math.floor(Math.random() * HISS.length);
    for (let i = 0; i < out.length; i++) out[i] = HISS[h = h + 1 & HISS.length - 1] * size;
    for (const s of STATIONS) {
      const off = s.hz + (s.at ?? 0) - this.hz;
      if (Math.abs(off) > rate / 2 - 3000) { this.voices.delete(s); continue; }
      let v = this.voices.get(s);
      if (!v) this.voices.set(s, v = { play: s.make(), t, at: 0, a: [0, 0], b: [0, 0], c: 1, s: 0 });
      const big = 10 ** ((s.dbm + fading(s, t) - this.full) / 20), step = RATE / rate;
      const w = TAU * off / rate, dc = Math.cos(w), ds = Math.sin(w);
      let { at, a, b, c, s: q } = v;
      for (let i = 0; i < count; i++) {
        for (at += step; at >= 1; at--) { a = b; b = v.play(v.t); v.t += 1 / RATE; }
        const x = (a[0] + (b[0] - a[0]) * at) * big, y = (a[1] + (b[1] - a[1]) * at) * big;
        out[2 * i] += x * c - y * q;
        out[2 * i + 1] += x * q + y * c;
        [c, q] = [c * dc - q * ds, c * ds + q * dc];
      }
      const r = Math.hypot(c, q);
      Object.assign(v, { at, a, b, c: c / r, s: q / r });
    }
    return out;
  }
}
