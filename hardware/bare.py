"""The electronics without their case: the boards as they come from their makers, and each build with its parts on the table.

    /Applications/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 hardware/boards.py <folder>
    Blender -b -P hardware/bare.py -- <folder> <out folder> [scene ...] [--draft] [--blend]

The folder has the boards of boards.py and, beside them, the faces that render.py wants.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render as r  # noqa: E402
from render import MM, box, lay, lit, mark, material, outline, picture, turned  # noqa: E402

T = 1.6     # the thickness of a board: its upper face, in the places of what stands on it


def materials(mask="#0b0c0e"):
    """`mask`: the lacquer. Over copper it is a shade lighter, as one sees the tracks of a real board."""
    v = [int(mask[i:i + 2], 16) for i in (1, 3, 5)]
    over = "#%02x%02x%02x" % tuple(min(255, int(c * 1.5 + 9)) for c in v)
    coat = dict(edge=0, Coat_Weight=0.6, Coat_Roughness=0.12)
    return dict(
        soldermask=material("mask", mask, 0.36, **coat), copper=material("tracks", over, 0.3, **coat), via=material("vias", over, 0.3, **coat),
        pad=material("pads", "#dcb45c", 0.24, 1.0, edge=0), silkscreen=material("silk", "#f2f1ec", 0.6, edge=0), PCB=material("fr4", "#2b2a20", 0.6, edge=0.1),
        can=material("can", "#8d9095", 0.38, 1.0, edge=0.12), tin=material("tin", "#cfd1d4", 0.28, 1.0, edge=0.05), epoxy=material("epoxy", "#101113", 0.42, edge=0.05),
        gold=material("gold", "#e0b04a", 0.22, 1.0, edge=0.05), white=material("white", "#ece6d6", 0.5, edge=0.1), black=material("black", "#0b0b0c", 0.4, edge=0.15),
        ink=material("ink", "#17181a", 0.7, edge=0), steel=material("steel", "#d6d9dc", 0.2, 1.0, edge=0.1), red=material("wire-red", "#b3241b", 0.38, edge=0),
        module=material("module", "#111316", 0.4, **coat))


def put(name, o, place, mats, file=None):
    """A board of boards.py: its upper left corner at the origin of `place`, x right and y up from there; the parts keep their own colours."""
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.import_scene.gltf(filepath=str(file or Path(r.FACES).resolve() / f"{name}.glb"))
    got = [x for x in bpy.context.selected_objects if x.type == "MESH"]
    for x in got:
        world, kind = x.matrix_world.copy(), x.data.name.split(".")[0].removeprefix(f"{name}_")
        flat = x.data.name.startswith(f"{name}_")
        model = x.data.name
        x.parent = None
        x.data = x.data.copy()
        # The chip of the Uno stands on its socket, 3.9 mm higher than KiCad has it.
        sink = Matrix.Translation((0, 0, -0.048 if kind == "soldermask" else 3.9 if model.startswith("DIP-28") and "Socket" not in model else 0))
        x.data.transform(Matrix.Scale(MM, 4) @ place @ sink @ Matrix.Scale(1000, 4) @ world)
        x.matrix_world = Matrix()
        x.parent = o
        if flat:
            x.data.materials.clear()
            x.data.materials.append(mats[kind])
            continue
        for slot in x.material_slots:
            p = slot.material.node_tree.nodes["Principled BSDF"]
            c = p.inputs["Base Color"].default_value
            grey = max(c[:3]) - min(c[:3]) < 0.12
            if "WROOM" in model or "ESP-12" in model:
                slot.material = mats["gold"] if not grey else mats["can"] if c[0] > 0.05 else mats["module"]
            elif c[0] > 0.45 and c[2] < 0.45 * c[0]:
                slot.material = mats["gold"]
            elif grey and 0.3 < c[0] < 0.8 and "JST" not in model:
                slot.material = mats["tin"]
            elif grey and c[0] < 0.06:
                slot.material = mats["epoxy"]
            else:
                p.inputs["Roughness"].default_value = 0.42


def print_on(words, high, x, y, z, o, mats, place=Matrix(), turn=0, ink="ink"):
    r.lettering(words, high, mats[ink], o, place @ lay(x, y, z, turn), spacing=0.08, font="SemiBold")


def table():
    r.dark_room()
    return materials(), r.group()


def corner(w, h, z, turn=0.0, x=0.0, y=0.0):
    """Where the upper left corner of a board goes, for its middle to be at x, y."""
    return lay(x, y, z, turn) @ Matrix.Translation((-w / 2, h / 2, 0))


def one_board(name, size, module=None, chip=None, z=10.4, eye=(34, -128, 150), lens=84, turn=-28, to=(0, 0, 9)):
    m, o = table()
    put(name, o, corner(*size, z), m)
    if module:
        x, y, words, up = module
        print_on(words, 1.15, x - size[0] / 2, size[1] / 2 - y, z + T + up, o, m)
    if chip:
        x, y, words = chip
        print_on(words, 0.55, x - size[0] / 2, size[1] / 2 - y, z + T + 0.93, o, m, ink="silkscreen")
    o.matrix_world = Matrix.Rotation(math.radians(turn), 4, "Z")
    shoot(f"board-{name}", eye, to, lens)


def shoot(name, eye, to, lens, more=1.0):
    """More light than on the finished devices: black lacquer on a black table asks for it."""
    r.camera(name, eye, to, lens, 11, (-0.80, -0.62, 0.46, 0.085 * more), 0.16 * more)


def s3():
    one_board("esp32s3", (25.4, 62.74), (12.7, 10, "ESP32-S3-WROOM-1", 3.12))


def c6():
    one_board("esp32c6", (25.4, 51.8), (12.7, 10, "ESP32-C6-WROOM-1", 3.12), eye=(30, -112, 132))


def esp32():
    one_board("esp32", (27.94, 54.4), (13.97, 10, "ESP32-WROOM-32E", 3.12), eye=(30, -116, 136))


def c3():
    one_board("esp32c3", (18, 22.52), chip=(9, 12, "ESP32-C3"), z=0.4, eye=(16, -58, 66), to=(0, 0, 1))


def encoder(place, o, m, tall=26):
    """An EC11, `tall` to the end of its shaft."""
    box((12, 13.4, 6.4), (0, 0, 3.2), m["black"], o, 0.3, place)
    box((12.6, 11.4, 0.5), (0, 0, 6.6), m["steel"], o, 0.1, place)
    for y in (-1, 1):
        box((3, 0.5, 6), (0, y * 6.9, 3.6), m["steel"], o, 0.1, place)
    turned([(3.5, 6.7)] + [(3.5 - 0.25 * (i % 2), 7 + 0.35 * i) for i in range(14)] + [(3.0, 12.4), (3.0, tall), (2.6, tall + 0.4)], m["steel"], o, 48, place)


def small_knob(place, o, m, r_=8.2, high=13):
    """The plain aluminium knob these encoders are sold with, on the encoder's shaft; its line shows it turn."""
    base = place @ Matrix.Translation((0, 0, 12))
    encoder(place, o, m, 14)
    turned(r.knurl_profile(r_, 0, high), r.brushed("knob-side", "#9da1a7", True), o, 200, base)
    body = turned([(r_ - 2.6, high), (r_ - 2.6, high + 0.7), (r_ - 3, high + 1), (0.01, high + 1)], r.brushed("knob-top", "#d4d7db", True), o, 200)
    own = base.copy()
    own.translation *= MM
    body.matrix_local = own
    box((0.7, 4, 0.15), (0, r_ - 5.4, high + 1), m["black"], o, 0, base)
    mark("knob", o, base @ Matrix.Translation((0, 0, high + 0.8)), 2 * r_, 2 * r_)


