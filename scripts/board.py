#!/usr/bin/env python3
"""The firmware of the real boards, as it is written on them, in esp32sim (https://github.com/mikroverk/esp32sim, MIT).

    scripts/board.py knob|dial|embed|rotary|rotary146|rotary21|pager|advance|sdr [picture.png]     the picture: Dial only

scripts/emulator.py runs a build of its own, with the pins, the USB port and the display's driver left out. Here nothing is left
out: the knob and the keys are levels on the pins, the Mac is on the chip's USB port, and the Dial's ILI9341 is wired where
hardware/dial/circuit.json says. The displays of the boards wired by
their makers are not in esp32sim 0.5.0: simulator/server/test.mjs looks at those, and touches the CrowPanel Advance.
Needs the build made by scripts/build.sh, without --emulated, and the mask ROMs that ESP-IDF installs.
"""
import hashlib
import json
import os
import platform
import re
import struct
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
VERSION = "0.5.0"
HOSTS = {("Darwin", "arm64"): ("macos-arm64", "9fe73c6cdfb1bbb704e43cdad1db73c786f6ec7e2a496249d8dc85a632a1a11a"),
         ("Linux", "x86_64"): ("linux-x86_64", "455e2b03bda5f6c7faadc00140fd5000e793d077e708c17e5140743554dbcf14"),
         ("Linux", "aarch64"): ("linux-arm64", "e1d056229bc5e788f21e5bf48e251718ef64059db706181f741f668aada9d33b")}
# The boards wired by their makers: encoder A, B and push, from docs/pins.md.
MAKERS = {"embed": (2, 1, 0), "rotary": (45, 42, 41), "rotary146": (45, 42, 41), "pager": (41, 40, 7)}


def find():
    host, sha256 = HOSTS[platform.system(), platform.machine()]
    home = Path.home() / ".cache/etere-diy"
    name = f"esp32sim-{VERSION}-{host}"
    program = home / name / "esp32sim"
    if not program.exists():
        data = urllib.request.urlopen(f"https://github.com/mikroverk/esp32sim/releases/download/v{VERSION}/{name}.tar.gz", timeout=120).read()
        if hashlib.sha256(data).hexdigest() != sha256:
            sys.exit(f"{name}: not the file it should be")
        home.mkdir(parents=True, exist_ok=True)
        archive = home / f"{name}.tar.gz"
        archive.write_bytes(data)
        with tarfile.open(archive) as t:
            t.extractall(home, filter="data")
        archive.unlink()
    return program


def wires(model):
    """Net name to GPIO, out of the schematic and not out of the firmware: a pin wrong in one of the two shows."""
    nets = json.loads((HERE / f"hardware/{model}/circuit.json").read_text())["nets"]
    return {n["name"]: int(p.removeprefix("U1.GPIO")) for n in nets for p in n["pins"] if p.startswith("U1.GPIO")}


def command(model, device=None, program=None):
    """How esp32sim starts with this build's firmware, and its environment."""
    build = HERE / f"build-{model}"
    chip = "c3" if model == "knob" else "s3"
    args = [program or find(), "--chip", chip, "--boot", "rom", "--flash-mb", "4", "--console", "both", "--console-prefix", "--no-dump",
            "--bootloader", build / "bootloader/bootloader.bin", "--ptable", build / "partition_table/partition-table.bin",
            "--app", build / "etere-diy.bin"]
    if model == "rotary146":
        args += ["--psram-mb", "8"]  # its picture is in there
    if device:
        args += ["--board", "custom", "--device", device]
    elif chip == "s3":
        args += ["--board", "none"]
    roms = sorted(Path(os.environ.get("IDF_TOOLS_PATH", Path.home() / ".espressif")).glob("tools/esp-rom-elfs/*/"))
    return args, {**os.environ, **({"ESP32SIM_ROM_DIR": str(roms[-1])} if roms and "ESP32SIM_ROM_DIR" not in os.environ else {})}


def run(model, script=(), device=None, picture=None):
    """What the build said to the Mac, and esp32sim's own report."""
    args, env = command(model, device)
    with tempfile.TemporaryDirectory() as tmp:
        actions = Path(tmp, "actions.txt")
        actions.write_text("".join(f"{at:.3f} {what}\n" for at, what in sorted(script, key=lambda s: s[0])))
        args += ["--max-seconds", "6", "--script", actions]
        if picture:
            args += ["--tft-png", picture]
        p = subprocess.run(args, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    report = p.stdout.decode("latin1")
    if p.returncode:
        sys.exit(f"FAILED: esp32sim says\n{report[-2000:]}")
    return re.findall(r"^\[usb\]\s+([A-Z] .*?)\s*$", report, re.M), report


def turn(at, a, b, clicks, halves=False):
    """Clicks of the encoder, 10 ms a contact. The T-Embed clicks half way too."""
    path = [(0, 1), (0, 0), (1, 0), (1, 1)] if clicks > 0 else [(1, 0), (0, 0), (0, 1), (1, 1)]
    steps = path * abs(clicks)
    for i, (x, y) in enumerate(steps[:2 * abs(clicks)] if halves else steps):
        yield at + i * 0.02, f"gpio {a} {x}"
        yield at + i * 0.02 + 0.001, f"gpio {b} {y}"


def press(at, pin, seconds=0.12):
    return [(at, f"gpio {pin} 0"), (at + seconds, f"gpio {pin} 1")]


def pixels(png):
    """Width, height and RGB rows of the plain 8 bit PNG esp32sim writes."""
    data, at, packed = Path(png).read_bytes(), 8, b""
    while at < len(data):
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + size]
        if kind == b"IHDR":
            width, height, depth, colour = struct.unpack(">IIBB", body[:10])
        elif kind == b"IDAT":
            packed += body
        at += 12 + size
    raw, line = zlib.decompress(packed), width * 3 + 1
    assert (depth, colour) == (8, 2) and not any(raw[::line]), "another kind of PNG"
    return width, height, [raw[y * line + 1:(y + 1) * line] for y in range(height)]


