// The bench: a build in its picture with its real firmware in it, or a firmware of yours with the parts you wire to it.
import english from './words.mjs';
import { start, turn as rotate, under } from './chip.mjs';
import { deck } from './deck.mjs';
import { device } from './device.mjs';
import { radio } from './radio.mjs';

const VIEWS = { 0: [1, 0, 0, 1], 90: [0, 1, -1, 0], 180: [-1, 0, 0, -1], 270: [0, -1, 1, 0] };
const PANELS = ['st7789', 'st7789-240x240', 'st7789-170x320', 'st7789-135x240', 'st7796', 'st7796-222x480', 'ili9341', 'gc9a01', 'st77961', 'st7735', 'ili9486', 'ili9488', 'ssd1351'];

function el(tag, props = {}, ...inside) {
  const { data = {}, ...rest } = props;
  const e = Object.assign(document.createElement(tag), rest);
  Object.assign(e.dataset, data);
  e.append(...inside);
  return e;
}
const fill = (text, values) => text.replace(/\{(\w+)\}/g, (_, k) => values[k]);

// The board one buys with each chip, for a firmware of yours.
const BOARDS = { esp32: 'ESP32-DevKitC', esp32s3: 'ESP32-S3-DevKitC-1', esp32c3: 'ESP32-C3 SuperMini', esp32c6: 'ESP32-C6-DevKitC-1' };

/** `builds`: builds.json. `files(key)`: where the pictures and the firmware of a build are, as { photo, board, image }; `board` is the one without its case.
 * `files(chip)`: the picture of the board with that chip, as { board }.
 * `engine`: engine.mjs, where server/serve.mjs has the board; on the web the board is in the page and radio.mjs at the end of its cable.
 * `rig`: the simulated radio, for the builds that are one.
 * `models`: the builds that can be seen in three dimensions, `round`: where hardware/room.mjs is, for who has it. */
