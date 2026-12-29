#!/usr/bin/env python3
"""The printed parts of the Knob, the Dial and the SDR: hardware/<build>/case/*.stl, and a picture of each.

    pip install manifold3d numpy pillow fonttools && hardware/case.py

Where things sit on the front is in front.py, the metal plate in plate.py. Millimetres. The shell is printed with its front on the bed, so nothing needs supports. Drawn as seen from the front: x to
the right, y up, z going away. That is a mirror image of a real thing, so print_way() turns the shell the right way round.
The plate lies on the front, so its own face is at z = -PLATE. The front leans back 20 degrees once it stands on its base.
"""
import math
import struct
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, Manifold
from PIL import Image, ImageDraw

from front import CAP, KNOB, PANELS, PLATE, SKIRT, screws
from plate import LIP, SOCKET, SWITCH, cuts, flat, lettering

HERE = Path(__file__).resolve().parent
LEAN = math.tan(math.radians(20))
FRONT, WALL, BACK, ROUND = 2.8, 2.4, 2.8, 4
POST, SCREW = 8, 2.6       # an M3 bites into 2.6
ENCODER = 7.3              # hole for an M7 bushing
KEY = 17                   # room in the printed front round an MX switch, which clips in the plate
DEEP = 8.5                 # of the plate's screws in the case: M3 x 8

# Heights over the plate's face. MX switches: Cherry's drawing (NOTES.md). Pressed, the cap comes down 4 and must clear the flange.
STEM, HOUSING, TRAVEL = 10.2, 6.6, 4
LOW, ROOF, TOP_OF_CAP = 5.4, 11.0, 12.4
# The tuning knob. An EC11's shaft ends 20 from the printed front; its flat, 10 long, begins on a shoulder the knob rests on.
SHAFT, FLAT = 20 - FRONT - PLATE, 10
SKIRT_TOP, SEAT, METAL_TOP = 12.4, 11.0, 18.3

# What is behind the front. The boards of pcb.py keep their place against the encoder and against the ESP32 board.
INSIDE = {
    "knob": dict(board=dict(size=(18, 22.5), at=(43, 42), stands=True)),
    "dial": dict(board=dict(size=(62.74, 25.4), at=(155.8, 58), stands=False)),
}
BUILDS = {name: dict(PANELS[name], **inside) for name, inside in INSIDE.items()}


def glass(b):
    """Lower left corner of the display's board. MSP2807: 86 x 50, header at the left. Lit 57.6 x 43.2, 9.3 from the right edge, 3.4 from below."""
    x, y, w, h = b["window"]
    return x + w / 2 + 9.3 - 86, y - h / 2 - 3.4