def upright(source, target):
    """esp32sim 0.5.0 shows the ILI9341's memory, not its glass (its issue 439): columns and rows changed over, it reads."""
    width, height, rows = pixels(source)
    turned = b"".join(b"\0" + b"".join(rows[y][x * 3:x * 3 + 3] for y in range(height)) for x in range(width))

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    Path(target).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", height, width, 8, 2, 0, 0, 0))
                             + chunk(b"IDAT", zlib.compress(turned)) + chunk(b"IEND", b""))


def expect(what, said, wanted):
    if said != wanted:
        sys.exit(f"FAILED: {what}\n  wanted {wanted}\n  said   {said}")
    print("ok ", what, flush=True)


def main(model, picture=None):
    version = (HERE / "firmware/VERSION").read_text().strip()
    hello = f"H 1 {'rotary' if model.startswith('rotary') else model} {version}"
    if model == "rotary21":
        print("its display and the push of its ring are on an expander that esp32sim 0.5.0 cannot give it: simulator/server/test.mjs has them")
        return
    if model == "sdr":
        said, _ = run(model)
        expect("starts, and says what is missing on a board with no parts", [s for s in said if s[0] in "HE"],
               [hello, "E no Si5351 on the I2C bus"])
        return
    if model == "advance":
        said, _ = run(model)
        expect("starts and says hello, with nothing under its glass", [s for s in said if s[0] in "HAE"], [hello])
        return
    radio = [(1.0, "serial S 14074000 USB -73 1 1 0"), (1.1, "serial N esp32sim"), (3.0, "serial S 14074000 USB -73 1 1 0")]
    if model in MAKERS:
        a, b, push = MAKERS[model]
        # Held, the row opens under the knob: one click on, SCAN. All four contacts are two clicks on a T-Embed.
        halves = model == "embed"
        said, _ = run(model, [*radio, *turn(1.5, a, b, 1), *press(3.2, push, 0.8), *turn(4.3, a, b, 1, halves), *press(4.8, push)])
        expect("the knob, on the maker's pins", sum(int(s[2:]) for s in said if s[0] == "T"), 2000 if halves else 1000)
        expect("hello, and SCAN from the row under the knob", [s for s in said if s[0] in "HA"], [hello, "A scan"])
        return
    pin = wires(model)
    keys = [pin[k] for k in sorted(pin) if k.startswith("KEY")]
    script = [*radio, *turn(1.5, pin["ENC_A"], pin["ENC_B"], 2), *turn(2.2, pin["ENC_A"], pin["ENC_B"], -3)]
    for i, key in enumerate(keys):
        script += press(3.3 + i * 0.4, key)
    if model == "knob":
        said, _ = run(model, script)
        expect("two clicks up and three down", sum(int(s[2:]) for s in said if s[0] == "T"), -1000)
        expect("hello, and the keys", [s for s in said if s[0] in "HA"], [hello, "A scan", "A power"])
        return
    with tempfile.TemporaryDirectory() as tmp:
        glass = f"{tmp}/glass.png"
        display = [pin[f"LCD_{n}"] for n in ("SCK", "MOSI", "CS", "DC")]
        said, _ = run(model, script, ":".join(map(str, display)) + ":ili9341", glass)
        expect("two clicks up and three down", sum(int(s[2:]) for s in said if s[0] == "T"), -1000)
        expect("hello, and the keys", [s for s in said if s[0] in "HA"], [hello, "A power", "A mode", "A scan", "A save"])
        width, height, rows = pixels(glass)
        colours = {row[x:x + 3] for row in rows for x in range(0, len(row), 3)}
        expect("a picture on the ILI9341, 240 x 320", (width, height, len(colours) > 8), (240, 320, True))
        if picture:
            upright(glass, picture)
        display[3] = 8  # nothing is wired to GPIO8
        _, report = run(model, device=":".join(map(str, display)) + ":ili9341")
        expect("with one wire of the display in the wrong hole, no picture", re.search(r"tft: \d+ RAMWR, (\d+) pixels", report)[1], "0")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("knob", "dial", "embed", "rotary", "rotary146", "rotary21", "pager", "advance", "sdr"):
        sys.exit(__doc__)
    main(*sys.argv[1:3])
    print(f"{sys.argv[1]}, the firmware of the real board: ok")
