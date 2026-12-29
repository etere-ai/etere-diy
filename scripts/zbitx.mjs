#!/usr/bin/env node
// Only the zBitx of simulator/zbitx.mjs, without the bench, for the tests of a program that talks to one.
//   scripts/zbitx.mjs                  on port 8081 of this computer
//   scripts/zbitx.mjs --open           for the whole home network, a phone for one
//   scripts/zbitx.mjs --port 0 --control   any free port; then lines on stdin: `turn 3`, `push`, `set MODE LSB`, `drop`, `freeze`, `quit`
// It writes `port=<n>` first, then every line that comes in, and ON THE AIR when a program puts the transmitter on.
import { createInterface } from 'node:readline';
import { open } from '../simulator/zbitx.mjs';

const args = process.argv.slice(2), has = (name) => args.includes(name);
const { port, radio, drop, freeze } = await open({
  port: has('--port') ? Number(args[args.indexOf('--port') + 1]) : 8081,
  host: has('--open') ? '' : '127.0.0.1',
  log: console.log,
  heard: (line) => console.log(`< ${line}`),
});
console.log(`port=${port}`);

if (has('--control')) {
  const orders = {
    turn: (n) => radio.turn(Number(n)),
    push: () => radio.push(),
    set: (name, ...value) => radio.set(name, value.join(' ')),
    drop,
    freeze,
    quit: () => process.exit(),
  };
  createInterface({ input: process.stdin }).on('line', (line) => {
    const [order, ...rest] = line.split(' ');
    orders[order]?.(...rest);
  }).on('close', () => process.exit());
}