def block(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def rod(x, y, z0, z1, d, d2=None):
    return Manifold.cylinder(z1 - z0, d / 2, (d2 or d) / 2, 64).translate([x, y, z0])


def around(x, y, w, h, r, z0, z1):
    """A box with rounded corners about x, y."""
    return Manifold.extrude(CrossSection.square([w - 2 * r, h - 2 * r], True).offset(r, quality=48), z1 - z0).translate([x, y, z0])


def wedge(w, h, d, inset, z0):
    """A rounded box whose base comes in as it goes back."""
    r = max(ROUND - inset, 0.6)
    flat = CrossSection.square([w - 2 * inset - 2 * r, h - 2 * inset - 2 * r]).translate([inset + r, inset + r]).offset(r, quality=48)
    body = Manifold.extrude(flat, d - z0).translate([0, 0, z0])
    # Everything above the leaning floor.
    floor = CrossSection([[[inset, z0], [h, z0], [h, d], [d * LEAN + inset, d], [z0 * LEAN + inset, z0]]] if z0 else [[[0, 0], [h, 0], [h, d], [d * LEAN, d]]])
    keep = Manifold.extrude(floor, w).rotate([90, 0, 90])
    return body ^ keep


def posts(w, h, d):
    low, edge = d * LEAN + WALL + POST / 2, WALL + POST / 2
    return [(x, y) for x in (edge, w - edge) for y in (low, h - edge)]


def shell(b):
    w, h, d = b["size"]
    part = wedge(w, h, d, 0, 0) - wedge(w, h, d + 0.01, WALL, FRONT)
    for x, y in posts(w, h, d):
        part += (block(x - POST / 2 - 0.5, x + POST / 2 + 0.5, y - POST / 2, y + POST / 2, FRONT - 0.1, d) - rod(x, y, d - 14, d + 1, SCREW)) ^ wedge(w, h, d, 0.5, 0)
    for x, y in screws(w, h):
        part += rod(x, y, FRONT - 0.1, DEEP + 1.5, POST) ^ wedge(w, h, d, 0.5, 0)
        part -= rod(x, y, -1, DEEP, SCREW)
    x, y = b["knob"]
    part -= rod(x, y, -1, FRONT + 1, ENCODER)
    # The encoder's little tab, so that it does not turn.
    part -= block(x - 7.4, x - 5.4, y - 1.2, y + 1.2, FRONT - 1.4, FRONT + 1)
    for x, y, _ in b["keys"]:
        part -= around(x, y, KEY, KEY, 1, -1, FRONT + 1)
    if "window" in b:
        x, y, ww, wh = b["window"]
        part -= around(x, y, ww + 1, wh + 1, 0.3, -1, FRONT + 1)
        # Its holes: 76.08 x 44, 3 from the right edge.
        x, y = glass(b)
        for sx in (x + 86 - 3, x + 86 - 3 - 76.08):
            for sy in (y + 3, y + 47):
                part += rod(sx, sy, FRONT - 0.1, FRONT + 4.2, 5.8) - rod(sx, sy, FRONT + 0.2, FRONT + 5, 2.1)
    if not b["board"]["stands"]:
        # Room for the USB plug, on the right side.
        y = b["board"]["at"][1]
        part -= block(w - WALL - 1, w + 1, y - 13.5, y + 13.5, d - 12, d + 1)
    return part


def back(b):
    """Outer face on the bed, z towards the front: this one is already the right way round."""
    w, h, d = b["size"]
    low = d * LEAN
    r = ROUND
    flat = CrossSection.square([w - 2 * r, h - low - 2 * r]).translate([r, low + r]).offset(r, quality=48)
    part = Manifold.extrude(flat, BACK)
    for x, y in posts(w, h, d):
        part -= rod(x, y, -1, BACK + 1, 3.4) + rod(x, y, -0.01, 1.8, 6.4, 3.4)
    (bw, bl), (x, y) = b["board"]["size"], b["board"]["at"]
    if b["board"]["stands"]:
        # The little board stands on its USB socket, held by a tie to an upright.
        up = 26
        part += block(x - bw / 2 - 2, x + bw / 2 + 2, y - 7, y - 4.6, BACK - 0.1, BACK + up)
        for side in (-1, 1):
            edge = x + side * (bw / 2 + 1.15)
            part += block(edge - 0.85, edge + 0.85, y - 7, y - 1.5, BACK - 0.1, BACK + up)
        part -= block(x - bw / 2 - 5, x + bw / 2 + 5, y - 4.61, y - 1.4, BACK + 14, BACK + 17.2) + block(x - 6, x + 6, y - 3.4, y + 4.4, -1, BACK + 1)
    else:
        # Lying with its pins towards the front, sockets towards the plate.
        for k in (-22, 14):
            part += block(x + k - 4, x + k + 4, y - bl / 2 + 2.8, y + bl / 2 - 2.8, BACK - 0.1, BACK + 6)
            part -= block(x + k - 1.8, x + k + 1.8, y - bl / 2, y + bl / 2, BACK + 2, BACK + 3.8)
        for side in (-1, 1):
            edge = y + side * (bl / 2 + 1.2)
            part += block(x - 26, x - 18, edge - 0.9, edge + 0.9, BACK - 0.1, BACK + 7.4)
    return part


def print_way(part, w):
    return part.mirror([1, 0, 0]).translate([w, 0, 0])


def ribbed(r, deep):
    """72 ribs, as render.py draws them."""
    ring = [(math.tau * i / 576, deep * max(0, math.cos(math.tau * i / 8)) ** 0.6) for i in range(576)]
    return CrossSection([[((r - cut) * math.cos(a), (r - cut) * math.sin(a)) for a, cut in ring]])


def knob():
    """The black skirt of the tuning knob, z from the plate's face. Printed standing on its lower edge."""
    part = Manifold()
    for r, deep, z0, z1, r1 in ((SKIRT, 0.55, 1, 9.5, SKIRT), (SKIRT, 0.55, 9.5, 10.6, SKIRT - 0.7), (SKIRT - 0.7, 0.44, 10.6, 12.2, SKIRT - 4.5)):
        part += Manifold.extrude(ribbed(r, deep), z1 - z0 + 0.001, scale_top=(r1 / r, r1 / r)).translate([0, 0, z0])
    part += rod(0, 0, 12.2, SKIRT_TOP, 2 * SKIRT - 9.2, 2 * SKIRT - 10.2)
    part -= rod(0, 0, SEAT, SKIRT_TOP + 1, 2 * KNOB + 0.3)
    # Over the nut, then a cone that needs no support, up to where the flat of the shaft begins.
    step = SHAFT - FLAT
    part -= rod(0, 0, 0, 1.8, 14) + rod(0, 0, 1.79, step + 0.05, 14, 6.4)
    return part - (rod(0, 0, step - 0.1, SEAT + 1, 6.2) - block(1.6, 5, -5, 5, step, SEAT + 2))


def cap():
    """The metal on the knob, as the lathe leaves it: glued in the skirt, the end of the shaft in its back."""
    part = rod(0, 0, SEAT, METAL_TOP - 0.9, 2 * KNOB) + rod(0, 0, METAL_TOP - 0.9, METAL_TOP, 2 * KNOB, 2 * KNOB - 1.8)
    part -= rod(0, 0, SEAT - 1, SHAFT + 0.6, 6.6)
    a, r = math.radians(125), 4.6
    return part - Manifold.sphere(9, 128).translate([(KNOB - 6.6) * math.cos(a), (KNOB - 6.6) * math.sin(a), METAL_TOP + math.sqrt(81 - r * r)])


def keycap(word):
    """1.25u, flat, z from the plate's face. Printed with its top on the bed: the letters are 0.5 deep, to be filled with white."""
    w, h = CAP
    slab = lambda inset, r, z: around(0, 0, w - inset, h - inset, r, z - 0.01, z)
    part = Manifold.batch_hull([slab(0, 2.0, LOW + 0.01), slab(0, 2.0, 10.3), slab(0.5, 1.9, 11.5), slab(1.3, 1.7, 12.2), slab(2.4, 1.4, TOP_OF_CAP)])
    part -= Manifold.batch_hull([around(0, 0, w - 2.4, h - 2.4, 1, LOW - 1, 10.3), around(0, 0, w - 4, h - 4, 1, 10.3, ROOF)])
    # The stem goes 3.6 into its socket, and the cap rests on it.
    socket = block(-2.05, 2.05, -0.65, 0.65, 0, STEM) + block(-0.6, 0.6, -2.05, 2.05, 0, STEM)
    part += rod(0, 0, STEM - 3.5, ROOF + 0.1, 5.6) - socket
    # Fonts go round their letters clockwise.
    letters = CrossSection([path[::-1] for path in lettering(word, 0, 0, 3.1, "middle", 0.14, "Bold")])
    engraved = part - Manifold.extrude(letters, 1).translate([0, 0, TOP_OF_CAP - 0.5])
    assert abs(part.volume() - engraved.volume() - 0.5 * letters.area()) < 0.01 and letters.area() > 1, f"{word} is not in its cap"
    return engraved


def bezel(b):
    """The black frame round the display, z from the plate's face. Its lip finds the plate's window; tape or glue holds it. Printed face down."""
    _, _, bw, bh = b["bezel"]
    _, _, w, h = b["window"]
    slab = lambda dw, dh, r, z: around(0, 0, dw, dh, r, z - 0.01, z)
    part = Manifold.batch_hull([slab(bw, bh, 3, 0.01), slab(bw, bh, 3, 2.0), slab(bw - 1, bh - 1, 2.6, 2.5)])
    part += around(0, 0, w + 1 + 2 * LIP - 0.4, h + 1 + 2 * LIP - 0.4, 0.9, 0.3 - PLATE, 0.1)
    part -= Manifold.batch_hull([slab(w + 6, h + 6, 1.8, 2.52), slab(w + 1, h + 1, 0.6, 0.05)])
    return part - around(0, 0, w + 1, h + 1, 0.6, -PLATE, 1)


def metal(name):
    """The plate of plate.py, on the front."""
    outline, *holes = [CrossSection([flat(c)]) for c in cuts(name)]
    for hole in holes:
        outline -= hole
    return Manifold.extrude(outline, PLATE).translate([0, 0, -PLATE])


def on_plate(part, x=0, y=0, down=0.0):
    """From heights over the plate's face to the case's z, which goes the other way."""
    return part.mirror([0, 0, 1]).translate([x, y, down - PLATE])


def switch():
    """An MX at its largest, z from the plate's face, with 4 mm for the wires on its pins."""
    body = around(0, 0, 13.9, 13.9, 0.5, -5, 0.1) + around(0, 0, 15.6, 15.6, 0.5, 0, 1) + block(-7, 7, -7, 7, -12.3, -5)
    top = Manifold.batch_hull([around(0, 0, 14.2, 14.2, 0.5, 0.9, 1), around(0, 0, 11, 11, 0.5, HOUSING - 0.1, HOUSING)])
    # The slider goes down in its well, and the cap's socket follows it.
    return body + top - block(-3.6, 3.6, -2.8, 2.8, HOUSING - TRAVEL, HOUSING + 1)


# The SDR: a tray and a lid around a 150 x 100 mm copper clad board. x to the right, y to the back, z up.
# Aerial and filter switch at the left end, with ROOM behind them, USB at the right end.
# The left end is a flat wall for the metal plate: four M3 go through it, the lower two into the tray, the upper two into the lid.
BOARD, ROOM, STAND, ABOVE = (150, 100, 1.6), 30.2, 5, 23.4
LONG, WIDE = ROOM + BOARD[0] + 1 + 2 * WALL, BOARD[1] + 1 + 2 * WALL
TALL = BACK + STAND + BOARD[2] + ABOVE
LEFT, NEAR, TOP = WALL + ROOM + 0.5, WALL + 0.5, BACK + STAND + BOARD[2]    # the board's corner, and its upper face
EAR = 8


# On the end wall as seen from outside, x of front.py runs against y.
AT_END = [(WIDE - x, z) for x, z in screws(WIDE, TALL + WALL)]
AERIAL, FILTER = [(WIDE - PANELS["sdr"][k][0], PANELS["sdr"][k][1]) for k in ("aerial", "knob")]


def bar():
    """The whole box: rounded along its length, flat at the ends."""
    r = ROUND
    end = CrossSection.square([WIDE - 2 * r, TALL + WALL - 2 * r]).translate([r, r]).offset(r, quality=48)
    return Manifold.extrude(end, LONG).rotate([90, 0, 90])


def across(x0, x1, y, z, d):
    """A round bar along x."""
    return Manifold.cylinder(x1 - x0, d / 2, d / 2, 64).rotate([0, 90, 0]).translate([x0, y, z])


def ears():
    """The lid's four blocks, each held by a screw from the end walls."""
    gap = WALL + 0.2
    return [(x, y) for x in (gap, LONG - gap - EAR) for y in (gap, WIDE - gap - EAR)]


def tray():
    part = bar() ^ block(0, LONG, 0, WIDE, 0, TALL)
    part -= block(WALL, LONG - WALL, WALL, WIDE - WALL, BACK, TALL + 1)
    for x in (5, BOARD[0] - 5):
        for y in (5, BOARD[1] - 5):
            part += rod(LEFT + x, NEAR + y, BACK - 0.1, BACK + STAND, 7) - rod(LEFT + x, NEAR + y, 1.2, BACK + STAND + 1, SCREW)
    part -= across(-1, WALL + 1, *AERIAL, SOCKET) + across(-1, WALL + 1, *FILTER, SWITCH)
    # Both sockets of the DevKitC, soldered flat or on a strip.
    part -= block(LONG - WALL - 1, LONG + 1, WIDE / 2 - 13.5, WIDE / 2 + 13.5, TOP + 1.5, TOP + 18)
    for y, z in AT_END:
        if z > TALL / 2:
            part -= across(-1, WALL + 1, y, z, 3.4) + across(LONG - WALL - 1, LONG + 1, y, z, 3.4)
        else:
            side = 0 if y < WIDE / 2 else WIDE - 9
            part += block(WALL - 0.1, DEEP + 1.5, side, side + 9, BACK - 0.1, 9) ^ bar()
            part -= across(-1, DEEP, y, z, SCREW)
    return part


def lid():
    """In its place on the tray. Printed upside down."""
    part = bar() ^ block(0, LONG, 0, WIDE, TALL, TALL + WALL)
    for x, y in ears():
        part += block(x, x + EAR, y, y + EAR, TALL - EAR, TALL + 0.1)
    for y, z in AT_END:
        if z > TALL / 2:
            part -= across(WALL, LONG - WALL, y, z, SCREW)
    return part


def sdr_inside():
    """What goes in, at its largest."""
    yield "board", block(LEFT, LEFT + BOARD[0], NEAR, NEAR + BOARD[1], BACK + STAND, TOP)
    yield "ESP32", block(LONG - WALL - 0.6 - 62.74, LONG - WALL - 0.6, WIDE / 2 - 12.7, WIDE / 2 + 12.7, TOP + 0.1, TOP + 18)
    yield "aerial socket", across(WALL + 0.05, WALL + 25, *AERIAL, 15)
    yield "switch", across(WALL + 0.05, WALL + 27, *FILTER, 27)
    for x in (5, BOARD[0] - 5):
        for y in (5, BOARD[1] - 5):
            yield f"screw {x} {y}", rod(LEFT + x, NEAR + y, TOP + 0.05, TOP + 3.2, 6)
    # From the plate's x and y, heights outwards, to the end wall.
    yield "plate", metal("sdr").transform(np.array([[0, 0, 1, 0], [-1, 0, 0, WIDE], [0, 1, 0, 0]]))
    for y, z in AT_END:
        yield f"plate screw {y:.0f} {z:.0f}", across(-PLATE - 1.7, -PLATE - 0.01, y, z, 5.7) + across(-PLATE - 0.1, 8 - PLATE, y, z, 2.5)


def save(part, path):
    m = part.to_mesh()
    corners = np.asarray(m.vert_properties)[:, :3][np.asarray(m.tri_verts)]
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True) + 1e-12
    with open(path, "wb") as f:
        f.write(b"Etere DIY, Andrea Piani, CERN-OHL-P-2.0".ljust(80) + struct.pack("<I", len(corners)))
        for n, c in zip(normal, corners):
            f.write(struct.pack("<12fH", *n, *c.ravel(), 0))
    return corners, normal