def key(x, y, word, o, m, c, turn=0):
    """A mechanical switch as it is sold, without its cap."""
    at = lay(x, y, 3.2, turn)
    box((13.9, 13.9, 4.6), (0, 0, 2.7), c["skirt"], o, 0.4, at)
    box((15.6, 15.6, 1), (0, 0, 5.4), c["skirt"], o, 0.3, at)
    r.layers([(outline(14, 14, 0.6), 5.9), (outline(11, 11, 0.6), 11.5)], c["skirt"], o, at)
    stem = material("stem", "#c2261c", 0.36, edge=0.1)
    box((7.2, 5.6, 1.2), (0, 0, 11.8), stem, o, 0.2, at)
    for size in ((4.1, 1.25, 3.8), (1.25, 4.1, 3.8)):
        box(size, (0, 0, 13.6), stem, o, 0.12, at)
    turned([(2, -3), (2, 0.6)], c["skirt"], o, 32, at)
    for px, py in ((-3.8, 2.5), (2.5, 5.1)):
        box((1.0, 0.25, 3.4), (px, py, -1.2), m["gold"], o, 0, at)
    mark(word, o, at @ Matrix.Translation((0, 0, 11.5)), 14, 14)
    r.lettering(word, 2.6, m["silkscreen"], o, lay(x, y - 12.2, 0.05, turn), spacing=0.16)


WIRES = ["#b3241b", "#1c1d20", "#d9a514", "#2a62b8", "#2f8f4a", "#e8e6df", "#7a3fa0", "#d9661f"]


def wire(points, k, o):
    r.cable(points, material(f"wire{k}", WIRES[k % len(WIRES)], 0.4, edge=0), 1.25)


def dupont(x, y, z, o, m, turn=0):
    box((2.4, 13.5, 2.4), (0, 0, 0), m["black"], o, 0.15, lay(x, y, z, turn))


def ours(name, o, place, m):
    """Our own board, the file of pcb.py."""
    put(f"etere-{name}", o, place, m, r.HERE / name / "pcb/board.glb")


def posts(w, h, x, y, high, o, m, turn=0.0):
    ring_ = [(2.4 * math.cos(math.tau * i / 6), 2.4 * math.sin(math.tau * i / 6)) for i in range(6)]
    for i, j in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        at = lay(x, y, 0, turn) @ Matrix.Translation((i * w / 2, j * h / 2, 0))
        r.layers([(ring_, 0), (ring_, high)], m["gold"], o, at, 0)
        turned([(1.9, high + T), (1.9, high + T + 1.2), (1.4, high + T + 1.6), (0.01, high + T + 1.6)], m["steel"], o, 32, at)


def knob():
    m, o = table()
    c = r.panel_colours()
    ours("knob", o, corner(50, 40, 12, 0, -24, 8), m)
    posts(43, 33, -24, 8, 12, o, m)
    small_knob(lay(-29, 8, 12 + T), o, m)
    put("esp32c3", o, corner(18, 22.52, 1.0, -14, 22, -14), m)
    key(26, 20, "SCAN", o, m, c, -4)
    key(48, 18, "POWER", o, m, c, 5)
    for k in range(6):
        wire([(-25 + 2.54 * k, -8, 10), (-25 + 2.54 * k, -15, 8), (-16 + 2.3 * k, -30 - 1.2 * k, 1.2), (6 + 1.2 * k, -34 + 2.2 * k, 1.2), (12.0 + 0.6 * k, -20 + 2.54 * k, 3.4), (14.6 + 0.55 * k, -20.5 + 2.4 * k, 2.2)], k, o)
    for k, (x, y) in enumerate(((22, 23), (28.5, 25.5), (44.5, 21), (50.8, 23.6))):
        wire([(-4.5, 14 - 4 * k, 9), (2, 14 - 4 * k, 8), (8, 16 - 2 * k, 1.4), (x - 8, y + 6 - k, 1.4), (x - 2, y + 5, 1.6), (x, y, 1.2)], k + 2, o)
    o.matrix_world = Matrix.Rotation(math.radians(-8), 4, "Z")
    shoot("knob-board", (14, -190, 214), (4, 5, 9), 82)


