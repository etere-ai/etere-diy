#!/usr/bin/env python3
"""The printed parts of the Knob, the Dial and the SDR: hardware/<build>/case/*.stl, and a picture of each.

    pip install manifold3d numpy pillow && hardware/case.py

Millimetres. The shell is printed with its front on the bed, so nothing needs supports. Drawn as seen from the front: x to
the right, y up, z going away. That is a mirror image of a real thing, so print_way() turns the shell the right way round. The front leans back 20 degrees once it stands on its base.
"""
import math
import struct
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, Manifold
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
LEAN = math.tan(math.radians(20))
FRONT, WALL, PLATE, ROUND = 2.8, 2.4, 2.8, 4
POST, SCREW = 8, 2.6       # an M3 bites into 2.6
ENCODER, KEY = 7.3, 12.4   # holes for an M7 bushing and a 12 mm button

BUILDS = {
    "knob": dict(size=(112, 68, 50), encoder=(43, 37), keys=[(89, 27), (89, 49)], board=dict(size=(18, 22.5), at=(43, 40), stands=True)),
    "dial": dict(size=(180, 94, 58), encoder=(143, 57), keys=[(26, 25), (52, 25), (78, 25), (104, 25)], display=(14, 39),
                 board=dict(size=(62.74, 25.4), at=(145.8, 58), stands=False)),
}


