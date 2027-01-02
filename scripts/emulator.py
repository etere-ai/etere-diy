#!/usr/bin/env python3
"""The whole chain without hardware: the firmware in QEMU, etere-diy on its serial line, a make-believe Etere.AI.

    scripts/emulator.py knob|dial|embed|rotary|rotary146|rotary21|pager|advance|sdr [picture.png]
    scripts/emulator.py knob|dial --etere [picture.png]     with the Etere.AI that is open on this Mac, put back as it was
    scripts/emulator.py sdr --hold                          stays on, for a program that wants to listen; Ctrl+C ends it

Turns the encoder and presses the keys at the contacts, and looks at what Etere.AI was asked. The SDR has a station of its
own on 7100 kHz in place of the aerial, and scripts/listen.mjs looks for it.
Needs the build made by scripts/build.sh --emulated.
"""
import http.client
import json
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
OPTIONS = {a for a in sys.argv[2:] if a.startswith("--")}
PICTURE = next((a for a in sys.argv[2:] if not a.startswith("--")), None)
REAL = Path.home() / "Library/Containers/com.andreapiani.etere/Data/etere.sock"
CHIP, CPU = ("esp32c3", "riscv32") if MODEL == "knob" else ("esp32s3", "xtensa")
ONE_KNOB = MODEL in ("embed", "rotary", "rotary146", "rotary21", "pager")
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
        self.heard, self.low = [], False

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
            # The T-Embed clicks at half way too: with both contacts closed, then open, and so on.
            steps = path if MODEL != "embed" else path[2:] if self.low else path[:2]
            self.low = not self.low
            self.move(*(f"!E {a} {b}" for a, b in steps), pause=pause)

    def press(self, key, seconds=0.12):
        self.move(f"!K {key} 1")
        time.sleep(seconds)
        self.move(f"!K {key} 0")
        time.sleep(0.12)


def stroke(x, y, to_x=None):
    """A finger on the glass of the CrowPanel Advance: a tap, or a pull to `to_x`."""
    to_x = x if to_x is None else to_x
    for i in range(11):
        wire.move(f"!P {x + (to_x - x) * i // 10} {y} 1", pause=0.04)
    wire.move(f"!P {to_x} {y} 0", pause=0.1)


def choose(entry):
    """What opens under the knob where there are no other keys: MODE 0, SCAN 1, NEXT 2, SAVE 3, power 4, FLIP 5."""
    wire.press(0, 0.8)
    wire.turn(entry)
    wire.press(0)


def etere(route):
    """One question to the real Etere.AI."""
    line = http.client.HTTPConnection("etere", timeout=8)
    line.sock = socket.socket(socket.AF_UNIX)
    line.sock.settimeout(8)
    line.sock.connect(str(REAL))
    line.request("GET", route, headers={"X-Etere": "1"})
    answer = json.loads(line.getresponse().read())
    line.close()
    return answer


