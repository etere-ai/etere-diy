// A MIDI controller with knobs and keys, made up: other programs on this Mac see it as one plugged in. Node has no MIDI and this
// package has no packages, so macOS's own scripting talks to Core MIDI.
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createInterface } from 'node:readline';
import { setTimeout as sleep } from 'node:timers/promises';

/** The names the CTR2 controllers by Lynovation have on the USB port; over Bluetooth they are all CTR2_ and a number. */
export const NAMES = { 'ctr2-midi': 'XIAO_ESP32-S3', 'ctr2-dial': 'M5STACK_DIAL', 'ctr2-max': 'ESP32S3_DEV', 'ctr2-bluetooth': 'CTR2_1234' };

const ORDERS = `turn KNOB CLICKS    an endless knob that says its speed around 64: 65 and 63 are one click
step KNOB CLICKS    an endless knob that says 1 for a click up and 126 for one down
set KNOB VALUE      a knob with two ends, 0 to 127
notes KNOB CLICKS   a CTR2 dial of the Buttons type, 100 to 117: a note for each click, 60 and 61 for dial 100
press KEY [MS]      a note on and, after that long, its note off
down KEY, up KEY    one half of it
wait MS`;

const within = (word, low, high) => {
  const n = Number(word);
  if (!/^-?\d+$/.test(word ?? '') || n < low || n > high) throw new Error(`${word ?? 'nothing'}: a number from ${low} to ${high}`);
  return n;
};

/** What an order sends, in order: three MIDI bytes, or a number of milliseconds to wait. Always on channel 1. */
export function strokes(order) {
  const [verb, a, b] = order.trim().split(/\s+/), key = () => within(a, 0, 127);
  const clicks = (one) => { const n = within(b, -1000, 1000); return Array(Math.abs(n)).fill().flatMap(() => [[0xb0, key(), one(n > 0)], 20]); };
  switch (verb) {
    case 'turn': return clicks((up) => up ? 65 : 63);
    case 'step': return clicks((up) => up ? 1 : 126);
    case 'set': return [[0xb0, key(), within(b, 0, 127)]];
    case 'notes': {
      const left = 60 + 2 * (within(a, 100, 117) - 100), n = within(b, -1000, 1000), note = n > 0 ? left + 1 : left;
      return Array(Math.abs(n)).fill().flatMap(() => [[0x90, note, 127], [0x80, note, 0], 20]);
    }
    case 'press': return [[0x90, key(), 127], within(b ?? '60', 0, 60_000), [0x80, key(), 0]];
    case 'down': return [[0x90, key(), 127]];
    case 'up': return [[0x80, key(), 0]];
    case 'wait': return [within(a, 0, 60_000)];
    default: throw new Error(`"${verb}"?\n${ORDERS}`);
  }
}

// Reads three bytes in hexadecimal a line. The packet list is Core MIDI's: how many, when, how long, the bytes.
const PORT = `
ObjC.import('Foundation'); ObjC.import('CoreMIDI');
ObjC.bindFunction('MIDIClientCreate', ['int', ['id', 'void *', 'void *', 'unsigned int *']]);
ObjC.bindFunction('MIDISourceCreate', ['int', ['unsigned int', 'id', 'unsigned int *']]);
ObjC.bindFunction('MIDIReceived', ['int', ['unsigned int', 'void *']]);
function run([name]) {
  const client = Ref(), source = Ref(), tell = (s) => $.NSFileHandle.fileHandleWithStandardOutput.writeData($(s + '\\n').dataUsingEncoding(4));
  if ($.MIDIClientCreate($('etere-simulator'), null, null, client) || $.MIDISourceCreate(client[0], $(name), source)) return tell('no');
  tell('ready');
  const input = $.NSFileHandle.fileHandleWithStandardInput;
  let rest = '';
  for (;;) {
    const data = input.availableData;
    if (Number(data.length) === 0) return; // It comes as text, and '0' is true.
    const lines = (rest + $.NSString.alloc.initWithDataEncoding(data, 4).js).split('\\n');
    rest = lines.pop();
    for (const line of lines) {
      const bytes = [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 0].concat(line.match(/../g).map((h) => parseInt(h, 16)));
      const hex = bytes.map((b) => String.fromCharCode(b)).join('');
      const list = $.NSMutableData.dataWithData($(hex).dataUsingEncoding(5));
      $.MIDIReceived(source[0], list.bytes);
      tell('sent');
    }
  }
}`;

/** Plugs one in. `send` takes an order; `close` pulls it out. */
export async function plug(name) {
  if (process.platform !== 'darwin') throw new Error('the MIDI controller works on a Mac only');
  const port = spawn('/usr/bin/osascript', ['-l', 'JavaScript', '-e', PORT, name], { stdio: ['pipe', 'pipe', 'inherit'] });
  const said = createInterface({ input: port.stdout })[Symbol.asyncIterator]();
  if ((await said.next()).value !== 'ready') throw new Error('Core MIDI does not answer');
  return {
    async send(order) {
      for (const s of strokes(order)) {
        if (typeof s === 'number') { await sleep(s); continue; }
        port.stdin.write(`${Buffer.from(s).toString('hex')}\n`);
        if ((await said.next()).value !== 'sent') throw new Error('the MIDI port has closed');
      }
    },
    async close() { const gone = once(port, 'exit'); port.stdin.end(); await gone; },
  };
}

/** The command: the orders given with it, or those typed, until the end of the input. */
export async function controller(model = 'ctr2-dial', orders = []) {
  orders.forEach(strokes); // A mistake is told before anything moves.
  const name = NAMES[model] ?? model, there = await plug(name);
  console.log(`${name} is plugged in, as a MIDI controller`);
  // Programs take a moment to notice it.
  await sleep(1500);
  if (orders.length) for (const o of orders) await there.send(o);
  else {
    if (process.stdin.isTTY) console.log(`${ORDERS}\nCtrl-D pulls it out.`);
    for await (const line of createInterface({ input: process.stdin })) {
      if (line.trim()) await there.send(line).catch((e) => console.error(e.message));
    }
  }
  await sleep(200);
  await there.close();
}
