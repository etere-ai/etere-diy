// Writes the window of the simulator and the menus of its Mac app in the other languages, with Claude Sonnet: simulator/languages/<code>.json and
// app/<code>.lproj. Only what is new or has changed is asked for, and every block is kept as it comes.   node scripts/languages.mjs [--check] [code ...]
import { execFile } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { LANGUAGES } from '../simulator/hardware/tongue.mjs';
import { STATIONS } from '../simulator/air.mjs';
import words from '../simulator/words.mjs';

const at = (path) => new URL(`../${path}`, import.meta.url), read = (path) => readFileSync(at(path), 'utf8'), json = (path) => JSON.parse(read(path));
const MOST_TOKENS = 500_000, BLOCK = 45, AT_ONCE = 5;

const leaves = (x) => (typeof x === 'string' ? [x] : Object.values(x).flatMap(leaves));
const plain = (x) => x.replace(/\\(['"])/g, '$1');
const inCode = (path) => [...read(path).matchAll(/\bt\((?:'((?:[^'\\]|\\.)*)'|"([^"]*)")/g)].map(([, a, b]) => plain(a ?? b));
const window_ = [...new Set([
  ...[...read('simulator/index.html').matchAll(/data-t>([^<]+)</g)].map(([, x]) => x), ...inCode('simulator/index.html'),
  ...leaves(words), ...['develop', 'news', 'hardware/room'].flatMap((f) => inCode(`simulator/${f}.mjs`)),
  ...[...read('simulator/hardware/viewer.mjs').split('export const PARTS = {')[1].split('\n};')[0].matchAll(/: \['([^']+)', '([^']+)'\]/g)].flatMap(([, a, b]) => [a, b]),
  ...Object.values(json('simulator/hardware/boards.json')).flatMap((b) => b.parts.map((p) => p.part)),
  ...STATIONS.map((s) => s.name), ...json('simulator/news.json').flatMap((v) => v.lines),
])].filter((x) => /[a-z]{3}/.test(x));
// The keys of the Mac app are in the Italian file, which is the one written by hand.
const LINE = /^("(?:[^"\\]|\\.)*") = ("(?:[^"\\]|\\.)*");$/gm;
const strings = (path) => { try { return Object.fromEntries([...read(path).matchAll(LINE)].map(([, k, v]) => [JSON.parse(k), JSON.parse(v)])); } catch { return {}; } };
const app = Object.keys(strings('app/it.lproj/Localizable.strings')), plist = strings('app/en.lproj/InfoPlist.strings');

const holes = (x) => (x.match(/\{\w+\}|%@/g) ?? []).sort().join();
const good = (english, x) => typeof x === 'string' && x.trim() && holes(x) === holes(english) && !/[\u2013\u2014]/.test(x);
const files = (code) => ({
  window: { path: `simulator/languages/${code}.json`, all: window_, said: (() => { try { return json(`simulator/languages/${code}.json`); } catch { return {}; } })(), write: (x) => `${JSON.stringify(x, null, 1)}\n` },
  app: { path: `app/${code}.lproj/Localizable.strings`, all: app, said: strings(`app/${code}.lproj/Localizable.strings`), write: (x) => Object.entries(x).map(([k, v]) => `${JSON.stringify(k)} = ${JSON.stringify(v)};\n`).join('') },
  plist: { path: `app/${code}.lproj/InfoPlist.strings`, all: Object.values(plist), said: Object.fromEntries(Object.entries(strings(`app/${code}.lproj/InfoPlist.strings`)).map(([k, v]) => [plist[k], v])), write: (x) => Object.entries(plist).map(([k, v]) => `${JSON.stringify(k)} = ${JSON.stringify(x[v])};\n`).join('') },
});
const missing = ({ all, said }) => all.filter((x) => !good(x, said[x]));

const name = new Intl.DisplayNames(['en'], { type: 'language' });
let spent = 0;
const claude = (prompt) => new Promise((resolve, reject) => {
  const child = execFile('claude', ['-p', '--model', 'claude-sonnet-5-6', '--output-format', 'json', '--tools', '', '--strict-mcp-config', '--setting-sources', ''],
    { cwd: tmpdir(), maxBuffer: 1 << 26, timeout: 400_000, env: { ...process.env, MAX_THINKING_TOKENS: '0' } }, (e, out) => (e ? reject(new Error(e.message.slice(0, 200))) : resolve(JSON.parse(out))));
  child.stdin.end(prompt);
});
async function ask(code, list, said) {
  const answer = await claude(`Translate the values of this JSON object from English into ${name.of(code)}. They are the interface of Etere Hardware Simulator, a program for Mac that runs the real firmware of ESP32, ESP8266 and Arduino Uno boards without the board, with simulated radios, for makers and radio amateurs.
Rules: natural, plain ${name.of(code)}, short where the English is short: many are buttons, tabs and labels. Use the words makers and radio amateurs use. "Board" is a circuit board, "key" a push button, "bench" a workbench, "ring" the ring of a rotary knob, "Connect" a tab. Menu entries as macOS writes them in ${name.of(code)}. Keep every {placeholder}, %@, file name, path, chip, model, bus and product name as written (Etere.AI, Etere Studio, Etere Hardware Simulator, rigctld, Hamlib, CAT, MCP, GPIO, USB, SPI, I2C, VCD, PSRAM, BOOT, RESET, FT8). Where a value starts with a few words in capitals and a colon, so does yours, with an ordinary colon. Never use the characters U+2013 or U+2014.
${Object.values(said).length ? `Already in the program, for the terms and the form of address:\n${Object.values(said).slice(0, 25).join('\n')}\n` : ''}Reply with a JSON object with the same keys and the translated values, nothing else.
${JSON.stringify(Object.fromEntries(list.entries()))}`);
  spent += answer.usage?.output_tokens ?? 0;
  return JSON.parse(answer.result.slice(answer.result.indexOf('{'), answer.result.lastIndexOf('}') + 1));
}

const [check, codes] = [process.argv.includes('--check'), process.argv.slice(2).filter((x) => x !== '--check')];
let left = 0;
async function language(code) {
  for (const f of Object.values(files(code))) {
    for (let go = 0; go < 3 && !check && missing(f).length; go++) {
      const list = missing(f);
      for (let i = 0; i < list.length && spent < MOST_TOKENS; i += BLOCK) {
        const block = list.slice(i, i + BLOCK), got = await ask(code, block, f.said).catch((e) => { console.error(code, e.message); return {}; });
        block.forEach((x, n) => { if (good(x, got[n])) f.said[x] = got[n].trim(); });
        mkdirSync(new URL('.', at(f.path)), { recursive: true });
        // In the order of the program, without what it no longer says.
        writeFileSync(at(f.path), f.write(Object.fromEntries(f.all.filter((x) => f.said[x]).map((x) => [x, f.said[x]]))));
      }
    }
    const still = missing(f);
    left += still.length;
    if (still.length) console.error(`${f.path}: ${still.length} missing, as "${still[0].slice(0, 60)}"`);
  }
  if (!check) console.log(`${code}, ${spent} tokens so far`);
}
const queue = codes.length ? codes : [...LANGUAGES];
await Promise.all(Array.from({ length: check ? 1 : AT_ONCE }, async () => { while (queue.length) await language(queue.shift()); }));
if (left) process.exit(1);
console.log(`languages: ${window_.length} sentences of the window and ${app.length + 1} of the app in ${LANGUAGES.length} languages`);
