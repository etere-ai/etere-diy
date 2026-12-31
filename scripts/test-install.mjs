// Installing the twin program: one that is not signed by us never gets to Applications, whatever the address says. On a Mac.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createReadStream, existsSync, mkdirSync, mkdtempSync, rmSync, statSync, writeFileSync } from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { install, installed } from '../simulator/server/install.mjs';

test('a program that is not ours is refused', { skip: process.platform !== 'darwin' }, async () => {
  const name = `Etere Test ${process.pid}`, work = mkdtempSync(path.join(os.tmpdir(), 'test-')), inside = path.join(work, 'src', `${name}.app`, 'Contents');
  mkdirSync(path.join(inside, 'MacOS'), { recursive: true });
  writeFileSync(path.join(inside, 'Info.plist'), '<plist version="1.0"><dict><key>CFBundleExecutable</key><string>x</string><key>CFBundleIdentifier</key><string>test.x</string></dict></plist>');
  writeFileSync(path.join(inside, 'MacOS/x'), '#!/bin/sh\n', { mode: 0o755 });
  execFileSync('codesign', ['-s', '-', path.join(work, 'src', `${name}.app`)], { stdio: 'ignore' });
  const image = path.join(work, 'x.dmg');
  execFileSync('hdiutil', ['create', '-quiet', '-srcfolder', path.join(work, 'src'), '-volname', 'x', image]);
  const server = http.createServer((ask, answer) => { if (ask.url !== '/x.dmg') return answer.writeHead(404).end(); answer.writeHead(200, { 'Content-Length': statSync(image).size }); createReadStream(image).pipe(answer); });
  await new Promise((done) => server.listen(0, '127.0.0.1', done));
  const at = `http://127.0.0.1:${server.address().port}`;
  try {
    let far = 0;
    await assert.rejects(install(name, `${at}/x.dmg`, (x) => { far = x; }), /codesign/);
    assert.equal(far, 1);
    await assert.rejects(install(name, `${at}/none`), /404/);
    assert.equal(installed(name), null);
    assert.ok(!existsSync(`/Applications/.${name}.${process.pid}`));
  } finally { server.close(); rmSync(work, { recursive: true, force: true }); }
});
