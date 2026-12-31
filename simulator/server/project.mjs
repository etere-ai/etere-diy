// What to put in a board: one of our builds, a firmware as Arduino, ESP-IDF or PlatformIO leave it, or a board described in a file.
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import path from 'node:path';
import { is8266, look } from '../chip.mjs';
import { BUILDS } from './board.mjs';

const whole = (b) => b.buffer.slice(b.byteOffset, b.byteOffset + b.length);

/** Pieces of a flash, as [address, file], in one image from address 0. */
function join(pieces) {
  const files = pieces.map(([at, file]) => [Number(at), readFileSync(file)]);
  const image = Buffer.alloc(Math.max(...files.map(([at, b]) => at + b.length)), 0xff);
  for (const [at, b] of files) b.copy(image, at);
  return whole(image);
}

/** The whole flash out of `place`: a merged .bin, or the folder a build leaves its pieces in. */
export function flash(place) {
  if (!existsSync(place)) throw new Error(`${place} is not there`);
  if (statSync(place).isFile()) {
    const image = whole(readFileSync(place));
    try { look(image); return image; } catch (e) {
      // Only the application: its bootloader and partitions are usually beside it.
      if (e.message !== 'app') throw e;
      try { return flash(path.dirname(place)); } catch { throw e; }
    }
  }
  const at = (name) => path.join(place, name), files = readdirSync(place);
  if (files.includes('flasher_args.json')) return join(Object.entries(JSON.parse(readFileSync(at('flasher_args.json'), 'utf8')).flash_files).map(([a, f]) => [a, at(f)])); // ESP-IDF
  const merged = files.find((f) => f.endsWith('.merged.bin'));
  if (merged) return whole(readFileSync(at(merged))); // Arduino
  const hex = files.find((f) => f === 'firmware.hex' || f.endsWith('.ino.hex'));
  if (hex) return whole(readFileSync(at(hex))); // an Uno
  const [boot, parts] = ['bootloader.bin', 'partitions.bin'].map((end) => files.find((f) => f.endsWith(end)));
  const app = files.find((f) => f === 'firmware.bin') ?? files.find((f) => f.endsWith('.ino.bin'));
  if (app && !boot) {
    // An ESP8266 has it all in one file, whichever tool built it.
    const image = whole(readFileSync(at(app)));
    if (is8266(image)) return image;
  }
  if (!boot || !parts || !app) throw new Error(`no firmware in ${place}: give the merged .bin, or the folder with bootloader.bin, partitions.bin and firmware.bin`);
  // The second stage of an ESP32 is at 0x1000, of the later chips at 0: its header names the chip.
  return join([[readFileSync(at(boot)).readUInt16LE(12) === 0 ? 0x1000 : 0, at(boot)], [0x8000, at(parts)], [0x10000, at(app)]]);
}

/** `what`: the key of a build, a .json that describes a board, a .bin or a folder. Gives { spec, image, photo }; with no image it is ours. */
export function project(what, { parts = [], psram, to } = {}) {
  if (BUILDS[what]) return { spec: { ...BUILDS[what], build: what, to: BUILDS[what].firmware ? undefined : to ?? 'bench' } };
  if (!what.endsWith('.json')) return { spec: { name: path.basename(path.resolve(what)), devices: parts, psram, turned: 0, keys: [], to }, image: flash(what) };
  const { firmware, photo, ...spec } = JSON.parse(readFileSync(what, 'utf8')), near = (f) => path.resolve(path.dirname(what), f);
  if (!firmware) throw new Error(`${what} does not say "firmware"`);
  return {
    spec: { name: path.basename(what, '.json'), turned: 0, keys: [], psram, ...spec, devices: [...(spec.devices ?? []), ...parts], ...(to ? { to } : {}) },
    image: flash(near(firmware)), photo: photo && readFileSync(near(photo)),
  };
}
