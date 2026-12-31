// What is new, version by version from the first day, as on etereai.com; and Etere Studio, the program that writes the firmware.
const make = (tag, props = {}, ...inside) => { const e = Object.assign(document.createElement(tag), props); e.append(...inside.filter(Boolean)); return e; };

/** "MIDI: a controller" has its name in bold. */
function told(x) {
  const [all, name] = x.match(/^([^:]{2,40}):/) ?? [];
  return all && name === name.toUpperCase() ? make('li', {}, make('strong', {}, all), x.slice(all.length)) : make('li', {}, x);
}
const version = ({ v, on, lines, first }) => make('section', { className: 'version' }, make('h3', {}, v),
  make('p', {}, make('time', { dateTime: on }, new Date(on).toLocaleDateString('en', { dateStyle: 'long', timeZone: 'UTC' })), first && make('em', {}, 'The first day')), make('ul', {}, ...lines.map(told)));

export async function news(root) {
  const all = await fetch('news.json').then((r) => r.json());
  root.replaceChildren(make('h2', {}, "What's new"), ...all.map(version));
}

/** Etere Studio in `card`, and its key in `bar`: install it, or open it. Only where the program can run. */
export async function studio(card, bar) {
  const ask = (method) => fetch('studio', { method, headers: { 'X-Etere': '1' } }).then(async (r) => { if (!r.ok) throw new Error(await r.text()); return r.json(); });
  let now = await ask('GET');
  if (!now.can) return;
  const say = make('p', { role: 'status' }), far = make('progress', { max: 1, hidden: true });
  const keys = [make('button', { type: 'button', className: 'go' }), make('button', { type: 'button' })];
  function draw() { for (const k of keys) { k.textContent = now.here ? 'Open Etere Studio' : 'Install Etere Studio'; k.disabled = Boolean(now.busy); } far.hidden = !now.busy; far.value = now.busy ?? 0; }
  async function press() {
    if (!now.here) { now = { ...now, busy: .001 }; draw(); location.hash = 'develop'; }
    say.textContent = now.here ? '' : 'Downloading it. It goes among your applications by itself.';
    const watch = setInterval(async () => { const x = await ask('GET').catch(() => null); if (x?.busy) { now = x; draw(); } }, 400);
    try { now = await ask('POST'); say.textContent = ''; } catch (e) { now = await ask('GET'); say.textContent = `It did not work: ${e.message}. Check the connection and try again.`; }
    clearInterval(watch);
    draw();
  }
  for (const k of keys) k.onclick = press;
  draw();
  card.replaceChildren(make('div', {}, make('h2', {}, 'Etere Studio'),
    make('p', {}, 'Say what you want in your own words: an AI writes the firmware, runs it on a simulated board and corrects it by looking at the display. One click then brings it here, to the logic analyser and the radios. The simulator works on its own too: Studio is for who would rather not write the program.'),
    say, far, keys[0]), make('img', { src: 'embed.jpg', alt: 'LILYGO T-Embed with an amber display and a black knob' }));
  card.hidden = false;
  bar.append(keys[1]);
  // It may be installed from elsewhere, or thrown away, while this window is open.
  addEventListener('focus', async () => { if (!now.busy) { now = await ask('GET').catch(() => now); draw(); } });
}