def block(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def rod(x, y, z0, z1, d, d2=None):
    return Manifold.cylinder(z1 - z0, d / 2, (d2 or d) / 2, 64).translate([x, y, z0])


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
    x, y = b["encoder"]
    part -= rod(x, y, -1, FRONT + 1, ENCODER)
    # The encoder's little tab, so that it does not turn.
    part -= block(x - 7.4, x - 5.4, y - 1.2, y + 1.2, FRONT - 1.4, FRONT + 1)
    for x, y in b["keys"]:
        part -= rod(x, y, -1, FRONT + 1, KEY)
    if "display" in b:
        # MSP2807: 86 x 50, header at the left. Lit 57.6 x 43.2, 9.3 from the right edge; holes 76.08 x 44, 3 from it.
        x, y = b["display"]
        x0, y0 = x + 86 - 9.3 - 57.6, y + 3.4
        cut = [(-1, 1.6 + FRONT), (FRONT + 0.01, 0)]
        ring = [CrossSection.square([57.6 + 1 + 2 * m, 43.2 + 1 + 2 * m]).translate([x0 - 0.5 - m, y0 - 0.5 - m]) for m in (FRONT, 0)]
        part -= Manifold.hull(Manifold.extrude(ring[0], 0.01).translate([0, 0, -0.01]) + Manifold.extrude(ring[1], 0.01).translate([0, 0, FRONT + 0.01]))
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
    part = Manifold.extrude(flat, PLATE)
    for x, y in posts(w, h, d):
        part -= rod(x, y, -1, PLATE + 1, 3.4) + rod(x, y, -0.01, 1.8, 6.4, 3.4)
    (bw, bl), (x, y) = b["board"]["size"], b["board"]["at"]
    if b["board"]["stands"]:
        # The little board stands on its USB socket, held by a tie to an upright.
        up = 26
        part += block(x - bw / 2 - 2, x + bw / 2 + 2, y - 7, y - 4.6, PLATE - 0.1, PLATE + up)
        for side in (-1, 1):
            edge = x + side * (bw / 2 + 1.15)
            part += block(edge - 0.85, edge + 0.85, y - 7, y - 1.5, PLATE - 0.1, PLATE + up)
        part -= block(x - bw / 2 - 5, x + bw / 2 + 5, y - 4.61, y - 1.4, PLATE + 14, PLATE + 17.2) + block(x - 6, x + 6, y - 3.4, y + 4.4, -1, PLATE + 1)
    else:
        # Lying with its pins towards the front, sockets towards the plate.
        for k in (-22, 14):
            part += block(x + k - 4, x + k + 4, y - bl / 2 + 2.8, y + bl / 2 - 2.8, PLATE - 0.1, PLATE + 6)
            part -= block(x + k - 1.8, x + k + 1.8, y - bl / 2, y + bl / 2, PLATE + 2, PLATE + 3.8)
        for side in (-1, 1):
            edge = y + side * (bl / 2 + 1.2)
            part += block(x - 26, x - 18, edge - 0.9, edge + 0.9, PLATE - 0.1, PLATE + 7.4)
    return part


def print_way(part, w):
    return part.mirror([1, 0, 0]).translate([w, 0, 0])


def knob():
    """The tuning knob, for a 6 mm shaft with a flat. Printed with its top on the bed."""
    r, tall = 24, 17
    part = Manifold.cylinder(1.2, r - 1.2, r, 128) + Manifold.cylinder(tall - 1.2, r, r, 128).translate([0, 0, 1.2])
    for i in range(48):
        a = 2 * math.pi * i / 48
        part -= rod(r * math.cos(a) + 0.35 * math.cos(a), r * math.sin(a) + 0.35 * math.sin(a), 2, tall + 1, 1.7)
    part -= rod(14, 0, -1, 1.4, 15, 13)  # where the finger goes
    part -= rod(0, 0, 4, tall + 1, 2 * r - 6) - rod(0, 0, 3, tall + 1, 13)
    shaft = rod(0, 0, 4, tall + 1, 6.25) - block(1.65, 5, -5, 5, 0, tall + 2)
    return part - shaft


# The SDR: a tray and a lid around a 150 x 100 mm copper clad board. x to the right, y to the back, z up.
# Aerial and filter switch at the left end, with ROOM behind them, USB at the right end.
BOARD, ROOM, STAND, ABOVE = (150, 100, 1.6), 30, 5, 23
SOCKET, SWITCH = 9.6, 10.2     # holes for a BNC and a rotary switch
LONG, WIDE = ROOM + BOARD[0] + 1 + 2 * WALL, BOARD[1] + 1 + 2 * WALL
TALL = PLATE + STAND + BOARD[2] + ABOVE
LEFT, NEAR, TOP = WALL + ROOM + 0.5, WALL + 0.5, PLATE + STAND + BOARD[2]    # the board's corner, and its upper face
EAR = 8


def rounded(inset, z0, z1):
    r = max(ROUND - inset, 0.6)
    flat = CrossSection.square([LONG - 2 * (inset + r), WIDE - 2 * (inset + r)]).translate([inset + r, inset + r]).offset(r, quality=48)
    return Manifold.extrude(flat, z1 - z0).translate([0, 0, z0])


def across(x0, x1, y, z, d):
    """A round bar along x."""
    return Manifold.cylinder(x1 - x0, d / 2, d / 2, 64).rotate([0, 90, 0]).translate([x0, y, z])


def ears():
    """The lid's four blocks, each held by a screw from the end walls."""
    gap = WALL + 0.5
    return [(x, y) for x in (gap, LONG - gap - EAR) for y in (gap, WIDE - gap - EAR)]


def tray():
    part = rounded(0, 0, TALL) - rounded(WALL, PLATE, TALL + 1)
    for x in (5, BOARD[0] - 5):
        for y in (5, BOARD[1] - 5):
            part += rod(LEFT + x, NEAR + y, PLATE - 0.1, PLATE + STAND, 7) - rod(LEFT + x, NEAR + y, 1.2, PLATE + STAND + 1, SCREW)
    middle = (PLATE + TALL) / 2
    part -= across(-1, WALL + 1, WIDE * 0.25, middle, SOCKET) + across(-1, WALL + 1, WIDE * 0.68, middle, SWITCH)
    # Both sockets of the DevKitC, soldered flat or on a strip.
    part -= block(LONG - WALL - 1, LONG + 1, WIDE / 2 - 13.5, WIDE / 2 + 13.5, TOP + 1.5, TOP + 18)
    for x, y in ears():
        out = (-1, WALL + 1) if x < LONG / 2 else (LONG - WALL - 1, LONG + 1)
        part -= across(*out, y + EAR / 2, TALL - EAR / 2, 3.4)
    return part


def lid():
    """In its place on the tray. Printed upside down."""
    part = rounded(0, TALL, TALL + WALL)
    for x, y in ears():
        part += block(x, x + EAR, y, y + EAR, TALL - EAR, TALL + 0.1) - across(x - 1, x + EAR + 1, y + EAR / 2, TALL - EAR / 2, SCREW)
    return part


def sdr_inside():
    """What goes in, at its largest."""
    middle = (PLATE + TALL) / 2
    yield "board", block(LEFT, LEFT + BOARD[0], NEAR, NEAR + BOARD[1], PLATE + STAND, TOP)
    yield "ESP32", block(LONG - WALL - 0.6 - 62.74, LONG - WALL - 0.6, WIDE / 2 - 12.7, WIDE / 2 + 12.7, TOP + 0.1, TOP + 18)
    yield "aerial socket", across(WALL + 0.05, WALL + 25, WIDE * 0.25, middle, 15)
    yield "switch", across(WALL + 0.05, WALL + 27, WIDE * 0.68, middle, 27)
    for x in (5, BOARD[0] - 5):
        for y in (5, BOARD[1] - 5):
            yield f"screw {x} {y}", rod(LEFT + x, NEAR + y, TOP + 0.05, TOP + 3.2, 6)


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
    middle = (PLATE + TALL) / 2
    show = [(solids["tray"], (58, 56, 52)), (solids["lid"].translate([0, 0, 42]), (92, 88, 80)), (solids["board"], (196, 122, 72)), (solids["ESP32"], (40, 74, 60)),
            (across(-10, 0, WIDE * 0.25, middle, 9.4), (190, 190, 186)), (across(-14, 0, WIDE * 0.68, middle, 20), (214, 170, 96))]
    picture([(*triangles(p.rotate([-90, 0, 0])), colour) for p, colour in show], out / "case.png", (0.75, 0.5))


if __name__ == "__main__":
    make_sdr()
    for name, b in BUILDS.items():
        out = HERE / name / "case"
        out.mkdir(exist_ok=True)
        w, h, d = b["size"]
        made = {"shell": print_way(shell(b), w), "back": back(b), "knob": knob()}
        for what, part in made.items():
            pieces = part.decompose()
            assert part.status().name == "NoError" and len(pieces) == 1, f"{name} {what}: {part.status()}, {len(pieces)} pieces"
            box = part.bounding_box()
            print(f"{name} {what}: {box[3] - box[0]:.0f} x {box[4] - box[1]:.0f} x {box[5] - box[2]:.0f} mm, {part.volume() * 1.24 / 1000:.0f} g if solid")
            made[what] = (part, *save(part, out / f"{what}.stl"))
        # As it looks: front towards us, the knob in its place.
        dark, warm = (58, 56, 52), (214, 170, 96)
        # Turned only, never mirrored: this is what comes off the printer.
        turned = lambda part: part.rotate([0, 180, 0])
        see = lambda part, colour: (*mesh(part), colour)

        def mesh(part):
            m = part.to_mesh()
            c = np.asarray(m.vert_properties)[:, :3][np.asarray(m.tri_verts)]
            n = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
            return c, n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)

        front = made["shell"][0].refine_to_length(6)
        on = print_way(made["knob"][0].translate([*b["encoder"], -19]), w).refine_to_length(6)
        keys = [print_way(rod(x, y, -6, 0, 16), w).refine_to_length(6) for x, y in b["keys"]]
        scene = [see(turned(front), dark), see(turned(on), warm), *(see(turned(k), (170, 60, 48)) for k in keys)]
        if "display" in b:
            x, y = b["display"]
            scene.append(see(turned(print_way(block(x + 19, x + 77, y + 3, y + 47, FRONT + 0.5, FRONT + 1), w).refine_to_length(6)), (24, 18, 10)))
        picture(scene, out / "case.png", (-0.5, 0.35))
        # What must not touch: the board and the parts behind the front.
        inside = [rod(x, y, 0, 31, 17.5) for x, y in b["keys"]] + [block(b["encoder"][0] - 7, b["encoder"][0] + 7, b["encoder"][1] - 7, b["encoder"][1] + 7, FRONT, 17)]
        (bw, bl), (x, y) = b["board"]["size"], b["board"]["at"]
        if b["board"]["stands"]:
            board = block(x - bw / 2, x + bw / 2, y - 4.5, y - 3, d - bl, d) + block(x - bw / 2, x + bw / 2, y - 3, y + 6, d - bl, d - 6)
        else:
            board = block(x - bw / 2, x + bw / 2, y - bl / 2, y + bl / 2, d - 7.6 - 17, d - 6)
        seated = made["back"][0].mirror([0, 0, 1]).translate([0, 0, d + PLATE])
        # The printed circuit of pcb.py with what stands on it: on the encoder's pins, or on the ESP32 board's.
        if name == "knob":
            inside += [block(23, 73, 17, 57, 9.5, 11.2) - block(36, 50, 30, 44, 9, 12), block(64, 73, 17, 57, 11.2, 26)]
        else:
            inside += [block(113.3, 171.3, 44.1, 81.1, 31.2, 32.9)]
        if "display" in b:
            dx, dy = b["display"]
            inside.append(block(dx, dx + 86, dy, dy + 50, FRONT + 4.2, FRONT + 9))
        solids = {"shell": print_way(made["shell"][0], w), "back": seated, "board": board, **{f"part {i}": p for i, p in enumerate(inside)}}
        names = list(solids)
        for i, one in enumerate(names):
            for two in names[i + 1:]:
                both = (solids[one] ^ solids[two]).volume()
                if one == "shell" and two.startswith("part"):
                    # A button's body is meant to go through its hole.
                    both = ((solids[one] ^ solids[two]) ^ block(0, w, 0, h, FRONT + 0.05, d)).volume()
                assert both < 1, f"{name}: {one} and {two} share {both:.0f} mm3"
        print(f"{name}: nothing touches")
