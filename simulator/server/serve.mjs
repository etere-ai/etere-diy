// The simulator on a computer: the page, the radios that are not there, and the board that everyone shares. cli.mjs starts it.
import { createReadStream, existsSync, readFileSync, statSync } from 'node:fs';
import { EventEmitter } from 'node:events';
import http from 'node:http';
import net from 'node:net';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { STATIONS } from '../air.mjs';
import { BUILDS, Board } from './board.mjs';
import { Rig, openKenwood, openRigctld } from './rig.mjs';
import { open as openRTL } from './rtl.mjs';
import { open as openAirspy } from './airspy.mjs';
import { install, installed, start } from './install.mjs';

// Node gives up on an address after 250 ms, too soon for a slow line: the firmware and the apps are downloaded from here.
net.setDefaultAutoSelectFamilyAttemptTimeout(5000);

const PAGE = fileURLToPath(new URL('..', import.meta.url)), ROOT = path.join(PAGE, '..');
const TYPES = { html: 'text/html; charset=utf-8', css: 'text/css', mjs: 'text/javascript', js: 'text/javascript', json: 'application/json', wasm: 'application/wasm', jpg: 'image/jpeg', svg: 'image/svg+xml' };
const VERSION = JSON.parse(readFileSync(path.join(ROOT, 'package.json'), 'utf8')).version, FIRMWARE = readFileSync(path.join(ROOT, 'firmware/VERSION'), 'utf8').trim();
// How to start this very copy from a terminal or from an AI's settings: the app says it itself, npx keeps its copy where nobody should point.
const CLI = path.join(PAGE, 'server/cli.mjs');
const COMMAND = process.env.ETERE_SIMULATOR ? [process.env.ETERE_SIMULATOR] : CLI.includes('node_modules') ? ['npx', '-y', '--allow-remote=root', 'https://etereai.com/simulator.tgz'] : ['node', CLI];
const STUDIO = 'Etere Studio';
const RELEASE = `https://github.com/etere-ai/etere-diy/releases/download/v${VERSION}`;

/** The radios and their doors. */
export async function bench({ rigctld = 4532, kenwood = 4533, rtl = 1234, airspyhf = 5555, airspymini = 5556, zbitx = 8081, host = '127.0.0.1' } = {}) {
  const rig = new Rig(), doors = {}, open = [], heard = new Set(), talk = new EventEmitter();
  const tell = () => { for (const f of heard) f(); };
  async function door(name, wanted, make) {
    if (!wanted) return;
    const d = doors[name] = { port: wanted, clients: 0, open: false };
    try {
      const o = await make({ rig, port: wanted, host, change: (n) => { d.clients = n; tell(); }, log: (line, back) => talk.emit('line', { door: name, line, back }) });
      open.push(o);
      Object.assign(d, { open: true, port: o.port });
    } catch (e) { d.why = e.code ?? e.message; }
  }
  await Promise.all([
    door('rigctld', rigctld, (o) => openRigctld(rig, o)),
    door('kenwood', kenwood, (o) => openKenwood(rig, o)),
    door('rtl', rtl, openRTL),
    door('airspyhf', airspyhf, (o) => openAirspy({ ...o, model: 'hf' })),
    door('airspymini', airspymini, (o) => openAirspy({ ...o, model: 'mini' })),
    ...(existsSync(path.join(PAGE, 'zbitx.mjs')) ? [door('zbitx', zbitx, async (o) => (await import('../zbitx.mjs')).open(o))] : []),
  ]);
  // The boards of the bench have a door of their own: 4532 may be another program's, with a real radio behind it.
  const inside = await openRigctld(rig, { port: 0 });
  open.push(inside);
  rig.on('change', tell);
  return {
    rig, doors, talk, inside: inside.port,
    state: () => ({ hz: rig.hz, mode: rig.mode, dbm: rig.dbm, power: rig.power, ptt: rig.ptt, doors }),
    listen: (f) => { heard.add(f); return () => heard.delete(f); },
    close: () => { for (const o of open) o.close(); },
  };
}

