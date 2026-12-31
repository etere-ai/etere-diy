// The bench as tools for an AI: the Model Context Protocol on stdin and stdout, one JSON message a line.
import { readFileSync } from 'node:fs';
import { createInterface } from 'node:readline';
import { setTimeout as sleep } from 'node:timers/promises';
import { BUILDS } from './board.mjs';
import { project } from './project.mjs';

const VERSION = JSON.parse(readFileSync(new URL('../../package.json', import.meta.url), 'utf8')).version;
const INSTRUCTIONS = `A bench for ESP32, ESP8266 and Arduino Uno firmware and for radio programs. Nothing here is real and nothing transmits.
Work on a firmware in a loop: build it, run_board, read_serial, look at the display, turn_knob, press_key or touch_display, look again.
The person sees the same board on the page of the simulator while you work on it. There is one board at a time.
The simulated transceiver answers on Hamlib's rigctld port and the others that state lists; three receivers (rtl_tcp, and an Airspy HF+ Discovery and an Airspy Mini behind SPY Servers) hear the stations.`;

const text = { type: 'string' }, whole = { type: 'integer' }, list = { type: 'array', items: text };
const shape = (properties = {}, ...required) => ({ type: 'object', properties, required, additionalProperties: false });
const say = (x) => ({ content: [{ type: 'text', text: typeof x === 'string' ? x : JSON.stringify(x, null, 1) }] });

const tools = (at) => ({
  state: ['What is on the bench: the board, its speed, the simulated radio and the ports programs reach it on.', shape(),
    async () => { const { lines, ...state } = await at.state(); return say(state); }],
  run_board: [`Starts a board, in place of the one there. "what" is one of ours (${Object.keys(BUILDS).join(', ')}), or the absolute path of a merged .bin, of the folder where Arduino, ESP-IDF or PlatformIO built, or of a .json that describes a board. ESP32, S3, C3, C6, ESP8266 and Arduino Uno (.hex); parts only on the S3, and one display on the ESP8266 and the Uno.`,
    shape({ what: text, parts: { ...list, description: 'Parts wired to it: SCLK:MOSI:CS:DC:ili9341 (st7789, gc9a01, st7735, ssd1351...), BUS:ADDRESS:MODEL for I2C, as 0:0x76:bme280. On the ESP8266 14:13:CS:DC:ili9341 or SDA:SCL:ADDRESS:ssd1306, as 4:5:0x3c:ssd1306; on the Uno 13:11:CS:DC:ili9341 or 0:ADDRESS:ssd1306' },
      psram: { type: 'boolean' }, to: { ...text, description: 'Where its USB cable ends, for a board that speaks the Etere protocol: "etere" for the Etere.AI open on this Mac, or host:port of a rigctld' } }, 'what'),
    async ({ what, parts, psram, to }) => { const { name, chip, keys, encoder, touch } = await at.run(project(what, { parts, psram, to })); return say({ running: name, chip, knob: Boolean(encoder), touch: Boolean(touch), keys: (keys ?? []).map((k) => k.name) }); }],
  stop_board: ['Takes the board off the bench.', shape(), async () => { await at.stop(); return say('Stopped.'); }],
  look: ['The display of the board, as a picture.', shape(),
    async () => { const png = await at.screen(); return png ? { content: [{ type: 'image', data: png.toString('base64'), mimeType: 'image/png' }] } : say('Nothing on the display: this board has none, or its firmware has not drawn yet.'); }],
  turn_knob: ['Turns the knob: clicks to the right, or to the left below zero.', shape({ clicks: whole }, 'clicks'), async ({ clicks }) => { await at.act({ turn: clicks }); return say('Turned.'); }],
  press_key: ['Presses a key by its name, "knob" for the knob, or a pin by its number, which goes to ground for that long.', shape({ key: text, ms: whole }, 'key'),
    async ({ key, ms }) => { await at.act({ press: key, ms }); return say('Pressed.'); }],
  touch_display: ['Taps the display of a board that feels it, in the dots of the picture that look gives. With to_x and to_y the finger goes there before it lets go.', shape({ x: whole, y: whole, to_x: whole, to_y: whole, ms: whole }, 'x', 'y'),
    async ({ x, y, to_x = x, to_y = y, ms }) => { await at.act({ drag: [x, y, to_x, to_y], ms }); return say('Touched.'); }],
  set_pin: ['Holds an input pin high or low.', shape({ pin: whole, high: { type: 'boolean' } }, 'pin', 'high'), async (x) => { await at.act(x); return say('Set.'); }],
  set_volts: ['Puts a voltage on an analogue pin: 17 is A0 of an ESP8266 (0 to 3.3 V), 14 to 19 are A0 to A5 of an Arduino Uno (0 to 5 V). Not on an ESP32.', shape({ pin: whole, volts: { type: 'number' } }, 'pin', 'volts'), async (x) => { await at.act(x); return say('Set.'); }],
  send_serial: ['Sends a line to the board.', shape({ line: text, port: { type: 'string', enum: ['usb', 'uart'] } }, 'line'), async ({ line, port }) => { await at.act({ say: line, port }); return say('Sent.'); }],
  read_serial: ['The last lines the board wrote. With "wait_for" it waits up to "seconds" (10) for a line that contains it.', shape({ wait_for: text, seconds: whole }),
    async ({ wait_for: wanted, seconds = 10 }) => {
      const until = Date.now() + Math.min(60, seconds) * 1000;
      for (;;) {
        const { lines } = await at.state(), found = !wanted || lines.some((l) => l.line.includes(wanted));
        if (found || Date.now() > until) return say(`${found ? '' : `"${wanted}" never came.\n`}${lines.slice(-100).map((l) => `${l.who}: ${l.line}`).join('\n') || 'Nothing yet.'}`);
        await sleep(200);
      }
    }],
  trace_pins: ['A logic analyser: records the levels of some pins for a while, in the time of the chip. Gives a VCD.', shape({ pins: { ...text, description: 'as 4,5,6' }, seconds: { type: 'number' } }, 'pins'),
    async ({ pins, seconds = 1 }) => {
      await at.act({ trace: 'start', pins });
      await sleep(Math.min(30, seconds) * 1000);
      await at.act({ trace: 'stop' });
      const vcd = await at.waves();
      return say(vcd.length > 40_000 ? `${vcd.slice(0, 40_000)}\n... cut: ${vcd.length} characters in all. Record fewer pins or less time.` : vcd);
    }],
  tune_radio: ['Puts the simulated transceiver on a frequency and a mode.', shape({ hz: whole, mode: { type: 'string', enum: ['USB', 'LSB', 'CW', 'AM', 'SAM', 'FM'] } }), async (x) => { await at.tune(x); return say('Tuned.'); }],
  stations: ['The stations there are to hear on the simulated bands.', shape(), async () => say(await at.stations())],
});