def until(what, true, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        state = etere("/state")
        if true(state):
            print("ok ", what, flush=True)
            return state
        time.sleep(0.2)
    raise SystemExit(f"FAILED: {what}\n" + json.dumps({k: state.get(k) for k in ("power", "mode", "dialHz", "emission", "link", "scan")})
                     + "\n" + "\n".join(mac.all[-12:]))


def picture():
    glass.kept = True
    time.sleep(0.1)
    assert len(set(Path(tmp, "face.ppm").read_bytes()[15:])) > 8, "nothing on the display"
    if PICTURE:
        subprocess.run(["sips", "-s", "format", "png", tmp + "/face.ppm", "--out", PICTURE], check=True, stdout=subprocess.DEVNULL)


def with_the_real_one():
    """The same turns and presses, and what the real Etere.AI's dial says after them."""
    before = etere("/state")
    assert before["mode"] == "hf", "put Etere.AI on the shortwave receivers first"
    power, scan = (1, 3) if MODEL == "dial" else (2, 1)
    try:
        if before["power"] != "on":
            wire.press(power)
        until("the power key switches it on", lambda s: s["power"] == "on")
        etere("/tune?khz=14074.35&mode=usb")
        until("on 14074.35 USB", lambda s: s["dialHz"] == 14074350 and s["emission"] == "USB")
        time.sleep(2)
        wire.turn(1)
        until("one click up: 14075 kHz", lambda s: s["dialHz"] == 14075000)
        time.sleep(2)
        wire.turn(-3)
        until("three clicks down: 14072 kHz", lambda s: s["dialHz"] == 14072000)
        time.sleep(2)
        for _ in range(4):
            wire.press(0)
        wire.turn(2)
        until("pushed four times, two clicks of 100 Hz: 14072.2 kHz", lambda s: s["dialHz"] == 14072200)
        time.sleep(2)
        if MODEL == "dial":
            until("a receiver on the air", lambda s: s["link"] == "online", 40)
            time.sleep(1.5)
            picture()
            wire.press(2)
        else:
            wire.press(1, 0.8)
        until("the mode key: LSB", lambda s: s["emission"] == "LSB")
        time.sleep(1)
        wire.press(scan)
        until("the scan key starts it", lambda s: (s.get("scan") or {}).get("running"))
        time.sleep(1)
        wire.press(scan)
        until("and stops it", lambda s: not (s.get("scan") or {}).get("running"))
        time.sleep(1)
        wire.press(power)
        until("the power key switches it off", lambda s: s["power"] == "off")
    finally:
        etere("/scan?do=stop")
        # It glides there only while it is on.
        until("settled", lambda s: s["power"] in ("on", "off"))
        etere("/power?on=1")
        until("on", lambda s: s["power"] == "on")
        etere(f"/tune?khz={before['dialHz'] / 1000}&mode={before['emission'].lower()}")
        until("back where it was", lambda s: (s["dialHz"], s["emission"]) == (before["dialHz"], before["emission"]))
        if before["power"] != "on":
            etere("/power?on=0")
            until("and off, as it was", lambda s: s["power"] == "off")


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
        if MODEL in ("dial", "advance") or ONE_KNOB:
            glass.start()
        if "--etere" not in OPTIONS:
            app = names["etere"] = start(["node", HERE / "scripts/fake-etere.mjs", tmp + "/etere.sock"])
            wait(app, "ready")
        port = free_port()
        wire = Wire(line, port)
        wire.start()
        mac = names["etere-diy"] = start(["node", HERE / "mac/etere-diy.mjs", "--port", f"tcp:127.0.0.1:{port}", "--listen", "0", "--verbose"],
                                         env={**os.environ, "ETERE_SOCKET": str(REAL) if "--etere" in OPTIONS else tmp + "/etere.sock"})
        # The CrowPanel Rotary says the same name in every size.
        print("ok ", wait(mac, rf"Etere {MODEL.rstrip('0123456789')} \d"))
        time.sleep(1.5)

        if MODEL == "sdr":
            spy = wait(mac, r"sdr://localhost:\d+").rsplit(":", 1)[1]
            if "--hold" in OPTIONS:
                print(f"sdr://localhost:{spy}", flush=True)
                chip.wait()
            print("ok ", "the station is where it should be, and moves with the dial:")
            subprocess.run(["node", HERE / "scripts/listen.mjs", spy], check=True, timeout=60)
            print("sdr: ok")
            sys.exit()

        if "--etere" in OPTIONS:
            with_the_real_one()
            print(f"{MODEL} with the real Etere.AI: ok")
            sys.exit()

        if MODEL == "advance":
            stroke(60, 120, 80)
            print("ok ", "pulled to the right, up onto a round figure:", wait(app, r"^/tune\?khz=1407[5-9]$"))
            time.sleep(1)
            for x, asked in ((80, r"^/scan\?do=start$"), (80, r"^/scan\?do=stop$"), (28, r"^/call\?tool=set_mode&mode=lsb$")):
                stroke(x, 211)
                print("ok ", "a key under the finger:", wait(app, asked))
                time.sleep(1)
            picture()
            stroke(238, 211)
            print("ok ", wait(app, r"^/power\?on=0$"))
            app.kill()
            wait(mac, "does not answer")
            assert chip.poll() is None, "QEMU has stopped"
            print("advance: ok")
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
        if ONE_KNOB:
            choose(1)
            print("ok ", "from the row under the knob:", wait(app, r"^/scan\?do=start$"))
            time.sleep(1)
            choose(1)
            print("ok ", wait(app, r"^/scan\?do=stop$"))
            choose(0)
            print("ok ", wait(app, r"^/call\?tool=set_mode&mode=lsb$"))
            time.sleep(1)
            picture()
            wire.press(0, 0.8)
            time.sleep(0.5)
            wire.turn(1)
            time.sleep(1)
            print("ok ", "held, the row closes and the knob tunes again:", wait(app, r"^/tune\?khz="))
            choose(4)
            print("ok ", wait(app, r"^/power\?on=0$"))
            app.kill()
            wait(mac, "does not answer")
            assert chip.poll() is None, "QEMU has stopped"
            print(f"{MODEL}: ok")
            sys.exit()
        power, scan = (1, 3) if MODEL == "dial" else (2, 1)
        wire.press(scan)
        print("ok ", wait(app, r"^/scan\?do=start$"))
        time.sleep(1)
        if MODEL == "dial":
            picture()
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
