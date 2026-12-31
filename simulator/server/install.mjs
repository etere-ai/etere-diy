// The two programs of the workshop bring each other: Etere Studio puts this simulator among the applications, the simulator puts Studio.
import { execFile, spawn } from 'node:child_process';
import { accessSync, constants, createWriteStream, existsSync, mkdirSync, mkdtempSync, renameSync, rmSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { Readable, Transform } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { promisify } from 'node:util';

const run = promisify(execFile);
// Signed by us and by nobody else: it is what stands between a changed download and the applications of a person.
const OURS = '=anchor apple generic and certificate leaf[field.1.2.840.113635.100.6.1.13] exists and certificate leaf[subject.OU] = ERAK83QBBM';
const FOLDERS = ['/Applications', path.join(os.homedir(), 'Applications')];

/** Where a program is on this Mac, or null. */
export const installed = (name) => FOLDERS.map((d) => path.join(d, `${name}.app`)).find((a) => existsSync(a)) ?? null;
export const start = (app) => { spawn('/usr/bin/open', [app], { stdio: 'ignore' }); };

/** Downloads the disk image at `url` and puts `name`.app in Applications. `on` hears how far it is, from 0 to 1. Gives where it is. */
export async function install(name, url, on = () => {}) {
  const work = mkdtempSync(path.join(os.tmpdir(), 'etere-')), image = path.join(work, 'image.dmg'), disk = path.join(work, 'disk');
  let open = false;
  try {
    const answer = await fetch(url);
    if (!answer.ok) throw new Error(`${answer.status}`);
    const whole = Number(answer.headers.get('content-length'));
    let had = 0, said = 0;
    await pipeline(Readable.fromWeb(answer.body), new Transform({ transform(piece, _, next) { had += piece.length; if (whole && had / whole - said > .01) on(said = had / whole); next(null, piece); } }), createWriteStream(image));
    if (whole && had !== whole) throw new Error('short');
    await run('/usr/bin/hdiutil', ['attach', image, '-nobrowse', '-readonly', '-mountpoint', disk]);
    open = true;
    const app = path.join(disk, `${name}.app`);
    await run('/usr/bin/codesign', ['--verify', '--strict', '--deep', '-R', OURS, app]);
    let folder = FOLDERS[0];
    try { accessSync(folder, constants.W_OK); } catch { [, folder] = FOLDERS; mkdirSync(folder, { recursive: true }); }
    // Whole or not at all: copied beside its place, then given its name.
    const to = path.join(folder, `${name}.app`), part = path.join(folder, `.${name}.${process.pid}`);
    try {
      await run('/usr/bin/ditto', [app, part]);
      if (existsSync(to)) throw new Error(`${name} is there already`);
      renameSync(part, to);
    } finally { rmSync(part, { recursive: true, force: true }); }
    return to;
  } finally {
    if (open) await run('/usr/bin/hdiutil', ['detach', disk, '-force']).catch(() => {});
    rmSync(work, { recursive: true, force: true });
  }
}
