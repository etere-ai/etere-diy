// The section for who writes firmware: from a build folder to a board on the bench, by hand or by an AI.
import { t } from './hardware/tongue.mjs';

const make = (tag, props = {}, ...inside) => { const e = Object.assign(document.createElement(tag), props); e.append(...inside); return e; };

function code(text) {
  const copy = make('button', { type: 'button' }, t('Copy'));
  copy.onclick = async () => { await navigator.clipboard.writeText(text); copy.textContent = t('Copied'); setTimeout(() => { copy.textContent = t('Copy'); }, 1500); };
  return make('pre', {}, copy, text);
}
const quoted = (word) => (/^[\w./@:-]+$/.test(word) ? word : `'${word}'`);

const BOARD = `{
  "name": "My VFO",
  "firmware": ".pio/build/esp32s3",
  "devices": ["12:11:10:9:st7789", "0:0x76:bme280"],
  "encoder": [4, 5],
  "push": 6,
  "keys": [{ "name": "MODE", "pin": 7 }],
  "to": "localhost:4532"
}`;

/** `yours()`: goes to the board of a firmware of yours. */
export async function develop(root, yours) {
  const { version, command } = await fetch('about').then((r) => r.json());
  const run = command.map(quoted).join(' ');
  const go = make('button', { type: 'button', className: 'go', onclick: yours }, t('Load a .bin'));
  const rows = (...all) => make('table', {}, ...all.map(([a, b]) => make('tr', {}, make('th', { scope: 'row' }, a), make('td', {}, b))));
  root.replaceChildren(
    make('section', {}, make('h2', {}, t('Your firmware')),
      make('p', {}, t('The binary you would flash, unchanged: Arduino, PlatformIO and ESP-IDF. Give the folder of the build, or one merged .bin.')), go,
      code([`${run} run .pio/build/esp32s3`, `${run} turn 3`, `${run} serial`, `${run} screen display.png`, `${run} trace 4,5 2 encoder.vcd`].join('\n')),
      make('h3', {}, t('A board of your own')), make('p', {}, t('Describe it in a .json beside the firmware, then run that file.')), code(BOARD)),
    make('section', {}, make('h2', {}, t('Your AI')),
      make('p', {}, t('Claude Code, Codex, Gemini and any program that speaks MCP can build a firmware, run it here, look at the display, turn the knob and read the serial port.')),
      make('h3', {}, 'Claude Code'), code(`claude mcp add etere-simulator -- ${run} mcp`),
      make('h3', {}, 'Codex'), code(`codex mcp add etere-simulator -- ${run} mcp`),
      make('h3', {}, 'Gemini'), code(`gemini mcp add etere-simulator ${run} mcp`),
      make('h3', {}, t('Any other')), code(JSON.stringify({ mcpServers: { 'etere-simulator': { command: command[0], args: [...command.slice(1), 'mcp'] } } }, null, 2)),
      make('p', {}, t('An AI without MCP can use the commands on the left.'))),
    make('section', {}, make('h2', {}, t('What is simulated')), rows(
      [t('Processors'), t('ESP32, ESP32-S3, ESP32-C3 and ESP32-C6, instruction by instruction, from their own boot ROM. ESP8266, with its ROM written again. Arduino Uno')],
      [t('Displays'), t('ST7789, ILI9341, GC9A01, ST77961, ST7796, ST7735, ILI9486, ILI9488 and SSD1351 on SPI, and the ST7701 on RGB, on the ESP32-S3. SSD1306 and ILI9341 on the ESP8266 and the Uno')],
      [t('Sensors'), t('BMP280, BME280 and others on I2C; WS2812 LEDs. ESP32-S3 only')],
      [t('Pins'), t('Buttons, encoders, and a logic analyser that writes VCD for PulseView and GTKWave')],
      [t('Radios'), t('Hamlib rigctld, Kenwood TS-2000 CAT, rtl_tcp, Airspy HF+ Discovery and Mini on SPY Server, and HF Signals zBitx, each on its port')])),
    make('section', {}, make('h2', {}, t('What is not')), rows(
      [t('Radio waves'), t('Nothing is transmitted or received. The stations are made here')],
      [t('Analogue parts'), t('No voltages, no noise, no antenna: a circuit still has to be measured')],
      [t('Wi-Fi and Bluetooth'), t('Not available on this bench')],
      [t('Version'), t('{version}, open source. Pictures are renderings', { version })])));
}
