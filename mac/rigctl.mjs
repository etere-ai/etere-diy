// Any radio that Hamlib knows, in Etere.AI's place: rigctld's answers in the words the builds understand (docs/protocol.md).
import net from 'node:net';

const FROM = { PKTUSB: 'usb', PKTLSB: 'lsb', RTTY: 'lsb', RTTYR: 'usb', CWR: 'cw', AMS: 'sam', WFM: 'fm', PKTFM: 'fm', FMN: 'fm' };
const TO = { usb: 'USB', lsb: 'LSB', cw: 'CW', am: 'AM', sam: 'AMS', fm: 'FM' };

/** `place`: host:port. What comes back is asked as Etere.AI's socket is: ask(route, params). */
export function rigctld(place) {
  const [host, port = '4532'] = place.split(/:(?=\d+$)/);
  let line = null, queue = Promise.resolve(), about;

  function connect() {
    if (line) return line;
    const socket = net.connect({ host, port: Number(port) });
    const mine = { socket, text: '', then: null, failed: null };
    const over = (e) => { if (line === mine) line = null; mine.failed?.(e ?? new Error('rigctld closed the connection')); };
    socket.setTimeout(4000, () => { if (mine.failed) socket.destroy(new Error('timeout')); });
    socket.on('data', (bytes) => {
      mine.text += bytes;
      const end = mine.text.match(/^RPRT (-?\d+)\r?\n/m);
      if (!end) return;
      const answer = mine.text.slice(0, end.index);
      mine.text = '';
      if (end[1] === '0') mine.then?.(answer); else mine.failed?.(new Error(`rigctld says ${end[1]}`));
    });
    socket.on('error', over).on('close', () => over());
    return line = mine;
  }
  /** One question at a time: the answers carry no name to tell them apart. */
  const order = (text) => queue = queue.catch(() => {}).then(() => new Promise((done, failed) => {
    const mine = connect();
    mine.then = (x) => { mine.failed = null; done(x); };
    mine.failed = (e) => { mine.failed = null; failed(e); };
    mine.socket.write(`+\\${text}\n`);
  }));
  const value = (answer, name) => answer.match(new RegExp(`^${name}: *(.*)$`, 'm'))?.[1].trim();

  return async (route, params = {}) => {
    if (route === '/state') {
      // Its name, where it has one to give.
      about ??= await order('get_info').then((a) => value(a, 'Info'), () => null).then((name) => (name && name !== 'None' ? name : `rigctld ${place}`));
      const hz = Math.round(Number(value(await order('get_freq'), 'Frequency')));
      const mode = value(await order('get_mode'), 'Mode') ?? '';
      // Not every radio has a meter, nor a switch.
      const meter = await order('get_level STRENGTH').catch(() => '');
      const on = await order('get_powerstat').then((a) => value(a, 'Power Status') !== '0', () => true);
      const strength = meter.match(/^-?\d+$/m)?.[0];
      return { mode: 'hf', emission: FROM[mode] ?? mode.toLowerCase(), dialHz: hz, signalDBm: strength === undefined ? undefined : Number(strength) - 73,
        power: on ? 'on' : 'off', link: 'online', receiverName: about };
    }
    if (route === '/tune') { await order(`set_freq ${Math.round(params.khz * 1000)}`); return { ok: true }; }
    if (route === '/power') { await order(`set_powerstat ${params.on}`); return { ok: true }; }
    if (params.tool === 'set_mode') { await order(`set_mode ${TO[params.mode]} -1`); return { ok: true }; }
    return { ok: false, message: 'a radio behind rigctld has no such key' };
  };
}
