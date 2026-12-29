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
KEYS = {"knob": ["scan", "power"], "dial": ["power", "mode", "scan", "save"], "embed": [], "rotary": []}
NAMES = {"knob": "Etere Knob", "dial": "Etere Dial", "embed": "LILYGO T-Embed", "rotary": "CrowPanel Rotary"}
PANELS = {"embed": ("12:11:10:13:st7789-170x320", 90), "rotary": ("10:11:9:3:gc9a01", 0)}


def places(renders):
    builds = {}
    for key, name in NAMES.items():
        at = json.loads(Path(renders, f"{key}.json").read_text())
        if key in board.MAKERS:
            encoder, pins, (panel, turned) = board.MAKERS[key], [], PANELS[key]
        else:
            pin = board.wires(key)
            encoder, pins = [pin[n] for n in ("ENC_A", "ENC_B", "ENC_PUSH")], [pin[k] for k in sorted(pin) if k.startswith("KEY")]
            panel, turned = (":".join(str(pin[f"LCD_{n}"]) for n in ("SCK", "MOSI", "CS", "DC")) + ":ili9341", 270) if key == "dial" else (None, 0)
        found = {k["name"]: k["at"] for k in at["keys"]}
        builds[key] = dict(name=name, devices=[panel] if panel else [], turned=turned, encoder=encoder[:2], push=encoder[2], knob=at["knob"],
                           **({"screen": at["screen"]} if panel else {}), **({"round": True} if key == "rotary" else {}), **({"halves": True} if key == "embed" else {}),
                           keys=[dict(name=n, pin=p, at=found[n]) for n, p in zip(KEYS[key], pins, strict=True)])
    builds["zbitx"] = ZBITX | json.loads((board.HERE / "hardware/zbitx/places.json").read_text())
    BUILDS.write_text("{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(b)}" for k, b in builds.items()) + "\n}\n")


places(sys.argv[1])