def tft(o, m, x, y, z, turn=0.0, up=1):
    """The red 2.8 inch module: 86 x 50, the glass 57.6 x 43.2 alive."""
    at = lay(x, y, z, turn)
    red = material("tft", "#8f1414", 0.34, edge=0.1, Coat_Weight=0.6, Coat_Roughness=0.12)
    box((86, 50, T), (0, 0, T / 2), red, o, 0.25, at)
    for i in (-1, 1):
        for j in (-1, 1):
            turned([(1.6, T + 0.02), (2.6, T + 0.02), (2.6, T + 0.05), (1.6, T + 0.05)], m["pad"], o, 40, at @ Matrix.Translation((i * 40, j * 22, 0)))
            turned([(1.6, T + 0.05), (1.6, T + 0.09), (0.01, T + 0.09)], m["black"], o, 40, at @ Matrix.Translation((i * 40, j * 22, 0)))
    box((69.2, 50, 2.4), (4.6, 0, T + 1.4), m["black"], o, 0.35, at)
    box((69.4, 50.2, 1.6), (4.6, 0, T + 0.9), m["steel"], o, 0.3, at)
    box((67.6, 48.4, 0.5), (4.6, 0, T + 2.6), material("glass", "#050506", 0.08, edge=0.1), o, 0.2, at)
    picture(57.6, 43.2, lit("face", "dial.png", 1.25), at @ Matrix.Translation((4.6, 0, T + 2.9)) @ r.FLAT, o)
    for k in range(14):
        px, py = -40.5, 16.5 - 2.54 * k
        turned([(0.85, T + 0.02), (0.85, T + 0.06), (0.01, T + 0.06)], m["pad"], o, 24, at @ Matrix.Translation((px, py, 0)))
        box((0.64, 0.64, 9), (px, py, -2.6), m["gold"], o, 0, at)
    box((2.5, 35.5, 2.5), (-40.5, 0, -1.3), m["black"], o, 0.1, at)
    for k, words in enumerate("VCC GND CS RST DC SDI SCK LED SDO".split()):
        print_on(words, 1.0, -36.4, 16.5 - 2.54 * k, T + 0.02, o, m, at, ink="silkscreen")


def dial():
    m, o = table()
    c = r.panel_colours()
    ours("dial", o, corner(37, 58, 6, 0, -48, 6), m)
    put("esp32s3", o, corner(37, 58, 6 + T + 11, 0, -48, 6) @ Matrix.Translation((10.41, -1.14, 0)), m)
    print_on("ESP32-S3-WROOM-1", 1.15, -43.8, 24, 6 + T + 11 + T + 3.12, o, m)
    tft(o, m, 24, 22, 6, 0)
    small_knob(lay(-6, -27, 1.2), o, m, 9.5, 14)
    for k, word in enumerate(("POWER", "MODE", "SCAN", "SAVE")):
        key(20 + 19.5 * k, -24, word, o, m, c, (3, -2, 2, -3)[k])
    left = -48 - 18.5 + 3.3
    for k in range(8):
        y = 6 + 29 - 36.6 - 2.54 * k
        dupont(left, y, 13.5, o, m, 90)
        wire([(left - 7, y, 13.5), (left - 13, y, 12), (left - 15 + k * 0.8, y - 12, 1.4), (-58 + 2 * k, -33 - 1.5 * k, 1.4), (-32 + 1.5 * k, -34 + 3 * k, 1.4), (-26 + k, 0, 1.4), (-17.5, 38.5 - 2.54 * k, 2)], k, o)
    for k in range(4):
        x = 20 + 19.5 * k
        wire([(-34, 4 - 1.6 * k, 4), (-27, 1 - 1.6 * k, 1.4), (-20, -10 - 1.4 * k, 1.4), (8, -9 - 1.4 * k, 1.4), (x - 16, -8.5 - 1.4 * k, 1.4), (x - 5, -9 - 1.4 * k, 1.4), (x - 3.8, -21.5, 1.6)], k + 2, o)
    o.matrix_world = Matrix.Rotation(math.radians(-7), 4, "Z")
    shoot("dial-board", (22, -285, 330), (5, 2, 5), 90)


def embed():
    m, o = table()
    w, h = 88, 30.7
    # Behind: the side with the parts. In front: the one with the display.
    put("tembed", o, corner(w, h, 3, 0, 2, 25), m)
    print_on("ESP32-S3-WROOM-1", 1.15, 2 - 44 + 22, 25 + 2.8, 3 + T + 3.12, o, m)
    box((11.7, 5.8, 1.7), (2 - 44 + 40.5, 25 + 7.2, 3 + T + 0.85), m["steel"], o, 0.3)
    front = lay(-4, -14, 7)
    put("tembed", o, front @ Matrix.Rotation(math.pi, 4, "X") @ Matrix.Translation((-w / 2, h / 2, -T)), m)
    at = front @ Matrix.Translation((-44 + 34.7, 0, T))
    box((52, 27.6, 2.2), (-1.5, 0, 1.2), m["black"], o, 0.4, at)
    box((51, 26.6, 0.3), (-1.5, 0, 2.4), material("glass", "#050506", 0.08, edge=0.1), o, 0.1, at)
    picture(42.7, 22.7, lit("face", "embed.png", 1.15), at @ Matrix.Translation((0, 0, 2.6)) @ r.FLAT, o)
    turn_ = front @ Matrix.Translation((-44 + 72.7, 0, T))
    hot = ["#ff9a2e", "#ff8a1e"]
    glow = material("glow", hot[0], 0.4, edge=0, Emission_Color=r.srgb(hot[1]), Emission_Strength=2.2)
    for k in range(8):
        a = turn_ @ Matrix.Rotation(math.tau * k / 8, 4, "Z") @ Matrix.Translation((11.8, 0, 0))
        box((2, 2, 0.9), (0, 0, 0.45), m["white"], o, 0.1, a)
        box((1.4, 1.4, 0.1), (0, 0, 0.93), glow, o, 0.0, a)
    small_knob(turn_, o, m, 8.2, 12)
    o.matrix_world = Matrix.Rotation(math.radians(-14), 4, "Z")
    shoot("embed-board", (24, -210, 214), (0, 4, 5), 88)


