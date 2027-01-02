#!/usr/bin/env node
// etere-simulator: opens the bench, or works on the one that is open. `--help` says all of it.
import { spawn } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { setTimeout as sleep } from 'node:timers/promises';
import { parseArgs } from 'node:util';
import { client } from './client.mjs';
import { project } from './project.mjs';
import { bench, serve } from './serve.mjs';

const HELP = `etere-simulator: simulated ESP32, ESP8266 and Arduino Uno boards, a transceiver and a receiver, for Etere.AI and any other radio program.

  etere-simulator                  open the bench in the browser
  etere-simulator run WHAT         start a board on it. WHAT is knob, dial, embed, rotary, rotary146,
                                   rotary21, pager, advance, embed4732, d1mini or uno; a
                                   merged .bin; the folder Arduino, ESP-IDF or PlatformIO build in; or a .json that describes a board of yours (docs/simulator.md)
      --part SPEC                  a part wired to a firmware of yours, as 12:11:10:9:ili9341 or 0:0x76:bme280. As many as you need
      --psram                      the module has PSRAM
      --to etere | HOST:PORT       what the board's USB cable ends in: Etere.AI, or a rigctld
  etere-simulator turn CLICKS      turn the knob; -3 is three clicks to the left
  etere-simulator press KEY [MS]   press a key by name, "knob", or a pin by number
  etere-simulator volts PIN V      a voltage on an analogue pin: 17 is A0 of an ESP8266, 14 to 19 are A0 to A5 of an Uno
  etere-simulator touch X Y [X2 Y2]   tap the display, or drag a finger over it
  etere-simulator say TEXT         a line on the board's USB serial port (--uart: on UART0)
  etere-simulator serial           the last lines the board wrote
  etere-simulator screen FILE.png  its display, as a picture
  etere-simulator trace PINS SECONDS FILE.vcd   the logic analyser on those pins, as 4,5,6; for PulseView and GTKWave
  etere-simulator radio [HZ MODE]  where the simulated radio is, or put it there
  etere-simulator midi [MODEL] [ORDER...]   a MIDI controller with knobs and keys, on a Mac: ctr2-dial, ctr2-midi, ctr2-max,
                                   ctr2-bluetooth or a name of yours. Orders as "turn 100 5" "press 31", or typed. Needs no bench
  etere-simulator stop             take the board off the bench
  etere-simulator mcp              the same for an AI: an MCP server on stdin and stdout

Opening the bench:
  --port 8460  --no-browser
  --rigctld 4532   Hamlib's network protocol ("NET rigctl", model 2)
  --kenwood 4533   a Kenwood TS-2000 on a TCP line (Hamlib model 2014)
  --rtl 1234       an RTL-SDR on the network (rtl_tcp)
  --airspyhf 5555  an Airspy HF+ Discovery behind a SPY Server
  --airspymini 5556   an Airspy Mini behind another
  --zbitx 8081     an HF Signals zBitx
  --lan            open the radios, never the page, to the home network
A door that is taken stays shut and the page says so; 0 leaves it out.`;

const number = (n) => ({ type: 'string', default: String(n) }), yes = { type: 'boolean' };
// A negative number is clicks to the left, not an option.
const args = process.argv.slice(2), at = args.indexOf('turn') + 1, left = at && /^-\d+$/.test(args[at] ?? '') ? args.splice(at, 1) : [];
const { values: o, positionals: [order, ...rest] } = parseArgs({ args, allowPositionals: true, options: {
  port: number(8460), rigctld: number(4532), kenwood: number(4533), rtl: number(1234), airspyhf: number(5555), airspymini: number(5556), zbitx: number(8081), lan: yes, 'no-browser': yes, app: yes, help: yes,
  part: { type: 'string', multiple: true }, psram: yes, to: { type: 'string' }, uart: yes,
} });
rest.unshift(...left);