/** The page of the simulator. `table`: what bench() gives. */
export function serve(table, port = 8460) {
  const board = new Board();
  let photo = null, bringing = null;
  // Etere Studio writes firmware with an AI and sends it here. It is a program for the Mac.
  const studio = () => ({ can: process.platform === 'darwin', here: Boolean(installed(STUDIO)), busy: bringing });
  async function toStudio() {
    if (process.platform !== 'darwin') throw new Error('Etere Studio runs on a Mac');
    const at = installed(STUDIO);
    if (at || bringing !== null) return at && start(at);
    bringing = .001;
    try {
      const release = await fetch('https://studio.etereai.com/release.json');
      if (!release.ok) throw new Error(`studio.etereai.com ${release.status}`);
      const { files } = await release.json();
      start(await install(STUDIO, files[process.arch === 'arm64' ? 'arm64' : 'x86_64'], (x) => { bringing = x; }));
    } finally { bringing = null; }
  }
  const server = http.createServer(async (ask, answer) => {
    const url = new URL(ask.url, 'http://x');
    const here = `127.0.0.1:${server.address().port}`;
    // No other site may reach a radio through this port: not by a name of its own for 127.0.0.1, not from its pages.
    const { host, origin, 'sec-fetch-site': from, 'x-etere': ours } = ask.headers;
    const stranger = host !== here || (origin && origin !== `http://${here}`) || (from && !['same-origin', 'none'].includes(from)) || (ask.method !== 'GET' && !ours);
    if (stranger && (ask.method !== 'GET' || /^\/(board|state|traffic|about|studio)\b/.test(url.pathname))) return answer.writeHead(403).end();
    const news = () => {
      answer.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-store' });
      return (x) => answer.write(`data: ${JSON.stringify(x)}\n\n`);
    };
    const reply = (x) => answer.writeHead(200, { 'Content-Type': TYPES.json, 'Cache-Control': 'no-store' }).end(JSON.stringify(x));
    try {
      if (ask.method === 'POST') {
        const parts = [];
        let size = 0;
        for await (const piece of ask) { if ((size += piece.length) > 20 * 2 ** 20) return answer.writeHead(413).end(); parts.push(piece); }
        const body = Buffer.concat(parts);
        if (url.pathname === '/board') {
          const spec = JSON.parse(url.searchParams.get('spec'));
          const image = spec.build ? await firmware(spec.build) : body.buffer.slice(body.byteOffset, body.byteOffset + size);
          if (spec.to === 'bench') spec.to = `127.0.0.1:${table.inside}`;
          if (spec.to && spec.to !== 'etere' && !/^[\w.-]+:\d{1,5}$/.test(spec.to)) throw new Error(`"${spec.to}" is not host:port`);
          if (!spec.photo) photo = null;
          return reply(await board.start({ ...(BUILDS[spec.build] ?? {}), ...spec }, image));
        }
        if (url.pathname === '/board/photo') photo = body;
        else if (url.pathname === '/board/stop') board.stop();
        else if (url.pathname === '/studio') { await toStudio(); return reply(studio()); }
        else if (url.pathname === '/board/do') {
          const { turn, press, ms, pin, high, volts, say, port: line, trace, pins, touch, drag } = JSON.parse(body);
          if (turn) await board.turn(turn);
          else if (press !== undefined) await board.press(press, ms);
          else if (touch) board.touch(...touch);
          else if (drag) await board.drag(drag, ms);
          else if (trace) board.trace(trace, pins);
          else if (volts !== undefined) board.volts(pin, volts);
          else if (pin !== undefined) board.pin(pin, high);
          else if (say !== undefined) board.say(say, line);
        } else if (url.pathname === '/state') {
          const { hz, mode, power } = JSON.parse(body);
          table.rig.set(Object.fromEntries(Object.entries({ hz, mode, power }).filter(([, v]) => v !== undefined)));
        } else return answer.writeHead(404).end();
        return answer.writeHead(204).end();
      }
      switch (url.pathname) {
        case '/state': {
          if (url.searchParams.has('now')) return reply({ ...table.state(), board: board.spec, speed: board.speed, lines: board.lines });
          const tell = news(), send = () => tell(table.state());
          send();
          const off = table.listen(send), timer = setInterval(send, 500);
          return answer.on('close', () => { off(); clearInterval(timer); });
        }
        case '/studio': return reply(studio());
        case '/about': return reply({ version: VERSION, command: COMMAND });
        case '/traffic': {
          const tell = news();
          table.talk.on('line', tell);
          return answer.on('close', () => table.talk.off('line', tell));
        }
        case '/stations': return reply(STATIONS);
        case '/board': {
          const tell = news();
          if (board.spec) tell({ board: board.spec });
          for (const line of board.lines) tell(line);
          board.on('news', tell);
          return answer.on('close', () => board.off('news', tell));
        }
        case '/board/frame': {
          // Kept until there is a newer one than the page has: the display of a firmware that rests costs nothing.
          const has = Number(url.searchParams.get('after') ?? 0);
          const send = () => {
            const { n, wide, high, dots } = board.frame ?? {};
            if (!dots || n === has) return;
            board.off('frame', send);
            answer.writeHead(200, { 'Content-Type': 'application/octet-stream', 'Cache-Control': 'no-store', 'X-Frame': `${n} ${wide} ${high}` }).end(Buffer.from(dots.buffer, dots.byteOffset, dots.byteLength));
          };
          board.on('frame', send);
          answer.on('close', () => board.off('frame', send));
          return send();
        }
        case '/board/screen.png': {
          const png = board.picture();
          return png ? answer.writeHead(200, { 'Content-Type': 'image/png', 'Cache-Control': 'no-store' }).end(png) : answer.writeHead(404).end();
        }
        case '/board/trace.vcd': return answer.writeHead(200, { 'Content-Type': 'text/plain', 'Cache-Control': 'no-store', 'Content-Disposition': 'attachment; filename="trace.vcd"' }).end(await board.waves());
        case '/board/photo': return photo ? answer.writeHead(200, { 'Content-Type': 'application/octet-stream', 'Cache-Control': 'no-store' }).end(photo) : answer.writeHead(404).end();
      }
      return file(url.pathname, answer);
    } catch (e) { if (!answer.headersSent) answer.writeHead(400, { 'Content-Type': 'text/plain; charset=utf-8' }); answer.end(e.message); }
  });

  /** The flash of a build of ours: made here, or else from the release. */
  async function firmware(key) {
    const theirs = BUILDS[key]?.firmware;
    if (theirs) { const b = readFileSync(path.join(PAGE, theirs)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); }
    const name = `etere-${key}-${FIRMWARE}.bin`, made = path.join(ROOT, 'dist', name);
    if (existsSync(made)) { const b = readFileSync(made); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); }
    const release = await fetch(`${RELEASE}/${name}`);
    if (!release.ok) throw new Error(`no ${name} here nor in the release`);
    return release.arrayBuffer();
  }

  function file(name, answer) {
    // knob.jpg is the device, knob-board.jpg the same without its case, esp32s3-board.jpg the board one buys with that chip.
    const [, key, bare] = name.match(/^\/(\w+?)(-board)?\.jpg$/) ?? [];
    const at = BUILDS[key] ? path.join(ROOT, `hardware/${BUILDS[key].looks ?? key}/${bare ? 'board' : 'photo'}.jpg`) : bare ? path.join(ROOT, `hardware/boards/${key}.jpg`) : path.join(PAGE, path.normalize(name === '/' ? '/index.html' : name));
    if (!existsSync(at) || !statSync(at).isFile() || at.includes(`${path.sep}server${path.sep}`)) return answer.writeHead(404).end();
    answer.writeHead(200, { 'Content-Type': TYPES[path.extname(at).slice(1)] ?? 'application/octet-stream', 'Cache-Control': 'no-cache' });
    createReadStream(at).pipe(answer);
  }

  return new Promise((done, failed) => {
    server.once('error', failed).listen(port, '127.0.0.1', () => done({ url: `http://127.0.0.1:${server.address().port}/`, board, close: () => { board.stop(); server.closeAllConnections(); server.close(); } }));
  });
}