def rotary():
    m, o = table()
    put("rotary", o, corner(46, 46, 2.4, 14, 27, 13), m)
    front = lay(-24, -7, 9, -10)
    put("rotary", o, front @ Matrix.Rotation(math.pi, 4, "X") @ Matrix.Translation((-23, 23, -T)), m)
    up = front @ Matrix.Translation((0, 0, T))
    # The encoder is a ring round the display: it is the outer part that turns.
    turned([(20.2, 0), (20.2, 2.6), (19.8, 3.0), (17.8, 3.0)], m["black"], o, 160, up)
    for a in (90, 210, 330):
        box((4, 2.4, 1), (0, 0, 0.5), m["steel"], o, 0.2, up @ Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Translation((20.8, 0, 0)))
    turned(r.knurl_profile(19.4, 3.0, 9.2), r.brushed("knob-side", "#9da1a7", True), o, 240, up)
    turned([(17.8, 9.0), (17.8, 10.2), (17.4, 10.5), (0.01, 10.5)], material("glass", "#050506", 0.08, edge=0.1), o, 200, up)
    picture(32.4, 32.4, lit("rotary.png", "rotary.png", 1.05), up @ Matrix.Translation((0, 0, 10.56)) @ r.FLAT, o, disc=True)
    mark("knob", o, up @ Matrix.Translation((0, 0, 9.6)), 40, 40)
    o.matrix_world = Matrix.Rotation(math.radians(-6), 4, "Z")
    shoot("rotary-board", (12, -170, 172), (1, 2, 5), 80)


def advance():
    """Standing the display up in front of its own back, as the T-Embed and the CrowPanel Rotary."""
    m, o = table()
    w, h = 84, 57
    put("advance", o, corner(w, h, 3, 0, 9, 33), m)
    print_on("ESP32-S3-WROOM-1", 1.15, 9 - w / 2 + 17, 33 + h / 2 - 21, 3 + T + 3.12, o, m)
    buzzer = lay(9 - w / 2 + 40.4, 33 + h / 2 - 43.6, 3 + T)
    box((8.5, 8.5, 3), (0, 0, 1.5), m["epoxy"], o, 0.3, buzzer)
    turned([(0.7, 3.01), (0.01, 3.01)], m["ink"], o, 24, buzzer)
    front = lay(-6, -32, 10, 0)
    put("advance", o, front @ Matrix.Rotation(math.pi, 4, "X") @ Matrix.Translation((-w / 2, h / 2, -T)), m)
    at = front @ Matrix.Translation((0, 0, T))
    box((69.4, 50, 3.4), (0, 0, 1.75), m["black"], o, 0.5, at)
    box((68.6, 49.2, 0.4), (0, 0, 3.5), material("glass", "#050506", 0.08, edge=0.1), o, 0.12, at)
    picture(57.6, 43.2, lit("face", "advance.png", 1.15), at @ Matrix.Translation((0, 0, 3.75)) @ r.FLAT, o)
    for x in (-1, 1):
        for y in (-1, 1):
            turned([(1.5, -14.6), (1.5, -T)], m["steel"], o, 24, at @ Matrix.Translation((x * (w / 2 - 3.4), y * (h / 2 - 3.4), 4.6)))
            turned([(2.6, -0.1), (2.6, 0.9), (2.2, 1.4), (0.01, 1.5)], m["steel"], o, 40, at @ Matrix.Translation((x * (w / 2 - 3.4), y * (h / 2 - 3.4), 0)))
    o.matrix_world = Matrix.Rotation(math.radians(-14), 4, "Z")
    shoot("advance-board", (30, -270, 278), (3, -1, 5), 74, 1.3)


