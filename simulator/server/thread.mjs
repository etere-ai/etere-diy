// The workers of engine/ are written for a browser: here they get the two names they know in a thread of Node.
import { parentPort, workerData } from 'node:worker_threads';

globalThis.onmessage = null;
globalThis.postMessage = (message, move) => parentPort.postMessage(message, move);
await import(workerData);
parentPort.on('message', (data) => globalThis.onmessage({ data }));