def picture(parts, path, turn, size=(1200, 800)):
    """Flat shading, far to near."""
    (a, b), rows = turn, []
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    look = np.array([[1, 0, 0], [0, cb, -sb], [0, sb, cb]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
    for corners, normal, colour in parts:
        rows += [(c @ look.T, (n @ look.T), colour) for c, n in zip(corners, normal)]
    rows = [r for r in rows if r[1][2] > 0]
    everything = np.concatenate([r[0] for r in rows])
    low, high = everything.min(0), everything.max(0)
    k = min((size[0] - 120) / (high[0] - low[0]), (size[1] - 120) / (high[1] - low[1])) * 2
    middle = (low + high) / 2
    im = Image.new("RGB", (size[0] * 2, size[1] * 2), "#f3f0e8")
    draw = ImageDraw.Draw(im)
    light = np.array([-0.35, 0.55, 0.76])
    for c, n, colour in sorted(rows, key=lambda r: r[0][:, 2].mean()):
        shade = 0.45 + 0.55 * max(0, float(n @ light))
        draw.polygon([(size[0] + (p[0] - middle[0]) * k, size[1] - (p[1] - middle[1]) * k) for p in c], fill=tuple(int(v * shade) for v in colour))
    im.resize(size, Image.LANCZOS).save(path)


def triangles(part):
    m = part.refine_to_length(2.5).to_mesh()
    c = np.asarray(m.vert_properties)[:, :3][np.asarray(m.tri_verts)]
    n = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
    return c, n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def make_sdr():
    out = HERE / "sdr" / "case"
    out.mkdir(exist_ok=True)
    solids = {"tray": tray(), "lid": lid(), **dict(sdr_inside())}
    for what, part in (("tray", solids["tray"]), ("lid", solids["lid"].rotate([180, 0, 0]).translate([0, WIDE, TALL + WALL]))):
        assert part.status().name == "NoError" and len(part.decompose()) == 1, f"sdr {what} is not one piece"
        box = part.bounding_box()
        assert abs(box[2]) < 1e-6, f"sdr {what} does not lie on the bed"
        print(f"sdr {what}: {box[3] - box[0]:.0f} x {box[4] - box[1]:.0f} x {box[5] - box[2]:.0f} mm, {part.volume() * 1.24 / 1000:.0f} g if solid")
        save(part, out / f"{what}.stl")
    names = list(solids)
    for i, one in enumerate(names):
        for two in names[i + 1:]:
            both = (solids[one] ^ solids[two]).volume()
            assert both < 1, f"sdr: {one} and {two} share {both:.0f} mm3"
    print("sdr: nothing touches")
    # Lid lifted, seen from the aerial's end.
    grey, light = (92, 97, 105), (200, 202, 206)
    show = [(solids["tray"], (58, 56, 52)), (solids["lid"].translate([0, 0, 42]), (92, 88, 80)), (solids["board"], (196, 122, 72)), (solids["ESP32"], (40, 74, 60)),
            (solids["plate"].translate([-14, 0, 0]), grey), (across(-30, -16, *AERIAL, 9.4), light), (across(-26, -16, *FILTER, 22), (30, 30, 32))]
    picture([(*triangles(p.rotate([-90, 0, 0])), colour) for p, colour in show], out / "case.png", (0.75, 0.5))


def make(name, b):
    out = HERE / name / "case"
    out.mkdir(exist_ok=True)
    w, h, d = b["size"]
    words = [word for *_, word in b["keys"]]
    parts = {"shell": shell(b), "back": back(b), "knob": knob(), "cap": cap(), **{f"key-{word.lower()}": keycap(word) for word in words}}
    if "window" in b:
        parts["bezel"] = bezel(b)
    # On the bed. The knob, the cap and the back already lie as they are printed.
    over = lambda part, top: part.rotate([180, 0, 0]).translate([0, 0, top])
    bed = {"shell": print_way(parts["shell"], w), "back": parts["back"], "knob": parts["knob"].translate([0, 0, -1]), "cap": parts["cap"].translate([0, 0, -SEAT]),
           **{k: over(p, TOP_OF_CAP) for k, p in parts.items() if k.startswith("key-")}, **({"bezel": over(parts["bezel"], 2.5)} if "window" in b else {})}
    for what, part in bed.items():
        pieces = part.decompose()
        assert part.status().name == "NoError" and len(pieces) == 1, f"{name} {what}: {part.status()}, {len(pieces)} pieces"
        box = part.bounding_box()
        assert abs(box[2]) < 1e-6, f"{name} {what} does not lie on the bed"
        print(f"{name} {what}: {box[3] - box[0]:.0f} x {box[4] - box[1]:.0f} x {box[5] - box[2]:.0f} mm, "
              + (f"{part.volume() * 2.7 / 1000:.0f} g of aluminium" if what == "cap" else f"{part.volume() * 1.24 / 1000:.0f} g if solid"))
        save(part, out / f"{what}.stl")

    # What must not touch: the boards, the parts behind the front and those on the plate.
    x, y = b["knob"]
    solids = {"shell": parts["shell"], "back": parts["back"].mirror([0, 0, 1]).translate([0, 0, d + BACK]), "plate": metal(name)}
    solids["encoder"] = block(x - 7, x + 7, y - 7, y + 7, FRONT, 17) + rod(x, y, FRONT - 7, FRONT, 7) + rod(x, y, -2.5, 0, 12) - rod(x, y, FRONT - 8, FRONT + 1, 6.1)
    solids["shaft"] = rod(x, y, FRONT - 20, FRONT - 7, 6) - block(x + 1.5, x + 5, y - 5, y + 5, FRONT - 21, FRONT - 20 + FLAT)
    (bw, bl), (ex, ey) = b["board"]["size"], b["board"]["at"]
    if b["board"]["stands"]:
        solids["ESP32"] = block(ex - bw / 2, ex + bw / 2, ey - 4.5, ey - 3, d - bl, d) + block(ex - bw / 2, ex + bw / 2, ey - 3, ey + 6, d - bl, d - 6)
        # The printed circuit of pcb.py with what stands on it, on the encoder's pins.
        left, low = x - 20, y - 20
        solids["circuit"] = block(left, left + 50, low, low + 40, 9.5, 11.2) - block(x - 7, x + 7, y - 7, y + 7, 9, 12)
        solids["headers"] = block(left + 41, left + 50, low, low + 40, 11.21, 26)
    else:
        solids["ESP32"] = block(ex - bw / 2, ex + bw / 2, ey - bl / 2, ey + bl / 2, d - 7.6 - 17, d - 6)
        # The same, on the ESP32 board's pins.
        solids["circuit"] = block(ex - 32.5, ex + 25.5, ey - 13.9, ey + 23.1, 31.2, 32.9)
    if "window" in b:
        dx, dy = glass(b)
        solids["display"] = block(dx, dx + 86, dy, dy + 50, FRONT + 4.21, FRONT + 9)
        solids["bezel"] = on_plate(parts["bezel"], *b["bezel"][:2])
    for i, at in enumerate(screws(w, h)):
        solids[f"plate screw {i}"] = rod(*at, -PLATE - 1.7, -PLATE - 0.01, 5.7) + rod(*at, -PLATE - 0.1, 8 - PLATE, 2.5)
    for kx, ky, word in b["keys"]:
        solids[f"switch {word}"] = on_plate(switch(), kx, ky)
    # Let go, then pushed down: keys by their whole travel, the knob by its half millimetre.
    for down in (0, 1):
        moving = {f"key {word}": on_plate(parts[f"key-{word.lower()}"], kx, ky, TRAVEL * down) for kx, ky, word in b["keys"]}
        moving |= {"knob": on_plate(parts["knob"], x, y, 0.5 * down), "cap": on_plate(parts["cap"], x, y, 0.5 * down)}
        every = {**solids, **moving, "shaft": solids["shaft"].translate([0, 0, 0.5 * down])}
        names = list(every)
        for i, one in enumerate(names):
            for two in names[i + 1:]:
                both = (every[one] ^ every[two]).volume()
                assert both < 0.5, f"{name}: {one} and {two} share {both:.1f} mm3"
    print(f"{name}: nothing touches, keys and knob up or down")

    # As it looks from the front. Turned, never mirrored.
    look = lambda part, colour: (*triangles(print_way(part, w).rotate([0, 180, 0])), colour)
    dark, black = (58, 56, 52), (30, 30, 32)
    scene = [look(solids["shell"], dark), look(solids["plate"], (92, 97, 105)), look(on_plate(parts["knob"], x, y), black), look(on_plate(parts["cap"], x, y), (200, 202, 206))]
    scene += [look(on_plate(parts[f"key-{word.lower()}"], kx, ky), black) for kx, ky, word in b["keys"]]
    scene += [look(solids[k], (44, 44, 47)) for k in solids if k.startswith(("switch", "plate screw"))]
    if "window" in b:
        wx, wy, ww, wh = b["window"]
        scene += [look(solids["bezel"], black), look(block(wx - ww / 2, wx + ww / 2, wy - wh / 2, wy + wh / 2, -0.2, 0), (120, 70, 16))]
    picture(scene, out / "case.png", (-0.5, 0.35))


if __name__ == "__main__":
    make_sdr()
    for name, b in BUILDS.items():
        make(name, b)
