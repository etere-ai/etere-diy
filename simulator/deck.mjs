// What is under a board on a real bench: the counters of its chip, a logic analyser on its pins and its serial port.

const COLOURS = ['#ffb547', '#7fd4c1', '#e58b6b', '#b9c0ff', '#e6d36a', '#9ad27a', '#f09ac0', '#d9d5cb'];
const WINDOW = 1.5e9, KEEP = 4000; // ns on the screen; edges in the page, the engine keeps more

const make = (tag, props = {}, ...inside) => { const e = Object.assign(document.createElement(tag), props); e.append(...inside); return e; };

/** `words.deck`; `say(line, port)` sends a line to the board; `board()` is the one that runs, or null. */
export function deck(words, { board, say }) {
  const t = words.deck;
  // ---- counters
  const cells = Object.fromEntries(['chip', 'speed', 'mips', 'insns', 'seconds', 'fps'].map((k) => [k, make('dd', {}, 'n/d')]));
  const counters = make('dl', { className: 'deck-counters' }, ...Object.entries(cells).map(([k, dd]) => make('div', {}, make('dt', {}, t[k]), dd)));
  let last = null;
  function speed(x) {
    cells.speed.textContent = `${Math.round(x.speed * 100)}%`;
    cells.mips.textContent = x.mips.toFixed(0);
    cells.insns.textContent = x.insns > 1e9 ? `${(x.insns / 1e9).toFixed(2)} G` : `${((x.insns ?? 0) / 1e6).toFixed(0)} M`;
    cells.seconds.textContent = `${(x.seconds ?? 0).toFixed(1)} s`;
    if (last && x.seconds > last.seconds) cells.fps.textContent = ((x.frames - last.frames) / (x.seconds - last.seconds)).toFixed(1);
    last = x;
  }

  // ---- logic analyser
  const pins = make('input', { ariaLabel: t.pins, inputMode: 'numeric', spellcheck: false }), go = make('button', { type: 'button' }, t.record);
  const save = make('button', { type: 'button', disabled: true }, t.vcd), scope = make('canvas', { className: 'deck-scope' }), count = make('output');
  let names = {}, edges = [], levels = {}, on = false, end = 0, drawing = false, wanted = null;
  function draw() {
    drawing = false;
    const list = pins.value.split(/[^0-9]+/).filter(Boolean).map(Number), ratio = devicePixelRatio || 1;
    const w = scope.clientWidth, h = Math.max(96, 26 * list.length + 18);
    scope.style.height = `${h}px`;
    scope.width = w * ratio; scope.height = h * ratio;
    const g = scope.getContext('2d'), left = 92, from = end - WINDOW, x = (ns) => left + (w - left - 8) * Math.max(0, Math.min(1, (ns - from) / WINDOW));
    g.scale(ratio, ratio);
    g.font = '12px ui-monospace, Menlo, monospace';
    for (let i = 0; i <= 6; i++) {
      const at = left + (w - left - 8) * i / 6;
      g.fillStyle = '#ffffff14'; g.fillRect(at, 0, 1, h - 16);
      if (i % 2 && (w - left - 8) / 6 < 72) continue; // two times side by side would touch
      g.fillStyle = '#8d8a82'; g.textAlign = i === 6 ? 'right' : 'center'; g.fillText(`${((i / 6 - 1) * WINDOW / 1e6).toFixed(0)} ms`, at, h - 3);
    }
    g.textAlign = 'left';
    list.forEach((pin, row) => {
      const high = row * 26 + 5, low = high + 16, colour = COLOURS[row % COLOURS.length];
      g.fillStyle = colour;
      g.fillText(`${String(pin).padStart(2)} ${names[pin] ?? ''}`.slice(0, 12), 4, low - 3);
      const mine = edges.filter((e) => e[1] === pin), first = mine.findIndex((e) => e[0] >= from);
      // Before the first edge there is, the level was the other one.
      let level = mine.length ? (first < 0 ? mine.at(-1)[2] : +!mine[first][2]) : levels[pin];
      if (level === undefined) return;
      g.strokeStyle = colour; g.lineWidth = 1.5;
      g.beginPath(); g.moveTo(left, level ? high : low);
      if (first >= 0) for (const [ns, , to] of mine.slice(first)) { g.lineTo(x(ns), level ? high : low); g.lineTo(x(ns), to ? high : low); level = to; }
      g.lineTo(w - 8, level ? high : low);
      g.stroke();
    });
  }
  const redraw = () => { if (!drawing) { drawing = true; requestAnimationFrame(draw); } };
  function trace(m) {
    if (m.t === 'gpio_trace_vcd') { wanted?.(m.vcd); wanted = null; return; }
    if (m.t !== 'gpio_trace') { count.textContent = m.error ?? ''; return; }
    for (const e of m.edges ?? []) { edges.push(e); levels[e[1]] = e[2]; end = Math.max(end, e[0] + WINDOW * 0.04); }
    if (edges.length > KEEP) edges = edges.slice(-KEEP);
    count.textContent = t.edges.replace('{n}', m.total ?? 0);
    save.disabled = !m.total;
    redraw();
  }
  function record(yes) {
    on = yes;
    go.textContent = yes ? t.stop : t.record;
    go.ariaPressed = String(yes);
    if (yes) { edges = []; end = 0; board()?.trace?.('start', pins.value); } else board()?.trace?.('stop');
  }
  go.onclick = () => record(!on);
  pins.onchange = () => { if (on) record(true); redraw(); };
  save.onclick = async () => {
    const b = board();
    const vcd = b.waves ? await b.waves() : await new Promise((done) => { wanted = done; b.trace('vcd'); });
    const link = make('a', { href: URL.createObjectURL(new Blob([vcd], { type: 'text/plain' })), download: 'trace.vcd' });
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };

  // ---- serial port
  const paper = make('pre', { className: 'bench-paper', tabIndex: 0 }), line = make('input', { ariaLabel: words.console, placeholder: t.type, spellcheck: false });
  const talk = make('form', { className: 'bench-talk' }, line, make('button', {}, words.send));
  let port = 'usb', born = 0;
  talk.onsubmit = (e) => { e.preventDefault(); say(line.value, port); line.value = ''; };
  function write(who, text) {
    if (who === 'uart0') port = who; else if (who === 'board') port = 'usb';
    const low = paper.scrollHeight - paper.scrollTop - paper.clientHeight < 30, at = ((performance.now() - born) / 1000).toFixed(2).padStart(7);
    const row = make('span', {}, make('i', {}, `${at} ${(who === 'board' ? 'usb' : who).slice(0, 5).padEnd(5)} `), `${text}\n`);
    row.dataset.who = who;
    paper.append(row);
    while (paper.childNodes.length > 500) paper.firstChild.remove();
    if (low) paper.scrollTop = paper.scrollHeight;
  }

  const wide = new ResizeObserver(redraw);
  wide.observe(scope);
  return {
    counters, speed, trace, write,
    below: make('div', { className: 'deck' },
      make('section', {}, make('header', {}, make('h3', {}, t.scope), count), scope, make('div', { className: 'deck-row' }, pins, go, save)),
      make('section', {}, make('header', {}, make('h3', {}, words.console)), paper, talk)),
    /** A board has started: `spec` names its pins. */
    fresh(spec, chip) {
      born = performance.now(); last = null; levels = {}; edges = []; end = 0; names = {};
      const known = [...(spec.encoder ?? []).map((pin, i) => ({ name: `ENC ${'AB'[i]}`, pin })), ...(spec.push === undefined ? [] : [{ name: 'PUSH', pin: spec.push }]), ...(spec.keys ?? [])].filter(({ pin }) => pin < 100); // the analyser is on the chip, not on its expander
      for (const { name, pin } of known) { names[pin] = name.toUpperCase(); levels[pin] = 1; }
      pins.value = known.map((k) => k.pin).join(', ') || '0, 1, 2';
      cells.chip.textContent = chip.toUpperCase().replace(/^ESP32(.)/, 'ESP32-$1');
      if (known.length && board()?.trace) record(true);
      redraw();
    },
    clear() {
      on = false; go.textContent = t.record; save.disabled = true; count.textContent = ''; paper.textContent = '';
      for (const c of Object.values(cells)) c.textContent = 'n/d';
    },
  };
}
