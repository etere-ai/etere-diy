// Etere.AI as far as a Knob can tell: its socket, its answers (app 3.2), a radio that glides. For the tests.
//   fake-etere.mjs <socket>     writes each request on a line
import http from 'node:http';
import { unlinkSync } from 'node:fs';

const file = process.argv[2];
try { unlinkSync(file); } catch { /* not there */ }
const radio = { power: 'on', mode: 'hf', dialHz: 14074350, emission: 'USB', link: 'online', receiverName: 'Tijarafe \u00b7 Isla de La Palma', signalDBm: -61.4, scan: { running: false } };
http.createServer((q, a) => {
  const url = new URL(q.url, 'http://x');
  const p = Object.fromEntries(url.searchParams);
  const reply = (body) => { a.setHeader('Connection', 'close'); a.end(JSON.stringify(body)); };
  if (!q.headers['x-etere']) { a.statusCode = 403; a.end(); return; }
  if (url.pathname !== '/state') console.log(url.pathname + url.search);
  if (url.pathname === '/tune') setTimeout(() => { radio.dialHz = Math.round(Number(p.khz) * 1000); }, 250);
  if (url.pathname === '/power') radio.power = p.on === '1' ? 'on' : 'off';
  if (url.pathname === '/scan') radio.scan.running = p.do !== 'stop';
  if (url.pathname === '/call') {
    if (p.tool === 'set_mode') radio.emission = p.mode.toUpperCase();
    reply({ ok: true });
    return;
  }
  reply(radio);
}).listen(file, () => console.log('ready'));