export function bench(root, { builds, files, words = english, engine = null, rig, models = [], round: rooms, first = Object.keys(builds)[0] }) {
  let board = null, link = null, stage = null, turn = 0, now = first, bare = false, drawn = null, model = null;
  const tabs = el('div', { className: 'bench-tabs', role: 'tablist' });
  const place = el('div', { className: 'bench-place' }), state = el('p', { className: 'bench-state', role: 'status' });
  // What the cable of a board ends in, kept from one board to the next.
  const ends = el('select', {}, ...['bench', 'etere', 'other'].map((value) => el('option', { value }, words.ends?.[value] ?? value)));
  const other = el('input', { value: 'localhost:4532', ariaLabel: words.ends?.other, hidden: true });
  const tools = deck(words, { board: () => board, say: (line, port) => board?.say(line, port) }), write = tools.write;
  const below = el('div', { className: 'bench-below' }), left = el('div', { className: 'bench-left' }, place, state, tools.counters, below);
  root.classList.add('bench');
  root.replaceChildren(tabs, el('div', { className: 'bench-two' }, left, tools.below));

  function off() {
    flat();
    turn++;
    board?.stop(); link?.stop(); stage?.gone?.();
    board = link = stage = drawn = null;
    state.textContent = '';
    tools.clear();
  }
  const name_ = (chip) => chip.toUpperCase().replace(/^ESP32(.)/, 'ESP32-$1');
  const hears = (mine, on) => ({
    ...on,
    speed: (x) => { if (mine === turn && board) state.textContent = fill(words.running, { chip: name_(board.chip), speed: Math.round(x.speed * 100) }); tools.speed(x); },
    trace: (x) => { if (mine === turn) tools.trace(x); },
    stopped: () => { if (mine === turn) state.textContent = words.stopped; },
  });
  async function run(start, options, then) {
    const mine = ++turn;
    state.textContent = words.loading;
    try {
      const chip = await start({ ...options, on: hears(mine, options.on) });
      if (mine !== turn) { chip.stop(); return; }
      board = chip;
      if (chip.trace) tools.fresh(options.spec?.build ? builds[options.spec.build] : options.spec ?? options, chip.chip);
      then?.();
    } catch (e) {
      if (mine === turn) state.textContent = words.errors[e.message] ?? fill(words.errors.other, { why: e.message });
    }
  }

  /** `spec`: one of builds.json, or a board of yours described with the same words. */
  function staged(frame, spec, photo) {
    // A hand is faster than the contacts: what it asks meanwhile adds up, up to a turn.
    let due = 0, busy = false;
    const turn = async (clicks) => {
      if (board?.turn) return board.turn(clicks);
      due = Math.max(-20, Math.min(20, due + clicks));
      if (busy) return;
      busy = true;
      for (let way; board && (way = Math.sign(due)); due -= way) await rotate(board, spec, way, stage?.spin);
      busy = false;
    };
    // On the web the page has the chip itself, which wants the panel's own columns and rows.
    const finger = (x, y, down) => (board?.finger ? board.finger(x, y, down) : drawn && board?.touch(...under(spec.turned ?? 0, drawn[0], drawn[1], Math.max(0, Math.round(x)), Math.max(0, Math.round(y))), down));
    return device(frame, { ...spec, view: VIEWS[spec.turned ?? 0] }, photo, { pin: (n, high) => board?.pin(n, high), turn, finger, words });
  }
  /** The same device with its case and without: `redraw` puts the other one on the stage, whatever is running goes on. */
  function views(frame, spec, { photo, board: open }, redraw) {
    const has = open && spec.board, look = () => bare && has ? [{ ...spec, ...spec.board }, open] : [spec, photo];
    const kinds = ['device', ...(has ? ['board'] : []), ...(models.includes(now) && builds[now] === spec ? ['round'] : [])];
    if (kinds.length < 2) return { look, choice: [] };
    const choice = el('div', { className: 'bench-views', role: 'group' }, ...kinds.map((v) => el('button', { type: 'button', data: { view: v }, ariaPressed: String(v === (bare && has ? 'board' : 'device')) }, words.views?.[v] ?? '3D and pins')));  // the model is only in the window of the program, which speaks English
    choice.onclick = async (e) => {
      const to = e.target.dataset.view;
      if (!to || e.target.ariaPressed === 'true') return;
      for (const b of choice.children) b.ariaPressed = String(b === e.target);
      if (to === 'round') return round(frame, choice);
      flat();
      bare = to === 'board';
      redraw(...look());
    };
    return { look, choice: [choice] };
  }
  /** The device as a model to turn, with its pins; what is running goes on, on its display too. */
  async function round(frame, choice) {
    const { room } = await rooms();
    if (!frame.isConnected || model || choice.querySelector('[aria-pressed=true]').dataset.view !== 'round') return;
    const over = el('div', { className: 'bench-round' });
    frame.append(over);
    const device = room(over, now), shown = model = { close() { device.close(); over.remove(); } };
    await device.ready;
    if (model === shown) device.live(frame.querySelector('canvas:not(.bench-round *)'));
  }
  function flat() { model?.close(); model = null; }
  /** What is on the stage takes the place of what was, its display as it was. */
  function onStage(frame, spec, photo) {
    stage?.gone();
    stage = staged(frame, spec, photo);
    if (drawn) stage.show(...drawn);
  }
  const frames = (...x) => { drawn = x; stage?.show(...x); };

  function show(key) {
    off();
    const build = builds[key], { image } = files(key), { photo, board: open } = files(build.looks ?? key), pictures = { photo, board: open };
    const cover = el('button', { type: 'button', className: 'bench-start' }, words.start);
    const still = el('img', { width: 1200, height: 800, alt: build.name }), frame = el('div', { className: 'bench-stage' }, still, cover);
    const { look, choice } = views(frame, build, pictures, (spec, photo) => { if (stage) onStage(frame, spec, photo); else still.src = photo; });
    still.src = look()[1];
    place.replaceChildren(frame, ...choice);
    ends.onchange = () => { other.hidden = ends.value !== 'other'; if (board) show(key); };
    other.onchange = () => { if (board) show(key); };
    below.replaceChildren(el('p', { className: 'bench-help' }, build.touch ? words.touch ?? words.help : words.help), ...(far && !build.module && !build.firmware ? [el('label', { className: 'bench-ends' }, words.ends.title, ends), other] : []));
    cover.onclick = async () => {
      cover.disabled = true;
      const on = { frame: frames, spin: (n) => stage?.spin(n), line: write }, open = () => onStage(frame, ...look());
      if (build.module) {
        const { start: radioOn } = await import(new URL(build.module, import.meta.url));
        return run(radioOn, { rig, on }, () => { open(); state.textContent = ''; });
      }
      if (far) return run(far.start, { spec: { build: key, to: build.firmware ? undefined : ends.value === 'other' ? other.value.trim() : ends.value }, on }, open);
      const flash = await fetch(image).then((r) => r.arrayBuffer());
      // A firmware of others does not speak docs/protocol.md: there is nobody at the end of its cable.
      const mine = link = build.firmware ? null : radio((line) => board?.say(line), write);
      run(start, { ...build, image: flash, on: { ...on, serial: (line, port) => { if (!mine) write(port === 'usb' ? 'board' : port, line); else if (port === 'usb') mine.hear(line); } } }, () => { open(); mine?.start(); });
    };
  }

  /** A board that the command line or an AI has put on the bench. */
  function guest(spec) {
    board = null; // the one of before is gone already: nothing to stop
    off();
    light(spec.build ?? 'yours');
    const mine = turn, pictures = spec.build ? files(builds[spec.build]?.looks ?? spec.build) : { photo: spec.photo && 'board/photo' };
    let on;
    if (pictures.photo && (spec.knob || spec.touch)) {
      const frame = el('div', { className: 'bench-stage' });
      const { look, choice } = views(frame, spec, pictures, (...x) => onStage(frame, ...x));
      place.replaceChildren(frame, ...choice);
      below.replaceChildren(el('p', { className: 'bench-help' }, words.help));
      on = { frame: frames, spin: (n) => stage?.spin(n), line: write };
      board = far.join(spec, hears(mine, on));
      onStage(frame, ...look());
    } else {
      const keys = el('div', { className: 'bench-keys' }), glass = panel(spec.turned ?? 0);
      place.replaceChildren(el('div', { className: 'bench-form' }, el('h3', {}, spec.name), glass.canvas, keys, ...naked(spec.chip)));
      below.replaceChildren();
      buttons(keys, [...(spec.keys ?? []), ...(spec.push === undefined ? [] : [{ name: 'knob', pin: spec.push }])]);
      board = far.join(spec, hears(mine, { frame: glass.show, line: write }));
    }
    tools.fresh(spec, spec.chip);
  }

  /** The board one buys with this chip on it. */
  function naked(chip) {
    const { board: photo } = files(chip) ?? {}, name = fill(words.boardOf ?? '{name}', { name: BOARDS[chip] });
    return photo && BOARDS[chip] ? [el('figure', { className: 'bench-naked' }, el('img', { src: photo, width: 1200, height: 800, alt: name }), el('figcaption', {}, name))] : [];
  }

  /** A display on its own, the right way up. */
  function panel(turned) {
    const canvas = el('canvas', { className: 'bench-glass', hidden: true }), raw = new OffscreenCanvas(1, 1), [a, b, c, d] = VIEWS[turned];
    const show = (w, h, from) => {
      const image = new ImageData(w, h);
      for (let i = 0; i < w * h; i++) image.data.set([(from[i] >> 11) * 255 / 31, (from[i] >> 5 & 63) * 255 / 63, (from[i] & 31) * 255 / 31, 255], i * 4);
      raw.width = w; raw.height = h;
      raw.getContext('2d').putImageData(image, 0, 0);
      [canvas.width, canvas.height] = a ? [w, h] : [h, w];
      canvas.hidden = false;
      const g = canvas.getContext('2d');
      g.setTransform(a, b, c, d, a < 0 || c < 0 ? canvas.width : 0, b < 0 || d < 0 ? canvas.height : 0);
      g.drawImage(raw, 0, 0);
    };
    return { canvas, show };
  }
  function buttons(where, keys) {
    where.replaceChildren(...keys.map(({ name, pin }) => {
      const k = el('button', { type: 'button' }, name), press = (down) => board?.pin(pin, !down);
      k.onpointerdown = (ev) => { k.setPointerCapture(ev.pointerId); press(true); };
      k.onpointerup = k.onpointercancel = () => press(false);
      k.onkeydown = (ev) => { if (ev.key === 'Enter' && !ev.repeat) press(true); };
      k.onkeyup = (ev) => { if (ev.key === 'Enter') press(false); };
      return k;
    }));
  }

  function own() {
    off();
    const glass = el('div');
    const field = (label, input, help) => el('label', {}, el('span', {}, label), input, ...(help ? [el('small', {}, help)] : []));
    const file = el('input', { type: 'file', accept: '.bin,.hex', required: true }), psram = el('input', { type: 'checkbox' });
    const model = el('select', {}, el('option', { value: '' }, words.none), ...PANELS.map((p) => el('option', {}, p)));
    const wires = ['SCLK', 'MOSI', 'CS', 'DC'].map((n, i) => el('input', { type: 'number', min: 0, max: 48, value: [12, 11, 10, 9][i], ariaLabel: n }));
    const view = el('select', { ariaLabel: words.turned }, ...Object.keys(VIEWS).map((v) => el('option', { value: v }, `${words.turned} ${v}°`)));
    const parts = el('textarea', { rows: 2, spellcheck: false }), pins = el('input', { value: '0', inputMode: 'numeric' });
    const keys = el('div', { className: 'bench-keys' });
    const lcd = el('div', { className: 'bench-wires', hidden: true }, ...wires.map((w) => el('label', {}, w.ariaLabel, w)), view);
    model.onchange = () => { lcd.hidden = !model.value; };
    const form = el('form', { className: 'bench-form' },
      field(words.file, file, words.fileHelp), el('label', { className: 'bench-tick' }, psram, words.psram),
      field(words.display, model), lcd, field(words.parts, parts, words.partsHelp), field(words.buttons, pins, words.buttonsHelp),
      el('button', { className: 'bench-go' }, words.start));
    const picture = el('div');
    place.replaceChildren(form);
    below.replaceChildren(glass, keys, picture);
    form.onsubmit = async (e) => {
      e.preventDefault();
      off();
      const lcd = panel(view.value);
      glass.replaceChildren(lcd.canvas);
      const mine = pins.value.split(/[^0-9]+/).filter(Boolean).map((n) => ({ name: `GPIO${n}`, pin: Number(n) }));
      buttons(keys, mine);
      picture.replaceChildren();
      const devices = parts.value.split(/[\s,]+/).filter(Boolean);
      if (model.value) devices.push([...wires.map((w) => w.value), model.value].join(':'));
      const there = () => picture.replaceChildren(...naked(board.chip));
      const image = await file.files[0].arrayBuffer(), spec = { name: file.files[0].name, devices, keys: mine, psram: psram.checked, turned: Number(view.value) };
      if (far) run(far.start, { image, spec, on: { frame: lcd.show, line: write } }, there);
      else run(start, { image, ...spec, on: { frame: lcd.show, serial: (text, from) => write(from === 'usb' ? 'board' : from, text) } }, there);
    };
  }

  const light = (key) => { for (const t of tabs.children) t.ariaSelected = String(t.dataset.key === key); };
  const pick = (key) => {
    light(now = key);
    if (key === 'yours') own(); else show(key);
  };
  // One without a picture runs from the command line, and is shown as a firmware of yours is.
  for (const [key, name] of [...Object.entries(builds).filter(([, b]) => b.knob || b.screen).map(([k, b]) => [k, b.name]), ['yours', words.yours]]) {
    const t = el('button', { type: 'button', role: 'tab', data: { key } }, name);
    t.onclick = () => pick(key);
    tabs.append(t);
  }
  // Set before the first look at the bench: a board may be there already.
  const far = engine?.((spec) => { if (spec) return guest(spec); board = null; pick(now); });
  pick(first);
  return { pick, off };
}
