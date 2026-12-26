#!/usr/bin/env python3
"""The whole chain without hardware: the firmware in QEMU, etere-diy on its serial line, a make-believe Etere.AI.

    scripts/emulator.py knob|dial|sdr [picture.png]

Turns the encoder and presses the keys at the contacts, and looks at what Etere.AI was asked. The SDR has a station of its
own on 7100 kHz in place of the aerial, and scripts/listen.mjs looks for it.
Needs the build made by scripts/build.sh --emulated.
"""
import os
import queue
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import qemu

HERE = Path(__file__).resolve().parent.parent
MODEL = sys.argv[1]
CHIP, CPU = {"knob": ("esp32c3", "riscv32"), "dial": ("esp32s3", "xtensa"), "sdr": ("esp32s3", "xtensa")}[MODEL]
running = []


def start(args, **more):
    p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **more)
    running.append(p)
    p.lines, p.all = queue.Queue(), []

    def drain():
        for line in p.stdout:
            p.all.append(line.rstrip())
            p.lines.put(line.rstrip())
    threading.Thread(target=drain, daemon=True).start()
    return p


def wait(p, pattern, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        try:
            line = p.lines.get(timeout=0.2)
        except queue.Empty:
            continue
        if re.search(pattern, line):
            return line
    raise SystemExit(f"FAILED: no {pattern!r}\n" + "\n".join(f"{n}: " + " / ".join(q.all[-8:]) for n, q in names.items()))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Glass(threading.Thread):
    """The emulated display waits until somebody looks at it, and with no window nobody does: this looks fifty times a second."""

    def run(self):
        with socket.socket(socket.AF_UNIX) as s:
            s.connect(tmp + "/monitor")
            threading.Thread(target=lambda: [None for _ in iter(lambda: s.recv(4096), b"")], daemon=True).start()
            try:
                while True:
                    s.sendall(f"screendump {tmp}/new.ppm\n".encode())
                    time.sleep(0.02)
                    if not self.kept and Path(tmp, "new.ppm").exists():
                        os.replace(tmp + "/new.ppm", tmp + "/face.ppm")
            except OSError:
                pass  # the test is over

    def __init__(self):
        super().__init__(daemon=True)
        self.kept = False


class Wire(threading.Thread):
    """Between QEMU's serial line and etere-diy, so the test can move the contacts on the same line."""

    def __init__(self, chip, port):
        super().__init__(daemon=True)
        self.chip, self.door = chip, socket.create_server(("127.0.0.1", port))
        self.heard = []

    def run(self):
        mac, _ = self.door.accept()

        def down():
            while data := mac.recv(1000):
                self.chip.sendall(data)
        threading.Thread(target=down, daemon=True).start()
        try:
            while data := self.chip.recv(1000):
                self.heard.append(data)
                mac.sendall(data)
        except OSError:
            pass  # the test is over

    def move(self, *lines, pause=0.012):
        for line in lines:
            self.chip.sendall(f"\n{line}\n".encode())
            time.sleep(pause)

    def turn(self, clicks, pause=0.03):
        path = [(0, 1), (0, 0), (1, 0), (1, 1)] if clicks > 0 else [(1, 0), (0, 0), (0, 1), (1, 1)]
        for _ in range(abs(clicks)):
            self.move(*(f"!E {a} {b}" for a, b in path), pause=pause)

    def press(self, key, seconds=0.12):
        self.move(f"!K {key} 1")
        time.sleep(seconds)
        self.move(f"!K {key} 0")
        time.sleep(0.12)


names = {}
with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
    try:
        flash = Path(tmp, "flash.bin")
        build = HERE / f"build-{MODEL}-emulated"
        subprocess.run([sys.executable, "-m", "esptool", "--chip", CHIP, "merge_bin", "--fill-flash-size", "4MB", "-o", flash, "@flash_args"],
                       cwd=build, check=True, stdout=subprocess.DEVNULL)
        emulator = qemu.find(CPU)
        serial = free_port()
        chip = names["qemu"] = start([emulator, "-M", CHIP, "-display", "none", "-drive", f"file={flash},if=mtd,format=raw",
                                      "-serial", f"tcp:127.0.0.1:{serial},server,nowait", "-monitor", f"unix:{tmp}/monitor,server,nowait"])
        for _ in range(100):
            try:
                line = socket.create_connection(("127.0.0.1", serial))
                break
            except OSError:
                time.sleep(0.05)
        glass = Glass()
        if MODEL == "dial":
            glass.start()
        app = names["etere"] = start(["node", HERE / "scripts/fake-etere.mjs", tmp + "/etere.sock"])
        wait(app, "ready")
        port = free_port()
        wire = Wire(line, port)
        wire.start()
        mac = names["etere-diy"] = start(["node", HERE / "mac/etere-diy.mjs", "--port", f"tcp:127.0.0.1:{port}", "--listen", "0", "--verbose"],
                                         env={**os.environ, "ETERE_SOCKET": tmp + "/etere.sock"})
        print("ok ", wait(mac, rf"Etere {MODEL} \d"))
        time.sleep(1.5)

        if MODEL == "sdr":
            spy = wait(mac, r"sdr://localhost:\d+").rsplit(":", 1)[1]
            print("ok ", "the station is where it should be, and moves with the dial:")
            subprocess.run(["node", HERE / "scripts/listen.mjs", spy], check=True, timeout=60)
            print("sdr: ok")
            sys.exit()

        wire.turn(1)
        print("ok ", "one click up, onto the round figure:", wait(app, r"^/tune\?khz=14075$"))
        time.sleep(1)
        wire.turn(-3)
        print("ok ", "three clicks down:", wait(app, r"^/tune\?khz=14072$"))
        time.sleep(2)
        wire.press(0)
        wire.press(0)
        wire.press(0)
        wire.press(0)
        wire.turn(2)
        print("ok ", "pushed four times, the step is 100 Hz:", wait(app, r"^/tune\?khz=14072\.2$"))
        power, scan = (1, 3) if MODEL == "dial" else (2, 1)
        wire.press(scan)
        print("ok ", wait(app, r"^/scan\?do=start$"))
        time.sleep(1)
        if MODEL == "dial":
            glass.kept = True
            assert len(set(Path(tmp, "face.ppm").read_bytes()[15:])) > 8, "nothing on the display"
            if len(sys.argv) > 2:
                subprocess.run(["sips", "-s", "format", "png", tmp + "/face.ppm", "--out", sys.argv[2]], check=True, stdout=subprocess.DEVNULL)
        wire.press(scan)
        print("ok ", wait(app, r"^/scan\?do=stop$"))
        if MODEL == "dial":
            wire.press(2)
        else:
            wire.press(1, 0.8)
        print("ok ", wait(app, r"^/call\?tool=set_mode&mode=lsb$"))
        wire.press(power)
        print("ok ", wait(app, r"^/power\?on=0$"))
        app.kill()
        wait(mac, "does not answer")
        print("ok ", "Etere.AI closed: the build is told")
        assert chip.poll() is None, "QEMU has stopped"
        said = b"".join(wire.heard).decode("latin1")
        assert said.count("H 1 ") <= 3 and "rst:" not in said[said.find("H 1 "):], "the chip has started again:\n" + said[-600:]
        print(f"{MODEL}: ok")
    finally:
        for p in running:
            p.kill()
            p.wait()