async function open() {
  const table = await bench({ rigctld: Number(o.rigctld), kenwood: Number(o.kenwood), rtl: Number(o.rtl), airspyhf: Number(o.airspyhf), airspymini: Number(o.airspymini), zbitx: Number(o.zbitx), host: o.lan ? '0.0.0.0' : '127.0.0.1' });
  const page = await serve(table, Number(o.port)).catch((e) => e.code === 'EADDRINUSE' ? serve(table, 0) : Promise.reject(e));
  for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => process.exit(0));
  return { table, page };
}
function browse(url) {
  const [program, words] = process.platform === 'darwin' ? ['open', [url]] : process.platform === 'win32' ? ['cmd', ['/c', 'start', url]] : ['xdg-open', [url]];
  spawn(program, words, { stdio: 'ignore' }).on('error', () => {});
}
async function stay() {
  const { table, page } = await open();
  for (const [name, d] of Object.entries(table.doors)) console.log(`${name.padEnd(10)} ${d.open ? `127.0.0.1:${d.port}` : `port ${d.port} is taken (${d.why})`}`);
  console.log(`page       ${page.url}`);
  // The app (app/) holds the other end of this pipe: when it goes, so does this.
  if (o.app) process.stdin.on('end', () => process.exit(0)).resume();
  else if (!o['no-browser']) browse(page.url);
  return client(new URL(page.url).port);
}

const there = client(o.port), up = () => there.state().then(() => true, (e) => { if (e.cause?.code === 'ECONNREFUSED') return false; throw e; });
const orders = {
  async run() {
    if (!rest[0]) throw new Error('run what? knob, dial, embed, rotary, rotary146, rotary21, pager, advance, embed4732, d1mini, uno, a .bin, a .hex, a folder or a .json');
    const what = project(rest[0], { parts: o.part, psram: o.psram, to: o.to });
    const { name, chip } = await (await up() ? there : await stay()).run(what);
    console.log(`${name} runs on a simulated ${chip.toUpperCase()}`);
  },
  turn: () => there.act({ turn: Number(rest[0]) }),
  press: () => there.act({ press: rest[0], ms: rest[1] && Number(rest[1]) }),
  volts: () => there.act({ pin: Number(rest[0]), volts: Number(rest[1]) }),
  touch: () => there.act({ drag: rest.map(Number) }),
  say: () => there.act({ say: rest.join(' '), port: o.uart ? 'uart' : 'usb' }),
  serial: async () => { for (const { who, line } of (await there.state()).lines) console.log(who === 'board' ? line : `${who}: ${line}`); },
  async screen() {
    const png = await there.screen();
    if (!png) throw new Error('nothing on the display');
    writeFileSync(rest[0] ?? 'screen.png', png);
  },
  async trace() {
    const [pins, seconds = 1, to = 'trace.vcd'] = rest;
    await there.act({ trace: 'start', pins });
    await sleep(seconds * 1000);
    await there.act({ trace: 'stop' });
    writeFileSync(to, await there.waves());
  },
  async radio() {
    if (rest.length) await there.tune({ hz: Number(rest[0]), mode: rest[1]?.toUpperCase() });
    const { hz, mode, dbm, ptt } = await there.state();
    console.log(`${hz} Hz ${mode} ${dbm} dBm${ptt ? ' transmitting' : ''}`);
  },
  midi: async () => (await import('./midi.mjs')).controller(...(rest.length ? [rest[0], rest.slice(1)] : [])),
  stop: () => there.stop(),
  async mcp() {
    // An AI's program starts this and expects a silent stdout. A bench of the user's, open already, is the one to work on.
    const at = await up() ? there : client(new URL((await open()).page.url).port);
    (await import('./mcp.mjs')).talk(at);
  },
};
try {
  if (o.help || order === 'help') console.log(HELP);
  else if (!order) await stay();
  else if (!Object.hasOwn(orders, order)) throw new Error(`"${order}"? etere-simulator --help`);
  else await orders[order]();
} catch (e) {
  console.error(e.cause?.code === 'ECONNREFUSED' ? 'No bench is open: start etere-simulator first' : e.message);
  process.exit(1);
}
