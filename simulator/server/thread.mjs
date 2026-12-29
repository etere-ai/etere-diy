// engine/worker.js is written for a browser's worker: here it gets the two names it knows in a thread of Node.
import { parentPort } from 'node:worker_threads';

globalThis.onmessage = null;
globalThis.postMessage = (message, move) => parentPort.postMessage(message, move);
await import('../engine/worker.js');
parentPort.on('message', (data) => globalThis.onmessage({ data }));
