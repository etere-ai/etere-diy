// Etere.AI as a build sees it at the other end of the USB cable: docs/protocol.md, with a radio that is not there.

const MODES = ['USB', 'LSB', 'CW', 'AM', 'SAM', 'FM'];
const STATIONS = [[9600000, 'AM'], [14074000, 'USB'], [7074000, 'USB'], [15400000, 'AM'], [10000000, 'AM']];

/** `say` puts a line on the cable; `log(who, line)` hears what is worth reading. */
export function radio(say, log) {
  const now = { hz: 14074000, mode: 'USB', on: true, scan: false, level: -73 };
  let last = '';
  const send = (line) => { say(line); log('Etere.AI', line); };
  function tell(always) {
    const line = `S ${now.hz} ${now.mode} ${Math.round(now.level)} ${+now.on} ${+now.on} ${+now.scan}`;
    if (line === last && !always) return;
    const rest = (l) => l.split(' ').toSpliced(3, 1).join();
    if (rest(last) === rest(line)) say(line); else send(line); // the level alone is not news
    last = line;
  }
  function hop(by) {
    const at = STATIONS.findIndex(([hz]) => hz === now.hz);
    [now.hz, now.mode] = STATIONS[(at + by + STATIONS.length) % STATIONS.length];
  }
  const timers = [
    setInterval(() => {
      now.level = Math.max(-110, Math.min(-45, now.level + (Math.random() - 0.5) * 8 + (-73 - now.level) * 0.1));
      tell(true);
    }, 400),
    setInterval(() => { if (now.scan) { hop(1); tell(true); } }, 2500),
  ];
  return {
    start: () => say('?'),
    stop: () => timers.forEach(clearInterval),
    hear(line) {
      const [kind, what] = line.split(' ');
      if (kind.length !== 1 || !'HTAE'.includes(kind)) return;
      log('board', line);
      if (kind === 'H') send('N Etere DIY');
      if (kind === 'T') now.hz = Math.max(10000, Math.min(30000000, now.hz + Number(what)));
      if (what === 'power') now.on = !now.on;
      if (what === 'mode') now.mode = MODES[(MODES.indexOf(now.mode) + 1) % MODES.length];
      if (what === 'scan') now.scan = !now.scan;
      if (what === 'next' || what === 'prev') hop(what === 'next' ? 1 : -1);
      tell(true);
    },
  };
}
