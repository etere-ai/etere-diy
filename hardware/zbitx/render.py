"""The zBitx of the simulator, as we draw it: a box of ours with the display and the knob of the real one, not HF Signals' own design.

    swift hardware/zbitx/face.swift <folder>/zbitx.png
    Blender -b -P hardware/zbitx/render.py -- <folder> <out folder> [--draft]
"""
import math
import sys
from pathlib import Path

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from front import PANELS, PLATE  # noqa: E402

# A 3.5 inch display of 480 x 320 and one knob that is also a key.
PANELS["zbitx"] = dict(size=(164, 84, 40), knob=(130, 41), keys=[], window=(52, 42, 73.4, 48.9), bezel=(52, 42, 87, 62),
                       words=[(130, 75, 2.1, "TUNE  ·  PUSH FOR STEP", "middle", 0.2), (130, 5.6, 2.1, "HF TRANSCEIVER  ·  80 - 10 M", "middle", 0.2)])

import render as r  # noqa: E402


def zbitx():
    r.dark_room()
    c, o = r.panel_colours(), r.group()
    w, h, d = PANELS["zbitx"]["size"]
    r.cased("zbitx", c, o)
    r.faceplate("zbitx", c, o)
    x, z, ww, wh = PANELS["zbitx"]["window"]
    r.picture(ww, wh, r.lit("face", "zbitx.png", 1.25), Matrix.Translation((x, -PLATE - 0.1, z)), o)
    r.stand(o, w, d, math.radians(-20))
    r.cable([(60, 8, 30), (90, 6, 30), (115, 22, 18), (135, 70, 1.8), (205, 110, 1.8), (330, 120, 1.8), (640, 260, 1.8)], c["cable"])
    r.camera("zbitx", (26, -440, 180), (3, 4, 37), 76, 8, (-1.0, -0.42, 0.40, 0.05))


r.start()
zbitx()
