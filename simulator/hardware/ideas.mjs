// Things to build, each on its board in three dimensions with the display alive. Who chooses one gets the words that ask for it.
import { boards, Model } from './viewer.mjs';

const AMBER = '#ffb547', DIM = '#6d5a3a', RED = '#ff5a43', GREEN = '#5fd38d', BLUE = '#6db7ff', INK = '#f6f3ea', DARK = '#0b0c0e';
/** The glass of each board, in dots. */
const GLASS = { embed: [320, 170], embed4732: [320, 170], pager: [480, 222], rotary: [240, 240], advance: [320, 240], dial: [320, 240], d1mini: [128, 64], uno: [128, 64] };
/** How many dots of the picture for one of the glass: the small ones are drawn finer. */
const fine = ([w]) => (w < 200 ? 6 : 2);
const TAU = Math.PI * 2;

// Small painters: `g` is the display, W and H its size, t the seconds since it was opened.
const text = (g, s, x, y, size, colour = AMBER, align = 'center') => { g.font = `600 ${size}px "Barlow Condensed", system-ui, sans-serif`; g.textAlign = align; g.textBaseline = 'middle'; g.fillStyle = colour; g.fillText(s, x, y); };
const box = (g, x, y, w, h, colour, r = 6) => { g.fillStyle = colour; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
const line = (g, x, y, X, Y, colour, wide = 2) => { g.strokeStyle = colour; g.lineWidth = wide; g.beginPath(); g.moveTo(x, y); g.lineTo(X, Y); g.stroke(); };
const arc = (g, x, y, r, a, b, colour, wide) => { g.strokeStyle = colour; g.lineWidth = wide; g.beginPath(); g.arc(x, y, r, a, b); g.stroke(); };
const hz = (n) => n.toLocaleString('de-DE');
/** A signal that breathes like one from far away, 0 to 1. */
const fading = (t) => 0.55 + 0.25 * Math.sin(t * 0.9) + 0.12 * Math.sin(t * 2.7) + 0.06 * Math.sin(t * 7.1);
const bar = (g, x, y, w, h, level, n = 24) => { for (let i = 0; i < n; i++) box(g, x + (i * w) / n, y, w / n - 2, h, i / n < level ? (i / n > 0.75 ? RED : AMBER) : '#26241f', 1); };
const list = (g, W, rows, at, top, step) => rows.forEach(([a, b], i) => { if (i === at) box(g, 8, top + i * step - step / 2 + 1, W - 16, step - 2, AMBER, 5); text(g, a, 18, top + i * step, step * 0.68, i === at ? DARK : INK, 'left'); text(g, b, W - 18, top + i * step, step * 0.68, i === at ? DARK : DIM, 'right'); });

export const ideas = [
  { board: 'embed', kind: 'Tune', title: 'Big digits for the radio', wish: 'A knob that shows the frequency of the radio in large figures, with the mode and the signal level under it. Turning it changes by 1 kHz, pushing it changes the step.',
    draw(g, W, H, t) { text(g, hz(14060000 + Math.floor(t * 1.5) % 40 * 1000), W / 2, 62, 74); text(g, 'USB', 40, 128, 30, INK); bar(g, 84, 118, 216, 20, fading(t)); } },
  { board: 'rotary', kind: 'Tune', title: 'Round S meter', wish: 'A round S meter with a needle that follows the signal of the radio, and the frequency in the middle. Turning the ring tunes by 5 kHz.',
    draw(g, W, H, t) { arc(g, 120, 120, 100, TAU * 0.4, TAU * 0.86, AMBER, 6); arc(g, 120, 120, 100, TAU * 0.86, TAU * 1.1, RED, 6); for (let i = 0; i <= 12; i++) { const a = TAU * (0.4 + i * 0.7 / 12); line(g, 120 + 88 * Math.cos(a), 120 + 88 * Math.sin(a), 120 + 96 * Math.cos(a), 120 + 96 * Math.sin(a), INK); } const a = TAU * (0.4 + 0.7 * fading(t)); line(g, 120, 120, 120 + 86 * Math.cos(a), 120 + 86 * Math.sin(a), RED, 4); box(g, 58, 132, 124, 40, DARK, 8); text(g, '9.410', 120, 152, 40); text(g, `S${Math.round(fading(t) * 9)}`, 120, 194, 28, INK); } },
  { board: 'advance', kind: 'Tune', title: 'Band buttons', wish: 'Six large buttons for the shortwave bands of 49, 41, 31, 25, 19 and 16 metres. Touching one tunes the radio to the middle of that band. The frequency stays on top, in large figures.',
    draw(g, W, H, t) { const on = Math.floor(t / 1.6) % 6, mid = [6050, 7325, 9650, 11850, 15450, 17690]; text(g, `${hz(mid[on])} kHz`, W / 2, 38, 52); ['49', '41', '31', '25', '19', '16'].forEach((b, i) => { const x = 10 + (i % 3) * 102, y = 78 + Math.floor(i / 3) * 78; box(g, x, y, 96, 70, i === on ? AMBER : '#24262a', 10); text(g, `${b} m`, x + 48, y + 36, 36, i === on ? DARK : INK); }); } },
  { board: 'pager', kind: 'Tune', title: 'Old radio dial', wish: 'A wide tuning scale like the one of an old radio, with a red pointer that moves over the numbers when I turn the wheel. Pushing the wheel changes the step between 1, 5 and 100 kHz.',
    draw(g, W, H, t) { box(g, 0, 0, W, H, '#f1dcae', 0); for (let i = 0; i <= 60; i++) { const x = 20 + i * 7.33; line(g, x, 70, x, i % 10 ? 88 : 104, '#4a3517'); if (i % 10 === 0) text(g, String(5 + i / 10 * 2), x, 126, 34, '#4a3517'); } text(g, 'SHORT WAVE · MHz', W / 2, 30, 28, '#7a4d17'); text(g, 'Moscow · Roma · London · Peking', W / 2, 180, 26, '#7a4d17'); const x = 240 + 170 * Math.sin(t * 0.5); line(g, x, 54, x, 160, '#d01f12', 4); } },
  { board: 'dial', kind: 'Tune', title: 'One key for each mode', wish: 'The four keys choose AM, USB, LSB and CW, the knob tunes by 100 Hz. The frequency in large figures and the chosen mode lit on the display.',
    draw(g, W, H, t) { const on = Math.floor(t / 1.5) % 4; text(g, hz(7074000), W / 2, 80, 72); ['AM', 'USB', 'LSB', 'CW'].forEach((m, i) => { box(g, 10 + i * 76, 160, 70, 54, i === on ? AMBER : '#24262a', 8); text(g, m, 45 + i * 76, 188, 32, i === on ? DARK : INK); }); } },
  { board: 'embed', kind: 'Tune', title: 'My ten stations', wish: 'A list of ten stations of mine with their names. Turning the knob goes through the list, pushing it tunes the radio to the chosen one. Put ten well known shortwave stations, in a table at the top of the program where I can change them.',
    draw(g, W, H, t) { list(g, W, [['Time signal WWV', '10000'], ['Radio Romania', '11800'], ['Voice of Turkey', '9460'], ['CHU Canada', '7850']], Math.floor(t / 1.3) % 4, 24, 40); } },
  { board: 'rotary', kind: 'Clock', title: 'World clock for listeners', wish: 'A round clock with the UTC time, that shortwave listeners use. The hands on the edge, the time in figures in the middle, and a second time zone under it that I choose by turning the ring. It takes the time from the network.',
    draw(g, W, H) { const d = new Date(), s = d.getUTCSeconds() + d.getUTCMilliseconds() / 1000, m = d.getUTCMinutes() + s / 60, h = d.getUTCHours() + m / 60; for (let i = 0; i < 60; i++) { const a = i * TAU / 60; line(g, 120 + (i % 5 ? 108 : 98) * Math.cos(a), 120 + (i % 5 ? 108 : 98) * Math.sin(a), 120 + 114 * Math.cos(a), 120 + 114 * Math.sin(a), i % 5 ? DIM : AMBER, i % 5 ? 1 : 3); } const hand = (x, r, c, w) => { const a = x * TAU - TAU / 4; line(g, 120 + 50 * Math.cos(a), 120 + 50 * Math.sin(a), 120 + r * Math.cos(a), 120 + r * Math.sin(a), c, w); }; hand(h / 12, 78, INK, 7); hand(m / 60, 94, INK, 5); hand(s / 60, 104, RED, 3); text(g, d.toISOString().slice(11, 16), 120, 114, 46); text(g, 'UTC', 120, 148, 24, INK); } },
  { board: 'advance', kind: 'Clock', title: 'Grey line map', wish: 'A map of the world with the part that is in the night darkened, moving with the time, and the line between day and night in amber. The UTC time in large figures at the bottom. It takes the time from the network.',
    draw(g, W, H, t) { box(g, 0, 0, W, H, '#123a5c', 0); g.fillStyle = '#4d8a57'; for (const [x, y, a, b] of [[70, 60, 44, 28], [96, 128, 20, 38], [168, 104, 26, 42], [166, 50, 22, 16], [230, 56, 58, 30], [266, 136, 22, 14]]) { g.beginPath(); g.ellipse(x, y, a, b, 0.2, 0, TAU); g.fill(); } g.beginPath(); const off = t * 6; for (let x = 0; x <= W; x += 4) g.lineTo(x, 98 + 62 * Math.sin((x + off) / W * TAU)); g.lineTo(W, 196); g.lineTo(0, 196); g.closePath(); g.fillStyle = '#000a'; g.fill(); g.beginPath(); for (let x = 0; x <= W; x += 4) g.lineTo(x, 98 + 62 * Math.sin((x + off) / W * TAU)); g.strokeStyle = AMBER; g.lineWidth = 3; g.stroke(); box(g, 0, 196, W, 44, DARK, 0); text(g, `${new Date().toISOString().slice(11, 19)} UTC`, W / 2, 219, 36); } },
  { board: 'pager', kind: 'Clock', title: 'Who is on the air now', wish: 'A list of shortwave stations with the hours when they transmit, in UTC. The ones on the air now are in amber at the top, with the minutes left. Turning the wheel moves on the list, pushing it tunes the radio. It takes the time from the network, and the stations are in a table at the top of the program.',
    draw(g, W, H, t) { text(g, 'ON THE AIR NOW', 18, 24, 30, AMBER, 'left'); text(g, new Date().toISOString().slice(11, 16), W - 18, 24, 34, INK, 'right'); list(g, W, [['Radio Romania   11800', '25 min'], ['BBC World Service   9410', '1 h 10'], ['Voice of Turkey   9460', '40 min'], ['WWV time   10000', 'always']], Math.floor(t / 1.4) % 4, 68, 40); } },
  { board: 'dial', kind: 'Home', title: 'Desk thermometer', wish: 'Temperature and humidity from a BME280 sensor in large figures, with the lowest and the highest under them. Pushing the knob starts the lowest and the highest again.',
    draw(g, W, H, t) { text(g, `${(21.4 + 0.3 * Math.sin(t / 2)).toFixed(1)}°`, 110, 84, 100); text(g, '48 %', 256, 84, 56, BLUE); text(g, 'low 18.2°', 80, 190, 32, INK); text(g, 'high 24.6°', 236, 190, 32, INK); } },
  { board: 'advance', kind: 'Home', title: 'Weather of the day', wish: 'The weather of my town from the free Open-Meteo service: temperature now in large figures, wind, and the next five hours as bars. Touching the display changes between today and tomorrow. The town is written at the top of the program.',
    draw(g, W, H, t) { text(g, '19°', 74, 66, 92); text(g, 'Wind 14 km/h', 220, 46, 32, INK); text(g, 'Sun until 19:20', 220, 84, 28, DIM); [16, 18, 21, 20, 17].forEach((d, i) => { const h = (d - 10) * 9 * Math.min(1, t / 1.5); box(g, 22 + i * 58, 214 - h, 44, h, i === 2 ? AMBER : '#44484f', 6); text(g, `${14 + i}`, 44 + i * 58, 227, 22, INK); }); } },
  { board: 'rotary', kind: 'Home', title: 'Kitchen timer', wish: 'A kitchen timer: turning the ring sets the minutes, pushing starts it, a coloured ring empties as the time goes and the whole display flashes at the end. Pushing again stops it.',
    draw(g, W, H, t) { const left = 1 - (t % 12) / 12; arc(g, 120, 120, 102, 0, TAU, '#26241f', 16); arc(g, 120, 120, 102, -TAU / 4, -TAU / 4 + TAU * left, left < 0.2 ? RED : AMBER, 16); const s = Math.ceil(left * 300); text(g, `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`, 120, 122, 72, INK); } },
  { board: 'embed', kind: 'Home', title: 'Focus timer', wish: 'A timer for working: 25 minutes of work and 5 of rest, with a bar that fills up and how many rounds I have done today. Pushing the knob starts and pauses, turning it changes the length.',
    draw(g, W, H, t) { text(g, 'WORK', 18, 28, 32, INK, 'left'); for (let i = 0; i < 4; i++) box(g, 220 + i * 24, 18, 18, 18, i < 2 ? AMBER : '#26241f', 9); const s = 1499 - Math.floor(t * 8) % 1499; text(g, `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`, W / 2, 86, 84); box(g, 18, 140, 284, 14, '#26241f', 7); box(g, 18, 140, Math.max(14, 284 * (1 - s / 1500)), 14, AMBER, 7); } },
  { board: 'pager', kind: 'Play', title: 'Morse trainer', wish: 'It teaches Morse: a letter in large figures with its dots and dashes, that I repeat with the push of the wheel. It tells me if it was right, counts the points and goes from easy letters to hard ones.',
    draw(g, W, H, t) { const all = [['K', '-.-'], ['R', '.-.'], ['L', '.-..'], ['F', '..-.']], [c, code] = all[Math.floor(t / 3) % 4]; text(g, c, 90, 104, 150); let x = 200; [...code].forEach((s, i) => { const lit = t % 3 > i * 0.6 + 0.3, w = s === '-' ? 60 : 20; box(g, x, 92, w, 20, lit ? AMBER : '#33302a', 10); x += w + 16; }); text(g, 'Points 120', 200, 166, 32, INK, 'left'); text(g, 'Listen and repeat', 200, 44, 32, DIM, 'left'); } },
  { board: 'advance', kind: 'Play', title: 'Snake', wish: 'The game of the snake: I touch the side where it must go, it eats, it grows, and it goes faster and faster. The points on top and the best score kept when it is switched off.',
    draw(g, W, H, t) { text(g, 'Points 14', 14, 18, 28, INK, 'left'); text(g, 'Best 32', W - 14, 18, 28, DIM, 'right'); g.strokeStyle = DIM; g.strokeRect(8, 36, 304, 196); const at = (k) => { const p = ((k % 48) + 48) % 48; return p < 16 ? [p, 0] : p < 24 ? [15, p - 15] : p < 40 ? [39 - p, 8] : [0, 48 - p]; }; for (let i = 0; i < 14; i++) { const [x, y] = at(Math.floor(t * 9) - i); box(g, 40 + x * 15, 62 + y * 16, 14, 14, i ? GREEN : '#c9ffdc', 4); } box(g, 160, 126, 14, 14, RED, 7); } },
  { board: 'embed', kind: 'Play', title: 'Ball and paddle', wish: 'The game of the ball and the paddle, with the knob as the paddle: a wall of coloured bricks on top, three balls, the points in the corner. Pushing the knob starts the ball.',
    draw(g, W, H, t) { for (let i = 0; i < 30; i++) if ((i * 7) % 11 > 2) box(g, 12 + (i % 10) * 30, 12 + Math.floor(i / 10) * 16, 27, 13, [RED, AMBER, GREEN][Math.floor(i / 10)], 3); const u = (t * 0.9) % 2, x = 30 + 260 * Math.abs(((t * 0.31) % 2) - 1), y = 66 + 82 * (u < 1 ? u : 2 - u); box(g, x - 5, y - 5, 10, 10, INK, 5); box(g, Math.max(8, Math.min(W - 68, x - 30)), 154, 60, 8, AMBER, 4); } },
  { board: 'dial', kind: 'Measure', title: 'Signal over time', wish: 'A graph of the signal of the radio over the last minutes, that scrolls from right to left, to see how the propagation changes. The frequency and the level now on top. The knob changes how many minutes it shows.',
    draw(g, W, H, t) { text(g, '9.410 kHz', 14, 24, 36, AMBER, 'left'); text(g, `S${Math.round(fading(t) * 9)}`, W - 14, 24, 36, INK, 'right'); for (let y = 60; y < 230; y += 40) line(g, 10, y, 310, y, '#26241f', 1); g.beginPath(); for (let x = 10; x <= 310; x += 3) g.lineTo(x, 225 - 160 * fading(t - (310 - x) / 40)); g.strokeStyle = GREEN; g.lineWidth = 3; g.stroke(); } },
  { board: 'rotary', kind: 'Measure', title: 'Spirit level', wish: 'A spirit level with an MPU6050 sensor: a bubble that moves on a round glass and the angle in degrees in the middle. The edge turns green when it is level. Pushing sets the zero.',
    draw(g, W, H, t) { const x = 46 * Math.sin(t * 0.8) * Math.cos(t * 0.3), y = 40 * Math.cos(t * 0.6), far = Math.hypot(x, y); arc(g, 120, 120, 108, 0, TAU, far < 14 ? GREEN : AMBER, 8); arc(g, 120, 120, 30, 0, TAU, DIM, 2); line(g, 20, 120, 220, 120, '#33302a', 1); line(g, 120, 20, 120, 220, '#33302a', 1); g.beginPath(); g.arc(120 + x, 120 + y, 22, 0, TAU); g.fillStyle = far < 14 ? GREEN : '#d6ff6b'; g.fill(); text(g, `${(far / 6).toFixed(1)}°`, 120, 192, 36, INK); } },
  // Displays of one colour.
  { board: 'd1mini', kind: 'Tune', title: 'Pocket tuner', wish: 'The frequency of the radio in large figures on the small display, the mode on top and the signal as a bar under it. The knob tunes, pushing it changes the step between 100 Hz, 1 and 5 kHz.',
    draw(g, W, H, t) { text(g, 'USB', 4, 7, 13, INK, 'left'); text(g, 'STEP 1k', W - 4, 7, 13, INK, 'right'); text(g, `14.${String(60 + Math.floor(t * 1.5) % 30).padStart(3, '0')}`, W / 2, 32, 34, INK); g.strokeStyle = INK; g.lineWidth = 1; g.strokeRect(2.5, 51.5, W - 5, 10); g.fillStyle = INK; g.fillRect(5, 54, (W - 10) * fading(t), 6); } },
  { board: 'd1mini', kind: 'Home', title: 'Thirsty plant', wish: 'A soil moisture sensor on A0 tells how much water the plant has, as a percentage and as a flower pot that fills up. Under a limit that I choose with the knob the display flashes and says to water it.',
    draw(g, W, H, t) { const wet = 0.5 + 0.4 * Math.cos(t * 0.6); text(g, `${Math.round(wet * 100)}%`, 88, 24, 34, INK); if (wet > 0.3 || t % 0.8 < 0.5) text(g, wet > 0.3 ? 'all is well' : 'WATER ME', 88, 50, 14, INK); g.strokeStyle = INK; g.lineWidth = 2; g.beginPath(); g.moveTo(12, 28); g.lineTo(18, 60); g.lineTo(42, 60); g.lineTo(48, 28); g.closePath(); g.stroke(); g.fillStyle = INK; g.fillRect(20, 58 - 26 * wet, 20, 26 * wet); line(g, 30, 28, 30, 8, INK); g.beginPath(); g.ellipse(37, 11, 7, 3, -0.5, 0, TAU); g.ellipse(23, 16, 7, 3, 0.5, 0, TAU); g.fill(); } },
  { board: 'uno', kind: 'Tune', title: 'Band switch', wish: 'A list of shortwave bands from 80 to 10 metres on the small display. The knob goes through them, pushing it tunes the radio to the chosen one and the light of the board blinks.',
    draw(g, W, H, t) { const all = [['80 m', '3.700'], ['40 m', '7.100'], ['20 m', '14.200'], ['15 m', '21.300']], on = Math.floor(t / 1.2) % 4; all.forEach(([m, f], i) => { if (i === on) { g.fillStyle = INK; g.fillRect(0, i * 16, W, 15); } text(g, m, 6, i * 16 + 8, 14, i === on ? DARK : INK, 'left'); text(g, f, W - 6, i * 16 + 8, 14, i === on ? DARK : INK, 'right'); }); } },
  { board: 'uno', kind: 'Play', title: 'Two dice', wish: 'Two dice: pushing the knob rolls them, they turn faster and then slower until they stop, and the sum is written beside them. Turning the knob chooses one, two or three dice.',
    draw(g, W, H, t) { const u = t % 4, roll = u < 1.4 ? Math.floor(t * 9) : Math.floor(t / 4) * 7 + 3, faces = [roll % 6 + 1, (roll * 5 + 2) % 6 + 1], dots = [[], [4], [0, 8], [0, 4, 8], [0, 2, 6, 8], [0, 2, 4, 6, 8], [0, 2, 3, 5, 6, 8]]; faces.forEach((n, d) => { const x = 4 + d * 42; g.strokeStyle = INK; g.lineWidth = 2; g.beginPath(); g.roundRect(x, 14, 36, 36, 6); g.stroke(); g.fillStyle = INK; for (const k of dots[n]) { g.beginPath(); g.arc(x + 9 + (k % 3) * 9, 23 + Math.floor(k / 3) * 9, 3, 0, TAU); g.fill(); } }); if (u >= 1.4) text(g, String(faces[0] + faces[1]), 108, 33, 34, INK); } },
  { board: 'knob', kind: 'Tune', title: 'The smallest tuner', wish: 'A knob with no display: turning it tunes the radio by 1 kHz, turning it while it is pushed tunes by 100 kHz. The first key starts the scan, the second changes the mode.' },
];

const make = (tag, props = {}, ...inside) => { const e = Object.assign(document.createElement(tag), props); e.append(...inside); return e; };

/** The gallery in `place`; `chosen` gets { board, title, wish }. */
export function gallery(place, chosen) {
  const stage = make('div', { className: 'id-stage' }), name = make('h1'), on = make('p', { className: 'id-on' }), wish = make('p', { className: 'id-wish' });
  const go = make('button', { type: 'button', className: 'id-go', textContent: 'Build this one' }), row = make('div', { className: 'id-list' }), kinds = make('div', { className: 'id-kinds' });
  place.append(make('div', { className: 'id' }, make('div', { className: 'id-place' }, stage, make('div', { className: 'id-said' }, on, name, wish, go)), make('nav', {}, kinds, row)));
  const model = new Model(stage, { near: 1.3 }), canvas = make('canvas'), g = canvas.getContext('2d');
  let now, from = 0, kind = 'All', shown = null;
  const frame = () => { requestAnimationFrame(frame); if (document.hidden) return; for (const [c, idea, w, h] of small) if (c.isConnected && c.dataset.near) paint(c.getContext('2d'), idea, w, h, performance.now() / 1000, c.width / w); if (now?.draw) paint(g, now, ...GLASS[now.board], (performance.now() - from) / 1000, fine(GLASS[now.board])); };
  const paint = (g, idea, w, h, t, by) => { g.setTransform(by, 0, 0, by, 0, 0); g.fillStyle = DARK; g.fillRect(0, 0, w, h); g.save(); idea.draw(g, w, h, t); g.restore(); };
  const small = [], near = new IntersectionObserver((all) => all.forEach((e) => { e.isIntersecting ? e.target.dataset.near = '1' : delete e.target.dataset.near; }));
  async function show(idea) {
    now = idea; from = performance.now();
    name.textContent = idea.title; wish.textContent = idea.wish; on.textContent = boards[idea.board].title;
    for (const b of row.children) b.setAttribute('aria-pressed', b.dataset.title === idea.title);
    if (idea.draw) [canvas.width, canvas.height] = GLASS[idea.board].map((n) => n * fine(GLASS[idea.board]));
    if (shown === idea.board) { model.live(idea.draw ? canvas : null); return; }
    stage.classList.add('waiting'); shown = idea.board; model.screen = idea.draw ? canvas : null;
    try { await model.show(idea.board); } catch { on.textContent = 'The model could not be opened.'; }
    stage.classList.remove('waiting');
  }
  function fill() {
    small.length = 0;
    row.replaceChildren(...ideas.filter((i) => kind === 'All' || i.kind === kind).map((i) => {
      const b = make('button', { type: 'button', onclick: () => show(i) }, make('b', { textContent: i.title }), make('small', { textContent: boards[i.board].title }));
      if (i.draw) { const [w, h] = GLASS[i.board], c = make('canvas', { width: w < 200 ? w * 3 : w, height: w < 200 ? h * 3 : h }); if (i.board === 'rotary') c.className = 'round'; small.push([c, i, w, h]); near.observe(c); b.prepend(c); } else b.prepend(make('i', { textContent: 'No display' }));
      b.dataset.title = i.title; b.setAttribute('aria-pressed', i === now);
      return b;
    }));
    for (const b of kinds.children) b.setAttribute('aria-pressed', b.textContent === kind);
  }
  kinds.append(...['All', ...new Set(ideas.map((i) => i.kind))].map((k) => make('button', { type: 'button', textContent: k, onclick: () => { kind = k; fill(); } })));
  go.onclick = () => chosen({ board: now.board, title: now.title, wish: now.wish });
  fill(); show(ideas[0]); document.fonts.load('600 40px "Barlow Condensed"').finally(frame);
  return { show: (title) => show(ideas.find((i) => i.title === title) ?? ideas[0]), model };
}
