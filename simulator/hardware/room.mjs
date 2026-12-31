// The room around the model: device or bare board, its wiring, its parts with their pins. One for the app, for Studio and for the site.
import { boards, Model, of } from './viewer.mjs';

const make = (tag, props = {}, ...inside) => { const e = Object.assign(document.createElement(tag), props); e.append(...inside.filter((x) => x != null)); return e; };
const here = (path) => new URL(path, import.meta.url).href;

/** Puts the hardware of a board in `place`. Gives back { show(board), live(canvas), close() }. */
export function room(place, board, { bare = false } = {}) {
  const stage = make('div', { className: 'hw-stage' }), wiring = make('div', { className: 'hw-wiring', hidden: true }), said = make('p', { className: 'hw-said' }), parts = make('ul', { className: 'hw-parts' }), views = make('div', { className: 'hw-views' });
  const box = make('div', { className: 'hw' }, make('div', { className: 'hw-place' }, stage, wiring, views, said), parts);
  said.setAttribute('role', 'status'); place.append(box);
  const say = (name, what) => { said.replaceChildren(...(name ? [make('b', { textContent: name }), ` ${what}`] : ['Turn it with a finger. Touch a part to learn what it is.'])); };
  const model = new Model(stage, { onpick: (got) => { say(got && (got.model ? `${got.name}, ${got.model}` : got.name), got?.what); mark(got ? (row) => of(row.dataset.part).includes(got.word) : () => false); } });
  const mark = (which) => { for (const row of parts.querySelectorAll('button')) row.setAttribute('aria-pressed', which(row)); };
  let now;
  async function view(kind) {
    for (const b of views.children) b.setAttribute('aria-pressed', b.dataset.kind === kind);
    wiring.hidden = kind !== 'wiring'; stage.hidden = said.hidden = kind === 'wiring';
    if (kind === 'wiring') { wiring.replaceChildren(make('img', { src: here(`wiring/${now}.svg`), alt: `${boards[now].title}: what each pin goes to` })); return; }
    say(); mark(() => false); stage.classList.add('waiting');
    try { await model.show(now, kind === 'board'); } catch { said.textContent = 'The model could not be opened.'; }
    stage.classList.remove('waiting');
  }
  function show(key, kind = 'device') {
    now = key;
    const about = boards[key];
    views.replaceChildren(...[['device', 'Device'], ...(about.bare ? [['board', 'Bare board']] : []), ['wiring', 'Pins and wires']].map(([kind, text]) => {
      const b = make('button', { type: 'button', textContent: text, onclick: () => view(kind) });
      b.dataset.kind = kind;
      return b;
    }));
    parts.replaceChildren(...about.parts.map(({ part, bus, used, pins }) => {
      const row = make('button', { type: 'button' }, make('b', { textContent: part }), make('small', { textContent: [bus, used ? null : 'free for your program'].filter(Boolean).join(', ') }),
        make('span', {}, ...pins.map(([name, to, colour]) => { const pin = make('i', {}, make('em', { textContent: name }), /^\d+$/.test(to) ? `GPIO ${to}` : to); if (colour) pin.style.setProperty('--wire', colour); pin.dataset.pin = name === '+' ? 'VCC' : name; pin.dataset.to = to; return pin; })));
      row.dataset.part = part; row.setAttribute('aria-pressed', false);
      row.onclick = async (e) => {
        if (!wiring.hidden) await view('device');
        // A pin of the list, where the model has its wire: that wire alone.
        const pin = e.target.closest?.('[data-pin]');
        if (pin && model.wires(pin.dataset.pin)) { mark((r) => r === row); say(`${pin.firstChild.textContent} goes to ${pin.dataset.to}`, 'Its wire is lit in amber.'); return; }
        if (about.bare && !of(part).some((w) => model.parts?.has(w))) await view(views.querySelector('[aria-pressed=true]')?.dataset.kind === 'board' ? 'device' : 'board');
        mark((r) => r === row); model.light(of(part)); say(part, of(part).some((w) => model.parts?.has(w)) ? 'Lit in amber.' : 'It is inside: the model does not show it.');
      };
      return make('li', {}, row);
    }));
    return view(kind);
  }
  const ready = show(board, bare ? 'board' : 'device');
  return { ready, show, live: (canvas) => model.live(canvas), light: (words) => model.light(words), model, close() { model.close(); box.remove(); } };
}
