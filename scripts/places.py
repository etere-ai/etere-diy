#!/usr/bin/env python3
"""After new pictures: takes where display, knob and keys are from the .json files that hardware/render.py writes, into simulator/builds.json.

    scripts/places.py DIR
"""
import json
import sys
from pathlib import Path

import board

BUILDS = board.HERE / "simulator/builds.json"
# Not a board of ours with a firmware, but a radio: simulator/zbitx.mjs draws its display and hears its knob.
ZBITX = {"name": "zBitx", "module": "zbitx.mjs", "turned": 0, "encoder": [0, 1], "push": 2}
# The parts of the boards wired by their makers are in docs/pins.md; `turned` puts the panel's rows upright.
KEYS = {"knob": ["scan", "power"], "dial": ["power", "mode", "scan", "save"]}
MADE = {
    "embed": dict(name="LILYGO T-Embed", devices=["12:11:10:13:st7789-170x320"], turned=90, encoder=[2, 1], push=0, halves=True),
    "embed4732": dict(name="LILYGO T-Embed SI4732", devices=["12:11:10:13:st7789-170x320", "0:0x63:si4732"], turned=90, encoder=[2, 1], push=0, halves=True,
                      psram=True, firmware="firmware/ats-mini-2.51-t-embed.bin"),
    "pager": dict(name="LILYGO T-LoRa Pager", devices=["35:34:38:37:st7796-222x480"], turned=90, encoder=[41, 40], push=7, wheel=True),
    "rotary": dict(name="CrowPanel Rotary 1.28", devices=["10:11:9:3:gc9a01"], turned=0, encoder=[45, 42], push=41, round=True),
    # From 100 on, a pin of the I2C expander. `looks`: whose pictures it is shown with, and whose places in them.
    "rotary146": dict(name="CrowPanel Rotary 1.46", looks="rotary", devices=["10:11:9:3:st77961"], turned=0, encoder=[45, 42], push=41, round=True, psram=True),
    "rotary21": dict(name="CrowPanel Rotary 2.1", looks="rotary", devices=["0:0x21:pcf8574", "2:1:16:104:st7701"], turned=0, encoder=[4, 42], push=105, round=True, psram=True),
    "advance": dict(name="CrowPanel Advance 2.8", devices=["42:39:40:41:st7789", "0:0x38:ft5x06"], turned=90, touch=True),
    "d1mini": dict(name="Wemos D1 mini", devices=["4:5:0x3c:ssd1306"], turned=0, encoder=[14, 12], push=13, leds=[dict(name="builtin", pin=2, low=True)], firmware="firmware/d1mini/d1mini.bin"),
    "uno": dict(name="Arduino Uno", devices=["0:0x3c:ssd1306"], turned=0, encoder=[2, 3], push=4, leds=[dict(name="builtin", pin=13)], firmware="firmware/uno/uno.hex"),
}
OURS = {"knob": "Etere Knob", "dial": "Etere Dial"}


def places(renders):
    was = json.loads(BUILDS.read_text())
    builds = {}
    for key in ("knob", "dial", "embed", "embed4732", "pager", "rotary", "rotary146", "rotary21", "advance", "d1mini", "uno"):
        if looks := MADE.get(key, {}).get("looks"):
            builds[key] = MADE[key] | {k: builds[looks][k] for k in ("knob", "screen", "keys", "board") if k in builds[looks]}
            continue
        found = Path(renders, f"{key}.json")
        # A picture that has not changed keeps its places.
        at = json.loads(found.read_text()) if found.exists() else {k: was[key][k] for k in ("knob", "screen", "keys") if k in was[key]}
        corners = {k: at[k] for k in ("knob", "screen") if k in at}
        if key in MADE:
            builds[key] = MADE[key] | corners | dict(keys=[])
        else:
            pin = board.wires(key)
            pins = [pin[k] for k in sorted(pin) if k.startswith("KEY")]
            panel = [":".join(str(pin[f"LCD_{n}"]) for n in ("SCK", "MOSI", "CS", "DC")) + ":ili9341"] if key == "dial" else []
            names = {k["name"]: k["at"] for k in at["keys"]}
            builds[key] = dict(name=OURS[key], devices=panel, turned=270 if panel else 0, encoder=[pin["ENC_A"], pin["ENC_B"]], push=pin["ENC_PUSH"]) | corners | dict(
                keys=[dict(name=n, pin=p, at=names[n]) for n, p in zip(KEYS[key], pins, strict=True)])
        if "board" in was.get(key, {}):
            builds[key]["board"] = was[key]["board"]
    builds["zbitx"] = ZBITX | {k: v for k, v in was["zbitx"].items() if k not in ZBITX} | json.loads((board.HERE / "hardware/zbitx/places.json").read_text())
    BUILDS.write_text("{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(b)}" for k, b in builds.items()) + "\n}\n")


places(sys.argv[1])