/** `at`: client() of client.mjs. */
export function talk(at) {
  const mine = tools(at), send = (x) => process.stdout.write(`${JSON.stringify({ jsonrpc: '2.0', ...x })}\n`);
  const answers = {
    initialize: ({ protocolVersion = '2025-06-18' } = {}) => ({ protocolVersion, capabilities: { tools: {} }, serverInfo: { name: 'etere-simulator', version: VERSION }, instructions: INSTRUCTIONS }),
    ping: () => ({}),
    'tools/list': () => ({ tools: Object.entries(mine).map(([name, [description, inputSchema]]) => ({ name, description, inputSchema })) }),
    'tools/call': async ({ name, arguments: given = {} }) => {
      if (!Object.hasOwn(mine, name)) return { ...say(`no tool "${name}"`), isError: true };
      return mine[name][2](given).catch((e) => ({ ...say(e.message), isError: true }));
    },
  };
  createInterface({ input: process.stdin }).on('line', async (line) => {
    let m;
    try { m = JSON.parse(line); } catch { return send({ id: null, error: { code: -32700, message: 'not JSON' } }); }
    if (m.id === undefined) return;
    if (!Object.hasOwn(answers, m.method)) return send({ id: m.id, error: { code: -32601, message: `no method ${m.method}` } });
    send({ id: m.id, result: await answers[m.method](m.params) });
  }).on('close', () => process.exit(0));
}
