// For the command line and the tools of an AI: the addresses of serve.mjs as calls.

/** The bench that is open on this computer. */
export function client(port) {
  const ask = async (method, where, body) => {
    const answer = await fetch(`http://127.0.0.1:${port}${where}`, { method, body, headers: { 'X-Etere': '1' } });
    if (!answer.ok) throw new Error(await answer.text() || `${where}: ${answer.status}`);
    return answer;
  };
  return {
    state: () => ask('GET', '/state?now').then((r) => r.json()),
    stations: () => ask('GET', '/stations').then((r) => r.json()),
    tune: (x) => ask('POST', '/state', JSON.stringify(x)),
    act: (x) => ask('POST', '/board/do', JSON.stringify(x)),
    waves: () => ask('GET', '/board/trace.vcd').then((r) => r.text()),
    stop: () => ask('POST', '/board/stop'),
    screen: () => ask('GET', '/board/screen.png').then(async (r) => Buffer.from(await r.arrayBuffer()), () => null),
    async run({ spec, image, photo }) {
      if (photo) await ask('POST', '/board/photo', photo);
      return (await ask('POST', `/board?spec=${encodeURIComponent(JSON.stringify({ ...spec, photo: Boolean(photo) }))}`, image)).json();
    },
  };
}