def toroid(place, o, m, k):
    """A core wound with enamelled wire, standing."""
    core = material(f"core{k % 2}", ("#b8322a", "#c9b13a")[k % 2], 0.5, edge=0)
    upright = place @ Matrix.Translation((0, 0, 5.4)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    turned([(2.4, -1.6), (4.6, -1.6), (4.7, -1.4), (4.7, 1.4), (4.6, 1.6), (2.4, 1.6), (2.4, -1.6)], core, o, 72, upright)
    copper = material("enamel", "#a8501c", 0.25, 0.9, edge=0)
    points = []
    n = 14
    for i in range(n * 12 + 1):
        a, b = math.radians(-60 + 300 * i / (n * 12)), math.tau * i / 12
        rad = 3.55 + 1.55 * math.cos(b)
        p = upright @ Vector((rad * math.cos(a), rad * math.sin(a), 2.05 * math.sin(b)))
        points.append(tuple(p))
    curve = bpy.data.curves.new("winding", "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", 0.3 * MM, 4
    line = curve.splines.new("POLY")
    line.points.add(len(points) - 1)
    for p, q in zip(line.points, points):
        p.co = (*[v * MM for v in q], 1)
    x = bpy.data.objects.new("winding", curve)
    x.data.materials.append(copper)
    bpy.context.collection.objects.link(x)
    x.parent = o


def breadboard(o, m, place, columns=30):
    """The half size one, 82.5 x 54.5: its holes are the 400 that the drawings count, a to j and the two pairs of rails."""
    w, h, high = 82.5, 54.5, 8.5
    box((w, h, high), (0, 0, high / 2), m["white"], o, 0.8, place)
    box((w, 2.6, 0.1), (0, 0, high - 0.02), m["groove"], o, 0, place)
    points, faces = [], []
    for x, y in [(x, y) for _, x, y in holes(columns)]:
        k = len(points)
        points += [(x - 0.55, y - 0.55, high + 0.03), (x + 0.55, y - 0.55, high + 0.03), (x + 0.55, y + 0.55, high + 0.03), (x - 0.55, y + 0.55, high + 0.03)]
        faces.append((k, k + 1, k + 2, k + 3))
    r.solid("holes", points, faces, m["epoxy"], o, place)
    for y, colour in ((25.4, "minus"), (19.0, "red"), (-19.0, "minus"), (-25.4, "red")):
        box((74, 0.5, 0.04), (0, y, high + 0.02), m[colour], o, 0, place)
    for i, letter in enumerate("jihgfedcba"):
        for x in (-39.4, 39.4):
            r.lettering(letter, 1.3, m["ink"], o, place @ lay(x, ROWS[letter], high + 0.02), font="SemiBold")
    for n in range(5, columns + 1, 5):
        for y in (15.6, -15.6):
            r.lettering(str(n), 1.2, m["ink"], o, place @ lay(COLUMN(n), y, high + 0.02), font="SemiBold")


ROWS = {letter: (13.97 - 2.54 * i if i < 5 else 13.97 - 2.54 * i - 5.08) for i, letter in enumerate("jihgfedcba")}
RAILS = {"-t": 23.5, "+t": 20.96, "-b": -20.96, "+b": -23.5}
COLUMN = lambda n: -36.83 + 2.54 * (n - 1)


def holes(columns=30):
    out = [((letter, n), COLUMN(n), y) for letter, y in ROWS.items() for n in range(1, columns + 1)]
    return out + [((rail, n), COLUMN(n), y) for rail, y in RAILS.items() for n in range(1, columns) if n % 6]


def hole(at, letter, n):
    """Where the hole is, on the table: rails count like the columns."""
    x, y = COLUMN(n), {**ROWS, **RAILS}[letter]
    return at @ Vector((x, y, 8.5))


def oled(o, m, place, face):
    """The 0.96 inch module: 27.3 x 27.8, its four pins at the top, 128 x 64 dots on 21.7 x 10.9 mm. The origin is the middle of the row of pins, on the breadboard."""
    at = place @ Matrix.Translation((0, -12.4, 11))
    navy = material("oled", "#0d2350", 0.36, edge=0.1, Coat_Weight=0.6, Coat_Roughness=0.12)
    box((27.3, 27.8, 1.2), (0, 0, 0.6), navy, o, 0.2, at)
    box((26.7, 19.3, 1.4), (0, -1.2, 1.9), material("glass", "#050506", 0.08, edge=0.1), o, 0.12, at)
    box((26.7, 3.4, 0.2), (0, -9.4, 2.62), m["epoxy"], o, 0, at)
    picture(21.74, 10.87, lit("face", face, 1.3), at @ Matrix.Translation((0, 0.4, 2.66)) @ r.FLAT, o)
    for i in (-1, 1):
        for j in (-1, 1):
            turned([(1.1, 1.22), (1.9, 1.22), (1.9, 1.25), (1.1, 1.25)], m["pad"], o, 32, at @ Matrix.Translation((i * 11.6, j * 11.8, 0)))
            turned([(1.1, 1.24), (0.01, 1.24)], m["epoxy"], o, 32, at @ Matrix.Translation((i * 11.6, j * 11.8, 0)))
    box((10.2, 2.5, 2.5), (0, 0, 9.7), m["black"], o, 0.1, place)
    for k, words in enumerate(("GND", "VCC", "SCL", "SDA")):
        x = -3.81 + 2.54 * k
        box((0.64, 0.64, 13.4), (x, 0, 6.6), m["gold"], o, 0, place)
        turned([(0.9, 12.22), (0.9, 12.3), (0.4, 13), (0.01, 13)], m["tin"], o, 20, place @ Matrix.Translation((x, 0, 0)))
        print_on(words, 0.8, x, -2.3, 12.22, o, m, place, ink="silkscreen")


def encoder_module(o, m, place):
    """The KY-040: an encoder on a small board, 19 x 26, five pins towards the front."""
    box((19, 26, T), (0, 0, T / 2), material("ky", "#101216", 0.36, edge=0.1, Coat_Weight=0.6, Coat_Roughness=0.12), o, 0.3, place)
    small_knob(place @ Matrix.Translation((0, 3.4, T)), o, m, 7.6, 14)
    box((12.7, 2.5, 2.5), (0, -11.4, T + 1.25), m["black"], o, 0.1, place)
    for k, words in enumerate(("CLK", "DT", "SW", "+", "GND")):
        x = -5.08 + 2.54 * k
        box((0.64, 9, 0.64), (x, -14.6, T + 1.25), m["gold"], o, 0, place)
        print_on(words, 0.85, x, -8.7, T + 0.02, o, m, place, ink="silkscreen")
    for x in (-7.4, 7.4):
        box((1.6, 0.8, 0.5), (x, -8.8, T + 0.25), m["epoxy"], o, 0.05, place)


def usb_b(o, m, place):
    """The square socket of the Uno: 12 x 16 x 10.9, its mouth to the left, its origin in the middle of its foot."""
    box((16, 12, 10.9), (0, 0, 5.45), m["tin"], o, 0.35, place)
    box((0.4, 8.6, 7.9), (-7.95, 0, 5.6), m["epoxy"], o, 0.05, place)
    box((1.2, 5.6, 3.2), (-7.7, 0, 5.6), m["white"], o, 0.2, place)


# What goes where in circuit.json, said here with the same colours.
RED, BLACK, BLUE, GREEN, YELLOW, ORANGE, VIOLET = "#c22a1f", "#1a1b1e", "#1f6fd6", "#1d9a50", "#f0c419", "#e06a00", "#8a4bc9"
# The name of each wire: the pin it goes to, as circuit.json has it.
NET = {YELLOW: "SCL", GREEN: "SDA", BLUE: "CLK", VIOLET: "DT", ORANGE: "SW", RED: "VCC", BLACK: "GND"}


def lead(points, colour, o):
    """A wire that turns with the table it lies on."""
    before = set(bpy.data.objects)
    r.cable(points, material(f"wire-{colour}", colour, 0.42, edge=0), 1.5)
    for x in set(bpy.data.objects) - before:
        x.parent, x["part"] = o, f"wire:{NET[colour]}"


def jumper(points, colour, o, m):
    """A wire with a pin at each end: it goes up from its hole, over and down."""
    lead(points, colour, o)
    for p in (points[0], points[-1]):
        box((2.3, 2.3, 7), (p[0], p[1], p[2] + 3.6), m["black"], o, 0.2)


def arch(a, b, up, bend=0.0):
    """From one end to the other over the table, `up` high and `bend` to the side."""
    a, b = Vector(a), Vector(b)
    side = Vector((-(b - a).y, (b - a).x, 0)).normalized() * bend
    top = max(a.z, b.z) + up
    at = lambda k, z: tuple(a.lerp(b, k).xy + side.xy * math.sin(math.pi * k)) + (z,)
    return [tuple(a), (a.x, a.y, a.z + 8), at(0.16, top - 1.5), at(0.5, top), at(0.84, top - 1.5), (b.x, b.y, b.z + 8), tuple(b)]


def bench(o, m, bread, knob_at, face, first):
    """Display and knob, the same for the two boards: the display in the columns `first` to `first` + 3 of row i. Gives back the holes and the pins to be wired."""
    m.update(groove=material("groove", "#c9c3b3", 0.6, edge=0), minus=material("minus", "#2a62b8", 0.5, edge=0))
    breadboard(o, m, bread)
    middle = COLUMN(first) + 3.81
    oled(o, m, bread @ Matrix.Translation((middle, ROWS["i"], 8.5)), face)
    encoder_module(o, m, knob_at)
    pin = lambda k: tuple(knob_at @ Vector((-5.08 + 2.54 * k, -19.5, T + 1.25)))
    return lambda letter, n: tuple(hole(bread, letter, n)), pin


def to_knob(a, pin, colour, o, m, k, turn):
    """From a hole to a pin of the encoder, with a socket at that end."""
    x, y, z = pin
    way = Matrix.Rotation(math.radians(turn), 3, "Z") @ Vector((0, -1, 0))
    dupont(x + way.x * 5, y + way.y * 5, z, o, m, turn)
    out = [Vector((x, y, z)) + way * d for d in (11, 17)]
    a = Vector(a)
    lead([tuple(a), tuple(a + Vector((0, 0, 9))), tuple(a.lerp(out[1], 0.3).xy) + (a.z + 13 + k,), tuple(a.lerp(out[1], 0.75).xy) + (a.z + 4 + k,), tuple(out[1]), tuple(out[0])], colour, o)
    box((2.3, 2.3, 7), (a[0], a[1], a[2] + 3.6), m["black"], o, 0.2)


def d1mini():
    """On the breadboard: its rows in b and i, so that a and j stay free for the wires."""
    m, o = table()
    lacquer = materials("#0a2a5a")
    bread = lay(-14, 0, 0)
    at, pin = bench(o, m, bread, lay(-8, 71, 0), "oled.png", 22)
    # Its antenna to the right, the USB over the left edge: a quarter turn from how boards.py draws it.
    middle = bread @ Matrix.Translation((COLUMN(8.5), (ROWS["b"] + ROWS["i"]) / 2, 8.5 + 2.54 + 0.2))
    put("d1mini", o, middle @ Matrix.Rotation(-math.pi / 2, 4, "Z") @ Matrix.Translation((-12.8, 8.21 + 8.89, 0)), dict(m, **{k: v for k, v in lacquer.items() if k in ("soldermask", "copper", "via", "PCB")}))
    d1mini_rest(o, m, middle @ Matrix.Rotation(-math.pi / 2, 4, "Z") @ Matrix.Translation((-12.8, 8.21 + 8.89, 0)))
    # After the quarter turn the left row is the upper one, and the first pin is the farthest from the USB.
    up = dict(zip("RST A0 D0 D5 D6 D7 D8 3V3".split(), range(12, 4, -1)))
    down = dict(zip("TX RX D1 D2 D3 D4 GND 5V".split(), range(12, 4, -1)))
    jumper(arch(at("j", up["3V3"]), at("+t", 3), 12), RED, o, m)
    jumper(arch(at("a", down["GND"]), at("-b", 9), 12), BLACK, o, m)
    jumper(arch(at("-b", 29), at("-t", 29), 16, -5), BLACK, o, m)
    jumper(arch(at("j", 22), at("-t", 21), 11), BLACK, o, m)
    jumper(arch(at("j", 23), at("+t", 25), 11), RED, o, m)
    jumper(arch(at("a", down["D1"]), at("j", 24), 22, 6), YELLOW, o, m)
    jumper(arch(at("a", down["D2"]), at("j", 25), 25, 3), GREEN, o, m)
    for k, (hole_, colour) in enumerate(((at("j", up["D5"]), BLUE), (at("j", up["D6"]), VIOLET), (at("j", up["D7"]), ORANGE), (at("+t", 15), RED), (at("-t", 16), BLACK))):
        to_knob(hole_, pin(k), colour, o, m, 1.2 * k, 0)
    o.matrix_world = Matrix.Rotation(math.radians(-9), 4, "Z")
    shoot("d1mini", (18, -205, 222), (-14, 22, 7), 69, 1.4)


def uno_rest(o, m, place):
    """What KiCad has no model of, and its large words."""
    usb_b(o, m, place @ Matrix.Translation((1.6, -15.2, T)))
    print_on("UNO R3", 3.4, 46.4, -22.6, T + 0.03, o, m, place, ink="silkscreen")
    print_on("ATMEGA328P-PU", 1.5, 45.6, -38.4, T + 7.68, o, m, place, ink="silkscreen")


def uno():
    m, o = table()
    lacquer = materials("#05454c")
    own = dict(m, **{k: v for k, v in lacquer.items() if k in ("soldermask", "copper", "via", "PCB")})
    top = corner(68.58, 53.34, 4, 0, -56, 4)
    put("uno", o, top, own)
    uno_rest(o, m, top)
    at, pin = bench(o, m, lay(34, 4, 0), lay(-20, 73, 0), "oled.png", 10)
    socket = lambda x, y: tuple(top @ Vector((x, -y, T + 8.5)))
    low, high = 50.8, 2.54
    x_of = {**{s: 27.94 + 2.54 * i for i, s in enumerate("NC IOREF RST 3V3 5V GND GND2 VIN".split())}, **{f"A{i}": 50.8 + 2.54 * i for i in range(6)}}
    d_of = {str(7 - i): 45.72 + 2.54 * i for i in range(8)}
    jumper(arch(socket(x_of["5V"], low), at("+b", 2), 16, -7), RED, o, m)
    jumper(arch(socket(x_of["GND"], low), at("-b", 3), 13, -5), BLACK, o, m)
    jumper(arch(at("+b", 28), at("+t", 28), 15, -4), RED, o, m)
    jumper(arch(at("-b", 29), at("-t", 29), 17, -4), BLACK, o, m)
    jumper(arch(at("j", 10), at("-t", 8), 11), BLACK, o, m)
    jumper(arch(at("j", 11), at("+t", 13), 11), RED, o, m)
    jumper(arch(socket(x_of["A5"], low), at("j", 12), 26, 5), YELLOW, o, m)
    jumper(arch(socket(x_of["A4"], low), at("j", 13), 29, 9), GREEN, o, m)
    for k, (hole_, colour) in enumerate(((socket(d_of["2"], high), BLUE), (socket(d_of["3"], high), VIOLET), (socket(d_of["4"], high), ORANGE), (at("+t", 3), RED), (at("-t", 4), BLACK))):
        to_knob(hole_, pin(k), colour, o, m, 1.2 * k, 0)
    o.matrix_world = Matrix.Rotation(math.radians(-7), 4, "Z")
    shoot("uno", (20, -290, 300), (-9, 21, 7), 76, 1.4)


def both_sides(name, size, colour, rest, eye, lens):
    """The board alone, from above and from behind."""
    m, o = table()
    m.update({k: v for k, v in materials(colour).items() if k in ("soldermask", "copper", "via", "PCB")})
    w, h = size
    for place in (corner(w, h, 9, 0, -w / 2 - 4), lay(w / 2 + 4, 0, 9 + 6) @ Matrix.Rotation(math.pi, 4, "Y") @ Matrix.Translation((-w / 2, h / 2, 0))):
        put(name, o, place, m)
        rest(o, m, place)
    o.matrix_world = Matrix.Rotation(math.radians(-10), 4, "Z")
    shoot(f"{name}-board", eye, (0, 0, 9), lens, 1.4)


def d1mini_rest(o, m, place):
    print_on("ESP8266MOD", 1.2, 12.8, -14.6, T + 3.3, o, m, place)


def d1mini_board():
    both_sides("d1mini", (25.6, 34.2), "#0a2a5a", d1mini_rest, (16, -112, 122), 66)


def uno_board():
    both_sides("uno", (68.58, 53.34), "#05454c", uno_rest, (30, -230, 250), 62)


def pi_zero(o, m, place):
    """A computer the size of a stick of gum: 65 x 30, its middle at the origin of `place`."""
    green = material("pi", "#0f4a2a", 0.34, edge=0.1, Coat_Weight=0.6, Coat_Roughness=0.12)
    r.layers([(outline(65, 30, 3), 0), (outline(65, 30, 3), T)], green, o, place)
    box((14, 14, 1.3), (-3, -1, T + 0.65), m["can"], o, 0.2, place)
    box((12, 11, 1.4), (-23, 1, T + 0.7), m["steel"], o, 0.3, place)
    box((11, 9, 3.2), (-20, -11.5, T + 1.6), m["steel"], o, 0.5, place)
    for x in (8.9, 21.5):
        box((7.6, 5.4, 2.6), (x, -12.8, T + 1.3), m["steel"], o, 0.5, place)
    box((12, 11, 1.0), (14, 0.5, T + 0.5), m["can"], o, 0.2, place)
    for k in range(20):
        for j in range(2):
            turned([(0.85, T + 0.02), (0.85, T + 0.4), (0.4, T + 0.9), (0.01, T + 0.9)], m["tin"], o, 16, place @ Matrix.Translation((-24.1 + 2.54 * k, 10.2 + 2.54 * j, 0)))
    for k in range(26):
        x, y = -14 + (k * 7.3) % 40, -8 + (k * 3.7) % 14
        if not (-11 < x < 5 and -9 < y < 7) and not (7 < x < 21 and -6 < y < 7):
            box((1.0, 0.5, 0.5), (x, y, T + 0.25), m["white"] if k % 2 else m["black"], o, 0.05, place)
    for i in (-1, 1):
        for j in (-1, 1):
            turned([(1.4, T + 0.01), (2.4, T + 0.01), (2.4, T + 0.04), (1.4, T + 0.04)], m["pad"], o, 40, place @ Matrix.Translation((i * 29, j * 11.5, 0)))
            turned([(1.4, T + 0.04), (1.4, T + 0.08), (0.01, T + 0.08)], m["black"], o, 40, place @ Matrix.Translation((i * 29, j * 11.5, 0)))


def zbitx():
    m, o = table()
    m = dict(m, **{k: v for k, v in materials("#061a3c").items() if k in ("soldermask", "copper", "via", "PCB")})
    w, h = 146, 84
    top = corner(w, h, 8, 0, 6, 46)
    put("zbitx", o, top, m)
    posts(138, 76, 6, 46, 8, o, m)
    on = lambda x, y, z=0: top @ Matrix.Translation((x, -y, T + z))
    for i in range(4):
        for k in range(3):
            toroid(on(14 + 12.2 * k, 11 + 9.6 * i), o, m, i)
    for k, (x, y) in enumerate(((71, 20), (62, 24), (80, 24))):
        toroid(on(x, y), o, m, k)
    # The two finals lean on their heat sink.
    for k in range(13):
        box((1.2, 7, 17), (53 + 3 * k, -4.2, 8.5), m["black"], o, 0.1, top @ Matrix.Translation((0, 0, T)))
    box((38, 1.6, 17), (71, -7.6, 8.5), m["black"], o, 0.2, top @ Matrix.Translation((0, 0, T)))
    pi_zero(o, m, on(110, 47, 10))
    box((51, 5.2, 8.5), (110, -33, 4.4), m["black"], o, 0.2, top @ Matrix.Translation((0, 0, T)))
    at = lay(-16, -36, 12, 0)
    black = material("panel", "#0b0c0e", 0.34, edge=0.1, Coat_Weight=0.6, Coat_Roughness=0.12)
    box((98, 58, T), (0, 0, T / 2), black, o, 0.3, at)
    box((86, 55, 3.2), (0, 0, T + 1.6), m["steel"], o, 0.4, at)
    box((84.6, 53.6, 0.6), (0, 0, T + 3.3), material("glass", "#050506", 0.08, edge=0.1), o, 0.2, at)
    picture(73.4, 48.9, lit("face", "zbitx.png", 1.25), at @ Matrix.Translation((0, 0, T + 3.7)) @ r.FLAT, o)
    small_knob(lay(56, -36, 1.2), o, m, 11, 15)
    for k in range(10):
        wire([(-52 + 1.3 * k, -6, 10), (-52 + 1.3 * k, 0, 9), (-52 + 1.3 * k, 6, 10)], k, o)
    for k in range(4):
        wire([(50 + 2 * k, -28, 2), (46 + 2 * k, -14, 1.4), (30 + 2 * k, -8 + k, 1.4), (26 + 2 * k, 4, 6)], k, o)
    o.matrix_world = Matrix.Rotation(math.radians(-7), 4, "Z")
    shoot("zbitx-board", (26, -330, 372), (4, 8, 4), 84)


def lying(name, size, x, far, second=14):
    """The two sides of a board of ours, for its page."""
    m, o = table()
    ours(name, o, corner(*size, 6, 4, -x, 0), m)
    ours(name, o, lay(x, 2, second, -5) @ Matrix.Rotation(math.pi, 4, "Y") @ Matrix.Translation((-size[0] / 2, size[1] / 2, 0)), m)
    shoot(f"{name}-pcb", (0, -0.42 * far, 0.9 * far), (0, 0, 2), 88, 2.4)


def switch(x, y, word, c, o):
    """An MX switch out of the plate, with its cap beside it."""
    at = lay(x, y, 0, 6)
    box((13.9, 13.9, 5), (0, 0, 5.8), c["skirt"], o, 0.4, at)
    box((15.6, 15.6, 1), (0, 0, 8.8), c["skirt"], o, 0.3, at)
    r.layers([(outline(14, 14, 0.6), 9.3), (outline(11, 11, 0.6), 14.9)], c["skirt"], o, at)
    stem = material("stem", "#b3221a", 0.4, edge=0)
    box((7.2, 5.6, 1), (0, 0, 15.2), stem, o, 0.2, at)
    for size in ((4, 1.2, 3.6), (1.2, 4, 3.6)):
        box(size, (0, 0, 17), stem, o, 0.1, at)
    turned([(2, 0.4), (2, 4)], c["skirt"], o, 32, at)
    r.keycap(word, c, o, lay(x, y - 25, 0, -4), 0)


def screws(x, y, c, o, n=4):
    for k in range(n):
        at = lay(x + 9 * k, y, 2.8, 8 * k) @ Matrix.Rotation(math.pi / 2, 4, "X")
        turned([(1.45, 0), (1.45, 10), (2.8, 10), (2.8, 11.4), (2.2, 12), (0.01, 12)], c["metal"], o, 40, at)


def cord(x, y, c, round_=26):
    """A USB cable, coiled, with its plug."""
    turns = [(x + (round_ - k * 0.09) * math.cos(k * math.pi / 4), y + (round_ - k * 0.09) * math.sin(k * math.pi / 4), 1.8 + k * 0.16) for k in range(26)]
    r.cable([(x + 2, y - round_ - 8, 3), (x - 12, y - round_ + 4, 2.5), (x + round_ * 0.7, y - round_ * 0.7, 2)] + turns, c["cable"])
    box((12, 22, 7), (x + 3, y - round_ - 18, 4), c["cable"], None, 2)
    box((8.4, 8, 2.6), (x + 3, y - round_ - 32, 4), c["metal"], None, 1.2)


def plate(name, x, y, c):
    o = r.group()
    r.faceplate(name, c, o, bare=True)
    at = lay(x, y) @ r.FLAT
    at.translation *= MM
    o.matrix_world = at


def knob_parts():
    m, o = table()
    c = r.panel_colours()
    r.stl("knob/case/shell.stl", c["shell"], lay(-222, 12, 50) @ r.FLAT @ r.of_shell(128), o)
    r.stl("knob/case/back.stl", c["shell"], lay(-222, -92), o)
    plate("knob", -72, 16, c)
    r.stl("knob/case/knob.stl", c["skirt"], lay(92, 58), o)
    r.stl("knob/case/cap.stl", c["turned"], lay(150, 58), o)
    switch(92, 4, "SCAN", c, o)
    switch(126, 4, "POWER", c, o)
    ours("knob", o, corner(50, 40, 6, 0, -40, -52), m)
    encoder(lay(-45, -52, 6 + T), o, m)
    put("esp32c3", o, corner(18, 22.52, 1, 0, 16, -52), m)
    screws(48, -58, c, o)
    cord(190, -20, c, 24)
    shoot("knob-parts", (-8, -384, 930), (-8, 14, 0), 71, 2.0)


def dial_parts():
    m, o = table()
    c = r.panel_colours()
    r.stl("dial/case/shell.stl", c["shell"], lay(-300, 14, 58) @ r.FLAT @ r.of_shell(190), o)
    r.stl("dial/case/back.stl", c["shell"], lay(-300, -124), o)
    plate("dial", -84, 22, c)
    r.stl("dial/case/knob.stl", c["skirt"], lay(140, 96), o)
    r.stl("dial/case/cap.stl", c["turned"], lay(198, 96), o)
    r.stl("dial/case/bezel.stl", c["bezel"], lay(-48, -28), o)
    tft(o, m, 44, -28, 4)
    ours("dial", o, corner(37, 58, 4, 0, -60, -98), m)
    put("esp32s3", o, corner(25.4, 62.74, 10.4, 0, -14, -98), m)
    encoder(lay(26, -92), o, m)
    screws(56, -98, c, o)
    for i, (_, _, word) in enumerate(r.PANELS["dial"]["keys"]):
        switch(130 + 30 * i, 40, word, c, o)
    cord(190, -58, c, 30)
    shoot("dial-parts", (-34, -408, 1000), (-34, 4, 0), 67, 2.0)


SCENES = dict(d1mini=d1mini, uno=uno, **{"d1mini-board": d1mini_board, "uno-board": uno_board}, esp32s3=s3, esp32c3=c3, esp32c6=c6, esp32=esp32, zbitx=zbitx, embed=embed, rotary=rotary, advance=advance, dial=dial, knob=knob, **{"knob-parts": knob_parts, "dial-parts": dial_parts})
SCENES["knob-pcb"] = lambda: lying("knob", (50, 40), 30, 320)
SCENES["dial-pcb"] = lambda: lying("dial", (37, 58), 26, 262)
if __name__ == "__main__":
    for name in r.WANTED or SCENES:
        r.start()
        SCENES[name]()
