// The board of server/board.mjs seen from the page: same calls as chip.mjs, but the chip is in the program that serves the page, where
// the command line and an AI's tools work on it too.
const post = async (where, body) => {
  const answer = await fetch(where, { method: 'POST', headers: { 'X-Etere': '1' }, body });
  if (!answer.ok) throw new Error(await answer.text());
  return answer;
};

/** `came(spec)`: somebody else has put a board on the bench, or, with null, taken it away. */
export function engine(came) {
  let on = {}, here = null, asking = false, sending = Promise.resolve(), picture = null;
  const news = new EventSource('board');
  news.onmessage = ({ data }) => {
    const x = JSON.parse(data);
    // Its news and the answer to what the page asked come on two lines, in any order: the number tells whose board it is.
    if (x.board) { if (!asking && x.board.id !== here) came(x.board); }
    else if (x.gone) { if (!asking && x.gone === here) { here = null; came(null); } }
    else if (x.line !== undefined) on.line?.(x.who, x.line);
    else if (x.speed !== undefined) on.speed?.(x.speed);
    else if (x.spin) on.spin?.(x.spin);
    else if (x.trace) on.trace?.(x.trace);
    else if (x.stopped) on.stopped?.();
  };
  // One after the other: two turns of the knob must not overtake each other.
  const act = (x) => { sending = sending.then(() => post('board/do', JSON.stringify(x))).catch(() => {}); };
  async function watch(mark) {
    let after = 0;
    while (picture === mark) {
      const r = await fetch(`board/frame?after=${after}`, { signal: mark.signal }).catch(() => null);
      if (!r?.ok) { if (mark.signal.aborted) return; await new Promise((done) => setTimeout(done, 500)); continue; }
      const [n, wide, high] = r.headers.get('X-Frame').split(' ').map(Number), dots = await r.arrayBuffer().then((b) => new Uint16Array(b), () => null);
      if (!dots) continue;  // another device was chosen while the picture was coming
      after = n;
      if (picture === mark) on.frame?.(wide, high, dots);
    }
  }
  /** The board that is there, whoever started it. */
  function join(spec, hears) {
    on = hears;
    here = spec.id;
    picture?.abort();
    watch(picture = new AbortController());
    return {
      chip: spec.chip, pin: (n, high) => act({ pin: n, high: Boolean(high) }), say: (line, port) => act({ say: line, port }), turn: (clicks) => act({ turn: clicks }), finger: (x, y, down) => act({ touch: [x, y, down] }),
      trace: (cmd, pins) => act({ trace: cmd, pins }), waves: () => fetch('board/trace.vcd').then((r) => r.text()),
      stop: () => { on = {}; here = null; picture?.abort(); picture = null; post('board/stop').catch(() => {}); },
    };
  }
  return {
    join,
    async start({ image, spec, on: hears }) {
      asking = true;
      on = hears;
      try { return join(await (await post(`board?spec=${encodeURIComponent(JSON.stringify(spec))}`, image)).json(), hears); } finally { asking = false; }
    },
  };
}
