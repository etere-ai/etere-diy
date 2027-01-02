// What the viewer says of every board, simulator/hardware/boards.json: the pins of boards.json for the ready-made ones, the nets of circuit.json for those wired by hand.
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
const here = (path) => new URL(path, import.meta.url);
const ready = JSON.parse(readFileSync(here('boards.json'))), out = {};
// The D1 mini prints names of its own: a program may ask for either.
const mini = JSON.parse(readFileSync(here('common/modules.json')))['d1-mini'], gpio = Object.fromEntries([...mini.left, ...mini.right].map((p) => [p.id, p.gpio]));
for (const key of ['knob', 'dial', 'd1mini', 'uno']) {
  const { title, parts, nets } = JSON.parse(readFileSync(here(`${key}/circuit.json`)));
  out[key] = { title, solder: true, bare: true, parts: Object.entries(parts).filter(([ref]) => ref !== 'U1').map(([ref, { label }]) => ({
    part: label, used: true,
    pins: nets.flatMap(({ colour, pins }) => pins.filter((p) => p.startsWith(`${ref}.`)).map((p) => {
      const to = pins.find((q) => q.startsWith('U1.'))?.split('.')[1];
      return [p.split('.')[1].replace('PLUS', '+'), to ? to.replace('GPIO', '') + (key === 'd1mini' && gpio[to] !== undefined ? `, GPIO ${gpio[to]}` : '') : pins.find((q) => q !== p).replace('.', ' '), colour];
    })),
  })) };
}
for (const [key, { title, looks, source, left, right }] of Object.entries(ready)) {
  out[key] = { title, looks, source, bare: ['embed', 'advance', 'rotary'].includes(looks ?? key), parts: [...left, ...right].sort((a, b) => !!b.used - !!a.used).map(({ part, bus, used, pins }) => ({ part, bus, used: !!used, pins: (pins ?? []).map(([name, to]) => [String(name), to === undefined || to === null ? '' : String(to)]) })) };
}
mkdirSync(here('../simulator/hardware/wiring/'), { recursive: true });
for (const key of Object.keys(out)) copyFileSync(here(`${key}/wiring.svg`), here(`../simulator/hardware/wiring/${key}.svg`));
writeFileSync(here('../simulator/hardware/boards.json'), JSON.stringify(out, null, 1) + '\n');
